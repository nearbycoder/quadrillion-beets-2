using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Beets
{
    /// <summary>
    /// The camera's grade on top of the Farm profile: per-area colour (Env), time of day exposure (DayNight),
    /// lightning flashes (Weather), and depth of field for cutscenes.
    /// </summary>
    public class Post : MonoBehaviour
    {
        static Post I;
        Volume grade, focus;
        ColorAdjustments adj;
        LiftGammaGain lgg;
        WhiteBalance wb;
        DepthOfField dof;
        Vignette vig;
        Bloom bloom;
        ShadowsMidtonesHighlights smh;
        ColorCurves curves;
        float focusOn, focusWant, focusAt = 10, flash, aperture = 2.8f, air;
        static readonly int AirId = Shader.PropertyToID("_BeetAir");
        /// <summary>0..1: how high the camera is over the land (fly-overs, the balloon, cutscene sweeps), for the aerial look.</summary>
        public static float Air => I ? I.air : 0;

        /// <summary>Cutscenes: blur what is nearer or further than <paramref name="focus"/> metres. Eases in and out.</summary>
        public static void DepthOfField(bool on, float focus = 10, float aperture = 2.8f)
        {
            if (!Make()) return;
            I.focusWant = on ? 1 : 0;
            I.focusAt = Mathf.Max(.1f, focus);
            I.aperture = aperture;
        }
        /// <summary>A white-blue pop of exposure, for lightning.</summary>
        public static void Flash(float k)
        {
            if (Make()) I.flash = Mathf.Max(I.flash, k);
        }
        public static float Flashing => I ? I.flash : 0;

        // Set by Env every frame.
        public static float Exposure, Saturation = 14, Contrast = 10, Temperature, Tint, Vignetting = .22f, Glow = .55f;
        public static Color Filter = Color.white;
        /// <summary>0..1, how much of the daylight look (warm sun, cool shade, deeper greens) to use: 0 at night and in the cave.</summary>
        public static float Daylight => Mathf.Clamp01(1 - DayNight.Night * 1.5f) * (1 - Shader.GetGlobalFloat("_BeetCave"));
        public static Vector4 Lift = new Vector4(1, 1, 1, 0), Gamma = new Vector4(1, 1, 1, 0), Gain = new Vector4(1, 1, 1, 0);

        public static void Ensure() => Make();
        static bool Make()
        {
            if (I) return true;
            if (!Application.isPlaying) return false;
            if (I = FindFirstObjectByType<Post>()) return true; // the scene's, before its Awake has run
            I = new GameObject("Grade").AddComponent<Post>();
            return true;
        }
        void Awake()
        {
            I = this;
            grade = Vol("Grade volume", 10);
            var p = grade.profile;
            adj = p.Add<ColorAdjustments>();
            lgg = p.Add<LiftGammaGain>();
            wb = p.Add<WhiteBalance>();
            vig = p.Add<Vignette>();
            bloom = p.Add<Bloom>();
            // the daylight look: sunlit highlights, cool sky-lit shadows, and the acid lime of grass in full sun pulled
            // towards a deeper, sunnier green. All of it is baked into the grading LUT, so it costs nothing per pixel.
            smh = p.Add<ShadowsMidtonesHighlights>();
            curves = p.Add<ColorCurves>();
            curves.hueVsSat.Override(new TextureCurve(new[] { new Keyframe(.12f, .5f), new Keyframe(.2f, .44f), new Keyframe(.26f, .45f), new Keyframe(.36f, .5f) }, .5f, true, new Vector2(0, 1)));
            curves.hueVsHue.Override(new TextureCurve(new[] { new Keyframe(.12f, .5f), new Keyframe(.21f, .52f), new Keyframe(.3f, .5f) }, .5f, true, new Vector2(0, 1)));
            vig.smoothness.Override(.45f);
            vig.rounded.Override(false);
            focus = Vol("Focus volume", 20);
            focus.weight = 0;
            dof = focus.profile.Add<DepthOfField>();
            // Gaussian is cheap enough for phones and the web; bokeh looks better where it can be afforded.
            bool cheap = Application.isMobilePlatform || Application.platform == RuntimePlatform.WebGLPlayer;
            dof.mode.Override(cheap ? DepthOfFieldMode.Gaussian : DepthOfFieldMode.Bokeh);
            dof.highQualitySampling.Override(!cheap);
        }
        Volume Vol(string n, int prio)
        {
            var g = new GameObject(n);
            g.transform.SetParent(transform, false);
            var v = g.AddComponent<Volume>();
            v.isGlobal = true;
            v.priority = prio;
            return v;
        }
        void Update()
        {
            if (!Make()) return;
            float dt = Time.unscaledDeltaTime;
            flash = Mathf.MoveTowards(flash, 0, dt * 3.5f);
            // lane S: high over the land the whole island is in view, not one area, so the area's grade (the Bog's green
            // murk, the Canyon's heat) fades out, and the air is clear: a polariser's crisper contrast and richer colour
            var cam = Camera.main;
            float up = cam && WorldData.I != null ? cam.transform.position.y - Mathf.Max(WorldData.I.Height(cam.transform.position), 0) : 0;
            air = Mathf.MoveTowards(air, Mathf.SmoothStep(0, 1, (up - 12) / 40), dt * 2);
            float night = DayNight.Night, storm = Weather.Storm, ka = air * (Env.Plain ? 0 : 1);
            Shader.SetGlobalFloat(AirId, ka * Daylight);
            adj.postExposure.Override(Exposure + flash * 1.6f);
            adj.saturation.Override(Mathf.Lerp(Saturation, 18 - storm * 18 - night * 18, ka) - flash * 30);
            // dawn: cool and rose, a clean first light with deep blue shadows (lane N's pearly version read as milky: lane S
            // took the lift and the softness out); dusk stays saturated and warm. Added on top of the area's grade from Env.
            float dawn = DayNight.Dawn * (1 - storm) * (1 - Shader.GetGlobalFloat("_BeetCave")) * (Env.Plain ? 0 : 1);
            adj.contrast.Override(Mathf.Lerp(Contrast, 19 + night * 6, ka) + 3 * dawn);
            adj.colorFilter.Override(Color.Lerp(Filter, Color.white, ka));
            lgg.lift.Override(Vector4.Lerp(Lift, Vector4.zero, ka) + new Vector4(-.012f, -.004f, .016f, -.004f) * dawn);
            lgg.gamma.Override(Vector4.Lerp(Gamma, new Vector4(1, 1, 1, 0), ka));
            lgg.gain.Override(Vector4.Lerp(Gain, new Vector4(1, 1, 1, 0), ka));
            wb.temperature.Override(Mathf.Lerp(Temperature, -night * 6, ka) - flash * 25);
            wb.tint.Override(Mathf.Lerp(Tint, 0, ka));
            vig.intensity.Override(Vignetting);
            bloom.intensity.Override(Glow + .12f * dawn);
            float day = Daylight * (1 - flash) * (Env.Plain ? 0 : 1);
            smh.shadows.Override(new Vector4(1 - .04f * day - .06f * dawn, 1 + .01f * dawn, 1 + .08f * day + .12f * dawn, -.02f * day));
            smh.highlights.Override(new Vector4(1 + .06f * day + .07f * dawn, 1 + .025f * day + .035f * dawn, 1 - .06f * day - .04f * dawn, .02f * day + .02f * dawn));
            curves.active = day > .01f;
            focusOn = Mathf.MoveTowards(focusOn, focusWant, dt * 2);
            focus.weight = focusOn;
            focus.enabled = focusOn > 0;
            if (focusOn > 0)
            {
                dof.focusDistance.Override(focusAt);
                dof.aperture.Override(aperture);
                dof.focalLength.Override(70);
                dof.gaussianStart.Override(focusAt * 1.3f);
                dof.gaussianEnd.Override(focusAt * 4);
                dof.gaussianMaxRadius.Override(1.2f);
            }
        }
    }
}
