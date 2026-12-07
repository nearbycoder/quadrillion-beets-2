using System;
using System.Globalization;
using System.Linq;
using System.Reflection;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>
    /// Lane AS: App Store screenshots, website stills and guide pictures from the Mac test build, through AutoTest's
    /// "as" command. A Mac in batch mode has a 640x480 "screen", so the size of the picture and the shape of the interface
    /// (which the game takes from the screen) are set here by hand:
    ///
    ///   as size W H      the capture (and the interface drawn over it) is W x H pixels, as on a screen that size
    ///   as touch         touch controls on screen, and touch names for the buttons in hints
    ///   as ui K          interface scale as the game picks it on a device: 1.62 phone, 1.3 small tablet, 1.15 large one
    ///                    (also the phone's "narrow", "square" and "compact" layouts); run it after "as size"
    ///   as upright       held upright: the game on top and the deck (touch pad and live map) below, as Deck does on a
    ///                    tall screen; run it after "as size" with H > W
    ///   as bag N         N beets in the bag, from the field the player stands in
    ///   as tools         every tool, without the banners and radio calls of buying them one by one
    ///   as tile words    in the open upgrade book, select the tile with these words and scroll to it
    ///   as scrollto words  scroll the list with this label so the label is at its top (no tap, so nothing is bought)
    ///   as robots [spread] [metres]  one robot of each kind (two drones) in an arc ahead of the player, still working
    ///   as quiet 1|0     hide the centre banner, toasts and award cards (random golden beets pop them up)
    ///   as hide words    hide the menu item or button with these words (Quit on the title screen, which a phone has not got)
    ///   as screen W H    try Screen.SetResolution (a no-op in batch mode on a Mac; kept to check that)
    ///   as info          what the screen, the capture and the interface are
    ///
    /// Not a MonoBehaviour: AutoTest calls <see cref="Cmd"/>. Private members are reached by reflection and every
    /// lookup is null-safe, so a rename elsewhere only makes a command do nothing.
    /// </summary>
    public static class Store
    {
        static int W = 1600, H = 900;
        static float share = 1;
        const BindingFlags Any = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;

        static float F(string[] a, int i) => float.Parse(a[i], CultureInfo.InvariantCulture);

        public static void Cmd(AutoTest t, string[] a)
        {
            switch (a.Length > 1 ? a[1] : "")
            {
            case "size":
                Size(t, (int)F(a, 2), (int)F(a, 3));
                break;
            case "touch":
                In.Device = Device.Touch;
                // In.Pick is private, so raise its Changed event (its backing field) for the hints to redraw
                if (typeof(In).GetField("Changed", Any)?.GetValue(null) is Action changed) changed();
                break;
            case "ui":
                Ui(F(a, 2));
                break;
            case "upright":
                Upright();
                break;
            case "bag": // N: this many beets in the bag (a late save's full bag looks like a stuck game)
            {
                var G = Game.I;
                Array.Clear(G.Bag, 0, G.Bag.Length);
                int n = a.Length > 2 ? (int)F(a, 2) : 0;
                if (n > 0 && G.Bag.Length > 0) G.Bag[Mathf.Max(0, G.Field)] = n;
                G.BagCount = n;
                G.Dirty();
                break;
            }
            case "tools": // every tool, quietly (GiveTool shows a banner and Bolt calls about each one)
            {
                var G = Game.I;
                foreach (var g in Upgrades.Groups)
                    if (g.tab == "Tools" && !G.Tools.Contains(g.id)) G.Tools.Add(g.id);
                G.Dirty();
                break;
            }
            case "tile": // words: select the upgrade book's tile with these words and scroll its list to it
            {
                string want = string.Join(" ", a, 2, a.Length - 2);
                foreach (var e in Hud.I.Root.Query(null, "tile").ToList())
                    if (e.Query<Label>().ToList().Any(l => l.text == want))
                    {
                        if (e.userData is Action pick) pick();
                        for (var p = e.parent; p != null; p = p.parent)
                            if (p is ScrollView sv)
                            {
                                sv.ScrollTo(e);
                                break;
                            }
                        break;
                    }
                break;
            }
            case "scrollto": // words: scroll the list holding the label with these words so that it is at the top
            {
                string want = string.Join(" ", a, 2, a.Length - 2);
                bool done = false;
                foreach (var l in Hud.I.Root.Query<Label>().ToList())
                    if (!done && l.text == want && l.worldBound.width > 0)
                        for (var p = l.parent; p != null && !done; p = p.parent)
                            if (p is ScrollView sv)
                            {
                                sv.scrollOffset = new Vector2(0, sv.scrollOffset.y + l.worldBound.y - sv.contentViewport.worldBound.y - 12);
                                done = true;
                            }
                break;
            }
            case "robots": // spread metres: bring one fixed robot of each kind (and a second drone) in an arc in front of the player
            {
                var G = Game.I;
                var me = G.Player.transform;
                float spread = a.Length > 2 ? F(a, 2) : 30, dist = a.Length > 3 ? F(a, 3) : 9;
                var kinds = new[] { RobotType.Collector, RobotType.Plucker, RobotType.Drone, RobotType.Hauler, RobotType.Drone };
                var used = new System.Collections.Generic.HashSet<Robot>();
                for (int i = 0; i < kinds.Length; i++)
                {
                    var r = Robot.All.Where(x => x.Fixed && x.type == kinds[i] && !used.Contains(x))
                                     .OrderBy(x => (x.transform.position - me.position).sqrMagnitude).FirstOrDefault();
                    if (!r) continue;
                    used.Add(r);
                    float ang = me.eulerAngles.y + (i - (kinds.Length - 1) / 2f) * spread / 2;
                    var dir = Quaternion.Euler(0, ang, 0) * Vector3.forward;
                    var p = me.position + dir * (dist + (i % 2) * 3);
                    p = G.W.OnGround(p.x, p.z) + (kinds[i] == RobotType.Drone ? Vector3.up * 2.2f : Vector3.zero);
                    r.transform.SetPositionAndRotation(p, Quaternion.LookRotation(new Vector3(-dir.x, 0, -dir.z)));
                }
                break;
            }
            case "quiet": // 1|0: no centre banners, toasts or award cards (a robot's golden beet can pop one up mid-shot)
                foreach (var n in new[] { "big", "toasts", "ach", "prompt" })
                    if (Hud.I.Root.Q(n) is VisualElement q) q.style.visibility = a.Length > 2 && a[2] == "0" ? Visibility.Visible : Visibility.Hidden;
                break;
            case "hide": // hide a menu item or button by its words, such as Quit on the title (not there on a phone)
                foreach (var l in Hud.I.Root.Query<Label>().ToList())
                    if (l.text == string.Join(" ", a, 2, a.Length - 2))
                    {
                        VisualElement e = l.parent;
                        while (e != null && !e.ClassListContains("item") && !e.ClassListContains("btn")) e = e.parent;
                        (e ?? l.parent).style.display = DisplayStyle.None;
                    }
                break;
            case "screen":
                Screen.SetResolution((int)F(a, 2), (int)F(a, 3), FullScreenMode.Windowed);
                Debug.Log($"BEETS as screen asked {a[2]}x{a[3]}, now {Screen.width}x{Screen.height}");
                break;
            case "info":
                var d = Hud.I.GetComponent<UIDocument>().panelSettings;
                Debug.Log($"BEETS as info screen {Screen.width}x{Screen.height} capture {W}x{H} share {share:0.00} ref {d.referenceResolution} " +
                          $"match {d.match} device {In.Device} phone {Settings.Phone} classes {string.Join(",", Hud.I.Root.GetClasses())} cam {Camera.main.rect}");
                break;
            default:
                Debug.LogWarning("BEETS as: size W H | touch | ui K | upright | screen W H | info");
                break;
            }
        }

        /// <summary>A new capture target and interface target of this size; AutoTest's "shot" reads them.</summary>
        static void Size(AutoTest t, int w, int h)
        {
            W = w;
            H = h;
            if (Application.isBatchMode)
            {
                var rf = typeof(AutoTest).GetField("rt", Any);
                var uf = typeof(AutoTest).GetField("ui", Any);
                var old = rf?.GetValue(t) as RenderTexture;
                var oldUi = uf?.GetValue(t) as RenderTexture;
                if (rf == null || uf == null || !old) return;
                var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = old.antiAliasing };
                var ui = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 1 };
                rt.Create();
                ui.Create();
                Camera.main.targetTexture = rt;
                foreach (var d in UnityEngine.Object.FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
                    if (d.panelSettings) d.panelSettings.targetTexture = ui;
                rf.SetValue(t, rt);
                uf.SetValue(t, ui);
                old.Release();
                if (oldUi) oldUi.Release();
            }
            Camera.main.rect = new Rect(0, 0, 1, 1);
            share = 1;
            Debug.Log($"BEETS as size {w}x{h}");
        }

        /// <summary>Settings.Size with a device's interface scale (on a Mac it is always 1) and this capture's size.</summary>
        static void Ui(float k)
        {
            var d = Hud.I.GetComponent<UIDocument>().panelSettings;
            var root = Hud.I.Root;
            var px = new Vector2(W, H * share);
            var r = new Vector2(1920, 1080) / k;
            float scale = Mathf.Pow(px.x / r.x, 1 - d.match) * Mathf.Pow(px.y / r.y, d.match);
            if (share < 1) r = new Vector2(W, H) / scale;
            root.EnableInClassList("narrow", Settings.Phone && px.x / scale < 1370);
            root.EnableInClassList("square", Settings.Phone && px.x / px.y < 1.75f);
            root.EnableInClassList("compact", k > 1.4f);
            d.referenceResolution = Vector2Int.RoundToInt(r);
        }

        /// <summary>Deck.Fit for a tall capture: the game takes the top, the deck the rest.</summary>
        static void Upright()
        {
            var root = Hud.I.Root;
            if (root == null) return;
            var deck = UnityEngine.Object.FindFirstObjectByType<Deck>();
            if (!deck)
            {
                // Hud only adds the deck on phones and tablets. Tell it the batch "screen" was already fitted, or its first
                // Update would lay the interface out again for 640x480.
                deck = Hud.I.gameObject.AddComponent<Deck>();
                typeof(Deck).GetField("w", Any)?.SetValue(deck, Screen.width);
                typeof(Deck).GetField("h", Any)?.SetValue(deck, Screen.height);
                typeof(Deck).GetField("yMax", Any)?.SetValue(deck, Screen.safeArea.yMax);
            }
            bool up = H > W * 1.05f;
            share = up ? Mathf.Min(.5f, W * .75f / H) : 1;
            typeof(Deck).GetField("share", Any)?.SetValue(null, share);
            typeof(Deck).GetField("root", Any)?.SetValue(deck, root);
            root.style.flexGrow = 0;
            root.style.bottom = StyleKeyword.Auto;
            root.style.height = Length.Percent(100 * share);
            root.EnableInClassList("upright", up);
            var bf = typeof(Deck).GetField("box", Any);
            if (up && bf?.GetValue(deck) == null) typeof(Deck).GetMethod("Build", Any)?.Invoke(deck, null);
            var box = bf?.GetValue(deck) as VisualElement;
            box?.Show(up);
            var tools = root.Q("tools");
            if (tools != null) (up && box != null ? box : root.Q("hud"))?.Add(tools);
            if (up && box != null) box.style.height = Length.Percent(100 * (1 - share) / share);
            box?.EnableInClassList("tall", up && H * (1 - share) > W * 1.1f);
            Camera.main.rect = new Rect(0, 1 - share, 1, share);
            Debug.Log($"BEETS as upright {up} share {share:0.00}");
        }
    }
}
