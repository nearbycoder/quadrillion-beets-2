using System.Collections.Generic;
using Unity.Burst;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Beets
{
    public enum BeetState : byte
    {
        Planted,
        Flying,
        Loose,
        Gone
    }

    /// <summary>
    /// Every beet in the game. Plain arrays, a linked-list spatial grid, hand-rolled physics for
    /// the loose ones and procedural instancing for drawing, so ~90k beets stay cheap.
    /// </summary>
    public class BeetWorld : MonoBehaviour
    {
        public static BeetWorld I;
        public Mesh lod0, lod1, lod2, lod3;
        public Material material;

        public int N { get; private set; }
        public Vector3[] Pos;
        public Quaternion[] Rot;
        public float[] Scale;
        public BeetState[] State;
        public byte[] Field;
        float[] grip, rest;
        Vector3[] vel, spin;
        Transform[] homing;
        bool[] slept;
        int[] zoneOf;
        public int[] Planted, Sold; // per field
        readonly List<int> active = new List<int>(4096);
        /// <summary>Beets in the air or still sliding: each one costs a little every frame until it settles.</summary>
        public int Flying => active.Count;
        /// <summary>The old rule, for measuring it: settle only once nearly still (dev "-oldsettle").</summary>
        public static bool OldSettle;

        const int C = 4; // grid cell metres
        int gw, gh;
        int[] head, next, prev, cellOf;
        float[] cellY;
        /// <summary>Lane AB: copies of the grid lists and cell heights that the draw job reads (GraphicsBuffer path only).
        /// Link and Unlink keep them in step; only beets that change cell touch them.</summary>
        NativeArray<int> headN, nextN, countN, nearN;
        NativeArray<float> cellYN;
        NativeArray<uint> idsN;
        bool mirror;
        WorldData W;

        struct Gpu
        {
            public Vector3 p;
            public float s;
            public Quaternion q;
        }
        Gpu[] gpu;
        GraphicsBuffer gbuf, vis;
        /// <summary>Lane AB: on Metal a SetData into an ordinary GraphicsBuffer costs about as much as copying the whole
        /// buffer (~1 ms for the 8 MB of beets, ~0.2 ms for the 2 MB visible list), however few beets it sends; late game
        /// that was 2-8 calls a frame. Buffers made for LockBufferForWrite take the same SetData in microseconds and keep
        /// the parts not written (checked against GPU reads in between). The beets are written in place (a moved beet may
        /// show its new pose a frame early); the visible list changes completely every frame, so each draw takes the
        /// next of three, and a frame the GPU is still drawing keeps its own.</summary>
        GraphicsBuffer[] visRing;
        int visAt;
        const GraphicsBuffer.UsageFlags Direct = GraphicsBuffer.UsageFlags.LockBufferForWrite;
        GraphicsBuffer NextVis()
        {
            visAt = (visAt + 1) % visRing.Length;
            return vis = visRing[visAt];
        }
        uint[] visIds;
        bool[] dirty;
        const int BL = 256;
        const int L = 4;
        MaterialPropertyBlock[] mpb;
        readonly int[] lodCount = new int[L * 2]; // slots 0..3 the levels, 4..7 the same levels in a crossfade band
        Material fadeMat;
        uint[][] lodIds;
        public int Hot = -1;
        public int Drawn { get; private set; }

        public void Init(WorldData w)
        {
            I = this;
            W = w;
            N = w.BeetCount;
            mpb = new MaterialPropertyBlock[L * 2];
            for (int l = 0; l < L * 2; l++) mpb[l] = new MaterialPropertyBlock();
            Pos = new Vector3[N];
            Rot = new Quaternion[N];
            Scale = new float[N];
            State = new BeetState[N];
            Field = w.BeetField;
            grip = new float[N];
            rest = new float[N];
            vel = new Vector3[N];
            spin = new Vector3[N];
            homing = new Transform[N];
            slept = new bool[N];
            next = new int[N];
            prev = new int[N];
            cellOf = new int[N];
            Planted = new int[w.Meta.fields.Length];
            Sold = new int[Planted.Length];
            zoneOf = System.Array.ConvertAll(w.Meta.fields, f => f.zone);
            gw = w.W / C + 2;
            gh = w.H / C + 2;
            head = new int[gw * gh];
            cellY = new float[gw * gh];
            for (int i = 0; i < head.Length; i++)
            {
                head[i] = -1;
                cellY[i] = w.Height(w.X0 + (i % gw + .5f) * C, w.Z0 + (i / gw + .5f) * C);
            }
            gpu = new Gpu[N];
            dirty = new bool[N / BL + 1];
            if (PlantTex.Needed) // the managed pick's lists (the job has its own)
            {
                visIds = new uint[N * 2]; // cells in a crossfade band are drawn at two levels
                lodIds = new uint[L * 2][];
                for (int l = 0; l < L * 2; l++) lodIds[l] = new uint[N];
            }
            if (!PlantTex.Needed)
            {
                // -plainbuf (harness A/B): the ordinary buffers, as before lane AB
                bool plain = System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-plainbuf") >= 0;
                var use = plain ? GraphicsBuffer.UsageFlags.None : Direct;
                gbuf = new GraphicsBuffer(GraphicsBuffer.Target.Structured, use, N, 32);
                visRing = new GraphicsBuffer[plain ? 1 : 3];
                for (int k = 0; k < visRing.Length; k++) visRing[k] = new GraphicsBuffer(GraphicsBuffer.Target.Structured, use, N * 2, 4);
                vis = visRing[0];
                Dispose();
                headN = new NativeArray<int>(head.Length, Allocator.Persistent);
                nextN = new NativeArray<int>(N, Allocator.Persistent);
                cellYN = new NativeArray<float>(cellY, Allocator.Persistent);
                idsN = new NativeArray<uint>(N * L * 2, Allocator.Persistent, NativeArrayOptions.UninitializedMemory);
                countN = new NativeArray<int>(L * 2 + 1, Allocator.Persistent);
                nearN = new NativeArray<int>(1024, Allocator.Persistent, NativeArrayOptions.UninitializedMemory);
                mirror = true;
            }
            ReplantAll();
            CropMap.Init(w, N);
        }

        void OnDestroy()
        {
            gbuf?.Dispose();
            if (visRing != null)
                foreach (var v in visRing) v.Dispose();
            if (fadeMat) Destroy(fadeMat);
            Dispose();
        }
        void Dispose()
        {
            pick.Complete();
            busy = false;
            mirror = false;
            if (headN.IsCreated) headN.Dispose();
            if (nextN.IsCreated) nextN.Dispose();
            if (cellYN.IsCreated) cellYN.Dispose();
            if (idsN.IsCreated) idsN.Dispose();
            if (countN.IsCreated) countN.Dispose();
            if (nearN.IsCreated) nearN.Dispose();
        }

        public void ReplantAll()
        {
            active.Clear();
            for (int i = 0; i < head.Length; i++) head[i] = -1;
            if (mirror)
            {
                pick.Complete();
                for (int i = 0; i < head.Length; i++) headN[i] = -1;
            }
            System.Array.Clear(Planted, 0, Planted.Length);
            System.Array.Clear(Sold, 0, Sold.Length);
            for (int i = 0; i < N; i++)
            {
                cellOf[i] = -1;
                Plant(i);
            }
        }

        void Plant(int i)
        {
            float x = W.BeetX[i], z = W.BeetZ[i];
            uint h = (uint)i * 2654435761u;
            float r1 = (h & 1023) / 1023f, r2 = ((h >> 10) & 1023) / 1023f;
            Pos[i] = new Vector3(x, W.Height(x, z), z);
            Rot[i] = Quaternion.Euler(r1 * 9 - 4, r2 * 360, r2 * 9 - 4);
            Scale[i] = .98f + r1 * .34f;
            if (State[i] != BeetState.Planted) CropMap.Planted(i, 1);
            State[i] = BeetState.Planted;
            packDirty = true;
            grip[i] = Resist(i);
            homing[i] = null;
            Planted[Field[i]]++;
            Link(i);
            Push(i);
        }

        /// <summary>Later zones grow stubborn beets, by zone id (see design/world.md); the secret patches are easy. The story
        /// visits the lands in id order, so this climbs evenly (+30..50 a land) with the tools you have by then; the first
        /// lands are gentle because only the hands and the pitchfork are in reach there. The Canyon jumps (+90): by then the
        /// kit is bought out and it went in 8 minutes (round 4).</summary>
        internal static readonly float[] resist = { 75, 85, 115, 155, 200, 250, 300, 390, 440, 470, 100, 120 };
        float Resist(int i)
        {
            uint h = (uint)i * 40503u;
            return resist[Mathf.Min(W.Meta.fields[Field[i]].zone, resist.Length - 1)] * (.75f + (h >> 4 & 255) / 255f * .5f);
        }

        // ---- grid ---------------------------------------------------------------
        int CellAt(Vector3 p) => Mathf.Clamp((int)((p.z - W.Z0) / C), 0, gh - 1) * gw
                                 + Mathf.Clamp((int)((p.x - W.X0) / C), 0, gw - 1);
        void Link(int i)
        {
            int c = CellAt(Pos[i]);
            if (cellOf[i] == c) return;
            Unlink(i);
            cellOf[i] = c;
            next[i] = head[c];
            prev[i] = -1;
            if (head[c] >= 0) prev[head[c]] = i;
            head[c] = i;
            if (mirror)
            {
                nextN[i] = next[i];
                headN[c] = i;
            }
        }
        void Unlink(int i)
        {
            int c = cellOf[i];
            if (c < 0) return;
            if (prev[i] >= 0)
            {
                next[prev[i]] = next[i];
                if (mirror) nextN[prev[i]] = next[i];
            }
            else
            {
                head[c] = next[i];
                if (mirror) headN[c] = next[i];
            }
            if (next[i] >= 0) prev[next[i]] = prev[i];
            cellOf[i] = -1;
        }
        void Push(int i)
        {
            gpu[i] = new Gpu { p = Pos[i], s = State[i] == BeetState.Gone ? 0 : Scale[i], q = Rot[i] };
            dirty[i / BL] = true;
        }

        public bool Shown(int i) => gpu[i].s > 0;
        /// <summary>Draw one beet at part of its size, without changing the beet.</summary>
        public void Resize(int i, float k)
        {
            gpu[i].s = State[i] == BeetState.Gone ? 0 : Scale[i] * k;
            dirty[i / BL] = true;
        }

        // ---- queries ------------------------------------------------------------
        public const int AnyLoose = 1 << (int)BeetState.Flying | 1 << (int)BeetState.Loose,
                         OnlyPlanted = 1 << (int)BeetState.Planted;
        public void Query(Vector3 p, float r, int mask, List<int> outp, int max = int.MaxValue)
        {
            outp.Clear();
            int x0 = Mathf.Clamp((int)((p.x - r - W.X0) / C), 0, gw - 1),
                x1 = Mathf.Clamp((int)((p.x + r - W.X0) / C), 0, gw - 1);
            int z0 = Mathf.Clamp((int)((p.z - r - W.Z0) / C), 0, gh - 1),
                z1 = Mathf.Clamp((int)((p.z + r - W.Z0) / C), 0, gh - 1);
            float rr = r * r;
            for (int z = z0; z <= z1; z++)
                for (int x = x0; x <= x1; x++)
                    for (int i = head[z * gw + x]; i >= 0; i = next[i])
                        if ((mask >> (int)State[i] & 1) != 0 && (Pos[i] - p).sqrMagnitude < rr)
                        {
                            outp.Add(i);
                            if (outp.Count >= max) return;
                        }
        }
        public int ZoneOf(int i) => zoneOf[Field[i]];
        public int Nearest(Vector3 p, float r, int mask, int zone = -1)
        {
            int best = -1;
            float bd = r * r;
            int x0 = Mathf.Clamp((int)((p.x - r - W.X0) / C), 0, gw - 1),
                x1 = Mathf.Clamp((int)((p.x + r - W.X0) / C), 0, gw - 1);
            int z0 = Mathf.Clamp((int)((p.z - r - W.Z0) / C), 0, gh - 1),
                z1 = Mathf.Clamp((int)((p.z + r - W.Z0) / C), 0, gh - 1);
            for (int z = z0; z <= z1; z++)
                for (int x = x0; x <= x1; x++)
                    for (int i = head[z * gw + x]; i >= 0; i = next[i])
                        if ((mask >> (int)State[i] & 1) != 0 && !IsHoming(i) && (zone < 0 || zoneOf[Field[i]] == zone))
                        {
                            float d = (Pos[i] - p).sqrMagnitude;
                            if (d < bd)
                            {
                                bd = d;
                                best = i;
                            }
                        }
            return best;
        }
        /// <summary>Widening ring search, used by robots looking for work.</summary>
        public int FindFar(Vector3 p, float maxR, int mask, int zone = -1)
        {
            for (float r = 3; r < maxR * 1.8f; r *= 1.8f)
            {
                int i = Nearest(p, Mathf.Min(r, maxR), mask, zone);
                if (i >= 0) return i;
            }
            return -1;
        }

        // ---- actions ------------------------------------------------------------
        public float Grip01(int i) => Mathf.Clamp01(1 - grip[i] / Resist(i));
        /// <summary>Tug a planted beet. Returns true once it pops out.</summary>
        public bool Pull(int i, float power, Vector3 toss)
        {
            if (State[i] != BeetState.Planted) return false;
            grip[i] -= power;
            if (grip[i] > 0)
            {
                float k = 1 - grip[i] / Resist(i);
                Pos[i].y = W.Height(Pos[i]) + k * .17f;
                Rot[i] = Quaternion.Euler(Random.Range(-11f, 11f) * (.4f + k), Rot[i].eulerAngles.y,
                                          Random.Range(-11f, 11f) * (.4f + k));
                Push(i);
                tug = new Vector4(Pos[i].x, Pos[i].z, Time.timeSinceLevelLoad, .7f + k * .6f); // its leaves shake (drawing only)
                return false;
            }
            Loosen(i, toss);
            return true;
        }
        public void Loosen(int i, Vector3 v)
        {
            if (State[i] == BeetState.Planted)
            {
                Planted[Field[i]]--;
                CropMap.Planted(i, -1);
                Pos[i].y += .22f;
                Game.I.OnUprooted(i);
            }
            if (State[i] == BeetState.Gone) return;
            if (State[i] != BeetState.Flying)
            {
                State[i] = BeetState.Flying;
                packDirty = true;
                active.Add(i);
            }
            rest[i] = 0;
            vel[i] = v;
            spin[i] = new Vector3(Random.Range(-1f, 1f), Random.Range(-.4f, .4f), Random.Range(-1f, 1f)) * 420;
        }
        public void Shove(int i, Vector3 v)
        {
            if (State[i] == BeetState.Loose)
            {
                State[i] = BeetState.Flying;
                packDirty = true;
                active.Add(i);
                rest[i] = 0;
                spin[i] = Random.insideUnitSphere * 160;
                vel[i] = v;
            }
            else if (State[i] == BeetState.Flying)
                vel[i] = v;
        }
        /// <summary>Fly a beet into someone's bag. Already counted as taken.</summary>
        public void Home(int i, Transform t)
        {
            if (State[i] == BeetState.Gone) return;
            if (State[i] != BeetState.Flying) Loosen(i, Vector3.up * 2);
            homing[i] = t;
            packDirty = true;
            vel[i] = Vector3.up * Random.Range(1.5f, 3f) + Random.insideUnitSphere;
        }
        public bool IsHoming(int i) => !ReferenceEquals(homing[i], null);
        public void Remove(int i)
        {
            if (State[i] == BeetState.Gone) return;
            if (State[i] == BeetState.Planted)
            {
                Planted[Field[i]]--;
                CropMap.Planted(i, -1);
            }
            State[i] = BeetState.Gone;
            packDirty = true;
            homing[i] = null;
            Unlink(i);
            Push(i);
        }

        /// <summary>Lane X: sorts beet indices nearest a point first, without a lambda's garbage.</summary>
        public class NearFirst : IComparer<int>
        {
            Vector3[] pos;
            Vector3 a;
            public void At(Vector3[] p, Vector3 at)
            {
                pos = p;
                a = at;
            }
            public int Compare(int x, int y) => (pos[x] - a).sqrMagnitude.CompareTo((pos[y] - a).sqrMagnitude);
        }
        readonly List<int> tmp = new List<int>(1024);
        public int Explode(Vector3 c, float r, float power = 99999, float kick = 1)
        {
            Query(c, r, OnlyPlanted | AnyLoose, tmp);
            int n = 0;
            foreach (int i in tmp)
            {
                if (IsHoming(i)) continue;
                Vector3 d = Pos[i] - c;
                float k = 1 - d.magnitude / r;
                d.y = 0;
                var v = d.normalized * (1 + 3.2f * k) * kick + Vector3.up * (2.5f + 5.5f * k) * Random.Range(.6f, 1.1f) * kick;
                if (State[i] == BeetState.Planted)
                {
                    if (Pull(i, power, v)) n++;
                }
                else
                    Shove(i, v);
            }
            return n;
        }

        /// <summary>The barn lever: any beet that ended somewhere silly goes back to its row, loose.</summary>
        public int Rescue()
        {
            int n = 0;
            for (int i = 0; i < N; i++)
                if (State[i] == BeetState.Loose &&
                    (W.Blocked(Pos[i].x, Pos[i].z) ||
                     (new Vector2(Pos[i].x - W.BeetX[i], Pos[i].z - W.BeetZ[i])).sqrMagnitude > 900))
                {
                    Pos[i] = new Vector3(W.BeetX[i], W.Height(W.BeetX[i], W.BeetZ[i]) + 1, W.BeetZ[i]);
                    Link(i);
                    Shove(i, Vector3.zero);
                    n++;
                }
            return n;
        }

        // ---- simulation -----------------------------------------------------------
        void Update()
        {
            long t0 = CpuProbe.Now;
            Sim();
            CpuProbe.Add(CpuProbe.BeetSim, t0);
        }
        void Sim()
        {
            if (Game.I == null || Game.I.Paused) return;
            float dt = Mathf.Min(Time.deltaTime, .04f);
            for (int a = active.Count - 1; a >= 0; a--)
            {
                int i = active[a];
                if (State[i] != BeetState.Flying)
                {
                    active[a] = active[active.Count - 1];
                    active.RemoveAt(active.Count - 1);
                    continue;
                }
                Vector3 p = Pos[i], v = vel[i];
                var t = homing[i];
                if (!t && !ReferenceEquals(t, null))
                {
                    Remove(i);
                    continue;
                } // whoever was collecting it is gone, but it has been counted
                if (t)
                {
                    Vector3 to = t.position - p;
                    float d = to.magnitude, speed = 9 + 5 / (d + .3f);
                    if (d < .35f || d < speed * dt)
                    {
                        Remove(i);
                        continue;
                    } // also covers low frame rates, where it would orbit
                    v = Vector3.Lerp(v, to / d * speed, 1 - Mathf.Exp(-dt * (Scale[i] > .3f ? 11 : 60)));
                    p += v * dt;
                    Scale[i] = Mathf.Max(.25f, Scale[i] - dt * 1.1f);
                    Rot[i] = Quaternion.Euler(spin[i] * dt) * Rot[i];
                    vel[i] = v;
                    Pos[i] = p;
                    Push(i);
                    continue;
                }
                v.y -= 15 * dt;
                Vector3 q = p + v * dt;
                if (W.Blocked(q.x, q.z) && !W.Blocked(p.x, p.z))
                {
                    if (!W.Blocked(q.x, p.z))
                        v.z *= -.4f;
                    else if (!W.Blocked(p.x, q.z))
                        v.x *= -.4f;
                    else
                    {
                        v.x *= -.4f;
                        v.z *= -.4f;
                    }
                    q.x = p.x;
                    q.z = p.z;
                }
                float g = W.Height(q.x, q.z) + .1f;
                if (q.y < g)
                {
                    q.y = g;
                    if (v.y < -2.2f)
                    {
                        v.y *= -.34f;
                        v.x *= .62f;
                        v.z *= .62f;
                        spin[i] *= .5f;
                    }
                    else
                    {
                        Vector3 n = W.Normal(q.x, q.z);
                        v.y = 0;
                        v.x = v.x * (1 - 5 * dt) + n.x * 5 * dt;
                        v.z = v.z * (1 - 5 * dt) + n.z * 5 * dt;
                        spin[i] *= 1 - 9 * dt;
                        var flat = Quaternion.FromToRotation(Rot[i] * Vector3.up,
                                                             Vector3.ProjectOnPlane(Rot[i] * Vector3.up, n).normalized) *
                                   Rot[i];
                        Rot[i] = Quaternion.Slerp(Rot[i], flat, dt * 14);
                        // on a slope steeper than ~17 degrees the push downhill outruns the friction, so a beet there
                        // (or one pinned against a cliff foot) never got slow enough to settle and stayed in the active list
                        // for good: hundreds by the late game. So whatever still slides after a few seconds on the ground stops.
                        if ((v.x * v.x + v.z * v.z < .09f && Quaternion.Angle(Rot[i], flat) < 4) || ((rest[i] += dt) > 3 && !OldSettle))
                        {
                            State[i] = BeetState.Loose;
                            active[a] = active[active.Count - 1];
                            active.RemoveAt(active.Count - 1);
                        }
                    }
                }
                Rot[i] = Quaternion.Euler(spin[i] * dt) * Rot[i];
                Pos[i] = q;
                vel[i] = v;
                Link(i);
                Push(i);
            }
        }

        // ---- drawing ----------------------------------------------------------------
        static readonly Plane[] planes = new Plane[6];
        public static float Quality = 1;
        /// <summary>How far above its cell a beet might be flying. Only trailer shots throw them higher than the usual few metres.</summary>
        public static float Tall;
        Texture2D[] pages;
        Gpu[] shown;
        Vector4 tug;
        // lane X: named in a development build's profiler (free in a release build)
        static readonly Unity.Profiling.ProfilerMarker drawMark = new Unity.Profiling.ProfilerMarker("BeetWorld.Draw");
        public void Draw(Camera cam)
        {
            DrawBegin(cam);
            DrawEnd();
        }
        /// <summary>Lane AB: starts this frame's pick of visible beets as a Burst job (Game draws the grass meanwhile, whose
        /// jobs run beside it), then DrawEnd finishes the closest cells, uploads and queues the draws. The web (no
        /// structured buffers) keeps the managed pick (DrawNow).</summary>
        public void DrawBegin(Camera cam)
        {
            long t0 = CpuProbe.Now;
            using (drawMark.Auto())
            {
                if (mirror && PickMode > 0) Schedule(cam);
                else DrawNow(cam);
            }
            CpuProbe.Add(CpuProbe.BeetDraw, t0);
        }
        public void DrawEnd()
        {
            if (!busy) return;
            long t0 = CpuProbe.Now;
            using (drawMark.Auto()) Finish();
            CpuProbe.Add(CpuProbe.BeetDraw, t0);
        }

        // ---- the pick as a job (lane AB; it was ~0.6 ms of managed loop a frame in a release build, 1.4 in a dev one) ----
        [BurstCompile]
        struct Pick : IJob
        {
            [ReadOnly] public NativeArray<int> head, next;
            [ReadOnly] public NativeArray<float> cellY;
            public NativeArray<uint> ids; // L*2 slots of N each
            public NativeArray<int> count; // per slot, then the number of near cells
            [WriteOnly] public NativeArray<int> near;
            public float4 p0, p1, p2, p3;
            public float3 cp;
            public float x0w, z0w, far, d0, d1, d2, w1, tall;
            public int gw, n, xa, xb, za, zb;
            public bool cave;
            public void Execute()
            {
                for (int k = 0; k < L * 2; k++) count[k] = 0;
                int nn = 0;
                for (int z = za; z <= zb; z++)
                    for (int x = xa; x <= xb; x++)
                    {
                        int c = z * gw + x, i = head[c];
                        if (i < 0) continue;
                        float cy = cellY[c];
                        if ((cy < -15) != cave) continue;
                        var m = new float3(x0w + (x + .5f) * C, cy + .6f, z0w + (z + .5f) * C);
                        float d = math.distance(m, cp);
                        if (d > far) continue;
                        float rad = (d < 18 ? 9f : 4.2f) + tall;
                        if (math.dot(p0.xyz, m) + p0.w < -rad || math.dot(p1.xyz, m) + p1.w < -rad ||
                            math.dot(p2.xyz, m) + p2.w < -rad || math.dot(p3.xyz, m) + p3.w < -rad) continue;
                        if (d < d0 + 4) // the closest cells pick a mesh beet by beet: on the main thread, which has the positions
                        {
                            if (nn < near.Length) near[nn++] = c;
                            continue;
                        }
                        int l = d < d1 ? 1 : d < d2 ? 2 : 3;
                        int l2 = math.abs(d - d1) < w1 + 6 ? (l == 1 ? 2 : 1) : -1;
                        if (l2 >= 0)
                        {
                            l += L;
                            l2 += L;
                        }
                        int b = l * n, k1 = count[l];
                        for (int j = i; j >= 0; j = next[j]) ids[b + k1++] = (uint)j;
                        count[l] = k1;
                        if (l2 >= 0)
                        {
                            b = l2 * n;
                            k1 = count[l2];
                            for (int j = i; j >= 0; j = next[j]) ids[b + k1++] = (uint)j;
                            count[l2] = k1;
                        }
                    }
                count[L * 2] = nn;
            }
        }
        static float4 F4(Plane p) => new float4(p.normal.x, p.normal.y, p.normal.z, p.distance);
        JobHandle pick;
        bool busy;
        /// <summary>How the GraphicsBuffer path picks: 0 the managed loop (as before lane AB), 1 a Burst job on a worker while
        /// the grass is drawn, 2 the Burst job right here on the main thread (no wait on a worker; measured best, see
        /// integration-notes). Dev "-pick N" / "-pickab" (CpuProbe) switch it for in-run comparisons.</summary>
        public static int PickMode = 2;
        Camera drawCam;
        Vector3 drawAt;
        float dq, dFar, dd0, dd1, dw1;
        void Schedule(Camera cam)
        {
            pick.Complete();
            Vector3 cp = cam.transform.position;
            GeometryUtility.CalculateFrustumPlanes(cam, planes);
            bool cave = cp.y < -15;
            float q = Quality;
            float d0 = 4.6f * q, d1 = 13 * q, d2 = 40 * q, far = 250 * q;
            float w1 = 2.5f * q;
            var job = new Pick
            {
                head = headN, next = nextN, cellY = cellYN, ids = idsN, count = countN, near = nearN,
                p0 = F4(planes[0]), p1 = F4(planes[1]), p2 = F4(planes[2]), p3 = F4(planes[3]), cp = cp,
                x0w = W.X0, z0w = W.Z0, far = far, d0 = d0, d1 = d1, d2 = d2, w1 = w1, tall = Tall, gw = gw, n = N, cave = cave,
                xa = Mathf.Clamp((int)((cp.x - far - W.X0) / C) - 1, 0, gw - 1), xb = Mathf.Clamp((int)((cp.x + far - W.X0) / C) + 1, 0, gw - 1),
                za = Mathf.Clamp((int)((cp.z - far - W.Z0) / C) - 1, 0, gh - 1), zb = Mathf.Clamp((int)((cp.z + far - W.Z0) / C) + 1, 0, gh - 1)
            };
            long tp = CpuProbe.Now;
            if (PickMode == 1)
            {
                pick = job.Schedule();
                JobHandle.ScheduleBatchedJobs();
            }
            else
            {
                job.Run();
                pick = default;
            }
            CpuProbe.Add(CpuProbe.Pick, tp);
            busy = true;
            drawCam = cam;
            drawAt = cp;
            dq = q;
            dFar = cave ? 0 : far;
            dd0 = d0;
            dd1 = d1;
            dw1 = w1;
            // meanwhile on this thread: the moved beets to the GPU (runs of changed blocks, gaps of up to two unchanged
            // ones included, in one call each: robots working all over the map dirty dozens of blocks a frame), and a
            // slice of the crop map
            long tu = CpuProbe.Now;
            for (int b = 0; b < dirty.Length; b++)
                if (dirty[b])
                {
                    int e = b;
                    for (int k = b + 1; k < dirty.Length && k <= e + 3; k++)
                        if (dirty[k]) e = k;
                    for (int k = b; k <= e; k++) dirty[k] = false;
                    int s = b * BL;
                    gbuf.SetData(gpu, s, s, Mathf.Min((e + 1) * BL, N) - s);
                    CpuProbe.Count(CpuProbe.Calls, 1);
                    CpuProbe.Count(CpuProbe.Blocks, e - b + 1);
                    b = e;
                }
            CpuProbe.Add(CpuProbe.Upload, tu);
            CropMap.Step(State, dFar); // beyond far, the terrain paints the crop rows
        }
        void Finish()
        {
            busy = false;
            long tp = CpuProbe.Now;
            pick.Complete();
            CpuProbe.Add(CpuProbe.Pick, tp);
            tp = CpuProbe.Now;
            var cam = drawCam;
            Vector3 cp = drawAt;
            for (int l = 0; l < L * 2; l++) lodCount[l] = countN[l];
            // the closest cells, beet by beet (a few dozen cells at most)
            int nn = countN[L * 2];
            float d0 = dd0, d1 = dd1, w1 = dw1;
            for (int k = 0; k < nn; k++)
            {
                int c = nearN[k];
                var m = new Vector3(W.X0 + (c % gw + .5f) * C, cellY[c] + .6f, W.Z0 + (c / gw + .5f) * C);
                float d = Vector3.Distance(m, cp);
                bool fade = d + 6 > d1 - w1; // a beet at this cell's far side may already be fading to the next level
                for (int i = head[c]; i >= 0; i = next[i])
                {
                    int lv = (Pos[i] - cp).sqrMagnitude < d0 * d0 ? 0 : 1;
                    if (fade && lv == 1)
                    {
                        idsN[(L + 1) * N + lodCount[L + 1]++] = (uint)i;
                        idsN[(L + 2) * N + lodCount[L + 2]++] = (uint)i;
                    }
                    else idsN[lv * N + lodCount[lv]++] = (uint)i;
                }
            }
            int off = 0;
            NextVis();
            for (int l = 0; l < L * 2; l++)
            {
                if (lodCount[l] > 0) vis.SetData(idsN, l * N, off, lodCount[l]);
                off += lodCount[l];
            }
            Drawn = off;
            CpuProbe.Add(CpuProbe.Vis, tp);
            if (off == 0) return;
            tp = CpuProbe.Now;
            Submit(cam, cp, null, 250 * dq, d1, w1);
            CpuProbe.Add(CpuProbe.Submit, tp);
        }
        void DrawNow(Camera cam)
        {
            if (lodIds == null) // the GraphicsBuffer path in PickMode 0 (comparisons only)
            {
                visIds = new uint[N * 2];
                lodIds = new uint[L * 2][];
                for (int l = 0; l < L * 2; l++) lodIds[l] = new uint[N];
            }
            long tu = CpuProbe.Now;
            if (gbuf != null)
                for (int b = 0; b < dirty.Length; b++)
                    if (dirty[b])
                    {
                        int s = b * BL;
                        gbuf.SetData(gpu, s, s, Mathf.Min(BL, N - s));
                        dirty[b] = false;
                        CpuProbe.Count(CpuProbe.Calls, 1);
                        CpuProbe.Count(CpuProbe.Blocks, 1);
                    }
            CpuProbe.Add(CpuProbe.Upload, tu);
            Vector3 cp = cam.transform.position;
            GeometryUtility.CalculateFrustumPlanes(cam, planes);
            System.Array.Clear(lodCount, 0, L * 2);
            bool cave = cp.y < -15;
            float q = Quality;
            float d0 = 4.6f * q, d1 = 13 * q, d2 = 40 * q, far = 250 * q; // the far fields shrink away in the shader, not pop
            float w1 = 2.5f * q; // half width of the dithered crossfade at d1
            CropMap.Step(State, cave ? 0 : far); // beyond far, the terrain paints the crop rows
            for (int c = 0; c < head.Length; c++)
            {
                int i = head[c];
                if (i < 0) continue;
                float cy = cellY[c];
                if ((cy < -15) != cave) continue;
                Vector3 m = new Vector3(W.X0 + (c % gw + .5f) * C, cy + .6f, W.Z0 + (c / gw + .5f) * C);
                float d = Vector3.Distance(m, cp);
                if (d > far) continue;
                float rad = (d < 18 ? 9f : 4.2f) + Tall;
                bool inside = true;
                for (int k = 0; k < 4; k++)
                    if (planes[k].GetDistanceToPoint(m) < -rad)
                    {
                        inside = false;
                        break;
                    }
                if (!inside) continue;
                if (d < d0 + 4) // the closest cells pick a mesh beet by beet
                {
                    bool fade = d + 6 > d1 - w1; // a beet at this cell's far side may already be fading to the next level
                    for (; i >= 0; i = next[i])
                    {
                        int k = (Pos[i] - cp).sqrMagnitude < d0 * d0 ? 0 : 1;
                        if (fade && k == 1)
                        {
                            lodIds[L + 1][lodCount[L + 1]++] = (uint)i;
                            lodIds[L + 2][lodCount[L + 2]++] = (uint)i;
                        }
                        else lodIds[k][lodCount[k]++] = (uint)i;
                    }
                    continue;
                }
                int l = d < d1 ? 1 : d < d2 ? 2 : 3;
                // within reach of a switch distance (cells are 8 m: a beet may sit ~6 m from the centre), draw both levels
                int l2 = Mathf.Abs(d - d1) < w1 + 6 ? (l == 1 ? 2 : 1) : -1; // (the 40 m switch is between the two smallest meshes: a
                // band there would double a wide ring of beets from the air for a pop nobody sees, so it just switches)
                if (l2 >= 0) // both levels, through the dithering variant
                {
                    l += L;
                    l2 += L;
                }
                var arr = lodIds[l];
                int n = lodCount[l];
                for (int j = i; j >= 0; j = next[j]) arr[n++] = (uint)j;
                lodCount[l] = n;
                if (l2 >= 0)
                {
                    arr = lodIds[l2];
                    n = lodCount[l2];
                    for (int j = i; j >= 0; j = next[j]) arr[n++] = (uint)j;
                    lodCount[l2] = n;
                }
            }
            int off = 0;
            for (int l = 0; l < L * 2; l++)
            {
                System.Array.Copy(lodIds[l], 0, visIds, off, lodCount[l]);
                off += lodCount[l];
            }
            Drawn = off;
            if (off == 0) return;
            Texture2D page = null;
            if (gbuf != null)
                NextVis().SetData(visIds, 0, 0, off);
            else
                page = Upload(off);
            Submit(cam, cp, page, far, d1, w1);
        }
        /// <summary>The draws themselves, one per level slot that has beets, in slot order (the ids are laid out that way).</summary>
        void Submit(Camera cam, Vector3 cp, Texture2D page, float far, float d1, float w1)
        {
            int off = 0;
            Shader.SetGlobalVector("_BeetHotPos", Hot >= 0 ? new Vector4(Pos[Hot].x, Pos[Hot].y, Pos[Hot].z, 1) : Vector4.zero);
            Shader.SetGlobalVector("_BeetTug", tug);
            if (!fadeMat)
            {
                fadeMat = new Material(material) { name = material.name + " (crossfade)" };
                fadeMat.EnableKeyword("_LODFADE");
            }
            for (int sl = 0; sl < L * 2; sl++)
            {
                int n = lodCount[sl];
                if (n == 0) continue;
                int l = sl % L;
                var mb = mpb[sl];
                if (page)
                    mb.SetTexture("_PlantTex", page);
                else
                {
                    mb.SetBuffer("_Plants", gbuf);
                    mb.SetBuffer("_Visible", vis);
                }
                mb.SetInteger("_Offset", off);
                mb.SetFloat("_FadeFar", far);
                mb.SetVector("_LodFade", l == 0 ? new Vector4(-1000, 1e5f, 1, 1) : l == 1 ? new Vector4(-1000, d1, 1, w1)
                                             : l == 2 ? new Vector4(d1, 1e5f, w1, 1) : new Vector4(-1000, 1e5f, 1, 1));
                var rp = new RenderParams(sl >= L ? fadeMat : material) { matProps = mb, worldBounds = new Bounds(cp, Vector3.one * 900),
                                                      shadowCastingMode = l == 1 || (l == 2 && Quality >= .9f) ? UnityEngine.Rendering.ShadowCastingMode.On
                                                                                                               : UnityEngine.Rendering.ShadowCastingMode.Off,
                                                      receiveShadows = true, camera = cam,
                                                      motionVectorMode = l < 3 ? MotionVectorGenerationMode.Object : MotionVectorGenerationMode.Camera }; // own motion vectors (TAA) where sway shows
                Graphics.RenderMeshPrimitives(rp, l == 0 ? lod0 : l == 1 ? lod1 : l == 2 ? lod2 : lod3, 0, n);
                if (l == 0) // the finest mesh borrows its neighbour's shadow
                {
                    rp.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly;
                    Graphics.RenderMeshPrimitives(rp, lod1, 0, n);
                }
                off += n;
            }
        }
        /// <summary>The web path: this frame's visible beets go into a float texture instead of a buffer.</summary>
        Texture2D Upload(int n)
        {
            pages ??= new Texture2D[8];
            int k = 0;
            while ((16 << k) * PlantTex.Row < n) k++;
            int size = (16 << k) * PlantTex.Row;
            if (shown == null || shown.Length < size) shown = new Gpu[size];
            for (int i = 0; i < n; i++) shown[i] = gpu[visIds[i]];
            if (!pages[k]) pages[k] = PlantTex.Make(16 << k);
            // lane X: into the texture's own memory (SetPixelData(array) boxes an element: garbage every frame on the web)
            var px = pages[k].GetPixelData<Gpu>(0);
            Unity.Collections.NativeArray<Gpu>.Copy(shown, px, Mathf.Min(size, px.Length));
            pages[k].Apply(false);
            return pages[k];
        }

        // ---- save -------------------------------------------------------------------------
        /// <summary>Lane AC: the autosave's beets. The packed bytes and the stream are kept between saves, and a save that
        /// finds no beet changed since the last one reuses its string (each Pack made ~64 KB of bytes, a copy of the
        /// stream and the string: garbage every minute).</summary>
        byte[] packB, packWas;
        System.IO.MemoryStream packMs;
        string packed;
        bool packDirty = true;
        public string Pack()
        {
            if (!packDirty && packed != null) return packed;
            int len = N / 4 + 1;
            if (packB == null || packB.Length != len)
            {
                packB = new byte[len];
                packWas = new byte[len];
                packed = null;
            }
            var b = packB;
            System.Array.Clear(b, 0, len);
            var st = State;
            var hm = homing;
            for (int i = 0; i < N; i++)
                b[i >> 2] |= (byte)((st[i] == BeetState.Gone || !ReferenceEquals(hm[i], null) ? 2
                                     : st[i] == BeetState.Planted                              ? 0
                                                                                               : 1)
                                    << ((i & 3) * 2));
            packDirty = false;
            if (packed != null && System.MemoryExtensions.SequenceEqual(new System.ReadOnlySpan<byte>(b), new System.ReadOnlySpan<byte>(packWas))) return packed;
            System.Buffer.BlockCopy(b, 0, packWas, 0, len);
            packMs ??= new System.IO.MemoryStream(len);
            packMs.SetLength(0);
            using (var z = new System.IO.Compression.DeflateStream(packMs, System.IO.Compression.CompressionLevel.Fastest, true))
                z.Write(b, 0, len);
            return packed = System.Convert.ToBase64String(packMs.GetBuffer(), 0, (int)packMs.Length);
        }
        public void Unpack(string s)
        {
            packDirty = true;
            var b = new byte[N / 4 + 1];
            using (var z = new System.IO.Compression.DeflateStream(new System.IO.MemoryStream(System.Convert.FromBase64String(s)),
                                                                   System.IO.Compression.CompressionMode.Decompress))
            {
                int o = 0, n;
                while ((n = z.Read(b, o, b.Length - o)) > 0) o += n;
            }
            for (int i = 0; i < N; i++)
            {
                int st = b[i >> 2] >> ((i & 3) * 2) & 3;
                if (st == 0) continue;
                Planted[Field[i]]--;
                CropMap.Planted(i, -1);
                if (st == 2)
                {
                    State[i] = BeetState.Gone;
                    Unlink(i);
                }
                else
                {
                    State[i] = BeetState.Loose;
                    Pos[i].y += .1f;
                    Rot[i] = Quaternion.Euler(88, Random.Range(0, 360), 0);
                }
                Push(i);
            }
        }
    }

    /// <summary>WebGL and some consoles have no structured buffers. Plants are stored there as two texels each, 512 to a row.</summary>
    public static class PlantTex
    {
        public const int Row = 512;
        public static readonly bool Needed = Check();
        static bool Check()
        {
            bool old = SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.OpenGLES3 || SystemInfo.graphicsShaderLevel < 45;
            if (old) Shader.EnableKeyword("_PLANT_TEX");
            return old;
        }
        public static Texture2D Make(int rows) => new Texture2D(Row * 2, rows, TextureFormat.RGBAFloat, false, true) { filterMode = FilterMode.Point };
    }
}
