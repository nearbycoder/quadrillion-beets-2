using System.Collections.Generic;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Grass, wildflowers and ground litter scattered from the world's density mask, the beet fields and the trees,
    /// drawn near the camera. Also keeps the trail map that bends plants where the player and robots push through.
    /// </summary>
    public class GrassField : MonoBehaviour
    {
        /// <summary>What ground a layer grows on.</summary>
        public enum Where
        {
            Meadow, // the grass mask, thicker where it is denser
            Edge,   // dense grass with bare ground a step away: the long fringe that frames fields and paths
            Field,  // round the beets themselves (per beet, not per m²)
            Bare,   // paths, soil and sand
            Under,  // under the crowns of trees and bushes
            Any
        }
        [System.Serializable]
        public class Layer
        {
            public Mesh mesh;
            public Material mat;
            public float perM2 = 5, dist = 50, min = .8f, max = 1.3f, patch;
            public bool shadows;
            public string make;   // a PlantMeshes mesh, when there is no model
            public Where where;
            public int zones;     // bit (zone + 1) for each area it grows in (bit 0 the town); 0 everywhere
            public float minQ;    // the lowest Quality that draws it
            public float maxQ = 9; // and the highest: Low keeps cheaper stand-ins for some layers
            public bool flat;     // lies on the ground, following its slope
        }
        public Layer[] layers;
        struct Gpu
        {
            public Vector3 p;
            public float s;
            public Quaternion q;
        }
        class Data
        {
            public GraphicsBuffer buf, vis;
            /// <summary>Lane AC: the visible list, a ring of three LockBufferForWrite buffers (see BeetWorld.visRing). On Metal
            /// a SetData into an ordinary buffer cost about as much as copying the whole buffer, every layer, every frame;
            /// into these it is a plain copy. Each frame writes the next one, so a frame still on the GPU keeps its own.</summary>
            public GraphicsBuffer[] ring;
            public int at;
            public GraphicsBuffer Next() => vis = ring[at = (at + 1) % ring.Length];
            public Texture2D tex;
            public readonly List<MaterialPropertyBlock> runs = new List<MaterialPropertyBlock>();
            public int[] start, count;
            public uint[] ids;
            public MaterialPropertyBlock mpb = new MaterialPropertyBlock();
            // lane X: the same, for the Burst job (GraphicsBuffer path only)
            public NativeArray<int> startN, countN, nN;
            public NativeArray<uint> idsN;
            public JobHandle job;
            public bool busy;
        }
        NativeArray<float> cyN;
        Data[] data;
        const int C = 8;
        int gw, gh;
        float[] cy;
        WorldData W;
        public static float Quality = 1;

        /// <summary>Lane AC: the scatter (~2 s on a Mac, all of the scene load's longest step) runs on a worker thread
        /// while the rest of the game loads and the pipeline states warm behind the loading screen; Draw finishes it (the
        /// GPU buffers) on the main thread when it is ready, and draws no grass before. Batch mode (the harness) and the
        /// editor wait for it here, as before. The same seeds in the same order: the same plants.</summary>
        public void Init(WorldData w)
        {
            W = w;
            gw = w.W / C + 1;
            gh = w.H / C + 1;
            cy = new float[gw * gh];
            for (int i = 0; i < cy.Length; i++) cy[i] = w.Height(w.X0 + (i % gw + .5f) * C, w.Z0 + (i / gw + .5f) * C);
            data = null;
            List<Vector3> trees = null;
            foreach (var L in layers)
            {
                if (!L.mesh && !string.IsNullOrEmpty(L.make)) L.mesh = PlantMeshes.Get(L.make);
                if (L.where == Where.Under) trees ??= Trees(); // finds scene objects: main thread only
            }
            bool tex = PlantTex.Needed;
            treesKept = trees;
            if (Application.isBatchMode || Application.isEditor || Application.platform == RuntimePlatform.WebGLPlayer)
            {
                Finish(Scatter(w, trees, tex));
                return;
            }
            making = System.Threading.Tasks.Task.Run(() => Scatter(w, trees, tex));
        }
        System.Threading.Tasks.Task<Made[]> making;
        List<Vector3> treesKept;
        /// <summary>One layer's plants, sorted into the drawing grid (from the worker).</summary>
        class Made
        {
            public int[] start, count;
            public Gpu[] sorted;
        }
        /// <summary>The grass is ready to draw (the worker's scatter has been turned into buffers).</summary>
        public bool Ready
        {
            get
            {
                if (data != null) return true;
                if (making == null || !making.IsCompleted) return false;
                var t = making;
                making = null;
                Made[] m;
                try
                {
                    m = t.Result;
                }
                catch (System.Exception e)
                {
                    Debug.LogWarning("BEETS grass scatter on a worker failed, scattering here: " + e.GetBaseException().Message);
                    m = Scatter(W, treesKept ?? (System.Array.Exists(layers, L => L.where == Where.Under) ? Trees() : null), PlantTex.Needed);
                }
                Finish(m);
                return true;
            }
        }
        Made[] Scatter(WorldData w, List<Vector3> trees, bool needTex)
        {
            var made = new Made[layers.Length];
            var list = new List<Gpu>();
            var cellOf = new List<int>();
            float web = needTex ? .6f : 1;
            for (int l = 0; l < layers.Length; l++)
            {
                var L = layers[l];
                var rng = new System.Random(50 + l);
                list.Clear();
                cellOf.Clear();
                var d = made[l] = new Made { start = new int[gw * gh], count = new int[gw * gh] };
                void Add(float x, float z, float r2)
                {
                    int cell = w.Cell(x, z);
                    if (cell < 0 || L.flat && w.Block[cell] != 0) return;
                    if (L.zones != 0 && (L.zones >> (w.ZoneAt(x, z) + 1) & 1) == 0) return;
                    if (L.patch > 0 && Mathf.PerlinNoise(x * .09f + l * 37, z * .09f + l * 11) < L.patch) return;
                    float h = w.Height(x, z);
                    if (h < .9f && h > -15) return;
                    var q = Quaternion.Euler(0, r2 * 720, 0);
                    if (L.flat) q = Quaternion.FromToRotation(Vector3.up, w.Normal(x, z)) * q;
                    float sc = Mathf.Lerp(L.min, L.max, r2) * (!L.flat && w.ZoneAt(x, z) < 0 ? .5f : 1); // the town's lawns are mown
                    list.Add(new Gpu { p = new Vector3(x, h + (L.flat ? .012f : -.02f), z), s = sc, q = q }); // litter is thinner than the grass is sunk
                    cellOf.Add(Mathf.Clamp((int)((z - w.Z0) / C), 0, gh - 1) * gw + Mathf.Clamp((int)((x - w.X0) / C), 0, gw - 1));
                }
                float R01() => (float)rng.NextDouble();
                if (L.where == Where.Field)
                    for (int i = 0; i < w.BeetCount; i++)
                    {
                        if (R01() > L.perM2 * web) continue;
                        float a = R01() * 6.283f, r = .16f + R01() * .16f;
                        Add(w.BeetX[i] + Mathf.Cos(a) * r, w.BeetZ[i] + Mathf.Sin(a) * r, R01());
                    }
                else if (L.where == Where.Under)
                {
                    foreach (var t in trees)
                    {
                        int n = Mathf.Min(80, (int)(t.z * t.z * 3.1416f * L.perM2 * web + R01()));
                        for (int k = 0; k < n; k++)
                        {
                            float a = R01() * 6.283f, r = t.z * Mathf.Sqrt(R01());
                            Add(t.x + Mathf.Cos(a) * r, t.y + Mathf.Sin(a) * r, R01());
                        }
                    }
                }
                else
                    for (int c = 0; c < gw * gh; c++)
                    {
                        int n = (int)(L.perM2 * C * C * web + .5f);
                        for (int k = 0; k < n; k++)
                        {
                            float x = w.X0 + (c % gw + R01()) * C, z = w.Z0 + (c / gw + R01()) * C, r = R01(), r2 = R01();
                            int cell = w.Cell(x, z);
                            if (cell < 0) continue;
                            float g = w.Grass[cell] / 255f;
                            bool ok = L.where switch
                            {
                                Where.Meadow => g >= .35f && r <= g,
                                Where.Edge => g >= .5f && NearBare(x, z),
                                Where.Bare => g < .35f,
                                _ => true
                            };
                            if (ok) Add(x, z, r2);
                        }
                    }
                // sorted into the drawing grid, so each cell's plants are one run
                foreach (int c in cellOf) d.count[c]++;
                for (int c = 1; c < d.start.Length; c++) d.start[c] = d.start[c - 1] + d.count[c - 1];
                var fill = new int[d.start.Length];
                var sorted = new Gpu[Mathf.Max(1, list.Count)];
                for (int i = 0; i < list.Count; i++)
                {
                    int c = cellOf[i];
                    sorted[d.start[c] + fill[c]++] = list[i];
                }
                d.sorted = sorted;
            }
            return made;
        }
        /// <summary>The scatter's results into GPU buffers (or the web's textures): main thread.</summary>
        void Finish(Made[] made)
        {
            data = new Data[layers.Length];
            for (int l = 0; l < layers.Length; l++)
            {
                var m = made[l];
                var d = data[l] = new Data { start = m.start, count = m.count };
                var sorted = m.sorted;
                int N = sorted.Length;
                if (PlantTex.Needed)
                {
                    int rows = (N - 1) / PlantTex.Row + 1;
                    d.tex = PlantTex.Make(rows);
                    System.Array.Resize(ref sorted, rows * PlantTex.Row);
                    d.tex.SetPixelData(sorted, 0);
                    d.tex.Apply(false, true);
                    continue;
                }
                d.buf = new GraphicsBuffer(GraphicsBuffer.Target.Structured, N, 32);
                d.buf.SetData(sorted);
                bool plain = System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-plainbuf") >= 0; // the old buffers, for A/B runs
                d.ring = new GraphicsBuffer[plain ? 1 : 3];
                for (int k = 0; k < d.ring.Length; k++)
                    d.ring[k] = new GraphicsBuffer(GraphicsBuffer.Target.Structured,
                                                  plain ? GraphicsBuffer.UsageFlags.None : GraphicsBuffer.UsageFlags.LockBufferForWrite, N, 4);
                d.vis = d.ring[0];
                d.startN = new NativeArray<int>(d.start, Allocator.Persistent);
                d.countN = new NativeArray<int>(d.count, Allocator.Persistent);
                d.idsN = new NativeArray<uint>(N, Allocator.Persistent, NativeArrayOptions.UninitializedMemory);
                d.nN = new NativeArray<int>(1, Allocator.Persistent);
            }
            cyN = new NativeArray<float>(cy, Allocator.Persistent);
            TrailInit();
        }
        /// <summary>Bare ground (a path, a field, sand) a step or two away.</summary>
        bool NearBare(float x, float z)
        {
            for (int k = 0; k < 8; k++)
            {
                float a = k * .785f;
                int c = W.Cell(x + Mathf.Cos(a) * 1.6f, z + Mathf.Sin(a) * 1.6f);
                if (c >= 0 && W.Grass[c] < 80) return true;
            }
            return false;
        }
        /// <summary>Every tree and bush crown in the scene (placed models named "TreeA 12", "PineSnow0 3"...): centre x, z and radius.</summary>
        static List<Vector3> Trees()
        {
            var crowns = new Dictionary<Transform, Bounds>();
            foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var t = r.transform;
                for (int up = 0; up < 3 && t; up++, t = t.parent)
                {
                    string n = t.name;
                    if (!(n.StartsWith("Tree") || n.StartsWith("Pine") || n.StartsWith("Willow") || n.StartsWith("Bush")) || n.IndexOf(' ') < 0) continue;
                    if (crowns.TryGetValue(t, out var b)) b.Encapsulate(r.bounds);
                    else b = r.bounds;
                    crowns[t] = b;
                    break;
                }
            }
            var list = new List<Vector3>();
            foreach (var b in crowns.Values)
            {
                float rad = Mathf.Max(b.extents.x, b.extents.z) * .85f;
                if (rad > .4f && rad < 9) list.Add(new Vector3(b.center.x, b.center.z, rad));
            }
            return list;
        }
        void OnDestroy()
        {
            if (data != null)
                foreach (var d in data)
                {
                    d.job.Complete();
                    d.buf?.Dispose();
                    if (d.ring != null)
                        foreach (var v in d.ring) v.Dispose();
                    if (d.startN.IsCreated) d.startN.Dispose();
                    if (d.countN.IsCreated) d.countN.Dispose();
                    if (d.idsN.IsCreated) d.idsN.Dispose();
                    if (d.nN.IsCreated) d.nN.Dispose();
                }
            if (cyN.IsCreated) cyN.Dispose();
        }

        /// <summary>Lane X: which plants of a layer to draw this frame (cells in reach and in view, thinned with distance),
        /// as instance ids. It was the per-plant loop of Draw (up to ~100k ids a frame); now Burst, one job per layer.</summary>
        [BurstCompile]
        struct Pick : IJob
        {
            [ReadOnly] public NativeArray<int> start, count;
            [ReadOnly] public NativeArray<float> cy;
            [WriteOnly] public NativeArray<uint> ids;
            public NativeArray<int> n;
            public float4 p0, p1, p2, p3;
            public float3 cp;
            public float R, q, x0w, z0w;
            public int gw, x0, x1, z0, z1;
            public void Execute()
            {
                int m = 0;
                for (int z = z0; z <= z1; z++)
                    for (int x = x0; x <= x1; x++)
                    {
                        int c = z * gw + x, k = count[c];
                        if (k == 0) continue;
                        var p = new float3(x0w + (x + .5f) * C, cy[c] + .4f, z0w + (z + .5f) * C);
                        float dist = math.distance(p, cp);
                        if (dist > R + 6) continue;
                        if (math.dot(p0.xyz, p) + p0.w < -7.5f || math.dot(p1.xyz, p) + p1.w < -7.5f ||
                            math.dot(p2.xyz, p) + p2.w < -7.5f || math.dot(p3.xyz, p) + p3.w < -7.5f) continue;
                        k = dist > R * .5f ? (int)(k * .62f * q) : (int)(k * math.min(1, q + .2f));
                        int s = start[c];
                        for (int i = 0; i < k; i++) ids[m++] = (uint)(s + i);
                    }
                n[0] = m;
            }
        }
        static float4 F4(Plane p) => new float4(p.normal.x, p.normal.y, p.normal.z, p.distance);

        static readonly Plane[] planes = new Plane[6];
        // lane X: named in a development build's profiler (free in a release build)
        static readonly Unity.Profiling.ProfilerMarker drawMark = new Unity.Profiling.ProfilerMarker("GrassField.Draw"),
                                                       trailMark = new Unity.Profiling.ProfilerMarker("GrassField.Trail");
        public void Draw(Camera cam)
        {
            using (drawMark.Auto()) DrawNow(cam);
        }
        void DrawNow(Camera cam)
        {
            if (!Ready) return;
            long t0 = DeepTrace.T0;
            using (trailMark.Auto()) Trail();
            DeepTrace.Sec("trail", t0);
            if (Quality <= 0) return;
            Vector3 cp = cam.transform.position;
            GeometryUtility.CalculateFrustumPlanes(cam, planes);
            // the GraphicsBuffer layers' picks run as jobs side by side; the web's texture path stays below
            for (int l = 0; l < layers.Length; l++)
            {
                var L = layers[l];
                var d = data[l];
                d.busy = false;
                if (Quality < L.minQ || Quality > L.maxQ || !L.mesh || d.tex || !d.idsN.IsCreated) continue;
                float R = L.dist * Mathf.LerpUnclamped(.5f, 1f, Quality);
                d.job = new Pick
                {
                    start = d.startN, count = d.countN, cy = cyN, ids = d.idsN, n = d.nN,
                    p0 = F4(planes[0]), p1 = F4(planes[1]), p2 = F4(planes[2]), p3 = F4(planes[3]), cp = cp, R = R, q = Quality,
                    x0w = W.X0, z0w = W.Z0, gw = gw,
                    x0 = Mathf.Max(0, (int)((cp.x - R - W.X0) / C)), x1 = Mathf.Min(gw - 1, (int)((cp.x + R - W.X0) / C)),
                    z0 = Mathf.Max(0, (int)((cp.z - R - W.Z0) / C)), z1 = Mathf.Min(gh - 1, (int)((cp.z + R - W.Z0) / C))
                }.Schedule();
                d.busy = true;
            }
            JobHandle.ScheduleBatchedJobs();
            for (int l = 0; l < layers.Length; l++)
            {
                var L = layers[l];
                var d = data[l];
                if (Quality < L.minQ || Quality > L.maxQ || !L.mesh) continue;
                float R = L.dist * Mathf.LerpUnclamped(.5f, 1f, Quality); // Ultra reaches a little further
                int n = 0, run = 0, from = 0, len = 0;
                if (d.busy)
                {
                    d.job.Complete();
                    d.busy = false;
                    n = d.nN[0];
                    if (n == 0) continue;
                    long tu = DeepTrace.T0;
                    d.Next().SetData(d.idsN, 0, 0, n);
                    DeepTrace.Sec("grassup", tu);
                    Show(L, d, R, cp, cam, n);
                    continue;
                }
                int x0 = Mathf.Max(0, (int)((cp.x - R - W.X0) / C)), x1 = Mathf.Min(gw - 1, (int)((cp.x + R - W.X0) / C)),
                    z0 = Mathf.Max(0, (int)((cp.z - R - W.Z0) / C)), z1 = Mathf.Min(gh - 1, (int)((cp.z + R - W.Z0) / C));
                for (int z = z0; z <= z1; z++)
                    for (int x = x0; x <= x1; x++)
                    {
                        int c = z * gw + x, k = d.count[c];
                        if (k == 0) continue;
                        var m = new Vector3(W.X0 + (x + .5f) * C, cy[c] + .4f, W.Z0 + (z + .5f) * C);
                        float dist = Vector3.Distance(m, cp);
                        if (dist > R + 6) continue;
                        bool ok = true;
                        for (int q = 0; q < 4; q++)
                            if (planes[q].GetDistanceToPoint(m) < -7.5f)
                            {
                                ok = false;
                                break;
                            }
                        if (!ok) continue;
                        if (d.tex)
                        {
                            // whole cells, joined into runs, since each run costs a draw call
                            if (len > 0 && from + len != d.start[c])
                            {
                                Run(L, d, run++, from, len, R, cp, cam);
                                len = 0;
                            }
                            if (len == 0) from = d.start[c];
                            len += k;
                            continue;
                        }
                        if (dist > R * .5f)
                            k = (int)(k * .62f * Quality);
                        else
                            k = (int)(k * Mathf.Min(1, Quality + .2f));
                        for (int i = 0; i < k; i++) d.ids[n++] = (uint)(d.start[c] + i);
                    }
                if (len > 0) Run(L, d, run, from, len, R, cp, cam);
                if (n == 0) continue;
                d.Next().SetData(d.ids, 0, 0, n);
                Show(L, d, R, cp, cam, n);
            }
        }
        void Show(Layer L, Data d, float R, Vector3 cp, Camera cam, int n)
        {
            d.mpb.SetBuffer("_Plants", d.buf);
            d.mpb.SetBuffer("_Visible", d.vis);
            d.mpb.SetInteger("_Offset", 0);
            d.mpb.SetFloat("_FadeFar", R);
            Graphics.RenderMeshPrimitives(
                new RenderParams(L.mat) { matProps = d.mpb, worldBounds = new Bounds(cp, Vector3.one * 300),
                                          receiveShadows = true, camera = cam, motionVectorMode = MotionVectorGenerationMode.Object,
                                          shadowCastingMode = L.shadows ? UnityEngine.Rendering.ShadowCastingMode.On
                                                                        : UnityEngine.Rendering.ShadowCastingMode.Off },
                L.mesh, 0, n);
        }
        void Run(Layer L, Data d, int i, int from, int n, float R, Vector3 cp, Camera cam)
        {
            while (d.runs.Count <= i) d.runs.Add(new MaterialPropertyBlock());
            var m = d.runs[i];
            m.SetTexture("_PlantTex", d.tex);
            m.SetInteger("_Offset", from);
            m.SetFloat("_FadeFar", R);
            Graphics.RenderMeshPrimitives(
                new RenderParams(L.mat) { matProps = m, worldBounds = new Bounds(cp, Vector3.one * 300), receiveShadows = true, camera = cam, motionVectorMode = MotionVectorGenerationMode.Object,
                                          shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off },
                L.mesh, 0, n);
        }

        // ---- trail: plants part where things push through, and spring back after -----------------------------------
        // A 32 m bend map in half-metre cells, anchored to the world and wrapping round, so it never has to scroll.
        // Each cell is a damped spring: held over towards its bend while something stands in it, wobbling back after.
        const int T = 64;
        const float TS = .5f;
        Texture2D trail;
        ushort[] trailPx;
        float[] bx, bz, vx, vz, hx, hz;
        bool trailBusy;
        void TrailInit()
        {
            if (!SystemInfo.SupportsTextureFormat(TextureFormat.RGHalf)) return;
            trail = new Texture2D(T, T, TextureFormat.RGHalf, false, true) { wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Bilinear, name = "BeetTrail" };
            trailPx = new ushort[T * T * 2];
            bx = new float[T * T];
            bz = new float[T * T];
            vx = new float[T * T];
            vz = new float[T * T];
            hx = new float[T * T];
            hz = new float[T * T];
            trail.SetPixelData(trailPx, 0);
            trail.Apply(false);
            Shader.SetGlobalTexture("_BeetTrail", trail);
            Shader.SetGlobalVector("_BeetTrailK", new Vector4(1f / (T * TS), 1, 0, 0));
        }
        /// <summary>Lane P3: a conversation's close-up parts the plants between the camera and the face it films (meadow grass
        /// crossed the Professor's face, outside his lab). Asked for every frame the shot lasts; they spring back after.</summary>
        public static void Part(Vector3 from, Vector3 to)
        {
            partA = from;
            partB = to;
            partFrame = Time.frameCount;
        }
        static Vector3 partA, partB;
        static int partFrame = -9;
        void Push(Vector3 p, float r, Vector3 near)
        {
            // lane P3: range on the ground plane: a filmed shot parks the player 40 m above its camera, and the cast lost their push
            float fx = p.x - near.x, fz = p.z - near.z;
            if (fx * fx + fz * fz > 14 * 14 || p.y - W.Height(p.x, p.z) > 1.4f) return; // out of range, or in the air
            int x0 = Mathf.FloorToInt((p.x - r) / TS), x1 = Mathf.FloorToInt((p.x + r) / TS),
                z0 = Mathf.FloorToInt((p.z - r) / TS), z1 = Mathf.FloorToInt((p.z + r) / TS);
            for (int z = z0; z <= z1; z++)
                for (int x = x0; x <= x1; x++)
                {
                    float dx = ((x + .5f) * TS - p.x) / r, dz = ((z + .5f) * TS - p.z) / r, dl = Mathf.Sqrt(dx * dx + dz * dz);
                    if (dl >= 1 || dl < 1e-4f) continue;
                    float f = Mathf.SmoothStep(0, 1, (1 - dl) / .75f) / dl;
                    int i = (z & (T - 1)) * T + (x & (T - 1));
                    if (f * f * dl * dl > hx[i] * hx[i] + hz[i] * hz[i])
                    {
                        hx[i] = dx * f;
                        hz[i] = dz * f;
                    }
                }
            trailBusy = true;
        }
        void Trail()
        {
            if (!trail) return;
            float dt = Mathf.Min(Time.deltaTime, .05f);
            if (dt <= 0) return;
            var g = Game.I;
            if (g && g.Player && !g.InMenu)
            {
                var me = g.Player.transform.position;
                Push(me, Tractor.Riding ? 1.7f : .95f, me);
                foreach (var r in Robot.All)
                    if (r)
                        Push(r.transform.position, 1.15f, me);
                foreach (var m in Mandrake.All)
                    if (m)
                        Push(m.transform.position, .6f, me);
                // lane P3: the cast stand in the grass too (the Professor's lab is in a meadow), and a close-up parts it
                foreach (var n in Npc.All)
                    if (n && n.isActiveAndEnabled)
                        Push(n.transform.position, .9f, me);
                if (Time.frameCount - partFrame <= 1)
                {
                    Vector3 d = partB - partA;
                    d.y = 0;
                    int k = Mathf.Max(1, Mathf.CeilToInt(d.magnitude / .4f));
                    for (int i = 0; i <= k; i++)
                    {
                        Vector3 q = partA + d * ((float)i / k);
                        q.y = W.Height(q.x, q.z);
                        Push(q, .8f, me);
                    }
                }
            }
            if (!trailBusy) return;
            bool any = false, moved = false;
            for (int i = 0; i < T * T; i++)
            {
                float tx = hx[i], tz = hz[i];
                bool held = tx != 0 || tz != 0;
                if (!held && bx[i] == 0 && bz[i] == 0 && vx[i] == 0 && vz[i] == 0) continue;
                float k = held ? 90 : 13, c = held ? 13 : 4.2f; // gets out of the way fast, comes back slowly with a wobble
                vx[i] += (-k * (bx[i] - tx) - c * vx[i]) * dt;
                vz[i] += (-k * (bz[i] - tz) - c * vz[i]) * dt;
                bx[i] += vx[i] * dt;
                bz[i] += vz[i] * dt;
                hx[i] = hz[i] = 0;
                if (held && Mathf.Abs(bx[i] - tx) + Mathf.Abs(bz[i] - tz) + (Mathf.Abs(vx[i]) + Mathf.Abs(vz[i])) * .1f < 1e-3f)
                {
                    bx[i] = tx; // settled under whoever is standing there: nothing new to upload
                    bz[i] = tz;
                    vx[i] = vz[i] = 0;
                    any = true;
                    continue;
                }
                moved = true;
                if (!held && Mathf.Abs(bx[i]) + Mathf.Abs(bz[i]) + (Mathf.Abs(vx[i]) + Mathf.Abs(vz[i])) * .1f < 2e-3f)
                    bx[i] = bz[i] = vx[i] = vz[i] = 0;
                else
                    any = true;
                trailPx[i * 2] = Mathf.FloatToHalf(bx[i]);
                trailPx[i * 2 + 1] = Mathf.FloatToHalf(bz[i]);
            }
            if (moved)
            {
                trail.GetPixelData<ushort>(0).CopyFrom(trailPx); // lane X: SetPixelData(array) boxed an element: garbage every frame
                trail.Apply(false);
            }
            trailBusy = any;
        }
    }
}
