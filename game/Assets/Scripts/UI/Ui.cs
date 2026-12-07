using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>Small helpers for building UI Toolkit trees in code.</summary>
    public static class Ui
    {
        static readonly Dictionary<string, Texture2D> icons = new Dictionary<string, Texture2D>();
        static readonly Dictionary<string, bool> sounds = new Dictionary<string, bool>();
        /// <summary>A sound from the sequel's list, or an older stand-in (or nothing) until it has been recorded.</summary>
        public static void Snd(string want, string old, float vol)
        {
            if (!sounds.TryGetValue(want, out bool ok))
                sounds[want] = ok = Resources.Load<AudioClip>("Audio/" + want) || Resources.Load<AudioClip>("Audio/" + want + "_1");
            if (ok || old != null) Sfx.Play(ok ? want : old, vol);
        }
        public static Texture2D Tex(string n)
        {
            if (!icons.TryGetValue(n, out var t)) icons[n] = t = Resources.Load<Texture2D>("Icons/" + n);
            return t;
        }
        public static VisualElement El(this VisualElement p, string cls = null, string name = null)
        {
            var e = new VisualElement { name = name, pickingMode = PickingMode.Ignore };
            if (cls != null)
                foreach (var c in cls.Split(' ')) e.AddToClassList(c);
            p.Add(e);
            return e;
        }
        public static Label Text(this VisualElement p, string t, string cls = null, string name = null)
        {
            var e = new Label(t) { name = name, pickingMode = PickingMode.Ignore };
            if (cls != null)
                foreach (var c in cls.Split(' ')) e.AddToClassList(c);
            p.Add(e);
            return e;
        }
        public static VisualElement Icon(this VisualElement p, string n, string cls = "icon")
        {
            var e = p.El(cls);
            e.style.backgroundImage = Tex(n);
            if (Full(n)) e.AddToClassList("art");
            return e;
        }
        public static Label Button(this VisualElement p, string t, string cls, System.Action click)
        {
            var b = p.Text(t, cls);
            b.AddToClassList("h");
            b.Click(click);
            return b;
        }
        /// <summary>A button with an icon in front of the words.</summary>
        public static VisualElement Wide(this VisualElement p, string icon, string t, string cls, System.Action click)
        {
            var b = p.El("wide row " + cls);
            b.Icon(icon).EnableInClassList("coin", icon == "coin");
            b.Text(t, "h");
            b.Click(click);
            return b;
        }
        /// <summary>One line of a full-screen menu.</summary>
        public static VisualElement Item(this VisualElement p, string icon, string t, string sub, System.Action click)
        {
            var b = p.El("item row");
            b.El("plate").Icon(icon);
            var c = b.El("col");
            c.Text(t, "t h");
            if (sub != null) c.Text(sub, "s");
            b.El("zapi");
            b.Click(click);
            return b;
        }
        /// <summary>Rendered pictures (tools, portraits, collectables) keep their own colours; the rest are tinted symbols.</summary>
        public static bool Full(string n) => n != null && (n.StartsWith("t_") || n.StartsWith("c_") || n.StartsWith("p_"));
        /// <summary>An icon on a round coloured plate.</summary>
        public static VisualElement Plate(this VisualElement p, string icon, string cls = "")
        {
            bool art = Full(icon) || icon == "coin" || icon == "beet" || icon == "mandrake";
            var e = p.El(("plate " + cls).Trim());
            e.EnableInClassList("pale", art);
            e.Icon(icon).EnableInClassList("art", art);
            return e;
        }
        /// <summary>The title on a ribbon across the top of a panel.</summary>
        public static void Ribbon(this VisualElement p, string t) => p.El("ribbon").Text(t, "h");
        public static void Click(this VisualElement e, System.Action click)
        {
            e.pickingMode = PickingMode.Position;
            e.AddToClassList("nav");
            e.userData = (System.Action)(() =>
                                         {
                                             Sfx.Play("click", .5f);
                                             click();
                                         });
            e.RegisterCallback<ClickEvent>(_ => ((System.Action)e.userData)());
            e.RegisterCallback<PointerEnterEvent>(
                _ => Sfx.Play("hover", .25f));
        }
        /// <summary>A puff of sparkles out of an element: buying, unlocking. Driven by its own schedule rather than a
        /// transition, so it plays the same however soon after being made the element is drawn.</summary>
        public static void Burst(this VisualElement e, int n = 7, float reach = 90)
        {
            var b = e.El("burst");
            var to = new Vector3[n];
            for (int i = 0; i < n; i++)
            {
                b.El("spk");
                float a = (i + Random.value * .6f) / n * Mathf.PI * 2, d = reach * Random.Range(.7f, 1.1f);
                to[i] = new Vector3(Mathf.Cos(a) * d, Mathf.Sin(a) * d * .8f, Random.Range(-120f, 120f));
            }
            float t0 = Time.unscaledTime;
            b.schedule.Execute(() =>
                               {
                                   float k = (Time.unscaledTime - t0) / .6f;
                                   if (k >= 1)
                                   {
                                       b.RemoveFromHierarchy();
                                       return;
                                   }
                                   float o = 1 - (1 - k) * (1 - k) * (1 - k);
                                   for (int i = 0; i < b.childCount; i++)
                                   {
                                       var st = b[i].style;
                                       st.translate = new Translate(to[i].x * o, to[i].y * o);
                                       st.scale = new Scale(Vector3.one * (1.2f - k));
                                       st.rotate = new Rotate(to[i].z * o);
                                       st.opacity = 1 - k * k;
                                   }
                               })
                .Every(0);
        }
        public static VisualElement Tint(this VisualElement e, Color c)
        {
            e.style.unityBackgroundImageTintColor = c;
            return e;
        }
        public static readonly Color Beet = new Color32(186, 32, 94, 255), Ink = new Color32(74, 34, 46, 255);
        public static void Show(this VisualElement e, bool on) => e.EnableInClassList("hide", !on);
    }
}
