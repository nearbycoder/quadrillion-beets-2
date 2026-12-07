using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;
using UnityEngine.Profiling;
using UnityEngine.UIElements;
using Debug = UnityEngine.Debug;

namespace Beets
{
    /// <summary>
    /// Lane AE (round 7) dev tool: the long-session soak. "-soak [game seconds]" (default 60) appends one row per period to
    /// &lt;out&gt;/soak.csv: frame time and main-thread CPU over the period (from FrameTrace when "-trace" is on, else the
    /// frame's delta), process CPU per frame (all threads), collections, managed and native memory, and counts of what
    /// could pile up over hours (objects, meshes, materials, textures, robots, crates, Mandrakes, particles, flung and
    /// loose beets, audio sources, lights, rigidbodies, UI elements). The counts are taken one kind per frame over a dozen
    /// frames so no frame pays for all of them, and those frames are labelled "soak" in the trace.
    /// A static class in the player loop: no scene object.
    /// </summary>
    public static class Soak
    {
        static float period = 60, next;
        static double wallNext;
        static string path;
        static int step = -1, f0, tf0, gc0;
        static readonly Stopwatch wall = Stopwatch.StartNew();
        static double proc0, wall0;
        static readonly List<float> dts = new List<float>(8192), win = new List<float>(8192), wcpu = new List<float>(8192);
        static readonly Dictionary<string, string> row = new Dictionary<string, string>();
        static readonly string[] cols =
        {
            "wall", "gt", "zone", "frames", "ms_med", "ms_p99", "ms_max", "cpu_med", "cpu_p99", "cpu_max", "proc_ms_frame", "gc", "gc_total",
            "mono_used_mb", "mono_heap_mb", "gc_mem_mb", "native_mb", "reserved_mb", "gfx_mb", "rss_mb", "transforms", "transforms_all", "meshes",
            "materials", "textures", "rendertex", "clips", "robots", "crates", "mandrakes", "flying", "loose", "drawn", "psys", "particles",
            "audio", "audio_playing", "lights", "bodies", "bodies_awake", "ui_elements", "flags", "cine", "scene"
        };
        static readonly CultureInfo inv = CultureInfo.InvariantCulture;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = WebArgs.Get();
            int k = Array.IndexOf(a, "-soak");
            if (k < 0) return;
            if (k + 1 < a.Length && float.TryParse(a[k + 1], NumberStyles.Float, inv, out float p) && p > 0) period = p;
            int o = Array.IndexOf(a, "-out");
            string dir = o >= 0 && o + 1 < a.Length ? a[o + 1] : ".";
            Directory.CreateDirectory(dir);
            path = Path.Combine(dir, "soak.csv");
            File.WriteAllText(path, string.Join(",", cols) + "\n");
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            for (int i = 0; i < loop.subSystemList.Length; i++)
                if (loop.subSystemList[i].type == typeof(PreUpdate))
                {
                    var l = new List<PlayerLoopSystem>(loop.subSystemList[i].subSystemList);
                    l.Add(new PlayerLoopSystem { type = typeof(Soak), updateDelegate = Tick });
                    loop.subSystemList[i].subSystemList = l.ToArray();
                }
            PlayerLoop.SetPlayerLoop(loop);
            Mark();
            Debug.Log($"BEETS soak every {period:0} game s (or 2 min of wall time) -> {path}");
        }
        static void Mark()
        {
            f0 = Time.frameCount;
            tf0 = FrameTrace.Frames;
            gc0 = GC.CollectionCount(0);
            proc0 = Process.GetCurrentProcess().TotalProcessorTime.TotalMilliseconds;
            wall0 = wall.Elapsed.TotalSeconds;
            dts.Clear();
        }

