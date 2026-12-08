using System.Linq;
using System.Runtime.CompilerServices;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>Title screen, pause, farms and settings, plus moving around any menu with a controller.
    /// The upgrade book is in Book.cs.</summary>
    [DefaultExecutionOrder(60)]
    public partial class Menus : MonoBehaviour
    {
        public static Menus I;
        VisualElement main, menu, pause, settings, confirm, farms;
        Game G;
        VisualElement Root => Hud.I.Root;
        float camT;
        public bool Open => menu != null || pause != null || settings != null || confirm != null || farms != null || scrap != null;
        void Awake() => I = this;
        void OnDestroy() => In.Unplugged -= Unplugged;
        void Start()
        {
            G = Game.I;
            map = Resources.Load<Texture2D>("World/map");
            blur = new GameObject("Menu blur").AddComponent<Volume>();
            blur.isGlobal = true;
            blur.priority = 50;
            blur.weight = 0;
            blur.enabled = false;
            blurDof = blur.profile.Add<DepthOfField>(true);
            blurDof.mode.value = DepthOfFieldMode.Gaussian;
            blurDof.gaussianStart.value = 0;
            blurDof.gaussianEnd.value = .1f;
            blurDof.gaussianMaxRadius.value = 1.5f;
            blurDof.highQualitySampling.value = false;
            ring = Root.El("ring padonly");
            ring.usageHints = UsageHints.DynamicTransform;
            ring.style.left = 0;
            ring.style.top = 0;
            ring.style.opacity = 0;
            Settings.Load();
            SyncBlur();
            Title();
            In.Unplugged += Unplugged;
        }

        void Cursor(bool free)
        {
            UnityEngine.Cursor.lockState = free || In.Device == Device.Touch ? CursorLockMode.None : CursorLockMode.Locked;
            UnityEngine.Cursor.visible = free && In.Arrow;
            hadLock = false;
            if (!free) In.Hush();
        }
        bool hadLock;
        /// <summary>A browser gives the pointer back on Escape without telling the game, and only takes it again on a click.</summary>
        void WebPointer()
        {
            if (Application.platform != RuntimePlatform.WebGLPlayer || In.Device != Device.Keys || G.InMenu || Open) return;
            // lane V: ask the browser too; Unity's lockState stays Locked after Esc gave the pointer back, so this never paused
            bool locked = UnityEngine.Cursor.lockState == CursorLockMode.Locked && WebLock.Held;
            if (hadLock && !locked)
                Pause();
            else if (!locked && UnityEngine.InputSystem.Mouse.current?.leftButton.wasPressedThisFrame == true)
                UnityEngine.Cursor.lockState = CursorLockMode.Locked;
            hadLock = locked;
        }

        // ---- how menus appear ------------------------------------------------------------------
        Volume blur;
        DepthOfField blurDof;
        static bool blurAllowed = true;
        /// <summary>Gaussian DoF requires a full-scene depth prepass and extra blur passes, which stalls menu opens on
        /// Low quality and tile/mobile GPUs (including Android/Droid Deck via DXVK). The translucent veil already frames
        /// the menu cleanly there.</summary>
        public static void SyncBlur()
        {
            blurAllowed = Settings.Level > 0 && !Settings.Phone && !Settings.MobileGpu;
            if (!I || !I.blur) return;
            if (I.blurDof) I.blurDof.highQualitySampling.value = Settings.Level >= 2;
            if (!blurAllowed)
            {
                I.blur.weight = 0;
                I.blur.enabled = false;
            }
        }
        /// <summary>A layer over the game. It fades in, and whatever sits on it pops into place.</summary>
        VisualElement Veil(string cls = "", string name = null)
        {
            var v = Root.El(("fill veil pre " + cls).Trim(), name);
            v.usageHints = UsageHints.DynamicTransform;
            v.pickingMode = PickingMode.Position;
            v.schedule.Execute(() => v.RemoveFromClassList("pre")).StartingIn(15);
            return v;
        }
        VisualElement Box(VisualElement veil, string title, string name = null)
        {
            var b = veil.El("panel box", name);
            b.usageHints = UsageHints.DynamicTransform;
            b.Ribbon(title);
            return b;
        }
        /// <summary>Lane U: a page leaves the way it came (the veil fades and its panel shrinks a touch, 0.16 s) instead of
        /// vanishing in one frame. It is gone for the game at once: no longer the open page, takes no clicks, loses its
        /// name (so a page opened straight after is the one found by name).</summary>
        static void Close(ref VisualElement e)
        {
            var v = e;
            e = null;
            if (v == null) return;
            if (Feel.Old || v.panel == null || !v.ClassListContains("veil") && !v.ClassListContains("side"))
            {
                v.RemoveFromHierarchy();
                return;
            }
            v.name = null;
            v.pickingMode = PickingMode.Ignore;
            v.Query<VisualElement>().ForEach(x => x.pickingMode = PickingMode.Ignore);
            v.AddToClassList("pre");
            v.schedule.Execute(v.RemoveFromHierarchy).StartingIn(180);
        }

        // ---- controller focus ------------------------------------------------------------------
        VisualElement at, hints, hintsFor, ring, lastTop;
        /// <summary>A page from outside this class, such as the credits, that also needs its buttons to work.</summary>
        public VisualElement Extra;
        VisualElement Top => confirm ?? settings ?? farms ?? scrap ?? pause ?? menu ?? Extra ?? main;
        /// <summary>Where the player was on each page, so going back does not lose their place.</summary>
        readonly ConditionalWeakTable<VisualElement, VisualElement> places = new ConditionalWeakTable<VisualElement, VisualElement>();
        readonly ConditionalWeakTable<VisualElement, System.Action> hovered = new ConditionalWeakTable<VisualElement, System.Action>();
        /// <summary>Rows that left and right change in place.</summary>
        public static readonly ConditionalWeakTable<VisualElement, System.Action<int>> Adjust =
            new ConditionalWeakTable<VisualElement, System.Action<int>>();

        /// <summary>The line at the bottom that says which controller button does what on this page.</summary>
        void Hints(VisualElement top)
        {
            if (hints == null) hints = Root.El("hints padonly");
            if (top == hintsFor) return;
            hintsFor = top;
            hints.Clear();
            hints.Show(top != null);
            if (top == null) return;
            ring.BringToFront();
            hints.BringToFront();
            Root.Q("flash").BringToFront();
            Root.Q("fade").BringToFront();
            void H(string k, string t)
            {
                hints.Text(In.Pad(k), "pic");
                hints.Text(t, "h");
            }
            if (top == scrap && scrapBook)
            {
                H("[OK]", "Select");
                H("[PREV][NEXT]", "Change page");
                H("[BACK]", "Back");
                return;
            }
            if (top == menu)
            {
                if (tab == "Guide" || tab == "Awards")
                    H("[MOUSE]", "Scroll");
                else if (tab != "Map")
                    H("[OK]", "Buy");
                H("[PREV][NEXT]", "Change page");
                H("[BACK]", "Close");
                return;
            }
            H("[OK]", "Select");
            if (top == settings) H("[ADJUST]", "Change");
            if (top == pause)
                H("[BACK]", "Resume");
            else if (top != main && top != Extra)
                H("[BACK]", "Back");
        }
        void Unplugged()
        {
            if (!G.InMenu && !Open && !Cine.Playing && Extra == null && In.Bot == null) Pause();
        }
        static bool Usable(VisualElement e)
        {
            if (e.resolvedStyle.display == DisplayStyle.None || e.worldBound.width <= 0) return false;
            for (var p = e.parent; p != null; p = p.parent) // lane Z: the kept book's pages behind are moved away, not hidden
                if (IsAway(p)) return false;
            return true;
        }
        VisualElement Default(VisualElement top)
        {
            if (places.TryGetValue(top, out var was) && was.panel != null && Usable(was)) return was;
            var all = top.Query(null, "nav").Where(Usable).ToList();
            return all.FirstOrDefault(e => e.ClassListContains("first")) ??
                   all.FirstOrDefault(e => e.ClassListContains("tabb") && e.ClassListContains("on")) ?? all.FirstOrDefault();
        }
        void Focus(VisualElement e)
        {
            at?.RemoveFromClassList("focus");
            at = e;
            if (e == null) return;
            e.AddToClassList("focus");
            if (Top is VisualElement t)
            {
                places.Remove(t);
                places.Add(t, e);
            }
            for (var p = e.parent; p != null; p = p.parent)
                if (p is ScrollView v)
                {
                    v.ScrollTo(e);
                    break;
                }
            hovered.TryGetValue(e, out var h);
            h?.Invoke();
        }
        void Navigate()
        {
            var top = Top;
            Hints(top);
            if (top != null && In.Device != Device.Touch && UnityEngine.Cursor.lockState != CursorLockMode.Locked)
                UnityEngine.Cursor.visible = In.Arrow;
            if (top == null || In.Device != Device.Pad)
            {
                if (at != null) Focus(null);
                return;
            }
            if (at != null && (at.panel == null || !top.Contains(at)))
            {
                at.RemoveFromClassList("focus");
                at = null;
            }
            var d = In.Nav;
            if (at == null)
                Focus(Default(top));
            else if (d.x != 0 && Adjust.TryGetValue(at, out var change))
                change(d.x);
            else if (d != Vector2Int.zero)
            {
                Vector2 c = at.worldBound.center, dir = new Vector2(d.x, -d.y);
                VisualElement best = null;
                float score = 1e9f;
                navBuf.Clear();
                top.Query(null, "nav").ForEach(e => navBuf.Add(e));
                for (int i = 0; i < navBuf.Count; i++)
                {
                    var e = navBuf[i];
                    if (e == at || !Usable(e)) continue;
                    Vector2 v = e.worldBound.center - c;
                    float ahead = Vector2.Dot(v, dir), side = Mathf.Abs(Vector2.Dot(v, new Vector2(dir.y, dir.x)));
                    if (ahead < 4) continue;
                    float k = ahead + side * 2.4f;
                    if (k < score)
                    {
                        score = k;
                        best = e;
                    }
                }
                if (best != null)
                {
                    Focus(best);
                    Sfx.Play("hover", .3f);
                }
            }
            if (Mathf.Abs(In.Reel) > .2f && (top == menu ? list : top.Q<ScrollView>()) is ScrollView long_)
                long_.scrollOffset -= new Vector2(0, In.Reel * 1500 * Time.unscaledDeltaTime);
            if (In.Submit && at?.userData is System.Action a) a();
            if (In.BackDown && Extra == null && top != main) Back();
            if (top == scrap && In.Page != 0) ScrapPage(In.Page);
            if (menu != null && top == menu && In.Page != 0)
            {
                int i = System.Array.IndexOf(tabs, tab);
                Tab(tabs[(i + In.Page + tabs.Length) % tabs.Length]);
                Sfx.Play("click", .4f);
            }
        }
        readonly System.Collections.Generic.List<VisualElement> navBuf = new System.Collections.Generic.List<VisualElement>(64);
        /// <summary>A glowing ring glides to whatever the controller has selected. Positioned via GPU transform
        /// (DynamicTransform + translate/scale) instead of mutating left/top/width/height every frame, which dirtied
        /// Yoga layout on Root every frame while a menu was open with a controller.</summary>
        void Ring()
        {
            bool on = at != null && at.panel != null && !at.ClassListContains("item") && Usable(at);
            float dt = Time.unscaledDeltaTime;
            float wantOp = on ? 1 : 0;
            if (Mathf.Abs(ringOp - wantOp) > 1e-4f)
            {
                ringOp = Mathf.MoveTowards(ringOp, wantOp, dt * 9);
                ring.style.opacity = ringOp;
            }
            if (!on) return;
            var r = Root.WorldToLocal(at.worldBound);
            float k = ringAt.width < 1 || ringOp < .2f ? 1 : 1 - Mathf.Exp(-dt * 26);
            ringAt = new Rect(Vector2.Lerp(ringAt.position, r.position, k), Vector2.Lerp(ringAt.size, r.size, k));
            const float pad = 10;
            float w = ringAt.width + pad * 2, h = ringAt.height + pad * 2;
            if (Mathf.Abs(w - ringW) > .25f || Mathf.Abs(h - ringH) > .25f)
            {
                ringW = w;
                ringH = h;
                ring.style.width = w;
                ring.style.height = h;
            }
            ring.style.translate = new Translate(ringAt.x - pad, ringAt.y - pad);
            float pulse = Mathf.Sin(Time.unscaledTime * 5) * 1.2f;
            float sx = w > 1 ? 1 + (pulse * 2) / w : 1, sy = h > 1 ? 1 + (pulse * 2) / h : 1;
            ring.style.scale = new Scale(new Vector3(sx, sy, 1));
        }
        Rect ringAt;
        float ringOp, ringW = -1, ringH = -1;
        bool wasOpen;
        VisualElement hudEl;

        void Back()
        {
            Sfx.Play("close", .4f);
            if (confirm != null)
                Close(ref confirm);
            else if (settings != null)
                CloseSettings();
            else if (farms != null)
                Close(ref farms);
            else if (scrap != null)
                CloseScrap();
            else if (menu != null)
                CloseMenu();
            else if (pause != null)
                Resume();
        }
        void Update()
        {
            KeepBook();
            Garbage.Tick();
            Navigate();
            bool open = Open;
            float wantBlur = open && blurAllowed ? 1 : 0;
            if (blur.weight != wantBlur)
            {
                blur.weight = Mathf.MoveTowards(blur.weight, wantBlur, Time.unscaledDeltaTime * 6);
                blur.enabled = blur.weight > 1e-4f;
            }
            if (open != wasOpen)
            {
                wasOpen = open;
                (hudEl ??= Hud.I.Root.Q("hud")).EnableInClassList("under", open); // lane U: found once, not a tree search a frame
                main?.EnableInClassList("under", open);
            }
            if (G.InMenu)
            {
                MenuCam();
                TitleFx();
                return;
            }
            WebPointer();
            if (Extra != null) return;
            if (Cine.Playing && !open)
            {
                if (In.EscDown && !Story.Skip()) Pause(); // cutscenes and conversations skip instead
                return;
            }
            if (In.EscDown)
            {
                if (open)
                    Back();
                else
                    Pause();
            }
            else if (In.TabDown && pause == null && settings == null && scrap == null)
            {
                if (menu != null)
                    CloseMenu();
                else
                    OpenMenu(tab == "Map" ? "Player" : tab);
            }
            else if (In.MapDown && pause == null && settings == null && scrap == null && (menu == null || In.Device != Device.Pad))
            {
                if (menu != null)
                    CloseMenu();
                else
                    OpenMenu("Map");
            }
            if (menu != null && tab == "Map") Pins();
        }
        void LateUpdate() => Ring();
        void OnApplicationFocus(bool f)
        {
            if (!f && G && !G.InMenu && !Open && In.Bot == null && !Application.isEditor) Pause();
        }

        // ---- the first open of the book -----------------------------------------------------------
        /// <summary>Lane U: the first open of the book took ~30 ms to build and ~60 ms more to style, lay out and set its
        /// text. Lane Z: the book is now kept (Book.cs: WarmBook, KeepBook).</summary>
        static bool booked;

        // ---- title ---------------------------------------------------------------------------
        static string Summary(SaveData s) => $"{s.sold.Sum(x => (long)x) * 100 / Game.I.Beets.N}% harvested   {(int)s.time / 3600}h {(int)s.time / 60 % 60}m" +
                                             (s.ngplus > 0 ? $"   NG+{s.ngplus}" : s.finished ? "   Finished" : "");
        public void Title()
        {
            Cine.Abort();
            GetComponent<Tips>()?.Clear();
            G.InMenu = true;
            G.Paused = false;
            Time.timeScale = 1;
            Close(ref pause);
            ShutBook();
            Hud.I.ShowHud(false);
            Cursor(true);
            Close(ref main);
            if (!booked && !Feel.Old) StartCoroutine(WarmBook());
            main = Root.El("fill pre side", "main");
            var m = main;
            m.schedule.Execute(() => m.RemoveFromClassList("pre")).StartingIn(60);
            main.El("fill vig");
            main.El("fill shade");
            var top = main.El("left");
            Logo(top);
            var l = top.El("items");
            going = false;
            var s = G.HasSave ? G.Peek() : null;
            if (s != null)
                l.Item("play", "Continue", $"Farm {Game.Slot + 1}   {Summary(s)}", () => Go(G.Continue)).AddToClassList("first");
            l.Item("sprout", "New game", null,
                   () =>
                   {
                       int free = -1;
                       for (int i = Game.Slots - 1; i >= 0; i--)
                           if (G.Peek(i) == null) free = i;
                       if (free < 0)
                           Farms();
                       else
                       {
                           Game.Slot = free;
                           Go(() => G.NewGame());
                       }
                   });
            if (s != null) l.Item("farm", "My farms", null, Farms);
            if (s != null && s.finished)
                l.Item("again", "New game +", null,
                       () => Ask("New game +", "Replant everything and keep your upgrades, tools and souls. Beets sell for 25% more.",
                                 "Replant", () => Go(() => G.NewGame(true))));
            l.Item("gear", "Settings", null, OpenSettings);
            if (!Settings.Phone) l.Item("coffee", "Buy me a coffee", null, Coffee); // app stores want tips to go through them
            if (!Application.isMobilePlatform && !Game.Web && !Game.Console) l.Item("exit", "Quit", null, Application.Quit);
            Stagger(l, 420);
            main.Text($"v{Application.version}", "foot");
            if (!seen) // the very first look at the island comes up out of the dark
            {
                seen = true;
                Hud.I.FadeTo(1);
                Root.schedule.Execute(() => Hud.I.FadeTo(0)).StartingIn(120);
            }
            Ui.Snd("ui_whoosh", "whoosh", .3f);
            Root.Q("flash").BringToFront();
            Root.Q("fade").BringToFront();
        }
        public static void Coffee() => Application.OpenURL("https://buymeacoffee.com/nearbycoder");
        /// <summary>Pick one of the three farms, or clear one to start again.</summary>
        void Farms()
        {
            Close(ref farms);
            farms = Veil();
            var b = Box(farms, "My farms", "farms");
            var row = b.El("row plots");
            for (int i = 0; i < Game.Slots; i++)
            {
                int k = i;
                var s = G.Peek(i);
                var r = row.El("plot" + (k == Game.Slot && s != null ? " on" : ""));
                var shot = r.El("shot");
                if (s != null && Thumb.Load(k) is Texture2D t)
                    shot.style.backgroundImage = t;
                else
                    shot.Icon(s == null ? "sprout" : "farm");
                r.Text("Farm " + (k + 1), "n h");
                r.Text(s == null ? "Empty field" : Summary(s), "s");
                void Start()
                {
                    Game.Slot = k;
                    Close(ref farms);
                    Go(() => G.NewGame());
                }
                var go = r.Wide(s == null ? "sprout" : "play", s == null ? "Plant" : "Play", "alt",
                                () =>
                                {
                                    if (s == null)
                                        Start();
                                    else
                                    {
                                        Game.Slot = k;
                                        Close(ref farms);
                                        Go(G.Continue);
                                    }
                                });
                if (k == Game.Slot) go.AddToClassList("first");
                if (s != null)
                    r.Button("Start over", "link",
                             () => Ask($"Clear farm {k + 1}?", "Everything on this farm will be lost.", "Start over", Start));
            }
            b.Button("Back", "btn dim", Back);
        }
        void Dev() => Close(ref main);
        bool going, seen;
        /// <summary>Leave the title: the menu sweeps away, the screen dips to plum, and the farm fades up.</summary>
        void Go(System.Action a)
        {
            if (going) return;
            going = true;
            Close(ref confirm);
            Close(ref farms);
            Cursor(false);
            main?.AddToClassList("leaving");
            Ui.Snd("ui_whoosh", "whoosh", .45f);
            Hud.I.FadeTo(1);
            Root.schedule.Execute(() =>
                                  {
                                      Close(ref main);
                                      a();
                                      // lane Z: collect what the title, the warm-up and the loading left, under the plum
                                      // (a frame nobody sees); from here the collector runs only when told (Garbage.cs)
                                      Garbage.Begin();
                                      Hud.I.ShowHud(true);
                                      going = false;
                                      Root.schedule.Execute(() => Hud.I.FadeTo(0)).StartingIn(120);
                                  })
                .StartingIn(340);
        }
        /// <summary>The title camera drifts slowly over the east of the island with the Beetaloo standing behind it,
        /// keeping it to the right of the menu.</summary>
        void MenuCam()
        {
            var c = Camera.main;
            if (!c) return;
            camT += Time.deltaTime;
            Vector3 f = Game.Beetaloo + Vector3.up * 20;
            float a = Mathf.Deg2Rad * (236 + Mathf.Sin(camT * .035f) * 16), r = 122 + Mathf.Sin(camT * .05f + 1) * 12;
            Vector3 p = f + new Vector3(Mathf.Cos(a) * r, 0, Mathf.Sin(a) * r);
            p.y = Mathf.Max(G.W.Height(p.x, p.z) + 18, 30 + Mathf.Sin(camT * .07f) * 4);
            c.transform.position = p;
            c.transform.rotation = Quaternion.LookRotation(f - p) * Quaternion.Euler(-4, -15, 0);
            c.fieldOfView = 50;
        }
        void Ask(string t, string s, string ok, System.Action yes)
        {
            confirm = Veil();
            var b = Box(confirm, t);
            b.Text(s, "text");
            var r = b.El("row pair");
            r.Button("Cancel", "btn dim first", Back);
            r.Button(ok, "btn",
                     () =>
                     {
                         Close(ref confirm);
                         yes();
                     });
        }

        // ---- pause ------------------------------------------------------------------------------
        public void Pause()
        {
            G.Paused = true;
            Time.timeScale = 0;
            Cursor(true);
            pause = Veil("side", "pause");
            pause.El("fill shade");
            var b = pause.El("left");
            b.usageHints = UsageHints.DynamicTransform;
            var hd = b.El("row thead");
            hd.El("zapi");
            hd.Text("Paused", "title h");
            b.Item("play", "Resume", null, Resume).AddToClassList("first");
            b.Item("book", "Scrapbook", $"{Collect.BobbleCount + Collect.Count("postcard") + Collect.Count("tape") + Collect.SeedsFound} keepsakes found", () => OpenScrapbook());
            b.Item("gear", "Settings", null, OpenSettings);
            b.Item("help", "I'm stuck", "Puts you back on safe ground",
                   () =>
                   {
                       Resume();
                       G.Player.Unstuck();
                   });
            b.Item("home", "Back to the hub", null,
                   () =>
                   {
                       Resume();
                       Hud.I.Fade(() => G.Player.Place(G.Flags.Any(f => f.StartsWith("gate")) ? G.W.OnGround(-30, 0) : G.Player.Spawn, 90));
                   });
            b.Item("exit", "Save and quit", null,
                   () =>
                   {
                       G.Paused = false;
                       G.Save(sync: true, thumb: false);
                       Title();
                   });
            Stagger(b, 60);

            var c = pause.El("panel status");
            c.usageHints = UsageHints.DynamicTransform;
            c.Text("Next up", "cap h");
            foreach (var q in G.Goals())
            {
                var r = c.El("row todo");
                r.Plate(q.icon);
                r.Text(In.Lines(q.text), "t");
            }
            c.Text("This farm", "cap h");
            var g = c.El("row facts");
            void Fact(string icon, string v, string n)
            {
                var f = g.El("fact");
                f.Plate(icon);
                f.Text(v, "v h");
                f.Text(n, "s");
            }
            long sold = G.Beets.Sold.Sum(x => (long)x);
            Fact("beet", $"{sold * 100 / G.Beets.N}%", "harvested");
            Fact("duration", $"{(int)G.PlayTime / 3600}h {(int)G.PlayTime / 60 % 60}m", "on the farm");
            Fact("trophy", $"{G.Ach.Count}/{Achievements.All.Length}", "awards");
            // Save asynchronously after opening pause and skip the extra full-world thumbnail cam.Render() on this frame
            if (!Game.NoSave) G.Save(sync: false, thumb: false);
        }
        void Resume()
        {
            Close(ref pause);
            G.Paused = false;
            Time.timeScale = 1;
            Cursor(false);
        }
        void OpenSettings()
        {
            Close(ref settings);
            settings = Veil();
            Settings.Build(Box(settings, "Settings", "settings"), Back);
        }
        void CloseSettings()
        {
            Close(ref settings);
            Settings.Store();
        }
    }
}
