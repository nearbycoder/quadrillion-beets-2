using UnityEngine;
using UnityEngine.Scripting;

namespace Beets
{
    /// <summary>
    /// Lane Z (round 6): no garbage collections during play. A 30-minute run made 10-15 MB of garbage after rounds 5-6
    /// (the per-frame sources are nearly gone; what is left comes in lumps: the minute's autosave ~100 KB, a story moment's
    /// talk, voice and cutscene 0.3-1.7 MB), and Mono collected each time ~10 MB had built up: twice in play.
    /// So during play the collector runs only when told (GarbageCollector.Mode.Manual): in full at moments nobody sees
    /// (the dip to plum leaving the title, a fade to black: Hud.Fade), and, if garbage still reaches the budget (an hour or
    /// more of play without a fade), a slice of 1 ms a frame (incremental) until it is done, never one long stop.
    /// Not in the editor or on the web (there the collector only runs between frames anyway). "-gcauto" keeps Unity's own.
    /// </summary>
    public static class Garbage
    {
        static long mark;
        static bool slicing;
        static int frame;
        /// <summary>Managed growth allowed before the collector is started anyway (phones have less memory to spare).</summary>
        static long Budget => Application.isMobilePlatform ? 24L << 20 : 64L << 20;
        static bool Supported => !Application.isEditor && Application.platform != RuntimePlatform.WebGLPlayer &&
                                 System.Array.IndexOf(WebArgs.Get(), "-gcauto") < 0;

        /// <summary>The start of play, under the fade: collect everything the title, the warm-up and the loading left,
        /// and from here on collect only when told.</summary>
        public static void Begin()
        {
            System.GC.Collect();
            mark = System.GC.GetTotalMemory(false);
            slicing = false;
            if (Supported && GarbageCollector.GCMode != GarbageCollector.Mode.Manual) GarbageCollector.GCMode = GarbageCollector.Mode.Manual;
        }
        /// <summary>A moment nobody sees (the screen is black): collect if there is anything worth it (4 MB).</summary>
        public static void Unseen()
        {
            if (GarbageCollector.GCMode != GarbageCollector.Mode.Manual) return;
            if (System.GC.GetTotalMemory(false) - mark < 4L << 20) return;
            System.GC.Collect();
            mark = System.GC.GetTotalMemory(false);
            slicing = false;
        }
        /// <summary>Every frame (Menus.Update): past the budget, collect a millisecond a frame until done.</summary>
        public static void Tick()
        {
            if (GarbageCollector.GCMode != GarbageCollector.Mode.Manual) return;
            if (slicing)
            {
                if (GarbageCollector.CollectIncremental(1000000)) return; // nanoseconds; true: more to do
                slicing = false;
                mark = System.GC.GetTotalMemory(false);
                return;
            }
            if ((++frame & 31) != 0) return;
            if (System.GC.GetTotalMemory(false) - mark > Budget) slicing = true;
        }
    }
}
