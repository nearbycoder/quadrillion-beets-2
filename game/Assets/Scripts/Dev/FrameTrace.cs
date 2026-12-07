using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;
using Debug = UnityEngine.Debug;

namespace Beets
{
    /// <summary>
    /// Lane P dev tool. "-trace" (with -play or -shots) records every frame: the real frame time, main-thread time, and
    /// in batch mode the camera's render submit and the wait for the GPU (batch mode draws the camera itself each frame,
    /// as a player's screen would), GC collections, managed allocation, and a label of what happened (log lines, area
    /// changes, cutscenes, menus, talk, saves, jumps, things spawned). It also saves every game minute as a player's
    /// autosave would (the harness otherwise never saves). Writes &lt;out&gt;/trace.csv and logs "BEETS trace" lines:
    /// median, p99, max, hitch frames (over 1.5x the median and over 33 ms) and the worst 20 with their labels.
    /// A static class hooked into the player loop, so it times the whole frame and needs no scene object.
    /// </summary>
    public static class FrameTrace
    {
        public static bool On { get; private set; }
        /// <summary>Label this frame (shown next to its time in the trace). Cheap when tracing is off.</summary>
        public static void Note(string s)
        {
            if (!On) return;
            if (note.Length > 0) note.Append(" | ");
            note.Append(s);
        }

