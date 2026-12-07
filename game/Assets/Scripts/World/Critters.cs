using UnityEngine;
using UnityEngine.Rendering;

namespace Beets
{
    /// <summary>
    /// The little lives around the player: butterflies over the meadows, bees round hives and sunflowers, moths at the
    /// lamps after dark, flocks of birds that peck about and scatter when you charge them, gulls over the beach and fish
    /// jumping in the ponds. A fixed pool of each lives near the camera and is drawn instanced; nothing is allocated
    /// after the start, and the numbers follow the graphics quality.
    /// </summary>
    public class Critters : MonoBehaviour
    {
        static Critters I;
        struct Bug
        {
            public Vector3 p, v, home, aim;
            public float t, next, phase, size, flap;
            public byte state; // birds: 0 on the ground, 1 flying, 2 coming in to land; bugs: 0 flying, 1 resting
            public bool on;
            public Color c;
        }
        struct Flock
        {
            public Vector3 home, sky;
            public int n;
            public byte state;
            public float t, wait;
            public bool gull, on;
        }
        const int Fly = 0, Moth = 1, Bee = 2, Bird = 3, Gull = 4, Fish = 5, Kinds = 6, PerFlock = 10, Cap = 80; // Cap: the most of one kind drawn
        readonly Bug[][] pool = { new Bug[40], new Bug[32], new Bug[32], new Bug[6 * PerFlock], new Bug[10], new Bug[6] };
        readonly Flock[] flocks = new Flock[6];
        readonly Matrix4x4[][] mats = new Matrix4x4[Kinds][];
        readonly Vector4[][] cols = new Vector4[Kinds][];
        readonly int[] drawn = new int[Kinds];
        readonly Material[] mat = new Material[Kinds];
        MaterialPropertyBlock mpb;
        Mesh wings, fishMesh;
        Vector3 me, camF, gullHub;
        float q = 1, fishT, dt;
        bool ok;
        static readonly int ColId = Shader.PropertyToID("_Col");
        // zones each kind lives in, as bits; bit 13 is the town square
        const int Meadow = 1 << 0 | 1 << 1 | 1 << 2 | 1 << 4 | 1 << 12 | 1 << 13, Birds = Meadow | 1 << 3 | 1 << 7, Shore = 1 << 5 | 1 << 10;
        static readonly Color[] flyCols = { new Color(1, .55f, .1f), new Color(1, .85f, .2f), new Color(.96f, .95f, .9f), new Color(.3f, .55f, 1),
                                           new Color(.95f, .32f, .45f), new Color(.6f, .35f, .95f) };
        // sparrow brown, starling, blackbird, slate, a rusty thrush
        static readonly Color[] birdCols = { new Color(.24f, .16f, .1f), new Color(.1f, .1f, .13f), new Color(.05f, .045f, .05f), new Color(.2f, .22f, .27f),
                                            new Color(.3f, .17f, .08f) };

        void Start()
        {
            I = this;
            var m = Weather.Mat("FX_Critter");
            if (!m) return; // a scene built before the critters existed
            for (int k = 0; k < Kinds; k++)
            {
                mat[k] = new Material(m) { name = "Critter" + k, enableInstancing = true };
                mat[k].SetFloat("_Kind", k);
                // one size for every kind: Unity fixes an instanced array's length the first time a property is set
                mats[k] = new Matrix4x4[Cap];
                cols[k] = new Vector4[Cap];
            }
            mpb = new MaterialPropertyBlock();
            wings = Wings();
            fishMesh = FishMesh();
            ok = true;
        }

