using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Pooled crackling lines: lightning between beets, bolts from the sky, and smooth arcs for things being
    /// thrown. Every line in the game that lives under a second comes from here, so nothing is created per zap.
    /// </summary>
    public class Arcs : MonoBehaviour
    {
        class Line
        {
            public LineRenderer l;
            public Vector3 a, b;
            public float life, max, width, jag, lift, t;
        }
        const int Points = 12;
        static Arcs I;
        readonly List<Line> lines = new List<Line>(64);
        int live;

        static Material glow;
        /// <summary>A solid line that is brighter than white, so it reads on sunlit soil and blooms. The particle
        /// material is additive with a soft dot texture, which fades out along a stretched line.</summary>
        public static Material Glow
        {
            get {
                if (!glow)
                {
                    glow = new Material(Refs.Mat("FX_Bolt")) { name = "FX_Line" };
                    glow.SetTexture("_MainTex", Texture2D.whiteTexture);
                    glow.SetFloat("_Dst", 10);
                    glow.SetFloat("_Boost", 2.2f);
                }
                return glow;
            }
        }
        static Arcs Me
        {
            get {
                if (!I) I = new GameObject("Arcs").AddComponent<Arcs>();
                return I;
            }
        }
        /// <summary>A jagged lightning arc from a to b. jag is how far it wanders, as a share of its length.</summary>
        public static void Bolt(Vector3 a, Vector3 b, Color c, float life, float width = .08f, float jag = .055f) =>
            Me.Add(a, b, c, life, width, jag, 0);
        /// <summary>A smooth arc that rises <paramref name="lift"/> metres in the middle, for things being flung.</summary>
        public static void Curve(Vector3 a, Vector3 b, Color c, float life, float width, float lift) =>
            Me.Add(a, b, c, life, width, 0, lift);

        void Add(Vector3 a, Vector3 b, Color c, float life, float width, float jag, float lift)
        {
            Line n = null;
            if (live < lines.Count) n = lines[live];
            else if (lines.Count < 96)
            {
                var l = new GameObject("Arc").AddComponent<LineRenderer>();
                l.transform.SetParent(transform, false);
                l.sharedMaterial = Glow;
                l.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                l.receiveShadows = false;
                l.textureMode = LineTextureMode.Stretch;
                l.positionCount = Points;
                l.numCapVertices = 2;
                n = new Line { l = l };
                lines.Add(n);
            }
            else // all busy: take over the one closest to fading out
            {
                int best = 0;
                for (int i = 1; i < live; i++)
                    if (lines[i].life < lines[best].life) best = i;
                n = lines[best];
                lines[best] = lines[live - 1];
                lines[live - 1] = n;
                live--;
            }
            lines[live] = n;
            live++;
            n.a = a;
            n.b = b;
            n.life = n.max = life;
            n.width = width;
            n.jag = jag;
            n.lift = lift;
            n.t = 0;
            n.l.startColor = n.l.endColor = c;
            n.l.enabled = true;
            Shape(n);
        }
        static void Shape(Line n)
        {
            float k = (n.b - n.a).magnitude * n.jag;
            for (int i = 0; i < Points; i++)
            {
                float u = i / (Points - 1f), s = Mathf.Sin(u * Mathf.PI);
                n.l.SetPosition(i, Vector3.Lerp(n.a, n.b, u) + Vector3.up * (n.lift * 4 * u * (1 - u)) +
                                       (k > 0 ? Random.insideUnitSphere * (k * s * 2) : Vector3.zero));
            }
        }
        void Update()
        {
            float dt = Time.deltaTime;
            for (int i = live - 1; i >= 0; i--)
            {
                var n = lines[i];
                if ((n.life -= dt) <= 0)
                {
                    n.l.enabled = false;
                    lines[i] = lines[live - 1];
                    lines[live - 1] = n;
                    live--;
                    continue;
                }
                if (n.jag > 0 && (n.t -= dt) < 0)
                {
                    n.t = .045f;
                    Shape(n);
                }
                float f = Mathf.Clamp01(n.life / n.max * 3);
                n.l.widthMultiplier = n.width * f * (n.jag > 0 ? .5f + Random.value : 1);
            }
        }
    }

    /// <summary>
    /// The Zap Hoe's chain lightning. The whole chain is worked out when the hoe lands (each beet jumps to the
    /// nearest planted beet it hasn't hit yet), then played out hop by hop so it visibly races across the field.
    /// </summary>
    public class ZapChain : MonoBehaviour
    {
        struct Hop
        {
            public int beet;
            public Vector3 from;
            public float at, power;
            public bool first;
        }
        static ZapChain I;
        readonly List<Hop> hops = new List<Hop>(256);
        static readonly HashSet<int> seen = new HashSet<int>();
        static readonly List<int> near = new List<int>(64), front = new List<int>(256);
        static readonly List<float> when = new List<float>(256);
        float clock;
        public static readonly Color Blue = new Color(.55f, .8f, 1f), Hot = new Color(.85f, .95f, 1f);

        /// <summary>Start a chain at <paramref name="first"/>, struck from <paramref name="origin"/>. Returns how many beets it will hit.</summary>
        public static int Run(Vector3 origin, int first, int jumps, float range, float power, bool fork)
        {
            if (!I) I = new GameObject("ZapChain").AddComponent<ZapChain>();
            var B = Game.I.Beets;
            seen.Clear();
            front.Clear();
            when.Clear();
            seen.Add(first);
            front.Add(first);
            when.Add(0);
            I.hops.Add(new Hop { beet = first, from = origin, at = I.clock, power = power, first = true });
            int made = 1, total = fork ? Mathf.RoundToInt(jumps * 2.5f) : jumps;
            for (int k = 0; k < front.Count && made < total; k++)
            {
                int cur = front[k];
                B.Query(B.Pos[cur], range, BeetWorld.OnlyPlanted, near, 64);
                for (int b = 0; b < (fork ? 2 : 1) && made < total; b++)
                {
                    int next = -1;
                    float bd = 1e9f;
                    foreach (int i in near)
                    {
                        if (seen.Contains(i)) continue;
                        float d = (B.Pos[i] - B.Pos[cur]).sqrMagnitude;
                        if (d < bd)
                        {
                            bd = d;
                            next = i;
                        }
                    }
                    if (next < 0) break;
                    seen.Add(next);
                    front.Add(next);
                    float t = when[k] + .045f;
                    when.Add(t);
                    I.hops.Add(new Hop { beet = next, from = B.Pos[cur], at = I.clock + t, power = power * .92f });
                    made++;
                }
            }
            return made;
        }

        void Update()
        {
            var G = Game.I;
            if (!G || G.Paused) return;
            clock += Time.deltaTime;
            var B = G.Beets;
            for (int k = hops.Count - 1; k >= 0; k--)
            {
                var h = hops[k];
                if (clock < h.at) continue;
                hops[k] = hops[hops.Count - 1];
                hops.RemoveAt(hops.Count - 1);
                Vector3 p = B.Pos[h.beet] + Vector3.up * .6f; // above the leaves, or the canopy hides it
                Arcs.Bolt(h.from + Vector3.up * (h.first ? 0 : .6f), p, Random.value < .5f ? Blue : Hot, .26f, .09f);
                if (B.Pull(h.beet, h.power, Vector3.up * Random.Range(3f, 4.6f) + Random.insideUnitSphere * .7f))
                    Fx.Dirt(p, 3);
                Fx.Sparkle(p, Blue, 3, .9f);
                Fx.Zap(p, Blue);
                Sfx.Play("zap", .45f, p, 1 + Random.Range(-.1f, .25f));
            }
        }
    }
}
