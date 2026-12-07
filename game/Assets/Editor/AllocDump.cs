using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor.Profiling;
using UnityEditorInternal;
using UnityEngine;

namespace Beets.EditorTools
{
    /// <summary>Lane X: -executeMethod Beets.EditorTools.AllocDump.Run -allocdir &lt;dir&gt; : reads alloc_*.raw (AllocProbe)
    /// and writes &lt;dir&gt;/alloc.txt, every main-thread GC.Alloc grouped by marker path and managed call stack.</summary>
    public static class AllocDump
    {
        class Agg { public long bytes; public int n; public HashSet<int> frames = new HashSet<int>(); public string sample; }

        public static void Run()
        {
            var a = System.Environment.GetCommandLineArgs();
            string dir = a[System.Array.IndexOf(a, "-allocdir") + 1];
            var byKey = new Dictionary<string, Agg>();
            var byMarker = new Dictionary<string, Agg>();
            int frames = 0, fileN = 0;
            long total = 0;
            var cs = new List<ulong>();
            var stackI = new List<int>();
            var rem = new List<int>();
            var methodCache = new Dictionary<ulong, string>();
            var timeBy = new Dictionary<string, double>();
            var files = Directory.GetFiles(dir, "alloc_*").Where(f => !f.EndsWith(".txt")).OrderBy(f => f).ToArray();
            foreach (var file in files)
            {
                if (!ProfilerDriver.LoadProfile(file, false)) { Debug.Log("BEETS allocdump cannot load " + file); continue; }
                fileN++;
                int f0 = ProfilerDriver.firstFrameIndex, f1 = ProfilerDriver.lastFrameIndex;
                for (int f = f0; f <= f1; f++)
                {
                    using var v = ProfilerDriver.GetRawFrameDataView(f, 0);
                    if (v == null || !v.valid) continue;
                    frames++;
                    int gcId = v.GetMarkerId("GC.Alloc");
                    stackI.Clear();
                    rem.Clear();
                    int n = v.sampleCount;
                    for (int i = 0; i < n; i++)
                    {
                        while (rem.Count > 0 && rem[rem.Count - 1] == 0) { rem.RemoveAt(rem.Count - 1); stackI.RemoveAt(stackI.Count - 1); }
                        if (rem.Count > 0) rem[rem.Count - 1]--;
                        int mid = v.GetSampleMarkerId(i);
                        if (stackI.Count <= 6)
                        {
                            string nm = v.GetSampleName(i);
                            timeBy.TryGetValue(nm, out var tt);
                            timeBy[nm] = tt + v.GetSampleTimeMs(i);
                        }
                        if (mid == gcId && gcId != FrameDataView.invalidMarkerId)
                        {
                            long size = 0;
                            if (v.GetSampleMetadataCount(i) > 0) size = v.GetSampleMetadataAsLong(i, 0);
                            total += size;
                            // marker path: the last 4 markers above the alloc
                            var sb = new StringBuilder();
                            for (int s = System.Math.Max(0, stackI.Count - 4); s < stackI.Count; s++)
                                sb.Append(s > System.Math.Max(0, stackI.Count - 4) ? " > " : "").Append(v.GetSampleName(stackI[s]));
                            string mk = sb.ToString();
                            cs.Clear();
                            v.GetSampleCallstack(i, cs);
                            var sc = new StringBuilder();
                            int shown = 0;
                            foreach (var addr in cs)
                            {
                                if (!methodCache.TryGetValue(addr, out var m))
                                {
                                    var mi = v.ResolveMethodInfo(addr);
                                    m = string.IsNullOrEmpty(mi.methodName) ? "" : mi.methodName +
                                        (string.IsNullOrEmpty(mi.sourceFileName) ? "" : " (" + Path.GetFileName(mi.sourceFileName) + ":" + mi.sourceFileLine + ")");
                                    methodCache[addr] = m;
                                }
                                if (m.Length == 0) continue;
                                sc.Append("\n      ").Append(m);
                                if (++shown >= 10) break;
                            }
                            string key = mk + sc;
                            Add(byKey, key, size, f + fileN * 100000);
                            Add(byMarker, mk, size, f + fileN * 100000);
                        }
                        stackI.Add(i);
                        rem.Add(v.GetSampleChildrenCount(i));
                    }
                }
            }
            var o = new StringBuilder();
            o.AppendLine($"files {fileN} frames {frames} GC.Alloc bytes {total} ({(frames > 0 ? total / (float)frames : 0):0} B a frame)");
            o.AppendLine("\n== time, ms a frame (markers at depth <= 6, inclusive) ==");
            foreach (var kv in timeBy.OrderByDescending(k => k.Value).Take(150))
                o.AppendLine($"{kv.Value / frames,8:0.000}  {kv.Key}");
            o.AppendLine("\n== by marker path ==");
            foreach (var kv in byMarker.OrderByDescending(k => k.Value.bytes))
                o.AppendLine($"{kv.Value.bytes / (float)frames,8:0.0} B/f {kv.Value.n,7} allocs in {kv.Value.frames.Count,5} frames  {kv.Key}");
            o.AppendLine("\n== by call stack ==");
            foreach (var kv in byKey.OrderByDescending(k => k.Value.bytes))
                o.AppendLine($"{kv.Value.bytes / (float)frames,8:0.0} B/f {kv.Value.n,7} allocs in {kv.Value.frames.Count,5} frames  {kv.Key}");
            File.WriteAllText(Path.Combine(dir, "alloc.txt"), o.ToString());
            Debug.Log("BEETS allocdump done " + Path.Combine(dir, "alloc.txt"));
        }

        static void Add(Dictionary<string, Agg> d, string k, long size, int frame)
        {
            if (!d.TryGetValue(k, out var g)) d[k] = g = new Agg();
            g.bytes += size;
            g.n++;
            g.frames.Add(frame);
        }
    }
}