        // ---- meshes: a body cross and two wings split along the span so they can bend ------------------------------
        static Mesh Wings()
        {
            var v = new System.Collections.Generic.List<Vector3>();
            var uv = new System.Collections.Generic.List<Vector4>();
            var t = new System.Collections.Generic.List<int>();
            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector4 ua, Vector4 ub, Vector4 uc, Vector4 ud)
            {
                int s = v.Count;
                v.Add(a); v.Add(b); v.Add(c); v.Add(d);
                uv.Add(ua); uv.Add(ub); uv.Add(uc); uv.Add(ud);
                t.Add(s); t.Add(s + 1); t.Add(s + 2); t.Add(s); t.Add(s + 2); t.Add(s + 3);
            }
            // body, flat and upright, half a metre long for a unit creature
            Quad(new Vector3(-.09f, 0, -.5f), new Vector3(-.09f, 0, .5f), new Vector3(.09f, 0, .5f), new Vector3(.09f, 0, -.5f),
                 new Vector4(0, 0, 0, 0), new Vector4(0, 1, 0, 0), new Vector4(1, 1, 0, 0), new Vector4(1, 0, 0, 0));
            // and side on (w = 2: Critter.shader draws a bird's head, beak and tail in profile here)
            Quad(new Vector3(0, -.07f, -.5f), new Vector3(0, -.07f, .5f), new Vector3(0, .07f, .5f), new Vector3(0, .07f, -.5f),
                 new Vector4(0, 0, 0, 2), new Vector4(0, 1, 0, 2), new Vector4(1, 1, 0, 2), new Vector4(1, 0, 0, 2));
            float[] u = { 0, .35f, .7f, 1 };
            for (int side = -1; side <= 1; side += 2)
                for (int i = 0; i < 3; i++)
                {
                    float x0 = .04f + u[i] * .96f, x1 = .04f + u[i + 1] * .96f;
                    Quad(new Vector3(side * x0, 0, -.4f), new Vector3(side * x0, 0, .4f), new Vector3(side * x1, 0, .4f), new Vector3(side * x1, 0, -.4f),
                         new Vector4(u[i], 0, 1, side), new Vector4(u[i], 1, 1, side), new Vector4(u[i + 1], 1, 1, side), new Vector4(u[i + 1], 0, 1, side));
                }
            var m = new Mesh { name = "Critter" };
            m.SetVertices(v);
            m.SetUVs(0, uv);
            m.SetTriangles(t, 0);
            m.bounds = new Bounds(Vector3.zero, Vector3.one * 2.5f);
            return m;
        }
        static Mesh FishMesh()
        {
            var m = new Mesh { name = "Fish" };
            var v = new System.Collections.Generic.List<Vector3>();
            var uv = new System.Collections.Generic.List<Vector4>();
            for (int i = 0; i <= 4; i++)
            {
                float z = i / 4f - .5f;
                v.Add(new Vector3(0, -.25f, z));
                v.Add(new Vector3(0, .25f, z));
                uv.Add(new Vector4(i / 4f, 0, 2, 0));
                uv.Add(new Vector4(i / 4f, 1, 2, 0));
            }
            var t = new System.Collections.Generic.List<int>();
            for (int i = 0; i < 4; i++)
            {
                int s = i * 2;
                t.Add(s); t.Add(s + 1); t.Add(s + 3); t.Add(s); t.Add(s + 3); t.Add(s + 2);
            }
            m.SetVertices(v);
            m.SetUVs(0, uv);
            m.SetTriangles(t, 0);
            m.bounds = new Bounds(Vector3.zero, Vector3.one * 1.5f);
            return m;
        }

        // ---- the world ------------------------------------------------------------------------------------------------
        static WorldData W => WorldData.I;
        static float H(Vector3 p) => W.Height(p.x, p.z);
        static int ZoneBit(Vector3 p)
        {
            int z = W.ZoneAt(p.x, p.z);
            return 1 << (z < 0 || z > 12 ? 13 : z);
        }
        /// <summary>A spot on dry ground between r0 and r1 from the player in the given zones; hidden: behind or beside the view.</summary>
        bool Spot(float r0, float r1, int zones, bool hidden, out Vector3 p)
        {
            for (int k = 0; k < 6; k++)
            {
                float a = Random.value * Mathf.PI * 2, r = Random.Range(r0, r1);
                var d = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                if (hidden && Vector3.Dot(d, camF) > .35f) continue;
                p = me + d * r;
                if (W.Blocked(p.x, p.z) || (ZoneBit(p) & zones) == 0) continue;
                p.y = H(p);
                if (p.y < .3f || Mathf.Abs(p.y - me.y) > 14) continue;
                return true;
            }
            p = default;
            return false;
        }
        /// <summary>Tests: a flock of birds pecking about at p.</summary>
        public static void TestFlock(Vector3 p)
        {
            if (!I || !I.ok) return;
            ref var F = ref I.flocks[0];
            F = new Flock { on = true, home = p, n = PerFlock };
            for (int k = 0; k < F.n; k++)
            {
                var at = p + new Vector3(Random.Range(-2.5f, 2.5f), 0, Random.Range(-2.5f, 2.5f));
                at.y = H(at) + .05f;
                I.pool[Bird][k] = new Bug { on = true, p = at, home = at, phase = Random.value * 9, size = Random.Range(.45f, .6f),
                                            c = birdCols[Random.Range(0, birdCols.Length)], aim = Quaternion.Euler(0, Random.Range(0, 360f), 0) * Vector3.forward,
                                            next = Random.Range(.2f, 2) };
            }
        }
        /// <summary>Tests: a fish leaps out of the water at p.</summary>
        public static void TestFish(Vector3 p)
        {
            if (!I || !I.ok) return;
            p.y = Fx.Water;
            I.pool[Fish][0] = new Bug { on = true, p = p, v = Vector3.right * 1.8f + Vector3.up * 4.4f, size = .4f, c = fishCols[1] };
            Fx.Plop(p, .6f);
        }
        /// <summary>Something frightening happened here: every flock within r takes off.</summary>
        public static void Scare(Vector3 p, float r)
        {
            if (!I || !I.ok) return;
            for (int f = 0; f < I.flocks.Length; f++)
                if (I.flocks[f].on && I.flocks[f].state != 1 && (I.flocks[f].home - p).sqrMagnitude < r * r) I.Startle(f, p);
            var b = I.pool[Fly];
            for (int i = 0; i < b.Length; i++)
                if (b[i].on && (b[i].p - p).sqrMagnitude < r * r * .25f) b[i].v += (b[i].p - p).normalized * 3 + Vector3.up * 2;
        }

