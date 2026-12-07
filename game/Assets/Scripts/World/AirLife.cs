using UnityEngine;

namespace Beets
{
    /// <summary>
    /// What hangs in the air around the camera: motes and pollen in the sun, fireflies and will-o'-wisps after dark,
    /// shooting stars on clear nights, leaves and blossom in the Orchard and the Woods, snow in the Peaks, embers by
    /// the fires, sparks round the power gear and Volt Island, spores in the Underroot, spray at the fountains, and in a
    /// storm rain splashing all round and leaves torn off the trees. All emitted by hand into a few shared systems,
    /// near the camera only, at rates that follow the graphics quality.
    /// </summary>
    public class AirLife : MonoBehaviour
    {
        ParticleSystem motes, flies, leaves, snow, embers, spores, wisps, stars, dust;
        float q = 1, zoneT, roofT, sparkT, voltT, fountT, starT = 6;
        float aMotes, aFlies, aLeaves, aSnow, aEmbers, aSpores, aWisps, aDust, aRain;
        int zone = -1;
        bool roof, ok;
        Transform cam;
        Vector3 cp, fwd;
        static readonly float[] Q = { .25f, .6f, 1, 1.4f };

        void Start()
        {
            var glow = Weather.Mat("FX_Bolt");
            if (!glow) return;
            var dim = new Material(glow) { name = "FX_Mote" };
            dim.SetFloat("_Boost", 1.1f);
            var flake = new Material(Weather.Mat("FX_Rain") ?? Weather.Mat("FX_Puff")) { name = "FX_Flake" };
            flake.SetColor("_Tint", Color.white);
            var haze = new Material(Weather.Mat("FX_Puff")) { name = "FX_Haze" };
            motes = Make(dim, 0, 220, .25f, .5f);
            flies = Make(glow, 0, 200, .5f, .7f);
            leaves = Make(Weather.Mat("FX_Leaf"), .1f, 260, .9f, 1.4f);
            snow = Make(flake, 0, 1200, .25f, .3f);
            embers = Make(glow, -.12f, 160, .7f, .5f);
            spores = Make(dim, -.02f, 200, .35f, .5f);
            wisps = Make(glow, 0, 30, .3f, .4f);
            stars = Make(glow, 0, 6, 0, 0);
            dust = Make(haze, 0, 80, .4f, .3f);
            Spin(leaves, 3);
            Spin(snow, 1);
            Blink(flies);
            Fade(motes);
            Fade(spores);
            Fade(dust);
            Fade(wisps);
            var r = stars.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.velocityScale = .07f;
            r.lengthScale = 1;
            var e = embers.colorOverLifetime;
            e.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(new Color(1, .5f, .3f), 1) },
                      new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, .1f), new GradientAlphaKey(.8f, .6f), new GradientAlphaKey(0, 1) });
            e.color = g;
            ok = true;
        }
        ParticleSystem Make(Material m, float g, int max, float noise, float freq)
        {
            var go = new GameObject("Air " + m.name);
            go.transform.parent = transform;
            var p = go.AddComponent<ParticleSystem>();
            p.Stop();
            var mm = p.main;
            mm.loop = false;
            mm.playOnAwake = false;
            mm.gravityModifier = g;
            mm.simulationSpace = ParticleSystemSimulationSpace.World;
            mm.maxParticles = max;
            var em = p.emission;
            em.enabled = false;
            var sh = p.shape;
            sh.enabled = false;
            if (noise > 0)
            {
                var n = p.noise;
                n.enabled = true;
                n.strength = noise;
                n.frequency = freq;
                n.scrollSpeed = .3f;
                n.quality = ParticleSystemNoiseQuality.Low;
            }
            var c = p.colorOverLifetime;
            c.enabled = true;
            var gr = new Gradient();
            gr.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                       new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(1, .8f), new GradientAlphaKey(0, 1) });
            c.color = gr;
            var rd = go.GetComponent<ParticleSystemRenderer>();
            rd.sharedMaterial = m;
            rd.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rd.receiveShadows = false;
            return p;
        }
        static void Spin(ParticleSystem p, float s)
        {
            var r = p.rotationOverLifetime;
            r.enabled = true;
            r.z = new ParticleSystem.MinMaxCurve(-s, s);
        }
        static void Fade(ParticleSystem p)
        {
            var c = p.colorOverLifetime;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                      new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, .25f), new GradientAlphaKey(1, .7f), new GradientAlphaKey(0, 1) });
            c.color = g;
        }
        /// <summary>Fireflies glow, go dark and glow again; each lives a different time, so they never blink together.</summary>
        static void Blink(ParticleSystem p)
        {
            var c = p.colorOverLifetime;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                      new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, .1f), new GradientAlphaKey(.05f, .24f), new GradientAlphaKey(.9f, .38f),
                              new GradientAlphaKey(.1f, .55f), new GradientAlphaKey(1, .7f), new GradientAlphaKey(.15f, .86f), new GradientAlphaKey(0, 1) });
            c.color = g;
        }
        static void Emit(ParticleSystem s, Vector3 p, Vector3 v, Color c, float size, float life)
        {
            s.Emit(new ParticleSystem.EmitParams { position = p, velocity = v, startColor = c, startSize = size, startLifetime = life,
                                                   rotation = Random.Range(0, 360f) }, 1);
        }
        /// <summary>How many to emit this frame for a rate per second, carrying the fraction over.</summary>
        static int Count(ref float acc, float rate, float dt)
        {
            acc += rate * dt;
            int n = (int)acc;
            acc -= n;
            return Mathf.Min(n, 20);
        }
        /// <summary>A point round the camera, mostly in front where it can be seen, at a height above the ground.</summary>
        Vector3 Around(float r0, float r1, float h0, float h1, float front = .75f)
        {
            float a = Random.value < front ? Mathf.Atan2(fwd.z, fwd.x) + Random.Range(-1.2f, 1.2f) : Random.value * Mathf.PI * 2;
            float r = Mathf.Lerp(r0, r1, Mathf.Sqrt(Random.value));
            var p = cp + new Vector3(Mathf.Cos(a) * r, 0, Mathf.Sin(a) * r);
            p.y = Mathf.Max(WorldData.I.Height(p.x, p.z), Fx.Water) + Random.Range(h0, h1);
            return p;
        }
        static bool In(int z, int bits) => (bits & 1 << (z < 0 || z > 12 ? 13 : z)) != 0; // bit 13 is the town square
        bool meadow, orchard, woods, peaks, bog, volt, dusty;

        void Update()
        {
            if (!ok || Game.I == null || WorldData.I == null) return;
            if (!cam)
            {
                var c = Camera.main;
                if (!c) return;
                cam = c.transform;
            }
            float dt = Time.deltaTime;
            if (dt <= 0) return;
            if (!Anchors.Ready) Anchors.Scan();
            cp = cam.position;
            fwd = cam.forward;
            fwd.y = 0;
            fwd = fwd.sqrMagnitude > 1e-4f ? fwd.normalized : Vector3.forward;
            q = Q[Mathf.Clamp((int)Shader.GetGlobalFloat("_BeetQ"), 0, 3)];
            if ((zoneT -= dt) < 0)
            {
                zoneT = .5f;
                zone = WorldData.I.ZoneAt(cp.x, cp.z);
                meadow = In(zone, 1 << 13 | 1 << 0 | 1 << 1 | 1 << 2 | 1 << 4 | 1 << 12);
                orchard = zone == 2;
                woods = zone == 12;
                peaks = In(zone, 1 << 6 | 1 << 11);
                bog = zone == 3;
                volt = zone == 9;
                dusty = In(zone, 1 << 4 | 1 << 7);
            }
            if ((roofT -= dt) < 0)
            {
                roofT = .3f;
                roof = Physics.Raycast(cp + Vector3.up * .3f, Vector3.up, 25, ~(1 << 2), QueryTriggerInteraction.Ignore);
            }
            bool cave = cp.y < -15, menu = Game.I.InMenu && !Film.Free;
            float night = DayNight.Night, storm = Weather.Storm, day = 1 - night, open = cave || roof ? 0 : 1;
            float calm = Mathf.Clamp01(1.4f - storm * 2);
            Vector4 w = Shader.GetGlobalVector("_BeetWind");
            var wind = new Vector3(w.x, 0, w.y) * Mathf.Max(w.z, .3f) * (1 + storm * 3);

            // motes and pollen: in the sun only
            int n = Count(ref aMotes, (meadow ? 26 : 12) * q * day * calm * (cave ? 0 : 1), dt);
            for (int i = 0; i < n; i++)
            {
                Color c = meadow && Random.value < .5f ? new Color(1, .86f, .35f, .5f) : new Color(1, .95f, .8f, .35f);
                Emit(motes, Around(1.5f, 13, .3f, 3.5f), wind * .25f + Random.insideUnitSphere * .1f, c, Random.Range(.015f, .04f), Random.Range(5, 8f));
            }
            // in the Underroot: glowing spores rise everywhere; outside, from the glow shrooms at night
            float sp = cave ? 30 : Anchors.Near(Anchors.Shrooms, cp, 25, out _) ? 14 * night : 0;
            n = Count(ref aSpores, sp * q, dt);
            for (int i = 0; i < n; i++)
            {
                Vector3 p = cave ? cp + Random.insideUnitSphere * 12 : Around(1, 16, 0, 2.5f);
                Emit(spores, p, Vector3.up * Random.Range(.05f, .25f), Random.value < .5f ? new Color(.3f, 1, .85f, .7f) : new Color(.75f, .5f, 1, .7f),
                     Random.Range(.03f, .07f), Random.Range(5, 9f));
            }
            // fireflies over the grass, will-o'-wisps over the bog
            float ff = (meadow || bog ? 30 : 6) * q * Mathf.Clamp01(night * 1.6f - .5f) * calm * (cave ? 0 : 1);
            n = Count(ref aFlies, ff, dt);
            for (int i = 0; i < n; i++)
                Emit(flies, Around(2, 20, .25f, 2.6f, .7f), Random.insideUnitSphere * .25f,
                     Random.value < .8f ? new Color(.85f, 1, .35f, .9f) : new Color(1, .82f, .3f, .9f), Random.Range(.09f, .16f), Random.Range(6, 11f));
            n = Count(ref aWisps, bog ? 1.2f * q * night : 0, dt);
            for (int i = 0; i < n; i++)
                Emit(wisps, Around(8, 30, .4f, 1.6f, .8f), Random.insideUnitSphere * .3f, new Color(.45f, .8f, 1, .7f), Random.Range(.35f, .55f), Random.Range(7, 11f));
            // shooting stars, now and then on a clear night
            if (night > .8f && storm < .1f && !cave && (starT -= dt) < 0)
            {
                starT = Random.Range(5, 16f) / Mathf.Max(q, .5f);
                float a = Random.Range(-1, 1f) + Mathf.Atan2(fwd.z, fwd.x);
                var p = cp + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * 260 + Vector3.up * Random.Range(110, 190);
                var d = Quaternion.Euler(0, Random.Range(0, 360f), 0) * Vector3.forward;
                d.y = -Random.Range(.15f, .45f);
                Emit(stars, p, d.normalized * Random.Range(140, 200), new Color(.85f, .9f, 1, .9f), Random.Range(.7f, 1.1f), Random.Range(.4f, .7f));
            }
            // leaves: falling in the Orchard and the Woods, torn off and blown everywhere in a storm
            float lf = ((orchard || woods ? 7 : 0) + (meadow || orchard || woods ? 16 : 6) * storm) * q * (cave ? 0 : 1);
            n = Count(ref aLeaves, lf, dt);
            for (int i = 0; i < n; i++)
            {
                bool pink = orchard && Anchors.Near(Anchors.Blossom, cp, 30, out _) && Random.value < .5f;
                Color c = pink ? new Color(1, .72f, .82f) : Color.Lerp(new Color(.45f, .65f, .15f), new Color(.95f, .6f, .15f), Random.value);
                var p = Around(1, 18, 3, 8, .7f) - wind * Random.Range(0, 2f);
                Emit(leaves, p, wind * Random.Range(.6f, 1.2f) + Vector3.down * .4f, c, Random.Range(.07f, .12f), Random.Range(5, 9f));
            }
            // snow in the Peaks, thicker and sideways in a storm
            n = Count(ref aSnow, peaks && !cave ? (25 + 160 * storm) * q * open : 0, dt); // on top of Env's steady snowfall
            for (int i = 0; i < n; i++)
            {
                var p = cp + new Vector3(Random.Range(-16f, 16f), Random.Range(4, 10f), Random.Range(-16f, 16f)) + fwd * 6 - wind * .8f;
                Emit(snow, p, wind * Random.Range(.6f, 1.1f) + Vector3.down * Random.Range(1, 1.6f), new Color(1, 1, 1, .85f), Random.Range(.03f, .07f), 7);
            }
            // dust blowing along the ground on the ridge and in the canyon
            n = Count(ref aDust, dusty && !cave ? (2 + 6 * storm) * q * open : 0, dt);
            for (int i = 0; i < n; i++)
                Emit(dust, Around(4, 24, .1f, .8f, .8f), wind * Random.Range(1.5f, 3) + Vector3.up * .2f,
                     zone == 7 ? new Color(.8f, .5f, .35f, .14f) : new Color(.8f, .72f, .6f, .12f), Random.Range(.8f, 1.6f), Random.Range(2.5f, 4));
            // embers from the fires
            if (Anchors.Near(Anchors.Fires, cp, 40, out var fire))
            {
                n = Count(ref aEmbers, 7 * q, dt);
                for (int i = 0; i < n; i++)
                    Emit(embers, fire + Random.insideUnitSphere * .35f, Vector3.up * Random.Range(.6f, 1.4f) + wind * .3f,
                         Color.Lerp(new Color(1, .45f, .1f), new Color(1, .8f, .35f), Random.value), Random.Range(.025f, .05f), Random.Range(1.2f, 2.6f));
            }
            // sparks round the substation, coils and pylons; crackling over Volt Island; more of both in a storm
            if ((sparkT -= dt) < 0)
            {
                sparkT = Random.Range(.5f, 2.2f) / ((1 + storm * 2) * Mathf.Max(q, .3f));
                if (Anchors.Any(Anchors.Volts, cp, 38, out var v))
                {
                    var a = v + Random.insideUnitSphere * .8f;
                    Fx.Sparks(a, new Color(.55f, .85f, 1), 6, 2.5f);
                    if (Random.value < .5f) Arcs.Bolt(a, a + Random.insideUnitSphere * 1.4f, ZapChain.Blue, .1f, .03f);
                    if ((a - cp).sqrMagnitude < 18 * 18) Sfx.Play("zap", .12f, a, Random.Range(1.3f, 1.8f));
                }
            }
            if (volt && !cave && (voltT -= dt) < 0)
            {
                voltT = Random.Range(.8f, 2.6f) / ((1 + storm * 2) * Mathf.Max(q, .3f));
                var a = Around(4, 20, 0, .1f);
                Arcs.Bolt(a, a + Vector3.up * Random.Range(.6f, 1.8f) + Random.insideUnitSphere * .5f, ZapChain.Hot, .12f, .035f);
                Fx.Zap(a, ZapChain.Blue);
            }
            // spray where the fountains pour
            if ((fountT -= dt) < 0)
            {
                fountT = .22f;
                if (Anchors.Near(Anchors.Spouts, cp, 22, out var s))
                {
                    Fx.Drip(s + Random.insideUnitSphere * .1f, new Color(.8f, .9f, 1));
                    if (Random.value < .3f) Fx.Ripple(s, .5f);
                }
            }
            // rain: splashes and rings all round the player
            n = Count(ref aRain, !cave && !roof && !menu ? Mathf.Clamp01(storm * 1.6f - .3f) * 110 * q : 0, dt);
            for (int i = 0; i < n; i++)
            {
                var p = cp + new Vector3(Random.Range(-11f, 11f), 0, Random.Range(-11f, 11f)) + fwd * 5;
                float h = WorldData.I.Height(p.x, p.z);
                bool water = h < Fx.Water - .05f;
                p.y = water ? Fx.Water : h;
                Fx.RainHit(p, water);
            }
        }
    }
}