        static void Tick()
        {
            if (step < 0)
            {
                if (dts.Count < dts.Capacity) dts.Add(Time.unscaledDeltaTime * 1000);
                var G = Game.I;
                bool due = G && !G.InMenu && G.PlayTime >= next || wall.Elapsed.TotalSeconds >= wallNext;
                if (!due) return;
                next = (G ? G.PlayTime : 0) + period;
                wallNext = wall.Elapsed.TotalSeconds + 120;
                step = 0;
            }
            FrameTrace.Note("soak " + step);
            try { Probe(step); }
            catch (Exception e) { Debug.LogWarning("BEETS soak probe " + step + ": " + e.Message); }
            if (++step > 12)
            {
                step = -1;
                Write();
                Mark();
            }
        }
        static string F(double v) => v.ToString("0.##", inv);
        static float Pct(List<float> s, float q) => s.Count == 0 ? 0 : s[Mathf.Clamp((int)(s.Count * q), 0, s.Count - 1)];
        static void Probe(int k)
        {
            var G = Game.I;
            switch (k)
            {
                case 0:
                {
                    int frames = Time.frameCount - f0;
                    row["wall"] = F(wall.Elapsed.TotalSeconds);
                    row["gt"] = F(G ? G.PlayTime : 0);
                    row["zone"] = (G ? G.Zone : -1).ToString(inv);
                    row["frames"] = frames.ToString(inv);
                    win.Clear();
                    wcpu.Clear();
                    if (FrameTrace.On)
                        for (int i = tf0; i < FrameTrace.Frames - 1; i++)
                        {
                            win.Add(FrameTrace.Ms(i));
                            wcpu.Add(FrameTrace.Cpu(i));
                        }
                    else win.AddRange(dts);
                    win.Sort();
                    wcpu.Sort();
                    row["ms_med"] = F(Pct(win, .5f));
                    row["ms_p99"] = F(Pct(win, .99f));
                    row["ms_max"] = F(win.Count > 0 ? win[win.Count - 1] : 0);
                    row["cpu_med"] = F(Pct(wcpu, .5f));
                    row["cpu_p99"] = F(Pct(wcpu, .99f));
                    row["cpu_max"] = F(wcpu.Count > 0 ? wcpu[wcpu.Count - 1] : 0);
                    var pr = Process.GetCurrentProcess();
                    row["proc_ms_frame"] = F((pr.TotalProcessorTime.TotalMilliseconds - proc0) / Mathf.Max(1, frames));
                    long rss = 0;
                    try { rss = pr.WorkingSet64; }
                    catch { }
                    row["rss_mb"] = F(rss / 1048576.0);
                    int gc = GC.CollectionCount(0);
                    row["gc"] = (gc - gc0).ToString(inv);
                    row["gc_total"] = gc.ToString(inv);
                    break;
                }
                case 1:
                    row["mono_used_mb"] = F(Profiler.GetMonoUsedSizeLong() / 1048576.0);
                    row["mono_heap_mb"] = F(Profiler.GetMonoHeapSizeLong() / 1048576.0);
                    row["gc_mem_mb"] = F(GC.GetTotalMemory(false) / 1048576.0);
                    row["native_mb"] = F(Profiler.GetTotalAllocatedMemoryLong() / 1048576.0);
                    row["reserved_mb"] = F(Profiler.GetTotalReservedMemoryLong() / 1048576.0);
                    row["gfx_mb"] = F(Profiler.GetAllocatedMemoryForGraphicsDriver() / 1048576.0);
                    break;
                case 2:
                    row["transforms"] = UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None).Length.ToString(inv);
                    break;
                case 3:
                    row["transforms_all"] = UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None).Length.ToString(inv);
                    break;
                case 4:
                    row["meshes"] = Resources.FindObjectsOfTypeAll<Mesh>().Length.ToString(inv);
                    row["clips"] = Resources.FindObjectsOfTypeAll<AudioClip>().Length.ToString(inv);
                    break;
                case 5:
                    row["materials"] = Resources.FindObjectsOfTypeAll<Material>().Length.ToString(inv);
                    break;
                case 6:
                    row["textures"] = Resources.FindObjectsOfTypeAll<Texture>().Length.ToString(inv);
                    row["rendertex"] = Resources.FindObjectsOfTypeAll<RenderTexture>().Length.ToString(inv);
                    break;
                case 7:
                {
                    int fixedN = 0;
                    foreach (var r in Robot.All)
                        if (r && r.Fixed) fixedN++;
                    row["robots"] = fixedN.ToString(inv);
                    row["crates"] = Crate.All.Count.ToString(inv);
                    row["mandrakes"] = Mandrake.All.Count.ToString(inv);
                    row["flags"] = (G ? G.Flags.Count : 0).ToString(inv);
                    row["cine"] = Cine.Playing ? "1" : "0";
                    row["scene"] = Scenes.Busy ? "1" : "0";
                    int loose = 0;
                    var B = G ? G.Beets : null;
                    if (B != null)
                        for (int i = 0; i < B.N; i++)
                            if (B.State[i] == BeetState.Loose)
                                loose++;
                    row["flying"] = (B != null ? B.Flying : 0).ToString(inv);
                    row["loose"] = loose.ToString(inv);
                    row["drawn"] = (B != null ? B.Drawn : 0).ToString(inv);
                    break;
                }
                case 8:
                {
                    int sys = 0, parts = 0;
                    foreach (var ps in UnityEngine.Object.FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None))
                    {
                        sys++;
                        parts += ps.particleCount;
                    }
                    row["psys"] = sys.ToString(inv);
                    row["particles"] = parts.ToString(inv);
                    break;
                }
                case 9:
                {
                    int all = 0, playing = 0;
                    foreach (var s in UnityEngine.Object.FindObjectsByType<AudioSource>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    {
                        all++;
                        if (s.isPlaying) playing++;
                    }
                    row["audio"] = all.ToString(inv);
                    row["audio_playing"] = playing.ToString(inv);
                    row["lights"] = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Length.ToString(inv);
                    break;
                }
                case 10:
                {
                    int all = 0, awake = 0;
                    foreach (var b in UnityEngine.Object.FindObjectsByType<Rigidbody>(FindObjectsSortMode.None))
                    {
                        all++;
                        if (!b.IsSleeping()) awake++;
                    }
                    row["bodies"] = all.ToString(inv);
                    row["bodies_awake"] = awake.ToString(inv);
                    break;
                }
                case 11:
                {
                    int n = 0;
                    foreach (var d in UnityEngine.Object.FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
                        if (d.rootVisualElement != null)
                            n += Count(d.rootVisualElement);
                    row["ui_elements"] = n.ToString(inv);
                    break;
                }
            }
        }
        static int Count(VisualElement e)
        {
            int n = 1;
            for (int i = 0; i < e.hierarchy.childCount; i++) n += Count(e.hierarchy[i]);
            return n;
        }
        static void Write()
        {
            var sb = new System.Text.StringBuilder();
            for (int i = 0; i < cols.Length; i++)
            {
                if (i > 0) sb.Append(',');
                sb.Append(row.TryGetValue(cols[i], out var v) ? v : "");
            }
            sb.Append('\n');
            try { File.AppendAllText(path, sb.ToString()); }
            catch (Exception e) { Debug.LogWarning("BEETS soak write: " + e.Message); }
            row.Clear();
        }
    }
}
