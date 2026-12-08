using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>The book of upgrades, with the map, the guide and the awards as its other pages.
    /// Lane Z (round 6): the book is built once and kept. Building a page (the Awards are ~360 elements and 120 labels)
    /// and then styling, laying out and drawing it cost 25-60 ms on every open. Now each page is made quietly ahead of
    /// time, a group a frame, while the book is closed, and opening the book or turning a page only moves elements and
    /// updates numbers and classes in place. A page whose make-up changes (a tool bought, a tip seen) is rebuilt the same
    /// way in the background; the map is still drawn fresh on each look (pins move).
    /// A closed book and the pages not in front are moved off the screen (<c>away</c>), not hidden with display:none,
    /// so they stay styled, laid out and meshed (display:none would throw that away and redo it on the next look).</summary>
    public partial class Menus
    {
        static readonly string[] tabs = { "Player", "Tools", "Robots", "Map", "Guide", "Awards" };
        static readonly string[] tabIcons = { "person", "tools", "robots", "map", "book", "trophy" };
        string tab = "Player";
        VisualElement panel, body, detail, book, tabBar, soulPurse;
        ScrollView list;
        Upgrade sel;
        Group selG;
        /// <summary>One page of the book, kept between looks.</summary>
        class Page
        {
            public string tab;
            public VisualElement root, detail;
            public ScrollView list;
            public Upgrade sel;
            public Group selG;
            /// <summary>What changes on the page after buying something, so it updates in place.</summary>
            public readonly List<System.Action> live = new List<System.Action>();
            public System.Action liveDetail;
            /// <summary>The shop's tiles (for the selection classes) and the awards' rows (for their order).</summary>
            public readonly List<(VisualElement e, Upgrade u, Group g)> tiles = new List<(VisualElement, Upgrade, Group)>();
            public readonly List<(VisualElement e, string id, int i)> rows = new List<(VisualElement, string, int)>();
            /// <summary>What the page was built from (owned tools, seen tips); -1 = not built.</summary>
            public int sig = -1;
            public IEnumerator making;
            public System.Action onShow;
            /// <summary>A shop page's groups, each refilled on its own when it changes (a tool bought).</summary>
            public readonly List<ShopGroup> groups = new List<ShopGroup>();
        }
        class ShopGroup
        {
            public Group g;
            public VisualElement box;
            public bool own;
            public readonly List<System.Action> live = new List<System.Action>();
        }
        readonly Dictionary<string, Page> bookPages = new Dictionary<string, Page>();
        Page cur;
        readonly List<System.Action> barLive = new List<System.Action>();
        readonly List<(VisualElement e, string k)> tabButtons = new List<(VisualElement, string)>();
        /// <summary>Lane Z test switch: "-bookhide none" hides the closed book and the pages behind with display:none
        /// instead of moving them away (to compare what showing costs).</summary>
        static readonly bool hideNone = System.Array.IndexOf(WebArgs.Get(), "-bookhide") is int hi && hi >= 0 &&
                                        hi + 1 < WebArgs.Get().Length && WebArgs.Get()[hi + 1] == "none";
        void Refresh()
        {
            foreach (var f in barLive) f();
            if (cur == null) return;
            foreach (var f in cur.live) f();
            foreach (var sg in cur.groups)
                foreach (var f in sg.live) f();
            cur.liveDetail?.Invoke();
        }

        public void OpenMenu(string t)
        {
            Cursor(true);
            G.Player.Frozen = true;
            MakeBook();
            menu = book;
            Away(book, false);
            book.pickingMode = PickingMode.Position;
            Fade(false);
            var b = book;
            b.schedule.Execute(() =>
                               {
                                   if (menu == b) Fade(true);
                               })
                .StartingIn(15);
            places.Remove(book);
            hintsFor = null;
            Sfx.Play("open", .6f);
            Show(t);
        }
        public void CloseMenu()
        {
            ShutBook();
            G.Player.Frozen = false;
            Cursor(false);
            Sfx.Play("close", .5f);
        }
        /// <summary>The book fades and shrinks a touch as it goes (as Close does for other pages), then moves away.</summary>
        void ShutBook()
        {
            if (menu == null) return;
            var b = menu;
            menu = null;
            b.pickingMode = PickingMode.Ignore;
            Fade(false);
            b.schedule.Execute(() =>
                               {
                                   if (menu != b) Away(b, true);
                               })
                .StartingIn(Feel.Old ? 0 : 180);
            if (tab == "Map") ClearMap();
        }
        void Tab(string k)
        {
            places.Remove(menu);
            hintsFor = null;
            Show(k);
        }
        static VisualElement Moving(VisualElement parent, string cls)
        {
            var e = new VisualElement { pickingMode = PickingMode.Ignore, usageHints = UsageHints.DynamicTransform };
            foreach (var c in cls.Split(' ')) e.AddToClassList(c);
            parent.Add(e);
            return e;
        }
        /// <summary>Lane AC: the book fades and its panel scales with inline styles (the transitions are in the sheet). A class
        /// (the old "pre"), the name, or the old "away" class changed on the book made UI Toolkit match every selector
        /// again for every element in it (all six pages), which was most of the 8-19 ms an open cost.</summary>
        void Fade(bool shown)
        {
            book.style.opacity = shown ? 1 : 0;
            panel.style.scale = new Scale(Vector2.one * (shown ? 1 : .98f));
        }
        /// <summary>What is moved away (Menus.Usable skips it): a set, not a class, for the same reason.</summary>
        static readonly HashSet<VisualElement> awaySet = new HashSet<VisualElement>();
        static bool IsAway(VisualElement e) => awaySet.Contains(e);
        /// <summary>Off the screen (still styled and laid out, without drawing or receiving opacity updates) or back.</summary>
        static void Away(VisualElement e, bool away)
        {
            if (away) awaySet.Add(e);
            else awaySet.Remove(e);
            if (hideNone)
                e.style.display = away ? DisplayStyle.None : DisplayStyle.Flex;
            else
            {
                e.style.translate = away ? new Translate(-30000, 0) : new Translate(0, 0);
                e.style.visibility = away ? Visibility.Hidden : Visibility.Visible;
            }
        }

        // ---- the book and its pages -----------------------------------------------------------------
        /// <summary>The book's frame and tab bar (once); its pages fill in as they are needed.</summary>
        void MakeBook()
        {
            if (book != null && book.panel != null) return;
            // moved away and back, and scaled as it opens: a transform the GPU applies, instead of UI Toolkit
            // re-transforming every vertex of the book on the CPU each time (hints are set before joining the panel)
            book = Moving(Root, "fill veil");
            book.name = "menu"; // for the harness's lookups; set once (see Fade)
            book.pickingMode = PickingMode.Ignore;
            Away(book, true);
            panel = Moving(book, "book");
            Fade(false);
            bookPages.Clear();
            cur = null;
            barLive.Clear();
            tabButtons.Clear();
            tabBar = panel.El("tabs");
            tabBar.Text(In.Pad("[PREV]"), "pic padonly");
            for (int i = 0; i < tabs.Length; i++)
            {
                string k = tabs[i];
                var b = tabBar.El("tabb row");
                b.Icon(tabIcons[i]);
                b.Text(k, "h");
                b.Click(() => Tab(k));
                tabButtons.Add((b, k));
            }
            tabBar.Text(In.Pad("[NEXT]"), "pic padonly");
            tabBar.El("grow");
            VisualElement Purse(string icon, System.Func<string> v)
            {
                var r = tabBar.El("row purse");
                r.Icon(icon).EnableInClassList("art", icon == "coin");
                var n = r.Text(v(), "h");
                barLive.Add(() => n.text = v());
                return r;
            }
            soulPurse = Purse("soul", () => G.Souls.ToString());
            Purse("coin", () => Hud.Money(G.Coins));
            var x = tabBar.El("shut");
            x.Text("×", "h");
            x.Click(CloseMenu);
            body = panel.El("panel").El("pages");
            body.style.flexGrow = 1;
            body.style.flexShrink = 1;
            body.style.minHeight = 0;
            foreach (var k in tabs) bookPages[k] = new Page { tab = k };
        }
        /// <summary>Turn to a page: it comes to the front with its numbers brought up to date.</summary>
        void Show(string k)
        {
            tab = k;
            var p = bookPages[k];
            foreach (var (e, t) in tabButtons) e.EnableInClassList("on", t == k);
            soulPurse.Show(G.Souls > 0 || k == "Tools");
            if (p.making != null) // still being made in the background: finish it now
                while (p.making != null && p.making.MoveNext()) { }
            p.making = null;
            if (p.sig != Sig(k) && !Regroup(p)) Make(p, false);
            foreach (var q in bookPages.Values)
                if (q.root != null)
                    Away(q.root, q != p);
            Use(p);
            p.onShow?.Invoke();
            Refresh();
        }
        /// <summary>The page's parts become the book's current ones (the controller, the harness and the buy buttons use them).</summary>
        void Use(Page p)
        {
            cur = p;
            list = p.list;
            detail = p.detail;
            sel = p.sel;
            selG = p.selG;
        }
        /// <summary>What a page is made from: the tools owned (Tools), the tips seen (Guide); 0 for the rest.</summary>
        int Sig(string k)
        {
            int h = 17;
            if (k == "Tools")
                foreach (var t in G.Tools) h = h * 31 + t.GetHashCode();
            else if (k == "Guide")
                for (int i = 0; i < Tips.All.Count; i++)
                    if (Tips.All[i].Seen) h = h * 31 + i;
            return h & int.MaxValue;
        }
        /// <summary>Make a page afresh, at once or a group a frame (quiet: the book is closed, nobody waits).</summary>
        void Make(Page p, bool quiet)
        {
            var old = p.root;
            var e = Build(p);
            if (!quiet)
            {
                while (e.MoveNext()) { }
                Gone(old);
                return;
            }
            p.making = Quiet(p, e, old);
        }
        IEnumerator Quiet(Page p, IEnumerator e, VisualElement old)
        {
            while (e.MoveNext()) yield return null;
            Gone(old);
        }
        static void Gone(VisualElement old)
        {
            if (old == null) return;
            awaySet.Remove(old);
            old.RemoveFromHierarchy();
        }
        /// <summary>Builds a page, yielding after each piece so a quiet build spreads over frames.</summary>
        IEnumerator Build(Page p)
        {
            p.live.Clear();
            p.groups.Clear();
            p.liveDetail = null;
            p.tiles.Clear();
            p.rows.Clear();
            p.onShow = null;
            p.sig = Sig(p.tab);
            p.root = Moving(body, "body");
            var s = p.root.style;
            s.position = Position.Absolute;
            s.left = s.right = s.top = s.bottom = 0;
            Away(p.root, menu == null || p.tab != tab);
            p.list = null;
            p.detail = null;
            if (p.tab == "Map")
            {
                p.onShow = BuildMap;
                yield break;
            }
            p.list = new ScrollView(ScrollViewMode.Vertical) { horizontalScrollerVisibility = ScrollerVisibility.Hidden };
            p.list.AddToClassList("list");
            p.list.mouseWheelScrollSize = 900;
            p.root.Add(p.list);
            var e = p.tab == "Awards" ? BuildAwards(p) : p.tab == "Guide" ? BuildGuide(p) : BuildShop(p);
            while (e.MoveNext()) yield return null;
        }

        /// <summary>Lane U, then lane Z: the book is made once, unseen, behind the title while it fades in; KeepBook
        /// then fills in its pages a group a frame, and later remakes in the background any page whose make-up changed.</summary>
        IEnumerator WarmBook()
        {
            booked = true;
            yield return null;
            yield return null;
            MakeBook();
            bookCheck = 0;
        }
        float bookCheck;
        int achShown = -1;
        /// <summary>Twice a second while the book is shut: remake (a group a frame) the first page that no longer matches the game.</summary>
        void KeepBook()
        {
            if (book == null || menu != null || Feel.Old) return;
            foreach (var p in bookPages.Values)
                if (p.making != null)
                {
                    if (!p.making.MoveNext()) p.making = null;
                    return;
                }
            if ((bookCheck -= Time.unscaledDeltaTime) > 0) return;
            bookCheck = .5f;
            // lane AC: a new award re-sorts the Awards list now, unseen, instead of on the next look
            if (G.Ach.Count != achShown && bookPages.TryGetValue("Awards", out var aw) && aw.root != null && aw.making == null && aw.onShow != null)
            {
                achShown = G.Ach.Count;
                aw.onShow();
                return;
            }
            foreach (var k in tabs)
            {
                var p = bookPages[k];
                if (k == "Map" ? p.root == null : p.sig != Sig(k))
                {
                    if (!Regroup(p)) Make(p, true);
                    return;
                }
            }
        }

        // ---- upgrades ------------------------------------------------------------------------------
        IEnumerator BuildShop(Page p)
        {
            string t = p.tab;
            foreach (var g in Upgrades.Tab(t))
            {
                var sg = new ShopGroup { g = g, box = p.list.El("group") };
                p.groups.Add(sg);
                if (Fill(p, sg, t != "Tools" || G.Tools.Contains(g.id))) yield return null;
            }
            p.detail = p.root.El("detail");
            // each look starts on the cheapest upgrade of the first group owned, as a freshly built page did
            p.onShow = () =>
                       {
                           p.sel = Upgrades.Tab(t)
                                       .FirstOrDefault(g => t != "Tools" || G.Tools.Contains(g.id))
                                       ?.ups.OrderBy(u => G.Maxed(u) ? 1e9f : G.Cost(u))
                                       .First();
                           p.selG = null;
                           Picked(p);
                           foreach (var (e, _, _) in p.tiles) e.EnableInClassList("first", e.ClassListContains("on"));
                           Use(p);
                           Detail(p);
                       };
        }
        /// <summary>A shop group's heading and tiles, or (not owned yet) its heading and where it is sold. Returns
        /// whether it made tiles (worth a frame of its own in a quiet build).</summary>
        bool Fill(Page p, ShopGroup sg, bool own)
        {
            var g = sg.g;
            var box = sg.box;
            sg.own = own;
            sg.live.Clear();
            box.EnableInClassList("off", !own);
            var h = box.El("row ghead");
            if (g.icon.StartsWith("t_")) h.Icon(g.icon);
            h.Text(g.name, "h");
            if (!own)
            {
                h.Text(g.where ?? "Sold in the Shed", "where");
                return false;
            }
            h.El("rule");
            var count = h.Text("", "count");
            sg.live.Add(() =>
                        {
                            int lv = 0, max = 0;
                            foreach (var u in g.ups)
                            {
                                lv += G.Lv(u.id);
                                max += u.Max;
                            }
                            string c = lv == max ? "Complete" : $"{lv} / {max}";
                            if (count.text != c) count.text = c;
                            count.EnableInClassList("done", lv == max);
                        });
            var w = box.El("tiles");
            foreach (var u in g.ups) Tile(p, sg.live, w, u);
            if (g.ability != null) Soul(p, sg.live, w, g);
            return true;
        }
        /// <summary>A shop page brought up to date in place: only the groups whose tool was bought (or lost, a new farm)
        /// are refilled; the rest of the page stays as it is. False if the page has to be made afresh.</summary>
        bool Regroup(Page p)
        {
            if (p.tab != "Tools" || p.root == null || p.making != null || p.groups.Count == 0) return false;
            var gs = Upgrades.Tab(p.tab);
            if (gs.Count() != p.groups.Count) return false;
            int i = 0;
            foreach (var g in gs)
                if (p.groups[i++].g != g) return false;
            foreach (var sg in p.groups)
            {
                bool own = G.Tools.Contains(sg.g.id);
                if (own == sg.own) continue;
                for (int k = p.tiles.Count - 1; k >= 0; k--)
                {
                    var (e, u, gg) = p.tiles[k];
                    if (gg != sg.g && (u == null || !sg.g.ups.Contains(u))) continue;
                    hovered.Remove(e);
                    p.tiles.RemoveAt(k);
                }
                sg.box.Clear();
                Fill(p, sg, own);
            }
            p.sig = Sig(p.tab);
            return true;
        }
        /// <summary>The selected tile (and only it) has "on".</summary>
        static void Picked(Page p)
        {
            foreach (var (e, u, g) in p.tiles) e.EnableInClassList("on", u != null ? u == p.sel : g == p.selG);
        }
        void Tile(Page p, List<System.Action> live, VisualElement w, Upgrade u)
        {
            var e = w.El("tile");
            p.tiles.Add((e, u, null));
            e.Plate(u.icon);
            e.Text(u.name, "n");
            var pips = Pips(e, u.Max);
            var price = Price(e);
            live.Add(() =>
                       {
                           bool max = G.Maxed(u);
                           e.EnableInClassList("max", max);
                           e.EnableInClassList("can", !max && G.Coins >= G.Cost(u));
                           pips(G.Lv(u.id));
                           price(max ? "check" : "coin", max ? "Max" : Hud.Money(G.Cost(u)));
                       });
            Pick(p, e, () => p.sel == u,
                 () =>
                 {
                     p.sel = sel = u;
                     p.selG = selG = null;
                     Detail(p);
                 },
                 () => G.Buy(u));
        }
        void Soul(Page p, List<System.Action> live, VisualElement w, Group g)
        {
            var e = w.El("tile soul");
            p.tiles.Add((e, null, g));
            e.Plate("soul");
            e.Text(g.ability, "n");
            e.El("pips");
            var price = Price(e);
            live.Add(() =>
                       {
                           bool have = G.Ability(g.id), can = !have && G.Maxed(g) && G.Souls >= g.souls;
                           e.EnableInClassList("max", have);
                           e.EnableInClassList("can", can);
                           e.EnableInClassList("off", !have && !can);
                           price(have ? "check" : "soul", have ? "Owned" : g.souls.ToString());
                       });
            Pick(p, e, () => p.selG == g,
                 () =>
                 {
                     p.selG = selG = g;
                     p.sel = sel = null;
                     Detail(p);
                 },
                 () => G.BuyAbility(g));
        }
        static System.Action<int> Pips(VisualElement e, int max)
        {
            var p = e.El("pips");
            for (int i = 0; i < max; i++) p.El("pip");
            return on =>
                   {
                       for (int i = 0; i < max; i++) p[i].EnableInClassList("on", i < on);
                   };
        }
        static System.Action<string, string> Price(VisualElement e)
        {
            var r = e.El("price row");
            var i = r.Icon("coin");
            var n = r.Text("", "h");
            string was = null;
            return (icon, t) =>
                   {
                       if (icon != was) // an inline style set again restyles the element, even to the same picture
                       {
                           was = icon;
                           i.style.backgroundImage = Ui.Tex(icon);
                           i.EnableInClassList("art", icon == "coin");
                       }
                       if (n.text != t) n.text = t;
                   };
        }
        /// <summary>Hover shows a tile's details and a click buys it. On a touch screen the first tap only shows the details.</summary>
        void Pick(Page p, VisualElement e, System.Func<bool> on, System.Action show, System.Func<bool> buy)
        {
            e.pickingMode = PickingMode.Position;
            e.AddToClassList("nav");
            void Show()
            {
                if (on()) return;
                show();
                Picked(p);
                Sfx.Play("hover", .25f);
            }
            void Buy()
            {
                if (!on()) Show();
                if (!buy()) return;
                Refresh();
                e.AddToClassList("bought");
                e.schedule.Execute(() => e.RemoveFromClassList("bought")).StartingIn(110);
                e.Burst();
            }
            hovered.Remove(e);
            hovered.Add(e, Show);
            e.userData = (System.Action)Buy;
            e.RegisterCallback<PointerEnterEvent>(_ =>
                                                  {
                                                      if (In.Device != Device.Touch) Show();
                                                  });
            e.RegisterCallback<ClickEvent>(_ =>
                                           {
                                               if (In.Device == Device.Touch && !on())
                                                   Show();
                                               else
                                                   Buy();
                                           });
        }
        static string Num(float v) => v >= 100 || Mathf.Approximately(v, Mathf.Round(v)) ? v.ToString("0") : v.ToString("0.##");
        void Detail(Page p)
        {
            var detail = p.detail;
            detail.Clear();
            p.liveDetail = null;
            if (p.selG != null)
            {
                var g = p.selG;
                detail.Plate("soul", "soul");
                detail.Text(g.ability, "n h");
                detail.Text(g.abilityDesc, "d");
                detail.El("grow");
                if (G.Ability(g.id))
                    detail.Text("Owned", "owned h");
                else if (!G.Maxed(g))
                    detail.Text($"Max out {g.name} first", "d");
                else
                    detail.Wide("soul", $"Unlock for {g.souls}", G.Souls < g.souls ? "dim" : "violet",
                                () =>
                                {
                                    if (!G.BuyAbility(g)) return;
                                    Refresh();
                                    Detail(p);
                                });
                return;
            }
            var u = p.sel;
            if (u == null)
            {
                detail.Plate("lock");
                detail.Text("No tools yet", "n h");
                detail.Text("Tilly sells the first ones in the Shed. Each tool brings upgrades of its own.", "d");
                return;
            }
            bool maxed = G.Maxed(u);
            detail.Plate(u.icon);
            detail.Text(u.name, "n h");
            detail.Text(u.desc, "d");
            var level = detail.Text("", "lv");
            var pips = Pips(detail, u.Max);
            detail.El("grow");
            Label from = null, to = null, buy = null;
            VisualElement wide = null;
            if (u.unit != "")
            {
                var r = detail.El("row change");
                from = r.Text("", "h");
                if (!maxed)
                {
                    r.Icon("arrow");
                    to = r.Text("", "h to");
                }
                detail.Text(u.unit, "u");
            }
            detail.El("grow");
            if (maxed)
                detail.Text("Maxed out", "owned h");
            else
            {
                wide = detail.Wide("coin", "", "alt",
                                   () =>
                                   {
                                       if (G.Buy(u)) Refresh();
                                   });
                buy = wide.Q<Label>();
            }
            p.liveDetail = () =>
                           {
                               if (G.Maxed(u) != maxed)
                               {
                                   Detail(p);
                                   return;
                               }
                               int l = G.Lv(u.id);
                               level.text = $"Level {l} / {u.Max}";
                               pips(l);
                               if (from != null) from.text = Num(u.v[l]);
                               if (to != null) to.text = Num(u.v[l + 1]);
                               if (maxed) return;
                               buy.text = "Buy for " + Hud.Money(G.Cost(u));
                               wide.EnableInClassList("dim", G.Coins < G.Cost(u));
                               wide.EnableInClassList("alt", G.Coins >= G.Cost(u));
                           };
            p.liveDetail();
        }

        // ---- guide and awards ----------------------------------------------------------------------
        IEnumerator BuildGuide(Page p)
        {
            var w = p.list.El("tiles");
            int n = 0;
            foreach (var q in Tips.All.Where(x => x.Seen))
            {
                var r = w.El("guide row");
                r.Plate(q.icon);
                var c = r.El("grow");
                c.Text(q.title, "n h");
                c.Text(In.Lines(q.text), "s");
                if (++n % 6 == 0) yield return null;
            }
            int more = Tips.All.Count(x => !x.Seen);
            if (more == 0) yield break;
            var m = w.El("guide row new");
            m.Plate("help");
            m.Text($"{more} more to discover on the farm", "n h");
        }
        /// <summary>Every award once; each look only flips the won ones on and puts them first.</summary>
        IEnumerator BuildAwards(Page p)
        {
            var w = p.list.El("tiles");
            var all = Achievements.All;
            for (int i = 0; i < all.Length; i++)
            {
                var a = all[i];
                var e = w.El("award row");
                e.Plate("trophy");
                var c = e.El("grow");
                c.Text(a.name, "n h");
                c.Text(a.desc, "s");
                p.rows.Add((e, a.id, i));
                if (i % 8 == 7) yield return null;
            }
            var d = p.detail = p.root.El("detail");
            d.Plate("trophy", "gold");
            var won = d.Text("", "n h");
            d.Text("awards", "d");
            Label S(string icon, string a)
            {
                var r = d.El("row stat");
                r.Icon(icon);
                r.Text(a, "l");
                return r.Text("", "h");
            }
            Label sold = S("price", "Beets sold"), figs = S("star", "Bobbleheads"), targets = S("accuracy", "Targets"), time = S("duration", "Time");
            int order = -1;
            p.onShow = () =>
                       {
                           int got = 0;
                           foreach (var (e, id, _) in p.rows)
                           {
                               bool on = G.Ach.Contains(id);
                               e.EnableInClassList("on", on);
                               if (on) got = got * 31 + id.GetHashCode();
                           }
                           if (got != order) // won ones first, each group in the list's own order
                           {
                               order = got;
                               w.Sort((x, y) => Rank(p, x) - Rank(p, y));
                           }
                           Set(won, $"{G.Ach.Count} / {Achievements.All.Length}");
                           Set(sold, G.TotalSold.ToString("N0"));
                           int tg = 0;
                           foreach (var fl in G.Flags)
                               if (fl.StartsWith("target", System.StringComparison.Ordinal)) tg++;
                           Set(figs, Collect.BobbleCount + " / 30"); // lane AS: the sequel's set (the first game had ten figurines)
                           Set(targets, tg.ToString());
                           Set(time, $"{(int)G.PlayTime / 3600}h {(int)G.PlayTime / 60 % 60}m");
                       };
        }
        static int Rank(Page p, VisualElement e)
        {
            foreach (var (r, _, i) in p.rows)
                if (r == e) return (r.ClassListContains("on") ? 0 : 1000) + i;
            return 2000;
        }
        static void Set(Label l, string t)
        {
            if (l.text != t) l.text = t;
        }

        // ---- map -------------------------------------------------------------------------------------
        Texture2D map;
        VisualElement sheet, me;
        readonly List<(VisualElement e, Robot r, float px, float py)> bots = new List<(VisualElement, Robot, float, float)>();
        static Fountain[] mapFountains;
        static Gate[] mapGates;
        float pinsT, mePx = -999, mePy = -999, meYaw = -999;
        /// <summary>The map is drawn fresh on each look (pins, field numbers and gates move); it is light.</summary>
        void BuildMap()
        {
            var p = bookPages["Map"];
            p.root.Clear();
            bots.Clear();
            pinsT = 0;
            mePx = mePy = meYaw = -999;
            var m = p.root.El(null, "map");
            sheet = m.El("sheet");
            sheet.style.backgroundImage = map;
            m.RegisterCallback<GeometryChangedEvent>(_ =>
                                                     {
                                                         float k = Mathf.Min(m.resolvedStyle.width / map.width, m.resolvedStyle.height / map.height);
                                                         sheet.style.width = map.width * k;
                                                         sheet.style.height = map.height * k;
                                                     });
            for (int i = 0; i < G.W.Meta.fields.Length; i++)
            {
                var f = G.W.Meta.fields[i];
                if (f.zone == 8 || f.zone >= 10 && !G.Flags.Contains("seen" + f.zone)) continue;
                bool done = G.FieldIsDone(i);
                var l = sheet.Text(done ? "Done" : $"{100 * G.Beets.Sold[i] / f.count}%", "lab h" + (done ? " done" : ""));
                Put(l, new Vector3(f.x, 0, f.z));
            }
            foreach (var c in SellChute.All)
                if (c.Open && c.zone != 8) Pin(c.transform.position, "chute");
            if (mapFountains == null || mapFountains.Length > 0 && !mapFountains[0])
                mapFountains = FindObjectsByType<Fountain>(FindObjectsSortMode.None);
            foreach (var f in mapFountains)
                if (f && f.transform.position.y > -15) Pin(f.transform.position, "fountain");
            if (mapGates == null || mapGates.Length > 0 && !mapGates[0])
                mapGates = FindObjectsByType<Gate>(FindObjectsSortMode.None);
            foreach (var g in mapGates)
                if (g && !G.Flags.Contains(g.uid)) Pin(g.transform.position, G.HasKey(g.zone) ? "key" : "lock");
            foreach (var r in Robot.All)
                if (r.Fixed && r.transform.position.y > -15)
                {
                    var pe = Pin(r.transform.position, "robots");
                    bots.Add((pe, r, -999, -999));
                }
            foreach (var q in G.Goals())
                if (q.at is Vector3 gp) Pin(Route.To(new Vector3(0, 5, 0), gp), q.icon).AddToClassList("goal");
            me = Pin(Vector3.zero, "arrow");
            me.usageHints = UsageHints.DynamicTransform;
            Pins();

            var detail = p.detail = p.root.El("detail keys");
            this.detail = detail;
            detail.Text("Gates", "cap h");
            for (int z = 0; z < Game.Gated; z++)
            {
                bool open = G.IsOpen(z);
                var r = detail.El("row gate" + (open ? " done" : G.HasKey(z) ? " have" : ""));
                r.Plate(open ? "check" : G.HasKey(z) ? "key" : "lock");
                var c = r.El("grow");
                c.Text(WorldData.ZoneName(z), "n h");
                if (!open) c.Text(G.KeyHint(z), "s");
            }
            detail.El("grow");
            var leg = detail.El("legend");
            void Key(string icon, string t)
            {
                var r = leg.El("row");
                r.Icon(icon, "icon " + icon);
                r.Text(t);
            }
            Key("chute", "Beet chute");
            Key("fountain", "Fountain");
            Key("robots", "Robot");
            Key("arrow", "You");
        }
        /// <summary>The map's pins go with the look (nothing to move while the book is shut).</summary>
        void ClearMap()
        {
            me = null;
            bots.Clear();
        }
        VisualElement Pin(Vector3 p, string icon)
        {
            var e = sheet.El("pin " + icon);
            e.Icon(icon, "icon " + icon);
            Put(e, p);
            return e;
        }
        void Put(VisualElement e, Vector3 p)
        {
            var r = G.W.Meta.mapRect;
            e.style.left = Length.Percent(100 * Mathf.InverseLerp(r.x0, r.x1, p.x));
            e.style.top = Length.Percent(100 * (1 - Mathf.InverseLerp(r.z0, r.z1, p.z)));
        }
        void Pins()
        {
            if (me == null) return;
            var r = G.W.Meta.mapRect;
            if ((pinsT -= Time.unscaledDeltaTime) <= 0)
            {
                pinsT = .16f;
                for (int i = 0; i < bots.Count; i++)
                {
                    var b = bots[i];
                    if (!b.r) continue;
                    var bp = b.r.transform.position;
                    float px = 100 * Mathf.InverseLerp(r.x0, r.x1, bp.x), py = 100 * (1 - Mathf.InverseLerp(r.z0, r.z1, bp.z));
                    if (Mathf.Abs(px - b.px) > .05f || Mathf.Abs(py - b.py) > .05f)
                    {
                        b.e.style.left = Length.Percent(px);
                        b.e.style.top = Length.Percent(py);
                        bots[i] = (b.e, b.r, px, py);
                    }
                }
            }
            var mp = G.Player.transform.position;
            float mx = 100 * Mathf.InverseLerp(r.x0, r.x1, mp.x), my = 100 * (1 - Mathf.InverseLerp(r.z0, r.z1, mp.z));
            if (Mathf.Abs(mx - mePx) > .05f || Mathf.Abs(my - mePy) > .05f)
            {
                mePx = mx;
                mePy = my;
                me.style.left = Length.Percent(mx);
                me.style.top = Length.Percent(my);
            }
            float yaw = G.Player.Yaw;
            if (Mathf.Abs(yaw - meYaw) > .5f)
            {
                meYaw = yaw;
                me.style.rotate = new Rotate(yaw);
            }
            me.Show(mp.y > -15);
        }
    }
}
