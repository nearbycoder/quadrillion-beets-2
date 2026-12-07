using System;
using System.Collections;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;
using Cursor = UnityEngine.Cursor;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;

namespace Beets
{
    /// <summary>
    /// Development harness. "-shots file" renders a list of views, "-play minutes" lets FarmBot play the game
    /// (to the ending, or until that much game time has passed) and logs its milestones; add "-full" to clear every
    /// field first, "-watch" to let cutscenes play. Does nothing in a normal launch.
    /// </summary>
    [DefaultExecutionOrder(200)]
    public class AutoTest : MonoBehaviour
    {
        static bool Windowed => !Application.isBatchMode;
        string outDir;
        RenderTexture rt, ui;
        Game G;
        static string Arg(string n)
        {
            var a = WebArgs.Get(); // the command line, or the page's query on the web (lane V)
            int i = Array.IndexOf(a, n);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : Environment.GetEnvironmentVariable("BEETS" + n.Replace('-', '_')); // iOS drops arguments
        }
        IEnumerator Start()
        {
            string shots = Arg("-shots"), play = Arg("-play");
            if (shots == null && play == null) yield break;
            Game.NoSave = true;
            Game.SaveDir = Arg("-out");
            G = Game.I;
            outDir = Arg("-out") ?? ".";
            In.Bot = new In.BotInput();
            Application.targetFrameRate = -1;
            QualitySettings.vSyncCount = 0;
            AudioListener.volume = 0;
            Sfx.Master = 0;
            if (!Windowed)
            {
                bool rec = Arg("-rec") != null; // "-rec": video of the bot's play (Dev/Rec.cs), full HD
                rt = new RenderTexture(rec ? 1920 : 1600, rec ? 1080 : 900, 24, RenderTextureFormat.ARGB32,
                                       RenderTextureReadWrite.sRGB) { antiAliasing = 1 };
                ui = new RenderTexture(rt.descriptor);
                Camera.main.targetTexture = rt;
                foreach (var d in FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
                {
                    d.panelSettings.targetTexture = ui;
                    d.panelSettings.clearColor = true;
                    d.panelSettings.colorClearValue = Color.clear;
                }
            }
            yield return null;
            yield return null;
            if (shots != null) yield return Shots(File.ReadAllLines(shots));
            if (play != null)
            {
                var b = gameObject.AddComponent<FarmBot>();
                b.StartCoroutine(b.Run(float.Parse(play)));
                if (Arg("-device") is string dv) Do("device " + dv);
                if (Arg("-quality") is string qa) Do("quality " + qa);
                if (Arg("-rec") is string clip && !Windowed)
                    gameObject.AddComponent<Rec>().Begin(rt, ui, outDir, clip,
                                                         float.Parse(Arg("-recsecs") ?? "90", System.Globalization.CultureInfo.InvariantCulture));
                if (Arg("-sfxtally") != null) // lane P3
                {
                    Sfx.Tally = new System.Collections.Generic.Dictionary<string, Vector2>();
                    Sfx.LoopTally = new System.Collections.Generic.Dictionary<string, Vector2>();
                }
                if (Arg("-stats") is string every) // "-stats seconds": CPU and garbage every so often while the bot plays
                    StartCoroutine(Every(float.Parse(every, System.Globalization.CultureInfo.InvariantCulture), b));
                while (!b.Done) yield return null;
                Snap("bot");
            }
            Application.Quit();
        }
        IEnumerator Every(float secs, FarmBot b)
        {
            for (int k = 0; !b.Done; k++)
            {
                yield return Stats($"play{k} zone{G.Zone} t{Time.time:0}", secs, true);
                if (Sfx.Tally != null) // lane P3: what made the noise in that window (copies, Σ gain²), loudest first
                {
                    Debug.Log($"BEETS sfx play{k} zone{G.Zone}: " + string.Join(", ", Sfx.Tally.OrderByDescending(x => x.Value.y)
                        .Select(x => $"{x.Key} {x.Value.x:0} {x.Value.y:0.00}")) + " | loops: " + string.Join(", ",
                        Sfx.LoopTally.OrderByDescending(x => x.Value.y).Select(x => $"{x.Key} {x.Value.y:0.00}")));
                    Sfx.Tally.Clear();
                    Sfx.LoopTally.Clear();
                }
                yield return new WaitForSecondsRealtime(1);
            }
        }
        Texture2D Read(RenderTexture r, TextureFormat f)
        {
            var t = new Texture2D(r.width, r.height, f, false);
            var o = RenderTexture.active;
            RenderTexture.active = r;
            t.ReadPixels(new Rect(0, 0, r.width, r.height), 0, 0);
            RenderTexture.active = o;
            return t;
        }
        /// <summary>The interface is drawn to its own texture here, so lay it over the 3D view by hand.</summary>
        public void Snap(string name)
        {
            if (Windowed)
            {
                ScreenCapture.CaptureScreenshot(Path.Combine(outDir, name + ".png"));
                return;
            }
            var a = Read(rt, TextureFormat.RGBA32);
            var b = Read(ui, TextureFormat.RGBA32);
            var p = a.GetPixels32();
            var q = b.GetPixels32();
            for (int i = 0; i < p.Length; i++)
            {
                int k = 255 - q[i].a;
                p[i] =
                    new Color32((byte)Mathf.Min(255, q[i].r + p[i].r * k / 255), (byte)Mathf.Min(255, q[i].g + p[i].g * k / 255),
                                (byte)Mathf.Min(255, q[i].b + p[i].b * k / 255), 255);
            }
            a.SetPixels32(p);
            File.WriteAllBytes(Path.Combine(outDir, name + ".png"), a.EncodeToPNG());
            Destroy(a);
            Destroy(b);
        }
        void Spot(Vector3 t, float dist, float up, float fov, float yaw)
        {
            var cam = G.Player.cam;
            G.Player.Frozen = true;
            G.Player.enabled = G.Player.belt.enabled = false;
            cam.transform.Find("View").gameObject.SetActive(false);
            cam.orthographic = false;
            cam.fieldOfView = fov;
            Vector3 eye = t + Vector3.up * (dist < 4 ? .3f : .6f), best = t, sun = -FindFirstObjectByType<Env>().sun.transform.forward;
            float top = -99;
            for (int k = 0; k < 36 && dist > 0; k++)
            {
                float a = yaw >= 0 ? yaw : k * 10;
                Vector3 d = Quaternion.Euler(0, a, 0) * Vector3.forward, p = t + d * dist + Vector3.up * up;
                if (t.y > -15) p.y = Mathf.Max(p.y, G.W.Height(p.x, p.z) + .9f);
                float s = Vector3.Dot(d, sun) * .5f;
                if (Physics.CheckSphere(p, .9f, ~(1 << 2), QueryTriggerInteraction.Ignore)) s -= 5;
                foreach (var off in new[] { Vector3.zero, Vector3.up * .5f, cam.transform.right * .5f, -cam.transform.right * .5f })
                    if (Physics.Linecast(p, eye + off + d * .5f, ~(1 << 2), QueryTriggerInteraction.Ignore)) s -= 1.5f;
                if (s <= top) continue;
                top = s;
                best = p;
            }
            G.Player.transform.position = best + Vector3.down * 1.6f;
            cam.transform.position = best;
            if (dist > 0) cam.transform.rotation = Quaternion.LookRotation(eye - best);
            foreach (var r in FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (r.sharedMaterial && r.sharedMaterial.name == "Water") r.enabled = dist > 0;
            if (dist > 0 && top < -1) Debug.Log($"BEETS blocked view of {t}");
        }
        IEnumerator Probe(int n, string tag)
        {
            string was = null;
            for (int f = 0; f < n; f++)
            {
                string R(string c)
                {
                    var e = Hud.I.Root.Q("menu")?.Q(null, c);
                    if (e == null) return "-";
                    var r = e.worldBound;
                    return $"{r.x:0},{r.y:0},{r.width:0}x{r.height:0}";
                }
                var v = Hud.I.Root.Q("menu")?.Q<ScrollView>();
                string s = $"book {R("book")} panel {R("panel")} tab {R("on")} list {R("list")} tile {R("tile")} last {Hud.I.Root.Q("menu")?.Query(null, "tile").Last()?.worldBound.y:0} detail {R("detail")} scroll {v?.scrollOffset.y:0} bar {v?.verticalScroller.resolvedStyle.display} {v?.contentViewport.layout.width:0}";
                if (s != was) Debug.Log($"BEETS probe {tag} f{f} {s}");
                was = s;
                yield return null;
            }
        }
        int render, only;
        static bool NoMsaaFix;

        // Real input: "real" hands control back to the keyboard and mouse code, and the rest queue device events.
        readonly System.Collections.Generic.HashSet<Key> keys = new System.Collections.Generic.HashSet<Key>();
        Vector2 pointer;
        bool button;
        void Real()
        {
            In.Bot = null;
            Application.runInBackground = true;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            if (Keyboard.current == null) InputSystem.AddDevice<Keyboard>();
            if (Mouse.current == null) InputSystem.AddDevice<Mouse>();
        }
        void SendKey(string name, bool on)
        {
            var k = (Key)Enum.Parse(typeof(Key), name);
            if (on)
                keys.Add(k);
            else
                keys.Remove(k);
            InputSystem.QueueStateEvent(Keyboard.current, new KeyboardState(keys.ToArray()));
        }
        void SendMouse(Vector2 delta) => InputSystem.QueueStateEvent(
            Mouse.current, new MouseState { position = pointer, delta = delta }.WithButton(MouseButton.Left, button));

        void LateUpdate()
        {
            if (Windowed && In.Bot != null)
            {
                Cursor.lockState = CursorLockMode.None;
                Cursor.visible = true;
            }
            if (render > 0)
            {
                render--;
                if (!Windowed)
                {
                    // lane J: the capture target carries the tier's MSAA, as the screen would (URP takes it from the target)
                    var ua = UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset;
                    int m = ua ? ua.msaaSampleCount : 1;
                    if (rt.antiAliasing != m && !NoMsaaFix)
                    {
                        Camera.main.targetTexture = null;
                        rt.Release();
                        rt.antiAliasing = m;
                        rt.Create();
                        Camera.main.targetTexture = rt;
                    }
                    Camera.main.Render();
                }
            }
        } // batch mode never draws cameras on its own
        // nanhunt [scan]: renders the raw scene (no post) to a half-float target and counts NaN/Inf and huge (>1000) pixels,
        // the ones bloom smears into a white glare. Without "scan" it then halves the visible renderers until it finds which
        // one makes them, up to three culprits, and logs each with its material and shader.
        static RenderTexture huntRt;
        static Texture2D huntTex;
        static int HuntScan(Camera cam, out string where)
        {
            int w = Mathf.Max(64, Screen.width / 2), h = Mathf.Max(64, Screen.height / 2);
            if (!huntRt || huntRt.width != w || huntRt.height != h)
            {
                if (huntRt) huntRt.Release();
                huntRt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGBHalf);
                huntTex = new Texture2D(w, h, TextureFormat.RGBAHalf, false, true);
            }
            cam.TryGetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(out var cd);
            bool post = cd && cd.renderPostProcessing;
            var old = cam.targetTexture;
            cam.targetTexture = huntRt;
            if (cd) cd.renderPostProcessing = false;
            cam.Render();
            if (cd) cd.renderPostProcessing = post;
            cam.targetTexture = old;
            var was = RenderTexture.active;
            RenderTexture.active = huntRt;
            huntTex.ReadPixels(new Rect(0, 0, w, h), 0, 0, false);
            RenderTexture.active = was;
            var px = huntTex.GetPixelData<ushort>(0);
            int nan = 0, inf = 0, huge = 0, first = -1;
            float top = 0;
            for (int i = 0; i < px.Length; i++)
            {
                if ((i & 3) == 3) continue; // alpha
                int e = px[i] & 0x7c00;
                if (e == 0x7c00) { if ((px[i] & 0x3ff) != 0) nan++; else inf++; if (first < 0) first = i; continue; }
                float v = Mathf.HalfToFloat(px[i]);
                if (v > top) top = v;
                if (v > 1000) { huge++; if (first < 0) first = i; }
            }
            where = $"nan {nan} inf {inf} huge {huge} max {top:0.0}" + (first >= 0 ? $" first at {first / 4 % w},{first / 4 / w} of {w}x{h}" : "");
            return nan + inf + huge;
        }
        void Hunt(bool scanOnly)
        {
            var cam = Camera.main;
            int bad = HuntScan(cam, out var s);
            Debug.Log($"BEETS nanscan {s}");
            if (scanOnly || bad == 0) return;
            var planes = GeometryUtility.CalculateFrustumPlanes(cam);
            var all = FindObjectsByType<Renderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)
                .Where(r => r.enabled && !r.forceRenderingOff && !(r is ParticleSystemRenderer) && GeometryUtility.TestPlanesAABB(planes, r.bounds)).ToList();
            var parts = FindObjectsByType<ParticleSystemRenderer>(FindObjectsSortMode.None).Where(r => r.enabled && !r.forceRenderingOff).Cast<Renderer>().ToList();
            all.AddRange(parts);
            var found = new System.Collections.Generic.List<Renderer>();
            for (int round = 0; round < 3 && bad > 0; round++)
            {
                foreach (var r in all) r.forceRenderingOff = true;
                int rest = HuntScan(cam, out s);
                foreach (var r in all) r.forceRenderingOff = false;
                foreach (var r in found) r.forceRenderingOff = true;
                if (rest >= bad)
                {
                    Debug.Log($"BEETS nanhunt round {round}: still bad with all {all.Count} renderers off ({s}): sky, terrain draw, beets or grass");
                    break;
                }
                var cand = all.Where(r => !found.Contains(r)).ToList();
                while (cand.Count > 1)
                {
                    var half = cand.Take(cand.Count / 2).ToList();
                    foreach (var r in half) r.forceRenderingOff = true;
                    int b = HuntScan(cam, out _);
                    foreach (var r in half) r.forceRenderingOff = false;
                    cand = b < bad ? half : cand.Skip(half.Count).ToList();
                }
                var c = cand[0];
                found.Add(c);
                c.forceRenderingOff = true;
                int after = HuntScan(cam, out s);
                var m = c.sharedMaterial;
                Debug.Log($"BEETS nanhunt culprit {TPath(c.transform)} mat {(m ? m.name : "-")} shader {(m && m.shader ? m.shader.name : "-")} " +
                          $"kw {(m ? string.Join(",", m.shaderKeywords) : "")} layer {c.gameObject.layer} dist {Vector3.Distance(cam.transform.position, c.bounds.center):0} -> {s}");
                bad = after;
            }
            foreach (var r in found) r.forceRenderingOff = false;
        }
        static string TPath(Transform t) => t.parent ? TPath(t.parent) + "/" + t.name : t.name;
        IEnumerator Frames(int n)
        {
            render = n;
            while (render > 0) yield return null;
        }

