using System;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane V: the harness's command line (AutoTest, FarmBot, FrameTrace). A browser has none, so on the web the page's
    /// query stands in: index.html?play=10&amp;trace&amp;quality=1 reads as "-play 10 -trace -quality 1".
    /// </summary>
    public static class WebArgs
    {
        static string[] all;
        public static string[] Get()
        {
            if (all != null) return all;
            var a = new List<string>(Environment.GetCommandLineArgs());
            string u = Application.platform == RuntimePlatform.WebGLPlayer ? Application.absoluteURL : null;
            int q = u?.IndexOf('?') ?? -1;
            if (q >= 0)
                foreach (string kv in u.Substring(q + 1).Split('#')[0].Split('&'))
                {
                    if (kv.Length == 0) continue;
                    int e = kv.IndexOf('=');
                    a.Add("-" + Uri.UnescapeDataString(e < 0 ? kv : kv.Substring(0, e)));
                    if (e >= 0) a.Add(Uri.UnescapeDataString(kv.Substring(e + 1).Replace('+', ' ')));
                }
            return all = a.ToArray();
        }
    }
}
