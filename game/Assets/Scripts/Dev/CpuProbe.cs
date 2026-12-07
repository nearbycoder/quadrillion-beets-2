using System;
using System.Diagnostics;
using System.Globalization;
using System.Text;
using UnityEngine;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;
using Debug = UnityEngine.Debug;

namespace Beets
{
    /// <summary>
    /// Lane AB dev tool. "-cpuprobe [frames]": stopwatch totals of the late game's hot spots (robots, flung beets, drawing the
    /// beets, crates, the economy's per-frame work) and of the whole main-thread frame, logged as mean ms a frame over each
    /// window (default 900 frames) with what was in the world. Works in a release build (a profiler capture needs a dev one).
    /// Off, each hook is one bool test. "-loopprobe" (with it) also times every system of Unity's player loop (physics,
    /// renderers, UI, audio, particles, each script phase...) and logs the ten that cost most, as mean ms a frame.
    /// </summary>
    public static class CpuProbe
    {
        public const int Robots = 0, BeetSim = 1, BeetDraw = 2, Crates = 3, Game = 4, Nav = 5, Upload = 6, Pick = 7, Vis = 8, Submit = 9, K = 10;
        static readonly string[] names = { "robots", "beetsim", "beetdraw", "crates", "game", "nav", "(upload", "pick", "vis", "submit)" };
        /// <summary>Counters (per frame in the log): GPU upload calls and 256-beet blocks for the beets.</summary>
        public const int Calls = 0, Blocks = 1;
        static readonly long[] cnt = new long[2];
        public static void Count(int k, int n)
        {
            if (On) cnt[k] += n;
        }
        public static bool On;
        static readonly long[] acc = new long[K];
        /// <summary>Lane AC: DeepTrace reads the running totals frame by frame (ticks) and the names.</summary>
        public static long Acc(int k) => acc[k];
        public static string Name(int k) => names[k].Trim('(', ')');
        static long frameT0, frameAcc, frameMax;
        static int physOn;
        static int frames, window = 900;
        static readonly double tick = 1000.0 / Stopwatch.Frequency;
        /// <summary>"-pickab": BeetWorld.PickMode goes 0, 1, 2, 0... a window each (the line says which), for an in-run A/B.</summary>
        static bool pickAb;

