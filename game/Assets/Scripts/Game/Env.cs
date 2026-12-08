using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Puts the sky together: the time of day (DayNight), the weather (Weather), the area's own grade and the cave,
    /// and hands the result to the sun, the fog, the ambient light, the sky, the shaders and the camera grade (Post).
    /// Also the ambient touches: light shafts and falling leaves in the Orchard, snow in the Peaks, fireflies at night.
    /// </summary>
    public class Env : MonoBehaviour
    {
        public Light sun;
        public Texture2D noise;
        public float sunPower = 1.5f;
        /// <summary>Hard shadows on Low graphics.</summary>
        public static bool SoftShadows = true;
        /// <summary>Where snow lies: x snow line, y amount, z/w the Peaks' sector in degrees (design/world.md), w2 its inner radius.</summary>
        public static Vector4 Snow = new Vector4(23, 1, 128, 224);
        public static float SnowR = 170;
        float k;
        string music = "", next = "";
        float nextT;
        Material sky;
        static readonly int adK = Shader.PropertyToID("_ADf2"), adX = Shader.PropertyToID("_ADf3");
        static readonly Color fogCave = new Color(.29f, .19f, .46f); // lane AD: a brighter violet haze (was .17 .12 .29)

        /// <summary>How each area is graded. Index is the zone id from design/world.md; the last is Beetsburg and the wilds.</summary>
        struct Grade
        {
            public float exposure, sat, contrast, temp, tint, mist;
            public Color filter, lift, gain;
        }
        static Grade G_(float exp = 0, float sat = 0, float con = 0, float temp = 0, float tint = 0, float mist = 0, Color? filter = null,
                        Color? lift = null, Color? gain = null) =>
            new Grade { exposure = exp, sat = sat, contrast = con, temp = temp, tint = tint, mist = mist, filter = filter ?? Color.white,
                        lift = lift ?? Color.clear, gain = gain ?? Color.clear };
        static readonly Grade[] grades = {
            G_(temp: 6, sat: 4),                                                                              // 0 Allotments: warm and homely
            G_(exp: .05f, sat: 8, temp: 9, gain: new Color(.04f, .02f, -.03f)),                               // 1 Prairie: golden
            G_(sat: 10, temp: 4, tint: -4, gain: new Color(.02f, .04f, -.02f)),                               // 2 Orchard: lush
            G_(exp: -.05f, sat: -10, con: 6, tint: -8, mist: 1, filter: new Color(.92f, 1, .86f), lift: new Color(0, .02f, -.01f)), // 3 Bog: murky
            G_(con: 6, temp: -5, sat: 2),                                                                     // 4 Ridge: crisp
            G_(exp: .1f, sat: 6, temp: 3, gain: new Color(0, .02f, .03f)),                                    // 5 Beach: bright
            G_(exp: -.08f, sat: -4, temp: -12, con: 6, lift: new Color(-.01f, 0, .03f)),                       // 6 Peaks: cold
            G_(sat: 6, temp: 14, con: 8, gain: new Color(.05f, .01f, -.03f)),                                 // 7 Canyon: hot
            G_(exp: .2f, sat: 12, tint: 6, lift: new Color(.02f, -.01f, .04f)),                              // 8 Underroot (lane AD: brighter, more colour)
            G_(sat: 12, temp: -6, tint: 6, con: 8, lift: new Color(.0f, .01f, .04f)),                         // 9 Volt Island: electric
            G_(sat: 8, temp: -2, gain: new Color(-.01f, .03f, .03f)),                                         // 10 Cove: teal
            G_(exp: -.05f, sat: -4, temp: -10, con: 6),                                                         // 11 Summit
            G_(exp: -.05f, sat: 4, temp: -3, tint: -5, mist: .5f, gain: new Color(-.02f, .02f, 0)),           // 12 Whispering Woods: deep and green
            G_(sat: 4, temp: 4),                                                                              // town
        };
        Grade now = G_();
        /// <summary>The colour the ground throws back up into the undersides of things, per area (same index as grades).</summary>
        static readonly Color[] grounds = {
            new Color(.36f, .40f, .16f), new Color(.52f, .46f, .18f), new Color(.24f, .42f, .12f), new Color(.20f, .26f, .12f),
            new Color(.34f, .38f, .26f), new Color(.70f, .58f, .38f), new Color(.62f, .68f, .78f), new Color(.66f, .34f, .18f),
            new Color(.30f, .22f, .34f), new Color(.30f, .36f, .40f), new Color(.40f, .50f, .40f), new Color(.66f, .70f, .80f),
            new Color(.20f, .34f, .12f), new Color(.46f, .40f, .28f),
        };
        Color ground = new Color(.36f, .40f, .16f);

        /// <summary>Started with -plain: the sequel's lighting extras off (cloud shadows, bounce, shafts, micro detail), to measure them.</summary>
        public static readonly bool Plain = System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-plain") >= 0;
        void OnEnable()
        {
            Shader.SetGlobalTexture("_BeetNoise", noise);
            Shader.SetGlobalVector("_BeetWind", new Vector4(.8f, .6f, 1, 0));
        }
        void Awake()
        {
            if (!GetComponent<DayNight>()) gameObject.AddComponent<DayNight>();
            if (!GetComponent<Weather>()) gameObject.AddComponent<Weather>();
            Post.Ensure();
        }
        /// <summary>A little daylight finds its way down through the roof of the cave.</summary>
        void Start()
        {
            var c = WorldData.Load().Meta.cave;
            for (int i = 0; i < 12; i++)
            {
                float a = i * 2.4f, r = c.r * (.1f + i * .055f);
                var b = Cine.Light(new Vector3(c.x + Mathf.Cos(a) * r, c.y + 16, c.z + 4 + Mathf.Sin(a) * r), 1.1f + i % 3 * .5f, 25,
                                   new Color(.72f, .9f, 1), .22f);
                b.transform.rotation = Quaternion.Euler(180 + Mathf.Sin(a) * 9, 0, 8 + Mathf.Cos(a) * 6);
            }
            // our own copy, so the time of day doesn't write into the material asset
            if (RenderSettings.skybox) RenderSettings.skybox = sky = new Material(RenderSettings.skybox);
            leaves = Drift("FX_Leaf", 60, 5, new Color(.95f, .55f, .2f), new Color(.55f, .8f, .25f), .16f, .3f, -.6f, false);
            snow = Drift("FX_Puff", 400, 4, Color.white, new Color(.85f, .9f, 1), .05f, .12f, -1.2f, false);
            flies = Drift("FX_Bolt", 70, 4, new Color(1, .95f, .4f), new Color(.6f, 1, .4f), .07f, .14f, 0, true);
        }

        void LateUpdate()
        {
            var cam = Camera.main;
            if (!cam) return;
            var G = Game.I;
            bool cave = cam.transform.position.y < -15;
            k = Mathf.MoveTowards(k, cave ? 1 : 0, Time.deltaTime * 3);
            if (cave != k > .5f) k = cave ? 1 : 0;
            int zone = G ? G.Zone : -1;
            if (cave) zone = 8;
            Blend(Pick(zone), Time.deltaTime * .4f);
            ground = Color.Lerp(ground, grounds[zone >= 0 && zone < grounds.Length - 1 ? zone : grounds.Length - 1], Time.deltaTime * .4f);

            var L = DayNight.Now;
            float storm = Weather.Storm, flash = Weather.Flash, night = DayNight.Night, out_ = 1 - k;
            // the storm: a dim, grey, windy world
            var grey = new Color(.42f, .46f, .54f);
            L.sun = Color.Lerp(L.sun, grey, storm * .5f);
            L.power *= 1 - storm * .72f;
            L.fog = Color.Lerp(L.fog, grey * (1 - night * .75f), storm * .8f);
            L.fogK *= 1 + storm * .9f;
            L.sky = Color.Lerp(L.sky, grey * .9f * (1 - night * .6f), storm * .6f);
            L.side = Color.Lerp(L.side, grey * .8f * (1 - night * .6f), storm * .6f);
            L.ground *= 1 - storm * .3f;
            L.hor = Color.Lerp(L.hor, grey * 1.1f * (1 - night * .7f), storm * .8f);
            L.cloud = Color.Lerp(L.cloud, new Color(.55f, .58f, .65f) * (1 - night * .7f), storm);
            L.shade = Color.Lerp(L.shade, new Color(.22f, .24f, .3f) * (1 - night * .7f), storm);
            L.exposure += storm * .2f;

            var dir = DayNight.KeyDir(out float fade);
            sun.transform.rotation = Quaternion.LookRotation(-dir);
            sun.color = L.sun;
            sun.intensity = (L.power * fade + flash * 1.5f) * out_ * sunPower / 1.5f;
            sun.shadows = k > .9f || sun.intensity < .02f ? LightShadows.None : SoftShadows ? LightShadows.Soft : LightShadows.Hard;
            sun.shadowStrength = Mathf.Lerp(.86f, .6f, Mathf.Max(storm, night));
            float ca = 1 + Shader.GetGlobalFloat(adK) * k; // lane AD: test knob, 0 in the game
            RenderSettings.fogColor = Color.Lerp(L.fog, fogCave * ca, k);
            RenderSettings.fogDensity = Mathf.Lerp(L.fogK, .0125f, k);
            Color amb(Color c) => c * (1 + flash * .8f);
            // lane AD: the cave's light brighter and more colourful (was .66 .58 .95 / .46 .40 .66 / .34 .24 .34): violet from above,
            // rose round the sides, and teal-lilac bounced up from the glowing crop and moss
            RenderSettings.ambientSkyColor = Color.Lerp(amb(L.sky), new Color(.89f, .74f, 1.26f) * ca, k);
            RenderSettings.ambientEquatorColor = Color.Lerp(amb(L.side), new Color(.72f, .53f, .89f) * ca, k);
            RenderSettings.ambientGroundColor = Color.Lerp(L.ground, new Color(.41f, .41f, .53f) * ca, k);
            if (sky)
            {
                sky.SetColor("_Top", L.top);
                sky.SetColor("_Mid", L.mid);
                sky.SetColor("_Hor", L.hor);
                sky.SetColor("_Cloud", L.cloud);
                sky.SetColor("_Shade", L.shade);
            }

            Shader.SetGlobalFloat("_BeetCave", k);
            Shader.SetGlobalVector("_BeetSkyTop", (Vector4)Color.Lerp(L.top, L.mid, .5f));
            Shader.SetGlobalVector("_BeetSkyHor", (Vector4)L.hor);
            Shader.SetGlobalVector("_BeetAtmo", new Vector4(night * out_, storm * out_, flash * out_, Mathf.Max(L.glow * out_, k * .5f)));
            float mist = (L.mist * .010f + now.mist * .02f + storm * .006f) * out_;
            Shader.SetGlobalVector("_BeetHFog", new Vector4(mist, .11f, 2, 1 - night));
            Shader.SetGlobalVector("_BeetSnow", Snow);
            Shader.SetGlobalFloat("_BeetSnowR", SnowR);
            Shader.SetGlobalVector("_BeetBogZone", new Vector4(95, 185, 58, 190)); // design/world.md
            Shader.SetGlobalVector("_BeetMoon", new Vector4(DayNight.MoonDir.x, DayNight.MoonDir.y, DayNight.MoonDir.z, Mathf.Repeat(DayNight.Day / 8f, 1)));
            // wind veers slowly through the day; clouds go with it
            float wa = Mathf.PerlinNoise(Time.time * .004f, 3.7f) * 4;
            var wd = new Vector2(Mathf.Cos(wa), Mathf.Sin(wa));
            Shader.SetGlobalVector("_BeetWind", new Vector4(wd.x, wd.y, Weather.Wind, .25f + storm * .5f));
            float cover = Mathf.Clamp01(Mathf.PerlinNoise(Time.time * .002f, 1.3f) * .55f + .05f);
            Shader.SetGlobalVector("_BeetCloud", new Vector4(cover, wd.x * .004f * Weather.Wind, wd.y * .004f * Weather.Wind, .7f));
            // sunlight bounced off the ground (a for cloud shadows: none in the cave, at night or under a storm's lid)
            Shader.SetGlobalFloat("_BeetPlain", Plain ? 1 : 0);
            var bounce = (Plain ? 0 : 1) * sun.color.linear * sun.intensity * Mathf.Clamp01(dir.y * 1.4f) * ground.linear;
            Shader.SetGlobalVector("_BeetBounce", new Vector4(bounce.r, bounce.g, bounce.b, .5f * fade * (1 - night) * (1 - storm * .8f) * out_ * (Plain ? 0 : 1)));
            // sun shafts: strongest with the sun low, gone at night, in a storm and underground
            SunShafts.Sun = DayNight.SunDir;
            SunShafts.Tint = L.sun.linear;
            SunShafts.Power = (.3f + .9f * (1 - Mathf.Clamp01(DayNight.SunDir.y * 2.2f))) * Mathf.Clamp01((DayNight.SunDir.y + .02f) / .08f) * (1 - storm) * out_ * (Plain ? 0 : 1);

            Post.Exposure = .35f + L.exposure * out_ + now.exposure + Shader.GetGlobalFloat(adX) * k;
            Post.Saturation = 10 + now.sat - storm * 18 - night * 18;
            Post.Contrast = 10 + now.contrast + night * 6;
            Post.Temperature = now.temp * (1 - night * .5f) - night * 6;
            Post.Tint = now.tint;
            Post.Filter = now.filter;
            Post.Lift = new Vector4(now.lift.r, now.lift.g, now.lift.b, 0);
            Post.Gain = new Vector4(1 + now.gain.r, 1 + now.gain.g, 1 + now.gain.b, 0);
            Post.Vignetting = .2f + storm * .1f + night * .08f;
            Post.Glow = .55f + night * .3f + k * .2f; // lamps, windows and glowing things bloom more in the dark

            Ambient(cam.transform, zone, night, storm);
            Music(cave);
        }
        static Grade Pick(int zone) => zone >= 0 && zone < grades.Length - 1 ? grades[zone] : grades[grades.Length - 1];
        void Blend(Grade to, float t)
        {
            float F(float a, float b) => Mathf.Lerp(a, b, t);
            Color C(Color a, Color b) => Color.Lerp(a, b, t);
            now = new Grade { exposure = F(now.exposure, to.exposure), sat = F(now.sat, to.sat), contrast = F(now.contrast, to.contrast),
                              temp = F(now.temp, to.temp), tint = F(now.tint, to.tint), mist = F(now.mist, to.mist),
                              filter = C(now.filter, to.filter), lift = C(now.lift, to.lift), gain = C(now.gain, to.gain) };
        }

        // ---- ambient touches --------------------------------------------------------------------
        ParticleSystem leaves, snow, flies;
        readonly List<Beam> shafts = new List<Beam>();
        ParticleSystem Drift(string mat, int max, float life, Color a, Color b, float s0, float s1, float fall, bool glow)
        {
            var m = Weather.Mat(mat);
            if (!m) return null;
            var go = new GameObject(mat + " drift");
            go.transform.SetParent(transform, false);
            var p = go.AddComponent<ParticleSystem>();
            p.Stop();
            var mm = p.main;
            mm.loop = true;
            mm.playOnAwake = false;
            mm.startLifetime = life;
            mm.startSpeed = 0;
            mm.startSize = new ParticleSystem.MinMaxCurve(s0, s1);
            mm.startColor = new ParticleSystem.MinMaxGradient(a, b);
            mm.startRotation = new ParticleSystem.MinMaxCurve(0, 6.28f);
            mm.simulationSpace = ParticleSystemSimulationSpace.World;
            mm.maxParticles = Settings.Phone || Game.Web || Settings.MobileGpu ? max / 2 : max;
            var sh = p.shape;
            sh.shapeType = ParticleSystemShapeType.Box;
            sh.scale = glow ? new Vector3(30, 2.5f, 30) : new Vector3(40, 1, 40);
            var v = p.velocityOverLifetime;
            v.enabled = true;
            v.space = ParticleSystemSimulationSpace.World;
            v.x = v.z = new ParticleSystem.MinMaxCurve(0, 0); // all three in the same mode, or Unity warns every frame
            v.y = new ParticleSystem.MinMaxCurve(fall * .7f, fall * 1.3f);
            var n = p.noise;
            n.enabled = true;
            n.strength = glow ? .5f : .9f;
            n.frequency = .35f;
            n.scrollSpeed = .2f;
            n.quality = ParticleSystemNoiseQuality.Low;
            var r = p.rotationOverLifetime;
            r.enabled = !glow;
            r.z = new ParticleSystem.MinMaxCurve(-2, 2);
            var c = p.colorOverLifetime;
            c.enabled = true;
            var gr = new Gradient();
            gr.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                       glow ? new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, .3f), new GradientAlphaKey(.2f, .6f), new GradientAlphaKey(1, .8f), new GradientAlphaKey(0, 1) }
                            : new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, .15f), new GradientAlphaKey(1, .8f), new GradientAlphaKey(0, 1) });
            c.color = gr;
            var e = p.emission;
            e.rateOverTime = 0;
            var rd = go.GetComponent<ParticleSystemRenderer>();
            rd.sharedMaterial = m;
            rd.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rd.receiveShadows = false;
            p.Play();
            return p;
        }
        static void Rate(ParticleSystem p, float r, Vector3 at)
        {
            if (!p) return;
            var e = p.emission;
            e.rateOverTime = r;
            p.transform.position = at;
        }
        void Ambient(Transform cam, int zone, float night, float storm)
        {
            var c = cam.position;
            bool menu = Game.I && Game.I.InMenu;
            float calm = 1 - storm;
            Rate(leaves, zone == 2 && !menu ? 9 * calm + 4 : 0, c + cam.forward * 10 + Vector3.up * 9);
            Rate(snow, (zone == 6 || zone == 11) && !menu ? 70 : 0, c + cam.forward * 8 + Vector3.up * 10);
            bool meadow = zone >= -1 && zone <= 3 || zone == 9;
            Rate(flies, meadow && !menu ? 14 * Mathf.Clamp01(night * 1.5f - .3f) * calm : 0, c + cam.forward * 8 + Vector3.up * .4f);
            // Orchard: soft columns of sunlight slanting down between the trees, placed around the player as they walk
            float want = zone == 2 && k < .5f ? Mathf.Clamp01(DayNight.SunDir.y * 3) * calm * .08f : 0;
            if (want > 0 && shafts.Count == 0)
                for (int i = 0; i < 9; i++)
                    shafts.Add(Cine.Light(c, 1, 34, new Color(1, .9f, .62f), 0));
            var W = WorldData.I;
            for (int i = 0; i < shafts.Count; i++)
            {
                var b = shafts[i];
                if (!b) continue;
                var p = b.transform.position;
                float d = new Vector2(p.x - c.x, p.z - c.z).magnitude;
                if (d > 46 || d < 1 || Vector3.Dot(p - c, cam.forward) < -20)
                {
                    float a = Random.Range(-1.1f, 1.1f) + Mathf.Atan2(cam.forward.z, cam.forward.x);
                    float r = Random.Range(14, 42);
                    float x = c.x + Mathf.Cos(a) * r, z = c.z + Mathf.Sin(a) * r;
                    p = new Vector3(x, W != null ? W.Height(x, z) - 1 : c.y - 2, z);
                    b.transform.position = p;
                    b.transform.localScale = new Vector3(Random.Range(.8f, 2.2f), 34, Random.Range(.8f, 2.2f));
                }
                b.transform.up = DayNight.SunDir.y > .05f ? DayNight.SunDir : Vector3.up;
                b.power = want * (.6f + .4f * Mathf.Sin(Time.time * .3f + i * 1.7f));
            }
        }

        /// <summary>Every part of the world has its own music. A short visit across a border does not change it.</summary>
        void Music(bool cave)
        {
            var g = Game.I;
            if (!g) return;
            string want = cave ? "underroot" : g.InMenu ? "title" : Sfx.Cue(g.Zone);
            if (want != next)
            {
                next = want;
                nextT = Time.unscaledTime + (cave || music == "underroot" || g.InMenu ? 0 : 2.5f);
            }
            if (next == music || Time.unscaledTime < nextT) return;
            music = next;
            Sfx.Music(music);
        }
    }
}