        void Update()
        {
            if (!ok || Game.I == null || Game.I.InMenu || W == null) return;
            var cam = Camera.main;
            if (!cam) return;
            dt = Mathf.Min(Time.deltaTime, .05f);
            if (dt <= 0) return;
            if (!Anchors.Ready) Anchors.Scan();
            me = Game.I.Player.transform.position;
            camF = cam.transform.forward;
            camF.y = 0;
            camF.Normalize();
            q = Q[Mathf.Clamp((int)Shader.GetGlobalFloat("_BeetQ"), 0, 3)];
            System.Array.Clear(drawn, 0, Kinds);
            bool cave = cam.transform.position.y < -15 || me.y < -15;
            float night = DayNight.Night, storm = Weather.Storm, day = cave ? 0 : Mathf.Clamp01(1 - night * 1.6f) * Mathf.Clamp01(1.6f - storm * 2);
            Flies(day);
            Bees(day);
            Moths(cave ? 0 : Mathf.Clamp01(night * 2 - 1) * Mathf.Clamp01(1.5f - storm * 2));
            Flocks(day);
            Gulls(day);
            Fishes(cave ? 0 : 1 - storm * .5f);
            for (int k = 0; k < Kinds; k++)
            {
                if (drawn[k] == 0) continue;
                mpb.SetVectorArray(ColId, cols[k]);
                Graphics.DrawMeshInstanced(k == Fish ? fishMesh : wings, 0, mat[k], mats[k], drawn[k], mpb, ShadowCastingMode.Off, false, 0, null,
                                           LightProbeUsage.Off);
            }
        }
        static readonly float[] Q = { .35f, .65f, 1, 1.3f };
        void Put(int k, ref Bug b, Quaternion r, float flap)
        {
            if (drawn[k] >= mats[k].Length) return;
            int n = drawn[k]++;
            mats[k][n] = Matrix4x4.TRS(b.p, r, Vector3.one * b.size);
            cols[k][n] = new Vector4(b.c.r, b.c.g, b.c.b, flap);
        }
        static Quaternion Facing(Vector3 v, float bank = 0)
        {
            if (v.sqrMagnitude < 1e-4f) v = Vector3.forward;
            return Quaternion.LookRotation(v) * Quaternion.Euler(0, 0, bank);
        }

