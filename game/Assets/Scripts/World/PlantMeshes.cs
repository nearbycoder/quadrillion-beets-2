using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Small meshes for the ground layers, made in code: clover, seed-head grass, buttercups, poppies, pebbles, fallen
    /// leaves, pine needles, shells and soil clods. Tiny and numerous, so they are built for the Plants shader: vertex
    /// colour in sRGB, alpha = how much the wind and passers-by move a vertex (0 on the ground, 1 at a tip).
    /// </summary>
    public static class PlantMeshes
    {
        static readonly Dictionary<string, Mesh> made = new Dictionary<string, Mesh>();

        public static Mesh Get(string name)
        {
            if (made.TryGetValue(name, out var m)) return m;
            var b = new B(name.GetHashCode());
            switch (name)
            {
                case "Clover": Clover(b); break;
                case "Seeds": Seeds(b); break;
                case "Buttercup": Cups(b, 8, .2f, .34f, 5, .04f, H("ffd21f"), H("f0a810"), .55f); break;
                case "Poppy": Cups(b, 6, .38f, .55f, 4, .062f, H("e8361c"), H("2a1410"), .3f); break;
                case "Pebbles": Stones(b, 4, .025f, .085f, .55f, H("8e8a82"), H("cfc8b8"), H("7a6a58")); break;
                case "Clods": Stones(b, 4, .04f, .08f, .42f, H("3e2212"), H("7a4a28"), H("5a3218")); break;
                case "Litter": Litter(b); break;
                case "Needles": Needles(b); break;
                case "Shells": Shells(b); break;
                default: return null;
            }
            return made[name] = b.Done(name);
        }

        static Color H(string hex)
        {
            ColorUtility.TryParseHtmlString("#" + hex, out var c);
            return c;
        }

        class B
        {
            public readonly List<Vector3> v = new List<Vector3>(), n = new List<Vector3>();
            public readonly List<Color> c = new List<Color>();
            public readonly List<int> t = new List<int>();
            public readonly System.Random r;
            public B(int seed) => r = new System.Random(seed);
            public float R(float a, float b) => a + (float)r.NextDouble() * (b - a);
            public int V(Vector3 p, Vector3 nn, Color col, float a)
            {
                v.Add(p);
                n.Add(nn.normalized);
                col.a = a;
                c.Add(col);
                return v.Count - 1;
            }
            public void T(int a, int b2, int c2)
            {
                t.Add(a);
                t.Add(b2);
                t.Add(c2);
            }
            public Mesh Done(string name)
            {
                var m = new Mesh { name = name };
                m.SetVertices(v);
                m.SetNormals(n);
                m.SetColors(c);
                m.SetTriangles(t, 0);
                m.RecalculateBounds();
                m.UploadMeshData(true);
                return m;
            }
            /// <summary>A thin tapering blade from p0 bending to tip, two triangles.</summary>
            public void Blade(Vector3 p0, Vector3 tip, float w, Color lo, Color hi, float h)
            {
                var side = Vector3.Cross(tip - p0, Vector3.up).normalized * w;
                if (side.sqrMagnitude < 1e-8f) side = Vector3.right * w;
                var nn = Vector3.Cross(side, tip - p0).normalized;
                var mid = Vector3.Lerp(p0, tip, .5f) + Vector3.up * .02f;
                int a = V(p0 - side, nn, lo, 0), b = V(p0 + side, nn, lo, 0),
                    c2 = V(mid + side * .6f, nn, Color.Lerp(lo, hi, .5f), mid.y / h), d = V(mid - side * .6f, nn, Color.Lerp(lo, hi, .5f), mid.y / h),
                    e = V(tip, nn, hi, Mathf.Clamp01(tip.y / h));
                T(a, b, c2);
                T(a, c2, d);
                T(d, c2, e);
            }
        }

        // three heart-shaped leaflets per sprig, flat to the ground, with the odd white pompom flower
        static void Clover(B b)
        {
            Color dk = H("2f6e22"), lt = H("6fae46"), mark = H("b8d89a");
            for (int s = 0; s < 5; s++)
            {
                float a0 = b.R(0, 6.283f), d0 = .17f * Mathf.Sqrt(b.R(0, 1)), h = b.R(.035f, .08f);
                var c = new Vector3(Mathf.Cos(a0) * d0, h, Mathf.Sin(a0) * d0);
                float rot = b.R(0, 6.283f), L = b.R(.022f, .032f);
                for (int k = 0; k < 3; k++)
                {
                    float a = rot + k * 2.094f;
                    var dir = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                    var side = new Vector3(-dir.z, 0, dir.x);
                    var mid = c + dir * L * .5f;
                    int cen = b.V(mid + Vector3.up * .004f, Vector3.up, mark, .25f), first = -1, prev = -1;
                    for (int j = 0; j < 6; j++)
                    {
                        float u = j / 6f * 6.283f;
                        var p = mid + dir * (Mathf.Cos(u) * L * .5f) + side * (Mathf.Sin(u) * L * .47f);
                        if (j == 0) p -= dir * L * .2f; // the notch that makes it a heart
                        p.y -= (1 - Mathf.Abs(Mathf.Cos(u))) * .003f;
                        int q = b.V(p, Vector3.up, j == 3 ? dk : lt, .3f);
                        if (prev >= 0) b.T(cen, q, prev);
                        else first = q;
                        prev = q;
                    }
                    b.T(cen, first, prev);
                }
                b.Blade(c - Vector3.up * h, c, .0025f, dk, dk, .14f);
            }
            for (int f = 0; f < 1; f++)
            {
                var c = new Vector3(b.R(-.12f, .12f), b.R(.09f, .13f), b.R(-.12f, .12f));
                b.Blade(new Vector3(c.x, 0, c.z), c, .003f, dk, lt, .14f);
                Color wh = H("f6f0ea"), pk = H("e8c4cc");
                int top = b.V(c + Vector3.up * .02f, Vector3.up, wh, 1), bot = b.V(c - Vector3.up * .012f, Vector3.down, pk, .9f);
                var ring = new int[6];
                for (int k = 0; k < 6; k++)
                {
                    float a = k * 1.047f;
                    var o = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                    ring[k] = b.V(c + o * .017f + Vector3.up * .004f, o, k % 2 == 0 ? wh : pk, 1);
                }
                for (int k = 0; k < 6; k++)
                {
                    b.T(top, ring[(k + 1) % 6], ring[k]);
                    b.T(bot, ring[k], ring[(k + 1) % 6]);
                }
            }
        }

        // tall stems with nodding oat and foxtail heads: the meadow going to seed
        static void Seeds(B b)
        {
            Color st = H("6f9a2c"), st2 = H("b8bf5a");
            for (int s = 0; s < 5; s++)
            {
                float a0 = b.R(0, 6.283f), d0 = .12f * Mathf.Sqrt(b.R(0, 1)), h = b.R(.48f, .78f), lean = b.R(.04f, .16f), f = b.R(0, 6.283f);
                var p0 = new Vector3(Mathf.Cos(a0) * d0, 0, Mathf.Sin(a0) * d0);
                var dir = new Vector3(Mathf.Cos(f), 0, Mathf.Sin(f));
                var tip = p0 + Vector3.up * h + dir * lean;
                b.Blade(p0, tip, .0035f, st, st2, .8f);
                bool fox = s % 3 == 0;
                Color hd = fox ? H("c9b26a") : H("dcc98a"), hd2 = fox ? H("8a7a3a") : (s % 2 == 0 ? H("b49a70") : H("a8885e"));
                if (fox) // a soft spindle
                {
                    var top = tip + dir * .03f + Vector3.up * .1f;
                    int[] ring = new int[5];
                    var mid = Vector3.Lerp(tip, top, .45f);
                    for (int k = 0; k < 5; k++)
                    {
                        float a = k * 1.2566f;
                        var o = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                        ring[k] = b.V(mid + o * .016f, o + Vector3.up * .2f, hd, Mathf.Clamp01(mid.y / .8f));
                    }
                    int lo = b.V(tip, Vector3.down, hd2, Mathf.Clamp01(tip.y / .8f)), hi = b.V(top, Vector3.up, hd, Mathf.Clamp01(top.y / .8f));
                    for (int k = 0; k < 5; k++)
                    {
                        b.T(lo, ring[(k + 1) % 5], ring[k]);
                        b.T(hi, ring[k], ring[(k + 1) % 5]);
                    }
                }
                else // a nodding oat: spikelets hanging from the stem tip
                    for (int k = 0; k < 6; k++)
                    {
                        float a = f + b.R(-1.4f, 1.4f);
                        var o = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                        var at = tip - Vector3.up * (k * .022f) + o * .012f;
                        var end = at + o * b.R(.03f, .05f) - Vector3.up * b.R(.035f, .055f);
                        var side = Vector3.Cross(o, Vector3.up) * .007f;
                        float al = Mathf.Clamp01(at.y / .8f);
                        int q0 = b.V(at, o, hd, al), q1 = b.V(Vector3.Lerp(at, end, .5f) + side, o, hd, al),
                            q2 = b.V(end, o, hd2, al), q3 = b.V(Vector3.Lerp(at, end, .5f) - side, o, hd, al);
                        b.T(q0, q1, q2);
                        b.T(q0, q2, q3);
                    }
            }
            for (int s = 0; s < 4; s++) // a tuft of leaves at the foot
            {
                float a = b.R(0, 6.283f), L = b.R(.18f, .3f);
                var p0 = new Vector3(Mathf.Cos(a) * .05f, 0, Mathf.Sin(a) * .05f);
                b.Blade(p0, p0 + new Vector3(Mathf.Cos(a) * L * .5f, L, Mathf.Sin(a) * L * .5f), .012f, H("4f8a22"), H("9cc84a"), .8f);
            }
        }

        // wildflowers with open cups of petals on thin stems: buttercups in drifts, poppies in the Prairie
        static void Cups(B b, int n, float h0, float h1, int petals, float R, Color petal, Color eye, float cup)
        {
            Color st = H("4f8a26"), st2 = H("7fb03a");
            for (int s = 0; s < n; s++)
            {
                float a0 = b.R(0, 6.283f), d0 = .2f * Mathf.Sqrt(b.R(0, 1)), h = b.R(h0, h1), f = b.R(0, 6.283f);
                var p0 = new Vector3(Mathf.Cos(a0) * d0, 0, Mathf.Sin(a0) * d0);
                var tip = p0 + Vector3.up * h + new Vector3(Mathf.Cos(f), 0, Mathf.Sin(f)) * h * .12f;
                b.Blade(p0, tip, .003f, st, st2, h1);
                if (s % 3 == 2) continue; // some stems are still in bud, or have dropped their petals
                float r = R * b.R(.8f, 1.15f), rot = b.R(0, 6.283f);
                var tint = Color.Lerp(petal, Color.white, b.R(0, .12f));
                int cen = b.V(tip + Vector3.up * .004f, Vector3.up, eye, 1);
                for (int k = 0; k < petals; k++)
                {
                    float a = rot + k * 6.283f / petals, w = 3.1416f / petals * .95f;
                    Vector3 Dir(float x) => new Vector3(Mathf.Cos(x), 0, Mathf.Sin(x));
                    var l = tip + Dir(a - w) * r * .7f + Vector3.up * r * cup * .7f;
                    var m = tip + Dir(a) * r + Vector3.up * r * cup;
                    var rr = tip + Dir(a + w) * r * .7f + Vector3.up * r * cup * .7f;
                    var nn = Vector3.up - Dir(a) * cup;
                    int q0 = b.V(tip + Dir(a) * r * .15f, nn, Color.Lerp(petal, eye, .25f), 1), q1 = b.V(l, nn, tint, 1), q2 = b.V(m, nn, tint * 1.05f, 1), q3 = b.V(rr, nn, tint, 1);
                    b.T(q0, q1, q2);
                    b.T(q0, q2, q3);
                    b.T(cen, q0, q1);
                }
            }
        }

        // low-poly stones half sunk in the ground, paler on top and dark where they meet the soil
        static void Stones(B b, int n, float r0, float r1, float flat, Color dk, Color lt, Color warm)
        {
            for (int s = 0; s < n; s++)
            {
                float r = b.R(r0, r1), hgt = r * b.R(flat * .8f, flat * 1.3f);
                var c = new Vector3(b.R(-.28f, .28f), -.01f, b.R(-.28f, .28f));
                var tone = Color.Lerp(Color.Lerp(dk, lt, b.R(.2f, .8f)), warm, b.R(0, .5f));
                int top = b.V(c + Vector3.up * hgt + new Vector3(b.R(-.2f, .2f), 0, b.R(-.2f, .2f)) * r, Vector3.up, tone * 1.12f, 0);
                const int K = 5;
                var up = new int[K];
                var lo = new int[K];
                float rot = b.R(0, 6.283f);
                for (int k = 0; k < K; k++)
                {
                    float a = rot + k * 6.283f / K + b.R(-.25f, .25f), rk = r * b.R(.75f, 1.1f);
                    var o = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a) * b.R(.7f, 1));
                    up[k] = b.V(c + o * rk * .78f + Vector3.up * hgt * b.R(.55f, .8f), o + Vector3.up * .9f, tone, 0);
                    lo[k] = b.V(c + o * rk, o + Vector3.up * .1f, tone * .55f, 0);
                }
                for (int k = 0; k < K; k++)
                {
                    int j = (k + 1) % K;
                    b.T(top, up[j], up[k]);
                    b.T(up[k], up[j], lo[j]);
                    b.T(up[k], lo[j], lo[k]);
                }
            }
        }

        // fallen leaves lying cupped on the ground in autumn colours, under the trees
        static void Litter(B b)
        {
            Color[] cols = { H("c8641e"), H("e0a030"), H("a83a1c"), H("8a5a2a"), H("d8b04a"), H("7a7a2a"), H("b84a20") };
            for (int s = 0; s < 9; s++)
            {
                var c = new Vector3(b.R(-.3f, .3f), b.R(.008f, .02f), b.R(-.3f, .3f));
                float a = b.R(0, 6.283f), L = b.R(.065f, .1f), W = L * b.R(.4f, .6f);
                var d = new Vector3(Mathf.Cos(a), b.R(-.15f, .15f), Mathf.Sin(a));
                var sd = new Vector3(-d.z, b.R(-.1f, .1f), d.x);
                var col = cols[s % cols.Length] * b.R(.85f, 1.1f);
                var nn = Vector3.up;
                int tip = b.V(c + d * L, nn, col, 0), stem = b.V(c - d * L * .8f, nn, col * .7f, 0),
                    l = b.V(c + sd * W - Vector3.up * .006f, nn, col * .92f, 0), r = b.V(c - sd * W - Vector3.up * .006f, nn, col * .92f, 0),
                    mid = b.V(c + Vector3.up * .005f, nn, col * 1.1f, 0);
                b.T(mid, tip, l);
                b.T(mid, r, tip);
                b.T(mid, l, stem);
                b.T(mid, stem, r);
            }
        }

        // a scatter of rusty pine needles and the odd cone, under the pines
        static void Needles(B b)
        {
            Color a1 = H("a0642c"), a2 = H("6e4220"), a3 = H("8a7a40");
            for (int s = 0; s < 30; s++)
            {
                var c = new Vector3(b.R(-.3f, .3f), b.R(.004f, .012f), b.R(-.3f, .3f));
                float a = b.R(0, 6.283f), L = b.R(.03f, .045f);
                var d = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * L;
                var sd = new Vector3(-d.z, 0, d.x).normalized * .0035f;
                var col = s % 3 == 0 ? a1 : s % 3 == 1 ? a2 : a3;
                int p = b.V(c - d + sd, Vector3.up, col, 0), q = b.V(c - d - sd, Vector3.up, col, 0), e = b.V(c + d, Vector3.up, col * 1.1f, 0);
                b.T(p, q, e);
            }
            for (int s = 0; s < 2; s++)
            {
                var c = new Vector3(b.R(-.2f, .2f), .02f, b.R(-.2f, .2f));
                float a = b.R(0, 6.283f);
                var d = new Vector3(Mathf.Cos(a), .15f, Mathf.Sin(a)) * .035f;
                int f0 = b.V(c - d, -d, H("4a2c16"), 0), f1 = b.V(c + d, d, H("8a5a30"), 0);
                var ring = new int[5];
                for (int k = 0; k < 5; k++)
                {
                    float g = k * 1.2566f;
                    var o = Vector3.Cross(d.normalized, Vector3.up).normalized * Mathf.Cos(g) + Vector3.up * Mathf.Sin(g);
                    ring[k] = b.V(c + o * .018f, o, k % 2 == 0 ? H("7a4a26") : H("5a3418"), 0);
                }
                for (int k = 0; k < 5; k++)
                {
                    b.T(f0, ring[k], ring[(k + 1) % 5]);
                    b.T(f1, ring[(k + 1) % 5], ring[k]);
                }
            }
        }

        // ribbed scallops, bits of shell and strands of dark seaweed, washed up on the sand
        static void Shells(B b)
        {
            Color[] cols = { H("f6d2c0"), H("e89a86"), H("f0d890"), H("d88aa8") };
            for (int s = 0; s < 3; s++)
            {
                var c = new Vector3(b.R(-.25f, .25f), .004f, b.R(-.25f, .25f));
                float a = b.R(0, 6.283f), R = b.R(.04f, .065f);
                var col = cols[s % cols.Length];
                int hinge = b.V(c, Vector3.up, col * .7f, 0), prev = -1;
                for (int k = 0; k <= 8; k++)
                {
                    float g = a - 1.2f + k * 2.4f / 8;
                    var o = new Vector3(Mathf.Cos(g), 0, Mathf.Sin(g));
                    int q = b.V(c + o * R + Vector3.up * R * .3f * Mathf.Sin(k / 8f * 3.1416f), o * .3f + Vector3.up, k % 2 == 0 ? col : col * .72f, 0);
                    if (prev >= 0) b.T(hinge, q, prev);
                    prev = q;
                }
            }
            for (int s = 0; s < 3; s++) // seaweed: a wavy dark ribbon lying on the sand
            {
                var p = new Vector3(b.R(-.3f, .3f), .006f, b.R(-.3f, .3f));
                float a = b.R(0, 6.283f);
                Color sw = s == 0 ? H("3a4a1a") : H("5a4a1e");
                int l0 = -1, r0 = -1;
                for (int k = 0; k <= 5; k++)
                {
                    a += b.R(-.6f, .6f);
                    var d = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                    var sd = new Vector3(-d.z, 0, d.x) * .012f * (1 - k / 6f);
                    int l = b.V(p + sd, Vector3.up, sw, 0), r = b.V(p - sd, Vector3.up, sw * .8f, 0);
                    if (l0 >= 0)
                    {
                        b.T(l0, r0, r);
                        b.T(l0, r, l);
                    }
                    l0 = l;
                    r0 = r;
                    p += d * .045f;
                }
            }
            Stones(b, 2, .015f, .03f, .5f, H("2e2a28"), H("6a625a"), H("4a4038"));
        }
    }
}
