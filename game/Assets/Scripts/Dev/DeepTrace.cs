using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using UnityEngine.LowLevel;
using Unity.Profiling;
using Unity.Profiling.LowLevel.Unsafe;
using Debug = UnityEngine.Debug;

namespace Beets
{
    /// <summary>
    /// Lane AC dev tool, part of FrameTrace ("-trace"). Every traced frame also gets the main thread's own CPU time
    /// (tcpu: what it really ran, so a frame whose wall time is far above it was waiting or descheduled by the OS),
    /// the process's page faults that hit the disk (mflt) and its involuntary context switches (ivcsw).
    /// "-deeptrace [ms]" also times every system of Unity's player loop, each frame, wall and thread CPU, and labels any
    /// frame whose main thread took over [ms] (default 8) with the three slowest ("deep Update.ScriptRunBehaviourUpdate
    /// 21.3/21.0"). In a development build "-deepprof" also records every profiler marker on the main thread and labels
    /// such a frame with the 16 that took longest (markers nest, so a parent and its children both appear).
    /// </summary>
    public static class DeepTrace
    {
#if UNITY_STANDALONE_OSX || UNITY_EDITOR_OSX || UNITY_IOS
        const string Lib = "/usr/lib/libSystem.B.dylib";
        [DllImport(Lib)] static extern ulong clock_gettime_nsec_np(int clock);
        [DllImport(Lib)] static extern int getrusage(int who, long[] usage);
        const int ThreadCpu = 16; // CLOCK_THREAD_CPUTIME_ID on Darwin
        static bool native = true;
#else
        static ulong clock_gettime_nsec_np(int clock) => 0;
        static int getrusage(int who, long[] usage) => -1;
        const int ThreadCpu = 16;
        static bool native = false;
#endif
        /// <summary>Main-thread CPU ms so far (0 where the platform has no such clock).</summary>
        public static double ThreadMs()
        {
            if (!native) return 0;
            try
            {
                return clock_gettime_nsec_np(ThreadCpu) * 1e-6;
            }
            catch (Exception)
            {
                native = false;
                return 0;
            }
        }
        // struct rusage on 64-bit Darwin: two timevals (2 longs each), then 14 longs; ru_majflt is the 6th, ru_nivcsw the 14th
        static readonly long[] ru = new long[18];
        static long fltWas, ivWas;
        static void Usage(out long flt, out long iv)
        {
            flt = iv = 0;
            if (!native) return;
            try
            {
                if (getrusage(0, ru) != 0) return;
            }
            catch (Exception)
            {
                native = false;
                return;
            }
            flt = ru[9];
            iv = ru[17];
        }

        static double t0Cpu;
        public static void FrameStart() => t0Cpu = ThreadMs();
        /// <summary>The frame's thread CPU ms, disk page faults and involuntary switches.</summary>
        public static void FrameEnd(out float tcpu, out int flt, out int ivcsw)
        {
            tcpu = (float)(ThreadMs() - t0Cpu);
            Usage(out long f, out long iv);
            flt = (int)(f - fltWas);
            ivcsw = (int)(iv - ivWas);
            fltWas = f;
            ivWas = iv;
        }

        // ---- named sections of the game's own code (and CpuProbe's), timed only with -deeptrace ----
        public static bool Sections;
        /// <summary>A start time for Sec (0 and no clock read when not tracing deep).</summary>
        public static long T0 => Sections ? Stopwatch.GetTimestamp() : 0;
        static readonly Dictionary<string, int> secId = new Dictionary<string, int>();
        static readonly List<string> secName = new List<string>();
        static double[] secNow = new double[64], secSum = new double[64], secMax = new double[64];
        static readonly double tick = 1000.0 / Stopwatch.Frequency;
        /// <summary>Add the time since t0 (from T0) to the named section this frame.</summary>
        public static void Sec(string name, long t0)
        {
            if (!Sections || t0 == 0) return;
            double d = (Stopwatch.GetTimestamp() - t0) * tick;
            if (!secId.TryGetValue(name, out int k))
            {
                k = secName.Count;
                if (k >= secNow.Length) return;
                secId[name] = k;
                secName.Add(name);
            }
            secNow[k] += d;
        }
        static readonly long[] probeWas = new long[CpuProbe.K];
        static int secFrames;

