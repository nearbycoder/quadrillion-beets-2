using System;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane Z dev tool: a browser player never quits, so FrameTrace's summary (median, p99, GC and the worst frames with
    /// their labels) never reaches the console. With "?trace" on the web this object waits for the page to call
    /// <c>unityInstance.SendMessage("BeetsDump", "Dump")</c> and logs that summary then (also writes trace.csv to the
    /// player's own file system, which the page can't read).
    /// </summary>
    public class WebDump : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Application.platform != RuntimePlatform.WebGLPlayer || Array.IndexOf(WebArgs.Get(), "-trace") < 0) return;
            var g = new GameObject("BeetsDump");
            DontDestroyOnLoad(g);
            g.AddComponent<WebDump>();
        }
        public void Dump()
        {
            var m = typeof(FrameTrace).GetMethod("Dump", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static);
            if (m == null) Debug.LogWarning("BEETS webdump: no FrameTrace.Dump");
            else m.Invoke(null, null);
        }
    }
}
