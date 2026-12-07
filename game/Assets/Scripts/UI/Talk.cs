using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>
    /// The dialogue box at the bottom of the screen: a portrait, the speaker's name in their colour and the words
    /// typed out. It doubles as the subtitles in cutscenes. Its looks are in style.uss (#talk, #radio).
    /// </summary>
    public static class TalkBox
    {
        static VisualElement wrap, box, plate, face;
        static Label letter, who, words, next;
        static string full;
        static float shown, pace = 52;
        static Line line;
        public static bool Open { get; private set; }
        /// <summary>The line on show, so whoever says it can act it out (Npc reads its mood).</summary>
        public static Line Current => Open ? line : null;
        /// <summary>Still typing the words out.</summary>
        public static bool Typing => Open && full != null && shown < full.Length;
        static bool waits, raised;

        static VisualElement glow, port;
        static void Build()
        {
            if (wrap != null && wrap.panel != null) return;
            // looks in style.uss (#talk); only the speaker's colours are set here
            wrap = Hud.I.Root.Q("hud").El(null, "talk");
            wrap.style.opacity = 1; // the hud fades its children out in cutscenes, but not this
            raised = false;
            box = wrap.El("card row tbox");
            port = box.El("tport");
            glow = port.El("tglow");
            plate = port.El("tring");
            face = plate.El("fill tface");
            face.style.backgroundSize = new BackgroundSize(BackgroundSizeType.Cover);
            letter = plate.Text("", "h tletter");
            var col = box.El("grow tcol");
            who = col.Text("", "h tname");
            words = col.Text("", "twords");
            next = box.Text("", "h tnext");
            wrap.Show(false);
        }
        /// <summary>Show a line. With wait the box waits for a press; otherwise the caller moves it along.</summary>
        public static void Show(Line l, bool wait)
        {
            Build();
            line = l;
            waits = wait;
            var s = Story.Who(l.who);
            Color c = s.color;
            plate.style.borderTopColor = plate.style.borderBottomColor = plate.style.borderLeftColor = plate.style.borderRightColor = c;
            plate.style.backgroundColor = Color.Lerp(c, new Color(.15f, .05f, .1f), .55f);
            glow.style.unityBackgroundImageTintColor = new Color(c.r, c.g, c.b, .5f);
            // a dark tab rimmed in the speaker's colour reads for pale speakers and bright ones alike
            who.style.backgroundColor = Color.Lerp(c, new Color(.16f, .02f, .08f), .72f);
            who.style.borderTopColor = who.style.borderBottomColor = who.style.borderLeftColor = who.style.borderRightColor = c;
            var t = Ui.Tex("p_" + l.who);
            face.style.backgroundImage = t;
            face.Show(t);
            letter.Show(!t);
            letter.text = l.who == "you" ? "?" : s.name.Substring(0, 1);
            who.text = s.name;
            full = l.text ?? "";
            shown = 0;
            words.text = "";
            next.text = "";
            if (!Open)
            {
                box.AddToClassList("pre");
                box.schedule.Execute(() => box.RemoveFromClassList("pre")).StartingIn(16);
            }
            wrap.Show(true);
            Open = true;
        }
        public static void Hide()
        {
            if (!Open) return;
            Open = false;
            line = null;
            wrap.Show(false);
        }
        /// <summary>Show every word now.</summary>
        public static void Finish()
        {
            if (full != null) shown = full.Length;
        }
        /// <summary>Called every frame by the story director.</summary>
        public static void Tick(float dt)
        {
            if (!Open || full == null) return;
            // above the letterbox bars when a cutscene has them
            bool high = wrap.parent != null && wrap.parent.ClassListContains("cine");
            if (high != raised)
            {
                raised = high;
                wrap.style.bottom = Length.Percent(high ? 12.5f : 3);
            }
            // the portrait bobs while its owner is talking
            float bob = shown < full.Length ? Mathf.Abs(Mathf.Sin(Time.unscaledTime * 13)) * 4 : 0;
            port.style.translate = new Translate(0, -bob);
            if (shown < full.Length)
            {
                shown = Mathf.Min(full.Length, shown + dt * pace * (In.Use ? 3 : 1));
                int n = (int)shown;
                // the rest is there but see-through, so words never jump to the next line as they appear
                words.text = n >= full.Length ? Esc(full) : Esc(full.Substring(0, n)) + "<alpha=#00>" + Esc(full.Substring(n));
                if (n >= full.Length && waits) next.text = In.Say("[E]") + "  ▼";
            }
            if (next.text.Length > 0) next.style.translate = new Translate(0, Mathf.Abs(Mathf.Sin(Time.unscaledTime * 5)) * -5);
        }
        static string Esc(string s) => s.Replace("<", "<​");
        /// <summary>The press that moves a conversation along: use, the A button, a click or a tap.</summary>
        public static bool Pressed => In.Bot != null ? In.Bot.useDown
                                                     : In.UseDown || In.Submit || In.FireDown ||
                                                           Keyboard.current != null && (Keyboard.current.enterKey.wasPressedThisFrame || Keyboard.current.spaceKey.wasPressedThisFrame) ||
                                                           Touchscreen.current != null && Touchscreen.current.primaryTouch.press.wasPressedThisFrame;
    }

    /// <summary>A radio call: a small portrait and a subtitle at the side of the screen, while play carries on.</summary>
    public static class RadioCard
    {
        static VisualElement card, plate, face;
        static Label letter, who, words;
        public static bool On { get; private set; }
        static VisualElement stripe, waves;
        static void Build()
        {
            if (card != null && card.panel != null) return;
            // looks in style.uss (#radio); only the speaker's colours are set here
            card = Hud.I.Root.Q("hud").El("card row", "radio");
            stripe = card.El("rstripe");
            plate = card.El("rring");
            face = plate.El("fill tface");
            face.style.backgroundSize = new BackgroundSize(BackgroundSizeType.Cover);
            letter = plate.Text("", "h tletter");
            var col = card.El("grow tcol");
            var top = col.El("row");
            who = top.Text("", "h rname");
            waves = top.El("row rwaves");
            for (int i = 0; i < 4; i++) waves.El("rw");
            top.Text("ON THE RADIO", "rtag");
            words = col.Text("", "rwords");
        }
        /// <summary>The little signal bars dance while a call is on.</summary>
        public static void Tick()
        {
            if (!On || waves == null) return;
            float t = Time.unscaledTime;
            for (int i = 0; i < waves.childCount; i++)
                waves[i].style.height = 6 + 12 * Mathf.Abs(Mathf.Sin(t * (7 + i * 2.3f) + i));
        }
        public static void Show(Line l)
        {
            Build();
            var s = Story.Who(l.who);
            stripe.style.backgroundColor = s.color;
            plate.style.borderTopColor = plate.style.borderBottomColor = plate.style.borderLeftColor = plate.style.borderRightColor = s.color;
            plate.style.backgroundColor = Color.Lerp(s.color, new Color(.15f, .05f, .1f), .55f);
            var t = Ui.Tex("p_" + l.who);
            face.style.backgroundImage = t;
            face.Show(t);
            letter.Show(!t);
            letter.text = s.name.Substring(0, 1);
            who.text = s.name;
            who.style.color = Color.Lerp(s.color, Color.white, .25f);
            words.text = l.text;
            card.AddToClassList("on");
            On = true;
        }
        public static void Hide()
        {
            if (card == null || !On) return;
            On = false;
            card.RemoveFromClassList("on");
        }
    }

    /// <summary>Cutscene furniture that sits above everything: the skip button, title cards and the credits.</summary>
    public static class Curtain
    {
        static Label skip;
        static VisualElement title, roll;
        public static void Skip(bool on)
        {
            if (skip == null || skip.panel == null)
            {
                skip = Hud.I.Root.Text("", "card h", "skip");
                var s = skip.style;
                s.position = Position.Absolute;
                s.right = 28;
                s.top = Length.Percent(2.4f);
                s.fontSize = 22;
                s.paddingTop = s.paddingBottom = 8;
                s.paddingLeft = s.paddingRight = 20;
                skip.Click(() => Story.Skip());
            }
            skip.text = In.Device == Device.Touch ? "Skip  ▶▶" : In.Say("[ESC]  Skip");
            skip.Show(on);
        }
        /// <summary>The game's logo over the opening shot.</summary>
        public static void Logo(float alpha)
        {
            if (title == null || title.panel == null)
            {
                title = Hud.I.Root.El(null, "cinelogo");
                var s = title.style;
                s.position = Position.Absolute;
                s.left = s.right = 0;
                s.top = Length.Percent(14);
                s.height = Length.Percent(42);
                s.backgroundImage = Ui.Tex("logo");
                s.backgroundSize = new BackgroundSize(BackgroundSizeType.Contain);
                if (!Ui.Tex("logo"))
                {
                    var t = title.Text("Quadrillion Beets 2\nElectric Beetaloo", "h");
                    t.style.fontSize = 84;
                    t.style.unityTextAlign = TextAnchor.MiddleCenter;
                }
            }
            title.style.opacity = alpha;
            title.Show(alpha > 0);
        }
        /// <summary>Credits rolling up the right side of the screen. Returns the scroll so the caller can move it.</summary>
        public static VisualElement Credits(string[] lines)
        {
            NoCredits();
            // lane P5: a soft dark band down the right-hand side, under the names: the credits' orbit faces the lit Beetaloo, and
            // white names and gold headings on its glow were hard to read
            shade = Hud.I.Root.El(null, "rollshade");
            shade.pickingMode = PickingMode.Ignore;
            var ss = shade.style;
            ss.position = Position.Absolute;
            ss.right = 0;
            ss.top = 0;
            ss.bottom = 0;
            ss.width = Length.Percent(50);
            ss.backgroundImage = Shade();
            ss.backgroundSize = new BackgroundSize(Length.Percent(100), Length.Percent(100));
            shade.SendToBack(); // under the fade to black, like the rest of the HUD
            roll = Hud.I.Root.El(null, "roll");
            var s = roll.style;
            s.position = Position.Absolute;
            s.right = Length.Percent(4);
            s.width = Length.Percent(36);
            s.top = Length.Percent(100);
            s.alignItems = Align.Center;
            foreach (var l in lines)
            {
                bool head = l.StartsWith("#");
                var t = roll.Text(head ? l.Substring(1).Trim() : l, head ? "h" : null);
                t.style.fontSize = head ? 34 : 24;
                t.style.marginTop = head ? 34 : 4;
                t.style.color = head ? new Color(1, .82f, .3f) : Color.white;
                t.style.unityTextAlign = TextAnchor.MiddleCenter;
                t.style.whiteSpace = WhiteSpace.Normal;
                t.style.textShadow = new TextShadow { offset = new Vector2(0, 2), blurRadius = 6, color = new Color(0, 0, 0, .9f) };
                // lane P5: a dark rim as well, like the big banners: the roll passes over the lit Beetaloo and the white names were lost on it
                t.style.unityTextOutlineWidth = head ? 1.4f : 1.1f;
                t.style.unityTextOutlineColor = new Color(.16f, .02f, .08f, .9f);
            }
            return roll;
        }
        public static void NoCredits()
        {
            roll?.RemoveFromHierarchy();
            roll = null;
            shade?.RemoveFromHierarchy();
            shade = null;
        }
        static VisualElement shade;
        static Texture2D shadeTex;
        /// <summary>Lane P5: clear on the left, .55 of a dark plum on the right half (made once).</summary>
        static Texture2D Shade()
        {
            if (shadeTex) return shadeTex;
            shadeTex = new Texture2D(64, 1, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            for (int x = 0; x < 64; x++)
            {
                float k = Mathf.SmoothStep(0, 1, Mathf.Clamp01(x / 63f / .45f));
                shadeTex.SetPixel(x, 0, new Color(.08f, .01f, .05f, .55f * k));
            }
            shadeTex.Apply();
            return shadeTex;
        }
    }
}