        // ---- every player-loop system ----
        public static bool Loop { get; private set; }
        static float limit = 8;
        static string[] sysName;
        static double[] sysWall, sysCpu;
        static int sysNow = -1;
        static double atWall, atCpu;
        static readonly Stopwatch sw = Stopwatch.StartNew();

        /// <summary>Called by FrameTrace.Boot before it sets the loop.</summary>
        public static void Boot(ref PlayerLoopSystem loop, string[] a)
        {
            int i = Array.IndexOf(a, "-deeptrace");
            if (i < 0) return;
            if (i + 1 < a.Length && float.TryParse(a[i + 1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float v) && v > 0) limit = v;
            Loop = true;
            Sections = true;
            CpuProbe.On = true; // its hooks (robots, beets, nav, the economy) count without its own windows
            var names = new List<string>();
            for (int s = 0; s < loop.subSystemList.Length; s++)
            {
                var phase = loop.subSystemList[s];
                var subs = new List<PlayerLoopSystem>();
                foreach (var sub in phase.subSystemList ?? new PlayerLoopSystem[0])
                {
                    int id = names.Count;
                    names.Add(phase.type.Name + "." + (sub.type != null ? sub.type.Name : "?"));
                    subs.Add(new PlayerLoopSystem { type = typeof(DeepTrace), updateDelegate = () => Mark(id) });
                    subs.Add(sub);
                }
                int end = names.Count;
                names.Add(phase.type.Name + ".(end)");
                subs.Add(new PlayerLoopSystem { type = typeof(DeepTrace), updateDelegate = () => Mark(end) });
                loop.subSystemList[s].subSystemList = subs.ToArray();
            }
            sysName = names.ToArray();
            uiId = names.IndexOf("PreLateUpdate.UIElementsUpdatePanels");
            sysWall = new double[sysName.Length];
            sysCpu = new double[sysName.Length];
#if DEVELOPMENT_BUILD
            if (Array.IndexOf(a, "-deepprof") >= 0) RecScan();
#endif
            Debug.Log($"BEETS deeptrace on: {sysName.Length} loop systems, label frames over {limit} ms");
        }
        // ---- was the GPU still on the last frame when the UI update started? (a request queued at the end of each frame) ----
        static int uiId = -1;
        static UnityEngine.Rendering.AsyncGPUReadbackRequest req;
        static bool reqOn, busyAtUi;
        static UnityEngine.RenderTexture probeRt;
        static void Mark(int id)
        {
            if (id == uiId && reqOn)
            {
                req.Update();
                busyAtUi = !req.done;
            }
            double w = sw.Elapsed.TotalMilliseconds, c = ThreadMs();
            if (sysNow >= 0)
            {
                sysWall[sysNow] += w - atWall;
                sysCpu[sysNow] += c - atCpu;
            }
            sysNow = id;
            atWall = w;
            atCpu = c;
        }
        static bool spikeWas;
        static int spikeFrame;
        /// <summary>At the end of a traced frame: label it if it was slow; returns a label for an earlier frame (the
        /// profiler's numbers for a frame are read a frame later), or null.</summary>
        public static string End(int frame, float cpu, StringBuilder note, out int forFrame)
        {
            forFrame = -1;
            string late = null;
            if (!Loop) return null;
            Mark(sysNow >= 0 ? sysNow : 0); // close the running system
            sysNow = -1;
#if DEVELOPMENT_BUILD
            if (recs != null)
            {
                if (spikeWas)
                {
                    late = RecTop();
                    forFrame = spikeFrame;
                }
                // a marker that did not run in a frame keeps its last sample: clear them all, so a sample means "this frame"
                foreach (var r in recs) r.Reset();
                if (++scanAt % 1800 == 0) RecScan();
            }
#endif
            for (int k = 0; k < CpuProbe.K; k++)
            {
                long v = CpuProbe.Acc(k), d = v - probeWas[k];
                probeWas[k] = v;
                Sec(CpuProbe.Name(k), d > 0 ? Stopwatch.GetTimestamp() - d : 0);
            }
            secFrames++;
            spikeWas = cpu > limit;
            spikeFrame = frame;
            if (spikeWas)
            {
                if (note.Length > 0) note.Append(" | ");
                note.Append("deep");
                for (int k = 0; k < 3; k++)
                {
                    int w = -1;
                    for (int j = 0; j < sysWall.Length; j++)
                        if (sysWall[j] >= 0 && (w < 0 || sysWall[j] > sysWall[w])) w = j;
                    if (w < 0 || sysWall[w] < .3) break;
                    note.Append(' ').Append(sysName[w]).Append(' ').Append(sysWall[w].ToString("0.0")).Append('/').Append(sysCpu[w].ToString("0.0"));
                    sysWall[w] = -1;
                }
                if (reqOn) note.Append(busyAtUi ? " | gpu busy at ui" : " | gpu idle at ui");
                for (int k = 0; k < secName.Count; k++)
                    if (secNow[k] >= .3)
                        note.Append(" | ").Append(secName[k]).Append(' ').Append(secNow[k].ToString("0.0"));
            }
            for (int k = 0; k < secName.Count; k++)
            {
                secSum[k] += secNow[k];
                if (secNow[k] > secMax[k]) secMax[k] = secNow[k];
                secNow[k] = 0;
            }
            Array.Clear(sysWall, 0, sysWall.Length);
            Array.Clear(sysCpu, 0, sysCpu.Length);
            if (UnityEngine.SystemInfo.supportsAsyncGPUReadback)
            {
                if (!probeRt)
                {
                    probeRt = new UnityEngine.RenderTexture(4, 4, 0);
                    probeRt.Create();
                }
                if (!reqOn || req.done) req = UnityEngine.Rendering.AsyncGPUReadback.Request(probeRt);
                reqOn = true;
            }
            return late;
        }

        /// <summary>The sections' mean and max ms a frame over the run (FrameTrace's summary).</summary>
        public static void Summary()
        {
            if (!Sections || secFrames == 0) return;
            var sb = new StringBuilder("BEETS deeptrace sections (mean/max ms a frame):");
            for (int k = 0; k < secName.Count; k++)
                sb.Append(" | ").Append(secName[k]).Append(' ').Append((secSum[k] / secFrames).ToString("0.000")).Append('/').Append(secMax[k].ToString("0.0"));
            Debug.Log(sb.ToString());
        }

#if DEVELOPMENT_BUILD
        // ---- every profiler marker (development builds only) ----
        static List<ProfilerRecorder> recs;
        static readonly List<string> recName = new List<string>();
        static readonly HashSet<string> recSeen = new HashSet<string>();
        static int scanAt;
        static void RecScan()
        {
            recs ??= new List<ProfilerRecorder>();
            var hs = new List<ProfilerRecorderHandle>();
            ProfilerRecorderHandle.GetAvailable(hs);
            int added = 0;
            foreach (var h in hs)
            {
                if (recs.Count >= 6000) break;
                var d = ProfilerRecorderHandle.GetDescription(h);
                if (d.UnitType != ProfilerMarkerDataUnit.TimeNanoseconds || !recSeen.Add(d.Name)) continue;
                try
                {
                    var r = new ProfilerRecorder(d.Category, d.Name, 1,
                                                 ProfilerRecorderOptions.CollectOnlyOnCurrentThread | ProfilerRecorderOptions.SumAllSamplesInFrame |
                                                 ProfilerRecorderOptions.StartImmediately);
                    recs.Add(r);
                    recName.Add(d.Name);
                    added++;
                }
                catch (Exception)
                {
                }
            }
            if (added > 0) Debug.Log($"BEETS deepprof recording {recs.Count} markers (+{added})");
        }
        static readonly List<(long ns, int k)> top = new List<(long, int)>();
        static string RecTop()
        {
            top.Clear();
            for (int k = 0; k < recs.Count; k++)
            {
                var r = recs[k];
                if (!r.Valid || r.Count == 0) continue;
                long v = r.LastValue;
                if (v > 300000) top.Add((v, k));
            }
            top.Sort((x, y) => y.ns.CompareTo(x.ns));
            var sb = new StringBuilder("prof");
            for (int j = 0; j < top.Count && j < 16; j++) sb.Append(' ').Append(recName[top[j].k]).Append(' ').Append((top[j].ns * 1e-6).ToString("0.0"));
            return sb.ToString();
        }
#endif
    }
}
