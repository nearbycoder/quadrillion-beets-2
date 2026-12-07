using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Beets
{
    /// <summary>
    /// The far versions of the scenery. Trees, rocks and cliffs sit on culled layers (10 solids, 11 trees, 12 cliffs), so
    /// past a short distance their renderers stop costing the CPU one draw each (lane M: 2-6 ms of render CPU on every tier
    /// went on drawing them out to the far plane). From there on this draws them, the same meshes and materials, as a few
    /// instanced draws per kind: nothing pops and the island still reads from the air. Past their shadow distance they
    /// cast nothing anyway, so the far copies cast no shadows.
    /// </summary>
    public class FarDraw : MonoBehaviour
    {
        /// <summary>Set by the scene builder: static scenery on the far-drawn layers.</summary>
        public Renderer[] items;
        public static FarDraw I;
        /// <summary>Settings, per tier: how far each layer is drawn at all (m; 0 = out to the far plane).</summary>
        public static readonly float[] Reach = new float[32];
        /// <summary>Test harness: CPU ms of the last Draw, and how many copies it queued.</summary>
        public static double Ms;
        public static int Copies;
        /// <summary>
        /// A kind with fewer copies on the island than this stays an ordinary renderer all the way out (layer 0, as before
        /// lane R): one instanced draw per pass costs more than a few SRP-batched renderers, so a far draw only pays for
        /// itself when it carries many copies (fences, hay, rocks and odd props come in ones and twos; trees in hundreds).
        /// </summary>
        public static int MinCopies = 16;

        /// <summary>A patch of ground's worth of one kind: its copies sit together in the arrays, so a patch wholly in view goes in one copy.</summary>
        struct Cell
        {
            public int start, count;
            public Vector3 c, e;
        }
        sealed class Group
        {
            public Mesh mesh;
            public int sub, layer;
            public Material mat;
            public Matrix4x4[] all, shown;
            public Vector3[] c, e;
            public Cell[] cells;
        }
        struct Item
        {
            public Matrix4x4 m;
            public Vector3 c, e;
            public long cell;
        }
        const float CellSize = 48;
        Group[] groups;
        readonly Plane[] planes = new Plane[6];
        readonly float[] px = new float[4], py = new float[4], pz = new float[4], pd = new float[4];
        float[] cull;
        Camera mainCam;
        Camera lastCam;
        int lastFrame = -1;

        void Awake() => I = this;
        void Start()
        {
            if (groups == null) Build(); // while the scene loads, not in the first frame drawn
        }
        void OnEnable() => RenderPipelineManager.beginCameraRendering += Begin;
        void OnDisable() => RenderPipelineManager.beginCameraRendering -= Begin;

        /// <summary>Each item's layer from the scene builder (Build may hand an item back to layer 0).</summary>
        int[] home;
        /// <summary>Test harness: sort the items again (after MinCopies changed).</summary>
        public void Rebuild() => groups = null;

        void Build()
        {
            items ??= Array.Empty<Renderer>();
            if (home == null)
            {
                home = new int[items.Length];
                for (int i = 0; i < items.Length; i++) home[i] = items[i] ? items[i].gameObject.layer : 0;
            }
            // which items can be drawn as copies, and how many copies each kind has
            var ok = new bool[items.Length];
            var count = new Dictionary<(Mesh, int, Material, int), int>();
            for (int i = 0; i < items.Length; i++)
            {
                var r = items[i];
                if (!r || !r.TryGetComponent<MeshFilter>(out var mf) || !mf.sharedMesh) continue;
                var mats = r.sharedMaterials;
                // something gave it its own look (a property block), or it cannot be instanced: the renderer keeps it all the way out
                ok[i] = !r.HasPropertyBlock() && mats.Length <= mf.sharedMesh.subMeshCount;
                foreach (var m in mats) ok[i] &= m && m.enableInstancing;
                if (!ok[i]) continue;
                for (int s = 0; s < mats.Length; s++)
                {
                    var key = (mf.sharedMesh, s, mats[s], home[i]);
                    count.TryGetValue(key, out int n);
                    count[key] = n + 1;
                }
            }
            var map = new Dictionary<(Mesh, int, Material, int), List<Item>>();
            for (int i = 0; i < items.Length; i++)
            {
                var r = items[i];
                if (!r) continue;
                if (ok[i])
                {
                    var mf = r.GetComponent<MeshFilter>();
                    var mats = r.sharedMaterials;
                    for (int s = 0; s < mats.Length && ok[i]; s++) ok[i] = count[(mf.sharedMesh, s, mats[s], home[i])] >= MinCopies;
                }
                r.gameObject.layer = ok[i] ? home[i] : 0;
                if (!ok[i]) continue;
                var mesh = r.GetComponent<MeshFilter>().sharedMesh;
                var ms = r.sharedMaterials;
                var b = r.bounds;
                long cell = (long)Mathf.FloorToInt(b.center.x / CellSize) << 32 | (uint)Mathf.FloorToInt(b.center.z / CellSize);
                for (int s = 0; s < ms.Length; s++)
                {
                    var key = (mesh, s, ms[s], home[i]);
                    if (!map.TryGetValue(key, out var list)) map[key] = list = new List<Item>();
                    list.Add(new Item { m = r.localToWorldMatrix, c = b.center, e = b.extents, cell = cell });
                }
            }
            groups = new Group[map.Count];
            int gi = 0;
            var cells = new List<Cell>();
            foreach (var kv in map)
            {
                var list = kv.Value;
                list.Sort((a, b) => a.cell.CompareTo(b.cell));
                var g = groups[gi++] = new Group
                {
                    mesh = kv.Key.Item1, sub = kv.Key.Item2, mat = kv.Key.Item3, layer = kv.Key.Item4,
                    all = new Matrix4x4[list.Count], shown = new Matrix4x4[list.Count], c = new Vector3[list.Count], e = new Vector3[list.Count],
                };
                cells.Clear();
                for (int i = 0; i < list.Count; i++)
                {
                    g.all[i] = list[i].m;
                    g.c[i] = list[i].c;
                    g.e[i] = list[i].e;
                    var b = new Bounds(list[i].c, list[i].e * 2);
                    if (i > 0 && list[i].cell == list[i - 1].cell)
                    {
                        var k = cells[cells.Count - 1];
                        var u = new Bounds(k.c, k.e * 2);
                        u.Encapsulate(b);
                        k.c = u.center;
                        k.e = u.extents;
                        k.count++;
                        cells[cells.Count - 1] = k;
                    }
                    else
                        cells.Add(new Cell { start = i, count = 1, c = b.center, e = b.extents });
                }
                g.cells = cells.ToArray();
            }
            int copies = 0, back = 0;
            foreach (var g in groups) copies += g.all.Length;
            for (int i = 0; i < items.Length; i++) if (items[i] && !ok[i]) back++;
            Debug.Log($"BEETS far draw: {groups.Length} kinds, {copies} copies; {back} of {items.Length} items stay renderers (fewer than {MinCopies} of a kind)");
        }

        void Begin(ScriptableRenderContext ctx, Camera cam)
        {
            // every game camera (the view, the start-up prewarm, save thumbnails) but not reflection probes, and once per frame each
            if (cam.cameraType != CameraType.Game || (cam.cullingMask & 1) == 0) return;
            if (cam == lastCam && Time.frameCount == lastFrame) return;
            lastCam = cam;
            lastFrame = Time.frameCount;
            Draw(cam);
        }

        /// <summary>Queue this frame's far copies for a camera.</summary>
        public void Draw(Camera cam)
        {
            long t0 = System.Diagnostics.Stopwatch.GetTimestamp();
            Copies = 0;
            if (groups == null) Build();
            // the view's own cull distances, which LayerCull and Settings change in place (Camera.layerCullDistances hands
            // out a new copy each time)
            if (cull == null)
            {
                var view = Camera.main;
                if (!view || !view.TryGetComponent<LayerCull>(out var lc) || lc.distances == null || lc.distances.Length < 32) return;
                cull = lc.distances;
                mainCam = view;
            }
            bool main = cam == mainCam;
            Vector3 cp = cam.transform.position;
            float far = cam.farClipPlane;
            GeometryUtility.CalculateFrustumPlanes(cam, planes);
            for (int k = 0; k < 4; k++) // the sides of the view (near and far are the distance band below)
            {
                var n = planes[k].normal;
                px[k] = n.x;
                py[k] = n.y;
                pz[k] = n.z;
                pd[k] = planes[k].distance;
            }
            foreach (var g in groups)
            {
                // the view hands a layer over only from the air (LayerCull); other cameras (the start-up prewarm's sweep, save
                // thumbnails) always draw the copies, so their shaders are ready before the first fly-over
                float near = main ? cull[g.layer] : LayerCull.Scenery[g.layer];
                if (near <= 0) continue; // not culled: its renderers draw it everywhere
                float reach = Reach[g.layer] > 0 ? Mathf.Min(Reach[g.layer], far) : far;
                // Far copies start a metre inside the layer's cull distance, measured from the camera, so they overlap the
                // renderers by a hair rather than leave a gap, however the pipeline measures that distance (along the view
                // or round the camera). A copy drawn twice lands on itself and doesn't show.
                float lo = near - 1;
                if (reach <= lo) continue;
                float lo2 = lo * lo, r2 = reach * reach;
                int count = 0;
                var all = g.all;
                foreach (var cell in g.cells)
                {
                    // the patch against the view's sides: out, wholly in, or partly
                    Vector3 c = cell.c, e = cell.e;
                    bool whole = true, vis = true;
                    for (int k = 0; k < 4; k++)
                    {
                        float d = px[k] * c.x + py[k] * c.y + pz[k] * c.z + pd[k], r = Math.Abs(px[k]) * e.x + Math.Abs(py[k]) * e.y + Math.Abs(pz[k]) * e.z;
                        if (d + r < 0)
                        {
                            vis = false;
                            break;
                        }
                        if (d - r < 0) whole = false;
                    }
                    if (!vis) continue;
                    // and against the distance band: nearest and farthest points of its box
                    float dx = Math.Abs(c.x - cp.x), dy = Math.Abs(c.y - cp.y), dz = Math.Abs(c.z - cp.z);
                    float nx = Math.Max(0, dx - e.x), ny = Math.Max(0, dy - e.y), nz = Math.Max(0, dz - e.z);
                    float fx = dx + e.x, fy = dy + e.y, fz = dz + e.z;
                    float nearest = nx * nx + ny * ny + nz * nz, farthest = fx * fx + fy * fy + fz * fz;
                    if (farthest < lo2 || nearest > r2) continue;
                    if (whole && nearest >= lo2 && farthest <= r2)
                    {
                        Array.Copy(all, cell.start, g.shown, count, cell.count);
                        count += cell.count;
                        continue;
                    }
                    for (int i = cell.start, end = cell.start + cell.count; i < end; i++)
                    {
                        Vector3 ic = g.c[i], ie = g.e[i];
                        float sx = ic.x - cp.x, sy = ic.y - cp.y, sz = ic.z - cp.z, s = sx * sx + sy * sy + sz * sz;
                        if (s < lo2 || s > r2) continue;
                        bool inView = true;
                        if (!whole)
                            for (int k = 0; k < 4 && inView; k++)
                                inView = px[k] * ic.x + py[k] * ic.y + pz[k] * ic.z + pd[k] + Math.Abs(px[k]) * ie.x + Math.Abs(py[k]) * ie.y + Math.Abs(pz[k]) * ie.z >= 0;
                        if (inView) g.shown[count++] = all[i];
                    }
                }
                if (count == 0) continue;
                var rp = new RenderParams(g.mat)
                {
                    camera = cam, layer = 0, shadowCastingMode = ShadowCastingMode.Off, receiveShadows = true,
                    worldBounds = new Bounds(cp, Vector3.one * (2 * reach + 100)), motionVectorMode = MotionVectorGenerationMode.Camera,
                    lightProbeUsage = LightProbeUsage.BlendProbes, // as the renderers: the sky's ambient (the island has no probes)
                };
                Graphics.RenderMeshInstanced(rp, g.mesh, g.sub, g.shown, count);
                Copies += count;
            }
            Ms = (System.Diagnostics.Stopwatch.GetTimestamp() - t0) * 1000.0 / System.Diagnostics.Stopwatch.Frequency;
        }
    }
}
