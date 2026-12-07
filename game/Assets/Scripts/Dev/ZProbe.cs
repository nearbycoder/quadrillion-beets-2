using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace Beets
{
    /// <summary>
    /// Lane Z dev tool. <c>-zprobe hz</c> (a window, at the title once the warm-up is done): for each way of pacing
    /// (vSyncCount 0/1/2 with and without a frame-rate target, and the game's own two "Frame rate" choices) it times
    /// 360 frames from one Update to the next and logs the spread and how many land on each refresh of the screen.
    /// Then quits.
    /// </summary>
    [DefaultExecutionOrder(-32000)]
    public class ZProbe : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = WebArgs.Get();
            int i = Array.IndexOf(a, "-zprobe");
            if (i < 0 || i + 1 >= a.Length) return;
            new GameObject("ZProbe").AddComponent<ZProbe>().mode = a[i + 1];
        }
        string mode;
        readonly Stopwatch sw = Stopwatch.StartNew();
        double last;
        readonly List<float> gaps = new List<float>();
        bool rec;
        void Update()
        {
            double now = sw.Elapsed.TotalMilliseconds;
            if (rec) gaps.Add((float)(now - last));
            last = now;
        }
        IEnumerator Start()
        {
            while (!Game.I || Prewarm.Busy || Time.realtimeSinceStartup < 6) yield return null;
            if (mode.Contains("hz")) yield return Hz();
            Debug.Log("BEETS zprobe done");
            Application.Quit();
        }
        IEnumerator Hz()
        {
            float hz = (float)Screen.currentResolution.refreshRateRatio.value;
            Debug.Log($"BEETS zprobe hz screen {hz:0.##} Hz, {Screen.fullScreenMode} {Screen.width}x{Screen.height}");
            var cfg = new (string name, int vs, int fps, int rate)[]
            {
                ("vsync1", 1, -1, -1), ("vsync2", 2, -1, -1), ("vsync1 t60", 1, 60, -1), ("vsync0 t60", 0, 60, -1),
                ("vsync0 t120", 0, 120, -1), ("vsync0", 0, -1, -1), ("game rate 0 (full)", 0, 0, 0), ("game rate 1 (half)", 0, 0, 1)
            };
            var rate = typeof(Settings).GetMethod("Rate", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static);
            foreach (var c in cfg)
            {
                if (c.rate >= 0) rate.Invoke(null, new object[] { c.rate });
                else
                {
                    QualitySettings.vSyncCount = c.vs;
                    Application.targetFrameRate = c.fps;
                }
                yield return new WaitForSecondsRealtime(1);
                gaps.Clear();
                rec = true;
                while (gaps.Count < 360) yield return null;
                rec = false;
                var s = new List<float>(gaps);
                s.Sort();
                float per = 1000f / hz;
                var b = new int[6];
                foreach (var g in s) b[Mathf.Clamp(Mathf.RoundToInt(g / per), 0, 5)]++;
                Debug.Log($"BEETS zprobe hz {c.name} (vsync {QualitySettings.vSyncCount} target {Application.targetFrameRate}): " +
                          $"p10 {s[36]:0.00} p50 {s[180]:0.00} p90 {s[324]:0.00} p99 {s[356]:0.00} ms; refreshes 1/2/3/4+: {b[1]} {b[2]} {b[3]} {b[4] + b[5]} (0: {b[0]})");
            }
            rate.Invoke(null, new object[] { 0 });
        }
    }
}
