using System;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;
#if UNITY_IOS
using System.IO;
using UnityEditor.Callbacks;
using UnityEditor.iOS.Xcode;
#endif

namespace Beets.EditorTools
{
    /// <summary>What an iPhone, an iPad and an Android phone or handheld need to know about the game.</summary>
    public static class Phone
    {
        public static void Settings()
        {
            PlayerSettings.enableFrameTimingStats = true; // Pace watches these
            PlayerSettings.accelerometerFrequency = 0;
            PlayerSettings.iOS.buildNumber = Environment.GetEnvironmentVariable("BEETS_BUILD") ?? "1";
            PlayerSettings.iOS.requiresFullScreen = false;
            PlayerSettings.iOS.hideHomeButton = false;
            PlayerSettings.iOS.deferSystemGesturesMode = UnityEngine.iOS.SystemGestureDeferMode.All; // thumbs are near the edges
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = true;
            Msaa();
            var logo = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Resources/Icons/logo.png");
            PlayerSettings.iOS.SetiPhoneLaunchScreenType(iOSLaunchScreenType.ImageAndBackgroundRelative);
            PlayerSettings.iOS.SetiPadLaunchScreenType(iOSLaunchScreenType.ImageAndBackgroundRelative);
            foreach (iOSLaunchScreenImageType t in Enum.GetValues(typeof(iOSLaunchScreenImageType))) PlayerSettings.iOS.SetLaunchScreenImage(logo, t);
            var so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
            foreach (string n in new[] { "iOSLaunchScreen", "iOSLaunchScreeniPad" })
            {
                if (so.FindProperty(n + "BackgroundColor") is SerializedProperty c) c.colorValue = new Color32(42, 8, 24, 255);
                if (so.FindProperty(n + "FillPct") is SerializedProperty f) f.floatValue = 44;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
        }
        /// <summary>What an Android phone, tablet or handheld needs to know about the game. Played sideways, like an iPhone.</summary>
        public static void Android()
        {
            PlayerSettings.enableFrameTimingStats = true; // Pace watches these
            var v = new Version(PlayerSettings.bundleVersion); // 1.0.2 is 10002, so every release installs over the one before
            PlayerSettings.Android.bundleVersionCode = v.Major * 10000 + v.Minor * 100 + Math.Max(0, v.Build);
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.SetIl2CppCompilerConfiguration(NamedBuildTarget.Android, Il2CppCompilerConfiguration.Release);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64; // every 64-bit phone and handheld
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLES3 });
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.Android.startInFullscreen = true;
            PlayerSettings.Android.renderOutsideSafeArea = true; // the touch buttons keep to Screen.safeArea (Deck.Safe)
            PlayerSettings.Android.androidIsGame = true;
            Msaa();
        }
        static void Msaa()
        {
            int level = QualitySettings.GetQualityLevel();
            for (int i = 0; i < QualitySettings.names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                QualitySettings.antiAliasing = 4; // the same as the pipeline, or the first frame fails
            }
            QualitySettings.SetQualityLevel(level, false);
        }
#if UNITY_IOS
        [PostProcessBuild(50)]
        static void Plist(BuildTarget target, string path)
        {
            if (target != BuildTarget.iOS) return;
            string file = Path.Combine(path, "Info.plist");
            var doc = new PlistDocument();
            doc.ReadFromFile(file);
            var p = doc.root;
            p.SetBoolean("GCSupportsControllerUserInteraction", true);
            p.CreateArray("GCSupportedGameControllers").AddDict().SetString("ProfileName", "ExtendedGamepad");
            p.SetBoolean("GCSupportsGameMode", true);
            p.SetString("LSApplicationCategoryType", "public.app-category.games");
            p.SetBoolean("UIApplicationSupportsIndirectInputEvents", true); // a mouse or trackpad on an iPad
            p.SetBoolean("ITSAppUsesNonExemptEncryption", false);
            p.SetBoolean("CADisableMinimumFrameDurationOnPhone", true); // allows 120 frames a second
            p.SetBoolean("UIRequiresFullScreen", false);
            void Turns(string key, params string[] ways)
            {
                var a = p.CreateArray(key);
                foreach (string w in ways) a.AddString("UIInterfaceOrientation" + w);
            }
            Turns("UISupportedInterfaceOrientations", "LandscapeRight", "LandscapeLeft");
            Turns("UISupportedInterfaceOrientations~ipad", "LandscapeRight", "LandscapeLeft", "Portrait", "PortraitUpsideDown");
            doc.WriteToFile(file);
        }
#endif
    }
}
