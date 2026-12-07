using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>
    /// Lane P: compiles the shaders before they are needed. The first time a shader variant is drawn the graphics driver
    /// compiles it and builds its pipeline state, which stalls that frame (up to 1 s on a Mac with a cold shader cache:
    /// every player's first session, and again after each update). So in the first frame, before anything is shown: the
    /// pipeline states recorded for this graphics API and tier (StreamingAssets/pso/&lt;api&gt;_q&lt;tier&gt;_m&lt;msaa&gt;, if any)
    /// are warmed, or else a second camera, a copy of the main one drawing into the main one's own target (the screen, so
    /// the formats and MSAA are exactly the real ones; the main camera then draws over it) renders a sweep of views round
    /// every area with the beets and grass, from the air, and the lamps lit. Then always: every spawnable model and effect
    /// material on a wall, the menu blur and cutscene depth of field, and one particle from every effect.
    /// When the tier changes (new MSAA and keywords mean new pipeline states) it runs again, a view per frame, so the
    /// settings menu keeps drawing. "-noprewarm" turns it off (the -shots harness skips it unless "-prewarm").
    /// Lane Q: the recorded states warm on worker threads; start-up work is cut into ~45 ms slices behind a loading
    /// screen (logo and bar), so a cold first launch shows progress instead of a black window (batch mode: all at once).
    /// "-quality q" / "-device phone|web" are applied before the first warm, so a harness run warms only its own tier.
    /// </summary>
    [DefaultExecutionOrder(30000)]
    public class Prewarm : MonoBehaviour
    {
        static bool skip;
        static Prewarm I;
        /// <summary>Warming is under way (the loading screen is up at start-up).</summary>
        public static bool Busy => I && (I.next < I.jobs.Count || I.rec != null);
        Camera cam;
        GraphicsStateCollection rec;
        Unity.Jobs.JobHandle recJob;
        bool args = true;
        /// <summary>A tier change from the settings menu: the loading screen fades in over the menu, then the warm runs
        /// in slices behind it (one view a frame still froze the menu for seconds on a cold cache: 4.6 s in the simulator).</summary>
        bool cover;
        float coverAt;
        int tier = -1, msaa = -1, next, renders, frames;
        bool boot = true;
        float ms;
        Mesh card;
        readonly List<(Mesh m, int sub, Material mat, Matrix4x4 at)> models = new List<(Mesh, int, Material, Matrix4x4)>();
        static readonly Matrix4x4[] pair = new Matrix4x4[2];
        /// <summary>The work, in order; a null ends the frame (particles have to be simulated once before they draw).</summary>
        readonly List<System.Action> jobs = new List<System.Action>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = System.Environment.GetCommandLineArgs();
            bool has(string s) => System.Array.IndexOf(a, s) >= 0;
            skip = has("-noprewarm") || has("-shots") && !has("-prewarm");
            all = has("-prewarmall");
            if (!skip && Object.FindFirstObjectByType<Game>()) I = new GameObject("Prewarm").AddComponent<Prewarm>();
        }
        static string Arg(string n)
        {
            var a = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(a, n);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : System.Environment.GetEnvironmentVariable("BEETS" + n.Replace('-', '_'));
        }

        void Update()
        {
            var main = Camera.main;
            var ua = UniversalRenderPipeline.asset;
            if (!main || !ua || Game.I == null || Game.I.W == null) return;
            if (boot && !Application.isBatchMode && !held) Hold(main, true);
            // a window: let the main camera draw first (and URP make its pipeline for the screen's real MSAA; made
            // inside a warm view iOS logged "Attachment 0 was created with 4 samples but 1 samples were requested")
            if (boot && !Application.isBatchMode && Time.frameCount < 3)
            {
                Loading.Show(0);
                return;
            }
            if (args)
            {
                args = false;
                // the harness's tier, before the first warm (AutoTest sets the same later, which then changes nothing)
                if (Arg("-device") is string dv) Settings.Pretend = dv == "phone" ? 1 : dv == "web" ? 2 : 0;
                if (Arg("-quality") is string q && int.TryParse(q, out int qi)) Settings.Quality(qi);
                else if (Settings.Pretend != 0) Settings.Quality(Settings.Level);
            }
            // a new tier (or MSAA) means new pipeline states: warm again
            if (Settings.Level != tier || ua.msaaSampleCount != msaa)
            {
                tier = Settings.Level;
                msaa = ua.msaaSampleCount;
                Plan();
                if (!boot && !Application.isBatchMode)
                {
                    cover = true;
                    coverAt = Time.realtimeSinceStartup;
                    Loading.Show(0, true);
                }
            }
            if (next >= jobs.Count && rec == null) return;
            var sw = System.Diagnostics.Stopwatch.StartNew();
            bool rush = boot && Application.isBatchMode; // nothing to show: the harness wants it done before play
            if ((boot || cover) && !Application.isBatchMode) Loading.Show(Progress());
            if (cover && Time.realtimeSinceStartup - coverAt < .3f) return; // let it fade in over the menu first
            // lane AC: in a window, load and warm the recorded states before the first view: the prewarm camera's first
            // render (post, every pass) otherwise compiled all it drew in one 2.5 s frame on a cold Mac
            if (!tried && !rush && RecordedOnce() && rec != null)
            {
                ms += (float)sw.Elapsed.TotalMilliseconds;
                frames++;
                return;
            }
            // the recorded states compile on worker threads; the jobs below wait for them (they would compile the same)
            if (rec != null)
            {
                if (!rush && !recJob.IsCompleted)
                {
                    ms += (float)sw.Elapsed.TotalMilliseconds;
                    frames++;
                    return;
                }
                // lane AC: a few states a frame. WarmUp() made every state's shader programs on the main thread before
                // handing the rest to the workers: one 3.7 s frame on a cold Mac. The slice grows while warming is cheap
                // (a warm cache) and shrinks to ~30 ms of main-thread work when it compiles.
                if (!rush && asked < rec.totalGraphicsStateCount)
                {
                    recJob.Complete();
                    double t0 = sw.Elapsed.TotalMilliseconds;
                    recJob = rec.WarmUpProgressively(slice);
                    asked += slice;
                    Unity.Jobs.JobHandle.ScheduleBatchedJobs();
                    double took = sw.Elapsed.TotalMilliseconds - t0;
                    slice = Mathf.Clamp((int)(slice * 30 / System.Math.Max(1, took)), 1, Mathf.Min(slice * 4, 64));
                    ms += (float)sw.Elapsed.TotalMilliseconds;
                    frames++;
                    return;
                }
                recJob.Complete();
                Debug.Log($"BEETS prewarm recorded {rec.variantCount} variants, {rec.totalGraphicsStateCount} states warm after {ms + sw.Elapsed.TotalMilliseconds:0} ms");
                rec = null;
                if (!rush) // the first view in a frame of its own
                {
                    ms += (float)sw.Elapsed.TotalMilliseconds;
                    frames++;
                    return;
                }
            }
            // lane AC: the grass is scattered on a worker during the load; the views below draw it, so wait for it
            if (Game.I.Grass && !Game.I.Grass.Ready)
            {
                ms += (float)sw.Elapsed.TotalMilliseconds;
                return;
            }
            Setup(main);
            // the sun shafts and ambient occlusion passes on, whatever the moment's light and height (put back below)
            bool ao = LayerCull.AoPass && LayerCull.AoPass.isActive;
            if (LayerCull.AoPass && LayerCull.Ao) LayerCull.AoPass.SetActive(true);
            float shafts = SunShafts.Power;
            SunShafts.Power = 1;
            // at start-up ~45 ms of work a frame behind the loading screen (all at once in batch mode); later one job
            // (a few views) a frame, so the settings menu keeps drawing
            for (int n = 0; next < jobs.Count && rec == null && (rush || (boot || cover ? sw.ElapsedMilliseconds < 45 : n < 1)); n++)
            {
                var j = jobs[next++];
                if (j == null) break;
                j();
                if (rec != null && rush) recJob.Complete();
            }
            SunShafts.Power = shafts;
            if (LayerCull.AoPass) LayerCull.AoPass.SetActive(ao);
            ms += (float)sw.Elapsed.TotalMilliseconds;
            frames++;
            if (next < jobs.Count || rec != null) return;
            Debug.Log($"BEETS prewarm tier {tier} msaa {msaa}: {ms:0} ms, {renders} views over {frames} frames" +
                      (boot ? $", ready {Time.realtimeSinceStartup:0.0} s after launch" : ""));
            FrameTrace.Note($"prewarm {ms:0}ms");
            if (boot) Hold(main, false);
            if (boot || cover) Loading.Hide();
            boot = cover = false;
        }
        /// <summary>0..1 for the loading bar: the recorded states by count, then the jobs.</summary>
        float Progress()
        {
            float j = jobs.Count > 0 ? (float)next / jobs.Count : 0;
            if (rec != null) return .85f * Mathf.Clamp01((float)rec.completedWarmupCount / Mathf.Max(1, rec.totalGraphicsStateCount));
            return recorded ? .85f + .15f * j : j;
        }
        bool recorded;
        int asked, slice = 1;

        /// <summary>Lane AC: at start-up (a window) the main camera only clears while the loading screen covers it. Its
        /// first draw of the island compiled every shader it saw on the main thread, cold: a 3.2 s first frame. The warm
        /// (recorded states, then the views) makes them in slices; the camera draws the island again when it is done.
        /// It still draws (cleared, to the screen), so URP makes its targets for the screen's real MSAA first.</summary>
        bool held;
        int heldMask;
        CameraClearFlags heldClear;
        Color heldBg;
        bool heldPost;
        Camera heldCam;
        void Hold(Camera main, bool on)
        {
            if (on == held) return;
            if (on)
            {
                var u = main.GetComponent<UniversalAdditionalCameraData>();
                heldCam = main;
                heldMask = main.cullingMask;
                heldClear = main.clearFlags;
                heldBg = main.backgroundColor;
                heldPost = u && u.renderPostProcessing;
                main.cullingMask = 0;
                main.clearFlags = CameraClearFlags.SolidColor;
                main.backgroundColor = new Color32(34, 12, 26, 255); // the loading screen's
                if (u) u.renderPostProcessing = false;
            }
            else if (heldCam)
            {
                // only what the hold set (nothing else should have changed them meanwhile)
                if (heldCam.cullingMask == 0) heldCam.cullingMask = heldMask;
                if (heldCam.clearFlags == CameraClearFlags.SolidColor)
                {
                    heldCam.clearFlags = heldClear;
                    heldCam.backgroundColor = heldBg;
                }
                var u = heldCam.GetComponent<UniversalAdditionalCameraData>();
                if (u && !u.renderPostProcessing) u.renderPostProcessing = heldPost;
            }
            held = on;
        }
        void OnDestroy()
        {
            if (held) Hold(heldCam, false);
        }

        /// <summary>The list of work for this tier.</summary>
        void Plan()
        {
            jobs.Clear();
            next = renders = frames = 0;
            ms = 0;
            if (rec != null) recJob.Complete(); // a tier change while the last one was still warming
            rec = null;
            recorded = stale = tried = false;
            var meta = Game.I.W.Meta;
            var spawn = Ground(meta.spawn.x, meta.spawn.z);
            // a recorded collection of this machine's pipeline states warms exactly what play uses; without one (other
            // platforms and tiers), the sweep of views does it roughly
            jobs.Add(() =>
            {
                if (RecordedOnce() && !all && !stale) return;
                var G = Game.I;
                // the start of a game, with the beets and grass at every distance (near, crossfade band, far)
                cam.transform.SetPositionAndRotation(spawn + Vector3.up * 1.7f, Quaternion.Euler(8, meta.spawn.yaw, 0));
                if (G.Beets) G.Beets.Draw(cam);
                if (G.Grass) G.Grass.Draw(cam);
                Around(spawn);
                // every area (the middle of its first field), the town, the cave: a view per job, so the loading
                // bar moves even when every view compiles
                int at = Views(next, Ground(meta.hub.x, meta.hub.z));
                var seen = new HashSet<int>();
                foreach (var f in meta.fields)
                    if (seen.Add(f.zone)) at = Views(at, Ground(f.x, f.z));
                at = Views(at, new Vector3(meta.cave.x, meta.cave.y, meta.cave.z), 2);
                jobs.Insert(at++, Lamps);
                // every character up close (the sweep's views pass them at a distance, culled): taking the Prairie key
                // in the shed compiled the character shader's instanced looks (skin, eyes, leaves) for 0.5-0.75 s
                foreach (var n in Npc.All)
                    if (n && n.isActiveAndEnabled)
                    {
                        var t = n.transform;
                        var eye = t.position + Vector3.up * 1.3f + t.forward * 2.4f;
                        var r = Quaternion.LookRotation(t.position + Vector3.up * 1.1f - eye);
                        jobs.Insert(at++, () => Look(eye, r));
                        jobs.Insert(at++, () => Dark(() => Look(eye, r)));
                        // lane Z: and as it is drawn once it has blushed or shone (Npc.Looks gives its renderers a property
                        // block: out of the SRP batcher, so instanced, the probes' ambient per copy), in the sun or the dark,
                        // with a lamp near (the shed's room lights): those still compiled at the key on the web
                        var lit = t.position + t.forward * 1.2f + Vector3.up * 1.8f;
                        jobs.Insert(at++, () => Blushing(n, () => Look(eye, r)));
                        jobs.Insert(at++, () => Blushing(n, () => Dark(() => Look(eye, r))));
                        jobs.Insert(at++, () => Blushing(n, () => Lamp(() => Look(eye, r), lit)));
                        jobs.Insert(at++, () => Blushing(n, () => Dark(() => Lamp(() => Look(eye, r), lit))));
                    }
                // the sun handing over to the moon (dusk, dawn) or the cave: Env turns its shadows off and URP draws
                // with an empty shadow map, so every shader takes its _MAIN_LIGHT_SHADOWS version instead of
                // _CASCADE (1.4-2.2 s at the first dusk on the bot's route): the start, the town, every area (the wall below)
                jobs.Insert(at++, () => Dark(() =>
                {
                    cam.transform.SetPositionAndRotation(spawn + Vector3.up * 1.7f, Quaternion.Euler(8, meta.spawn.yaw, 0));
                    if (G.Beets) G.Beets.Draw(cam);
                    if (G.Grass) G.Grass.Draw(cam);
                    Around(spawn);
                }));
                at = Views(at, Ground(meta.hub.x, meta.hub.z), 1.7f, true);
                seen.Clear();
                foreach (var f in meta.fields)
                    if (seen.Add(f.zone)) at = Views(at, Ground(f.x, f.z), 1.7f, true);
                Views(at, new Vector3(meta.cave.x, meta.cave.y, meta.cave.z), 2, true);
            });
            // from here on even with a recorded file (cheap once warm; and they catch what a recording missed):
            // every material in the scene on a wall in the four lights (shadows or the empty map, occlusion on or off)
            // lane AC: the wall in parts of 48 draws, a view each (all 389 in one view held a cold frame for 1.6 s)
            Collect();
            void Walls(System.Func<System.Action, System.Action> how)
            {
                for (int k = 0; k < models.Count; k += WallPart)
                {
                    int a = k, b = Mathf.Min(models.Count, k + WallPart);
                    jobs.Add(how(() => Wall(a, b)));
                }
            }
            Walls(w => w);
            jobs.Add(Volumes);
            Walls(w => () => Dark(w));
            Walls(w => () => NoAo(w));
            Walls(w => () => Dark(() => NoAo(w)));
            // lane Z: and with a lamp beside them. On the web's renderer (forward) a nearby lamp is its own variant of
            // every shader it lights: the shed's room lights at the Prairie key (1.14 s of compiles on a cold web
            // cache), a Mandrake waking near the lamps after dusk (0.6 s: instanced characters, lamp-lit, sun shadows off)
            Walls(w => () => Lamp(w));
            Walls(w => () => Dark(() => Lamp(w)));
            // from the air, as the island fly-overs and the balloon see it: LayerCull has the occlusion off up there,
            // and with no shadow casters in reach URP draws with an empty shadow map (the arrival's fly-in)
            for (int k = 0; k < 4; k++)
            {
                var r = Quaternion.Euler(0, k * 90, 0);
                Vector3 p = new Vector3(0, 160, 0) + r * new Vector3(0, 0, -260);
                var rr = r * Quaternion.Euler(30, 0, 0);
                jobs.Add(() => NoAo(() => Look(p, rr)));
                jobs.Add(() => Dark(() => NoAo(() => Look(p, rr))));
            }
            jobs.Add(() => Fx.Prewarm(Under, true));
            jobs.Add(null);
            jobs.Add(() =>
            {
                Look(Under + new Vector3(0, 1, -6), Quaternion.identity);
                Fx.Prewarm(Under, false);
            });
        }
        /// <summary>The lamps lit, as at night: on the phones' renderer (forward) an extra light is its own shader variant.</summary>
        void Lamps()
        {
            var meta = Game.I.W.Meta;
            var lit = new List<(Light l, bool on, float i)>();
            foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (l.type != LightType.Directional && (!l.enabled || l.intensity <= 0))
                {
                    lit.Add((l, l.enabled, l.intensity));
                    l.enabled = true;
                    l.intensity = Mathf.Max(l.intensity, 1);
                }
            Around(Ground(meta.hub.x, meta.hub.z));
            foreach (var (l, on, i) in lit)
            {
                l.enabled = on;
                l.intensity = i;
            }
        }
        /// <summary>"-prewarmall": the sweep as well as the recorded states (to compare).</summary>
        static bool all;

        /// <summary>The recorded states for this graphics API and tier, from StreamingAssets/pso, warmed now.</summary>
        bool stale;
        /// <summary>The shaders' names, passes and keyword spaces, hashed. A recording made with other keywords (a
        /// lane changed a shader since) misses variants, so the sweep runs as well. FrameTrace writes it next to a
        /// recording (trace.stamp).</summary>
        public static string ShaderStamp()
        {
            var all = new List<string>();
            foreach (var sh in Resources.FindObjectsOfTypeAll<Shader>())
            {
                if (!sh || !sh.name.StartsWith("Beets") && !sh.name.Contains("Universal Render Pipeline")) continue;
                var k = sh.keywordSpace.keywordNames;
                System.Array.Sort(k, System.StringComparer.Ordinal);
                all.Add(sh.name + ":" + sh.passCount + ":" + string.Join(",", k));
            }
            all.Sort(System.StringComparer.Ordinal);
            ulong h = 1469598103934665603;
            foreach (var x in all)
                foreach (char ch in x)
                    h = (h ^ ch) * 1099511628211;
            return h.ToString("x16");
        }
        bool tried, hasRec;
        /// <summary>Recorded(), once a plan (Update may load it before the first job does).</summary>
        bool RecordedOnce()
        {
            if (!tried)
            {
                tried = true;
                hasRec = Recorded();
            }
            return hasRec;
        }
        bool Recorded()
        {
            var api = SystemInfo.graphicsDeviceType;
            if (api != GraphicsDeviceType.Metal && api != GraphicsDeviceType.Vulkan && api != GraphicsDeviceType.Direct3D12) return false;
            string f = System.IO.Path.Combine(Application.streamingAssetsPath, "pso", $"{SystemInfo.graphicsDeviceType}_q{tier}_m{msaa}.graphicsstate");
            if (!System.IO.File.Exists(f)) return false;
            var c = new GraphicsStateCollection(f);
            if (c.graphicsDeviceType != SystemInfo.graphicsDeviceType || c.variantCount == 0) return false;
            string st = System.IO.Path.ChangeExtension(f, ".stamp");
            stale = !System.IO.File.Exists(st) || System.IO.File.ReadAllText(st).Trim() != ShaderStamp();
            if (stale) Debug.Log($"BEETS prewarm: the recorded states are not for these shaders (stamp {ShaderStamp()}); sweeping as well");
            // on worker threads; Update waits for it before the next job
            rec = c;
            // the harness (batch mode) warms it all at once; a window, a slice a frame in Update
            recJob = Application.isBatchMode ? c.WarmUp() : default;
            asked = Application.isBatchMode ? c.totalGraphicsStateCount : 0;
            slice = 1;
            recorded = true;
            Debug.Log($"BEETS prewarm recorded {c.variantCount} variants, {c.totalGraphicsStateCount} states from {System.IO.Path.GetFileName(f)}");
            return true;
        }

        /// <summary>Deep under the island, where nothing the player's camera sees can show the effects being warmed.</summary>
        static readonly Vector3 Under = new Vector3(0, -600, 0);

        void Setup(Camera main)
        {
            if (!cam)
            {
                cam = new GameObject("Prewarm cam").AddComponent<Camera>();
                cam.transform.parent = transform;
                cam.enabled = false;
                cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
            }
            Card();
            // the main camera's own target (the screen; the harness's texture in batch mode): its own texture with MSAA
            // made iOS log "Attachment 0 was created with 1 samples but 2 samples were requested" for every view
            cam.CopyFrom(main);
            if (held) // the main camera's real settings, not the hold's
            {
                cam.cullingMask = heldMask;
                cam.clearFlags = heldClear;
                cam.backgroundColor = heldBg;
            }
            cam.enabled = false;
            cam.targetTexture = main.targetTexture;
            cam.layerCullDistances = main.layerCullDistances;
            cam.fieldOfView = 90;
            if (main.TryGetComponent<UniversalAdditionalCameraData>(out var a) && cam.TryGetComponent<UniversalAdditionalCameraData>(out var b))
            {
                b.renderPostProcessing = held ? heldPost : a.renderPostProcessing;
                b.antialiasing = a.antialiasing;
                b.antialiasingQuality = a.antialiasingQuality;
                b.requiresDepthTexture = a.requiresDepthTexture;
                b.requiresColorTexture = a.requiresColorTexture;
                b.renderShadows = a.renderShadows;
                b.volumeLayerMask = a.volumeLayerMask;
                b.dithering = a.dithering;
                b.stopNaN = a.stopNaN;
            }
        }

        void Look(Vector3 p, Quaternion r)
        {
            cam.transform.SetPositionAndRotation(p, r);
            cam.Render();
            renders++;
        }
        /// <summary>Four jobs at index at, a view each way round a spot at head height; returns the index after them.</summary>
        int Views(int at, Vector3 p, float up = 1.7f, bool dark = false)
        {
            for (int k = 0; k < 4; k++)
            {
                var r = Quaternion.Euler(8, k * 90, 0);
                if (dark) jobs.Insert(at++, () => Dark(() => Look(p + Vector3.up * up, r)));
                else jobs.Insert(at++, () => Look(p + Vector3.up * up, r));
            }
            return at;
        }
        /// <summary>Run a with the ambient occlusion pass off (Update turns it on for the warm), as LayerCull has it when
        /// the camera is high.</summary>
        static void NoAo(System.Action a)
        {
            var p = LayerCull.AoPass;
            if (!p || !p.isActive)
            {
                a();
                return;
            }
            p.SetActive(false);
            try
            {
                a();
            }
            finally
            {
                p.SetActive(true);
            }
        }
        /// <summary>Run a with the sun's shadows off, as Env has them at the sun/moon handover and in the cave (Env sets
        /// them again next frame).</summary>
        static void Dark(System.Action a)
        {
            var sun = RenderSettings.sun;
            if (!sun)
                foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (l.type == LightType.Directional && l.isActiveAndEnabled)
                        sun = l;
            if (!sun || sun.shadows == LightShadows.None)
            {
                a();
                return;
            }
            var was = sun.shadows;
            sun.shadows = LightShadows.None;
            try
            {
                a();
            }
            finally
            {
                sun.shadows = was;
            }
        }
        Light lamp;
        /// <summary>Lane Z: run a with a plain point light (no shadows) lit 6 m in front of the wall, so everything on
        /// the wall takes its lamp-lit variant.</summary>
        void Lamp(System.Action a, Vector3? at = null)
        {
            if (!lamp)
            {
                var g = new GameObject("Prewarm lamp") { hideFlags = HideFlags.HideAndDontSave };
                lamp = g.AddComponent<Light>();
                lamp.type = LightType.Point;
                lamp.range = 16;
                lamp.intensity = 1;
                lamp.shadows = LightShadows.None;
            }
            lamp.transform.position = at ?? Ground(Game.I.W.Meta.spawn.x, Game.I.W.Meta.spawn.z) + new Vector3(0, 1.7f, 6);
            lamp.enabled = true;
            try
            {
                a();
            }
            finally
            {
                lamp.enabled = false;
            }
        }
        static MaterialPropertyBlock block;
        static readonly List<Renderer> blushed = new List<Renderer>();
        /// <summary>Lane Z: run a with a property block on each of the character's renderers that has none (taken off after).</summary>
        static void Blushing(Npc n, System.Action a)
        {
            if (block == null)
            {
                block = new MaterialPropertyBlock(); // not empty: an empty block counts as none
                block.SetFloat("_Shine", 1);
            }
            blushed.Clear();
            if (n)
                foreach (var r in n.GetComponentsInChildren<Renderer>())
                    if (!r.HasPropertyBlock())
                    {
                        r.SetPropertyBlock(block);
                        blushed.Add(r);
                    }
            try
            {
                a();
            }
            finally
            {
                foreach (var r in blushed)
                    if (r) r.SetPropertyBlock(null);
                blushed.Clear();
            }
        }
        /// <summary>A standing view round a spot: four ways at head height.</summary>
        void Around(Vector3 p, float up = 1.7f)
        {
            for (int k = 0; k < 4; k++) Look(p + Vector3.up * up, Quaternion.Euler(8, k * 90, 0));
        }
        Vector3 Ground(float x, float z) => Game.I.W.OnGround(x, z);

        /// <summary>Each spawnable model (Refs) and each effect material, laid out on a wall 8 m ahead of a camera at the spawn.</summary>
        const int WallPart = 48;
        /// <summary>The menu blur and the cutscenes' lens with the beets and grass in view.</summary>
        void Volumes()
        {
            var at = Ground(Game.I.W.Meta.spawn.x, Game.I.W.Meta.spawn.z) + Vector3.up * 1.7f;
            // the menu blur and the cutscenes' depth of field are other versions of the post-processing shader (the
            // story's lens is made now: made at the first cutscene it compiled its passes then, 60-75 ms)
            Lens.Make();
            foreach (var v in FindObjectsByType<Volume>(FindObjectsSortMode.None))
                if (v.weight < 1 || !v.enabled)
                {
                    float w = v.weight;
                    bool on = v.enabled;
                    v.weight = 1;
                    v.enabled = true;
                    // lane Z: with the beets and grass in view. Depth of field needs the depth texture, which on the web
                    // is a depth pre-pass: the beets' and grass's own depth pass, first drawn when a stone woke (0.23 s)
                    var G = Game.I;
                    cam.transform.SetPositionAndRotation(at, Quaternion.identity);
                    if (G.Beets) G.Beets.Draw(cam);
                    if (G.Grass) G.Grass.Draw(cam);
                    Look(at, Quaternion.identity);
                    v.weight = w;
                    v.enabled = on;
                }
        }
        /// <summary>The models and effect materials (from..to of them) on a wall in front of a camera at the spawn.</summary>
        void Wall(int from, int to)
        {
            Collect();
            var at = Ground(Game.I.W.Meta.spawn.x, Game.I.W.Meta.spawn.z) + Vector3.up * 1.7f;
            var rp = new RenderParams { camera = cam, layer = 0, receiveShadows = true, shadowCastingMode = ShadowCastingMode.On };
            for (int i = from; i < to && i < models.Count; i++)
            {
                var (mesh, sub, mat, mtx) = models[i];
                rp.material = mat;
                var m = Matrix4x4.Translate(at) * mtx;
                Graphics.RenderMesh(rp, mesh, sub, m);
                // in play, repeated parts (characters' eyes, props) are drawn instanced: another variant
                if (!mat.enableInstancing) continue;
                pair[0] = m;
                pair[1] = Matrix4x4.Translate(Vector3.up * .01f) * m;
                Graphics.RenderMeshInstanced(rp, mesh, sub, pair);
            }
            Look(at, Quaternion.identity);
        }
        void Card()
        {
            if (card) return;
            card = new Mesh { name = "PrewarmCard" };
            card.SetVertices(new[] { new Vector3(-.5f, -.5f, 0), new Vector3(.5f, -.5f, 0), new Vector3(-.5f, .5f, 0), new Vector3(.5f, .5f, 0) });
            card.SetNormals(new[] { Vector3.back, Vector3.back, Vector3.back, Vector3.back });
            card.SetUVs(0, new[] { Vector2.zero, Vector2.right, Vector2.up, Vector2.one });
            card.SetTriangles(new[] { 0, 2, 1, 1, 2, 3 }, 0);
            card.RecalculateBounds();
        }
        void Collect()
        {
            if (models.Count > 0) return;
            Card(); // lane AC: Plan collects now, before the first view
            int n = 0;
            Matrix4x4 Slot(float size, float turn)
            {
                int i = n++;
                var p = new Vector3(i % 16 - 7.5f, i / 16 % 10 - 4.5f, 8 + i / 160 * .5f);
                return Matrix4x4.TRS(p, Quaternion.Euler(0, turn, 0), Vector3.one * size);
            }
            if (Refs.I)
                foreach (var pf in Refs.I.prefabs)
                {
                    if (!pf) continue;
                    var root = pf.transform.worldToLocalMatrix;
                    var parts = new List<(MeshFilter f, MeshRenderer r, Matrix4x4 m)>();
                    var b = new Bounds();
                    foreach (var r in pf.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        var f = r.GetComponent<MeshFilter>();
                        if (!f || !f.sharedMesh) continue;
                        var m = root * r.transform.localToWorldMatrix;
                        var mb = f.sharedMesh.bounds;
                        var c = m.MultiplyPoint(mb.center);
                        var e = Vector3.one * (m.MultiplyVector(mb.extents).magnitude);
                        if (parts.Count == 0) b = new Bounds(c, e * 2);
                        else b.Encapsulate(new Bounds(c, e * 2));
                        parts.Add((f, r, m));
                    }
                    if (parts.Count == 0) continue;
                    var s = Slot(1 / Mathf.Max(.1f, b.size.magnitude), 180) * Matrix4x4.Translate(-b.center);
                    foreach (var (f, r, m) in parts)
                    {
                        var mats = r.sharedMaterials;
                        for (int j = 0; j < Mathf.Min(mats.Length, f.sharedMesh.subMeshCount); j++)
                            if (mats[j]) models.Add((f.sharedMesh, j, mats[j], s * m));
                    }
                }
            if (Refs.I)
                foreach (var mat in Refs.I.materials) // the effects' materials (FX_*), which only show in effects
                    if (mat) models.Add((card, 0, mat, Slot(.9f, 0)));
            // and every other material in the scene, on its own mesh: the sweep's views only catch what they happen to
            // see (the shed's characters, the stones' triplanar rock, the TV screens).
            // Lane X: once per vertex layout, not just per material. A pipeline state is built for a shader variant *and*
            // the mesh's vertex format, and mesh compression gives the model groups different formats (half or full
            // floats, with or without colours/tangents/uv2), so a material seen first on another kind of mesh (at dusk:
            // the dark variants) still built a state in play, 20-100 ms each.
            var have = new HashSet<(Material, int)>();
            foreach (var x in models) have.Add((x.mat, Layout(x.m)));
            int before = models.Count;
            foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var f = r.GetComponent<MeshFilter>();
                if (!f || !f.sharedMesh) continue;
                var mats = r.sharedMaterials;
                int lay = Layout(f.sharedMesh);
                for (int j = 0; j < Mathf.Min(mats.Length, f.sharedMesh.subMeshCount); j++)
                    if (mats[j] && have.Add((mats[j], lay)))
                    {
                        var mb = f.sharedMesh.bounds;
                        models.Add((f.sharedMesh, j, mats[j], Slot(1 / Mathf.Max(.1f, mb.size.magnitude), 180) * Matrix4x4.Translate(-mb.center)));
                    }
            }
            Debug.Log($"BEETS prewarm wall: {models.Count} draws ({models.Count - before} scene material x vertex layout pairs)");
        }
        /// <summary>The mesh's vertex format as a number (attribute, format, size and stream of each channel).</summary>
        static int Layout(Mesh m)
        {
            int h = 17;
            for (int i = 0; i < m.vertexAttributeCount; i++)
            {
                var a = m.GetVertexAttribute(i);
                h = h * 31 + ((int)a.attribute | (int)a.format << 5 | a.dimension << 10 | a.stream << 14);
            }
            return h;
        }
    }

    /// <summary>Lane Q: the start-up loading screen while Prewarm compiles (a cold first launch takes seconds): the logo
    /// and a bar over the dark, on top of the title (which is drawing underneath), faded out when done.
    /// Lane Z: the bar glides. The work comes in uneven lumps (a view that compiles takes 100s of ms, the next one 1 ms),
    /// so the bar eases towards the reported share every frame instead of jumping, creeps on a little while one long
    /// piece holds it (never past what is known to be done by more than a few percent), and at the end runs to full
    /// before the screen fades. It is drawn by moving (scaling) the fill, not by resizing it: no layout per frame.</summary>
    static class Loading
    {
        static VisualElement box, fill;
        static float shown, got, at, last;
        static bool done, page;
#if UNITY_WEBGL && !UNITY_EDITOR
        [System.Runtime.InteropServices.DllImport("__Internal")] static extern int BeetsWeb_Load(float k);
#else
        static int BeetsWeb_Load(float k) => 0;
#endif
        public static void Show(float k, bool fade = false)
        {
            // lane Z: on the web the page's loading screen (still up from the download) shows the start-up warm-up
            if (!fade && (page || box == null) && BeetsWeb_Load(Mathf.Clamp01(k)) != 0)
            {
                if (!page) shown = Time.realtimeSinceStartup;
                page = true;
                return;
            }
            if (!Hud.I || Hud.I.Root == null) return;
            if (box == null)
            {
                got = at = 0;
                done = false;
                box = new VisualElement { name = "loading", pickingMode = PickingMode.Position }; // the title waits underneath
                var b = box.style;
                b.position = Position.Absolute;
                b.left = b.right = b.top = b.bottom = 0;
                b.backgroundColor = (Color)new Color32(34, 12, 26, 255);
                b.alignItems = Align.Center;
                b.justifyContent = Justify.Center;
                b.transitionProperty = new List<StylePropertyName> { "opacity" };
                b.transitionDuration = new List<TimeValue> { new TimeValue(.35f) };
                var logo = new VisualElement { pickingMode = PickingMode.Ignore };
                logo.style.backgroundImage = Ui.Tex("logo");
                logo.style.width = 520;
                logo.style.height = 300;
                logo.style.backgroundSize = new BackgroundSize(BackgroundSizeType.Contain);
                box.Add(logo);
                var bar = new VisualElement { pickingMode = PickingMode.Ignore };
                bar.style.width = 420;
                bar.style.height = 14;
                bar.style.marginTop = 26;
                bar.style.backgroundColor = new Color(1, 1, 1, .14f);
                bar.style.borderTopLeftRadius = bar.style.borderTopRightRadius = 7;
                bar.style.borderBottomLeftRadius = bar.style.borderBottomRightRadius = 7;
                bar.style.overflow = Overflow.Hidden;
                fill = new VisualElement { pickingMode = PickingMode.Ignore, usageHints = UsageHints.DynamicTransform };
                fill.style.height = Length.Percent(100);
                fill.style.width = Length.Percent(100);
                fill.style.transformOrigin = new TransformOrigin(0, Length.Percent(50));
                fill.style.scale = new Scale(new Vector3(0, 1, 1));
                fill.style.backgroundColor = (Color)new Color32(255, 225, 74, 255); // the volt yellow
                bar.Add(fill);
                box.Add(bar);
                var t = new Label("Warming up the beets") { pickingMode = PickingMode.Ignore };
                t.AddToClassList("h");
                t.style.marginTop = 12;
                t.style.fontSize = 22;
                t.style.color = (Color)new Color32(255, 246, 226, 200);
                box.Add(t);
                Hud.I.Root.Add(box);
                shown = last = Time.realtimeSinceStartup;
                if (fade) // over the settings menu: fade in (the start-up one covers a black window at once)
                {
                    var b0 = box;
                    b0.style.opacity = 0;
                    b0.schedule.Execute(() => b0.style.opacity = 1).StartingIn(16);
                }
                var f0 = fill;
                box.schedule.Execute(() => Glide(f0)).Every(0); // every frame the panel updates, until the box goes
            }
            box.BringToFront(); // over the title's veils, the fade and the flash
            // never backwards (tier jobs and recorded states are counted differently)
            got = Mathf.Clamp01(Mathf.Max(got, k));
        }
        /// <summary>One frame of the bar: ease towards the share done, creep a little while a long piece holds it.</summary>
        static void Glide(VisualElement f)
        {
            float now = Time.realtimeSinceStartup, dt = Mathf.Min(now - last, .1f);
            last = now;
            float to = done ? 1 : Mathf.Min(.97f, got + .04f * (1 - got)); // the creep's ceiling
            float ease = (got - at) * (1 - Mathf.Exp(-dt * 7)); // most of a jump in ~0.3 s
            float creep = dt * (done ? 3 : .03f); // 3%/s while waiting; at the end, full in a third of a second
            at = Mathf.Min(to, at + Mathf.Max(ease, creep));
            f.style.scale = new Scale(new Vector3(at, 1, 1));
        }
        public static void Hide()
        {
            if (page)
            {
                page = false;
                BeetsWeb_Load(2);
                Debug.Log($"BEETS loading screen (page) {Time.realtimeSinceStartup - shown:0.0} s of warm-up");
                return;
            }
            if (box == null) return;
            var b = box;
            box = null;
            done = true;
            b.pickingMode = PickingMode.Ignore;
            // the bar runs to full, then the screen fades; gone once faded
            float left = Mathf.Clamp((1 - at) / 3, .05f, .3f);
            b.schedule.Execute(() => b.style.opacity = 0).StartingIn((long)(left * 1000));
            b.schedule.Execute(() => b.RemoveFromHierarchy()).StartingIn((long)(left * 1000) + 400);
            Debug.Log($"BEETS loading screen {Time.realtimeSinceStartup - shown:0.0} s");
        }
    }
}