        public void Do(string raw)
        {
            var a = raw.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            if (a.Length == 0 || a[0].StartsWith("#")) return;
            float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture);
            try
            {
                switch (a[0])
                {
                case "real":
                    Real();
                    break;
                case "hold": // which way up: Portrait, LandscapeLeft, LandscapeRight
                    Screen.orientation = (ScreenOrientation)Enum.Parse(typeof(ScreenOrientation), a[1]);
                    break;
                case "key":
                    SendKey(a[1], a[2] == "1");
                    break;
                case "point":
                    pointer = new Vector2(F(1), Screen.height - F(2));
                    SendMouse(Vector2.zero);
                    break;
                case "button":
                    button = a[1] == "1";
                    SendMouse(Vector2.zero);
                    break;
                case "turn":
                    SendMouse(new Vector2(F(1), F(2)));
                    break;
                case "touch": // x y, as a share of the screen, and 1 down or 0 up
                    Real();
                    InputSystem.QueueStateEvent(Touchscreen.current ?? InputSystem.AddDevice<Touchscreen>(), new TouchState
                    {
                        touchId = 1,
                        position = new Vector2(F(1) * Screen.width, (1 - F(2)) * Screen.height),
                        phase = a[3] == "0" ? UnityEngine.InputSystem.TouchPhase.Ended : a[3] == "1" ? UnityEngine.InputSystem.TouchPhase.Began : UnityEngine.InputSystem.TouchPhase.Moved
                    });
                    break;
                case "pad":
                    Real();
                    if (a[1] == "1")
                        InputSystem.AddDevice<Gamepad>();
                    else
                        InputSystem.RemoveDevice(Gamepad.current);
                    break;
                case "stick":
                    InputSystem.QueueStateEvent(Gamepad.current, new GamepadState { leftStick = new Vector2(F(1), F(2)) });
                    break;
                case "reel":
                    InputSystem.QueueStateEvent(Gamepad.current, new GamepadState { rightStick = new Vector2(0, F(1)) });
                    break;
                case "title":
                    Menus.I.Title();
                    break;
                case "new":
                    G.NewGame();
                    FindFirstObjectByType<Menus>().SendMessage("Dev");
                    Hud.I.ShowHud(true);
                    break;
                case "go":
                {
                    var p = G.W.OnGround(F(1), F(2));
                    if (a.Length > 5) p.y = F(5);
                    G.Player.Place(p, F(3));
                    G.Player.LookAt(G.Player.cam.transform.position + Quaternion.Euler(F(4), F(3), 0) * Vector3.forward);
                    break;
                }
                case "fly":
                {
                    G.Player.Frozen = true;
                    G.Player.enabled = false;
                    G.Player.cam.transform.SetPositionAndRotation(new Vector3(F(1), F(2), F(3)),
                                                                  Quaternion.Euler(F(5), F(4), 0));
                    break;
                }
                case "save":
                    Game.NoSave = false;
                    G.Save();
                    break;
                case "load": // [file]: lane AB, a saved game from anywhere (the late-game test states)
                    if (a.Length > 1) File.Copy(a[1], G.SavePath, true);
                    G.Continue();
                    Debug.Log($"BEETS loaded: coins {G.Coins:0} tools {G.Tools.Count} robots {Robot.All.Count(r => r.Fixed)} crates {Crate.All.Count} bag {G.BagCount}/{G.Capacity}");
                    break;
                case "robotsnear": // lane AB: where the fixed robots are and what they do (pick views of the busiest spots)
                    foreach (var r in Robot.All)
                        if (r.Fixed) Debug.Log("BEETS robot " + r);
                    break;
                case "move":
                    In.Bot.move = new Vector2(F(1), F(2));
                    break;
                case "hud":
                    Hud.I.ShowHud(a[1] == "1");
                    break;
                case "spot": // x y z distance height fov [yaw]: look at something from the clearest side
                    Spot(new Vector3(F(1), F(2), F(3)), F(4), F(5), F(6), a.Length > 7 ? F(7) : -1);
                    break;
                case "plan": // x z height half-size: a map view from straight above
                    Spot(new Vector3(F(1), F(3), F(2)), 0, 0, 60, 0);
                    G.Player.cam.orthographic = true;
                    G.Player.cam.orthographicSize = F(4);
                    G.Player.cam.transform.rotation = Quaternion.Euler(90, 0, 0);
                    break;
                case "walk":
                    G.Player.enabled = true;
                    G.Player.Frozen = false;
                    break;
                case "coins":
                    G.Coins += F(1);
                    G.Dirty();
                    break;
                case "keys":
                    for (int z = 0, n = (int)F(1); z < 5 && n > 0; z++)
                        if (!G.IsOpen(z) && !G.HasKey(z))
                        {
                            G.GiveKey(z);
                            n--;
                        }
                    G.Dirty();
                    break;
                case "souls":
                    G.Souls += (int)F(1);
                    G.Dirty();
                    break;
                case "mand":
                    for (int n = (int)F(1); n > 0; n--) G.Held.Add(-1); // from no land in particular
                    G.Dirty();
                    break;
                case "tool":
                    G.GiveTool(a[1]);
                    break;
                case "equip":
                    G.Player.Equip(G.Tools.IndexOf(a[1]));
                    break;
                case "lv":
                    G.Level[a[1]] = (int)F(2);
                    G.Dirty();
                    break;
                case "maxall":
                    foreach (var u in Upgrades.ById.Values) G.Level[u.id] = u.Max;
                    G.Dirty();
                    break;
                case "fire":
                    In.Bot.fire = In.Bot.fireDown = a[1] == "1";
                    break;
                case "use":
                    In.Bot.useDown = a[1] == "1";
                    break;
                case "menu":
                    Menus.I.OpenMenu(a[1]);
                    break;
                case "tap": // class, and which one
                    ((Action)Hud.I.Root.Query(null, a[1]).ToList()[(int)F(2)].userData)();
                    break;
                case "scroll":
                    Hud.I.Root.Q("menu").Q<ScrollView>().scrollOffset = new Vector2(0, F(1));
                    break;
                case "music":
                    Debug.Log($"BEETS music zone={G.Zone} {Sfx.Playing}");
                    break;
                case "probe": // log where the parts of the book are for the next few frames
                    StartCoroutine(Probe((int)F(1), a.Length > 2 ? a[2] : ""));
                    break;
                case "close":
                    Menus.I.CloseMenu();
                    break;
                case "pause":
                    Menus.I.Pause();
                    break;
                case "tips":
                    Tips.Force = a[1] == "1";
                    break;
                case "boom":
                    G.Beets.Explode(G.Player.GroundAim(40), F(1));
                    break;
                case "robots":
                    foreach (var r in Robot.All)
                        if (!r.Fixed)
                        {
                            G.Coins += r.cost;
                            r.Use();
                        }
                    break;
                case "grow": // x z speed radius
                    StartCoroutine(Film.Grow(G.W.OnGround(F(1), F(2)), F(3), F(4)));
                    break;
                case "only":
                    only = Film.Only(G.W.OnGround(F(1), F(2)), F(3));
                    if (a.Length > 4) G.Beets.Resize(only, 0);
                    break;
                case "burst": // x z speed radius height
                    StartCoroutine(Film.Burst(G.W.OnGround(F(1), F(2)), F(3), F(4), F(5)));
                    break;
                case "rain": // x z radius number height seconds
                    StartCoroutine(Film.Rain(G.W.OnGround(F(1), F(2)), F(3), (int)F(4), F(5), F(6)));
                    break;
                case "march": // x z dx dz columns rows gap speed [air]
                    StartCoroutine(Film.March(G.W.OnGround(F(1), F(2)), new Vector3(F(3), 0, F(4)).normalized, (int)F(5), (int)F(6), F(7), F(8), a.Length > 9));
                    break;
                case "bare": // x z radius: no beets here
                    Film.Bare(G.W.OnGround(F(1), F(2)), F(3));
                    break;
                case "clear":
                    Film.Clear();
                    break;
                case "mandrake": // x z
                    Mandrake.Spawn(G.W.OnGround(F(1), F(2)), G.W.ZoneAt(F(1), F(2)));
                    break;
                case "boombeet":
                    BoomBeet.Spawn(G.W.OnGround(F(1), F(2)));
                    break;
                case "gag": // x z, facing x z
                    StartCoroutine(Film.Gag(G.W.OnGround(F(1), F(2)), G.W.OnGround(F(3), F(4))));
                    break;
                case "act": // use the nearest thing of a kind: class x z
                    FindObjectsByType<Interactable>(FindObjectsSortMode.None).Where(i => i.GetType().Name == a[1])
                        .OrderBy(i => new Vector2(i.transform.position.x - F(2), i.transform.position.z - F(3)).magnitude).First().Use();
                    break;
                case "scene": // a scripted moment: gate N, or arrival, storm, stone, ending
                    if (a[1] == "gate")
                    {
                        int z = a.Length > 2 ? (int)F(2) : 0;
                        Cine.Play(Scenes.GateScene(FindObjectsByType<Gate>(FindObjectsSortMode.None).First(g => g.zone == z)));
                    }
                    else
                        Scenes.Dev(new[] { "story", "scene", a[1] });
                    break;
                case "ability":
                    foreach (var g in Upgrades.Groups) G.Flags.Add("ability_" + g.id);
                    break;
                case "sprout":
                    StartCoroutine(Film.Sprout(only, F(1)));
                    break;
                case "pluck":
                    G.Beets.Loosen(only, new Vector3(0, F(1), 0));
                    break;
                case "shake":
                    Film.Shake(F(1));
                    break;
                case "air": // x z dx dz
                    Airstrike.Call(G.W.OnGround(F(1), F(2)), new Vector3(F(3), 0, F(4)));
                    break;
                case "blast": // x z radius
                    G.Beets.Explode(G.W.OnGround(F(1), F(2)), F(3));
                    Fx.Boom(G.W.OnGround(F(1), F(2)), F(3), new Color(1, .5f, .2f));
                    break;
                case "time":
                    Time.timeScale = F(1);
                    break;
                case "hour": // time of day, 0..24
                    DayNight.Set(F(1));
                    break;
                case "storm": // 1 on, 0 off; full strength straight away
                    Weather.Force(a[1] == "1");
                    Weather.Snap();
                    break;
                case "snow": // line, sector from, to, inner radius: try the snow on any part of the map
                    Env.Snow = new Vector4(F(1), 1, F(2), F(3));
                    Env.SnowR = F(4);
                    break;
                case "bolt":
                    Weather.Strike();
                    break;
                case "fx": // name x z: an effect (pull, sell, spend, boom, strike, wake, burst, land, splash, coins, scare)
                    Fx.Test(a[1], G.W.OnGround(F(2), F(3)));
                    break;
                case "focus": // metres, 0 off: the cutscene depth of field
                    Post.DepthOfField(F(1) > 0, F(1));
                    break;
                case "gfloat": // gfloat NAME v: set a global shader float (debug switches in test builds)
                    Shader.SetGlobalFloat(a[1], F(2));
                    break;
                case "post": // 0|1: the camera's post-processing (bloom, grading, AA) off/on, to see the raw frame
                    if (Camera.main && Camera.main.TryGetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(out var pcd))
                        pcd.renderPostProcessing = a[1] == "1";
                    break;
                case "aa": // none|fxaa|smaa|taa: the camera's post AA, after "quality"
                    if (Camera.main && Camera.main.TryGetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(out var acd))
                        acd.antialiasing = a[1] == "fxaa" ? UnityEngine.Rendering.Universal.AntialiasingMode.FastApproximateAntialiasing
                                         : a[1] == "smaa" ? UnityEngine.Rendering.Universal.AntialiasingMode.SubpixelMorphologicalAntiAliasing
                                         : a[1] == "taa" ? UnityEngine.Rendering.Universal.AntialiasingMode.TemporalAntiAliasing
                                         : UnityEngine.Rendering.Universal.AntialiasingMode.None;
                    break;
                case "kw": // kw NAME 0|1: switch a global shader keyword, for A/B costs in one run
                    if (F(2) > 0) Shader.EnableKeyword(a[1]); else Shader.DisableKeyword(a[1]);
                    break;
                case "rawmsaa": // 1: the old harness (capture without MSAA)
                    NoMsaaFix = a[1] == "1";
                    break;
                case "quality":
                    Settings.Quality((int)F(1));
                    break;
                case "device": // phone | web | pc: take that platform's paths (tiers, shaders, particles) on this computer
                    Settings.Pretend = a[1] == "phone" ? 1 : a[1] == "web" ? 2 : 0;
                    Settings.Quality(Settings.Level);
                    break;
                case "scale": // s, 0 = the tier's own: draw this share of the pixels, as a slower graphics chip would need to
                    Settings.ForceScale = F(1);
                    Settings.Quality(Settings.Level);
                    break;
                case "depthlow": // 1: keep the depth texture on the cheap paths (the old behaviour), for A/B
                    Settings.DepthOnLow = a[1] == "1";
                    Settings.Quality(Settings.Level);
                    break;
                case "off": // TypeName 1|0: switch every behaviour of a type off (1) or back on, to find what costs
                    foreach (var b in FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                        if (b.GetType().Name == a[1]) b.enabled = a[2] != "1";
                    if (a[1] == "GrassDraw") GrassField.Quality = a[2] == "1" ? 0 : new[] { .3f, .7f, 1, 1.25f }[Settings.Level];
                    break;
                case "feature": // name-part 1|0: switch a renderer feature (AmbientOcclusion, SunShafts) on or off
                    foreach (var d in UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset.rendererDataList)
                        if (d)
                            foreach (var f in d.rendererFeatures)
                                if (f && f.name.Contains(a[1])) f.SetActive(a[2] == "1");
                    break;
                case "urp": // msaa|shadowdist|shadowres|cascades|hdr|scale|soft|far|beetq|grassq|l8|l9 value: one setting, after "quality"
                {
                    var ua = UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset;
                    var cam = Camera.main;
                    float v = F(2);
                    switch (a[1])
                    {
                    case "msaa": ua.msaaSampleCount = (int)v; break;
                    case "shadowdist": ua.shadowDistance = v; break;
                    case "shadowres": ua.mainLightShadowmapResolution = (int)v; break;
                    case "cascades": ua.shadowCascadeCount = (int)v; break;
                    case "hdr": ua.supportsHDR = v > 0; break;
                    case "scale": ua.renderScale = v; break;
                    case "soft": Env.SoftShadows = v > 0; break;
                    case "far": cam.farClipPlane = v; break;
                    case "aoheight": LayerCull.AoByHeight = v > 0; break;
                    case "bloomhalf": Settings.BloomHalf = v > 0; Settings.Quality(Settings.Level); break;
                    case "beetq": BeetWorld.Quality = v; break;
                    case "grassq": GrassField.Quality = v; break;
                    case "reach10": FarDraw.Reach[10] = v; break; // lane R: how far rocks and logs are drawn at all
                    case "farmin": // lane R: fewest copies of a kind that FarDraw takes over (the rest stay renderers)
                        FarDraw.MinCopies = (int)v;
                        if (FarDraw.I) FarDraw.I.Rebuild();
                        break;
                    case "l10": // lane R: static scenery's renderer distances from the air (FarDraw takes over past them; 0 = renderers all the way)
                    case "l11":
                    case "l12":
                        LayerCull.Scenery[int.Parse(a[1].Substring(1))] = v;
                        cam.GetComponent<LayerCull>().Far(true);
                        break;
                    case "farheight": // lane R: 0 hands the scenery to FarDraw on the ground too (1: only from the air, as shipped)
                        LayerCull.FarByHeight = v > 0;
                        cam.GetComponent<LayerCull>().Far(true);
                        break;
                    case "l8":
                    case "l9":
                        var lc = cam.GetComponent<LayerCull>();
                        lc.distances[a[1] == "l8" ? 8 : 9] = v;
                        cam.layerCullDistances = lc.distances;
                        break;
                    }
                    break;
                }
                case "hide": // name-part 1|0: hide every renderer whose material's name has this in it, to see what it costs
                    foreach (var r in FindObjectsByType<Renderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                        if (r.sharedMaterial && r.sharedMaterial.name.Contains(a[1]) || r.gameObject.name.StartsWith(a[1])) r.forceRenderingOff = a[2] == "1";
                    break;
                case "info":
                {
                    var ua = UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset;
                    Camera.main.TryGetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>(out var cd);
                    Debug.Log($"BEETS info q={Settings.Level} phone={Settings.Phone} screen={Screen.width}x{Screen.height} scale={ua.renderScale:0.00} msaa={ua.msaaSampleCount} shadow={ua.shadowDistance}/{ua.mainLightShadowmapResolution}/{ua.shadowCascadeCount} depth={cd?.requiresDepthTexture} aa={cd?.antialiasing} low={Shader.IsKeywordEnabled("_BEETS_LOW")} gpu={SystemInfo.graphicsDeviceName} vram={SystemInfo.graphicsMemorySize}");
                    break;
                }
                case "steady": // lane N: 1 = "Edge smoothing: Steady" (TAA on High/Ultra); takes effect at the next "quality"
                    typeof(Settings).GetField("steady", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static)?.SetValue(null, a[1] == "1");
                    break;
                case "look":
                    G.Player.LookAt(new Vector3(F(1), F(2), F(3)));
                    break;
                case "spin":
                    In.Bot.look = new Vector2(F(1), F(2));
                    break;
                case "run":
                    In.Bot.sprint = a[1] == "1";
                    break;
                case "jump":
                    In.Bot.jump = a[1] == "1";
                    break;
                case "ending":
                    Ending.Play();
                    break;
                case "yz": // lane Y: cutscene and transition set-ups, see CineProbe.Cmd
                    CineProbe.Cmd(a);
                    break;
                case "story": // talk, radio and cutscenes: see Scenes.Dev
                    Scenes.Dev(a);
                    break;
                case "tr": // lane TR: trailer set pieces, see Dev/Trailer.cs
                    Trailer.Cmd(this, a);
                    break;
                case "tr2": // lane TR2-A: the second trailer's set pieces and the railway check, see Dev/Trailer2.cs
                    Trailer2.Cmd(this, a);
                    break;
                case "as": // lane AS: store screenshot sizes, touch interface, upright deck, see Dev/Store.cs
                    Store.Cmd(this, a);
                    break;
                case "flag":
                    G.Flags.Add(a[1]);
                    foreach (var i in FindObjectsByType<Interactable>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                        if (!(i is Robot)) i.Refresh(); // lane P3: a robot's Refresh is the load's reset, and un-fixed every robot
                    break;
                case "crates": // lane R: each crate's pose, speed and sleep, and whether PhysIdle is skipping physics; "crates throw x y z" throws the newest
                    if (a.Length > 4 && Crate.All.Count > 0)
                        Crate.All[Crate.All.Count - 1].Release(new Vector3(F(2), F(3), F(4)));
                    foreach (var c in Crate.All)
                    {
                        var rb = c.GetComponent<Rigidbody>();
                        Debug.Log($"BEETS crate at {c.transform.position:0.00} ground {G.W.Height(c.transform.position.x, c.transform.position.z):0.00} v {rb.linearVelocity.magnitude:0.00} sleeping {rb.IsSleeping()} kinematic {rb.isKinematic} | physics idle {PhysIdle.Idle} mode {Physics.simulationMode}");
                    }
                    if (Crate.All.Count == 0) Debug.Log($"BEETS crates none | physics idle {PhysIdle.Idle} mode {Physics.simulationMode}");
                    break;
                case "spawn":
                    if (a[1] == "mandrake")
                        Mandrake.Spawn(G.Player.GroundAim(8), G.Zone);
                    else if (a[1] == "boom")
                        BoomBeet.Spawn(G.Player.GroundAim(8));
                    else
                        Crate.Spawn(G.Player.GroundAim(6) + Vector3.up, new int[G.Bag.Length]);
                    break;
                case "log":
                    Debug.Log(
                        $"BEETS t={Time.time:0.0} hot={G.Beets.Hot} aimAt={G.Player.GroundAim(3.6f)} fire={In.Fire} frozen={G.Player.Frozen} planted={G.Beets.State.Count(b => b == BeetState.Planted)} loose={G.Beets.State.Count(b => b != BeetState.Planted && b != BeetState.Gone)} bag={G.BagCount} robots={Robot.All.Count(r => r.Fixed)} crates={Crate.All.Count} inCrates={Crate.All.Sum(c => c.Count)} mandrakes={FindObjectsByType<Mandrake>(FindObjectsSortMode.None).Length} tools={string.Join("+", G.Tools)} levels={G.Level.Values.Sum()} souls={G.Souls} flags={G.Flags.Count}");
                    Debug.Log(
                        $"BEETS aim={G.Player.Aim} prompt={(G.Player.Aim ? G.Player.Aim.Prompt : "")} pos={G.Player.transform.position} field={G.Field} zone={G.Zone} coins={G.Coins} drawn={G.Beets.Drawn} hour={DayNight.Hour:0.00} shown={DayNight.Shown:0.00} night={DayNight.Night:0.00}");
                    Debug.Log($"BEETS ach {G.Ach.Count}/{Achievements.All.Length}: {string.Join(",", G.Ach)} | fixed_all_types={G.Flags.Contains("fixed_all_types")}"); // lane P2
                    break;
                }
            }
            catch (Exception e)
            {
                Debug.LogError("BEETS cmd " + raw + ": " + e);
            }
        }

        /// <summary>
        /// CPU cost and garbage: main-thread ms and bytes allocated per frame over some seconds (release players carry
        /// both counters), plus how many collections ran. With draw, the harness renders each frame as the screen would.
        /// </summary>
        IEnumerator Stats(string name, float secs, bool draw)
        {
            using var main = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Internal, "Main Thread", 1);
            using var gc = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Memory, "GC Allocated In Frame", 1);
            var ms = new System.Collections.Generic.List<double>();
            var by = new System.Collections.Generic.List<long>();
            int c0 = GC.CollectionCount(0);
            float t0 = Time.realtimeSinceStartup;
            if (draw) render = 99999;
            yield return null;
            // release players have no per-frame garbage counter: count the managed heap's growth between frames instead
            // (and this thread's allocation counter, where the runtime keeps one)
            long heap = GC.GetTotalMemory(false), grew = 0, th0 = GC.GetAllocatedBytesForCurrentThread();
            while (Time.realtimeSinceStartup - t0 < secs)
            {
                yield return null;
                ms.Add(main.Valid && main.LastValue > 0 ? main.LastValue * 1e-6 : Time.unscaledDeltaTime * 1e3);
                by.Add(gc.Valid ? gc.LastValue : -1);
                long h = GC.GetTotalMemory(false);
                if (h > heap) grew += h - heap;
                heap = h;
            }
            long thr = GC.GetAllocatedBytesForCurrentThread() - th0;
            if (draw) render = 0;
            ms.Sort();
            long total = 0, max = 0;
            int with = 0;
            foreach (var b in by)
            {
                total += Math.Max(0, b);
                max = Math.Max(max, b);
                if (b > 0) with++;
            }
            Debug.Log($"BEETS stats {name} cpu med {ms[ms.Count / 2]:0.00} p90 {ms[ms.Count * 9 / 10]:0.00} max {ms[ms.Count - 1]:0.0} ms | gc {total / Math.Max(1, by.Count)} B/frame avg, max {max} B, {with}/{by.Count} frames alloc, {GC.CollectionCount(0) - c0} collections, heap grew {grew / Math.Max(1, by.Count)} B/frame, thread counter {thr / Math.Max(1, by.Count)} B/frame");
        }
        /// <summary>One command per line: "go x z yaw pitch [y]", "wait s", "shot name", "cmd text".</summary>
        IEnumerator Shots(string[] lines)
        {
            for (int at = 0; at < lines.Length; at++)
            {
                var a = lines[at].Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                if (a.Length == 0 || a[0].StartsWith("#")) continue;
                float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture);
                Do(lines[at]);
                if (a[0] == "film")
                {
                    var clip = new System.Collections.Generic.List<string[]>();
                    while (lines[++at].Trim() != "end")
                        clip.Add(lines[at].Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries).DefaultIfEmpty("").ToArray());
                    yield return (GetComponent<Film>() ?? gameObject.AddComponent<Film>()).Run(this, a, clip, outDir);
                }
                if (a[0] == "press")
                    foreach (var b in a.Skip(1))
                    {
                        InputSystem.QueueStateEvent(Gamepad.current, new GamepadState((GamepadButton)Enum.Parse(typeof(GamepadButton), b)));
                        yield return null;
                        yield return null;
                        InputSystem.QueueStateEvent(Gamepad.current, new GamepadState());
                        yield return new WaitForSecondsRealtime(.12f);
                    }
                if (a[0] == "wait") yield return new WaitForSecondsRealtime(F(1));
                if (a[0] == "seq") yield return CineProbe.Seq(this, a, outDir); // lane Y: frame sequences of cutscenes
                if (a[0] == "shot")
                {
                    yield return Frames(3);
                    Snap(a[1]);
                }
                if (a[0] == "gsync") // lane M: GPU time per frame from the frame timing stats (Metal: the command buffers' own
                {                    // clock), so the shared machine's CPU load stays out of it; and the CPU time Render() takes
                    var gl = new System.Collections.Generic.List<double>();
                    var cl = new System.Collections.Generic.List<double>();
                    var ft = new FrameTiming[1];
                    var tiny = new RenderTexture(4, 4, 0);
                    tiny.Create();
                    render = 0;
                    // lane R: what the CPU submits per frame (release players carry these counters)
                    using var batches = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "Batches Count", 1);
                    using var setpass = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "SetPass Calls Count", 1);
                    using var draws = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "Draw Calls Count", 1);
                    long nb = 0, ns = 0, nd = 0, nf = 0;
                    for (int k = 0; k < 170; k++)
                    {
                        yield return null;
                        if (k > 10 && batches.Valid)
                        {
                            nb += batches.LastValue;
                            ns += setpass.LastValue;
                            nd += draws.LastValue;
                            nf++;
                        }
                        var sw = System.Diagnostics.Stopwatch.StartNew();
                        Camera.main.Render();
                        if (k >= 10) cl.Add(sw.Elapsed.TotalMilliseconds);
                        UnityEngine.Rendering.AsyncGPUReadback.Request(tiny).WaitForCompletion();
                        FrameTimingManager.CaptureFrameTimings();
                        if (k >= 10 && FrameTimingManager.GetLatestTimings(1, ft) > 0 && ft[0].gpuFrameTime > 0) gl.Add(ft[0].gpuFrameTime);
                    }
                    tiny.Release();
                    gl.Sort();
                    cl.Sort();
                    Debug.Log(gl.Count > 0 ? $"BEETS gsync {a[1]} gpu med {gl[gl.Count / 2]:0.00} p10 {gl[gl.Count / 10]:0.00} n {gl.Count} | render cpu med {cl[cl.Count / 2]:0.00}"
                                           : $"BEETS gsync {a[1]} no gpu timings | render cpu med {cl[cl.Count / 2]:0.00}");
                    if (nf > 0) Debug.Log($"BEETS draws {a[1]} batches {nb / nf} setpass {ns / nf} draws {nd / nf} | render cpu p10 {cl[cl.Count / 10]:0.00} | far copies {FarDraw.Copies} in {FarDraw.Ms:0.000} ms");
                }
                if (a[0] == "sync") // lane J: render, wait for the GPU, time it; p10 is the GPU-bound frame with least CPU noise
                {
                    render = 0;
                    var tiny = new RenderTexture(4, 4, 0);
                    tiny.Create();
                    var ms = new System.Collections.Generic.List<double>();
                    for (int k = 0; k < 160; k++)
                    {
                        yield return null;
                        var sw = System.Diagnostics.Stopwatch.StartNew();
                        Camera.main.Render();
                        UnityEngine.Rendering.AsyncGPUReadback.Request(tiny).WaitForCompletion();
                        if (k >= 10) ms.Add(sw.Elapsed.TotalMilliseconds);
                    }
                    ms.Sort();
                    Debug.Log($"BEETS sync {a[1]} med {ms[ms.Count / 2]:0.00} p10 {ms[ms.Count / 10]:0.00}");
                    tiny.Release();
                }
                if (a[0] == "nanhunt") Hunt(a.Length > 1 && a[1] == "scan");
                if (a[0] == "stats") yield return Stats(a[1], a.Length > 2 ? F(2) : 3, true);
                if (a[0] == "fps")
                {
                    render = 9999;
                    int f0 = Time.frameCount;
                    float t0 = Time.realtimeSinceStartup;
                    // lane J: GPU time per frame too, which the shared machine's CPU load does not hide
                    var gl = new System.Collections.Generic.List<double>();
                    var ft = new FrameTiming[1];
                    while (Time.realtimeSinceStartup - t0 < 2)
                    {
                        FrameTimingManager.CaptureFrameTimings();
                        if (FrameTimingManager.GetLatestTimings(1, ft) > 0 && ft[0].gpuFrameTime > 0) gl.Add(ft[0].gpuFrameTime);
                        yield return null;
                    }
                    gl.Sort();
                    Debug.Log($"BEETS fps {a[1]} {(Time.frameCount - f0) / (Time.realtimeSinceStartup - t0):0}");
                    Debug.Log($"BEETS gpu {a[1]} {(gl.Count > 0 ? gl[gl.Count / 2] : -1):0.000} n={gl.Count}");
                    render = 0;
                }
            }
        }
    }
}
