using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;
using FaceInfo = UnityEngine.TextCore.FaceInfo;
using GlyphMetrics = UnityEngine.TextCore.GlyphMetrics;
using GlyphRect = UnityEngine.TextCore.GlyphRect;
using Object = UnityEngine.Object;
using SpriteAsset = UnityEngine.TextCore.Text.SpriteAsset;
using SpriteCharacter = UnityEngine.TextCore.Text.SpriteCharacter;
using SpriteGlyph = UnityEngine.TextCore.Text.SpriteGlyph;

namespace Beets.EditorTools
{
    /// <summary>
    /// Rebuilds everything derived from the Blender export: import settings, materials and the farm
    /// scene. Run from the Beets menu, or headless with -executeMethod.
    /// </summary>
    public static class BeetsBuild
    {
        const string ScenePath = "Assets/Scenes/Farm.unity";
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();

        [MenuItem("Beets/1. Reimport assets")]
        public static void Assets()
        {
            StoryBuild.Sync();
            Textures();
            Materials();
            Models();
            Pipeline();
            Debug.Log("BEETS assets done");
        }
        [MenuItem("Beets/2. Rebuild farm scene")]
        public static void Scene()
        {
            Textures();
            Materials();
            BuildScene();
            Debug.Log("BEETS scene done");
        }
        public static void All()
        {
            Assets();
            BuildScene();
            Debug.Log("BEETS all done");
        }
        // ---- builds ------------------------------------------------------------------
        [MenuItem("Beets/3. Build/Mac")]
        public static void Mac() => Player(BuildTarget.StandaloneOSX, "Quadrillion Beets 2.app");
        [MenuItem("Beets/3. Build/Windows")]
        public static void Windows() => Player(BuildTarget.StandaloneWindows64, "Windows/Quadrillion Beets 2.exe");
        [MenuItem("Beets/3. Build/Linux")]
        public static void Linux() => Player(BuildTarget.StandaloneLinux64, "Linux/QuadrillionBeets2.x86_64");
        /// <summary>
        /// A signed APK to install directly, outside Google Play. BEETS_ANDROID_KEYSTORE names a PKCS12 keystore with the
        /// alias "release" and BEETS_ANDROID_KEY_PASSWORD unlocks it. Always sign with the same key, or the next APK will not
        /// install over this one and players have to remove the game (and its saves) first.
        /// </summary>
        [MenuItem("Beets/3. Build/Android (APK)")]
        public static void Android()
        {
            string key = Environment.GetEnvironmentVariable("BEETS_ANDROID_KEYSTORE");
            string password = Environment.GetEnvironmentVariable("BEETS_ANDROID_KEY_PASSWORD");
            if (string.IsNullOrEmpty(key) || !File.Exists(key) || string.IsNullOrEmpty(password))
                throw new InvalidOperationException("Set BEETS_ANDROID_KEYSTORE and BEETS_ANDROID_KEY_PASSWORD to sign the APK.");
            Phone.Android();
            var signing = (PlayerSettings.Android.useCustomKeystore, PlayerSettings.Android.keystoreName, PlayerSettings.Android.keyaliasName);
            bool bundle = EditorUserBuildSettings.buildAppBundle;
            // The Mac's recorded pipeline states are no use here, and inside an APK they cannot be deleted after the build.
            const string pso = "Assets/StreamingAssets/pso", away = "Assets/pso~";
            bool moved = Directory.Exists(pso) && !Directory.Exists(away);
            if (moved)
            {
                Directory.Move(pso, away);
                File.Move(pso + ".meta", away + ".meta");
                AssetDatabase.Refresh();
            }
            try
            {
                PlayerSettings.Android.useCustomKeystore = true;
                PlayerSettings.Android.keystoreName = key;
                PlayerSettings.Android.keyaliasName = "release";
                PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass = password;
                EditorUserBuildSettings.buildAppBundle = false;
                Player(BuildTarget.Android, "Android/QuadrillionBeets2-Android.apk");
            }
            finally
            {
                (PlayerSettings.Android.useCustomKeystore, PlayerSettings.Android.keystoreName, PlayerSettings.Android.keyaliasName) = signing;
                PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass = "";
                EditorUserBuildSettings.buildAppBundle = bundle;
                if (moved)
                {
                    Directory.Move(away, pso);
                    File.Move(away + ".meta", pso + ".meta");
                    AssetDatabase.Refresh();
                }
            }
        }
        [MenuItem("Beets/3. Build/iPhone and iPad (Xcode project)")]
        public static void IOS()
        {
            Phone.Settings();
            Player(BuildTarget.iOS, "iOS");
        }
        public static void Simulator()
        {
            Phone.Settings();
            PlayerSettings.iOS.sdkVersion = iOSSdkVersion.SimulatorSDK;
            PlayerSettings.iOS.simulatorSdkArchitecture = AppleMobileArchitectureSimulator.ARM64;
            Player(BuildTarget.iOS, "iOS");
        }
        [MenuItem("Beets/3. Build/Web")]
        public static void Web()
        {
            PlayerSettings.WebGL.template = "PROJECT:Beets";
            // lane R: Brotli packs the data a tenth and the code a third smaller than gzip (about 13 MB less to download).
            // Plain file hosts such as GitHub Pages send no headers for it, so the loader unpacks it itself (the fallback);
            // it is kept unpacked in the browser's cache after the first visit (dataCaching)
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Brotli;
            PlayerSettings.WebGL.decompressionFallback = true;
            PlayerSettings.WebGL.threadsSupport = false;
            PlayerSettings.WebGL.dataCaching = true;
            PlayerSettings.WebGL.initialMemorySize = 256;
            PlayerSettings.WebGL.powerPreference = WebGLPowerPreference.HighPerformance;
            PlayerSettings.SetIl2CppCompilerConfiguration(NamedBuildTarget.WebGL, Il2CppCompilerConfiguration.Master); // smaller, faster code
            bool voice = WebVoice(true);
            try
            {
                Player(BuildTarget.WebGL, "Web");
            }
            finally
            {
                if (voice) WebVoice(false);
            }
        }
        /// <summary>
        /// Lane R: the web build leaves the recorded lines out of its data (re-encoded there they were a fifth of the
        /// download) and ships the original MP3s beside it in StreamingAssets/Voice, fetched as they are wanted
        /// (Story/VoiceWeb.cs). Only once Voice.cs fetches them that way; true if it moved them (move them back after).
        /// </summary>
        static bool WebVoice(bool apart)
        {
            const string res = "Assets/Resources/Voice", off = "Assets/VoiceWeb~", sa = "Assets/StreamingAssets/Voice";
            if (apart)
            {
                if (!Directory.Exists(res) || !File.ReadAllText("Assets/Scripts/Story/Voice.cs").Contains("VoiceWeb.")) return false;
                Directory.CreateDirectory(sa);
                foreach (var f in Directory.GetFiles(res, "*.mp3")) File.Copy(f, Path.Combine(sa, Path.GetFileName(f)), true);
                Directory.Move(res, off);
                if (File.Exists(res + ".meta")) File.Move(res + ".meta", off + ".meta");
            }
            else
            {
                if (!Directory.Exists(off)) return false;
                Directory.Delete(sa, true);
                if (File.Exists(sa + ".meta")) File.Delete(sa + ".meta");
                if (!Directory.EnumerateFileSystemEntries("Assets/StreamingAssets").Any())
                {
                    Directory.Delete("Assets/StreamingAssets");
                    if (File.Exists("Assets/StreamingAssets.meta")) File.Delete("Assets/StreamingAssets.meta");
                }
                Directory.Move(off, res);
                if (File.Exists(off + ".meta")) File.Move(off + ".meta", res + ".meta");
            }
            AssetDatabase.Refresh();
            Debug.Log("BEETS web voice " + (apart ? "apart (StreamingAssets/Voice)" : "back in Resources"));
            return true;
        }
        /// <summary>Writes a Visual Studio project for a native Xbox app. Only Unity on Windows has the module for it; see .github/workflows/xbox.yml.</summary>
        [MenuItem("Beets/3. Build/Xbox (Visual Studio project)")]
        public static void Xbox()
        {
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.WindowsStoreApps, ScriptingImplementation.IL2CPP);
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.WSAPlayer, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.WSAPlayer, new[] { GraphicsDeviceType.Direct3D12, GraphicsDeviceType.Direct3D11 });
            EditorUserBuildSettings.wsaUWPBuildType = WSAUWPBuildType.D3D;
            EditorUserBuildSettings.wsaArchitecture = "x64";
            EditorUserBuildSettings.wsaMinUWPSDK = "10.0.18362.0";
            PlayerSettings.WSA.packageName = "BeetFarm.QuadrillionBeets2";
            PlayerSettings.WSA.packageVersion = new Version(PlayerSettings.bundleVersion + ".0.0");
            PlayerSettings.WSA.applicationDescription = "Pull up 256,000 supercharged beets.";
            PlayerSettings.WSA.tileBackgroundColor = new Color32(255, 176, 32, 255);
            PlayerSettings.WSA.splashScreenBackgroundColor = new Color32(42, 8, 24, 255);
            PlayerSettings.WSA.SetCapability(PlayerSettings.WSACapability.InternetClient, true);
            PlayerSettings.WSA.SetTargetDeviceFamily(PlayerSettings.WSATargetFamily.Xbox, true);
            PlayerSettings.WSA.SetTargetDeviceFamily(PlayerSettings.WSATargetFamily.Desktop, true); // to test it on a PC
            void Tile(string file, PlayerSettings.WSAImageType type) =>
                PlayerSettings.WSA.SetVisualAssetsImage($"Assets/Xbox/{file}.png", type, PlayerSettings.WSAImageScale._200);
            Tile("store", PlayerSettings.WSAImageType.PackageLogo);
            Tile("splash", PlayerSettings.WSAImageType.SplashScreenImage);
            Tile("small", PlayerSettings.WSAImageType.UWPSquare44x44Logo);
            Tile("tile", PlayerSettings.WSAImageType.UWPSquare150x150Logo);
            Tile("large", PlayerSettings.WSAImageType.UWPSquare310x310Logo);
            Tile("wide", PlayerSettings.WSAImageType.UWPWide310x150Logo);
            Player(BuildTarget.WSAPlayer, "Xbox");
            // Ask the console for a game's share of its processor, graphics and memory.
            foreach (string m in Directory.GetFiles(Out("Xbox"), "Package.appxmanifest", SearchOption.AllDirectories))
            {
                string s = File.ReadAllText(m);
                if (s.Contains("expandedResources")) continue;
                if (!s.Contains("xmlns:rescap=")) s = s.Replace("<Package ", "<Package xmlns:rescap=\"http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities\" ");
                s = s.Replace("IgnorableNamespaces=\"", "IgnorableNamespaces=\"rescap ");
                int at = s.IndexOf("<DeviceCapability") is int d && d >= 0 ? d : s.IndexOf("</Capabilities>");
                File.WriteAllText(m, s.Insert(at, "<rescap:Capability Name=\"expandedResources\" />"));
            }
        }
        static string Out(string name) =>
            Path.Combine(Environment.GetEnvironmentVariable("BEETS_OUT") ?? Path.GetFullPath(Path.Combine(Application.dataPath, "../../build")), name);
        static void Player(BuildTarget t, string name)
        {
            var group = BuildPipeline.GetBuildTargetGroup(t);
            PlayerSettings.enableFrameTimingStats = true; // GPU frame times: Pace on phones, the harness's gsync everywhere; near free
            if (group == BuildTargetGroup.Standalone) PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            // Joining the scenery into big meshes saves little on a modern card and makes the download 100 MB larger.
            typeof(PlayerSettings).GetMethod("SetBatchingForPlatform", BindingFlags.Static | BindingFlags.NonPublic)?.Invoke(null, new object[] { t, 0, 0 });
            string path = Out(name);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { ScenePath }, locationPathName = path, target = t, targetGroup = group });
            Debug.Log($"BEETS build {t} {r.summary.result} {r.summary.totalSize / 1048576} MB, {r.summary.totalErrors} errors");
            // lane V: the recorded pipeline states (StreamingAssets/pso, 3.3 MB) hold the Mac's render-target formats. Elsewhere they are
            // no use, and on iOS they crash the warm-up: one has a colour format iOS lacks (Metal validation abort, simulator).
            // Only the Mac player keeps them; an iOS recording would need its own file name (Prewarm).
            if (r.summary.result == BuildResult.Succeeded && t != BuildTarget.StandaloneOSX)
                foreach (string f in Directory.GetFiles(Directory.Exists(path) ? path : Path.GetDirectoryName(path), "Metal_*", SearchOption.AllDirectories))
                    if (Path.GetFileName(Path.GetDirectoryName(f)) == "pso") File.Delete(f);
            if (r.summary.result != BuildResult.Succeeded && Application.isBatchMode) EditorApplication.Exit(3);
        }

        // ---- import ------------------------------------------------------------------
        static void Textures()
        {
            void T(string p, Action<TextureImporter> f)
            {
                var t = (TextureImporter)AssetImporter.GetAtPath(p);
                if (t == null)
                {
                    Debug.LogWarning("BEETS missing " + p);
                    return;
                }
                string was = EditorJsonUtility.ToJson(t);
                platChanged = false;
                f(t);
                if (EditorJsonUtility.ToJson(t) != was || platChanged) t.SaveAndReimport();
            }
            foreach (var f in Directory.GetFiles("Assets/Textures", "*.png"))
                T(f, t =>
                     {
                         string n = Path.GetFileNameWithoutExtension(f);
                         t.sRGBTexture = n.StartsWith("P_") || n == "Leaves";
                         t.alphaIsTransparency = n.StartsWith("P_") || n == "Leaves";
                         t.wrapMode = n.StartsWith("P_") ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
                         t.mipmapEnabled = true;
                         t.anisoLevel = 8;
                         t.mipMapsPreserveCoverage = n == "Leaves";
                         t.alphaTestReferenceValue = .35f;
                         t.maxTextureSize = 1024;
                         if (n.StartsWith("N_")) t.textureCompression = TextureImporterCompression.CompressedHQ; // micro normals band otherwise
                     });
            foreach (var f in Directory.GetFiles("Assets/UI/Art", "*.png"))
                T(f, t =>
                     {
                         t.mipmapEnabled = false;
                         t.alphaIsTransparency = true;
                         t.wrapMode = f.Contains("pattern") ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
                         t.npotScale = TextureImporterNPOTScale.None;
                         t.textureCompression = TextureImporterCompression.Uncompressed;
                     });
            foreach (var f in Directory.GetFiles("Assets/Resources/Icons", "*.png"))
                T(f, t =>
                     {
                         t.mipmapEnabled = true;
                         t.alphaIsTransparency = true;
                         t.wrapMode = TextureWrapMode.Clamp;
                         // lane R: the logo is drawn on an exact 2:1 canvas (blender/ui.py) and imported as 2048x1024: WebGL
                         // block-compresses a texture with mipmaps only at a power-of-two size, so at 2260x1165 it stayed 11 MB raw
                         t.npotScale = f.Contains("logo") ? TextureImporterNPOTScale.ToNearest : TextureImporterNPOTScale.None;
                         t.textureCompression = f.Contains("logo") ? TextureImporterCompression.CompressedHQ : TextureImporterCompression.Uncompressed;
                         // phones: ASTC 4x4 is a quarter of the memory and still crisp at icon size; the logo is DXT5 on the web
                         Plat(t, "iPhone", 2048, TextureImporterFormat.ASTC_4x4);
                         if (f.Contains("logo")) Plat(t, "WebGL", 2048, TextureImporterFormat.DXT5);
                         // portraits are drawn at most ~250 px on the web (140 px box, pixel ratio capped at 1.75): a quarter of the download
                         if (Path.GetFileName(f).StartsWith("p_")) Plat(t, "WebGL", 256, TextureImporterFormat.RGBA32);
                     });
            T("Assets/Resources/World/splat.png", t =>
                                                  {
                                                      t.sRGBTexture = false;
                                                      t.wrapMode = TextureWrapMode.Clamp;
                                                      t.npotScale = TextureImporterNPOTScale.None;
                                                      t.textureCompression = TextureImporterCompression.Uncompressed;
                                                      t.mipmapEnabled = false;
                                                      t.alphaIsTransparency = false;
                                                      t.maxTextureSize = 2048;
                                                  });
            // splat2: R snow, G red rock, B bog mud, A wet; splat3: RG furrow direction, B beets, A field tone (blender/world.py)
            foreach (var sp in new[] { "splat2", "splat3" })
            if (File.Exists("Assets/Resources/World/" + sp + ".png"))
                T("Assets/Resources/World/" + sp + ".png", t =>
                                                       {
                                                           t.sRGBTexture = false;
                                                           t.wrapMode = TextureWrapMode.Clamp;
                                                           t.npotScale = TextureImporterNPOTScale.None;
                                                           t.textureCompression = TextureImporterCompression.Uncompressed;
                                                           t.mipmapEnabled = false;
                                                           t.alphaIsTransparency = false;
                                                           t.maxTextureSize = 2048;
                                                       });
            T("Assets/Resources/World/map.png", t =>
                                                {
                                                    t.wrapMode = TextureWrapMode.Clamp;
                                                    t.npotScale = TextureImporterNPOTScale.None;
                                                    t.mipmapEnabled = false;
                                                    t.maxTextureSize = 2048;
                                                });
        }
        static bool platChanged;
        /// <summary>A per-platform override (lane M: phone and web memory and download size).</summary>
        static void Plat(TextureImporter t, string plat, int max, TextureImporterFormat fmt)
        {
            var s = t.GetPlatformTextureSettings(plat);
            // lane R: the override's compression mode counts too: left at Uncompressed, the logo stayed RGBA32 on the web
            // (11 MB) whatever format was asked for
            var mode = fmt == TextureImporterFormat.RGBA32 ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
            if (s.overridden && s.maxTextureSize == max && s.format == fmt && s.textureCompression == mode) return;
            s.overridden = true;
            s.maxTextureSize = max;
            s.format = fmt;
            s.textureCompression = mode;
            s.compressionQuality = 100;
            t.SetPlatformTextureSettings(s);
            platChanged = true;
        }
        static Texture2D Tex(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/" + n + ".png");
        static Material M(string name, string shader, Action<Material> f = null)
        {
            string p = $"Assets/Materials/{name}.mat";
            var sh = Shader.Find(shader);
            if (!sh) throw new Exception("BEETS no shader " + shader);
            var m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (!m)
            {
                Directory.CreateDirectory("Assets/Materials");
                m = new Material(sh);
                AssetDatabase.CreateAsset(m, p);
            }
            m.shader = sh;
            m.enableInstancing = true;
            f?.Invoke(m);
            EditorUtility.SetDirty(m);
            mats[name] = m;
            return m;
        }
        static void Prop(string name, string detail, float amt, float scale, bool tri = false, float spec = 0, float moss = 0,
                         float emit = 0, bool two = false) => M(name, "Beets/Prop",
                                                                m =>
                                                                {
                                                                    m.SetTexture("_Detail", Tex("Textures/" + detail));
                                                                    m.SetFloat("_DetailAmt", amt);
                                                                    m.SetFloat("_DetailScale", scale);
                                                                    m.SetFloat("_Spec", spec);
                                                                    m.SetFloat("_Moss", moss);
                                                                    m.SetFloat("_Emit", emit);
                                                                    m.SetFloat("_Cull", two ? 0 : 2);
                                                                    m.SetFloat("_Tri", tri ? 1 : 0);
                                                                    if (tri)
                                                                        m.EnableKeyword("_TRIPLANAR");
                                                                    else
                                                                        m.DisableKeyword("_TRIPLANAR");
                                                                });
        static void Materials()
        {
            Prop("Paint", "Paint", .5f, 1, spec: .12f);
            Prop("Plastic", "Paint", .2f, 1, spec: .35f);
            Prop("Leafy", "Paint", .3f, 1, two: true);
            Prop("Wood", "Wood", .75f, 1);
            Prop("Bark", "Bark", .9f, 1);
            Prop("Metal", "Paint", .5f, 1, spec: .55f);
            mats["Metal"].SetFloat("_Metal", 1);
            Prop("Cloth", "Cloth", .6f, 1.5f);
            Prop("Hay", "Hay", 1, .5f, true);
            Prop("Rubber", "Paint", .4f, 1, spec: .05f);
            Prop("Glaze", "Paint", .2f, 1, spec: .8f);
            Prop("Emit", "Paint", .1f, 1, emit: 1.1f);
            Prop("RockMoss", "Rock", .8f, .28f, true, moss: 1);
            Prop("Rock", "Rock", .7f, .5f, true);
            Prop("CaveRock", "Rock", .9f, .16f, true);
            // lane AA: corrugated tin draws its own ripple (Prop.shader _Corr), and the Underroot's roof its own rock (_Cave)
            Prop("Tin", "Paint", .5f, 1, spec: .55f);
            mats["Tin"].SetFloat("_Metal", 1);
            mats["Tin"].SetFloat("_Corr", 1);
            Prop("Underroot", "Rock", .9f, .16f, true);
            mats["Underroot"].SetFloat("_Cave", 1);
            // micro-detail normals and how each kind of surface answers the light (lane A: Prop.shader, textures.py N_*)
            void Micro(string n, string tex, float amt, float scale, float sheen = 0, float aniso = 0, float spec = -1)
            {
                var m = mats[n];
                m.SetTexture("_Micro", Tex("Textures/N_" + tex));
                m.SetFloat("_MicroAmt", amt);
                m.SetFloat("_MicroScale", scale);
                m.SetFloat("_Sheen", sheen);
                m.SetFloat("_Aniso", aniso);
                if (spec >= 0) m.SetFloat("_Spec", spec);
            }
            Micro("Paint", "Paint", .45f, 1);
            Micro("Plastic", "Paint", .2f, 2.5f);
            Micro("Wood", "Wood", 1, 1, spec: .06f);
            Micro("Bark", "Bark", 1.1f, 1, spec: .03f);
            Micro("Metal", "Metal", .55f, 1, aniso: .75f);
            Micro("Tin", "Metal", .55f, 1, aniso: .75f);
            Micro("Cloth", "Cloth", .9f, 1.5f, sheen: .7f);
            Micro("Hay", "Hay", .9f, 1, sheen: .25f);
            Micro("Rubber", "Paint", .5f, 5);
            Micro("Glaze", "Paint", .12f, .6f);
            foreach (var r in new[] { "RockMoss", "Rock", "CaveRock", "Underroot" }) Micro(r, "Rock", 1, 2, spec: .04f);
            // faces (lane K): Character.shader looks, by material name in chars.py
            void Char(string n, int look, Action<Material> f = null) => M(n, "Beets/Character", m =>
            {
                string[] looks = { "_LOOK_SKIN", "_LOOK_EYE", "_LOOK_CATCH", "_LOOK_HAIR", "_LOOK_LEAF", "_LOOK_MOSS" };
                foreach (var k in looks) m.DisableKeyword(k);
                m.EnableKeyword(looks[look]);
                m.SetFloat("_Look", look);
                m.SetTexture("_Micro", Tex("Textures/N_Paint"));
                f?.Invoke(m);
            });
            Char("Skin", 0, m => { m.SetFloat("_MicroAmt", .3f); m.SetFloat("_MicroScale", 2.5f); });
            Char("SkinGloss", 0, m => { m.SetFloat("_MicroAmt", .15f); m.SetFloat("_MicroScale", 2.5f); m.SetFloat("_Spec", .75f); });
            Char("Blush", 0, m => m.SetFloat("_BlushMat", 1));
            Char("Eye", 1);
            Char("Iris", 1, m => m.SetFloat("_Iris", 1));
            Char("Catch", 2);
            Char("Hair", 3, m => m.SetFloat("_Spec", .6f));
            Char("LeafHair", 4, m => { m.SetFloat("_Spec", .5f); m.SetFloat("_Thin", 1); m.SetFloat("_Cull", 0); }); // lane N: leaf hair, crowns
            Char("Moss", 5, m => { m.SetFloat("_Rim", 1.1f); m.SetFloat("_Thin", .8f); m.SetFloat("_Cull", 0); });
            M("Leaves", "Beets/Foliage", m => m.SetTexture("_Leaf", Tex("Textures/Leaves")));
            M("Glass", "Beets/Glass");
            // lane I: window glass with a lit room behind it at night (town.py window()), plain glowing panes, a room's dusty air
            M("Window", "Beets/Window", m => m.SetFloat("_Room", 1));
            M("WindowPlain", "Beets/Window", m => m.SetFloat("_Room", 0));
            M("RoomAir", "Beets/RoomAir");
            M("Screen", "Beets/Screen");
            M("Water", "Beets/Water", m => m.SetColor("_Deep", new Color(.08f, .42f, .62f))); // lane W: the open sea a touch less cobalt from the air
            M("WaterBog", "Beets/Water",
              m =>
              {
                  m.SetFloat("_Bog", 1);
                  m.SetColor("_Shallow", new Color(.20f, .30f, .08f));
                  m.SetColor("_Deep", new Color(.05f, .11f, .04f));
                  m.SetFloat("_Clear", 1.2f);
                  m.SetFloat("_Waves", 1.6f);
              });
            // lane H: moving water (Flow.shader kinds: surface, fall, stream, foam; Pool is a surface with rings from its
            // part's origin), ice and wet rock. Queues: pools and streams first, then falls, then foam on top.
            void FlowMat(string n, int kind, int queue, Action<Material> f = null) => M(n, "Beets/Flow",
                                                                                   m =>
                                                                                   {
                                                                                       var ks = new[] { "SURFACE", "FALL", "STREAM", "FOAM" };
                                                                                       foreach (var k in ks) m.DisableKeyword("_KIND_" + k);
                                                                                       m.EnableKeyword("_KIND_" + ks[kind]);
                                                                                       m.SetFloat("_Kind", kind);
                                                                                       m.renderQueue = queue;
                                                                                       f?.Invoke(m);
                                                                                   });
            FlowMat("Water2", 0, 2990, m => m.SetVector("_Churn", new Vector4(.07f, 1, 1, .572f))); // lane N: fountain bowls boil, foam and glint
            FlowMat("WaterFall", 1, 2992, m => m.SetFloat("_Speed", 7));
            FlowMat("WaterFoam", 3, 2995, m => m.SetFloat("_Boil", .14f));
            FlowMat("Pool", 0, 2985,
                 m =>
                 {
                     m.SetVector("_Ring", new Vector4(0, 0, .2f, .8f));
                     m.SetFloat("_Foam", .42f); // lane S: water shows between the foam, not a white sheet
                     m.SetFloat("_Clear", .7f);
                 });
            FlowMat("Stream", 2, 2985,
                 m =>
                 {
                     m.SetFloat("_Speed", 1.3f);
                     m.SetFloat("_Clear", .7f);
                     m.SetFloat("_Foam", 1);
                 });
            M("Ice", "Beets/Ice");
            Prop("RockWet", "Rock", .8f, .28f, true, spec: .32f, moss: .05f);
            Micro("RockWet", "Rock", .9f, 2, spec: .32f);
            M("Vortex", "Beets/Vortex");
            M("FX_Beam", "Beets/Beam");
            M("FX_Critter", "Beets/Critter"); // birds, butterflies, bees, moths and fish (Critters.cs), drawn instanced
            M("Sky", "Beets/Sky");
            M("Terrain", "Beets/Terrain",
              m =>
              {
                  m.SetTexture("_Splat", Tex("Resources/World/splat"));
                  m.SetTexture("_Ground", Tex("Textures/Ground"));
                  m.SetTexture("_Rock", Tex("Textures/Rock"));
                  m.SetTexture("_GroundN", Tex("Textures/N_Ground"));
                  m.SetTexture("_RockN", Tex("Textures/N_Rock"));
                  m.SetTexture("_Splat2", Tex("Resources/World/splat2"));
                  m.SetTexture("_Splat3", Tex("Resources/World/splat3"));
                  WorldLoad(); // the splat covers the heightfield exactly, whatever size the world is
                  var wd = WorldData.I;
                  m.SetVector("_Rect", new Vector4(wd.X0 - .5f, wd.Z0 - .5f, wd.W, wd.H));
              });
            M("BeetPlants", "Beets/Plants",
              m =>
              {
                  m.SetFloat("_IsGrass", 0);
                  // lane W: far beets stand in their field's furrow rows (Plants.shader), as the Terrain paints them
                  m.SetTexture("_Splat3", Tex("Resources/World/splat3"));
                  WorldLoad();
                  m.SetVector("_Rect", new Vector4(WorldData.I.X0 - .5f, WorldData.I.Z0 - .5f, WorldData.I.W, WorldData.I.H));
                  m.SetFloat("_Sway", .16f);
                  m.SetFloat("_FadeFar", 400);
              });
            M("GrassPlants", "Beets/Plants",
              m =>
              {
                  m.SetFloat("_IsGrass", 1);
                  m.EnableKeyword("_GRASS");
                  m.SetFloat("_Sway", .3f);
                  m.SetFloat("_FadeFar", 48);
              });
            M("FlowerPlants", "Beets/Plants",
              m =>
              {
                  m.SetFloat("_IsGrass", 0);
                  m.SetFloat("_Sway", .3f);
                  m.SetFloat("_FadeFar", 60);
              });
            M("GroundPlants", "Beets/Plants", // pebbles, fallen leaves, needles, shells and clods: still, no night glow
              m =>
              {
                  m.SetFloat("_IsGrass", 0);
                  m.SetFloat("_Sway", 0);
                  m.SetFloat("_FadeFar", 28);
                  m.SetFloat("_Glow", 0);
                  m.SetFloat("_Spec", .45f);
              });
            void Fx(string n, string tex, bool add, float boost) => M(n, "Beets/FX",
                                                                      m =>
                                                                      {
                                                                          if (tex != null)
                                                                              m.SetTexture("_MainTex", Tex("Textures/" + tex));
                                                                          m.SetFloat("_Boost", boost);
                                                                          m.SetFloat("_Src", 5);
                                                                          m.SetFloat("_Dst", add ? 1 : 10);
                                                                          m.SetFloat("_Soft", n == "FX_Puff" ? .7f : 0);
                                                                      });
            Fx("FX_Disc", "P_Disc", false, 1);
            Fx("FX_Puff", "P_Puff", false, 1);
            Fx("FX_Star", "P_Star", true, 1.6f);
            Fx("FX_Leaf", "P_Leaf", false, 1);
            Fx("FX_Swirl", "P_Swirl", false, 1);
            Fx("FX_Bolt", "P_Soft", true, 2.4f);
            Fx("FX_Rain", "P_Soft", false, 1.3f);
            mats["FX_Rain"].SetColor("_Tint", new Color(.8f, .86f, 1, .55f));
            M("FX_Flash", "Beets/FX",
              m =>
              {
                  m.SetFloat("_Src", 5);
                  m.SetFloat("_Dst", 1);
                  m.SetColor("_Tint", new Color(1, .7f, .35f, .35f));
              });
            AssetDatabase.SaveAssets();
        }
        static void Models()
        {
            foreach (var f in Directory.GetFiles("Assets/Models", "*.fbx", SearchOption.AllDirectories))
            {
                var im = (ModelImporter)AssetImporter.GetAtPath(f);
                bool nature = f.Contains("Nature"), world = f.Contains("World");
                im.importAnimation = false;
                im.animationType = ModelImporterAnimationType.None;
                im.importCameras = im.importLights = false;
                im.importNormals = ModelImporterNormals.Import;
                im.importTangents = ModelImporterTangents.None;
                im.isReadable = !world;
                im.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                // Lane R: quantised in the build (Medium: under a millimetre and ~5 degrees of normal on props and buildings, about
                // half the download of a mesh); the terrain (7 mm at Medium could open its seams) and what is seen up close and
                // smooth (faces, tools in hand, beets) take Low: half a millimetre, under 3 degrees
                im.meshCompression = Medium.Any(f.Replace('\\', '/').Contains) ? ModelImporterMeshCompression.Medium : ModelImporterMeshCompression.Low;
                foreach (var m in mats)
                    if (!m.Key.StartsWith("FX_"))
                        im.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), m.Key), m.Value);
                im.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "Plant"), mats["Leafy"]);
                im.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "Rock"),
                            nature ? mats["RockMoss"] : mats["Rock"]);
                im.SaveAndReimport();
            }
        }
        static readonly string[] Medium = { "/Props/", "/Town/", "/Landmarks/", "/Nature/", "/Signs/", "/Robots/" };
        static void Pipeline()
        {
            var a = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/PC_RPAsset.asset");
            a.supportsCameraDepthTexture = true;
            a.supportsCameraOpaqueTexture = false;
            a.supportsHDR = true;
            a.msaaSampleCount = 4;
            a.shadowDistance = 95;
            a.shadowCascadeCount = 4;
            a.cascade4Split = new Vector3(.08f, .22f, .5f);
            var so = new SerializedObject(a);
            void S(string n, Action<SerializedProperty> f)
            {
                var p = so.FindProperty(n);
                if (p == null)
                    Debug.LogWarning("BEETS no prop " + n);
                else
                    f(p);
            }
            S("m_SoftShadowsSupported", p => p.boolValue = true);
            S("m_MainLightShadowmapResolution", p => p.intValue = 4096);
            S("m_ShadowDepthBias", p => p.floatValue = .6f);
            S("m_ShadowNormalBias", p => p.floatValue = .6f);
            S("m_AdditionalLightShadowsSupported", p => p.boolValue = false);
            S("m_SoftShadowQuality", p => p.intValue = 2);
            S("m_Cascade4Split", p => p.vector3Value = new Vector3(.06f, .18f, .45f));
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(a);
            GraphicsSettings.defaultRenderPipeline = a;
            for (int i = 0; i < QualitySettings.names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                QualitySettings.renderPipeline = a;
            }
            QualitySettings.SetQualityLevel(QualitySettings.names.Length - 1);
            foreach (var r in AssetDatabase.LoadAllAssetsAtPath("Assets/Settings/PC_Renderer.asset"))
                if (r is ScriptableRendererFeature f)
                {
                    var fo = new SerializedObject(f);
                    var st = fo.FindProperty("m_Settings");
                    if (st == null) continue;
                    void P(string n, Action<SerializedProperty> g)
                    {
                        var p = st.FindPropertyRelative(n);
                        if (p != null) g(p);
                    }
                    // our shaders read the occlusion themselves (ambient fully, sunlight a little), which keeps lit faces clean
                    P("AfterOpaque", p => p.boolValue = false);
                    P("Source", p => p.intValue = 0);
                    P("NormalSamples", p => p.intValue = 1);
                    P("Intensity", p => p.floatValue = 1.1f);
                    P("DirectLightingStrength", p => p.floatValue = .3f);
                    P("Radius", p => p.floatValue = .45f);
                    P("Falloff", p => p.floatValue = 80);
                    P("Downsample", p => p.boolValue = false);
                    P("BlurQuality", p => p.intValue = 0);
                    fo.ApplyModifiedProperties();
                    EditorUtility.SetDirty(f);
                }
            // sun shafts (SunShafts.cs); Settings turns them on for High and Ultra on computers
            var rdata = AssetDatabase.LoadAssetAtPath<UniversalRendererData>("Assets/Settings/PC_Renderer.asset");
            if (rdata && !rdata.rendererFeatures.Exists(x => x is SunShafts))
            {
                var sf = ScriptableObject.CreateInstance<SunShafts>();
                sf.name = "SunShafts";
                AssetDatabase.AddObjectToAsset(sf, rdata);
                AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sf, out string _, out long sid);
                var ro = new SerializedObject(rdata);
                var fl = ro.FindProperty("m_RendererFeatures");
                fl.arraySize++;
                fl.GetArrayElementAtIndex(fl.arraySize - 1).objectReferenceValue = sf;
                var fm = ro.FindProperty("m_RendererFeatureMap");
                fm.arraySize++;
                fm.GetArrayElementAtIndex(fm.arraySize - 1).longValue = sid;
                ro.ApplyModifiedProperties();
            }
            if (rdata)
            {
                foreach (var x in rdata.rendererFeatures)
                    if (x is SunShafts ss)
                    {
                        ss.shader = Shader.Find("Hidden/Beets/Shafts");
                        EditorUtility.SetDirty(ss);
                    }
                EditorUtility.SetDirty(rdata);
            }
            PlayerSettings.companyName = "Beet Farm";
            PlayerSettings.productName = "Quadrillion Beets 2";
            PlayerSettings.bundleVersion = "1.0.2";
            foreach (var t in new[] { NamedBuildTarget.Standalone, NamedBuildTarget.iOS, NamedBuildTarget.Android })
                PlayerSettings.SetApplicationIdentifier(t, "com.beetfarm.quadrillionbeets2");
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation; // phones are held sideways
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.runInBackground = true;
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.SplashScreen.show = false;
            var icon = Tex("UI/appicon");
            if (icon) PlayerSettings.SetIcons(NamedBuildTarget.Unknown, new[] { icon }, IconKind.Any);
            AssetDatabase.SaveAssets();
        }

        // ---- scene ------------------------------------------------------------------------
        [Serializable]
        class KV
        {
            public string k, v;
        }
        [Serializable]
        class Item
        {
            public string m, k;
            public float x, y, z, yaw, pitch, roll, s;
            public KV[] p;
            public string G(string n, string d = "")
            {
                var q = p == null ? null : p.FirstOrDefault(i => i.k == n);
                return q == null ? d : q.v;
            }
            public float F(string n, float d = 0) => float.TryParse(G(n), System.Globalization.NumberStyles.Float,
                                                                    System.Globalization.CultureInfo.InvariantCulture,
                                                                    out float v)
                                                         ? v
                                                         : d;
        }
        [Serializable]
        class Items
        {
            public Item[] items;
        }
        /// <summary>
        /// Lane P4: world.py stands the bobblehead display (three Shelf boards 12.6 m long and 30 FigSlots) at hall-local
        /// z 3.25, 2.25 m inside the solid TownHall (its facade is at z 5.5), so nobody could see the Mayor's collection
        /// fill up, and the hall's stone courses (solid slabs every 58 cm) cut through the top row. The hall was made for
        /// two BobbleShelf cases on the porch either side of the door, at (+-3.3, .92, 5.55) facing out (blender/town.py
        /// townhall() and bobbleshelf(): 15 slots each, tops .86/1.46/2.06, x -.8 .. .8 step .4). Here the 30 bobbleheads
        /// go onto those, 0-14 on the -X case and 15-29 on the +X one, top row first, and the boards and FigSlots go.
        /// Ids, uids and the BobbleShelf component are unchanged, so saves don't notice.
        /// </summary>
        static Item[] HallShelves(Item[] items)
        {
            var hall = items.FirstOrDefault(i => i.m == "TownHall");
            if (hall == null || !items.Any(i => i.k == "bobbleslot" && i.m == "FigSlot")) return items;
            const float SX = 3.3f, FLOOR = .92f, Z = 5.55f;
            var o = new Vector3(hall.x, hall.y, hall.z);
            var r = Quaternion.Euler(0, hall.yaw, 0);
            Vector3 W(float x, float y, float z) => o + r * new Vector3(x, y, z);
            var near = new Vector2(hall.x, hall.z);
            var list = new List<Item>();
            foreach (var it in items)
            {
                if (it.k == "shelf" && it.m == "Shelf" && Vector2.Distance(new Vector2(it.x, it.z), near) < 9) continue;
                if (it.k == "bobbleslot" && it.m == "FigSlot")
                {
                    int id = (int)it.F("id");
                    var bob = items.FirstOrDefault(i => i.k == "bobble" && (int)i.F("id") == id);
                    if (bob == null || id < 0 || id >= 30)
                    {
                        list.Add(it);
                        continue;
                    }
                    int n = id % 15;
                    var p = W((id < 15 ? -SX : SX) - .8f + n % 5 * .4f, FLOOR + 2.06f - n / 5 * .6f + .02f, Z); // on the slot disc
                    list.Add(new Item { m = bob.m, k = it.k, x = p.x, y = p.y, z = p.z, yaw = hall.yaw, s = 1, p = it.p });
                    continue;
                }
                list.Add(it);
            }
            foreach (float sx in new[] { -SX, SX })
            {
                var q = W(sx, FLOOR, Z);
                list.Add(new Item { m = "BobbleShelf", k = "shelf", x = q.x, y = q.y, z = q.z, yaw = hall.yaw, s = 1 });
            }
            return list.ToArray();
        }
        static readonly Dictionary<string, GameObject> models = new Dictionary<string, GameObject>();
        static readonly HashSet<string> missing = new HashSet<string>();
        static bool Has(string n) => Model(n) != null && !missing.Contains(n);
        static GameObject Model(string n)
        {
            if (models.Count == 0 || models.Values.Any(v => !v))
            {
                models.Clear();
                foreach (var f in Directory.GetFiles("Assets/Models", "*.fbx", SearchOption.AllDirectories))
                    models[Path.GetFileNameWithoutExtension(f)] = AssetDatabase.LoadAssetAtPath<GameObject>(f);
            }
            if (models.TryGetValue(n, out var g)) return g;
            // A model the world asks for but the art scripts have not made yet stands in as a crate, so the
            // scene still builds; the warning lists what is missing.
            if (missing.Add(n)) Debug.LogWarning("BEETS no model " + n + ", using a crate");
            return models["Crate"];
        }
        static readonly HashSet<string> Thin = new HashSet<string> { "Fence", "FencePost", "Bunting", "Cable", "Rail", "LiftRails", "Irrigation", "Windsock" };
        static Mesh MeshOf(string n) => Model(n).GetComponentInChildren<MeshFilter>().sharedMesh;
        static GameObject Put(string m, Transform parent, Vector3 p, Quaternion r, float s = 1)
        {
            var g = (GameObject)PrefabUtility.InstantiatePrefab(Model(m), parent);
            g.transform.SetPositionAndRotation(p, r);
            g.transform.localScale = Vector3.one * s;
            if (Thin.Contains(m)) // lane AA: kept at least a pixel wide far off (Prop.shader PropThin), so they don't crawl
                foreach (var t in g.GetComponentsInChildren<Renderer>()) t.renderingLayerMask |= 1u << 10;
            return g;
        }
        static void Solid(GameObject g, bool convex)
        {
            foreach (var f in g.GetComponentsInChildren<MeshFilter>())
            {
                var c = f.gameObject.AddComponent<MeshCollider>();
                c.sharedMesh = f.sharedMesh;
                c.convex = convex;
            }
        }
        static void Hull(GameObject g, string part)
        {
            var t = Parts.Find(g.transform, part);
            if (!t) return;
            var c = t.gameObject.AddComponent<MeshCollider>();
            c.sharedMesh = t.GetComponent<MeshFilter>().sharedMesh;
            c.convex = true;
        }
        /// <summary>An invisible wall that can be switched off.</summary>
        static GameObject Blocker(GameObject on, Vector3 c, Vector3 size, int layer = 2)
        {
            var w = new GameObject("Blocker") { layer = layer };
            w.transform.SetParent(on.transform, false);
            var b = w.AddComponent<BoxCollider>();
            b.center = c;
            b.size = size;
            return w;
        }
        static Bounds LocalBounds(GameObject g)
        {
            Bounds b = default;
            bool first = true;
            foreach (var f in g.GetComponentsInChildren<MeshFilter>())
            {
                var mb = f.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var c = mb.center + Vector3.Scale(mb.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1));
                    c = g.transform.InverseTransformPoint(f.transform.TransformPoint(c));
                    if (first)
                    {
                        b = new Bounds(c, Vector3.zero);
                        first = false;
                    }
                    else
                        b.Encapsulate(c);
                }
            }
            return b;
        }
        static BoxCollider Box(GameObject g, float grow = 0, bool trigger = false)
        {
            var b = LocalBounds(g);
            var c = g.AddComponent<BoxCollider>();
            c.center = b.center;
            c.size = b.size + Vector3.one * grow;
            c.isTrigger = trigger;
            return c;
        }
        static void Static(GameObject g, int layer = 0, bool shadows = true)
        {
            foreach (var t in g.GetComponentsInChildren<Transform>())
            {
                t.gameObject.layer = layer;
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.BatchingStatic);
            }
            if (!shadows)
                foreach (var r in g.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = ShadowCastingMode.Off;
            if (layer == 8 || layer == 9) // Prop.shader dissolves these before their layer cull distance
                foreach (var r in g.GetComponentsInChildren<Renderer>()) r.renderingLayerMask |= 1u << layer;
        }
        /// <summary>
        /// Lane R: only big things are drawn out to the far plane one renderer each. Static scenery goes on the far-drawn
        /// layers (10 solids, 11 trees, 12 cliffs: FarDraw draws instanced copies past their cull distance); small things
        /// you use or collect go on the culled walls layer (9). Physics doesn't see layers here: every query masks out 2 only.
        /// </summary>
        static void Cull(GameObject g, string key, List<Renderer> far)
        {
            var rs = g.GetComponentsInChildren<Renderer>(true);
            if (rs.Length == 0 || rs.Any(r => r.gameObject.layer != 0)) return; // placed on a layer on purpose already
            int layer = key == "tree" ? 11 : key == "cliff" ? 12 : key == "solid" ? 10 : 0;
            if (layer > 0)
            {
                // only what the far copies can draw: instanced Prop materials, one mesh per renderer, no property blocks
                if (!rs.All(r => r is MeshRenderer && r.sharedMaterials.All(m => m && m.enableInstancing && m.shader.name == "Beets/Prop"))) return;
                foreach (var t in g.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
                far.AddRange(rs);
                return;
            }
            if (!Pickup.Contains(key)) return;
            var b = LocalBounds(g);
            if (Mathf.Max(b.size.x, b.size.y, b.size.z) * g.transform.lossyScale.x > 4.5f) return;
            foreach (var t in g.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 9;
            foreach (var r in rs) r.renderingLayerMask |= 1u << 9; // dissolves on Ultra, as the walls do (Prop.shader)
        }
        static readonly HashSet<string> Pickup = new HashSet<string>
        {
            "chest", "coins", "target", "juicebox", "voltcell", "robot", "bobble", "snack", "postcard", "seedbed", "seed", "tape",
            "buried", "keyped", "goat", "jukebox", "price", "shop", "pickup", "rescue", "fountain",
        };
        static void Lamp(Transform t, Vector3 at, Color c, float power, float range)
        {
            var l = new GameObject("Light").AddComponent<Light>();
            l.transform.SetParent(t, false);
            l.transform.localPosition = at;
            l.type = LightType.Point;
            l.color = c;
            l.intensity = power;
            l.range = range;
            l.shadows = LightShadows.None;
        }

        static void BuildScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject("World").transform;
            WorldLoad();
            var terrain = Put("Terrain", root, Vector3.zero, Quaternion.identity);
            terrain.transform.rotation = Model("Terrain").transform.rotation;
            foreach (var r in terrain.GetComponentsInChildren<MeshRenderer>())   // lane AA: the Underroot's roof gets its own rock
                if (r.name == "CaveCeiling") r.sharedMaterial = mats["Underroot"];
            Solid(terrain, false);
            Static(terrain);
            var items = JsonUtility.FromJson<Items>(File.ReadAllText("Assets/Editor/placements.json")).items;
            items = HallShelves(items); // lane P4
            var count = new Dictionary<string, int>();
            var groups = new Dictionary<string, Transform>();
            var tags = new Dictionary<string, GameObject>();
            var shops = new List<ToolShop>();
            var farItems = new List<Renderer>();
            foreach (var it in items)
            {
                string key = it.k == "" ? "sign" : it.k;
                if (!groups.TryGetValue(key, out var par))
                {
                    par = groups[key] = new GameObject(key).transform;
                    par.SetParent(root, false);
                }
                count.TryGetValue(key, out int idx);
                count[key] = idx + 1;
                string uid = key + idx;
                var pos = new Vector3(it.x, it.y, it.z);
                var rot = Quaternion.Euler(it.pitch, it.yaw, it.roll);
                if (key == "sell")
                {
                    Chute(par, it, pos, rot, uid);
                    continue;
                }
                if (key == "glow" && it.m == "Light")
                {
                    // a light with nothing to see (campfires, the cove's grotto, one per cluster of cave crystals)
                    var lg = new GameObject("Light " + idx) { layer = 9 };
                    lg.transform.SetParent(par, false);
                    lg.transform.position = pos;
                    ColorUtility.TryParseHtmlString("#" + it.G("col", "ffb060"), out var lcol);
                    Lamp(lg.transform, new Vector3(0, it.F("ly", 1), 0), lcol, it.F("light", 3), it.F("range", 9));
                    continue;
                }
                var g = Put(it.m, par, pos, rot, it.s);
                g.name = it.m + " " + idx;
                T I<T>()
                    where T : Interactable
                {
                    var c = g.AddComponent<T>();
                    c.uid = uid;
                    return c;
                }
                switch (key)
                {
                case "barn":
                    Solid(g, false);
                    Static(g);
                    if (it.m == "Shed") g.AddComponent<Interior>().air = mats["RoomAir"]; // indoor light, beams, door glow
                    break;
                case "sign":
                    Box(g);
                    Static(g, 8);
                    break;
                case "solid":
                    if (it.m.StartsWith("Hay") || it.m.StartsWith("Fence") || it.m == "Hedge" || it.m == "Barrel" || it.m == "Slab")
                        Box(g);
                    else
                        Solid(g, true);
                    Static(g);
                    break;
                case "deco":
                    if (it.m == "StoneWall") Box(g);
                    Static(g, it.m == "StoneWall" ? 9 : 8, it.m != "KerbStones"); // kerb stones sit in the ground: no shadow worth drawing
                    if (it.y < -15 && it.m.StartsWith("Crystal")) Lamp(g.transform, new Vector3(0, 1.3f, 0), new Color(.72f, .42f, 1), 5, 11);
                    if (it.y < -15 && it.m == "GlowShroom") Lamp(g.transform, new Vector3(0, .8f, 0), new Color(.25f, 1, .85f), 4, 8);
                    break;
                case "rail":
                    Static(g, 9);
                    break;
                case "tree":
                {
                    var c = g.AddComponent<CapsuleCollider>();
                    c.radius = .42f;
                    c.height = 6;
                    c.center = Vector3.up * 3;
                    Static(g);
                    break;
                }
                case "cliff":
                    Solid(g, false);
                    Static(g);
                    break;
                case "far":
                    Static(g);
                    break;
                case "windmill":
                    Solid(g, true);
                    g.AddComponent<Spinner>();
                    break;
                case "lamp":
                    Static(g, 8, false);
                    Lamp(g.transform, new Vector3(0, .1f, .35f), new Color(1, .84f, .62f), 2.2f, 8);
                    break;
                case "lantern":
                    Box(g);
                    Static(g, 9);
                    Lamp(g.transform, new Vector3(0, 2.5f, 1.05f), new Color(1, .80f, .55f), it.F("bright") > 0 ? 12 : 3,
                         it.F("bright") > 0 ? 26 : 10);
                    break;
                case "shop":
                case "pickup":
                {
                    Box(g, .35f, true);
                    var t = I<ToolShop>();
                    t.tool = it.G("tool");
                    t.price = (int)it.F("price");
                    shops.Add(t);
                    break;
                }
                case "price":
                    tags[it.G("tool")] = g;
                    break;
                case "shelf":
                    Static(g, 8);
                    if (it.m == "BobbleShelf") // lane P4: the base cabinet stops the player; the bobbleheads above stay in reach
                    {
                        var bc = g.AddComponent<BoxCollider>();
                        bc.center = new Vector3(0, .2f, 0);
                        bc.size = new Vector3(2.3f, .4f, .46f);
                    }
                    break;
                case "rescue":
                    Box(g);
                    I<RescueLever>();
                    break;
                case "keyped":
                {
                    Solid(g, true);
                    var k = I<KeyPedestal>();
                    k.field = (int)it.F("field");
                    k.reward = it.G("reward", "key");
                    k.gate = (int)it.F("gate");
                    break;
                }
                case "chest":
                    Box(g);
                    I<Chest>().coins = it.F("coins");
                    break;
                case "coins":
                    I<CoinPile>().coins = it.F("coins", 5);
                    break;
                case "target":
                    Hull(g, "Bull");
                    Hull(g, "Balloon");
                    I<Target>();
                    break;
                case "giant":
                {
                    var c = g.AddComponent<SphereCollider>();
                    var b = LocalBounds(g);
                    c.radius = b.size.x * .34f;
                    c.center = new Vector3(0, b.max.y * .1f, 0);
                    I<GiantBeet>();
                    break;
                }
                case "stone":
                    Solid(g, true);
                    I<StandingStone>().id = (int)it.F("id");
                    break;
                case "pylon":
                    Solid(g, true);
                    I<SoulPylon>().id = (int)it.F("id");
                    break;
                case "juice":
                    Box(g, .5f, true);
                    I<Juice>();
                    break;
                case "fountain":
                    Solid(g, true);
                    I<Fountain>().buff = it.G("buff");
                    break;
                case "gate":
                {
                    Solid(g, false);
                    var ga = I<Gate>();
                    ga.zone = (int)it.F("zone");
                    ga.wall = Blocker(g, new Vector3(0, 18, 0), new Vector3(9, 40, .4f));
                    break;
                }
                case "robot":
                {
                    var c = g.AddComponent<CapsuleCollider>();
                    c.center = new Vector3(0, .55f, 0);
                    c.height = 1.15f;
                    c.radius = .42f;
                    var r = I<Robot>();
                    r.type = (RobotType)Enum.Parse(typeof(RobotType), it.G("type"));
                    r.cost = (int)it.F("cost");
                    var pr = Parts.Find(g.transform, "Propeller");
                    if (pr) pr.gameObject.SetActive(false);
                    break;
                }
                case "elevator":
                {
                    Solid(g, false);
                    var e = I<Elevator>();
                    e.to = it.G("to");
                    e.fix = (int)it.F("fix");
                    bool top = e.to == "cave";
                    var cage = Put("Cage", g.transform, pos, rot);
                    void Wall(float x, float y, float z, float sx, float sy, float sz)
                    {
                        var b = cage.AddComponent<BoxCollider>();
                        b.center = new Vector3(x, y, z);
                        b.size = new Vector3(sx, sy, sz);
                    }
                    Wall(0, -.04f, 0, 2.4f, .16f, 2.4f);
                    Wall(-1.2f, 1.3f, 0, .1f, 2.6f, 2.4f);
                    Wall(1.2f, 1.3f, 0, .1f, 2.6f, 2.4f);
                    Wall(0, 1.3f, -1.2f, 2.4f, 2.6f, .1f);
                    Lamp(cage.transform, new Vector3(0, 2.2f, 0), new Color(1, .78f, .5f), 3.2f, 7);
                    e.cage = cage.transform;
                    e.away = top ? -9.6f : 17; // the Underroot roof is about 17 m over the rails
                    e.pulley = top ? 5.15f : 26;
                    if (top)
                    {
                        var shaft = Put("Shaft", g.transform, pos, rot);
                        Solid(shaft, false);
                        Static(shaft, 0, false);
                    }
                    break;
                }
                // ---- pickups and collectables (Scripts/Pickups) ----
                case "bobble":
                    Box(g, .3f, true);
                    I<Bobble>().id = (int)it.F("id");
                    break;
                case "bobbleslot":
                {
                    // the shelf copy appears once its bobblehead is found
                    int id = (int)it.F("id");
                    GameObject d = g;
                    if (!it.m.StartsWith("Bobble_"))
                    {
                        Static(g, 8);
                        var bob = items.FirstOrDefault(i => i.k == "bobble" && (int)i.F("id") == id);
                        string n = Collect.Bobbles[Mathf.Clamp(id, 0, Collect.Bobbles.Length - 1)];
                        d = Put(bob != null ? bob.m : "Bobble_" + string.Concat(n.Split(' ').Select(w => char.ToUpper(w[0]) + w.Substring(1))),
                                par, pos + Vector3.up * .05f, rot, it.F("scale", 1));
                    }
                    Box(d, .05f);
                    var sh = d.AddComponent<BobbleShelf>();
                    sh.uid = "bobshelf" + id;
                    sh.id = id;
                    break;
                }
                case "postcard":
                    Box(g, .35f, true);
                    I<Postcard>().id = (int)it.F("id");
                    break;
                case "tape":
                    Box(g, .35f, true);
                    I<Tape>().id = (int)it.F("id");
                    break;
                case "seed":
                    Box(g, .35f, true);
                    I<GoldenSeed>().id = (int)it.F("id");
                    break;
                case "voltcell":
                    Box(g, .35f, true);
                    I<VoltCell>().id = (int)it.F("id");
                    break;
                case "juicebox":
                    Box(g, .4f, true);
                    I<JuiceBox>().buff = it.G("buff", "giant");
                    break;
                case "seedbed":
                    Box(g);
                    I<SeedBed>().id = (int)it.F("id");
                    break;
                case "buried":
                {
                    Box(g, .5f, true);
                    var b = I<Buried>();
                    b.id = (int)it.F("id");
                    b.coins = it.F("coins", 250);
                    b.map = it.F("map") > 0;
                    if (Has("Chest")) b.chest = Put("Chest", g.transform, pos, rot, .8f).transform;
                    break;
                }
                case "snack":
                    Box(g);
                    I<Snack>();
                    break;
                case "goat":
                {
                    var c = g.AddComponent<CapsuleCollider>();
                    c.direction = 2;
                    c.center = new Vector3(0, .55f, 0);
                    c.height = 1.3f;
                    c.radius = .38f;
                    I<Goat>().id = (int)it.F("id");
                    break;
                }
                case "jukebox":
                    Box(g);
                    I<Jukebox>();
                    break;
                case "station":
                {
                    Solid(g, false);
                    var st = I<Station>();
                    st.id = (int)it.F("id");
                    st.zone = (int)it.F("zone", -1);
                    // the train runs on the station's own track (along X at z -3.75, rail top 0.22), engine towards the buffers
                    if (Has("Train")) st.train = Put("Train", g.transform, g.transform.TransformPoint(new Vector3(0, .22f, -3.75f)), rot * Quaternion.Euler(0, 90, 0)).transform;
                    break;
                }
                case "npc":
                {
                    var c = g.AddComponent<CapsuleCollider>();
                    c.center = new Vector3(0, .8f, 0);
                    c.height = 1.7f;
                    c.radius = .5f;
                    var n = I<Npc>();
                    n.id = it.G("id");
                    n.when = it.G("when");
                    break;
                }
                case "lever":
                    Solid(g, false);
                    I<BigLever>();
                    break;
                case "bridge":
                    Solid(g, false);
                    I<StormBridge>();
                    break;
                case "beetaloo":
                {
                    Solid(g, false);
                    var fg = g.AddComponent<FlagGlow>();
                    fg.part = "Lights";
                    fg.flag = "lights";
                    fg.power = 2.4f;
                    break;
                }
                case "drain":
                {
                    Solid(g, true);
                    var fg = g.AddComponent<FlagGlow>();
                    fg.flag = "lights";
                    fg.flicker = true;
                    break;
                }
                case "geyser":
                    Static(g, 8, false);
                    g.AddComponent<Geyser>();
                    break;
                case "windturbine":
                {
                    Solid(g, true);
                    var spin = g.AddComponent<Spinner>();
                    spin.part = "Rotor";
                    spin.speed = new Vector3(0, 0, 40);
                    break;
                }
                case "lighthouse":
                {
                    Solid(g, true);
                    var spin = g.AddComponent<Spinner>();
                    spin.part = "Lamp";
                    spin.speed = new Vector3(0, 60, 0);
                    var fg = g.AddComponent<FlagGlow>();
                    fg.part = "Lamp";
                    fg.night = true;
                    break;
                }
                case "waterfall":
                    Static(g, 0, false); // no collider: the passage behind the water is the way into Smuggler's Cove
                    break;
                case "prop": // set dressing you bump into: a box stops you; culled with the small things (far=1: the bigger ones)
                    Box(g);
                    Static(g, it.F("far") > 0 ? 9 : 8);
                    break;
                case "glow": // glowing dressing (cave crystals and mushrooms): seen from further off, lit per cluster by a "Light"
                    Static(g, 9, false);
                    break;
                case "stream": // the waterfall's stream, made by world.py in world space
                    Static(g, 0, false);
                    break;
                case "ship":
                case "seedcounter":
                case "":
                    Solid(g, it.m.StartsWith("Sign"));
                    Static(g);
                    break;
                default:
                    Debug.LogWarning("BEETS kind? " + key);
                    break;
                }
                Cull(g, key, farItems);
            }
            root.gameObject.AddComponent<FarDraw>().items = farItems.ToArray();
            foreach (var s in shops)
                if (tags.TryGetValue(s.tool, out var tag)) s.tag3d = tag;

            var meta = WorldData.I.Meta;
            var bar = new GameObject("Barriers").transform;
            bar.SetParent(root, false);
            foreach (var b in meta.barriers)
            {
                var a = new Vector3(b.ax, 0, b.az);
                var c = new Vector3(b.bx, 0, b.bz);
                var g = new GameObject("Barrier");
                g.transform.SetParent(bar);
                g.transform.position = (a + c) / 2 + Vector3.up * 14;
                g.transform.rotation = Quaternion.LookRotation(c - a);
                g.layer = 2;
                g.AddComponent<BoxCollider>().size = new Vector3(.5f, 40, (c - a).magnitude + .5f);
            }
            var w = GameObject.CreatePrimitive(PrimitiveType.Plane);
            w.name = "Sea";
            Object.DestroyImmediate(w.GetComponent<Collider>());
            w.transform.SetParent(root);
            // the sea runs past the far plane on every side of the island, whatever its size
            var wd = WorldData.I;
            w.transform.position = new Vector3(wd.X0 + wd.W / 2f, .25f, wd.Z0 + wd.H / 2f);
            w.transform.localScale = Vector3.one * ((Mathf.Max(wd.W, wd.H) + 2600) / 10f);
            var wr = w.GetComponent<Renderer>();
            wr.sharedMaterial = mats["Water"];
            wr.shadowCastingMode = ShadowCastingMode.Off;

            // light, sky and post-processing
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.transform.rotation = Quaternion.Euler(47, -38, 0); // DayNight moves it from here
            sun.color = new Color(1, .95f, .84f);
            sun.intensity = 1.5f;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = .86f;
            sun.shadowNormalBias = .5f;
            RenderSettings.sun = sun;
            RenderSettings.skybox = mats["Sky"];
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            var vol = new GameObject("Post").AddComponent<Volume>();
            vol.isGlobal = true;
            vol.sharedProfile = Profile();
            vol.gameObject.AddComponent<Post>(); // area grade, lightning, cutscene depth of field
            var envGo = new GameObject("Environment");
            envGo.AddComponent<DayNight>();
            envGo.AddComponent<Weather>();
            var env = envGo.AddComponent<Env>();
            envGo.AddComponent<Lamps>(); // lit windows, light spilling from buildings, flickering flames
            env.sun = sun;
            env.noise = Tex("Textures/Noise");

            // systems
            var sys = new GameObject("Game");
            var beets = sys.AddComponent<BeetWorld>();
            beets.lod0 = MeshOf("Beet_LOD0");
            beets.lod1 = MeshOf("Beet_LOD1");
            beets.lod2 = MeshOf("Beet_LOD2");
            beets.lod3 = MeshOf("Beet_LOD3");
            beets.material = mats["BeetPlants"];
            var grass = sys.AddComponent<GrassField>();
            GrassField.Layer L(string m, string mat, float per, float dist, float lo, float hi, float patch) =>
                new GrassField.Layer { mesh = MeshOf(m), mat = mats[mat], perM2 = per,  dist = dist,
                                       min = lo,         max = hi,        patch = patch };
            // made in code (PlantMeshes), on some ground (GrassField.Where), from some quality up, in some areas (bit zone+1)
            GrassField.Layer P(string make, string mat, GrassField.Where w, float per, float dist, float lo, float hi, float patch,
                               float minQ, int zones = 0, bool flat = false) =>
                new GrassField.Layer { make = make, mat = mats[mat], where = w, perM2 = per, dist = dist, min = lo, max = hi,
                                       patch = patch, minQ = minQ, zones = zones, flat = flat };
            const int prairie = 1 << 2, shore = 1 << 6 | 1 << 11, pines = 1 << 7 | 1 << 12;
            GrassField.Layer Q(GrassField.Layer x, float minQ, float maxQ = 9, GrassField.Where w = GrassField.Where.Meadow)
            {
                x.minQ = minQ;
                x.maxQ = maxQ;
                x.where = w;
                return x;
            }
            grass.layers = new[] { L("Grass", "GrassPlants", 5.5f, 46, .8f, 1.35f, 0),
                                   L("GrassTall", "GrassPlants", 1.6f, 42, .8f, 1.3f, .5f),
                                   // Low: flowers sprinkled thinly; Medium and up: wildflowers in drifts
                                   Q(L("FlowerWhite", "FlowerPlants", .5f, 55, .8f, 1.3f, .55f), 0, .5f),
                                   Q(L("FlowerPink", "FlowerPlants", .5f, 55, .8f, 1.3f, .58f), 0, .5f),
                                   Q(L("FlowerBlue", "FlowerPlants", .5f, 55, .8f, 1.3f, .58f), 0, .5f),
                                   Q(L("FlowerWhite", "FlowerPlants", 1.1f, 55, .8f, 1.3f, .64f), .65f),
                                   Q(L("FlowerPink", "FlowerPlants", 1f, 55, .8f, 1.3f, .67f), .65f),
                                   Q(L("FlowerBlue", "FlowerPlants", 1f, 55, .8f, 1.3f, .67f), .65f),
                                   // Medium and up: long grass going to seed round fields and paths, clover, buttercups,
                                   // Prairie poppies, clods in the fields, leaves and needles under the trees
                                   Q(L("GrassTall", "GrassPlants", 1.6f, 34, .7f, 1.1f, 0), .65f, 9, GrassField.Where.Edge),
                                   P("Seeds", "GrassPlants", GrassField.Where.Edge, .9f, 34, .75f, 1.1f, 0, .65f),
                                   P("Seeds", "GrassPlants", GrassField.Where.Meadow, .3f, 32, .8f, 1.2f, .5f, .65f),
                                   P("Clover", "FlowerPlants", GrassField.Where.Meadow, 1.4f, 16, .8f, 1.3f, .52f, .65f),
                                   P("Buttercup", "FlowerPlants", GrassField.Where.Meadow, .9f, 36, .8f, 1.25f, .63f, .65f),
                                   P("Poppy", "FlowerPlants", GrassField.Where.Meadow, 1.1f, 42, .85f, 1.2f, .64f, .65f, prairie),
                                   P("Clods", "GroundPlants", GrassField.Where.Field, .7f, 20, .7f, 1.3f, 0, .65f, 0, true),
                                   P("Litter", "GroundPlants", GrassField.Where.Under, 1.3f, 30, .8f, 1.2f, 0, .65f, ~(pines | shore), true),
                                   P("Needles", "GroundPlants", GrassField.Where.Under, 2f, 30, .8f, 1.2f, 0, .65f, pines, true),
                                   // High and up: a thicker sward close by, pebbles on paths and in the grass, shells on the beaches
                                   Q(L("Grass", "GrassPlants", 3f, 16, .75f, 1.25f, 0), .9f),
                                   P("Pebbles", "GroundPlants", GrassField.Where.Bare, .22f, 28, .7f, 1.4f, .35f, .9f, 0, true),
                                   P("Pebbles", "GroundPlants", GrassField.Where.Meadow, .04f, 28, .7f, 1.3f, .45f, .9f, 0, true),
                                   P("Shells", "GroundPlants", GrassField.Where.Bare, .3f, 26, .8f, 1.3f, .3f, .9f, shore, true) };
            sys.AddComponent<Game>();
            sys.AddComponent<Sfx>();
            sys.AddComponent<Fx>();
            sys.AddComponent<WaterLife>(); // mist, spray and sound at the waterfall, glints at the frozen fall (lane H)
            sys.AddComponent<Cine>();
            var refs = sys.AddComponent<Refs>();
            foreach (var n in new[] { "Crate",     "Mandrake", "BoomBeet",     "GiantBeet",      "Key",
                                      "Propeller", "Grenade",  "Boomerang",    "Plane",          "Drone",
                                      "Radio",     "Hand",     "Pitchfork",    "Rake",           "Vacuum",
                                      "Launcher",  "Beacon",   "RobotPlucker", "RobotCollector", "RobotHauler",
                                      "Grip" })
                refs.prefabs.Add(Model(n));
            // the sequel's tools and what they spawn; until the art exists the game stands a crate in (Refs.Make)
            foreach (var n in new[] { "ZapHoe", "GustFan", "Scythe", "Lasso", "Magnet", "WaterCannon", "MoleBot", "Mole", "BoomBox",
                                      "TornadoJar", "Tornado", "Pogo", "Tractor", "ThunderRod", "RobotDrone" })
                if (Has(n)) refs.prefabs.Add(Model(n));
            refs.materials = mats.Values.Where(m => m.name.StartsWith("FX_")).ToList();
            var pl = new GameObject("Player") { layer = 2 };
            var cc = pl.AddComponent<CharacterController>();
            cc.height = 1.8f;
            cc.radius = .34f;
            cc.center = new Vector3(0, .92f, 0);
            cc.stepOffset = .45f;
            cc.slopeLimit = 52;
            cc.skinWidth = .04f;
            var p = pl.AddComponent<Player>();
            var sp = meta.spawn;
            pl.transform.position = WorldData.I.OnGround(sp.x, sp.z);
            var cam = new GameObject("Camera") { tag = "MainCamera" }.AddComponent<Camera>();
            cam.transform.SetParent(pl.transform, false);
            cam.transform.localPosition = Vector3.up * 1.62f;
            cam.nearClipPlane = .05f;
            cam.farClipPlane = 1000; // Settings trims it by graphics quality; the haze is solid by then
            cam.fieldOfView = 72;
            cam.gameObject.AddComponent<AudioListener>();
            var dist = new float[32];
            dist[8] = 75;
            dist[9] = 150;
            // 10-12 (static scenery) stay 0 here: LayerCull sets them from the air only, from Settings' tier table
            p.cam = cam;
            var lc = cam.gameObject.AddComponent<LayerCull>();
            lc.distances = dist;
            var ud = cam.GetUniversalAdditionalCameraData();
            ud.renderPostProcessing = true;
            ud.antialiasing = AntialiasingMode.None;
            ud.requiresDepthTexture = true;
            var bag = new GameObject("Bag").transform;
            bag.SetParent(pl.transform, false);
            bag.localPosition = new Vector3(.22f, .85f, .25f);
            p.bag = bag;
            p.belt = pl.AddComponent<ToolBelt>();
            var ps = AssetDatabase.LoadAssetAtPath<PanelSettings>("Assets/UI/Panel.asset");
            if (!ps)
            {
                ps = ScriptableObject.CreateInstance<PanelSettings>();
                AssetDatabase.CreateAsset(ps, "Assets/UI/Panel.asset");
            }
            ps.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/UI/Theme.tss");
            ps.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            ps.referenceResolution = new Vector2Int(1920, 1080);
            ps.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight;
            ps.match = .6f;
            ps.textSettings = ButtonPictures();
            EditorUtility.SetDirty(ps);
            var ui = new GameObject("UI");
            ui.AddComponent<UIDocument>().panelSettings = ps;
            ui.AddComponent<Hud>();
            ui.AddComponent<Menus>();
            ui.AddComponent<Tips>();
            ui.AddComponent<TouchPad>();
            sys.AddComponent<AutoTest>();
            Directory.CreateDirectory("Assets/Scenes");
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
        }
        [Serializable]
        class Sheet
        {
            [Serializable]
            public class R
            {
                public string name;
                public int x, y, w, h;
            }
            public R[] rects;
        }
        /// <summary>Lets text show pictures of keys and controller buttons, drawn by blender/buttons.py.</summary>
        static PanelTextSettings ButtonPictures()
        {
            const string png = "Assets/UI/Buttons.png", at = "Assets/UI/Buttons.asset", st = "Assets/UI/Text.asset";
            var im = (TextureImporter)AssetImporter.GetAtPath(png);
            string was = EditorJsonUtility.ToJson(im);
            im.alphaIsTransparency = im.mipmapEnabled = true;
            im.wrapMode = TextureWrapMode.Clamp;
            im.npotScale = TextureImporterNPOTScale.None;
            im.textureCompression = TextureImporterCompression.Uncompressed;
            im.maxTextureSize = 2048;
            if (EditorJsonUtility.ToJson(im) != was) im.SaveAndReimport();
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(png);
            var a = AssetDatabase.LoadAssetAtPath<SpriteAsset>(at);
            if (!a)
            {
                a = ScriptableObject.CreateInstance<SpriteAsset>();
                AssetDatabase.CreateAsset(a, at);
            }
            void Set(string n, object v)
            {
                const BindingFlags F = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
                for (var t = typeof(SpriteAsset); t != null; t = t.BaseType)
                    if (t.GetProperty(n, F | BindingFlags.DeclaredOnly) is PropertyInfo p && p.GetSetMethod(true) != null)
                    {
                        p.GetSetMethod(true).Invoke(a, new[] { v });
                        return;
                    }
                throw new Exception("no setter " + n);
            }
            var face = new FaceInfo { pointSize = 86, scale = 1, lineHeight = 100, ascentLine = 80, descentLine = -24, capLine = 58, baseline = 0 };
            var glyphs = new List<SpriteGlyph>();
            var chars = new List<SpriteCharacter>();
            foreach (var r in JsonUtility.FromJson<Sheet>(File.ReadAllText("Assets/UI/Buttons.json")).rects)
            {
                var g = new SpriteGlyph((uint)glyphs.Count, new GlyphMetrics(r.w, r.h, 7, 95, r.w + 14), new GlyphRect(r.x, r.y, r.w, r.h), 1, 0);
                glyphs.Add(g);
                chars.Add(new SpriteCharacter(0xFFFE, g) { name = r.name, scale = 1 });
            }
            Set("version", "1.1.0");
            Set("faceInfo", face);
            Set("spriteSheet", tex);
            Set("spriteGlyphTable", glyphs);
            Set("spriteCharacterTable", chars);
            var m = AssetDatabase.LoadAllAssetsAtPath(at).OfType<Material>().FirstOrDefault();
            if (!m)
            {
                m = new Material(Shader.Find("Text/Sprite") ? Shader.Find("Text/Sprite") : Shader.Find("Hidden/TextCore/Sprite")) { name = "Buttons" };
                AssetDatabase.AddObjectToAsset(m, a);
            }
            m.SetTexture("_MainTex", tex);
            Set("material", m);
            a.UpdateLookupTables();
            EditorUtility.SetDirty(a);
            var s = AssetDatabase.LoadAssetAtPath<PanelTextSettings>(st);
            if (!s)
            {
                s = ScriptableObject.CreateInstance<PanelTextSettings>();
                AssetDatabase.CreateAsset(s, st);
            }
            s.defaultSpriteAsset = a;
            EditorUtility.SetDirty(s);
            return s;
        }
        static void WorldLoad()
        {
            typeof(WorldData).GetProperty("I").SetValue(null, null);
            WorldData.Load();
        }
        static void Chute(Transform par, Item it, Vector3 pos, Quaternion rot, string uid)
        {
            var g = new GameObject("Chute " + uid);
            g.transform.SetParent(par);
            g.transform.SetPositionAndRotation(pos, rot);
            var s = g.AddComponent<SellChute>();
            s.uid = uid;
            s.cost = (int)it.F("cost");
            s.zone = (int)it.F("zone");
            s.openModel = Put("SellChute", g.transform, pos, rot);
            s.lockedModel = Put("SellChuteLocked", g.transform, pos, rot);
            var b = LocalBounds(s.openModel);
            var c = g.AddComponent<BoxCollider>();
            c.center = b.center;
            c.size = b.size;
            if (s.cost == 0)
                s.lockedModel.SetActive(false);
            else
                s.openModel.SetActive(false);
        }
        static VolumeProfile Profile()
        {
            const string path = "Assets/Settings/Farm.asset";
            var p = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (!p)
            {
                p = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(p, path);
            }
            T Get<T>()
                where T : VolumeComponent
            {
                if (!p.TryGet(out T c))
                {
                    c = p.Add<T>();
                    AssetDatabase.AddObjectToAsset(c, p);
                }
                return c;
            }
            var b = Get<Bloom>();
            b.threshold.Override(1.0f);
            b.intensity.Override(.55f);
            b.scatter.Override(.68f);
            b.tint.Override(new Color(1, .94f, .86f));
            b.highQualityFiltering.Override(false);
            Get<Tonemapping>().mode.Override(TonemappingMode.ACES);
            // Post's grade volume overrides these every frame; they are the look if it is missing
            var c = Get<ColorAdjustments>();
            c.postExposure.Override(.5f);
            c.contrast.Override(8);
            c.saturation.Override(16);
            var v = Get<Vignette>();
            v.intensity.Override(.2f);
            v.smoothness.Override(.45f);
            EditorUtility.SetDirty(p);
            return p;
        }
    }
}