        // ---- butterflies ------------------------------------------------------------------------------------------------
        void Flies(float day)
        {
            var b = pool[Fly];
            int want = Mathf.RoundToInt(b.Length * .6f * q * day), live = 0;
            for (int i = 0; i < b.Length; i++)
                if (b[i].on) live++;
            for (int i = 0; i < b.Length; i++)
            {
                ref var f = ref b[i];
                if (!f.on)
                {
                    if (live >= want || !Spot(4, 20, Meadow, true, out var at)) continue;
                    live++;
                    f = new Bug { on = true, p = at + Vector3.up * Random.Range(.4f, 1.6f), home = at, phase = Random.value * 9,
                                  size = Random.Range(.16f, .24f), c = flyCols[Random.Range(0, flyCols.Length)] };
                    f.aim = f.p;
                }
                Vector3 d = f.p - me;
                if (d.sqrMagnitude > 48 * 48 || live > want + 2 && d.sqrMagnitude > 14 * 14)
                {
                    f.on = false;
                    live--;
                    continue;
                }
                f.t += dt;
                if (f.t > f.next)
                {
                    f.next = f.t + Random.Range(1.2f, 3.5f);
                    bool sit = f.state == 0 && Random.value < .25f;
                    f.aim = f.home + new Vector3(Random.Range(-3f, 3f), 0, Random.Range(-3f, 3f));
                    f.aim.y = H(f.aim) + (sit ? .12f : Random.Range(.35f, 1.9f));
                    f.state = (byte)(sit ? 2 : 0);
                }
                float flap;
                if (f.state == 1) // resting on a flower, opening and closing
                {
                    flap = .85f + Mathf.Sin(f.t * 2.2f + f.phase) * .65f;
                    if (d.sqrMagnitude < 2.5f * 2.5f) f.next = 0;
                }
                else
                {
                    Vector3 to = f.aim - f.p;
                    float m = to.magnitude;
                    if (f.state == 2 && m < .12f)
                    {
                        f.state = 1;
                        f.v = Vector3.zero;
                        f.next = f.t + Random.Range(2, 5f);
                    }
                    var want3 = m > .01f ? to / m * Mathf.Min(1.4f, m * 2 + .3f) : Vector3.zero;
                    if (d.sqrMagnitude < 1.5f * 1.5f) want3 += d.normalized * 2.5f; // shy of the player
                    f.v = Vector3.Lerp(f.v, want3, dt * 1.8f);
                    f.p += (f.v + Vector3.up * Mathf.Sin(f.t * 8 + f.phase) * .45f) * dt;
                    float g = H(f.p) + .08f;
                    if (f.p.y < g) f.p.y = g;
                    flap = .35f + Mathf.Sin(f.t * 17 + f.phase) * 1.05f;
                }
                if (d.sqrMagnitude < 60 * 60) Put(Fly, ref f, Facing(new Vector3(f.v.x, 0, f.v.z) + camF * .01f), flap);
            }
        }

        // ---- bees round hives and sunflowers ----------------------------------------------------------------------
        void Bees(float day)
        {
            var b = pool[Bee];
            bool has = Anchors.Near(Anchors.Hives, me, 40, out var hive) | Anchors.Near(Anchors.Flowers, me, 30, out var flower);
            int want = Mathf.RoundToInt(b.Length * (hive != default ? .7f : flower != default ? .25f : 0) * q * day), live = 0;
            for (int i = 0; i < b.Length; i++)
            {
                ref var f = ref b[i];
                if (!f.on)
                {
                    if (live >= want) continue;
                    bool atHive = hive != default && (flower == default || Random.value < .6f);
                    Vector3 h = atHive ? hive : flower;
                    if (h == default) continue;
                    f = new Bug { on = true, home = h, p = h + Random.insideUnitSphere * 1.5f, phase = Random.value * 9, size = Random.Range(.07f, .09f),
                                  c = Color.white };
                    f.aim = f.p;
                }
                live++;
                if (live > want || (f.home - me).sqrMagnitude > 50 * 50)
                {
                    f.on = false;
                    continue;
                }
                f.t += dt;
                if (f.t > f.next)
                {
                    f.next = f.t + Random.Range(.25f, .9f);
                    f.aim = f.home + Random.insideUnitSphere * 1.8f;
                    f.aim.y = Mathf.Max(f.aim.y, H(f.aim) + .2f);
                }
                f.v = Vector3.Lerp(f.v, (f.aim - f.p) * 3, dt * 4);
                f.p += f.v * dt + Random.insideUnitSphere * dt * .4f;
                Put(Bee, ref f, Facing(f.v), .4f + Mathf.Sin(f.t * 80 + f.phase) * .55f);
            }
        }