        public static long Now => On ? Stopwatch.GetTimestamp() : 0;
        public static void Add(int k, long t0)
        {
            if (On) acc[k] += Stopwatch.GetTimestamp() - t0;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = WebArgs.Get();
            int i = Array.IndexOf(a, "-cpuprobe");
            if (i < 0 && Environment.GetEnvironmentVariable("BEETS_cpuprobe") == null) return;
            if (i >= 0 && i + 1 < a.Length && int.TryParse(a[i + 1], out int w) && w > 0) window = w;
            int pm = Array.IndexOf(a, "-pick");
            if (pm >= 0 && pm + 1 < a.Length && int.TryParse(a[pm + 1], out int mode)) BeetWorld.PickMode = mode;
            pickAb = Array.IndexOf(a, "-pickab") >= 0;
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            for (int s = 0; s < loop.subSystemList.Length; s++)
            {
                var t = loop.subSystemList[s].type;
                if (t != typeof(Initialization) && t != typeof(PostLateUpdate)) continue;
                var subs = new System.Collections.Generic.List<PlayerLoopSystem>(loop.subSystemList[s].subSystemList);
                var me = new PlayerLoopSystem { type = typeof(CpuProbe), updateDelegate = t == typeof(Initialization) ? Begin : End };
                if (t == typeof(Initialization)) subs.Insert(0, me);
                else subs.Add(me);
                loop.subSystemList[s].subSystemList = subs.ToArray();
            }
            if (Array.IndexOf(a, "-loopprobe") >= 0) Wrap(ref loop);
            PlayerLoop.SetPlayerLoop(loop);
            On = true;
            Debug.Log($"BEETS cpuprobe on, window {window} frames");
        }
        // ---- every player-loop system: a hook before each one, so the time to the next hook is that system's ----
        static string[] sysName;
        static long[] sysAcc;
        static int sysNow = -1;
        static long sysAt;
        static void Wrap(ref PlayerLoopSystem loop)
        {
            var names = new System.Collections.Generic.List<string>();
            for (int s = 0; s < loop.subSystemList.Length; s++)
            {
                var phase = loop.subSystemList[s];
                var subs = new System.Collections.Generic.List<PlayerLoopSystem>();
                foreach (var sub in phase.subSystemList ?? new PlayerLoopSystem[0])
                {
                    int id = names.Count;
                    names.Add(phase.type.Name + "." + (sub.type != null ? sub.type.Name : "?"));
                    subs.Add(new PlayerLoopSystem { type = typeof(CpuProbe), updateDelegate = () => Mark(id) });
                    subs.Add(sub);
                }
                int end = names.Count; // the gap after a phase's last system, to the next phase
                names.Add(phase.type.Name + ".(end)");
                subs.Add(new PlayerLoopSystem { type = typeof(CpuProbe), updateDelegate = () => Mark(end) });
                loop.subSystemList[s].subSystemList = subs.ToArray();
            }
            sysName = names.ToArray();
            sysAcc = new long[sysName.Length];
        }
        static void Mark(int id)
        {
            long now = Stopwatch.GetTimestamp();
            if (sysNow >= 0) sysAcc[sysNow] += now - sysAt;
            sysNow = id;
            sysAt = now;
        }
        static void Begin() => frameT0 = Stopwatch.GetTimestamp();
        static void End()
        {
            long d = Stopwatch.GetTimestamp() - frameT0;
            frameAcc += d;
            frameMax = Math.Max(frameMax, d);
            if (!PhysIdle.Idle) physOn++;
            if (++frames < window) return;
            var G = Beets.Game.I;
            var inv = CultureInfo.InvariantCulture;
            var sb = new StringBuilder("BEETS cpuprobe ");
            sb.Append(G ? $"gt {G.PlayTime:0} zone {G.Zone} " : "").Append($"pick {BeetWorld.PickMode} ").Append(string.Format(inv, "frame {0:0.00} max {1:0.0} |", frameAcc * tick / frames, frameMax * tick));
            for (int k = 0; k < K; k++) sb.Append(string.Format(inv, " {0} {1:0.000}", names[k], acc[k] * tick / frames));
            sb.Append(string.Format(inv, " | uploads {0:0.0} calls {1:0.0} blocks a frame", cnt[Calls] / (double)frames, cnt[Blocks] / (double)frames));
            Array.Clear(cnt, 0, cnt.Length);
            sb.Append($" | physics stepping {physOn * 100 / Math.Max(1, frames)}% of frames");
            physOn = 0;
            int fixedN = 0, moving = 0;
            foreach (var r in Robot.All)
                if (r.Fixed)
                {
                    fixedN++;
                    if (r.Moving) moving++;
                }
            sb.Append($" | robots {fixedN} ({moving} moving) crates {Crate.All.Count} flying {(G ? G.Beets.Flying : 0)} drawn {(G ? G.Beets.Drawn : 0)} bag {(G ? G.BagCount : 0)}");
            Debug.Log(sb.ToString());
            if (sysAcc != null)
            {
                var order = new int[sysAcc.Length];
                for (int k = 0; k < order.Length; k++) order[k] = k;
                Array.Sort(order, (x, y) => sysAcc[y].CompareTo(sysAcc[x]));
                var lb = new StringBuilder("BEETS loopprobe");
                for (int k = 0; k < 14 && k < order.Length; k++)
                    lb.Append(string.Format(inv, " | {0} {1:0.000}", sysName[order[k]], sysAcc[order[k]] * tick / frames));
                Debug.Log(lb.ToString());
                Array.Clear(sysAcc, 0, sysAcc.Length);
            }
            Array.Clear(acc, 0, K);
            if (pickAb) BeetWorld.PickMode = (BeetWorld.PickMode + 1) % 3;
            frames = 0;
            frameAcc = frameMax = 0;
        }
    }
}
