using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine.Experimental.Rendering;

namespace Beets.EditorTools
{
    /// <summary>
    /// Lane P (frame pacing), applied to every player build so BeetsBuild needs no change:
    /// ProMotion iPhones and iPads stay at 60 fps unless the app opts in (the Settings "Frame rate: 120" did nothing
    /// without it), and frame timing stats let Pace and the dev trace read the GPU's frame time in release builds.
    /// </summary>
    class PaceBuild : IPreprocessBuildWithReport, IPostprocessBuildWithReport
    {
        /// <summary>Lane Q: a development Mac player (BEETS_OUT/Dev/...) that logs every shader compile, for naming
        /// first-use stalls ("-trace" labels them) and recording pipeline states ("-trace -gsc" writes trace.graphicsstate,
        /// which goes to StreamingAssets/pso/Metal_q&lt;tier&gt;_m&lt;msaa&gt;.graphicsstate). Same settings as BeetsBuild.Mac.</summary>
        [MenuItem("Beets/3. Build/Mac (development, shader log)")]
        public static void MacDev()
        {
            const BuildTarget t = BuildTarget.StandaloneOSX;
            bool log = UnityEngine.Rendering.GraphicsSettings.logWhenShaderIsCompiled;
            UnityEngine.Rendering.GraphicsSettings.logWhenShaderIsCompiled = true;
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            typeof(PlayerSettings).GetMethod("SetBatchingForPlatform", System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic)
                ?.Invoke(null, new object[] { t, 0, 0 });
            string dir = System.Environment.GetEnvironmentVariable("BEETS_OUT") ?? "../build";
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { "Assets/Scenes/Farm.unity" }, locationPathName = System.IO.Path.Combine(dir, "Dev/Quadrillion Beets 2.app"),
                target = t, targetGroup = BuildTargetGroup.Standalone, options = BuildOptions.Development
            });
            UnityEngine.Rendering.GraphicsSettings.logWhenShaderIsCompiled = log;
            UnityEngine.Debug.Log($"BEETS build dev {r.summary.result} {r.summary.totalSize / 1048576} MB, {r.summary.totalErrors} errors");
            if (r.summary.result != BuildResult.Succeeded && UnityEngine.Application.isBatchMode) EditorApplication.Exit(3);
        }

        public int callbackOrder => 0;
        /// <summary>Lane Q: merge recordings into one pipeline-state file (e.g. a cutscene run into a tier's route run):
        /// -executeMethod Beets.EditorTools.PaceBuild.MergePso -pso &lt;dest&gt; &lt;src&gt;... (dest is read too if it exists).
        /// Run it without -nographics: the shaders are looked up on the graphics device the recording was made on.</summary>
        public static void MergePso()
        {
            var a = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(a, "-pso");
            if (i < 0 || i + 2 >= a.Length) throw new System.ArgumentException("-pso <dest> <src>...");
            string dest = a[i + 1];
            var to = System.IO.File.Exists(dest) ? new GraphicsStateCollection(dest) : new GraphicsStateCollection();
            var vs = new System.Collections.Generic.List<GraphicsStateCollection.ShaderVariant>();
            var st = new System.Collections.Generic.List<GraphicsStateCollection.GraphicsState>();
            for (int k = i + 2; k < a.Length && !a[k].StartsWith("-"); k++)
            {
                var from = new GraphicsStateCollection(a[k]);
                vs.Clear();
                from.GetVariants(vs);
                foreach (var v in vs)
                {
                    if (!v.shader) continue;
                    to.AddVariant(v.shader, v.passId, v.keywords);
                    st.Clear();
                    from.GetGraphicsStatesForVariant(v, st);
                    foreach (var g in st) to.AddGraphicsStateForVariant(v, g);
                }
                UnityEngine.Debug.Log($"BEETS pso + {a[k]}: {from.variantCount} variants, {from.totalGraphicsStateCount} states");
            }
            UnityEngine.Debug.Log($"BEETS pso {dest}: {to.variantCount} variants, {to.totalGraphicsStateCount} states, saved {to.SaveToFile(dest)}");
        }
        /// <summary>Lane Z: a Mac player opened from the Finder, the Dock or Steam presents through CAMetalDisplayLink.
        /// Without it a 120 Hz ProMotion screen got frames 4, 8 and 12 ms apart, windowed and full screen (the drawable
        /// queue's vsync drifts against the panel); with it an even 8.33 ms, and "Frame rate: half" an even 16.7.
        /// It is switched on by Unity's own environment variable, set in the app's Info.plist (LSEnvironment), not by the
        /// player setting, because a display-linked player draws nothing while its window can't be seen (another app full
        /// screen, another desktop, hidden): a person's game is paused by then (Menus pauses when it loses focus), but the
        /// harness's windowed runs (the executable started directly, which LSEnvironment doesn't reach) would hang.
        /// To test the link in a harness run: UNITY_USE_METAL_DISPLAY_LINK=1 in the environment.</summary>
        public void OnPostprocessBuild(BuildReport r)
        {
            if (r.summary.platform != BuildTarget.StandaloneOSX) return;
            string app = r.summary.outputPath, plist = System.IO.Path.Combine(app, "Contents/Info.plist");
            if (!System.IO.File.Exists(plist)) return;
            string x = System.IO.File.ReadAllText(plist);
            if (x.Contains("LSEnvironment")) return;
            int end = x.LastIndexOf("</dict>", System.StringComparison.Ordinal);
            if (end < 0)
            {
                UnityEngine.Debug.LogWarning("BEETS pace: Info.plist not as expected, no display link");
                return;
            }
            x = x.Insert(end, "  <key>LSEnvironment</key>\n    <dict>\n      <key>UNITY_USE_METAL_DISPLAY_LINK</key>\n      <string>1</string>\n    </dict>\n  ");
            System.IO.File.WriteAllText(plist, x);
            // the Info.plist is part of the ad-hoc signature Unity gave the app: sign it again (a release is signed afresh)
            var p = System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo("codesign", $"--force --sign - \"{app}\"")
                                                     { UseShellExecute = false, RedirectStandardError = true });
            p?.WaitForExit(60000);
            UnityEngine.Debug.Log($"BEETS pace: display link on for Finder launches (Info.plist), re-signed {(p != null && p.ExitCode == 0 ? "ok" : "FAILED")}");
        }
        public void OnPreprocessBuild(BuildReport r)
        {
            PlayerSettings.enableFrameTimingStats = true;
            if (r.summary.platform != BuildTarget.iOS) return;
            var so = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            // "Apple ProMotion support" has no public API: set the serialized player setting
            var p = so.FindProperty("appleEnableProMotion");
            if (p == null) return;
            p.boolValue = true;
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