        // ---- moths at the lamps ----------------------------------------------------------------------------------------
        void Moths(float night)
        {
            var b = pool[Moth];
            int want = Mathf.RoundToInt(b.Length * .8f * q * night), live = 0;
            for (int i = 0; i < b.Length; i++)
            {
                ref var f = ref b[i];
                if (!f.on)
                {
                    if (live >= want || !Anchors.Any(Anchors.Lamps, me, 40, out var lamp)) continue;
                    f = new Bug { on = true, home = lamp, p = lamp + Random.onUnitSphere, phase = Random.value * 9, size = Random.Range(.14f, .2f),
                                  c = new Color(.86f, .82f, .7f) };
                    f.aim = f.p;
                }
                live++;
                if (live > want || (f.home - me).sqrMagnitude > 46 * 46)
                {
                    f.on = false;
                    continue;
                }
                f.t += dt;
                if (f.t > f.next)
                {
                    f.next = f.t + Random.Range(.2f, .7f);
                    f.aim = f.home + Random.onUnitSphere * Random.Range(.25f, 1.1f);
                }
                f.v = Vector3.Lerp(f.v, (f.aim - f.p) * 4, dt * 5);
                f.p += f.v * dt;
                Put(Moth, ref f, Facing(f.v), .3f + Mathf.Sin(f.t * 34 + f.phase) * .8f);
            }
        }

