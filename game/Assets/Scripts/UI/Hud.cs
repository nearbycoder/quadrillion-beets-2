using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>Everything drawn over the world while playing.</summary>
    [DefaultExecutionOrder(50)]
    public class Hud : MonoBehaviour
    {
        public static Hud I;
        public float Grip = -1;
        public VisualElement Root { get; private set; }
        VisualElement hud, fieldCard, fieldFill, bagFill, toolsBox, promptBox, gripBox, gripFill, big, toasts, ach, fade,
            buffs, vision, soulRow, keyRow, manRow, propRow, flash, barT, barB, tip;
        Label fieldName, fieldSub, fieldReward, coins, keys, mans, souls, props, gain, bagCount, prompt, bigT, bigS, achT,
            achS, saved, tabHint, tabKey;
        float gainT, bigT0, achT0, savedT, shown;
        double gainSum;
        /// <summary>A line at the top of the screen and the marker in the world that belongs to it.</summary>
        class GoalRow
        {
            public VisualElement row, icon, mark, pin, arrow;
            public Label text, dist;
            public int distM = -1; // lane X: the metres shown, so the label's text is only made when it changes
            public string raw;     // lane X: the goal's text as it came, to skip re-making the shown one
            public Device dev;
            public float lastOp = -1, lastAng = -999;
            public string last, lastIcon;
            public Vector3? at;
        }
        readonly GoalRow[] goals = new GoalRow[2];
        readonly Queue<(string, string, string)> bigs = new Queue<(string, string, string)>();
        VisualElement bigI;
        readonly Queue<Ach> achs = new Queue<Ach>();
        readonly List<(VisualElement e, float t)> live = new List<(VisualElement, float)>();
        bool dirty = true;
        Game G;
        VisualElement cool;
        // the sequel's motion: coin and bag bumps, sparkles round the big message
        VisualElement coinCard, coinGlow, bagCard, tabCard, fieldZone;
        readonly VisualElement[] sparks = new VisualElement[5];
        float coinPop, bagPop, bigAge;
        double coinsText = -1;
        int bagWas = -1;

        public static string Money(double c) => c >= 1e6     ? (c / 1e6).ToString("0.00") + "M"
                                                : c >= 10000 ? (c / 1000).ToString("0.0") + "K"
                                                : c >= 100 || Math.Abs(c - Math.Round(c)) < .001 ? c.ToString("0")
                                                                                                 : c.ToString("0.00");

        void Awake()
        {
            I = this;
            if (Application.isMobilePlatform && !Game.Web) gameObject.AddComponent<Deck>();
            Root = GetComponent<UIDocument>().rootVisualElement;
            Root.AddToClassList("root");
            Root.pickingMode = PickingMode.Ignore;
            hud = Root.El("fill", "hud");
            vision = hud.El("fill hide", "vision");
            fieldCard = hud.El("card", "field");
            fieldZone = fieldCard.El("zone");
            fieldName = fieldCard.Text("", "name h");
            fieldSub = fieldCard.Text("", "sub");
            fieldFill = fieldCard.El("bar").El();
            fieldReward = fieldCard.Text("", "sub");
            for (int i = 0; i < 2; i++)
            {
                var k = goals[i] = new GoalRow { mark = hud.El("mark hide" + (i > 0 ? " second" : "")) };
                k.mark.usageHints = UsageHints.DynamicTransform;
                k.mark.style.left = 0;
                k.mark.style.top = 0;
                k.mark.El("halo");
                k.arrow = k.mark.El("arrow");
                k.arrow.usageHints = UsageHints.DynamicTransform;
                k.arrow.Icon("arrow", "tipp");
                k.pin = k.mark.El("pin").Icon("star");
                k.dist = k.mark.Text("", "h");
            }
            var gb = hud.El(null, "goal");
            foreach (var k in goals)
            {
                k.row = gb.El("card row hide" + (k == goals[1] ? " two" : ""));
                k.icon = k.row.Icon("star");
                k.text = k.row.Text("", "h");
            }
            tip = hud.El("card row", "tip");
            tip.Plate("star");
            var tc = tip.El("grow");
            tc.Text("", "t h");
            tc.Text("", "s");
            var m = hud.El(null, "money");
            Label Row(string icon, string c, out VisualElement r)
            {
                r = m.El("card row");
                r.Icon(icon);
                return r.Text("0", c + " h");
            }
            coins = Row("coin", "coins", out coinCard);
            coinCard.usageHints = UsageHints.DynamicTransform;
            coinCard.AddToClassList("coin");
            coinGlow = coinCard.El("cglow");
            coinGlow.SendToBack();
            keys = Row("key", "small", out keyRow);
            mans = Row("mandrake", "small", out manRow);
            souls = Row("soul", "small", out soulRow);
            props = Row("propeller", "small", out propRow);
            var tab = tabCard = m.El("card row tab", "tab");
            tabKey = tab.Text("", "pic");
            tabHint = tab.Text("Upgrades");
            gain = hud.Text("", "h", "gain");
            gain.usageHints = UsageHints.DynamicTransform;
            var b = bagCard = hud.El("card", "bag");
            bagCard.usageHints = UsageHints.DynamicTransform;
            var br = b.El("row");
            br.Icon("beet");
            bagCount = br.Text("", "count h");
            b.Text("FULL", "full h");
            bagFill = b.El("bar").El();
            toolsBox = hud.El(null, "tools");
            buffs = hud.El(null, "buffs");
            hud.El(null, "cross");
            gripBox = hud.El("bar", "grip");
            gripFill = gripBox.El();
            var pb = hud.El(null, "prompt");
            promptBox = pb.El("card hide");
            prompt = promptBox.Text("");
            big = hud.El(null, "big");
            big.El("bglow");
            for (int i = 0; i < sparks.Length; i++)
            {
                sparks[i] = big.El("spk");
                sparks[i].usageHints = UsageHints.DynamicTransform;
                sparks[i].style.left = Length.Percent(50);
            }
            bigI = big.Icon("star", "icon bigicon art");
            bigT = big.Text("", "t h");
            bigS = big.Text("", "s");
            toasts = hud.El(null, "toasts");
            ach = hud.El("card row", "ach");
            ach.El("aglow");
            ach.Icon("trophy").Tint(new Color32(190, 120, 0, 255));
            var ac = ach.El("grow");
            ac.Text("AWARD", "tag h");
            achT = ac.Text("", "h");
            achS = ac.Text("", "s");
            saved = hud.Text("Saved", null, "saved");
            barT = Root.El("bars", "barT");
            barB = Root.El("bars", "barB");
            flash = Root.El("fill", "flash");
            fade = Root.El("fill", "fade");
            fade.El("fill vig");
            In.Changed += Renamed;
            Renamed();
        }
        void OnDestroy() => In.Changed -= Renamed;
        /// <summary>The player picked up a different device, so every button needs its other name.</summary>
        void Renamed()
        {
            dirty = true;
            if (promptRaw != null) prompt.text = In.Say(promptRaw);
            tabKey.text = In.Say("[TAB]");
            tabKey.Show(In.Device != Device.Touch);
            Root.EnableInClassList("pad", In.Device == Device.Pad);
            if (nowTip != null) Tip(nowTip);
            if (G) Tools();
            UnityEngine.Cursor.visible = In.Arrow && UnityEngine.Cursor.lockState != CursorLockMode.Locked;
        }
        void Start()
        {
            G = Game.I;
            G.Changed += () => dirty = true;
        }
        public void ShowHud(bool on) => hud.Show(on);

        // ---- scripted scenes ------------------------------------------------------------------
        /// <summary>Black bars above and below, and nothing else on screen.</summary>
        public void Bars(bool on)
        {
            barT.EnableInClassList("on", on);
            barB.EnableInClassList("on", on);
            hud.EnableInClassList("cine", on);
        }
        /// <summary>Fill the screen with a colour over some seconds. Zero seconds clears it again.</summary>
        public void Flash(Color c, float sec)
        {
            flash.style.backgroundColor = c;
            flash.style.transitionDuration = new List<TimeValue> { new TimeValue(sec > 0 ? sec : .7f) };
            flash.style.opacity = sec > 0 ? 1 : 0;
        }
        public bool HasPrompt { get; private set; }
        /// <summary>The bar element for tool i, if it is on screen. The arrows at either end of a long bar stand in for the
        /// tool just past them, so tapping one scrolls the bar.</summary>
        public VisualElement Slot(int i) => G.Tools.Count > 1 && slotOf.TryGetValue(i, out var e) ? e : null;
        readonly Dictionary<int, VisualElement> slotOf = new Dictionary<int, VisualElement>();
        Tips.Tip nowTip;
        public void Tip(Tips.Tip t)
        {
            tip.EnableInClassList("on", t != null);
            if (t != null && t != nowTip) Sfx.Play("goal", .5f);
            nowTip = t;
            if (t == null) return;
            tip[0].RemoveFromHierarchy();
            tip.Plate(t.icon).SendToBack();
            tip.Q<Label>(null, "t").text = t.title;
            tip.Q<Label>(null, "s").text = In.Lines(t.text);
        }

        // ---- messages ------------------------------------------------------------------
        public void Toast(string s)
        {
            s = In.Say(s);
            if (live.Count > 0 && live[live.Count - 1].e is Label l && l.text == s)
            {
                live[live.Count - 1] = (l, Time.unscaledTime + 2.4f);
                return;
            }
            var e = toasts.Text(s, "card pre");
            e.schedule.Execute(() => e.RemoveFromClassList("pre")).StartingIn(16);
            live.Add((e, Time.unscaledTime + 2.4f));
            if (live.Count > 4)
            {
                live[0].e.RemoveFromHierarchy();
                live.RemoveAt(0);
            }
        }
        public void Gain(double c)
        {
            coinPop = 1;
            gainSum = gainT > 0 ? gainSum + c : c;
            gainT = 1.3f;
            gain.text = "+" + Money(gainSum);
            dirty = true;
        }
        /// <summary>A big message in the middle of the screen, with an optional picture (an Icons/ name, such as c_voltcell) above it.</summary>
        public void Big(string t, string s, string icon = null) => bigs.Enqueue((t, s, icon));
        string title;
        float titleT;
        public void Title(string t)
        {
            title = t;
            titleT = Time.unscaledTime;
        }
        public void Achievement(Ach a) => achs.Enqueue(a);
        public void Saved()
        {
            saved.style.opacity = 1;
            savedT = 1.6f;
            savedOn = true;
        }
        bool savedOn, visionOn;
        float coolWas = -1;
        string promptRaw;
        public void Prompt(string s)
        {
            if (s == promptRaw) return;
            promptRaw = s;
            if (s != null && !HasPrompt)
            {
                promptBox.AddToClassList("pre");
                promptBox.schedule.Execute(() => promptBox.RemoveFromClassList("pre")).StartingIn(16);
            }
            HasPrompt = s != null;
            promptBox.Show(s != null);
            if (s != null) prompt.text = In.Say(s);
        }
        float goalT;
        public void Objective()
        {
            goalT = .5f;
            Safe();
            var l = G.Goals();
            for (int i = 0; i < 2; i++)
            {
                var r = goals[i];
                bool on = i < l.Count;
                if (on && r.row.ClassListContains("hide"))
                {
                    var row = r.row;
                    row.AddToClassList("pre");
                    row.schedule.Execute(() => row.RemoveFromClassList("pre")).StartingIn(16);
                }
                r.row.Show(on);
                r.at = on ? l[i].at : null;
                if (!on)
                {
                    r.last = r.raw = null;
                    continue;
                }
                string s = l[i].text == r.raw && In.Device == r.dev && r.last != null ? r.last : In.Say(l[i].text.Replace(" / ", "\u00a0/\u00a0"));
                r.raw = l[i].text;
                r.dev = In.Device;
                if (r.lastIcon != l[i].icon)
                {
                    r.lastIcon = l[i].icon;
                    r.icon.style.backgroundImage = r.pin.style.backgroundImage = Ui.Tex(l[i].icon);
                }
                if (s == r.last) continue;
                if (r.last != null && !SameFirstWord(s, r.last))
                {
                    r.row.style.scale = new Scale(Vector3.one * 1.14f);
                    r.row.schedule.Execute(() => r.row.style.scale = new Scale(Vector3.one)).StartingIn(260);
                    Sfx.Play("goal", .6f);
                }
                r.last = s;
                r.text.text = s;
            }
        }
        Rect safe;
        float safeK;
        /// <summary>Stay clear of camera notches and rounded corners, and the edge a television can hide.</summary>
        void Safe()
        {
            var s = Deck.Safe;
            if (Game.Console) s = new Rect(s.width * .03f, s.height * .03f, s.width * .94f, s.height * .94f);
            float k = Root.resolvedStyle.width / Screen.width;
            if (s == safe && k == safeK || Screen.width < 1 || float.IsNaN(k) || k <= 0) return;
            safe = s;
            safeK = k;
            hud.style.left = s.xMin * k;
            hud.style.right = (Screen.width - s.xMax) * k;
            hud.style.top = (Screen.height - s.yMax) * k;
            hud.style.bottom = Deck.Upright ? 0 : s.yMin * k * .5f;
        }
        /// <summary>Keep the markers over their places, or at the edge of the screen pointing the way.</summary>
        void Marks()
        {
            var cam = G.Player.cam;
            float w = hud.resolvedStyle.width, h = hud.resolvedStyle.height;
            foreach (var r in goals)
            {
                bool on = r.at != null && !Cine.Playing;
                if (on)
                {
                    Vector3 me = G.Player.transform.position, p = Route.To(me, r.at.Value);
                    float d = Vector3.Distance(me, p);
                    on = d > 5.5f;
                    if (on)
                    {
                        Vector3 v = cam.transform.InverseTransformPoint(p);
                        float k = 1 / (Mathf.Tan(cam.fieldOfView * .5f * Mathf.Deg2Rad) * Mathf.Max(Mathf.Abs(v.z), .1f));
                        var q = new Vector2(v.x * k * h / w, -v.y * k); // -1 to 1 across the screen
                        if (v.z < 0)
                        {
                            q.y = Mathf.Max(q.y, .3f); // behind: slide round the bottom edge
                            q = q.normalized * 3;
                        }
                        float lx = 1 - 110 / w, ly = .62f;
                        float over = Mathf.Max(Mathf.Abs(q.x) / lx, Mathf.Abs(q.y) / ly);
                        r.mark.EnableInClassList("edge", over > 1);
                        if (over > 1)
                        {
                            float ang = Mathf.Atan2(q.y * h, q.x * w) * Mathf.Rad2Deg;
                            if (Mathf.Abs(ang - r.lastAng) > .25f)
                            {
                                r.lastAng = ang;
                                r.arrow.style.rotate = new Rotate(ang);
                            }
                            q /= over;
                        }
                        r.mark.style.translate = new Translate((q.x * .5f + .5f) * w, (q.y * .5f + .5f) * h);
                        float op = Mathf.Clamp01((d - 5.5f) / 3);
                        if (Mathf.Abs(op - r.lastOp) > .01f)
                        {
                            r.lastOp = op;
                            r.mark.style.opacity = op;
                        }
                        int dm = Mathf.RoundToInt(d);
                        if (dm != r.distM)
                        {
                            r.distM = dm;
                            r.dist.text = Meters(dm);
                        }
                    }
                }
                r.mark.Show(on);
            }
        }
        /// <summary>Lane Z: "12 m", made once per number (the marker's distance changed text, and made a string, every metre).</summary>
        static string Meters(int m)
        {
            if (m < 0 || m >= meters.Length) return m + " m";
            return meters[m] ??= m + " m";
        }
        static readonly string[] meters = new string[4096];
        /// <summary>Lane Z: whether two goal texts start with the same word (Split made two arrays and strings each time).</summary>
        static bool SameFirstWord(string a, string b)
        {
            int i = a.IndexOf(' '), j = b.IndexOf(' ');
            if (i < 0) i = a.Length;
            if (j < 0) j = b.Length;
            return i == j && string.CompareOrdinal(a, 0, b, 0, i) == 0;
        }
        public void Fade(Action mid)
        {
            var p = G.Player;
            p.Frozen = true;
            fade.style.opacity = 1;
            fade.schedule
                .Execute(() =>
                         {
                             mid();
                             Garbage.Unseen(); // lane Z: the screen is black
                             fade.schedule
                                 .Execute(() =>
                                          {
                                              fade.style.opacity = 0;
                                              p.Frozen = false;
                                          })
                                 .StartingIn(160);
                         })
                .StartingIn(260);
        }
        public void FadeTo(float a) => fade.style.opacity = a;

        /// <summary>Up to twenty tools: the keyboard and controller see the page of ten the current tool is on (keys 1-0),
        /// touch sees a short strip around it, and either end shows how many more there are.</summary>
        public void Tools()
        {
            int n = G.Tools.Count, cur = G.Player.belt.Slot;
            int a, b;
            if (In.Device == Device.Touch)
            {
                a = Mathf.Clamp(cur - 2, 0, Mathf.Max(0, n - 5));
                b = Mathf.Min(n, a + 5);
            }
            else
            {
                a = cur / 10 * 10;
                b = Mathf.Min(n, a + 10);
            }
            // lane U: a switch to another tool on the same page only moves the highlight and the cooldown shade; the bar
            // was rebuilt (every slot, icon and number label) on each switch, the biggest garbage left in play (lane X)
            if (n == builtN && a == builtA && b == builtB && In.Device == builtD && cool != null && slotOf.TryGetValue(cur, out var on))
            {
                if (cur == slotWas) return;
                if (slotOf.TryGetValue(slotWas, out var off)) off.RemoveFromClassList("on");
                on.AddToClassList("on");
                cool.style.height = 0;
                on.Insert(Mathf.Min(1, on.childCount), cool);
                popped = on;
                on.AddToClassList("pop");
                on.schedule.Execute(unpop ??= () => popped?.RemoveFromClassList("pop")).StartingIn(16);
                slotWas = cur;
                return;
            }
            builtN = n;
            builtA = a;
            builtB = b;
            builtD = In.Device;
            toolsBox.Clear();
            slotOf.Clear();
            cool = null;
            toolsBox.Show(n > 1);
            toolsBox.Text(In.Pad("[PREV]"), "pic padonly");
            if (a > 0) slotOf[a - 1] = More(a, "<");
            for (int i = a; i < b; i++)
            {
                var s = toolsBox.El("slot" + (i == cur ? " on" : ""));
                var g = Upgrades.GroupById[G.Tools[i]];
                if (Ui.Tex(g.icon))
                    s.Icon(g.icon);
                else // no icon drawn yet: the name will do
                    s.Text(g.name, "h").style.fontSize = 13;
                if (i == cur)
                {
                    cool = s.El("cool");
                    if (i != slotWas) // the new tool springs up out of the belt
                    {
                        s.AddToClassList("pop");
                        s.schedule.Execute(() => s.RemoveFromClassList("pop")).StartingIn(16);
                    }
                    slotWas = i;
                }
                if (In.Device == Device.Keys) s.Text(((i - a + 1) % 10).ToString(), "num h");
                slotOf[i] = s;
            }
            if (b < n) slotOf[b] = More(n - b, ">");
            toolsBox.Text(In.Pad("[NEXT]"), "pic padonly");
        }
        int slotWas = -1, builtN = -1, builtA, builtB;
        Device builtD;
        VisualElement popped;
        Action unpop;
        VisualElement More(int count, string arrow)
        {
            var e = toolsBox.El("slot");
            e.style.width = 44;
            e.style.opacity = .8f;
            var t = e.Text(arrow == "<" ? "‹ " + count : count + " ›", "h");
            t.style.fontSize = 18;
            return e;
        }

        void Refresh()
        {
            dirty = false;
            // lane X: this runs on every pluck and sale; texts are only made when their number changes
            Num(keys, ref keysN, G.Keys);
            Num(mans, ref mansN, G.Mandrakes);
            Num(souls, ref soulsN, G.Souls);
            Num(props, ref propsN, G.Propellers);
            keyRow.Show(G.Keys > 0);
            manRow.Show(G.Mandrakes > 0);
            soulRow.Show(G.Souls > 0);
            propRow.Show(G.Propellers > 0);
            if (G.BagCount != bagN || G.Capacity != capN)
            {
                bagN = G.BagCount;
                capN = G.Capacity;
                // lane Z: one string per bag count while the bag's size stays (it was a new one on every pluck)
                if (bagStr == null || bagStr.Length != capN + 1) bagStr = new string[Mathf.Clamp(capN + 1, 1, 100001)];
                bagCount.text = bagN >= 0 && bagN < bagStr.Length ? bagStr[bagN] ??= $"{bagN} / {capN}" : $"{bagN} / {capN}";
            }
            if (bagWas >= 0 && G.BagCount > bagWas) bagPop = 1;
            bagWas = G.BagCount;
            bagCard.EnableInClassList("full", G.BagCount >= G.Capacity);
            bagFill.style.width = Length.Percent(100f * G.BagCount / G.Capacity);
            goalT = Mathf.Min(goalT, .1f); // lane X: within 0.1 s, once for a run of plucks (each one rebuilt the goals: garbage)
            bool fixedBot = false;
            foreach (var r in Robot.All)
                if (r && r.Fixed)
                {
                    fixedBot = true;
                    break;
                }
            int n = 0;
            foreach (var g in Upgrades.Groups)
                if (g.tab == "Player" || g.tab == "Robots" && fixedBot || G.Tools.Contains(g.id))
                    foreach (var u in g.ups)
                        if (!G.Maxed(u) && G.Coins >= G.Cost(u)) n++;
            if (n != upN)
            {
                upN = n;
                tabHint.text = n > 0 ? $"Upgrades ({n})" : "Upgrades";
            }
            tabCard.EnableInClassList("some", n > 0);
        }
        string[] bagStr;
        int keysN = -1, mansN = -1, soulsN = -1, propsN = -1, bagN = -1, capN = -1, upN = -1;
        static void Num(Label l, ref int was, int v)
        {
            if (v == was) return;
            was = v;
            l.text = v.ToString();
        }
        /// <summary>A stripe on the field card in each area's colour.</summary>
        public static readonly Color[] Zones =
        {
            new Color(1, .88f, .29f), new Color(.98f, .62f, .2f), new Color(.98f, .45f, .62f), new Color(.45f, .78f, .55f), new Color(.6f, .7f, 1),
            new Color(.36f, .86f, 1), new Color(.85f, .93f, 1), new Color(.95f, .5f, .3f), new Color(.7f, .5f, 1), new Color(.27f, .86f, 1)
        };
        float fieldT;
        int fieldF = -1, fieldS = -1, fieldN;
        bool fieldDone;
        void Field()
        {
            if ((fieldT -= Time.unscaledDeltaTime) > 0) return;
            fieldT = .2f;
            int f = G.Field;
            fieldCard.Show(f >= 0);
            if (f < 0) return;
            var m = G.W.Meta.fields[f];
            int s = G.Beets.Sold[f];
            bool done = G.FieldIsDone(f);
            // lane X: new text only when the field or its count changes (and every 2 s for the reward line), not 5 times a second
            if (f == fieldF && s == fieldS && done == fieldDone && --fieldN > 0) return;
            fieldF = f;
            fieldS = s;
            fieldDone = done;
            fieldN = 10;
            fieldName.text = WorldData.ZoneName(m.zone) + " " + m.num;
            fieldZone.style.backgroundColor = done ? new Color(.45f, .85f, .3f) : Zones[(m.zone % Zones.Length + Zones.Length) % Zones.Length];
            fieldSub.text = done ? "Cleared!" : $"{s:N0} / {m.count:N0} sold";
            fieldFill.style.width = Length.Percent(100f * s / m.count);
            fieldReward.text = done && m.reward != "key" && m.reward != "propeller" && !G.ZoneDone(m.zone)
                                   ? Game.RewardText(m.reward) + " here"
                                   : "Reward: " + G.RewardOf(f);
        }

        /// <summary>Sparkles that burst out round the big message and twinkle while it stays.</summary>
        void Twinkle(float dt)
        {
            bigAge += dt;
            float w = bigT.resolvedStyle.width;
            if (float.IsNaN(w) || w < 1) w = 400;
            for (int i = 0; i < sparks.Length; i++)
            {
                float a = i * 2.4f + 1.1f, out_ = Mathf.Min(1, bigAge * 3.5f);
                float x = Mathf.Cos(a) * (w * .5f + 30) * (.4f + .6f * out_), y = Mathf.Sin(a) * 46 * out_ + 40;
                float tw = Mathf.Pow(Mathf.Max(0, Mathf.Sin(bigAge * (3 + i * .7f) + i * 1.7f)), 3);
                float k = bigAge < .5f ? 1.4f - bigAge * 1.2f : .25f + .75f * tw;
                var st = sparks[i].style;
                st.translate = new Translate(x, y + (bigI.resolvedStyle.display == DisplayStyle.Flex ? 120 : 0));
                st.scale = new Scale(Vector3.one * k * (i % 2 == 0 ? 1 : .7f));
                st.rotate = new Rotate(bigAge * 40 + i * 30);
                st.opacity = Mathf.Clamp01(k);
            }
        }

        readonly Dictionary<string, int> buffSec = new Dictionary<string, int>();
        void LateUpdate()
        {
            if (!G || G.InMenu) return;
            float dt = Time.unscaledDeltaTime;
            if (savedOn && (savedT -= dt) < 0)
            {
                savedOn = false;
                saved.style.opacity = 0;
            }
            if (G.Paused || (Menus.I && Menus.I.Open)) return;
            if (dirty) Refresh();
            Field();
            if ((goalT -= dt) < 0) Objective();
            Marks();
            // the purse counts up to the real figure, and only writes new text when the figure on screen changes
            shown = Math.Abs(G.Coins - shown) < .01 ? (float)G.Coins : Mathf.Lerp(shown, (float)G.Coins, dt * 10);
            double sh = Math.Round(shown * 100) / 100;
            if (sh != coinsText)
            {
                coinsText = sh;
                coins.text = Money(sh);
            }
            if (gainT > -1) // the +coins pops up and floats away
            {
                gainT -= dt;
                gain.style.opacity = Mathf.Clamp01(gainT * 3);
                float gk = Mathf.Clamp01(1.3f - gainT);
                gain.style.translate = new Translate(0, 14 - 14 * Mathf.Min(1, gk * 5) - gk * 10);
                gain.style.scale = new Scale(Vector3.one * (1 + .35f * Mathf.Max(0, 1 - gk * 6)));
            }
            if (coinPop > 0 || coinGlow.style.opacity.value > 0)
            {
                coinPop = Mathf.Max(0, coinPop - dt * 4);
                float e = coinPop * coinPop;
                coinCard.style.scale = new Scale(Vector3.one * (1 + .08f * e));
                coinGlow.style.opacity = e;
            }
            if (bagPop > 0)
            {
                bagPop = Mathf.Max(0, bagPop - dt * 5);
                bagCard.style.scale = new Scale(Vector3.one * (1 + .05f * bagPop * bagPop));
            }
            bool showGrip = Grip > 0 && Grip < 1;
            gripBox.Show(showGrip);
            if (showGrip) gripFill.style.width = Length.Percent(Grip * 100);
            Grip = -1;
            if (cool != null)
            {
                float c01 = G.Player.belt.Cooldown01;
                if (Mathf.Abs(c01 - coolWas) > .002f)
                {
                    coolWas = c01;
                    cool.style.height = Length.Percent(c01 * 100);
                }
            }
            bool vis = G.Player.VisionLeft > 0;
            if (vis != visionOn)
            {
                visionOn = vis;
                vision.Show(vis);
            }
            if ((bigT0 -= dt) < 0)
            {
                big.EnableInClassList("on", false);
                // lane P2: a new game's first zone entry lands on the arrival's opening aerial, so the
                // area name glowed over the logo card; hold it (and keep it fresh) until the scene ends
                if (title != null && (Scenes.Busy || Cine.Playing)) titleT = Time.unscaledTime;
                else if (bigT0 < -.4f && title != null && bigs.Count == 0)
                {
                    // an area's name is only worth showing on the way in
                    if (Time.unscaledTime - titleT < 5) bigs.Enqueue((title, "", null));
                    title = null;
                }
                if (bigT0 < -.4f && bigs.Count > 0 && !Scenes.NoBanners) // lane P3: not over the arrival or the ending
                {
                    var (t, s, ic) = bigs.Dequeue();
                    var tex = string.IsNullOrEmpty(ic) ? null : Ui.Tex(ic);
                    bigI.style.backgroundImage = tex;
                    bigI.style.display = tex ? DisplayStyle.Flex : DisplayStyle.None;
                    bigT.text = In.Say(t);
                    bigS.text = In.Say(s);
                    big.EnableInClassList("on", true);
                    bigT0 = bigs.Count > 0 ? 1.8f : 3.2f;
                    bigAge = 0;
                }
            }
            if (big.ClassListContains("on")) Twinkle(dt);
            RadioCard.Tick();
            if ((achT0 -= dt) < 0)
            {
                ach.EnableInClassList("on", false);
                if (achT0 < -.5f && achs.Count > 0 && !Scenes.NoAwards)
                {
                    var a = achs.Dequeue();
                    achT.text = a.name;
                    achS.text = a.desc;
                    ach.EnableInClassList("on", true);
                    achT0 = 3.4f;
                }
            }
            while (live.Count > 0 && live[0].t < Time.unscaledTime)
            {
                var e = live[0].e; // lift away, then go
                e.AddToClassList("out");
                e.schedule.Execute(e.RemoveFromHierarchy).StartingIn(300);
                live.RemoveAt(0);
            }
            if (G.Buffs.Count != buffs.childCount)
            {
                buffs.Clear();
                buffSec.Clear();
                foreach (var k in G.Buffs.Keys)
                {
                    var r = buffs.El("card row");
                    r.Icon(Pickups.BuffIcon(k)).Tint(Pickups.BuffColor(k) * .8f);
                    r.Text(Pickups.BuffName(k), "h").style.marginRight = 10;
                    r.Text("", null, k);
                }
            }
            foreach (var k in G.Buffs)
            {
                var l = buffs.Q<Label>(k.Key);
                if (l == null) continue;
                int sec = (int)k.Value;
                if (!buffSec.TryGetValue(k.Key, out int was) || was != sec) // lane X: new text once a second, not every frame
                {
                    buffSec[k.Key] = sec;
                    l.text = $"{sec / 60}:{sec % 60:00}";
                }
                l.parent.style.opacity = k.Value > 5 ? 1 : .55f + .45f * Mathf.Abs(Mathf.Sin(Time.unscaledTime * 6)); // about to run out
            }
        }
    }

    /// <summary>The Underroot is only reached by the lift, so point at the lift first.</summary>
    public static class Route
    {
        static int Layer(Vector3 p) => p.y < -15 ? 1 : 0;
        static Elevator[] lifts;
        public static Vector3 To(Vector3 me, Vector3 p)
        {
            int a = Layer(me), b = Layer(p);
            if (a == b) return p;
            if (lifts == null || lifts.Length == 0 || !lifts[0]) lifts = UnityEngine.Object.FindObjectsByType<Elevator>(FindObjectsSortMode.None);
            foreach (var l in lifts) // lane X: a loop, not FirstOrDefault with a lambda (garbage every frame)
                if (l && (l.to == "cave") == (a == 0)) return l.transform.position + Vector3.up * 2;
            return p;
        }
    }
}
