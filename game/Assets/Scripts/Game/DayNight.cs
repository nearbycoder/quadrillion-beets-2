using System;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A 24-minute day. Moves the sun and the moon and works out what the fair-weather sky looks like at this hour;
    /// Env adds the weather, the area and the cave on top and applies it. Lamps come on at dusk.
    /// </summary>
    public class DayNight : MonoBehaviour
    {
        /// <summary>0..24. The day runs from 6 to 20; nights pass three times as fast so they don't drag.</summary>
        public static float Hour = 9.5f;
        public static int Day = 1;
        public static bool IsNight => Hour < 6 || Hour >= 20;
        /// <summary>The settings toggle: keep it a sunny late morning.</summary>
        public static bool LockDay;
        public static event Action Sunrise, Sunset;
        /// <summary>Directions towards the sun, the moon and whichever one is lighting the world.</summary>
        public static Vector3 SunDir, MoonDir;
        /// <summary>0 in the day, 1 in the dead of night; twilight in between.</summary>
        public static float Night;
        /// <summary>Real minutes for a whole day and night.</summary>
        public const float DayMinutes = 24;
        const float DayShare = 18f / 24; // 18 minutes of daylight, 6 of night

        public struct Look
        {
            public Color sun, fog, sky, side, ground, top, mid, hor, cloud, shade;
            public float power, fogK, exposure, glow, mist;
        }
        /// <summary>The sky right now, outdoors, before the weather.</summary>
        public static Look Now;
        /// <summary>0..1: how much of the dawn moment is in the air (first light, about 5.3 to 8 o'clock), for the grade.</summary>
        public static float Dawn => LockDay ? 0 : Mathf.SmoothStep(0, 1, Mathf.Clamp01((Shown - 5.1f) / 1.1f)) * Mathf.SmoothStep(0, 1, Mathf.Clamp01((8.1f - Shown) / 1.5f));
        /// <summary>Lane P4: the hour the sky is drawn at. The clock's own (Hour), unless a scene is showing another (Show).</summary>
        public static float Shown { get; private set; } = 9.5f;
        /// <summary>The sky on screen is a night one (lights that glow at night go by this, not the clock).</summary>
        public static bool LooksNight => Shown < 6 || Shown >= 20;
        static bool showing;
        static float showFrom, showTo, showT, showSec;
        /// <summary>Lane P4: a scene shows the sky at another hour without moving the clock: the ending's fireworks at dusk,
        /// whatever hour the player finishes (in daylight the shells were faint). The look eases over sec seconds of game
        /// time from the hour on screen, or from `from` straight away (behind a cut), to `hour`, the short way round the
        /// clock. Show(-1) gives the player's own hour back at once, for a moment the screen is black; the clock ran on
        /// underneath all along, so nothing about the day (sunrise, golden beets, saves) is changed.</summary>
        public static void Show(float hour, float sec = 0, float from = -1)
        {
            if (hour < 0)
            {
                if (showing) jumped = true;
                showing = false;
                return;
            }
            if (from >= 0) jumped = true;
            showFrom = from >= 0 ? from : Shown;
            showTo = hour;
            showT = 0;
            showSec = Mathf.Max(sec, .001f);
            showing = true;
        }

        // The day's palette: a few keys, blended. The dawn, morning, dusk and night keys are the first game's film moods.
        static readonly (float h, Look k)[] keys = {
            (0, Night_()),
            (4.6f, Night_()),
            // Dawn is its own moment, not dusk run backwards (lane N): a blue hour with a rose band low in the east, then
            // first light: a clear cool sky, pale gold sun, pearly white mist and blue shadows. Dusk keeps the warm
            // orange sun, magenta clouds and violet shade. Lane S: deeper and clearer than lane N's first pass, which read
            // milky (pale fog, thick mist, bright fill): the mist keeps to the hollows and the shade stays blue but dark.
            (5.6f, new Look { sun = new Color(.82f, .56f, .62f), power = .45f, fog = new Color(.3f, .36f, .56f), fogK = .0029f,
                              sky = new Color(.3f, .36f, .6f), side = new Color(.32f, .32f, .46f), ground = new Color(.16f, .15f, .2f),
                              top = new Color(.04f, .09f, .3f), mid = new Color(.28f, .33f, .6f), hor = new Color(1.05f, .62f, .52f),
                              cloud = new Color(.66f, .56f, .74f), shade = new Color(.2f, .25f, .46f), exposure = .34f, glow = .4f, mist = .42f }),
            (6.6f, new Look { sun = new Color(1, .77f, .54f), power = 1.8f, fog = new Color(.55f, .6f, .8f), fogK = .0025f,
                              sky = new Color(.4f, .46f, .72f), side = new Color(.46f, .44f, .56f), ground = new Color(.24f, .21f, .25f),
                              top = new Color(.09f, .25f, .66f), mid = new Color(.45f, .53f, .84f), hor = new Color(1.3f, .8f, .62f),
                              cloud = new Color(1.25f, .94f, .9f), shade = new Color(.36f, .42f, .74f), exposure = .24f, glow = 0, mist = .3f }),
            (8.3f, new Look { sun = new Color(1, .82f, .6f), power = 1.75f, fog = new Color(.68f, .77f, .9f), fogK = .0028f,
                              sky = new Color(.52f, .6f, .8f), side = new Color(.62f, .58f, .54f), ground = new Color(.4f, .34f, .28f),
                              top = new Color(.08f, .34f, .80f), mid = new Color(.36f, .66f, .94f), hor = new Color(1.0f, .9f, .78f),
                              cloud = new Color(1.18f, 1.06f, .96f), shade = new Color(.72f, .7f, .82f), exposure = .1f, mist = .24f }),
            (12, Noon()),
            (16, Noon()),
            (18.3f, new Look { sun = new Color(1, .72f, .42f), power = 1.85f, fog = new Color(.86f, .74f, .66f), fogK = .0025f,
                               sky = new Color(.54f, .52f, .7f), side = new Color(.64f, .52f, .46f), ground = new Color(.4f, .3f, .24f),
                               top = new Color(.1f, .26f, .66f), mid = new Color(.5f, .58f, .86f), hor = new Color(1.25f, .84f, .55f),
                               cloud = new Color(1.25f, .92f, .72f), shade = new Color(.7f, .56f, .66f), exposure = .2f, mist = .1f }),
            (19.6f, new Look { sun = new Color(1, .46f, .26f), power = 1.6f, fog = new Color(.66f, .48f, .52f), fogK = .0030f,
                               sky = new Color(.32f, .34f, .56f), side = new Color(.46f, .36f, .42f), ground = new Color(.24f, .16f, .18f),
                               top = new Color(.06f, .09f, .32f), mid = new Color(.42f, .3f, .52f), hor = new Color(1.3f, .58f, .36f),
                               cloud = new Color(1.1f, .56f, .48f), shade = new Color(.34f, .22f, .4f), exposure = .3f, glow = .1f, mist = .2f }),
            (20.6f, new Look { sun = new Color(.6f, .6f, .95f), power = .4f, fog = new Color(.22f, .2f, .36f), fogK = .0034f,
                               sky = new Color(.24f, .25f, .46f), side = new Color(.22f, .2f, .34f), ground = new Color(.12f, .1f, .16f),
                               top = new Color(.03f, .03f, .14f), mid = new Color(.16f, .1f, .36f), hor = new Color(.6f, .28f, .46f),
                               cloud = new Color(.42f, .26f, .5f), shade = new Color(.14f, .09f, .26f), exposure = .3f, glow = .6f, mist = .35f }),
            (21.6f, Night_()),
            (24, Night_()),
        };
        static Look Noon() => new Look { sun = new Color(1, .95f, .84f), power = 1.65f, fog = new Color(.58f, .77f, .96f), fogK = .0026f,
                                         sky = new Color(.56f, .68f, .86f), side = new Color(.60f, .62f, .62f), ground = new Color(.42f, .38f, .30f),
                                         top = new Color(.04f, .29f, .80f), mid = new Color(.20f, .58f, .95f), hor = new Color(.80f, .91f, 1),
                                         cloud = new Color(1.1f, 1.1f, 1.1f), shade = new Color(.60f, .74f, .93f), exposure = 0 };
        static Look Night_() => new Look { sun = new Color(.62f, .72f, 1), power = .55f, fog = new Color(.08f, .09f, .19f), fogK = .0032f,
                                           sky = new Color(.19f, .21f, .38f), side = new Color(.14f, .14f, .27f), ground = new Color(.08f, .07f, .13f),
                                           top = new Color(.01f, .015f, .07f), mid = new Color(.05f, .05f, .2f), hor = new Color(.2f, .14f, .36f),
                                           cloud = new Color(.16f, .17f, .3f), shade = new Color(.05f, .05f, .13f), exposure = .4f, glow = .6f, mist = .4f };

        static readonly List<(Light l, float power)> lamps = new List<(Light, float)>();
        static float lampsOn;
        /// <summary>Lamp posts, lanterns and windows register here, or are found by name at the start.</summary>
        public static void Lamp(Light l)
        {
            if (l && lamps.FindIndex(x => x.l == l) < 0) lamps.Add((l, l.intensity));
        }
        /// <summary>Tests and cutscenes: jump to a time of day.</summary>
        public static void Set(float hour)
        {
            Hour = Mathf.Repeat(hour, 24);
            jumped = true;
        }
        static bool jumped;

        void OnDestroy() => lamps.Clear();
        void Awake()
        {
            Hour = PlayerPrefs.GetFloat("hour", 9.5f);
            Day = PlayerPrefs.GetInt("day", 1);
            LockDay = PlayerPrefs.GetInt("daylock", 0) == 1;
            Shown = Hour;
            showing = false;
            jumped = true;
        }
        void Start()
        {
            // Anything lit inside a lamp, lantern or window is a lamp; the cave's crystals and mushrooms are not.
            foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
            {
                if (l.type == LightType.Directional) continue;
                for (var t = l.transform; t; t = t.parent)
                {
                    string n = t.name.ToLowerInvariant();
                    if (n.Contains("lamp") || n.Contains("lantern") || n.Contains("window") || n.Contains("streetlight") || n.Contains("torch"))
                    {
                        Lamp(l);
                        break;
                    }
                }
            }        }
        void OnApplicationPause(bool p)
        {
            if (p) Store();
        }
        void OnApplicationQuit() => Store();
        static void Store()
        {
            if (Game.NoSave) return;
            PlayerPrefs.SetFloat("hour", Hour);
            PlayerPrefs.SetInt("day", Day);
        }

        void Update()
        {
            var G = Game.I;
            float dt = G && (G.InMenu || G.Paused) ? 0 : Time.deltaTime;
            if (LockDay) Hour = Mathf.MoveTowards(Hour, 11, dt * 2);
            else
            {
                bool day = Hour >= 6 && Hour < 20;
                float per = DayMinutes * 60 * (day ? DayShare / 14 : (1 - DayShare) / 10); // seconds per game hour
                float was = Hour;
                Hour += dt / per;
                if (was < 6 && Hour >= 6) Sunrise?.Invoke();
                if (was < 20 && Hour >= 20) Sunset?.Invoke();
                if (Hour >= 24)
                {
                    Hour -= 24;
                    Day++;
                }
            }
            float h = Hour;
            if (showing)
            {
                showT = Mathf.Min(1, showT + Time.deltaTime / showSec);
                float d = Mathf.Repeat(showTo - showFrom + 12, 24) - 12;
                h = Mathf.Repeat(showFrom + d * Mathf.SmoothStep(0, 1, showT), 24);
            }
            Shown = h;
            Now = Sample(h);
            // The sun rises in the east and sets in the west, high in the south at noon; the moon follows at night.
            float t = (h - 6) / 14;
            float el = Mathf.Sin(t * Mathf.PI) * 62;
            float yaw = -90 + 180 * t - 25;
            SunDir = -(Quaternion.Euler(el, yaw, 0) * Vector3.forward);
            float tm = Mathf.Repeat(h - 19.5f, 24) / 11;
            MoonDir = -(Quaternion.Euler(Mathf.Sin(Mathf.Clamp01(tm) * Mathf.PI) * 48 - 4, -60 + 150 * tm, 0) * Vector3.forward);
            Night = 1 - Mathf.Clamp01((SunDir.y + .08f) / .22f);
            Sfx.Night = Night > .5f;
            float want = Night > .35f ? 1 : 0;
            lampsOn = jumped ? want : Mathf.MoveTowards(lampsOn, want, Time.deltaTime * .5f);
            foreach (var (l, p) in lamps)
                if (l)
                {
                    l.intensity = p * lampsOn * (Env.Plain ? 1 : 1.5f); // warm pools of light to walk between
                    l.enabled = lampsOn > 0;
                }
            jumped = false;
        }
        /// <summary>The direction the key light comes from: the sun by day, the moon by night, never quite flat.</summary>
        public static Vector3 KeyDir(out float fade)
        {
            bool sun = SunDir.y > -.02f;
            var d = sun ? SunDir : MoonDir;
            // the light fades to nothing as the sun touches the horizon, then comes back as moonlight
            fade = sun ? Mathf.Clamp01((SunDir.y + .02f) / .09f) : Mathf.Clamp01((-SunDir.y - .02f) / .1f) * Mathf.Clamp01(MoonDir.y / .12f);
            if (d.y < .1f) d = new Vector3(d.x, .1f, d.z).normalized;
            return d;
        }
        static Look Sample(float h)
        {
            int i = 0;
            while (i < keys.Length - 2 && keys[i + 1].h <= h) i++;
            var (h0, a) = keys[i];
            var (h1, b) = keys[i + 1];
            float k = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(h0, h1, h));
            return Mix(a, b, k);
        }
        public static Look Mix(Look a, Look b, float k)
        {
            Color C(Color x, Color y) => Color.LerpUnclamped(x, y, k);
            float F(float x, float y) => x + (y - x) * k;
            return new Look { sun = C(a.sun, b.sun), fog = C(a.fog, b.fog), sky = C(a.sky, b.sky), side = C(a.side, b.side),
                              ground = C(a.ground, b.ground), top = C(a.top, b.top), mid = C(a.mid, b.mid), hor = C(a.hor, b.hor),
                              cloud = C(a.cloud, b.cloud), shade = C(a.shade, b.shade), power = F(a.power, b.power), fogK = F(a.fogK, b.fogK),
                              exposure = F(a.exposure, b.exposure), glow = F(a.glow, b.glow), mist = F(a.mist, b.mist) };
        }
    }
}
