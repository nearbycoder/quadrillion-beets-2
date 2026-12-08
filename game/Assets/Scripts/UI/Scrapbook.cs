using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>
    /// The Scrapbook (from the pause menu): bobbleheads, postcards, tapes, seeds, bullseyes and stats. The same layer
    /// shows the postcard you just picked up, the jukebox and the Beet Rail map.
    /// </summary>
    public partial class Menus
    {
        static readonly string[] pages = { "Bobbleheads", "Postcards", "Tapes", "Seeds", "Bullseyes", "Stats" };
        static readonly string[] pageIcons = { "star", "picture", "music", "sprout", "accuracy", "trophy" };
        VisualElement scrap, scrapPanel, scrapDetail;
        ScrollView scrapList;
        string page = "Bobbleheads";
        bool scrapWorld, scrapBook, postcardOpen;
        public bool ScrapOpen => scrap != null;
        public bool PostcardOpen => scrap != null && postcardOpen;

        // ---- opening and closing --------------------------------------------------------------------------
        VisualElement OpenScrap(bool world, string cls)
        {
            Close(ref scrap);
            scrapWorld = world;
            scrapBook = postcardOpen = false;
            if (world)
            {
                G.Player.Frozen = true;
                Cursor(true);
            }
            EnsureScrapStyle();
            scrap = Veil(cls, "scrap");
            Sfx.Play("open", .6f);
            return scrap;
        }
        public void CloseScrap()
        {
            if (scrap == null) return;
            Close(ref scrap);
            pause?.Show(true);
            Sfx.Play("close", .5f);
            if (!scrapWorld) return;
            G.Player.Frozen = false;
            Cursor(false);
        }
        static StyleSheet scrapStyle;
        void EnsureScrapStyle()
        {
            if (!scrapStyle) scrapStyle = Resources.Load<StyleSheet>("UI/scrap");
            if (scrapStyle && !Root.styleSheets.Contains(scrapStyle)) Root.styleSheets.Add(scrapStyle);
        }
        /// <summary>Change page with the shoulder buttons.</summary>
        void ScrapPage(int d)
        {
            if (!scrapBook) return;
            int i = System.Array.IndexOf(pages, page);
            ScrapTab(pages[(i + d + pages.Length) % pages.Length]);
            Sfx.Play("click", .4f);
        }

        // ---- the scrapbook ---------------------------------------------------------------------------------
        public void OpenScrapbook(string p = null)
        {
            if (p != null) page = p;
            OpenScrap(false, "scrapbook");
            scrapBook = true;
            pause?.Show(false); // the book covers the pause menu; it comes back on close
            scrapPanel = scrap.El("book");
            BuildScrap();
        }
        void ScrapTab(string p)
        {
            page = p;
            places.Remove(scrap);
            hintsFor = null;
            BuildScrap();
        }
        static string Of(int n, int all) => $"{n}/{all}";
        static Target[] scrapTargets;
        static SeedBed[] scrapBeds;
        static Target[] AllTargets() => scrapTargets != null && (scrapTargets.Length == 0 || scrapTargets[0])
            ? scrapTargets : scrapTargets = FindObjectsByType<Target>(FindObjectsInactive.Include, FindObjectsSortMode.None);
        static SeedBed[] AllBeds() => scrapBeds != null && (scrapBeds.Length == 0 || scrapBeds[0])
            ? scrapBeds : scrapBeds = FindObjectsByType<SeedBed>(FindObjectsInactive.Include, FindObjectsSortMode.None);
        int PageCount(string p, out int all)
        {
            switch (p)
            {
            case "Bobbleheads":
                all = Collect.Bobbles.Length;
                return Collect.BobbleCount;
            case "Postcards":
                all = Collect.Postcards.Length;
                return Collect.Count("postcard");
            case "Tapes":
                all = Collect.Tapes.Length;
                return Collect.Count("tape");
            case "Seeds":
                all = Collect.SeedCount;
                return Collect.SeedsFound;
            case "Bullseyes":
                all = AllTargets().Length;
                return G.Flags.Count(f => f.StartsWith("target"));
            }
            all = 0;
            return 0;
        }
        void BuildScrap()
        {
            scrapPanel.Clear();
            var t = scrapPanel.El("tabs");
            t.Text(In.Pad("[PREV]"), "pic padonly");
            for (int i = 0; i < pages.Length; i++)
            {
                string k = pages[i];
                var b = t.El("tabb row" + (k == page ? " on" : ""));
                b.Icon(pageIcons[i]);
                b.Text(k, "h");
                int n = PageCount(k, out int all);
                if (all > 0) b.Text(Of(n, all), "num" + (n >= all ? " done" : ""));
                b.Click(() => ScrapTab(k));
            }
            t.Text(In.Pad("[NEXT]"), "pic padonly");
            t.El("grow");
            var x = t.El("shut");
            x.Text("×", "h");
            x.Click(CloseScrap);
            var body = scrapPanel.El("panel").El("body");
            scrapList = new ScrollView(ScrollViewMode.Vertical) { horizontalScrollerVisibility = ScrollerVisibility.Hidden };
            scrapList.AddToClassList("list");
            scrapList.mouseWheelScrollSize = 900;
            body.Add(scrapList);
            scrapDetail = body.El("detail scrapd");
            switch (page)
            {
            case "Bobbleheads":
                BobblePage();
                break;
            case "Postcards":
                PostcardPage();
                break;
            case "Tapes":
                TapePage();
                break;
            case "Seeds":
                SeedPage();
                break;
            case "Bullseyes":
                TargetPage();
                break;
            default:
                StatsPage();
                break;
            }
        }
        /// <summary>A card in a grid: hovering or the controller landing on it shows it on the right; a click does the same.</summary>
        void Card(VisualElement e, System.Action show, System.Action press = null)
        {
            e.Click(() =>
                    {
                        Mark(e);
                        show();
                        press?.Invoke();
                    });
            void Hover()
            {
                if (e.ClassListContains("on")) return;
                Mark(e);
                show();
            }
            hovered.Remove(e);
            hovered.Add(e, Hover);
            e.RegisterCallback<PointerEnterEvent>(_ =>
                                                  {
                                                      if (In.Device != Device.Touch) Hover();
                                                  });
        }
        void Mark(VisualElement e) => scrapList.Query(null, "nav").ForEach(x => x.EnableInClassList("on", x == e));
        void Head(string title, int n, int all, string note = null)
        {
            var h = scrapList.El("row ghead");
            h.Text(title, "h");
            h.El("rule");
            if (all > 0) h.Text(n >= all ? "Complete!" : $"{n} / {all}", "count" + (n >= all ? " done" : ""));
            if (note != null) scrapList.Text(note, "snote");
        }

        void BobblePage()
        {
            int n = Collect.BobbleCount;
            Head("The Mayor's bobbleheads", n, 30, n < 30 ? "Found ones stand on the shelves in town hall. Each one nods when you give it a flick." : null);
            var w = scrapList.El("tiles");
            VisualElement first = null;
            for (int i = 0; i < Collect.Bobbles.Length; i++)
            {
                int k = i;
                bool got = Collect.Has("bobble", k);
                var e = w.El("tile bob" + (got ? " got" : ""));
                var pic = e.El("pic");
                if (got)
                    BobbleThumbs.Fill(pic, k);
                else
                    pic.Text("?", "q h");
                e.Text(got ? Collect.Bobbles[k] : $"No. {k + 1}", "n");
                Card(e, () => BobbleDetail(k));
                if (first == null && got) first = e;
            }
            if (first != null)
            {
                first.AddToClassList("first");
                Mark(first);
                BobbleDetail(System.Array.FindIndex(Enumerable.Range(0, 30).ToArray(), i => Collect.Has("bobble", i)));
            }
            else
                Empty("star", "No bobbleheads yet", "Thirty of the Mayor's bobbleheads were blown all over the island by the Big Zap.");
        }
        void BobbleDetail(int k)
        {
            scrapDetail.Clear();
            bool got = Collect.Has("bobble", k);
            var pic = scrapDetail.El("bigpic");
            if (got)
                BobbleThumbs.Fill(pic, k);
            else
                pic.Text("?", "q h");
            scrapDetail.Text(got ? Collect.Bobbles[k] : "???", "n h");
            scrapDetail.Text($"Bobblehead {k + 1} of 30", "d");
            scrapDetail.El("grow");
            int n = Collect.BobbleCount;
            scrapDetail.Text(n >= 30 ? "The whole collection!" : n >= 20 ? "The Mayor is beside himself" : n >= 10 ? "The shelf is nodding again" : "The Mayor wants them all back", "d");
        }
        void Empty(string icon, string t, string s)
        {
            scrapDetail.Clear();
            scrapDetail.Plate(icon);
            scrapDetail.Text(t, "n h");
            scrapDetail.Text(s, "d");
        }

        void PostcardPage()
        {
            int n = Collect.Count("postcard");
            Head("Postcards from the Big Zap", n, Collect.Postcards.Length, "Every postcard is a joke, and a few of them are clues.");
            var w = scrapList.El("tiles");
            VisualElement first = null;
            for (int i = 0; i < Collect.Postcards.Length; i++)
            {
                int k = i;
                bool got = Collect.Has("postcard", k);
                var e = w.El("pcard" + (got ? " got" : ""));
                e.El("stamp");
                e.Text(got ? Collect.Postcards[k].title : "???", "n h");
                Card(e, () => PostcardDetail(k));
                if (first == null && got) first = e;
            }
            if (first == null)
            {
                Empty("picture", "No postcards yet", "They were written during the Big Zap and blew all over the island.");
                return;
            }
            first.AddToClassList("first");
            Mark(first);
            PostcardDetail(System.Array.FindIndex(Enumerable.Range(0, 24).ToArray(), i => Collect.Has("postcard", i)));
        }
        void PostcardDetail(int k)
        {
            scrapDetail.Clear();
            if (!Collect.Has("postcard", k))
            {
                scrapDetail.Plate("lock");
                scrapDetail.Text("Not found yet", "n h");
                scrapDetail.Text("Somewhere out there on the island.", "d");
                return;
            }
            var c = scrapDetail.El("pread");
            c.El("stamp");
            c.Text(Collect.Postcards[k].title, "t h");
            c.Text(Collect.Postcards[k].text, "s");
            scrapDetail.Text($"Postcard {k + 1} of {Collect.Postcards.Length}", "d");
        }

        void TapePage()
        {
            int n = Collect.Count("tape");
            Head("Cassette tapes", n, Collect.Tapes.Length, "Choose a tape to play it everywhere, or pop it in the jukebox in the Shed.");
            TapeList(scrapList);
            Empty("music", Sfx.Override == null ? "Area music" : "Now playing",
                  Sfx.Override == null ? "Each area plays its own tune." : Collect.Tapes[System.Array.IndexOf(Collect.TapeCues, Sfx.Override)]);
        }
        /// <summary>Every tape as a row; found ones play when picked. Used by the Scrapbook and the jukebox.</summary>
        void TapeList(VisualElement into)
        {
            var w = into.El("tapes");
            int on = System.Array.IndexOf(Collect.TapeCues, Sfx.Override);
            var stop = w.El("tape row" + (on < 0 ? " on first" : ""));
            stop.Plate(on < 0 ? "check" : "home");
            stop.Text("Each area's own music", "n h");
            stop.Click(() =>
                       {
                           Jukebox.Play(-1);
                           Rebuild();
                       });
            for (int i = 0; i < Collect.Tapes.Length; i++)
            {
                int k = i;
                bool got = Collect.Has("tape", k);
                var e = w.El("tape row" + (got ? " got" : " off") + (k == on ? " on first" : ""));
                e.Plate(k == on ? "sound" : got ? "play" : "lock");
                var c = e.El("grow");
                c.Text(got ? Collect.Tapes[k] : "???", "n h");
                c.Text($"Side {(k % 2 == 0 ? "A" : "B")}  -  track {k + 1}", "s");
                if (!got) continue;
                e.Click(() =>
                        {
                            Jukebox.Play(k);
                            Rebuild();
                        });
            }
        }
        void Rebuild()
        {
            if (scrapBook)
                BuildScrap();
            else if (scrap != null)
                OpenJukebox();
        }

        void SeedPage()
        {
            int n = Collect.SeedsFound, beds = Collect.BedsPlanted;
            Head("Golden seeds", n, Collect.SeedCount, "Plant them in the seed beds in the Allotments. Each grows a golden beet that pays every sunrise.");
            var w = scrapList.El("tiles");
            for (int i = 0; i < Collect.SeedCount; i++)
            {
                bool got = Collect.Has("seed", i);
                var e = w.El("seedslot" + (got ? " got" : ""));
                e.Plate(got ? "sprout" : "lock");
            }
            var beds_ = AllBeds();
            int ripe = beds_.Count(b => b.Ripe);
            scrapDetail.Plate("sprout", "gold");
            scrapDetail.Text($"{beds} / {Mathf.Max(Collect.SeedCount, beds_.Length)}", "n h");
            scrapDetail.Text("beds planted", "d");
            Stat("sprout", "Seeds in your pocket", Collect.SeedsHeld.ToString());
            Stat("star", "Ripe right now", ripe.ToString());
            Stat("price", "Each harvest pays", Hud.Money(SeedBed.Payout));
            Stat("duration", "Next sunrise", $"{Mathf.CeilToInt((1 - Clock.DayPart) * 24)} h");
            Stat("coin", "Golden beets harvested", Collect.Num("bedharvest").ToString());
        }
        void Stat(string icon, string a, string b)
        {
            var r = scrapDetail.El("row stat");
            r.Icon(icon);
            r.Text(a, "l");
            r.Text(b, "h");
        }

        void TargetPage()
        {
            var all = AllTargets();
            int n = all.Count(t => t.Flag);
            Head("Bullseye targets", n, all.Length, "Hit them with anything you can throw or fire. Every fifth one gives a Beet Soul.");
            var w = scrapList.El("zones");
            foreach (var g in all.GroupBy(t => G.W.ZoneAt(t.transform.position.x, t.transform.position.z)).OrderBy(g => g.Key))
            {
                int got = g.Count(t => t.Flag), z = g.Key;
                var r = w.El("zrow row" + (got == g.Count() ? " done" : ""));
                r.Plate(got == g.Count() ? "check" : "accuracy");
                var c = r.El("grow");
                c.Text(z >= 0 && z < G.W.Meta.zones.Length ? WorldData.ZoneName(z) : "Beetsburg", "n h");
                var bar = c.El("bar");
                bar.El().style.width = Length.Percent(100f * got / g.Count());
                r.Text($"{got} / {g.Count()}", "h cnt");
            }
            scrapDetail.Plate("accuracy", "gold");
            scrapDetail.Text($"{n} / {all.Length}", "n h");
            scrapDetail.Text("bullseyes", "d");
            Stat("soul", "Beet Souls earned", (n / 5).ToString());
            Stat("coin", "Coins from targets", Hud.Money(n * 25));
        }

        void StatsPage()
        {
            Head("This farm", 0, 0);
            var w = scrapList.El("tiles");
            void S(string icon, string v, string t)
            {
                var f = w.El("fact2");
                f.Plate(icon);
                f.Text(v, "v h");
                f.Text(t, "s");
            }
            long sold = G.Beets.Sold.Sum(x => (long)x);
            S("beet", G.TotalSold.ToString("N0"), "beets sold");
            S("beets", $"{sold * 100 / Mathf.Max(1, G.Beets.N)}%", "of the island harvested");
            S("coin", Collect.GoldenBeets.ToString(), "golden beets pulled");
            S("star", Of(Collect.BobbleCount, 30), "bobbleheads");
            S("picture", Of(Collect.Count("postcard"), 24), "postcards");
            S("music", Of(Collect.Count("tape"), 14), "tapes");
            S("sprout", Of(Collect.SeedsFound, 20), "golden seeds");
            S("bolt", $"{Collect.VoltCells} ({Collect.VoltFound}/{Collect.VoltCount})", "Volt Cells in hand (found)");
            S("chest", Of(Collect.Count("dug"), Collect.TreasureCount), "treasures dug up");
            S("person", Of(Collect.Count("goatpen"), 3), "goats home");
            S("power", Collect.Num("juiced").ToString(), "juice boxes drunk");
            S("gather", Collect.Num("snacks").ToString(), "snacks shared");
            S("distance", $"{Collect.Count("rail")} / {Mathf.Max(1, Station.All.Count)}", "stations open");
            S("arrow", Collect.Num("rides").ToString(), "train rides");
            S("mandrake", G.Mandrakes.ToString(), "Mandrakes in hand");
            S("duration", $"{(int)G.PlayTime / 3600}h {(int)G.PlayTime / 60 % 60}m", "on the island");
            scrapDetail.Plate("trophy", "gold");
            scrapDetail.Text($"{G.Ach.Count} / {Achievements.All.Length}", "n h");
            scrapDetail.Text("awards", "d");
            scrapDetail.El("grow");
            int sets = Collect.BobbleCount + Collect.Count("postcard") + Collect.Count("tape") + Collect.SeedsFound + Collect.VoltFound +
                       Collect.Count("dug") + Collect.Count("goatpen");
            scrapDetail.Text($"{sets} collectables found", "d");
        }

        // ---- a postcard, the jukebox, the train -----------------------------------------------------------
        public void OpenPostcard(int k, bool world)
        {
            if (k < 0 || k >= Collect.Postcards.Length) return;
            var v = OpenScrap(world, "card");
            postcardOpen = true;
            var c = v.El("postcard");
            var l = c.El("left");
            l.Text(Collect.Postcards[k].title, "t h");
            l.Text(Collect.Postcards[k].text, "s");
            var r = c.El("right");
            r.El("stamp");
            r.El("line");
            r.El("line");
            r.El("line");
            r.Text($"No. {k + 1} of {Collect.Postcards.Length}", "no");
            var b = v.El("row pair");
            b.Button("Lovely", "btn first", CloseScrap);
            if (world) b.Button("Scrapbook", "btn dim",
                                () =>
                                {
                                    CloseScrap();
                                    Pause();
                                    OpenScrapbook("Postcards");
                                });
        }
        public void OpenJukebox()
        {
            bool again = scrap != null && !scrapBook && !postcardOpen;
            var v = OpenScrap(true, "juke");
            if (again) v.RemoveFromClassList("pre");
            var b = v.El("panel box", "jukebox");
            b.Ribbon("Jukebox");
            b.Text(Collect.Count("tape") == 0 ? "No tapes yet. They're hidden all over the island." : "Pick a tape. It plays everywhere until you change it.", "text");
            var s = new ScrollView(ScrollViewMode.Vertical) { horizontalScrollerVisibility = ScrollerVisibility.Hidden };
            s.AddToClassList("jlist");
            b.Add(s);
            TapeList(s);
            b.Button("Done", "btn dim", CloseScrap);
        }
        public void OpenRail(Station from)
        {
            var v = OpenScrap(true, "rail");
            var b = v.El("panel box", "rail");
            b.Ribbon("Beet Rail");
            b.Text("Where to? The train stops at every station you have walked to.", "text");
            var w = b.El("stations");
            bool first = true;
            foreach (var s in Station.Sorted())
            {
                var st = s;
                bool here = s == from, open = s.Open;
                var e = w.El("stop row" + (here ? " here" : open ? " open" : " off"));
                e.Plate(here ? "person" : open ? "distance" : "lock");
                var c = e.El("grow");
                c.Text(open ? s.Title : "???", "n h");
                c.Text(here ? "You are here" : open ? "All aboard" : "Walk there first", "s");
                if (here || !open) continue;
                e.Click(() =>
                        {
                            CloseScrap();
                            from.Ride(st);
                        });
                if (first) e.AddToClassList("first");
                first = false;
            }
            var g = Game.I;
            if (g.Tools.Contains("ZapHoe") || g.Tools.Contains("ThunderRod"))
            {
                double cost = BatteryCost;
                b.Button($"Battery Pack  -  {Hud.Money(cost)}  (fills the Zap Hoe and Thunder Rod)", "btn" + (g.Coins < cost ? " dim" : ""), () =>
                {
                    if (g.Coins < cost)
                    {
                        Sfx.Play("deny");
                        return;
                    }
                    g.Coins -= cost;
                    g.Player.belt.Fill();
                    Sfx.Play("buy");
                    g.Dirty();
                    CloseScrap();
                    Hud.I.Big("Battery Pack", "Zap Hoe and Thunder Rod fully charged");
                });
            }
            b.Button("Stay here", "btn dim" + (first ? " first" : ""), CloseScrap);
        }
        /// <summary>Sold at every Beet Rail station: about forty beets' worth, never less than 60 coins.</summary>
        public static double BatteryCost => System.Math.Max(60, System.Math.Round(Game.I.Price * 40));
    }

    /// <summary>Pictures of the found bobbleheads for the Scrapbook, taken once from the shelf copies.</summary>
    public static class BobbleThumbs
    {
        static readonly Dictionary<int, Texture2D> pics = new Dictionary<int, Texture2D>();
        static readonly Queue<(int, VisualElement)> todo = new Queue<(int, VisualElement)>();
        static IVisualElementScheduledItem tick;
        public static void Fill(VisualElement e, int id)
        {
            if (Ui.Tex(Collect.BobbleIcon(id)) is Texture2D art)
            {
                e.style.backgroundImage = art;
                return;
            }
            if (pics.TryGetValue(id, out var t))
            {
                e.style.backgroundImage = t;
                return;
            }
            todo.Enqueue((id, e));
            // a few a frame, so opening the book never stalls
            tick ??= e.schedule.Execute(Work).Every(16);
            tick.Resume();
        }
        static void Work()
        {
            if (todo.Count > 0)
            {
                var (id, e) = todo.Dequeue();
                if (!pics.TryGetValue(id, out var t)) pics[id] = t = Take(id);
                if (e.panel != null)
                {
                    if (t) e.style.backgroundImage = t;
                    else if (e.childCount == 0) e.Plate("star"); // no model to photograph (yet)
                }
            }
            if (todo.Count == 0)
            {
                tick.Pause();
                tick = null;
            }
        }
        static Camera cam;
        static Texture2D Take(int id)
        {
            GameObject src = null;
            foreach (var s in Object.FindObjectsByType<BobbleShelf>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (s.id == id) src = s.gameObject;
            if (!src)
                foreach (var b in Object.FindObjectsByType<Bobble>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    if (b.id == id) src = b.gameObject;
            if (!src) return null;
            bool was = src.activeSelf;
            src.SetActive(false);
            var g = Object.Instantiate(src, new Vector3(0, -900, 0), Quaternion.Euler(0, 180, 0));
            src.SetActive(was);
            foreach (var m in g.GetComponentsInChildren<MonoBehaviour>(true)) Object.DestroyImmediate(m);
            foreach (var c in g.GetComponentsInChildren<Collider>(true)) Object.DestroyImmediate(c);
            foreach (var l in g.GetComponentsInChildren<Light>(true)) Object.DestroyImmediate(l);
            g.transform.localScale = Vector3.one;
            foreach (var tr in g.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = 31;
            g.SetActive(true);
            var rs = g.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0)
            {
                Object.Destroy(g);
                return null;
            }
            var bb = rs[0].bounds;
            foreach (var r in rs) bb.Encapsulate(r.bounds);
            if (!cam)
            {
                cam = new GameObject("Thumbs").AddComponent<Camera>();
                cam.enabled = false;
                cam.cullingMask = 1 << 31;
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = new Color(0, 0, 0, 0);
                cam.fieldOfView = 22;
                cam.nearClipPlane = .05f;
                cam.farClipPlane = 50;
            }
            float size = Mathf.Max(bb.size.y, bb.size.x, bb.size.z), d = size * .5f / Mathf.Tan(11 * Mathf.Deg2Rad) * 1.15f;
            Vector3 look = bb.center, dir = Quaternion.Euler(12, 160, 0) * Vector3.forward;
            cam.transform.position = look - dir * d;
            cam.transform.rotation = Quaternion.LookRotation(dir);
            var rt = RenderTexture.GetTemporary(256, 256, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt;
            var sun = RenderSettings.sun;
            float si = sun ? sun.intensity : 0;
            bool fog = RenderSettings.fog;
            if (sun) sun.intensity = Mathf.Max(si, 1.4f); // the cave turns the sun off
            RenderSettings.fog = false;
            cam.Render();
            if (sun) sun.intensity = si;
            RenderSettings.fog = fog;
            cam.targetTexture = null;
            var t = new Texture2D(256, 256, TextureFormat.RGBA32, false);
            var old = RenderTexture.active;
            RenderTexture.active = rt;
            t.ReadPixels(new Rect(0, 0, 256, 256), 0, 0);
            t.Apply();
            RenderTexture.active = old;
            RenderTexture.ReleaseTemporary(rt);
            Object.Destroy(g);
            return t;
        }
    }
}