        // ---- flocks of birds ---------------------------------------------------------------------------------------------
        void Startle(int fi, Vector3 from)
        {
            ref var F = ref flocks[fi];
            F.state = 1;
            F.t = 0;
            F.wait = Random.Range(7, 13f);
            Vector3 away = F.home - from;
            away.y = 0;
            away = away.sqrMagnitude > .01f ? away.normalized : Random.insideUnitSphere;
            F.sky = F.home + away * Random.Range(18, 30) + Vector3.up * Random.Range(12, 20);
            var b = pool[Bird];
            for (int k = 0; k < F.n; k++)
            {
                ref var f = ref b[fi * PerFlock + k];
                f.state = 1;
                f.v = (away + Vector3.up * Random.Range(1.1f, 1.8f) + Random.insideUnitSphere * .4f).normalized * Random.Range(5, 7.5f);
            }
            Sfx.Play("whoosh", F.gull ? .25f : .35f, F.home, Random.Range(1.4f, 1.8f));
        }
        void Flocks(float day)
        {
            var b = pool[Bird];
            int want = day > .5f ? Mathf.Clamp(Mathf.RoundToInt(3 * q), 1, flocks.Length) : 0;
            var P = Game.I.Player;
            float speed = new Vector2(P.Vel.x, P.Vel.z).magnitude;
            int live = 0;
            for (int fi = 0; fi < flocks.Length; fi++)
                if (flocks[fi].on) live++;
            for (int fi = 0; fi < flocks.Length; fi++)
            {
                ref var F = ref flocks[fi];
                if (!F.on)
                {
                    if (live >= want || !Spot(24, 48, Birds | Shore, true, out var home)) continue;
                    live++;
                    F = new Flock { on = true, home = home, gull = (ZoneBit(home) & Shore) != 0 };
                    F.n = F.gull ? Random.Range(3, 7) : Random.Range(5, PerFlock + 1);
                    for (int k = 0; k < F.n; k++)
                    {
                        var at = home + new Vector3(Random.Range(-2.5f, 2.5f), 0, Random.Range(-2.5f, 2.5f));
                        at.y = H(at);
                        b[fi * PerFlock + k] = new Bug { on = true, p = at, home = at, phase = Random.value * 9, size = F.gull ? Random.Range(.75f, .9f) : Random.Range(.45f, .6f),
                                                         c = F.gull ? Color.white : birdCols[Random.Range(0, birdCols.Length)], aim = Quaternion.Euler(0, Random.Range(0, 360f), 0) * Vector3.forward,
                                                         next = Random.Range(.2f, 2) };
                    }
                }
                Vector3 off = F.home - me;
                float far = off.magnitude;
                if (far > 80 || live > want && far > 30 && F.state != 1)
                {
                    F.on = false;
                    live--;
                    continue;
                }
                F.t += dt;
                if (F.state == 0 && (far < 6.5f || far < 13 && speed > 6.5f)) Startle(fi, me);
                if (F.state == 1 && F.t > F.wait)
                {
                    // settle somewhere else, away from the player; flocks that lost their spot just fly off
                    if (day > .5f && Spot(22, 42, F.gull ? Shore : Birds, false, out var nh) && (nh - me).sqrMagnitude > 400)
                    {
                        F.home = nh;
                        F.state = 2;
                        for (int k = 0; k < F.n; k++)
                        {
                            ref var f = ref b[fi * PerFlock + k];
                            f.home = nh + new Vector3(Random.Range(-2.5f, 2.5f), 0, Random.Range(-2.5f, 2.5f));
                            f.home.y = H(f.home);
                            f.state = 2;
                        }
                    }
                    else
                    {
                        F.sky += (F.sky - me).normalized * 60;
                        F.wait = F.t + 8;
                    }
                }
                int landed = 0;
                for (int k = 0; k < F.n; k++)
                {
                    ref var f = ref b[fi * PerFlock + k];
                    f.t += dt;
                    float flap;
                    Quaternion rot;
                    if (f.state == 0) // on the ground: hop, turn and peck
                    {
                        landed++;
                        f.next -= dt;
                        if (f.next < 0)
                        {
                            f.next = Random.Range(.4f, 2.2f);
                            if (Random.value < .55f)
                            {
                                f.aim = Quaternion.Euler(0, Random.Range(-120, 120f), 0) * (f.aim.sqrMagnitude > .01f ? f.aim : Vector3.forward);
                                f.aim.y = 0;
                                f.v = f.aim.normalized * Random.Range(.5f, 1.1f) + Vector3.up * 1.6f;
                            }
                        }
                        f.v.y -= 9.8f * dt;
                        f.p += f.v * dt;
                        float g = H(f.p) + f.size * .09f;
                        if (f.p.y <= g)
                        {
                            f.p.y = g;
                            f.v = Vector3.zero;
                        }
                        float peck = Mathf.Max(0, Mathf.Sin(f.t * 3 + f.phase)) * Mathf.Max(0, Mathf.Sin(f.t * .7f + f.phase * 2));
                        rot = Facing(f.aim) * Quaternion.Euler(peck * 40 - 8, 0, 0);
                        flap = 10.25f; // folded
                    }
                    else
                    {
                        Vector3 target;
                        if (f.state == 1)
                        {
                            float a = f.t * (F.gull ? .45f : .7f) + k * .6f + f.phase;
                            target = F.sky + new Vector3(Mathf.Cos(a), Mathf.Sin(a * 1.7f) * .15f, Mathf.Sin(a)) * (7 + k % 4 * 1.5f);
                        }
                        else
                            target = f.home;
                        Vector3 to = target - f.p;
                        float m = to.magnitude;
                        float sp = f.state == 2 ? Mathf.Clamp(m * 1.2f, 2.5f, 8) : F.gull ? 7 : 8.5f;
                        f.v = Vector3.Lerp(f.v, to / Mathf.Max(m, .01f) * sp, dt * (F.t < 1.2f ? .8f : 1.6f));
                        if (f.state == 2 && m < 2.5f) f.v = to / Mathf.Max(m, .01f) * Mathf.Max(m * 1.5f, 1.2f); // flare and touch down
                        f.p += f.v * dt;
                        float g = H(f.p);
                        if (f.p.y < g) f.p.y = g;
                        if (f.state == 2 && m < .25f)
                        {
                            f.state = 0;
                            f.aim = new Vector3(f.v.x, 0, f.v.z) + Random.insideUnitSphere * .1f;
                            f.aim.y = 0;
                            f.p = f.home;
                            f.v = Vector3.zero;
                        }
                        float climb = Mathf.Clamp01(f.v.y * .4f + .4f) + (F.t < 1.5f ? 1 : 0);
                        bool beat = climb > .5f || Mathf.Sin(f.t * .9f + f.phase) > (F.gull ? .55f : .1f);
                        flap = beat ? Mathf.Sin(f.t * (F.gull ? 9 : 17) + f.phase) * (F.gull ? .75f : .95f) + .15f : .12f;
                        float bank = -Vector3.Dot(Vector3.Cross(f.v.normalized, to.normalized), Vector3.up) * 45;
                        rot = Facing(f.v, bank);
                    }
                    if ((f.p - me).sqrMagnitude < 120 * 120) Put(F.gull ? Gull : Bird, ref f, rot, flap);
                }
                if (F.state == 2 && landed == F.n) F.state = 0;
            }
        }

