using System;
using System.Collections.Generic;
using System.Text;
using Unity.Profiling;
using Unity.Profiling.LowLevel.Unsafe;
using UnityEngine;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;

namespace Beets
{
    /// <summary>
    /// Lane R, test harness: with -physprobe (development builds: marker timings need the profiler), logs every frame whose
    /// physics took over 2 ms, split by the physics markers, with how many fixed steps ran and PhysX's counters, so a
    /// physics burst names its cause. Off (and free) otherwise.
    /// </summary>
    public static class PhysProbe
    {
        static readonly string[] names =
        {
            "FixedUpdate.PhysicsFixedUpdate", "Physics.Simulate", "Physics.FetchResults", "Physics.Interpolation",
            "Physics.UpdateVehicles", "Physics.UpdateArticulations",
            // inside the step (counted in Simulate/FetchResults above; listed to say which part grew)
            "~Physics.PrepareSimulationStage", "~Physics.RunSimulationStage", "~Physics.PublishResultsStage", "~Physics.SyncTransforms",
            "~Physics.ReadTransforms", "~Physics.CalculateChangedColliderTransforms", "~Physics.CalculateChangedBodyTransforms",
            "~Physics.WriteColliderPoses", "~Physics.HandleColliderHierarchyChanges", "~Physics.HandleBodyHierarchyChanges",
            "~Physics.BakeScaleIntoVertexData", "~Physics.BakePhysXCollisionMeshData", "~Physics.UpdateRigidbodies",
            "~Physics.SendEvents", "~Physics.SendTriggerEvents", "~Physics.SendContactEvents", "~Physics.FetchPhysXResults",
            "~AudioManager.FixedUpdate",
        };
        static readonly string[] counters =
        {
            "Active Dynamic Bodies", "Active Kinematic Bodies", "Static Colliders", "Dynamic Colliders", "Rigidbody Components",
            "Trigger Overlaps", "Discreet Overlaps", "Continuous Overlaps", "Physics Queries", "Broadphase Adds/Removes", "Narrowphase Touches",
        };
        static ProfilerRecorder[] rec, cnt;
        static int steps, frames;
        static double worst, stepMs;
        static readonly System.Diagnostics.Stopwatch watch = new System.Diagnostics.Stopwatch();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-physprobe") < 0) return;
            ab = Array.IndexOf(Environment.GetCommandLineArgs(), "-physab") >= 0;
            modes = Array.IndexOf(Environment.GetCommandLineArgs(), "-physmodes") >= 0;
            idleAb = Array.IndexOf(Environment.GetCommandLineArgs(), "-physidleab") >= 0;
            if (modes) PhysIdle.On = false; // the modes below set the simulation mode themselves
            UnityEngine.Profiling.Profiler.enabled = true; // marker and counter recorders read zeros without it
            // find each marker and counter by name, whatever its category
            var all = new List<ProfilerRecorderHandle>();
            ProfilerRecorderHandle.GetAvailable(all);
            var byName = new Dictionary<string, ProfilerRecorderHandle>();
            var phys = new StringBuilder("BEETS physprobe markers:");
            foreach (var h in all)
            {
                var n = ProfilerRecorderHandle.GetDescription(h).Name;
                byName[n] = h;
                if (n.Contains("Physic") || n.Contains("PhysX") || n.Contains("FixedUpdate")) phys.Append(" | ").Append(n);
            }
            Debug.Log(phys.ToString());
            ProfilerRecorder Start(string n) => byName.TryGetValue(n, out var h) ? new ProfilerRecorder(h, 1, ProfilerRecorderOptions.Default) : default;
            rec = new ProfilerRecorder[names.Length];
            for (int i = 0; i < names.Length; i++) rec[i] = Start(names[i].TrimStart('~'));
            cnt = new ProfilerRecorder[counters.Length];
            for (int i = 0; i < counters.Length; i++) cnt[i] = Start(counters[i]);
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            // wall time of the whole FixedUpdate phase (works without the profiler too)
            Add(ref loop, typeof(FixedUpdate), () => { watch.Restart(); }, true);
            Add(ref loop, typeof(FixedUpdate), () =>
            {
                // -physmodes: 0 Unity steps physics, 1 this probe calls Simulate itself (timed alone), 2 only syncs transforms
                if (mode == 1)
                {
                    var w = System.Diagnostics.Stopwatch.StartNew();
                    Physics.Simulate(Time.fixedDeltaTime);
                    double m = w.Elapsed.TotalMilliseconds;
                    simMs += m;
                    if (m > 10) simBig++;
                }
                else if (mode == 2) Physics.SyncTransforms();
                steps++;
                stepMs += watch.Elapsed.TotalMilliseconds;
            });
            Add(ref loop, typeof(PostLateUpdate), Frame);
            PlayerLoop.SetPlayerLoop(loop);
            var sb = new StringBuilder("BEETS physprobe on:");
            for (int i = 0; i < names.Length; i++) sb.Append(rec[i].Valid ? " +" : " -").Append(names[i]);
            for (int i = 0; i < counters.Length; i++) sb.Append(cnt[i].Valid ? " +" : " -").Append(counters[i]);
            Debug.Log(sb.ToString());
        }
        static void Add(ref PlayerLoopSystem loop, Type phase, PlayerLoopSystem.UpdateFunction f, bool first = false)
        {
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                if (loop.subSystemList[i].type != phase) continue;
                var subs = new List<PlayerLoopSystem>(loop.subSystemList[i].subSystemList);
                subs.Insert(first ? 0 : subs.Count, new PlayerLoopSystem { type = typeof(PhysProbe), updateDelegate = f });
                loop.subSystemList[i].subSystemList = subs.ToArray();
            }
        }
        static Collider[] cols;
        static readonly HashSet<GameObject> movers = new HashSet<GameObject>();
        static readonly List<Rigidbody> added = new List<Rigidbody>();
        static bool ab, fixOn, modes, idleAb;
        static int idleFrames;
        static int mode, simBig;
        static double simMs;
        static readonly string[] modeName = { "auto", "simulate", "synconly" };
        static double winMs, winMax;
        static int winBig, winFrames;
        static void Movers()
        {
            if (cols == null || frames % 6000 == 0) cols = UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsSortMode.None);
            var kinds = new Dictionary<string, int>();
            int moved = 0, stat = 0, trig = 0;
            foreach (var c in cols)
            {
                if (!c || !c.enabled || !c.gameObject.activeInHierarchy || c.attachedRigidbody || c is CharacterController) continue;
                stat++;
                var t = c.transform;
                if (!t.hasChanged) continue;
                t.hasChanged = false;
                if (frames < 1200) continue; // the first look only resets the flags
                moved++;
                movers.Add(c.gameObject);
                if (c.isTrigger) trig++;
                var mb = c.GetComponentInParent<MonoBehaviour>();
                string kind = (mb ? mb.GetType().Name : t.parent ? t.parent.name : t.name) + (c is MeshCollider ? "/mesh" : "");
                kinds.TryGetValue(kind, out int k);
                kinds[kind] = k + 1;
            }
            if (frames < 1200) return;
            var sb = new StringBuilder($"BEETS phys movers gt {Time.time:0} f {frames}: {moved} of {stat} static colliders moved in 600 frames ({trig} triggers):");
            foreach (var kv in kinds) sb.Append($" {kv.Key} {kv.Value}");
            Debug.Log(sb.ToString());
            if (modes)
            {
                Debug.Log($"BEETS phys mode {modeName[mode]} gt {Time.time:0}: {winFrames} frames, fixed phase {winMs:0} ms ({winMs / Mathf.Max(1, winFrames):0.00} a frame), max {winMax:0.0}, over 10 ms {winBig}" +
                          (mode == 1 ? $"; Simulate alone {simMs:0} ms, over 10 ms {simBig}" : ""));
                winMs = winMax = 0; winBig = winFrames = 0; simMs = 0; simBig = 0;
                mode = (mode + 1) % 3;
                Physics.simulationMode = mode == 0 ? SimulationMode.FixedUpdate : SimulationMode.Script;
                return;
            }
            if (idleAb)
            {
                // in-run A/B of PhysIdle: alternate 600-frame windows with it on and off
                Debug.Log($"BEETS phys idle {(PhysIdle.On ? "on" : "off")} gt {Time.time:0}: {winFrames} frames ({idleFrames} idle), fixed phase {winMs:0} ms ({winMs / Mathf.Max(1, winFrames):0.00} a frame), max {winMax:0.0}, over 10 ms {winBig}");
                winMs = winMax = 0; winBig = winFrames = idleFrames = 0;
                PhysIdle.On = !PhysIdle.On;
                return;
            }
            if (!ab) return;
            // in-run A/B: alternate 600-frame windows with and without kinematic bodies on the moving colliders
            Debug.Log($"BEETS phys ab {(fixOn ? "kin" : "static")} gt {Time.time:0}: {winFrames} frames, physics {winMs:0} ms ({winMs / Mathf.Max(1, winFrames):0.00} a frame), max {winMax:0.0}, steps over 10 ms {winBig}");
            winMs = winMax = 0; winBig = winFrames = 0;
            fixOn = !fixOn;
            if (fixOn)
                foreach (var g in movers)
                {
                    if (!g || g.GetComponent<Rigidbody>()) continue;
                    var rb = g.AddComponent<Rigidbody>();
                    rb.isKinematic = true;
                    added.Add(rb);
                }
            else
            {
                foreach (var rb in added) if (rb) UnityEngine.Object.Destroy(rb);
                added.Clear();
            }
        }
        static void Frame()
        {
            frames++;
            // the whole step if its marker is there, else the physics markers' sum
            double total = 0;
            if (rec[0].Valid) total = rec[0].LastValue * 1e-6;
            else
                for (int i = 1; i < names.Length; i++)
                    if (rec[i].Valid && names[i][0] != '~') total += rec[i].LastValue * 1e-6;
            total = Math.Max(total, stepMs);
            if (total > worst) worst = total;
            winMs += total; winFrames++;
            if (PhysIdle.Idle) idleFrames++;
            if (total > winMax) winMax = total;
            if (total > 10) winBig++;
            if (total > 1.5)
            {
                var sb = new StringBuilder();
                sb.Append($"BEETS phys gt {Time.time:0.00} f {frames} {total:0.0} ms (wall {stepMs:0.0}) in {steps} steps (dt {Time.unscaledDeltaTime * 1000:0} ms):");
                for (int i = 1; i < names.Length; i++)
                    if (rec[i].Valid && rec[i].LastValue * 1e-6 >= .2) sb.Append($" {names[i].Replace("Physics.", "").TrimStart('~')} {rec[i].LastValue * 1e-6:0.0}");
                sb.Append(" |");
                for (int i = 0; i < counters.Length; i++)
                    if (cnt[i].Valid) sb.Append($" {counters[i]} {cnt[i].LastValue}");
                Debug.Log(sb.ToString());
            }
            if (frames % 3000 == 0) Debug.Log($"BEETS phys {frames} frames, worst {worst:0.0} ms");
            // colliders with no Rigidbody that moved since the last look: PhysX treats them as static, and moving a static
            // one dirties its static scene-query tree (rebuilt on a worker, waited for in FetchResults)
            if (frames % 600 == 0) Movers();
            steps = 0; stepMs = 0;
        }
    }
}
