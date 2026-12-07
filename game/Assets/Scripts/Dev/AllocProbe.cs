using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;
using UnityEngine.Profiling;

namespace Beets
{
    /// <summary>
    /// Lane X dev tool. "-allocprobe" in a development build: records the profiler with managed allocation callstacks to
    /// &lt;out&gt;/alloc_N.raw in windows of 300 frames every 3000 frames (a whole run would be gigabytes). Read them with
    /// Editor/AllocDump.cs: every GC.Alloc on the main thread, by the script method and call stack that made it.
    /// A static class on the player loop (no scene object), so it adds nothing to a release build's frame.
    /// </summary>
    public static class AllocProbe
    {
        const int Every = 3000, Len = 300;
        static string outDir;
        static int frame, window;
        static bool on;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = Environment.GetCommandLineArgs();
            if (Array.IndexOf(a, "-allocprobe") < 0 || !Debug.isDebugBuild) return;
            int o = Array.IndexOf(a, "-out");
            outDir = o >= 0 && o + 1 < a.Length ? a[o + 1] : ".";
            Directory.CreateDirectory(outDir);
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                if (loop.subSystemList[i].type != typeof(Initialization)) continue;
                var subs = new List<PlayerLoopSystem>(loop.subSystemList[i].subSystemList);
                subs.Insert(0, new PlayerLoopSystem { type = typeof(AllocProbe), updateDelegate = Tick });
                loop.subSystemList[i].subSystemList = subs.ToArray();
            }
            PlayerLoop.SetPlayerLoop(loop);
            Profiler.maxUsedMemory = 256 << 20;
            Debug.Log("BEETS allocprobe on -> " + outDir);
        }

        static void Tick()
        {
            int f = frame++;
            if (f < 200) return; // skip start-up
            int k = (f - 200) % Every;
            if (k == 0 && !on)
            {
                Profiler.logFile = Path.Combine(outDir, "alloc_" + window++);
                Profiler.enableBinaryLog = true;
                Profiler.enableAllocationCallstacks = true;
                Profiler.enabled = true;
                on = true;
            }
            else if (k == Len && on)
            {
                Profiler.enabled = false;
                Profiler.enableBinaryLog = false;
                Profiler.logFile = "";
                on = false;
            }
        }
    }
}