        // ---- gulls wheeling over the beach --------------------------------------------------------------------------------
        void Gulls(float day)
        {
            var b = pool[Gull];
            bool shore = (ZoneBit(me) & Shore) != 0;
            int want = shore ? Mathf.RoundToInt(b.Length * .7f * q * Mathf.Clamp01(day + .3f)) : 0;
            if ((gullHub - me).sqrMagnitude > 70 * 70) gullHub = me + camF * 25;
            gullHub = Vector3.MoveTowards(gullHub, me + camF * 18, dt * 2);
            int live = 0;
            for (int i = 0; i < b.Length; i++)
            {
                ref var f = ref b[i];
                if (!f.on)
                {
                    if (live >= want) continue;
                    f = new Bug { on = true, phase = Random.value * 50, size = Random.Range(.8f, 1), c = Color.white, next = Random.Range(10, 22f), // radius
                                  flap = Random.Range(.18f, .3f) * (Random.value < .5f ? -1 : 1) };                                         // turn rate
                    float a0 = f.phase;
                    f.p = gullHub + new Vector3(Mathf.Cos(a0), 0, Mathf.Sin(a0)) * f.next + Vector3.up * 60;
                }
                live++;
                if (live > want)
                {
                    f.on = false;
                    continue;
                }
                f.t += dt;
                float a = f.phase + f.t * f.flap;
                var target = gullHub + new Vector3(Mathf.Cos(a) * f.next, 0, Mathf.Sin(a) * f.next);
                target.y = Mathf.Max(H(target), 0) + 15 + Mathf.Sin(f.t * .3f + f.phase) * 4 + i % 3 * 3;
                f.v = Vector3.Lerp(f.v, (target - f.p) * .8f, dt * .8f);
                f.v = Vector3.ClampMagnitude(f.v, 9);
                f.p += f.v * dt;
                bool beat = Mathf.Sin(f.t * .7f + f.phase) > .7f;
                Put(Gull, ref f, Facing(f.v, -Mathf.Sign(f.flap) * 25), beat ? Mathf.Sin(f.t * 8) * .7f + .2f : .14f);
            }
        }

        // ---- fish jumping in the ponds and the sea ----------------------------------------------------------------------
        static readonly Color[] fishCols = { new Color(.55f, .62f, .68f), new Color(.9f, .45f, .15f), new Color(.42f, .45f, .3f) };
        void Fishes(float k)
        {
            var b = pool[Fish];
            if ((fishT -= dt) < 0)
            {
                fishT = Random.Range(1.5f, 5f) / Mathf.Max(q * k, .1f);
                if (k > 0 && FindWater(out var at))
                    for (int i = 0; i < b.Length; i++)
                        if (!b[i].on)
                        {
                            Vector3 dir = Quaternion.Euler(0, Random.Range(0, 360f), 0) * Vector3.forward;
                            b[i] = new Bug { on = true, p = at, v = dir * Random.Range(1.2f, 2.2f) + Vector3.up * Random.Range(3.6f, 5),
                                             size = Random.Range(.28f, .45f), phase = Random.value * 9, c = fishCols[Random.Range(0, fishCols.Length)] };
                            Fx.Plop(at, .6f);
                            break;
                        }
            }
            for (int i = 0; i < b.Length; i++)
            {
                ref var f = ref b[i];
                if (!f.on) continue;
                f.t += dt;
                f.v.y -= 9.8f * dt;
                f.p += f.v * dt;
                if (f.p.y < Fx.Water - .15f && f.v.y < 0)
                {
                    f.on = false;
                    Fx.Plop(new Vector3(f.p.x, Fx.Water, f.p.z), .9f);
                    if ((f.p - me).sqrMagnitude < 30 * 30) Sfx.Play("splash", .2f, f.p, Random.Range(1.3f, 1.7f));
                    continue;
                }
                Put(Fish, ref f, Facing(f.v), f.t * 26 + f.phase);
            }
        }
        bool FindWater(out Vector3 at)
        {
            if (Anchors.Any(Anchors.Lily, me, 32, out var lily))
            {
                at = lily + new Vector3(Random.Range(-3f, 3f), 0, Random.Range(-3f, 3f));
                if (H(at) < Fx.Water - .4f && (at - me).sqrMagnitude > 25)
                {
                    at.y = Fx.Water;
                    return true;
                }
            }
            for (int k = 0; k < 4; k++)
            {
                float a = Random.value * Mathf.PI * 2, r = Random.Range(7, 30f);
                at = me + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * r;
                if (H(at) < Fx.Water - .8f)
                {
                    at.y = Fx.Water;
                    return true;
                }
            }
            at = default;
            return false;
        }
    }
}
