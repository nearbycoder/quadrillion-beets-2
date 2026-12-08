using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>The title screen's showmanship: the logo crackles with arcs and sparkles, lightning strikes the
    /// Beetaloo behind it, and menu rows arrive one after another.</summary>
    public partial class Menus
    {
        VisualElement logoGlow;
        readonly VisualElement[] logoArcs = new VisualElement[3], logoSparks = new VisualElement[6];
        // where the sparkles sit on the logo (share of its box) and how big they get
        static readonly Vector3[] sparkAt =
        {
            new Vector3(.86f, .3f, 1), new Vector3(.17f, .2f, .7f), new Vector3(.55f, .38f, .8f), new Vector3(.95f, .6f, .6f),
            new Vector3(.33f, .5f, .6f), new Vector3(.7f, .86f, .7f)
        };
        float strikeT = 1.6f, arcT, flare, thunderT = -1;
        int arcOn = -1, strikes;

        /// <summary>The logo with its halo, arcs and sparkles, inside the title's left column.</summary>
        void Logo(VisualElement p)
        {
            var w = p.El("logowrap");
            logoGlow = w.El("lglow");
            for (int i = 0; i < logoArcs.Length; i++) logoArcs[i] = w.El("larc b0");
            w.El("logo").style.backgroundImage = Ui.Tex("logo");
            for (int i = 0; i < logoSparks.Length; i++)
            {
                var k = logoSparks[i] = w.El("spk");
                k.style.left = Length.Percent(sparkAt[i].x * 100);
                k.style.top = Length.Percent(sparkAt[i].y * 100);
            }
            arcOn = -1;
            strikeT = 1.6f;
        }

        /// <summary>Rows slide in one after another, each a moment after the last.</summary>
        static void Stagger(VisualElement list, int startMs)
        {
            int i = 0;
            foreach (var e in list.Children())
            {
                if (!e.ClassListContains("item")) continue;
                foreach (var ch in e.Children())
                    if (ch.ClassListContains("col") || ch.ClassListContains("plate"))
                        ch.usageHints = UsageHints.DynamicTransform;
                e.AddToClassList("wait");
                e.schedule.Execute(() => e.RemoveFromClassList("wait")).StartingIn(startMs + i++ * 55);
            }
        }

        void TitleFx()
        {
            if (main == null || logoGlow == null || logoGlow.panel == null) return;
            float dt = Time.unscaledDeltaTime, t = Time.unscaledTime;
            flare = Mathf.Max(0, flare - dt * 2.5f);
            logoGlow.style.opacity = .4f + .1f * Mathf.Sin(t * 1.7f) + .45f * flare;
            logoGlow.style.scale = new Scale(Vector3.one * (1 + .03f * Mathf.Sin(t * 1.1f) + .06f * flare));
            for (int i = 0; i < logoSparks.Length; i++)
            {
                float k = Mathf.Pow(Mathf.Max(0, Mathf.Sin(t * (.9f + i * .23f) + i * 2.1f)), 6) + flare * .6f;
                var st = logoSparks[i].style;
                st.scale = new Scale(Vector3.one * k * sparkAt[i].z);
                st.rotate = new Rotate(t * 30 + i * 40);
                st.opacity = Mathf.Clamp01(k * 1.5f);
            }
            // now and then an arc cracks across the letters, flickering between three drawings
            if ((strikeT -= dt) < 0)
            {
                strikeT = Random.Range(2.2f, 5.5f);
                arcOn = Random.Range(0, logoArcs.Length);
                arcT = .32f;
                flare = 1;
                var st = logoArcs[arcOn].style;
                bool side = Random.value < .5f;
                st.left = Length.Percent(side ? Random.Range(-8f, 10f) : Random.Range(55f, 72f));
                st.top = Length.Percent(Random.Range(5f, 70f));
                st.rotate = new Rotate(Random.Range(-35f, 35f) + (side ? 180 : 0));
                Ui.Snd("zap", null, .06f); // silent until the sequel's zap is recorded
                if (++strikes % 2 == 1) thunderT = .1f; // every other one is a real bolt on the Beetaloo
            }
            for (int i = 0; i < logoArcs.Length; i++)
            {
                bool on = i == arcOn && arcT > 0;
                logoArcs[i].style.opacity = on ? Mathf.Clamp01(arcT * 8) * (Random.value < .2f ? .3f : 1) : 0;
                if (on)
                {
                    int f = (int)(t * 22) % 3;
                    logoArcs[i].EnableInClassList("b0", f == 0);
                    logoArcs[i].EnableInClassList("b1", f == 1);
                    logoArcs[i].EnableInClassList("b2", f == 2);
                }
            }
            arcT -= dt;
            if (thunderT > 0 && (thunderT -= dt) <= 0)
            {
                Vector3 top = Game.Beetaloo + Vector3.up * 44;
                Cine.Bolt(top + new Vector3(Random.Range(-30f, 30f), 70, Random.Range(-30f, 30f)), top + Vector3.up * Random.Range(0, 6f),
                          new Color(.55f, .9f, 1), .35f, 1.6f);
                Ui.Snd("thunder_far", null, .25f);
            }
        }
    }
}
