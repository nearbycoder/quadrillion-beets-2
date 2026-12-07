using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Every particle effect, emitted from a handful of shared systems that live for the whole game, plus small pools of
    /// flashes and light pillars, so nothing is created per effect. Effects far from the camera are skipped and the
    /// counts follow the graphics quality. The ambient life (Critters, AirLife) hangs off the same object.
    /// </summary>
    [DefaultExecutionOrder(-10)] // LateUpdate before Game draws the beets, so a squash shows the frame it happens
    public class Fx : MonoBehaviour
    {
        static Fx I;
        ParticleSystem dirt, clod, puff, smoke, star, leaf, coin, swirl, glow, spark, streak, drop, ring, halo, spot;
        Vector3 camPos;
        float rich = 1;
        static readonly float[] Rich = { .6f, .8f, 1, 1.2f };
        int budget;
        void Awake() { I = this; }
        void Start()
        {
            Texture2D coinT = Paint("T_Coin", 64, CoinPx), ringT = Paint("T_Ring", 64, RingPx), clodT = Paint("T_Clod", 32, ClodPx);
            var glowM = Refs.Mat("FX_Bolt");
            dirt = Make(Refs.Mat("FX_Disc"), 1.4f, .9f, 2.2f);
            clod = Make(Copy("FX_Disc", clodT, 1), 1.7f, 1.1f, 4);
            puff = Make(Refs.Mat("FX_Puff"), -.06f, 1.1f, 0);
            smoke = Make(Refs.Mat("FX_Puff"), -.03f, 2.6f, .5f);
            star = Make(Refs.Mat("FX_Star"), -.1f, .8f, 3);
            leaf = Make(Refs.Mat("FX_Leaf"), .32f, 2.2f, 3);
            coin = Make(Copy("FX_Disc", coinT, 1.3f), 1.3f, .9f, 0);
            swirl = Make(Refs.Mat("FX_Swirl"), 0, .35f, 0);
            glow = Make(glowM, 0, .25f, 0);
            spark = Make(glowM, .9f, .45f, 0);
            streak = Make(glowM, 0, .4f, 0);
            drop = Make(Refs.Mat("FX_Disc"), 1.3f, .7f, 0);
            ring = Make(Copy("FX_Disc", ringT, 1), 0, .5f, 0);
            halo = Make(Copy("FX_Star", ringT, 2), 0, .4f, 0);
            var soft = Copy("FX_Puff", null, 1);
            soft.SetFloat("_Soft", 0); // lies flat on the ground, where a depth fade would hide it
            spot = Make(soft, 0, 4, 0);
            Grow(puff, .4f, 1.6f);
            Grow(smoke, .45f, 2.1f);
            Grow(glow, 1, .35f);
            Twinkle(star);
            Flutter(leaf, .9f, 1.6f);
            Flip(coin);
            Stretch(spark, .055f);
            Stretch(streak, .09f);
            Stretch(drop, .05f);
            foreach (var f in new[] { ring, halo, spot }) Flat(f);
            Fade(glow, .45f, .35f);
            Fade(spot, .85f, .7f);
            MakePools();
            gameObject.AddComponent<Critters>();
            gameObject.AddComponent<AirLife>();
        }

        // ---- systems -----------------------------------------------------------------------------------------
        ParticleSystem Make(Material mat, float g, float life, float spin)
        {
            var go = new GameObject(mat.name);
            go.transform.parent = transform;
            var p = go.AddComponent<ParticleSystem>();
            p.Stop();
            var m = p.main;
            m.loop = false;
            m.playOnAwake = false;
            m.startLifetime = life;
            m.gravityModifier = g;
            m.simulationSpace = ParticleSystemSimulationSpace.World;
            m.maxParticles = 3000;
            m.startRotation = new ParticleSystem.MinMaxCurve(0, 6.28f);
            var e = p.emission;
            e.enabled = false;
            var sh = p.shape;
            sh.enabled = false;
            Fade(p, .9f, .55f);
            if (spin > 0)
            {
                var r = p.rotationOverLifetime;
                r.enabled = true;
                r.z = new ParticleSystem.MinMaxCurve(-spin, spin);
            }
            var rd = go.GetComponent<ParticleSystemRenderer>();
            rd.sharedMaterial = mat;
            rd.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rd.receiveShadows = false;
            return p;
        }
        /// <summary>Full alpha at birth, <paramref name="mid"/> at <paramref name="at"/>, gone at death.</summary>
        static void Fade(ParticleSystem p, float mid, float at)
        {
            var c = p.colorOverLifetime;
            c.enabled = true;
            var gr = new Gradient();
            gr.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                       new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(mid, at), new GradientAlphaKey(0, 1) });
            c.color = gr;
        }
        static void Grow(ParticleSystem p, float a, float b)
        {
            var s = p.sizeOverLifetime;
            s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, a, 1, b));
        }
        static void Twinkle(ParticleSystem p)
        {
            var s = p.sizeOverLifetime;
            s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, .2f), new Keyframe(.12f, 1.15f), new Keyframe(.35f, .8f),
                                                                          new Keyframe(.55f, 1), new Keyframe(1, 0)));
        }
        /// <summary>Leaves and confetti drift and rock instead of dropping like stones.</summary>
        static void Flutter(ParticleSystem p, float noise, float drag)
        {
            var n = p.noise;
            n.enabled = true;
            n.strength = noise;
            n.frequency = .9f;
            n.scrollSpeed = .6f;
            n.quality = ParticleSystemNoiseQuality.Low;
            var l = p.limitVelocityOverLifetime;
            l.enabled = true;
            l.limit = 40;
            l.drag = drag;
        }
        /// <summary>Coins turn over as they fly: the sprite narrows and widens.</summary>
        static void Flip(ParticleSystem p)
        {
            var s = p.sizeOverLifetime;
            s.enabled = true;
            s.separateAxes = true;
            var c = new AnimationCurve();
            for (int i = 0; i <= 10; i++) c.AddKey(i / 10f, (i & 1) == 0 ? 1 : .12f);
            s.x = new ParticleSystem.MinMaxCurve(1, c);
            s.y = new ParticleSystem.MinMaxCurve(1, AnimationCurve.Constant(0, 1, 1));
            s.z = new ParticleSystem.MinMaxCurve(1, AnimationCurve.Constant(0, 1, 1));
        }
        static void Stretch(ParticleSystem p, float k)
        {
            var r = p.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.velocityScale = k;
            r.lengthScale = 1.2f;
        }
        /// <summary>Rings and marks that lie on the ground or the water and spread out.</summary>
        static void Flat(ParticleSystem p)
        {
            var m = p.main;
            m.startRotation3D = true;
            p.GetComponent<ParticleSystemRenderer>().alignment = ParticleSystemRenderSpace.World;
            var s = p.sizeOverLifetime;
            s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, .12f, 0, 4), new Keyframe(.35f, .82f), new Keyframe(1, 1, .2f, 0)));
        }
        static Material Copy(string from, Texture t, float boost)
        {
            var m = new Material(Refs.Mat(from)) { name = from + "+" };
            if (t) m.SetTexture("_MainTex", t);
            m.SetFloat("_Boost", boost);
            return m;
        }

        // ---- textures, drawn once at the start ---------------------------------------------------------------
        static float S(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.Clamp01((x - a) / (b - a)));
        static Texture2D Paint(string n, int s, System.Func<float, float, Color> f)
        {
            var t = new Texture2D(s, s, TextureFormat.RGBA32, true) { name = n, wrapMode = TextureWrapMode.Clamp };
            var px = new Color[s * s];
            for (int y = 0; y < s; y++)
                for (int x = 0; x < s; x++) px[y * s + x] = f((x + .5f) / s * 2 - 1, (y + .5f) / s * 2 - 1);
            t.SetPixels(px);
            t.Apply(true, true);
            return t;
        }
        static Color CoinPx(float x, float y)
        {
            float r = Mathf.Sqrt(x * x + y * y), lit = (-x * .6f + y * .8f) / Mathf.Max(r, .01f);
            float v = Mathf.Lerp(.74f + .12f * y, .55f + .45f * lit, S(.68f, .76f, r)); // a bevelled rim catching the light
            v -= S(.40f, .45f, r) * (1 - S(.50f, .55f, r)) * .2f;                       // a stamped ring
            v += Mathf.Exp(-((x + .3f) * (x + .3f) + (y - .35f) * (y - .35f)) * 12) * .55f; // the glint
            return new Color(v, v, v, 1 - S(.86f, .97f, r));
        }
        static Color RingPx(float x, float y)
        {
            float r = Mathf.Sqrt(x * x + y * y), d = (r - .76f) / .1f;
            return new Color(1, 1, 1, Mathf.Clamp01(Mathf.Exp(-d * d) + (1 - S(0, .8f, r)) * .1f) * (1 - S(.92f, 1, r)));
        }
        static Color ClodPx(float x, float y)
        {
            float a = Mathf.Atan2(y, x), r = Mathf.Sqrt(x * x + y * y);
            float edge = .72f + .1f * Mathf.Sin(a * 3 + 1) + .07f * Mathf.Sin(a * 5 + 2) + .05f * Mathf.Sin(a * 7);
            float h = Mathf.Repeat(Mathf.Sin(x * 127.1f + y * 311.7f) * 43758.5f, 1);
            float v = .78f + .3f * y - .25f * r + (h - .5f) * .25f;
            return new Color(v, v, v, 1 - S(edge - .1f, edge, r));
        }

        // ---- emitting ----------------------------------------------------------------------------------------
        bool Far(Vector3 p, float d) => (p - camPos).sqrMagnitude > d * d;
        static int N(int n) => n <= 0 ? 0 : Mathf.Max(1, (int)(n * I.rich + Random.value));
        static void E(ParticleSystem s, Vector3 p, int n, float sp, float up, Color a, Color b, float s0, float s1,
                      float spread = .2f, float life = 0)
        {
            if (!s) return;
            n = N(n);
            for (int i = 0; i < n; i++)
            {
                var v = Random.insideUnitSphere * sp;
                v.y = Mathf.Abs(v.y) * .5f + up * Random.Range(.5f, 1.1f);
                var e = new ParticleSystem.EmitParams { position = p + Random.insideUnitSphere * spread, velocity = v,
                                                        startColor = Color.Lerp(a, b, Random.value),
                                                        startSize = Random.Range(s0, s1), rotation = Random.Range(0, 360f) };
                if (life > 0) e.startLifetime = life * Random.Range(.7f, 1.2f);
                s.Emit(e, 1);
            }
        }
        static void One(ParticleSystem s, Vector3 p, Vector3 v, Color c, float size, float life)
        {
            if (!s) return;
            s.Emit(new ParticleSystem.EmitParams { position = p, velocity = v, startColor = c, startSize = size, startLifetime = life,
                                                   rotation = Random.Range(0, 360f) }, 1);
        }
        static void Lay(ParticleSystem s, Vector3 p, Color c, float size, float life)
        {
            if (!s) return;
            s.Emit(new ParticleSystem.EmitParams { position = p, velocity = Vector3.zero, startColor = c, startSize = size, startLifetime = life,
                                                   rotation3D = new Vector3(90, Random.Range(0, 360f), 0) }, 1);
        }

        static readonly Color D0 = new Color(.30f, .15f, .08f), D1 = new Color(.50f, .30f, .17f),
                              L0 = new Color(.35f, .65f, .15f), L1 = new Color(.6f, .85f, .25f),
                              Dust0 = new Color(.72f, .56f, .42f, .35f), Dust1 = new Color(.85f, .72f, .58f, .3f),
                              Gold0 = new Color(1, .72f, .12f), Gold1 = new Color(1, .92f, .5f), Gold = new Color(1, .85f, .35f),
                              Bolt = new Color(.7f, .85f, 1), Smoke0 = new Color(.42f, .39f, .37f, .42f), Smoke1 = new Color(.72f, .69f, .66f, .32f);

        public static void Dirt(Vector3 p, int n = 8)
        {
            if (!I || I.Far(p, 140)) return;
            E(I.dirt, p, n, 1.6f, 2.6f, D0, D1, .025f, .085f);
            E(I.clod, p, n / 3 + 1, 1.3f, 2.9f, D0 * .85f, D1, .06f, .14f, .12f);
            E(I.leaf, p + Vector3.up * .25f, n / 3, 1.2f, 1.6f, L0, L1, .06f, .13f);
            if (n >= 8) E(I.puff, p, 1 + n / 12, .5f, .35f, Dust0, Dust1, .25f, .5f, .15f, .7f);
        }
        public static void Dust(Vector3 p, int n = 4, float s = .5f)
        {
            if (I && !I.Far(p, 160)) E(I.puff, p, n, .8f, .5f, Dust0, Dust1, s * .6f, s);
        }
        public static void Coins(Vector3 p, int n)
        {
            if (!I || I.Far(p, 160)) return;
            E(I.coin, p + Vector3.up * .3f, n, 1.4f, 4.4f, Gold0, Gold1, .1f, .18f);
            E(I.star, p + Vector3.up * .5f, n / 2 + 2, 1.2f, 1.2f, new Color(1, .95f, .5f), Color.white, .12f, .3f);
            One(I.glow, p + Vector3.up * .4f, Vector3.zero, new Color(1, .8f, .3f, .45f), .9f + n * .02f, .22f);
        }
        public static void Sparkle(Vector3 p, Color c, int n = 10, float sp = 1.2f)
        {
            if (!I || I.Far(p, 180)) return;
            E(I.star, p, n, sp, .9f, c, Color.Lerp(c, Color.white, .55f), .08f, .26f, .4f + n * .006f);
            if (n >= 8) One(I.glow, p, Vector3.zero, new Color(c.r, c.g, c.b, .4f), .5f + n * .015f, .2f);
        }
        /// <summary>A firework shell bursting in the sky, sized to read from far off (Sparkle's stars are a few pixels at
        /// 70 m). Big stars, falling glow sparks and one soft flash; nothing laid flat, so no rings.</summary>
        public static void Shell(Vector3 p, Color c, float r = 12)
        {
            if (!I || I.Far(p, 260)) return;
            E(I.star, p, 70, r, 0, c, Color.Lerp(c, Color.white, .45f), r * .04f, r * .085f, .6f, 1.3f);
            E(I.spark, p, 90, r * 1.2f, 0, Color.Lerp(c, Color.white, .3f), c, r * .012f, r * .025f, .4f, 1.1f);
            One(I.glow, p, Vector3.zero, new Color(c.r, c.g, c.b, .5f), r * 1.7f, .3f);
        }
        public static void Swirl(Vector3 p, Color c)
        {
            if (I) E(I.swirl, p, 1, .05f, 0, c, c, .5f, .9f, .05f, .25f);
        }
        public static void Splash(Vector3 p, Color? c = null)
        {
            if (!I || I.Far(p, 140)) return;
            var a = c ?? new Color(.5f, .9f, 1);
            E(I.drop, p, 20, 1.6f, 3, a, Color.white, .03f, .08f, .25f);
            E(I.puff, p, 2, .6f, .6f, new Color(.9f, .95f, 1, .22f), new Color(1, 1, 1, .12f), .25f, .5f, .2f, .6f);
            if (Wet(p)) Ripple(p, 1.1f);
        }
        public static void Drip(Vector3 p, Color c)
        {
            if (I) E(I.drop, p, 1, .5f, .9f, c, Color.white, .012f, .03f, .03f, .4f);
        }
        /// <summary>A soft pop without the dirt, for balloons.</summary>
        public static void Boom2(Vector3 p, float r, Color c)
        {
            if (!I || I.Far(p, 300)) return;
            E(I.dirt, p, 34, r * 3.4f, 1, c, Color.white, .07f, .20f, r * .6f);
            E(I.puff, p, 6, r, .4f, Color.white, c, r * .4f, r * .8f, r * .4f, .5f);
            Lay(I.halo, p, new Color(c.r, c.g, c.b, .6f), r * 2.4f, .35f);
            One(I.glow, p, Vector3.zero, new Color(c.r, c.g, c.b, .5f), r * 1.8f, .18f);
        }
        public static void Boom(Vector3 p, float r, Color c)
        {
            if (!I) return;
            Sfx.Play("boom", .9f, p);
            var pl = Game.I.Player;
            float d = Vector3.Distance(pl.transform.position, p);
            pl.Shake(Mathf.Clamp01(1.2f - d / 30) * .55f);
            Critters.Scare(p, 22 + r * 6);
            if (I.Far(p, 400)) return;
            E(I.puff, p, 16, r * 1.1f, 1.2f, Color.Lerp(c, Color.white, .3f), c * .7f, r * .5f, r * .95f, r * .35f, .7f);
            E(I.smoke, p + Vector3.up * r * .4f, 6, r * .35f, 1.3f, Smoke0, Smoke1, r * .45f, r * .8f, r * .4f, 2.4f);
            E(I.star, p, 14, r * 2.2f, 2, new Color(1, .9f, .5f), Color.white, .3f, .8f);
            E(I.spark, p + Vector3.up * .3f, 22, r * 3, r * 2.2f, new Color(1, .75f, .3f), new Color(1, .95f, .7f), .05f, .11f, r * .3f, .55f);
            Dirt(p, 28);
            E(I.clod, p, 8, r * 1.6f, r * 2.2f, D0 * .8f, D1, .1f, .22f, r * .3f);
            Lay(I.ring, p + Vector3.up * .08f, new Color(.78f, .66f, .52f, .55f), r * 3.4f, .7f);
            Lay(I.halo, p + Vector3.up * .2f, new Color(1, .8f, .5f, .7f), r * 2.6f, .3f);
            Lay(I.spot, p + Vector3.up * .05f, new Color(.08f, .06f, .05f, .55f), r * 1.5f, 6);
            One(I.glow, p + Vector3.up * r * .3f, Vector3.zero, new Color(1, .7f, .35f, .7f), r * 2.6f, .25f);
            I.Ball(p, r);
        }

        // ---- the sequel's moments ---------------------------------------------------------------------------
        /// <summary>A beet leaves the ground: it pops and wobbles, soil and a leaf or two fly, golden ones shine.</summary>
        public static void Uproot(Vector3 p, int beet)
        {
            if (!I) return;
            I.Squash(beet);
            if (I.budget <= 0 || I.Far(p, 70)) return;
            I.budget--;
            One(I.glow, p + Vector3.up * .25f, Vector3.zero, new Color(1, .95f, .8f, .35f), .6f, .12f);
            Lay(I.ring, p + Vector3.up * .05f, new Color(.55f, .42f, .3f, .5f), .95f, .35f);
            E(I.clod, p, 2, 1, 2.6f, D0, D1, .05f, .11f, .1f);
            E(I.leaf, p + Vector3.up * .4f, 1, .9f, 1.8f, L0, L1, .07f, .12f, .1f);
            var B = BeetWorld.I;
            if (Pickups.IsGolden(beet))
            {
                Sparkle(p + Vector3.up * .4f, Gold, 22, 1.8f);
                Lay(I.halo, p + Vector3.up * .1f, new Color(1, .85f, .3f, .8f), 2.6f, .45f);
                Pillar(p, Gold, 6, .9f);
            }
            else if (B && B.ZoneOf(beet) == 9) // Volt Island beets come up crackling
                E(I.spark, p + Vector3.up * .2f, 4, 1.6f, 1.4f, Bolt, Color.white, .03f, .06f, .1f, .3f);
        }
        /// <summary>Selling: a burst at the chute and a stream of coins arcing back to the player.</summary>
        public static void Sell(Vector3 at, int n)
        {
            if (!I) return;
            Coins(at, Mathf.Clamp(n / 10, 3, 12));
            Lay(I.halo, at, new Color(1, .82f, .3f, .7f), 2.6f, .4f);
            One(I.glow, at, Vector3.zero, new Color(1, .8f, .3f, .6f), 2.2f, .3f);
            var P = Game.I.Player;
            Vector3 to = P.transform.position + Vector3.up * 1.05f + P.transform.forward * .45f;
            int k = N(Mathf.Clamp(n / 3, 5, 30));
            for (int i = 0; i < k; i++)
            {
                float T = Random.Range(.5f, .9f), g = 9.81f * 1.3f;
                Vector3 a = at + Random.insideUnitSphere * .3f, b = to + Random.insideUnitSphere * .25f;
                One(I.coin, a, (b - a) / T + Vector3.up * (.5f * g * T), Color.Lerp(Gold0, Gold1, Random.value), Random.Range(.11f, .17f), T);
                if (i < 6) Later(T + i * .01f, Ev.Tink, b, Gold, 0);
            }
            if (n >= 40) Confetti(at + Vector3.up * .4f, 16 + Mathf.Min(n / 20, 24));
        }
        /// <summary>Paying for something: coins hop from the player to it, and it glints.</summary>
        public static void Spend(Vector3 to)
        {
            if (!I) return;
            var P = Game.I.Player;
            Vector3 from = P.transform.position + Vector3.up * 1.1f + P.transform.forward * .4f;
            int k = N(10);
            for (int i = 0; i < k; i++)
            {
                float T = Random.Range(.45f, .7f), g = 9.81f * 1.3f;
                Vector3 b = to + Random.insideUnitSphere * .3f;
                One(I.coin, from, (b - from) / T + Vector3.up * (.5f * g * T), Color.Lerp(Gold0, Gold1, Random.value), Random.Range(.1f, .15f), T);
            }
            Later(.6f, Ev.Burst, to, Gold, .8f);
        }
        /// <summary>Something good opened or switched on: a flash, two shock rings, sparks and stars.</summary>
        public static void Burst(Vector3 p, Color c, float r = 1)
        {
            if (!I || I.Far(p, 300)) return;
            One(I.glow, p, Vector3.zero, new Color(c.r, c.g, c.b, .75f), 2.4f * r, .35f);
            Lay(I.halo, p, new Color(c.r, c.g, c.b, .8f), 3 * r, .45f);
            Later(.12f, Ev.Halo, p, c, 4.6f * r);
            E(I.spark, p, 22, 4.5f * r, 2.5f * r, c, Color.white, .04f, .09f, .2f * r, .6f);
            E(I.star, p, 24, 2.4f * r, 1.4f, c, Color.Lerp(c, Color.white, .6f), .1f, .3f, .5f * r);
        }
        /// <summary>A Thunder Stone or Volt Pylon wakes: a pillar of light, rings across the ground, the birds take off.</summary>
        public static void Wake(Vector3 p, Color c)
        {
            if (!I) return;
            Pillar(p, c, 38, 2.4f);
            Burst(p + Vector3.up * 1.4f, c, 1.5f);
            Lay(I.ring, p + Vector3.up * .08f, new Color(.8f, .75f, .7f, .5f), 10, .9f);
            Later(.25f, Ev.Halo, p + Vector3.up * .15f, c, 12);
            E(I.puff, p, 10, 2.4f, .3f, Dust0, Dust1, .6f, 1.1f, 1.2f, 1.1f);
            Critters.Scare(p, 45);
        }
        /// <summary>Lightning hits the ground: blinding core, shock rings, sparks and embers, then a scorch and smoke.</summary>
        public static void Strike(Vector3 at)
        {
            if (!I) return;
            Critters.Scare(at, 60);
            var pl = Game.I.Player;
            pl.Shake(Mathf.Clamp01(1.1f - Vector3.Distance(pl.transform.position, at) / 45) * .5f);
            if (I.Far(at, 400)) return;
            One(I.glow, at + Vector3.up * .8f, Vector3.zero, new Color(.75f, .85f, 1, .95f), 8, .32f);
            One(I.glow, at + Vector3.up * .3f, Vector3.zero, new Color(1, 1, 1, .9f), 3, .16f);
            Lay(I.halo, at + Vector3.up * .15f, new Color(.7f, .85f, 1, .9f), 9, .4f);
            Later(.1f, Ev.Halo, at + Vector3.up * .2f, Bolt, 14);
            Lay(I.ring, at + Vector3.up * .07f, new Color(.75f, .7f, .65f, .6f), 9, 1);
            Lay(I.spot, at + Vector3.up * .05f, new Color(.05f, .04f, .04f, .7f), 3.2f, 9);
            E(I.spark, at + Vector3.up * .3f, 40, 9, 6, Bolt, Color.white, .05f, .1f, .4f, .6f);
            E(I.spark, at + Vector3.up * .3f, 18, 4, 5, new Color(1, .55f, .15f), new Color(1, .85f, .4f), .04f, .08f, .5f, 1.4f);
            E(I.smoke, at + Vector3.up * .6f, 5, .8f, 1.5f, Smoke0, Smoke1, .8f, 1.4f, .6f, 2.6f);
            Dirt(at, 30);
            for (int i = 1; i <= 10; i++) Later(i * .28f, Ev.Smoulder, at, Color.white, 0);
            Ball(at, 2.2f, new Color(.75f, .85f, 1, .4f));
        }
        /// <summary>Landing from a jump: a ring of dust (snow, sand or spray) pushed out from the feet.</summary>
        public static void Land(Vector3 p, float k)
        {
            if (!I) return;
            if (Wet(p))
            {
                Splash(p + Vector3.up * .1f);
                return;
            }
            Color a = Ground(p, out Color b);
            Lay(I.ring, p + Vector3.up * .05f, new Color(a.r, a.g, a.b, .5f), .9f + k * 1.6f, .45f);
            E(I.puff, p + Vector3.up * .05f, 3 + (int)(k * 6), .9f + k * 1.4f, .25f, a, b, .3f, .5f + k * .3f, .3f, .7f);
            if (k > .6f) E(I.clod, p, 3, 1.2f, 1.8f, D0, D1, .04f, .08f, .2f);
        }
        /// <summary>Each footstep: spray in shallow water, a puff on snow and sand, dust when running.</summary>
        public static void Step(Vector3 p, bool run)
        {
            if (!I) return;
            if (Wet(p))
            {
                E(I.drop, p + Vector3.up * .05f, run ? 8 : 5, .9f, 1.8f, new Color(.6f, .85f, 1), Color.white, .02f, .05f, .2f);
                Ripple(p, .7f);
                Sfx.Play("splash", run ? .14f : .09f, p, Random.Range(1.3f, 1.6f));
                return;
            }
            int z = Zone(p);
            bool soft = z == 5 || z == 6 || z == 10 || z == 11;
            if (!run && !soft) return;
            Color a = Ground(p, out Color b);
            E(I.puff, p + Vector3.up * .05f, 1, .5f, .25f, a, b, .25f, run ? .45f : .32f, .1f, .6f);
        }
        /// <summary>A ring spreading on the water.</summary>
        public static void Ripple(Vector3 p, float s)
        {
            if (!I || I.Far(p, 90)) return;
            p.y = Water + .03f;
            Lay(I.ring, p, new Color(.9f, .97f, 1, .5f), s, .9f * Mathf.Sqrt(s));
            Later(.18f, Ev.Ripple, p, Color.white, s * .6f);
        }
        /// <summary>Something small going into or out of the water: a few drops and a ring.</summary>
        public static void Plop(Vector3 p, float s)
        {
            if (!I || I.Far(p, 80)) return;
            E(I.drop, p + Vector3.up * .05f, (int)(6 * s) + 2, .7f * s, 1.8f * s, new Color(.7f, .88f, 1), Color.white, .02f, .045f, .1f);
            Ripple(p, .8f * s + .3f);
        }
        /// <summary>A raindrop hitting the ground or a puddle.</summary>
        public static void RainHit(Vector3 p, bool water)
        {
            if (!I) return;
            Lay(I.ring, p + Vector3.up * (water ? .03f : .06f), new Color(.85f, .9f, 1, water ? .45f : .32f), water ? Random.Range(.35f, .6f) : .3f, .45f);
            if (!water) One(I.drop, p + Vector3.up * .05f, Random.insideUnitSphere * .5f + Vector3.up * 1.2f, new Color(.8f, .88f, 1, .7f), .02f, .25f);
        }
        public static void Ring(Vector3 p, Color c, float r, bool glowing = true)
        {
            if (I && !I.Far(p, 200)) Lay(glowing ? I.halo : I.ring, p, c, r * 2, glowing ? .4f : .6f);
        }
        public static void Glow(Vector3 p, Color c, float size, float life = .2f)
        {
            if (I && !I.Far(p, 250)) One(I.glow, p, Vector3.zero, c, size, life);
        }
        public static void Sparks(Vector3 p, Color c, int n = 10, float sp = 3, float life = .45f)
        {
            if (I && !I.Far(p, 150)) E(I.spark, p, n, sp, sp * .6f, c, Color.Lerp(c, Color.white, .6f), .03f, .07f, .1f, life);
        }
        public static void Smoke(Vector3 p, int n = 3, float s = .8f)
        {
            if (I && !I.Far(p, 200)) E(I.smoke, p, n, s * .4f, .8f, Smoke0, Smoke1, s * .7f, s, s * .3f, 2.2f);
        }
        public static void Leaves(Vector3 p, int n, Color a, Color b)
        {
            if (I && !I.Far(p, 120)) E(I.leaf, p, n, 1.2f, 1.4f, a, b, .06f, .13f, .3f);
        }
        /// <summary>Cut grass flying off a blade.</summary>
        public static void Clippings(Vector3 p, int n = 4)
        {
            if (I && !I.Far(p, 100)) E(I.leaf, p, n, 2.2f, 1.6f, new Color(.4f, .7f, .15f), new Color(.75f, .9f, .3f), .04f, .08f, .2f, 1.2f);
        }
        public static void Confetti(Vector3 p, int n)
        {
            if (!I || I.Far(p, 150)) return;
            n = N(n);
            for (int i = 0; i < n; i++)
            {
                var v = Random.insideUnitSphere * 2.6f;
                v.y = Mathf.Abs(v.y) + Random.Range(3, 5.5f);
                One(I.leaf, p, v, Color.HSVToRGB(Random.value, .65f, 1), Random.Range(.07f, .12f), Random.Range(1.6f, 2.6f));
            }
        }
        /// <summary>Lines of wind, for fans and gusts.</summary>
        public static void Gust(Vector3 p, Vector3 v)
        {
            if (I && !I.Far(p, 80)) One(I.streak, p, v, new Color(1, 1, 1, .16f), Random.Range(.03f, .06f), Random.Range(.25f, .45f));
        }
        /// <summary>A flash and puff at a muzzle, pointing along dir.</summary>
        public static void Muzzle(Vector3 p, Vector3 dir, Color c)
        {
            if (!I) return;
            One(I.glow, p, Vector3.zero, new Color(c.r, c.g, c.b, .55f), .5f, .08f);
            for (int i = 0; i < 4; i++)
                One(I.puff, p, dir * Random.Range(1.5f, 3) + Random.insideUnitSphere * .5f, new Color(.9f, .88f, .85f, .3f), Random.Range(.15f, .3f), .5f);
            E(I.spark, p, 4, 1, .3f, c, Color.white, .02f, .04f, .02f, .2f);
        }
        /// <summary>Electricity landing on something: a crackle of sparks and a blue flash.</summary>
        public static void Zap(Vector3 p, Color c)
        {
            if (!I || I.Far(p, 150)) return;
            One(I.glow, p, Vector3.zero, new Color(c.r, c.g, c.b, .55f), 1.1f, .12f);
            E(I.spark, p, 6, 3.2f, 2.2f, c, Color.white, .03f, .06f, .1f, .35f);
        }
        /// <summary>A glittering trail, one bit per call.</summary>
        public static void Trail(Vector3 p, Color c, float s = .12f)
        {
            if (I && !I.Far(p, 120)) One(I.star, p + Random.insideUnitSphere * .1f, Random.insideUnitSphere * .3f, c, s * Random.Range(.7f, 1.2f), .5f);
        }

        // ---- helpers -----------------------------------------------------------------------------------------
        /// <summary>The sea and the bog ponds are one plane.</summary>
        public const float Water = 0;
        static bool Wet(Vector3 p) => WorldData.I != null && p.y < Water + .45f && p.y > -15 && WorldData.I.Height(p.x, p.z) < Water - .03f;
        static int Zone(Vector3 p) => WorldData.I != null ? WorldData.I.ZoneAt(p.x, p.z) : -1;
        static Color Ground(Vector3 p, out Color b)
        {
            int z = Zone(p);
            if (z == 6 || z == 11)
            {
                b = new Color(1, 1, 1, .35f);
                return new Color(.88f, .93f, 1, .45f);
            }
            if (z == 5 || z == 10)
            {
                b = new Color(.95f, .88f, .72f, .3f);
                return new Color(.86f, .78f, .6f, .4f);
            }
            if (z == 7)
            {
                b = new Color(.85f, .55f, .4f, .3f);
                return new Color(.72f, .42f, .3f, .38f);
            }
            b = Dust1;
            return Dust0;
        }

        // ---- the squash of a popped beet -----------------------------------------------------------------------
        readonly int[] sqI = new int[64];
        readonly float[] sqT = new float[64];
        int sqN;
        void Squash(int beet)
        {
            if (sqN >= sqI.Length || beet < 0) return;
            sqI[sqN] = beet;
            sqT[sqN++] = 0;
        }
        void LateUpdate()
        {
            var B = BeetWorld.I;
            if (!B) return;
            float dt = Time.deltaTime;
            for (int k = sqN - 1; k >= 0; k--)
            {
                int i = sqI[k];
                float t = sqT[k] += dt;
                bool gone = B.State[i] == BeetState.Gone;
                if (t < .38f && !gone)
                {
                    B.Resize(i, 1 + .42f * Mathf.Exp(-9 * t) * Mathf.Cos(22 * t));
                    continue;
                }
                if (!gone) B.Resize(i, 1);
                sqI[k] = sqI[--sqN];
                sqT[k] = sqT[sqN];
            }
        }

        // ---- things that happen a moment later -----------------------------------------------------------------
        enum Ev : byte { Tink, Halo, Ripple, Smoulder, Burst }
        struct Pending
        {
            public float t, a;
            public Ev k;
            public Vector3 p;
            public Color c;
        }
        readonly Pending[] later = new Pending[128];
        int laterN;
        static void Later(float dt, Ev k, Vector3 p, Color c, float a)
        {
            if (!I || I.laterN >= I.later.Length) return;
            I.later[I.laterN++] = new Pending { t = Time.time + dt, k = k, p = p, c = c, a = a };
        }
        void Run(in Pending e)
        {
            switch (e.k)
            {
            case Ev.Tink:
                Sfx.Play("coin", .3f, null, Random.Range(1.1f, 1.5f));
                One(star, e.p, Random.insideUnitSphere * .4f, Color.white, .12f, .3f);
                break;
            case Ev.Halo:
                Lay(halo, e.p, new Color(e.c.r, e.c.g, e.c.b, .6f), e.a, .5f);
                break;
            case Ev.Ripple:
                Lay(ring, e.p, new Color(.9f, .97f, 1, .35f), e.a, .8f);
                break;
            case Ev.Smoulder:
                E(smoke, e.p + Vector3.up * .3f, 1, .3f, 1.1f, Smoke0, Smoke1, .6f, 1, .5f, 2.4f);
                E(spark, e.p + Vector3.up * .1f, 2, .6f, 2, new Color(1, .5f, .12f), new Color(1, .8f, .35f), .03f, .05f, .8f, 1.2f);
                break;
            case Ev.Burst:
                Burst(e.p, e.c, e.a);
                break;
            }
        }

        // ---- pooled flashes and light pillars --------------------------------------------------------------------
        const int Balls = 6, Beams = 4;
        readonly Renderer[] ballR = new Renderer[Balls], beamR = new Renderer[Beams];
        readonly float[] ballT = new float[Balls], ballS = new float[Balls], beamT = new float[Beams], beamL = new float[Beams], beamH = new float[Beams];
        readonly Color[] ballC = new Color[Balls], beamC = new Color[Beams];
        MaterialPropertyBlock mpb;
        void MakePools()
        {
            mpb = new MaterialPropertyBlock();
            for (int i = 0; i < Balls; i++)
            {
                var g = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                Destroy(g.GetComponent<Collider>());
                g.name = "FlashBall";
                g.transform.parent = transform;
                ballR[i] = g.GetComponent<Renderer>();
                ballR[i].sharedMaterial = Refs.Mat("FX_Flash");
                ballR[i].shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                g.SetActive(false);
                ballT[i] = 1;
            }
            var tube = Tube();
            for (int i = 0; i < Beams; i++)
            {
                var g = new GameObject("Pillar");
                g.transform.parent = transform;
                g.AddComponent<MeshFilter>().sharedMesh = tube;
                beamR[i] = g.AddComponent<MeshRenderer>();
                beamR[i].sharedMaterial = Refs.Mat("FX_Beam");
                beamR[i].shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                g.SetActive(false);
                beamT[i] = 1;
            }
        }
        /// <summary>An open cylinder one metre round and high, v running up it, for the Beam shader.</summary>
        static Mesh Tube()
        {
            const int n = 20;
            var v = new Vector3[(n + 1) * 2];
            var nr = new Vector3[v.Length];
            var uv = new Vector2[v.Length];
            var t = new int[n * 6];
            for (int i = 0; i <= n; i++)
            {
                float a = i * Mathf.PI * 2 / n;
                var d = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                v[i * 2] = d;
                v[i * 2 + 1] = d + Vector3.up;
                nr[i * 2] = nr[i * 2 + 1] = d;
                uv[i * 2] = new Vector2(i / (float)n, 0);
                uv[i * 2 + 1] = new Vector2(i / (float)n, 1);
                if (i == n) break;
                int b = i * 2, k = i * 6;
                t[k] = b; t[k + 1] = b + 1; t[k + 2] = b + 2;
                t[k + 3] = b + 1; t[k + 4] = b + 3; t[k + 5] = b + 2;
            }
            var m = new Mesh { name = "FX_Tube", vertices = v, normals = nr, uv = uv, triangles = t };
            m.bounds = new Bounds(Vector3.up * .5f, new Vector3(2, 1, 2));
            return m;
        }
        void Ball(Vector3 p, float r) => Ball(p, r, new Color(1, .62f, .3f, .3f));
        static void Ball(Vector3 p, float r, Color c)
        {
            int k = 0;
            for (int i = 1; i < Balls; i++)
                if (I.ballT[i] > I.ballT[k]) k = i;
            I.ballT[k] = 0;
            I.ballS[k] = r;
            I.ballC[k] = c;
            I.ballR[k].transform.position = p;
            I.ballR[k].gameObject.SetActive(true);
        }
        /// <summary>A column of light that shoots up and fades.</summary>
        public static void Pillar(Vector3 p, Color c, float h, float life)
        {
            if (!I || I.Far(p, 500)) return;
            int k = 0;
            for (int i = 1; i < Beams; i++)
                if (I.beamT[i] > I.beamT[k]) k = i;
            I.beamT[k] = 0;
            I.beamL[k] = life;
            I.beamH[k] = h;
            I.beamC[k] = c;
            I.beamR[k].transform.position = p;
            I.beamR[k].gameObject.SetActive(true);
        }
        void Update()
        {
            var c = Camera.main;
            if (c) camPos = c.transform.position;
            budget = 10;
            rich = Rich[Mathf.Clamp((int)Shader.GetGlobalFloat("_BeetQ"), 0, 3)];
            float now = Time.time, dt = Time.deltaTime;
            for (int i = 0; i < laterN; i++)
                if (now >= later[i].t)
                {
                    var e = later[i];
                    later[i--] = later[--laterN];
                    Run(e);
                }
            for (int i = 0; i < Balls; i++)
            {
                if (ballT[i] >= 1) continue;
                float t = ballT[i] = Mathf.Min(1, ballT[i] + dt * 4.5f);
                var r = ballR[i];
                r.transform.localScale = Vector3.one * ballS[i] * (.7f + .9f * Mathf.Sqrt(t));
                var col = ballC[i];
                col.a *= Mathf.Max(0, 1 - t) * (1 - t);
                mpb.Clear();
                mpb.SetColor("_Tint", col);
                r.SetPropertyBlock(mpb);
                if (t >= 1) r.gameObject.SetActive(false);
            }
            for (int i = 0; i < Beams; i++)
            {
                if (beamT[i] >= 1) continue;
                float t = beamT[i] = Mathf.Min(1, beamT[i] + dt / beamL[i]);
                var r = beamR[i];
                float w = .7f + 1.1f * t, up = Mathf.Min(1, t * 7);
                r.transform.localScale = new Vector3(w, beamH[i] * up * up * (3 - 2 * up), w);
                var col = beamC[i];
                col.a = .85f * (t < .08f ? t / .08f : Mathf.Pow(1 - (t - .08f) / .92f, 1.6f));
                mpb.Clear();
                mpb.SetColor("_Tint", col);
                mpb.SetFloat("_Boost", 2.2f);
                r.SetPropertyBlock(mpb);
                if (t >= 1) r.gameObject.SetActive(false);
            }
        }

        /// <summary>Tests: show an effect by name at a point.</summary>
        /// <summary>Lane P (Prewarm): one long-lived particle from every system and a flash and a pillar at p (on), then all
        /// cleared (off), so each effect's shader is compiled at start-up instead of the first time it plays.</summary>
        public static void Prewarm(Vector3 p, bool on)
        {
            if (!I || !I.dirt) return;
            var all = new[] { I.dirt, I.clod, I.puff, I.smoke, I.star, I.leaf, I.coin, I.swirl, I.glow, I.spark, I.streak, I.drop, I.ring, I.halo, I.spot };
            for (int i = 0; i < all.Length; i++)
            {
                if (!all[i]) continue;
                if (!on)
                {
                    all[i].Clear();
                    continue;
                }
                var at = p + new Vector3((i % 5 - 2) * 1.2f, i / 5 - 1, 0);
                if (i >= 12) Lay(all[i], at, Color.white, 1, 30);
                else One(all[i], at, Vector3.zero, Color.white, .5f, 30);
            }
            I.ballR[0].transform.position = p + Vector3.left * 3;
            I.ballR[0].transform.localScale = Vector3.one;
            I.ballR[0].gameObject.SetActive(on);
            I.beamR[0].transform.position = p + Vector3.right * 3 + Vector3.down;
            I.beamR[0].transform.localScale = Vector3.one;
            I.beamR[0].gameObject.SetActive(on);
        }

        public static void Test(string n, Vector3 p)
        {
            var B = BeetWorld.I;
            switch (n)
            {
            case "pull":
                for (int k = 0, i; k < 12 && (i = B.Nearest(p + Random.insideUnitSphere * 2, 4, BeetWorld.OnlyPlanted)) >= 0; k++)
                {
                    Dirt(B.Pos[i], 9);
                    B.Pull(i, 1e9f, Vector3.up * 3 + Random.insideUnitSphere);
                }
                break;
            case "sell": Sell(p + Vector3.up * 1.1f, 160); Sfx.Play("sell", .9f, p); break;
            case "spend": Spend(p + Vector3.up); break;
            case "boom": Boom(p, 3, new Color(1, .5f, .2f)); break;
            case "strike":
                Cine.Bolt(p + new Vector3(4, 70, -3), p, new Color(.75f, .85f, 1), .35f, .35f);
                Strike(p);
                break;
            case "wake": Wake(p, new Color(.7f, .45f, 1)); break;
            case "burst": Burst(p + Vector3.up, new Color(.3f, .95f, 1)); break;
            case "land": Land(p, 1); break;
            case "splash": Splash(p); break;
            case "coins": Coins(p, 30); break;
            case "scare": Critters.Scare(p, 30); break;
            case "birds": Critters.TestFlock(p); break;
            case "fish": Critters.TestFish(p); break;
            }
        }
    }
}
