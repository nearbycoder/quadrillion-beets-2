using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// The Storm Bridge to Volt Island: hidden under the sea until all eight Thunder Stones wake, then it rises segment
    /// by segment from the mainland out. Segments are parts named StormBridge0…N of a placed model, or separately placed
    /// models (each with this component), or failing both the whole model as one piece.
    /// </summary>
    public class StormBridge : Interactable
    {
        public float drop = 16;
        static readonly List<StormBridge> all = new List<StormBridge>();
        static readonly List<Transform> segs = new List<Transform>();
        static readonly Dictionary<Transform, Vector3> up = new Dictionary<Transform, Vector3>();
        readonly List<Transform> mine = new List<Transform>();
        public override string Prompt => null;
        public override void Use() {}
        public static bool Any => all.Count > 0;
        void Awake()
        {
            all.Add(this);
            for (int i = 0; i < 16; i++)
            {
                var t = Part("StormBridge" + i);
                if (t && t != transform) mine.Add(t);
            }
            if (mine.Count == 0) mine.Add(transform);
            foreach (var t in mine) up[t] = t.position;
            segs.Clear();
        }
        void OnDestroy()
        {
            all.Remove(this);
            foreach (var t in mine) up.Remove(t);
            segs.Clear();
        }
        /// <summary>Every segment, nearest the town first.</summary>
        static List<Transform> Segs
        {
            get {
                if (segs.Count == 0)
                {
                    foreach (var b in all) segs.AddRange(b.mine);
                    segs.Sort((a, b) => up[a].sqrMagnitude.CompareTo(up[b].sqrMagnitude));
                }
                return segs;
            }
        }
        public override void Refresh()
        {
            float k = G.Flags.Contains("bridge") ? 1 : 0;
            foreach (var t in mine) Seg(t, k);
            Deck(k >= 1);
        }
        public static void Pose(float k)
        {
            foreach (var t in Segs) Seg(t, k);
            Deck(k >= 1);
        }

        // ---- the deck in the navigation mask ----------------------------------------------------------------------
        static readonly List<(int c, byte b, float h)> under = new List<(int, byte, float)>();
        /// <summary>Robots and Mandrakes follow the navigation mask and the height map, not colliders (the sea under the
        /// bridge is blocked): a raised bridge opens its deck in the mask at deck height, a sunk one puts back the sea.</summary>
        static void Deck(bool raised)
        {
            var w = WorldData.Load();
            for (int i = under.Count - 1; i >= 0; i--) // backwards, so a cell met twice gets its first (original) value
            {
                var (c, b, h) = under[i];
                w.Block[c] = b;
                w.Heights[c] = h;
            }
            under.Clear();
            if (!raised || all.Count == 0) return;
            var l = Segs;
            Vector3 a = up[l[0]], e = up[l[l.Count - 1]], d = e - a;
            d.y = 0;
            float span = d.magnitude, seg = span / Mathf.Max(1, l.Count - 1);
            d /= span;
            var side = new Vector3(-d.z, 0, d.x);
            for (float t = -seg * .5f; t <= span + seg * .5f; t += .5f)
                for (float u = -2; u <= 2; u += .5f) // the deck is 5 m wide, with railings along both kerbs
                {
                    Vector3 p = a + d * t + side * u;
                    int c = w.Cell(p.x, p.z);
                    float y = Mathf.LerpUnclamped(a.y, e.y, t / span);
                    if (c < 0 || w.Heights[c] > y) continue; // the banks: the ground is already there
                    under.Add((c, w.Block[c], w.Heights[c]));
                    w.Block[c] = 0;
                    w.Heights[c] = y;
                }
        }
        static void Seg(Transform s, float a)
        {
            if (!s) return;
            var b = s.GetComponentInParent<StormBridge>();
            s.position = up[s] - Vector3.up * (b ? b.drop : 16) * (1 - a);
            bool solid = a >= 1, seen = a > 0;
            foreach (var c in s.GetComponentsInChildren<Collider>(true)) c.enabled = solid;
            foreach (var r in s.GetComponentsInChildren<Renderer>(true)) r.enabled = seen;
        }
        public static Vector3 Start0 => up[Segs[0]];
        public static Vector3 End0 => up[Segs[Segs.Count - 1]];
        /// <summary>Each segment heaves up out of the sea in turn, water pouring off it and lightning on the rails.</summary>
        public static IEnumerator Rise(float sec)
        {
            var l = Segs;
            int n = l.Count;
            float each = sec / (n * .55f + .45f), gap = each * .55f;
            var a = new float[n];
            for (float t = 0; t < sec + .1f; t += Cine.Dt)
            {
                for (int i = 0; i < n; i++)
                {
                    float was = a[i];
                    Vector3 u = up[l[i]];
                    a[i] = Mathf.Clamp01((t - i * gap) / each);
                    if (was <= 0 && a[i] > 0)
                    {
                        Sfx.Play("boom", .5f, u, .6f);
                        Fx.Splash(new Vector3(u.x, .3f, u.z));
                    }
                    if (a[i] > 0 && a[i] < 1)
                    {
                        if (Random.value < .12f) Fx.Splash(new Vector3(u.x + Random.Range(-3f, 3f), .3f, u.z + Random.Range(-3f, 3f)));
                        if (Random.value < .05f)
                            Cine.Bolt(u + new Vector3(Random.Range(-4f, 4f), 1.5f, 0), u + new Vector3(Random.Range(-4f, 4f), 1.5f, Random.Range(-2f, 2f)),
                                      new Color(.5f, .85f, 1), .25f, .07f);
                    }
                    Seg(l[i], Mathf.SmoothStep(0, 1, a[i]));
                }
                Game.I.Player.Shake(.06f);
                yield return null;
            }
            Pose(1);
        }
    }
}