        /// <summary>Lane AE: frames recorded so far, and one frame's real and main-thread ms (for Dev/Soak's windows).</summary>
        public static int Frames => n;
        public static float Ms(int i) => ms[i];
        public static float Cpu(int i) => cpu[i];
        const int Cap = 1 << 21; // two million frames, ~19 game hours at the bot's 30 frames per game second
        static float[] ms, cpu, rcpu, gpu, gt;
        static int[] zone, gcs, allocK;
        static float[] tcpu; // lane AC: main-thread CPU actually run (DeepTrace), page faults from disk, involuntary switches
        static int[] mflt, ivcsw;
        static readonly Dictionary<int, string> labels = new Dictionary<int, string>();
        static readonly StringBuilder note = new StringBuilder();
        static readonly Stopwatch sw = Stopwatch.StartNew();
        static double t0, tRender, tGpu;
        static int n, lastGc, lastZone = -99, lastRobots, lastCrates, lastMand;
        static long lastMono;
        static bool lastCine, lastScene, lastTalk, lastMenu, lastInMenu, dumped;
        static Vector3 lastPos;
        static int lastStorm = -1, lastHour = -1;
        static float lastFlash;
        static bool lastLamps;
        static string lastTool;
        static float nextSave = 60;
        static RenderTexture tiny;
        static string outDir;
        static readonly FrameTiming[] ft = new FrameTiming[1];
        /// <summary>"-gsc": record every shader variant and pipeline state the run creates, label the frame each first
        /// appears in, and save them to &lt;out&gt;/trace.graphicsstate (Prewarm can warm from such a file).</summary>
        static GraphicsStateCollection gsc;
        static int gscN, gscS;
        static string stamp;
        static readonly List<GraphicsStateCollection.ShaderVariant> vars = new List<GraphicsStateCollection.ShaderVariant>();
        static readonly HashSet<string> seenVar = new HashSet<string>();
        static readonly Dictionary<string, int> stateN = new Dictionary<string, int>();
        /// <summary>Time spent in each top-level part of the player loop this frame (from a hook at its start to the next).</summary>
        static readonly Type[] phases = { typeof(Initialization), typeof(EarlyUpdate), typeof(FixedUpdate), typeof(PreUpdate), typeof(Update),
                                          typeof(PreLateUpdate), typeof(PostLateUpdate) };
        static readonly string[] phaseNames = phases.Select(t => t.Name).ToArray();
        static readonly double[] phaseT = new double[phases.Length];
        static double phaseAt;
        static int phaseNow = -1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = WebArgs.Get(); // the command line, or the page's query on the web (lane V)
            if (Array.IndexOf(a, "-trace") < 0 && Environment.GetEnvironmentVariable("BEETS_trace") == null) return;
            int o = Array.IndexOf(a, "-out");
            outDir = o >= 0 && o + 1 < a.Length ? a[o + 1] : Environment.GetEnvironmentVariable("BEETS_out") ?? "."; // iOS drops arguments
            ms = new float[Cap];
            cpu = new float[Cap];
            rcpu = new float[Cap];
            gpu = new float[Cap];
            gt = new float[Cap];
            zone = new int[Cap];
            gcs = new int[Cap];
            allocK = new int[Cap];
            tcpu = new float[Cap];
            mflt = new int[Cap];
            ivcsw = new int[Cap];
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            Insert(ref loop, typeof(Initialization), Begin, true);
            Insert(ref loop, typeof(PreLateUpdate), Render, false);
            Insert(ref loop, typeof(PostLateUpdate), End, false);
            for (int k = 1; k < phases.Length; k++)
            {
                int kk = k;
                Insert(ref loop, phases[k], () => Phase(kk), true);
            }
            DeepTrace.Boot(ref loop, a);
            PlayerLoop.SetPlayerLoop(loop);
            Application.logMessageReceived += (m, st, type) =>
            {
                if (m.StartsWith("BEETS trace")) return;
                string t = m.StartsWith("BEETS ") ? m.Substring(6) : m;
                int nl = t.IndexOf('\n');
                if (nl >= 0) t = t.Substring(0, nl);
                Note(t.Length > 90 ? t.Substring(0, 90) : t);
            };
            Story.OnEvent += e => Note("story " + e);
            Application.quitting += Dump;
            if (Array.IndexOf(a, "-gsc") >= 0)
            {
                gsc = new GraphicsStateCollection();
                stamp = Prewarm.ShaderStamp();
                Debug.Log("BEETS trace gsc " + gsc.BeginTrace());
            }
            lastGc = GC.CollectionCount(0);
            On = true;
            Debug.Log("BEETS trace on -> " + Path.Combine(outDir, "trace.csv"));
        }
        static void Insert(ref PlayerLoopSystem loop, Type phase, PlayerLoopSystem.UpdateFunction f, bool first)
        {
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                if (loop.subSystemList[i].type != phase) continue;
                var l = loop.subSystemList[i].subSystemList.ToList();
                var s = new PlayerLoopSystem { type = typeof(FrameTrace), updateDelegate = f };
                if (first) l.Insert(0, s);
                else if (phase == typeof(PreLateUpdate))
                {
                    // just after the LateUpdate scripts (where AutoTest draws in batch mode and Game queues the beets)
                    int k = l.FindIndex(x => x.type == typeof(PreLateUpdate.ScriptRunBehaviourLateUpdate));
                    l.Insert(k < 0 ? l.Count : k + 1, s);
                }
                else l.Add(s);
                loop.subSystemList[i].subSystemList = l.ToArray();
                return;
            }
        }

        static void Phase(int k)
        {
            double now = sw.Elapsed.TotalMilliseconds;
            if (phaseNow >= 0) phaseT[phaseNow] += now - phaseAt;
            phaseNow = k;
            phaseAt = now;
        }
        static void Begin()
        {
            double now = sw.Elapsed.TotalMilliseconds;
            phaseNow = 0;
            phaseAt = now;
            if (n > 0 && n <= Cap) ms[n - 1] = (float)(now - t0);
            t0 = now;
            DeepTrace.FrameStart();
            tRender = tGpu = 0;
            // the harness never saves (Game.NoSave); a player's game saves every minute, so do the same here
            var G = Game.I;
            if (G && !G.InMenu && !G.Paused && G.PlayTime > nextSave && Application.isBatchMode)
            {
                nextSave = G.PlayTime + 60;
                bool was = Game.NoSave;
                Game.NoSave = false;
                var s = Stopwatch.StartNew();
                G.Save();
                Game.NoSave = was;
                Note($"save {s.Elapsed.TotalMilliseconds:0.0}ms");
            }
        }
        /// <summary>Batch mode never draws on its own: draw the camera as a screen would, then wait for the GPU and time both.</summary>
        static void Render()
        {
            var cam = Camera.main;
            if (!Application.isBatchMode || !cam || !cam.targetTexture) return;
            var rt = cam.targetTexture;
            var ua = UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset;
            int m = ua ? ua.msaaSampleCount : 1;
            if (rt.antiAliasing != m)
            {
                cam.targetTexture = null;
                rt.Release();
                rt.antiAliasing = m;
                rt.Create();
                cam.targetTexture = rt;
            }
            if (!tiny)
            {
                tiny = new RenderTexture(4, 4, 0);
                tiny.Create();
            }
            double a = sw.Elapsed.TotalMilliseconds;
            cam.Render();
            double b = sw.Elapsed.TotalMilliseconds;
            UnityEngine.Rendering.AsyncGPUReadback.Request(tiny).WaitForCompletion();
            tRender = b - a;
            tGpu = sw.Elapsed.TotalMilliseconds - b;
        }
        static void End()
        {
            if (n >= Cap) return;
            int i = n++;
            double now = sw.Elapsed.TotalMilliseconds;
            if (phaseNow >= 0) phaseT[phaseNow] += now - phaseAt;
            phaseNow = -1;
            phaseT[5] -= tRender + tGpu; // PreLateUpdate: the batch-mode draw is timed on its own
            cpu[i] = (float)(now - t0 - tRender - tGpu);
            rcpu[i] = (float)tRender;
            gpu[i] = (float)tGpu;
            if (!Application.isBatchMode)
            {
                FrameTimingManager.CaptureFrameTimings();
                if (FrameTimingManager.GetLatestTimings(1, ft) > 0) gpu[i] = (float)ft[0].gpuFrameTime;
            }
            if (gsc != null && gsc.variantCount != gscN)
            {
                gscN = gsc.variantCount;
                vars.Clear();
                gsc.GetVariants(vars);
                var sb = new StringBuilder();
                int fresh = 0;
                foreach (var v in vars)
                {
                    string k = v.shader ? v.shader.name + "/" + v.passId.PassIndex + "." + v.passId.SubshaderIndex : "?";
                    string key = k + ":" + string.Join(" ", v.keywords.Select(w => w.name));
                    if (!seenVar.Add(key)) continue;
                    // the keywords say which feature asked for it (extra lights, fog, shadows, a tier's path)
                    if (fresh++ < 3) sb.Append(fresh > 1 ? ", " : "").Append(k).Append(v.keywords.Length > 0 ? " [" + string.Join(" ", v.keywords.Select(w => w.name)) + "]" : "");
                }
                if (fresh > 0) Note($"+{fresh} variants ({sb}{(fresh > 3 ? ", ..." : "")})");
            }
            if (gsc != null && gsc.totalGraphicsStateCount != gscS)
            {
                // which variants got them (a known variant in a new render target, vertex layout or blend)
                vars.Clear();
                gsc.GetVariants(vars);
                var sb = new StringBuilder();
                int shown = 0;
                foreach (var v in vars)
                {
                    string key = (v.shader ? v.shader.name + "/" + v.passId.PassIndex + "." + v.passId.SubshaderIndex : "?") + " [" +
                                 string.Join(" ", v.keywords.Select(w => w.name)) + "]";
                    int sc = gsc.GetGraphicsStateCountForVariant(v);
                    stateN.TryGetValue(key, out int was);
                    if (sc == was) continue;
                    stateN[key] = sc;
                    if (was > 0 && shown++ < 3) sb.Append(shown > 1 ? ", " : "").Append(key);
                }
                Note($"+{gsc.totalGraphicsStateCount - gscS} states" + (sb.Length > 0 ? $" ({sb})" : ""));
                gscS = gsc.totalGraphicsStateCount;
            }
            DeepTrace.FrameEnd(out tcpu[i], out mflt[i], out ivcsw[i]);
            // a slow main thread: which part of the frame (scripts' Update, LateUpdate, physics, ...); lane AC: from 12 ms, not 33
            if (cpu[i] > 12)
            {
                int w = 0;
                for (int k = 1; k < phaseT.Length; k++)
                    if (phaseT[k] > phaseT[w]) w = k;
                Note($"slow {phaseNames[w]} {phaseT[w]:0}ms");
            }
            Array.Clear(phaseT, 0, phaseT.Length);
            int c = GC.CollectionCount(0);
            gcs[i] = c - lastGc;
            if (c != lastGc) Note("GC");
            lastGc = c;
            long mono = UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong();
            allocK[i] = (int)Math.Max(0, (mono - lastMono) / 1024);
            lastMono = mono;
            var G = Game.I;
            if (G)
            {
                gt[i] = G.PlayTime;
                zone[i] = G.Zone;
                if (G.Zone != lastZone) Note("zone " + WorldData.ZoneName(G.Zone));
                lastZone = G.Zone;
                Flip(ref lastInMenu, G.InMenu, "title/menu");
                if (Menus.I) Flip(ref lastMenu, Menus.I.Open, "menu");
                Flip(ref lastCine, Cine.Playing, "cine");
                Flip(ref lastScene, Scenes.Busy, "scene");
                Flip(ref lastTalk, TalkBox.Open, "talk");
                if (G.Player)
                {
                    var p = G.Player.transform.position;
                    if ((p - lastPos).sqrMagnitude > 12 * 12) Note($"jump {(p - lastPos).magnitude:0}m");
                    lastPos = p;
                }
                // what changes the look without a log line: weather, the hour (dusk and dawn grades), lamps, the tool in hand
                int storm = Weather.Storm > .5f ? 2 : Weather.Storm > .05f ? 1 : 0;
                if (storm != lastStorm && lastStorm >= 0) Note(storm == 2 ? "weather storm" : storm == 1 ? "weather rain" : "weather clear");
                lastStorm = storm;
                if (Weather.Flash > .3f && lastFlash <= .3f) Note("flash");
                lastFlash = Weather.Flash;
                int hour = (int)DayNight.Hour;
                if (hour != lastHour && lastHour >= 0) Note("hour " + hour);
                lastHour = hour;
                Flip(ref lastLamps, Lamps.Lit > .01f, "lamps");
                string tool = G.Player && G.Player.belt ? G.Player.belt.Tool : null;
                if (tool != lastTool && tool != null) Note("tool " + tool);
                lastTool = tool;
                Count(ref lastRobots, Robot.All.Count, "robot");
                Count(ref lastCrates, Crate.All.Count, "crate");
                Count(ref lastMand, Mandrake.All.Count, "mandrake");
            }
            string late = DeepTrace.End(i, cpu[i], note, out int lateAt);
            if (late != null && lateAt >= 0) labels[lateAt] = labels.TryGetValue(lateAt, out var was) ? was + " | " + late : late;
            if (note.Length > 0)
            {
                labels[i] = note.ToString();
                note.Clear();
            }
            // lane AE: multi-hour runs write the finished rows as they go (on a worker thread), so a run that is killed or
            // crashes keeps its trace, and the labels already written are dropped
            if (n - written >= 1 << 14 && (flushing == null || flushing.IsCompleted)) Flush(n - 1);
        }
        static int written;
        static System.Threading.Tasks.Task flushing;
        static void Flush(int upTo)
        {
            int from = written;
            written = upTo;
            var lab = new Dictionary<int, string>();
            for (int i = from; i < upTo; i++)
                if (labels.TryGetValue(i, out var l))
                {
                    lab[i] = l;
                    if (ms[i] <= 33) labels.Remove(i); // the summary's worst frames keep theirs
                }
            string file = Path.Combine(outDir, "trace.csv");
            flushing = System.Threading.Tasks.Task.Run(() => WriteRows(file, from, upTo, lab));
        }
        /// <summary>Lane AE: the numbers are written digit by digit into one reused buffer: string.Format made ~10 MB of
        /// garbage per 16k rows, which brought a collection every ~65k frames into every traced run.</summary>
        static readonly char[] row = new char[256];
        static int Put(int at, long v)
        {
            if (v < 0)
            {
                row[at++] = '-';
                v = -v;
            }
            int start = at;
            do
            {
                row[at++] = (char)('0' + v % 10);
                v /= 10;
            } while (v > 0);
            Array.Reverse(row, start, at - start);
            return at;
        }
        static int Put2(int at, float v) // two decimals, as "0.00"
        {
            long c = (long)Math.Round(v * 100.0);
            if (c < 0)
            {
                row[at++] = '-';
                c = -c;
            }
            at = Put(at, c / 100);
            row[at++] = '.';
            row[at++] = (char)('0' + c / 10 % 10);
            row[at++] = (char)('0' + c % 10);
            return at;
        }
        static void WriteRows(string file, int from, int upTo, Dictionary<int, string> lab)
        {
            try
            {
                Directory.CreateDirectory(outDir);
                using (var w = new StreamWriter(file, from > 0))
                {
                    if (from == 0) w.WriteLine("f,gt,ms,cpu,rcpu,gpu,gc,allocK,zone,label,tcpu,mflt,ivcsw");
                    for (int i = from; i < upTo; i++)
                    {
                        int k = Put(0, i);
                        row[k++] = ',';
                        k = Put2(k, gt[i]);
                        row[k++] = ',';
                        k = Put2(k, ms[i]);
                        row[k++] = ',';
                        k = Put2(k, cpu[i]);
                        row[k++] = ',';
                        k = Put2(k, rcpu[i]);
                        row[k++] = ',';
                        k = Put2(k, gpu[i]);
                        row[k++] = ',';
                        k = Put(k, gcs[i]);
                        row[k++] = ',';
                        k = Put(k, allocK[i]);
                        row[k++] = ',';
                        k = Put(k, zone[i]);
                        row[k++] = ',';
                        row[k++] = '"';
                        w.Write(row, 0, k);
                        if (lab.TryGetValue(i, out var l)) w.Write(l.IndexOf('"') >= 0 ? l.Replace("\"", "'") : l);
                        k = 0;
                        row[k++] = '"';
                        row[k++] = ',';
                        k = Put2(k, tcpu[i]);
                        row[k++] = ',';
                        k = Put(k, mflt[i]);
                        row[k++] = ',';
                        k = Put(k, ivcsw[i]);
                        row[k++] = '\n';
                        w.Write(row, 0, k);
                    }
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning("BEETS trace write failed: " + e.Message);
            }
        }
        static void Flip(ref bool was, bool now, string what)
        {
            if (was != now) Note(what + (now ? " on" : " off"));
            was = now;
        }
        static void Count(ref int was, int now, string what)
        {
            if (now > was) Note($"+{now - was} {what}");
            was = now;
        }

        static float Pct(List<float> s, float q) => s.Count == 0 ? 0 : s[Mathf.Clamp((int)(s.Count * q), 0, s.Count - 1)];
        static void Dump()
        {
            if (dumped || n < 2) return;
            dumped = true;
            if (gsc != null)
            {
                gsc.EndTrace();
                Debug.Log($"BEETS trace gsc variants {gsc.variantCount} states {gsc.totalGraphicsStateCount} saved {gsc.SaveToFile(Path.Combine(outDir, "trace.graphicsstate"))}");
                File.WriteAllText(Path.Combine(outDir, "trace.stamp"), stamp); // as Prewarm sees the shaders at start-up
                try
                {
                    vars.Clear();
                    gsc.GetVariants(vars);
                    File.WriteAllLines(Path.Combine(outDir, "trace_variants.txt"),
                                       vars.Select(v => $"{gsc.GetGraphicsStateCountForVariant(v)} {(v.shader ? v.shader.name : "?")}/{v.passId.PassIndex}.{v.passId.SubshaderIndex} [{string.Join(" ", v.keywords.Select(w => w.name))}]")
                                           .OrderBy(x => x.Substring(x.IndexOf(' '))));
                }
                catch (Exception e)
                {
                    Debug.LogWarning("BEETS trace variants: " + e.Message);
                }
            }
            int last = n - 1; // the frame in progress has no length yet
            var inv = CultureInfo.InvariantCulture;
            flushing?.Wait();
            Flush(last);
            flushing.Wait();
            // the summary covers play only: from the first frame with game time to the last
            int a = 0;
            while (a < last && gt[a] <= 0) a++;
            var s = new List<float>();
            for (int i = a; i < last; i++) s.Add(ms[i]);
            s.Sort();
            float med = Pct(s, .5f), lim = Mathf.Max(33, med * 1.5f);
            var hitch = new List<int>();
            for (int i = a; i < last; i++)
                if (ms[i] > lim) hitch.Add(i);
            int gcN = 0;
            for (int i = a; i < last; i++) gcN += gcs[i];
            Debug.Log(string.Format(inv, "BEETS trace frames {0} median {1:0.00} p99 {2:0.00} p999 {3:0.00} max {4:0.0} hitches {5} (>{6:0.0} ms) gc {7}",
                                    s.Count, med, Pct(s, .99f), Pct(s, .999f), s.Count > 0 ? s[s.Count - 1] : 0, hitch.Count, lim, gcN));
            DeepTrace.Summary();
            foreach (int i in hitch.OrderByDescending(i => ms[i]).Take(20))
                Debug.Log(string.Format(inv, "BEETS trace hitch f{0} gt {1:0} ms {2:0.0} cpu {3:0.0} (ran {9:0.0}) render {4:0.0} gpu {5:0.0} gc {6} zone {7} | {8}",
                                        i, gt[i], ms[i], cpu[i], rcpu[i], gpu[i], gcs[i], zone[i], labels.TryGetValue(i, out var l) ? l : "", tcpu[i]));
        }
    }
}
