using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane U (round 5): the settings that decide how soon the game answers the hands. <c>-oldfeel</c> puts back the
    /// round-4 behaviour for A/B runs in one build; <c>-queue N</c> forces the frame queue depth.
    /// </summary>
    public static class Feel
    {
        static int old = -1, queueArg = -2;
        public static bool Old
        {
            get {
                if (old < 0) old = Arg("-oldfeel") ? 1 : 0;
                return old == 1;
            }
        }
        /// <summary>How fast the walk reaches the stick's speed on the ground (1/s): 63% in 1/Ground s.</summary>
        public static float Ground => Old ? 12 : 16;

        /// <summary>Frames the CPU may get ahead of the display; -1 leaves Unity's default (2). Measured in round 5 (a
        /// window on a Mac, screen-recorded): 1 instead of 2 changed nothing (32.0 vs 32.9 ms input to picture with vsync,
        /// 28.6 vs 27.1 without), as a light frame never fills the queue, while it could cost frame rate on a slow GPU.
        /// So the default stays; <c>-queue N</c> is there to try it on other machines.</summary>
        public static int Queue
        {
            get {
                if (queueArg == -2)
                {
                    queueArg = -1;
                    var a = System.Environment.GetCommandLineArgs();
                    int i = System.Array.IndexOf(a, "-queue");
                    if (i >= 0 && i + 1 < a.Length && int.TryParse(a[i + 1], out int q)) queueArg = q;
                }
                if (queueArg > 0) return queueArg;
                return -1;
            }
        }
        /// <summary>Once a frame (Player.Update): a quality change may reset the queue depth.</summary>
        public static void Frame()
        {
            int q = Queue;
            if (q > 0 && QualitySettings.maxQueuedFrames != q) QualitySettings.maxQueuedFrames = q;
        }
        static bool Arg(string n) => System.Array.IndexOf(System.Environment.GetCommandLineArgs(), n) >= 0;
    }
}
