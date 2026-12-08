using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace Beets
{
    public static class Settings
    {
        static int quality = 2;
        static float Get(string k, float d) => PlayerPrefs.GetFloat(k, d);
        public static void Load()
        {
            In.Sensitivity = Get("sens", 1);
            In.InvertY = Get("invert", 0) > 0;
            Player.Fov = Get("fov", 72);
            Sfx.Master = Get("vol", .8f);
            Sfx.MusicVol = Get("music", .5f);
            Voice.Vol = Get("voice", 1);
            Rate((int)Get("rate", 0));
            steady = Get("steady", 0) > 0;
            Quality((int)Get("quality", Suggest()));
            Size((int)Get("uisize", 1));
            loaded = true;
        }
        public static void Store()
        {
            if (Game.NoSave) return;
            PlayerPrefs.SetFloat("sens", In.Sensitivity);
            PlayerPrefs.SetFloat("invert", In.InvertY ? 1 : 0);
            PlayerPrefs.SetFloat("fov", Player.Fov);
            PlayerPrefs.SetFloat("vol", Sfx.Master);
            PlayerPrefs.SetFloat("music", Sfx.MusicVol);
            PlayerPrefs.SetFloat("voice", Voice.Vol);
            PlayerPrefs.SetFloat("quality", quality);
            PlayerPrefs.SetFloat("uisize", size);
            PlayerPrefs.SetFloat("rate", rate);
            PlayerPrefs.SetFloat("steady", steady ? 1 : 0);
            PlayerPrefs.SetInt("daylock", DayNight.LockDay ? 1 : 0);
            PlayerPrefs.Save();
        }
        /// <summary>The phone and tablet app, as opposed to a phone's browser.</summary>
        public static bool Phone => Application.isMobilePlatform && !Game.Web || Pretend == 1;
        static bool Web => Game.Web || Pretend == 2;
        /// <summary>Test harness only: take the phone's (1) or the browser's (2) paths on a computer, to measure them here.</summary>
        public static int Pretend;
        /// <summary>Test harness only: a render scale to use instead of the tier's (0 = the tier's).</summary>
        public static float ForceScale;
        public static int Level => quality;
        /// <summary>The first-run tier. Phones by memory (Pace.Suits), a phone's browser Low, the web and consoles at most
        /// Medium; computers by their graphics chip: integrated and small cards Low, mid cards and Apple's base chips Medium.</summary>
        static int Suggest()
        {
            if (Phone) return Pace.Suits;
            if (Application.isMobilePlatform) return 0;
            int d = Desktop();
            return Web || Game.Console ? Mathf.Min(1, d) : d;
        }
        static int Desktop()
        {
            string g = SystemInfo.graphicsDeviceName.ToLowerInvariant();
            int mem = SystemInfo.graphicsMemorySize;
            if (g.Contains("apple")) return g.Contains("pro") || g.Contains("max") || g.Contains("ultra") ? 2 : 1; // M1..M5: 8-10 GPU cores, Pro 14+
            if (g.Contains("llvmpipe") || g.Contains("swiftshader") || g.Contains("software") || g.Contains("microsoft basic")) return 0;
            if (Handheld) return 0; // lane V: Low holds 60 at 1280x800; Medium suits Steam's 40 Hz mode (the panel's own refresh, so vsync keeps it even)
            if (g.Contains("intel") && !g.Contains("arc")) return 0; // UHD, Iris
            if (mem > 0 && mem < 3000) return 0; // older cards, and integrated Radeons
            // lane V: cards from before about 2019 (GTX 9xx/10xx/16xx, RX 400/500, R9/R7) can have 8 GB but not High's speed
            return mem < 7000 || g.Contains("gtx") || g.Contains(" r9 ") || g.Contains(" r7 ") || Polaris(g) ? 1 : 2;
        }
        /// <summary>"rx 470".."rx 590" (not "rx 5700", "rx 6600"...).</summary>
        static bool Polaris(string g)
        {
            int i = g.IndexOf("rx ", System.StringComparison.Ordinal) + 3;
            return i >= 3 && i + 3 <= g.Length && (g[i] == '4' || g[i] == '5') && char.IsDigit(g[i + 1]) && char.IsDigit(g[i + 2])
                && (i + 3 == g.Length || !char.IsDigit(g[i + 3]));
        }
        static int handheld = -1, mobileGpu = -1;
        /// <summary>A mobile tile GPU running a desktop build through a compatibility layer (e.g. Windows build on Android
        /// via Droid Deck / Winlator / Wine + DXVK + Turnip / Vortek / Adreno / Mali / Xclipse / PowerVR).</summary>
        public static bool MobileGpu
        {
            get
            {
                if (mobileGpu < 0)
                {
                    if (Application.isMobilePlatform || Game.Web)
                        mobileGpu = 0;
                    else
                    {
                        string g = SystemInfo.graphicsDeviceName.ToLowerInvariant();
                        string v = SystemInfo.graphicsDeviceVendor.ToLowerInvariant();
                        bool hit = g.Contains("adreno") || g.Contains("turnip") || g.Contains("freedreno")
                            || g.Contains("mali") || g.Contains("immortalis") || g.Contains("xclipse")
                            || g.Contains("powervr") || g.Contains("vortek") || g.Contains("virgl")
                            || g.Contains("panfrost") || g.Contains("maleoon") || g.Contains("tegra")
                            || v.Contains("qualcomm") || v.Contains("imagination");
                        mobileGpu = hit ? 1 : 0;
                    }
                }
                return mobileGpu == 1;
            }
        }
        /// <summary>
        /// Lane V: Steam Deck class. The Deck's APU ("AMD Custom GPU 0405/0932", Mesa's "VANGOGH") is named the same under
        /// SteamOS (Vulkan/GL) and under Proton (a Windows build through DXVK/VKD3D); Steam also sets SteamDeck=1. Also AMD
        /// handhelds (ROG Ally, Legion Go...) on their 800p panels: an integrated Radeon driving 1280x800 or less, and
        /// Android handhelds/phones running the Windows build (MobileGpu).
        /// </summary>
        public static bool Handheld
        {
            get
            {
                if (handheld < 0)
                {
                    if (MobileGpu)
                    {
                        handheld = 1;
                        return true;
                    }
                    string g = SystemInfo.graphicsDeviceName.ToLowerInvariant();
                    bool deck = g.Contains("vangogh") || g.Contains("sephiroth") || g.Contains("custom gpu 0405") || g.Contains("custom gpu 0932")
                        || System.Environment.GetEnvironmentVariable("SteamDeck") == "1";
                    bool apu = g.Contains("radeon(tm) graphics") || g.Contains("radeon graphics") || g.Contains("780m") || g.Contains("680m");
                    handheld = !Application.isMobilePlatform && !Game.Web && (deck || apu && Mathf.Max(Display.main.systemWidth, Display.main.systemHeight) <= 1280) ? 1 : 0;
                }
                return handheld == 1;
            }
        }
        /// <summary>
        /// The share of the screen's pixels drawn. Each tier has a budget of pixels: its own scale at 1080p, less on a
        /// larger screen (a 4K or Retina panel at native size would draw four times the pixels, and a phone or tablet
        /// panel more than a 1080p desktop), never below half.
        /// </summary>
        static float Scale(int q)
        {
            if (ForceScale > 0) return ForceScale;
            float px = Mathf.Max(1e5f, (float)Screen.width * Screen.height);
            bool mobile = Phone || MobileGpu;
            float budget = (mobile ? new[] { 1f, 1.4f, 2f, 2.8f } : new[] { .9f, 1.5f, 3.7f, 8.3f })[q] * 1e6f;
            // lane V: an M-class iPad (8 GB and up) has about a base Mac's graphics behind a 4-6 MP panel; on the phone budget it
            // drew half its pixels. Pace still steps the scale down if its frames run late.
            if (Tablet) budget *= 1.5f;
            float top = mobile ? new[] { .7f, .82f, .92f, 1 }[q] : new[] { .65f, .85f, 1, Web || Game.Console ? 1 : Ultra }[q];
            if (Phone) top = new[] { .6f, .75f, .9f, 1 }[q];
            // lane V: a 1280x800 handheld draws few pixels, so its cheap tiers can afford more of them (FSR upscales the rest)
            if (Handheld && !MobileGpu) top = Mathf.Max(top, new[] { .8f, .9f, 1, 1 }[q]);
            return Mathf.Clamp(Mathf.Sqrt(budget / px), Mathf.Min(.5f, top), top);
        }
        /// <summary>Lane V: an iPad with an M-series chip (8 GB or more; iPhones top out at 8 with A-series graphics).</summary>
        static bool Tablet => Phone && SystemInfo.systemMemorySize > 7000 && SystemInfo.deviceModel.StartsWith("iPad");
        static int rate;
        static void Rate(int i)
        {
            rate = i;
            if (Phone) Application.targetFrameRate = Pace.Target = i == 1 ? 120 : 60;
            else
            {
                // lane P: computers and consoles pace by the display (vsync: every refresh, or every other one when chosen),
                // the web by the browser's frame callback. A frame-rate target there paces by a timer, and the frames
                // arrive unevenly (16/33 ms alternation).
                Application.targetFrameRate = -1;
                QualitySettings.vSyncCount = Vsync;
                if (MobileGpu)
                {
                    int hz = Hz >= 30 ? Hz : 60;
                    Pace.Target = Halve ? Mathf.Max(30, hz / 2) : Mathf.Min(hz, 60);
                }
            }
        }
        /// <summary>Computers: every refresh, or every other one ("Frame rate" half: an even 60 on a 120 Hz screen
        /// beats a frame rate that wanders between 60 and 120).</summary>
        static int Vsync => Halve ? 2 : 1;
        static bool Halve => rate == 1 && !Phone && !Web && !Game.Console;
        static int Hz => Mathf.RoundToInt((float)Screen.currentResolution.refreshRateRatio.value);
        static int size = 1;
        static bool loaded;
        /// <summary>The screen changed shape, so the interface may need to be larger or smaller.</summary>
        public static void Fit()
        {
            if (!loaded) return;
            Size(size);
            Rescale();
        }
        static int seenW, seenH;
        /// <summary>The window or screen changed size: keep the tier's pixel budget.</summary>
        public static void Rescale()
        {
            if (!loaded || Screen.width == seenW && Screen.height == seenH) return;
            seenW = Screen.width;
            seenH = Screen.height;
            if (UniversalRenderPipeline.asset is UniversalRenderPipelineAsset a)
                if (Phone || MobileGpu) Pace.Cap(a, Scale(quality)); else a.renderScale = Scale(quality);
        }
        /// <summary>Text has to be a readable size in the hand as well as on a desk, so small screens get a larger interface.</summary>
        public static void Size(int i)
        {
            size = i;
            var d = Hud.I.GetComponent<UIDocument>().panelSettings;
            var px = Deck.Size;
            float h = Screen.dpi > 1 ? Mathf.Min(px.x, px.y) / Screen.dpi : 9; // inches
            float k = Game.Console ? 1.15f : !Application.isMobilePlatform ? 1 : h < 4.2f ? 1.62f : h < 7 ? 1.3f : 1.15f;
            k *= new[] { .85f, 1, 1.25f }[i];
            var r = new Vector2(1920, 1080) / k;
            // The interface covers the deck too, but has to be sized for the part the game is on.
            float scale = Mathf.Pow(px.x / r.x, 1 - d.match) * Mathf.Pow(px.y / r.y, d.match);
            if (Deck.Upright) r = new Vector2(Screen.width, Screen.height) / scale;
            Hud.I.Root.EnableInClassList("narrow", Phone && (px.x - 2 * Deck.Edge) / scale < 1370);
            Hud.I.Root.EnableInClassList("square", Phone && px.x / px.y < 1.75f);
            d.referenceResolution = Vector2Int.RoundToInt(r);
            Hud.I.Root.EnableInClassList("compact", k > 1.4f);
        }
        /// <summary>Low, Medium, High, Ultra. Phones and the web start lower and use the cheaper shader paths.</summary>
        public static void Quality(int q)
        {
            q = Mathf.Clamp(q, 0, 3);
            quality = q;
            bool small = Phone || Web || MobileGpu;
            bool taa = steady && q >= 2 && !small; // temporal smoothing replaces MSAA (they cannot be combined)
            GrassField.Quality = new[] { .3f, .7f, 1, 1.25f }[q];
            BeetWorld.Quality = new[] { .65f, .85f, 1, 1.3f }[q];
            QualitySettings.vSyncCount = Phone ? 1 : Vsync;
            Shader.SetGlobalFloat("_BeetQ", q);
            SunShafts.On = !small && q >= 2; // a quarter-screen pass; computers on High and Ultra
            // the cheap shader paths; they also run without the camera's depth texture (a copy of the depth buffer, which a
            // phone's tile GPU has to write out to memory and read back): Water takes its depth from a height map instead
            bool low = q == 0 || small && q == 1;
            if (low)
            {
                Shader.EnableKeyword("_BEETS_LOW");
                Ground();
            }
            else
                Shader.DisableKeyword("_BEETS_LOW");
            Bloom(low && !BloomHalf);
            int msaa = 1;
            if (QualitySettings.renderPipeline is UniversalRenderPipelineAsset a || (a = UniversalRenderPipeline.asset) != null)
            {
                seenW = Screen.width;
                seenH = Screen.height;
                if (Phone || MobileGpu)
                    Pace.Cap(a, Scale(q));
                else
                {
                    a.renderScale = Scale(q); // Ultra supersamples: thin grass and wires stop crawling
                    if (Handheld) a.upscalingFilter = UpscalingFilterSelection.FSR; // lane V: sharper than bilinear on the small panel
                }
                a.shadowDistance = new[] { 35, 60, 95, small || Game.Console ? 150 : UltraShadow }[q];
                // On mobile tile GPUs through DXVK (Droid Deck), MSAA costs heavy resolve bandwidth: use FXAA on Low/Med and cap at 2x
                msaa = taa ? 1 : MobileGpu ? (q <= 1 ? 1 : 2) : new[] { 1, 2, 4, 4 }[q];
                a.msaaSampleCount = msaa;
                a.shadowCascadeCount = small ? Mathf.Min(q + 1, 2) : q == 0 ? 2 : 4;
                a.mainLightShadowmapResolution = new[] { 1024, MobileGpu ? 1024 : 2048, small ? 2048 : 4096, small || Game.Console ? 4096 : 8192 }[q];
                Env.SoftShadows = q > 0 && !(MobileGpu && q == 1);
                // wider shadow filters as the tiers go up (Low is hard): the sun's penumbra instead of stair-steps
                var sun = RenderSettings.sun;
                if (sun)
                    sun.GetUniversalAdditionalLightData().softShadowQuality = q == 3 ? SoftShadowQuality.High : SoftShadowQuality.Medium;
                // SSAO is the dearest pass: off on Low, on phones/mobile GPUs (except Ultra if forced), and on the web below High
                foreach (var d in a.rendererDataList)
                    if (d)
                        foreach (var f in d.rendererFeatures)
                            if (f && f.name.Contains("AmbientOcclusion"))
                            {
                                LayerCull.Ao = !Phone && !(MobileGpu && q < 3) && (Web ? q > 1 : q > 0);
                                LayerCull.AoPass = f; // which also turns it off while the camera is high above the ground
                                f.SetActive(LayerCull.Ao);
                            }
            }
            // without MSAA, smooth edges in post: SMAA where there's power to spare, FXAA on phones and the web.
            // "Steady" trades MSAA's crisp edges for temporal AA: far grass, beets and wires stop sparkling (about a tenth
            // of the flicker). Plants, trees and moving props carry motion vectors (lane N), so swaying grass no longer
            // smears, but on Apple GPUs TAA costs ~1 ms in a field and ~3.4 ms on the fly-over over 4x MSAA: an option, not the default.
            var cam = Camera.main;
            if (cam && cam.TryGetComponent<UniversalAdditionalCameraData>(out var cd))
            {
                cd.antialiasing = taa ? AntialiasingMode.TemporalAntiAliasing : msaa > 1 ? AntialiasingMode.None
                                : small || Handheld ? AntialiasingMode.FastApproximateAntialiasing : AntialiasingMode.SubpixelMorphologicalAntiAliasing;
                cd.antialiasingQuality = AntialiasingQuality.Medium;
                cd.requiresDepthTexture = !low || DepthOnLow;
                cd.taaSettings.quality = TemporalAAQuality.VeryHigh;
                cd.taaSettings.contrastAdaptiveSharpening = q == 3 ? .4f : .8f; // Ultra supersamples, so it needs less
                cam.farClipPlane = new[] { 700, 850, 1000, 1200 }[q];
                // small props (layer 8) and walls (9) stop at a distance; Ultra draws them further out. (URP measures it along
                // the view: Camera.layerCullSpherical is built-in-renderer only, and setting it just logs a warning)
                if (cam.TryGetComponent<LayerCull>(out var lc) && lc.distances != null && lc.distances.Length > 9)
                {
                    lc.distances[8] = new[] { 75, 75, 75, 120 }[q];
                    lc.distances[9] = new[] { 150, 150, 150, 240 }[q];
                    // static scenery (10 solids, 11 trees, 12 cliffs), seen from the air: one renderer each to a little past the
                    // shadows, and FarDraw's instanced copies beyond (lane R; LayerCull uses these only while the camera is high)
                    LayerCull.Scenery[10] = new[] { 50, 75, 110, 200 }[q];
                    LayerCull.Scenery[11] = new[] { 55, 80, 115, 200 }[q];
                    LayerCull.Scenery[12] = new[] { 70, 95, 130, 215 }[q];
                    FarDraw.Reach[10] = new[] { 320, 450, 0, 0 }[q]; // a rock or a log is a speck past this on the cheap tiers
                    lc.Far();
                    cam.layerCullDistances = lc.distances;
                    Shader.SetGlobalVector("_BeetPropFade", new Vector4(lc.distances[8] * .84f, lc.distances[8] * .97f, lc.distances[9] * .86f, lc.distances[9] * .97f));
                    // props dissolve before their cull distance on Ultra only: the discard costs ~12% in town on Apple GPUs
                    if (q >= 3 && !small) Shader.EnableKeyword("_BEETS_PROPFADE"); else Shader.DisableKeyword("_BEETS_PROPFADE");
                }
            }
            Menus.SyncBlur();
        }
        const float Ultra = 1.5f, UltraShadow = 180;
        /// <summary>Test harness only: keep the depth texture on the cheap paths too, to measure what it costs.</summary>
        public static bool DepthOnLow;
        /// <summary>Test harness only: keep the cheap paths' bloom at half size (the old behaviour), for A/B.</summary>
        public static bool BloomHalf;
        /// <summary>
        /// On the cheap paths the glow starts from a quarter-size image with one blur level fewer: about half the bloom's
        /// cost in memory traffic (what a phone's GPU is short of), and at a glow's softness the difference hardly shows.
        /// </summary>
        static void Bloom(bool quarter)
        {
            foreach (var v in Object.FindObjectsByType<UnityEngine.Rendering.Volume>(FindObjectsSortMode.None))
                if ((v.HasInstantiatedProfile() ? v.profile : v.sharedProfile) is UnityEngine.Rendering.VolumeProfile p && p.TryGet<UnityEngine.Rendering.Universal.Bloom>(out var b))
                {
                    b.downscale.Override(quarter ? BloomDownscaleMode.Quarter : BloomDownscaleMode.Half);
                    b.maxIterations.Override(quarter ? 5 : 6);
                }
        }
        static Texture2D ground;
        /// <summary>
        /// The ground's height in 2 m texels (half floats, about 0.6 MB), made once, for Water's cheap path: water depth is
        /// the water's height above the ground here, where the full path compares against the depth buffer.
        /// </summary>
        static void Ground()
        {
            var w = Game.I ? Game.I.W : null;
            if (ground || w == null || w.Heights == null) return;
            const int T = 2;
            int tw = w.W / T, th = w.H / T;
            var px = new ushort[tw * th];
            for (int v = 0; v < th; v++)
                for (int u = 0; u < tw; u++)
                    px[v * tw + u] = Mathf.FloatToHalf(w.Heights[Mathf.Min(v * T, w.H - 1) * w.W + Mathf.Min(u * T, w.W - 1)]);
            ground = new Texture2D(tw, th, TextureFormat.RHalf, false, true) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp, name = "BeetGround" };
            ground.SetPixelData(px, 0);
            ground.Apply(false, true);
            Shader.SetGlobalTexture("_BeetGround", ground);
            // uv = (xz - origin) * k; texel centres sit on the 2 m grid points
            Shader.SetGlobalVector("_BeetGroundRect", new Vector4(w.X0 - T * .5f, w.Z0 - T * .5f, 1f / (tw * T), 1f / (th * T)));
        }
        static bool steady;
        public static void Build(VisualElement b, System.Action close)
        {
            VisualElement Row(string icon, string n)
            {
                var r = b.El("set row nav");
                r.pickingMode = PickingMode.Position;
                r.Plate(icon);
                r.Text(n, "l");
                return r;
            }
            void Slide(string icon, string n, float lo, float hi, float v, System.Func<float, string> f, System.Action<float> set)
            {
                var r = Row(icon, n);
                var s = new Slider(lo, hi) { value = v, fill = true };
                r.Add(s);
                var t = r.Text(f(v), "val h");
                s.RegisterValueChangedCallback(e =>
                                               {
                                                   set(e.newValue);
                                                   t.text = f(e.newValue);
                                               });
                Menus.Adjust.Add(r, d => s.value += d * (hi - lo) / 20);
            }
            void Pick(string icon, string n, string[] o, int cur, System.Action<int> set)
            {
                var r = Row(icon, n);
                var seg = r.El("seg row");
                var all = new Label[o.Length];
                void To(int k)
                {
                    cur = k;
                    set(k);
                    for (int j = 0; j < all.Length; j++) all[j].EnableInClassList("on", j == k);
                }
                for (int i = 0; i < o.Length; i++)
                {
                    int k = i;
                    all[i] = seg.Button(o[i], "opt" + (i == cur ? " on" : ""), () => To(k));
                    all[i].RemoveFromClassList("nav");
                }
                void Step(int d)
                {
                    To((cur + d + o.Length) % o.Length);
                    Sfx.Play("click", .4f);
                }
                Menus.Adjust.Add(r, Step);
                r.userData = (System.Action)(() => Step(1));
            }
            string Pc(float v) => Mathf.RoundToInt(v * 100) + "%";
            Slide("accuracy", "Look speed", .1f, 3, In.Sensitivity, v => v.ToString("0.0"), v => In.Sensitivity = v);
            Pick("length", "Invert look", new[] { "Off", "On" }, In.InvertY ? 1 : 0, i => In.InvertY = i == 1);
            Slide("vision", "Field of view", 55, 100, Player.Fov, v => v.ToString("0"), v => Player.Fov = v);
            Slide("person", "Head bob", 0, 1, Player.Bob, Pc, v => { Player.Bob = v; PlayerPrefs.SetFloat("bob", v); });
            Slide("sound", "Volume", 0, 1, Sfx.Master, Pc, v => Sfx.Master = v);
            Slide("music", "Music", 0, 1, Sfx.MusicVol, Pc, v => Sfx.MusicVol = v);
            Slide("person", "Voices", 0, 1, Voice.Vol, Pc, v => Voice.Vol = v);
            Pick("picture", "Graphics", new[] { "Low", "Medium", "High", "Ultra" }, quality, Quality);
            if (!Application.isMobilePlatform && !Game.Web && !MobileGpu) // High and Ultra only
                Pick("picture", "Edge smoothing", new[] { "Sharp", "Steady" }, steady ? 1 : 0, i =>
                {
                    steady = i == 1;
                    Quality(quality);
                });
            Pick("duration", "Time of day", new[] { "Day & night", "Always day" }, DayNight.LockDay ? 1 : 0, i => DayNight.LockDay = i == 1);
            Pick("text", "Text size", new[] { "Small", "Normal", "Large" }, size, Size);
            if (Phone && Screen.currentResolution.refreshRateRatio.value > 100)
                Pick("speed", "Frame rate", new[] { "60", "120" }, rate, Rate);
            else if (!Application.isMobilePlatform && !Game.Web && !Game.Console && Hz >= 50)
                Pick("speed", "Frame rate", new[] { Hz.ToString(), (Hz / 2).ToString() }, rate, Rate);
            if (!Application.isMobilePlatform && !Game.Web && !Game.Console)
                Pick("window", "Window", new[] { "Full screen", "Window" }, Screen.fullScreen ? 0 : 1,
                     i =>
                     {
                         if (i == 0)
                             Screen.SetResolution(Display.main.systemWidth, Display.main.systemHeight, FullScreenMode.FullScreenWindow);
                         else
                             Screen.SetResolution(1600, 900, FullScreenMode.Windowed);
                         seenW = 0; // re-fit the pixel budget once the window has its new size
                     });
            var actions = Phone ? b.El("row pair") : b;
            if (Phone)
                actions.Button("Privacy policy", "btn dim",
                    () => Application.OpenURL("https://nearbycoder.github.io/quadrillion-beets-2/privacy/"));
            actions.Button("Done", "btn alt", close);
        }
    }
}
