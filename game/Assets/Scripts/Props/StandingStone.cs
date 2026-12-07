using System.Collections;
using System.Linq;
using UnityEngine;

namespace Beets
{
    /// <summary>The eight Thunder Stones round the square. Each belongs to one of the eight farm lands, the one it stands
    /// nearest to, and wakes only for a Mandrake from that land, so the story goes through every land. Every Mandrake
    /// offered gives back a Beet Soul (an awake stone takes spares), and when all eight are awake the story plays the Storm
    /// Bridge (Scenes.StormBridge).</summary>
    public class StandingStone : Interactable
    {
        /// <summary>Stone id → land (zone). The stones ring the square at 22.5° + 45°·id; each takes the land that lies
        /// that way from town: Prairie east, Orchard north-east, Ridge north, Bog north-west, Peaks west, Underroot
        /// south-west, Beach south, Canyon south-east.</summary>
        public static readonly int[] Lands = { 1, 2, 4, 3, 6, 8, 5, 7 };
        public int id;
        Renderer glow;
        MaterialPropertyBlock mpb;
        float lit;
        public int Land => Lands[id];
        Color Hue => Hud.Zones[Land];
        // The runes are modelled electric blue (landmarks.py VOLT, vertex colour) and the shader multiplies by _Tint, so
        // divide that out: lit, they glow in their land's colour (the stripe colour on the HUD's field card).
        static readonly Vector4 rune = new Vector4(.56f, .9f, 1, 1), dark = new Color(.16f, .14f, .2f).linear;
        Vector4 hue;
        void Awake()
        {
            var t = Part("Glow");
            if (t) glow = t.GetComponent<Renderer>();
            mpb = new MaterialPropertyBlock();
            var l = Hud.Zones[Lands[id]].linear;
            hue = new Vector4(l.r / rune.x, l.g / rune.y, l.b / rune.z, 1);
        }
        // flag names made once: these are asked every frame (Update, prompts, Mandrake.Due) and must not allocate
        static readonly string[] flag = { "stone0", "stone1", "stone2", "stone3", "stone4", "stone5", "stone6", "stone7" };
        public bool Lit => G.Flags.Contains(flag[id]);
        public static int IdOf(int land) => System.Array.IndexOf(Lands, land);
        static bool IsAwake(int land) => Game.I.Flags.Contains(flag[IdOf(land)]);
        /// <summary>A farm land whose stone still sleeps.</summary>
        public static bool Wants(int land) => land >= 1 && land <= 8 && !IsAwake(land);
        /// <summary>A Mandrake in hand that its own stone no longer needs (an island one, or one from a save made before
        /// Mandrakes had a land) and can go to any awake stone or a pylon.</summary>
        public static bool Spare(int land) => !Wants(land);
        public static readonly System.Predicate<int> IsSpare = Spare;
        System.Predicate<int> takes;
        bool Holding => G.Held.Exists(takes ??= Takes);
        /// <summary>What this stone takes: its own land's Mandrake, or one carried over from an old save.</summary>
        bool Takes(int land) => land == Land || land < 0;
        string Name => $"The {Mandrake.Land(Land)} Stone";
        public override string Prompt =>
            Lit ? (G.Held.Exists(IsSpare) ? "[E] Offer a spare Mandrake for its soul" : Name + " is awake")
                : Holding ? $"[E] Offer the {Mandrake.Land(Land)} Mandrake"
                          : $"{Name} sleeps. It wants a Mandrake from {WorldData.ZoneName(Land)}";
        public override void Refresh() => lit = Lit ? 1 : 0;
        public override void Use()
        {
            bool was = Lit;
            int i = was ? G.Held.FindIndex(IsSpare) : G.Held.IndexOf(Land);
            if (i < 0 && !was) i = G.Held.IndexOf(-1);
            if (i < 0)
            {
                Sfx.Play("deny");
                if (G.Mandrakes > 0)
                    Hud.I.Toast(was ? "Save your Mandrakes for their own stones" : $"{Name} wants a Mandrake from {WorldData.ZoneName(Land)}");
                return;
            }
            G.Held.RemoveAt(i);
            G.Souls++;
            if (!was) G.Flags.Add(flag[id]);
            int n = Story.Numbered("stone");
            bool woke = !was;
            G.Achieve("stone");
            if (G.Step < 9) G.Advance(9);
            bool open = woke && n >= Game.Stones; // the story raises the bridge, advances the step and gives the achievement
            G.Dirty();
            G.Save();
            Cine.Side(Offer(transform, new Vector3(0, .98f, .46f), Hue));
            StartCoroutine(Wake(woke, open));
        }
        IEnumerator Wake(bool woke, bool open)
        {
            yield return new WaitForSeconds(1.15f);
            Sfx.Play("stone");
            if (woke) Fx.Wake(transform.position, Hue);
            else Fx.Burst(transform.position + Vector3.up * 1.2f, Hue);
            G.Player.Shake(.3f);
            if (woke)
            {
                if (open) yield break; // the Storm Bridge cutscene says the rest
                Hud.I.Big($"{Name} is awake!", $"+1 Beet Soul.  {Story.Numbered("stone")} of {Game.Stones} stones");
            }
            else
                Hud.I.Big("+1 Beet Soul", "Spend souls on tool abilities in the upgrade menu");
        }

        /// <summary>A Mandrake hops from the player into the bowl, curls up and turns into light.</summary>
        public static IEnumerator Offer(Transform at, Vector3 bowl, Color c)
        {
            var P = Game.I.Player;
            Vector3 a = P.cam.transform.TransformPoint(new Vector3(0, -.5f, .9f)), b = at.TransformPoint(bowl);
            var m = Refs.Make("Mandrake", a).transform;
            Sfx.Play("mandrake", .6f, a, 1.25f);
            for (float k = 0; k < 1; k += Time.deltaTime / .65f)
            {
                m.position = Vector3.Lerp(a, b, k) + Vector3.up * Mathf.Sin(k * Mathf.PI) * .9f;
                m.rotation = Quaternion.Euler(k * 360, at.eulerAngles.y, 0);
                m.localScale = Vector3.one * Mathf.Lerp(.55f, .34f, k);
                yield return null;
            }
            m.SetPositionAndRotation(b, Quaternion.Euler(0, at.eulerAngles.y, 0));
            Fx.Dust(b, 3, .25f);
            for (float k = 0; k < 1; k += Time.deltaTime / .5f)
            {
                Cine.Glow(m, c * 2.2f, k);
                m.localScale = new Vector3(1 - k * .4f, 1 + Mathf.Sin(k * 18) * .12f, 1 - k * .4f) * .34f;
                if (Random.value < .5f) Fx.Sparkle(b + Vector3.up * .2f, c, 1, .7f);
                yield return null;
            }
            Destroy(m.gameObject);
            Fx.Sparkle(b + Vector3.up * .3f, c, 34, 2.2f);
            // its soul comes back
            for (float k = 0; k < 1; k += Time.deltaTime / .8f)
            {
                Vector3 q = Vector3.Lerp(b + Vector3.up * .5f, P.bag.position, k * k) + Vector3.up * Mathf.Sin(k * Mathf.PI) * 1.3f;
                Fx.Sparkle(q, Color.Lerp(c, Color.white, .4f), 1, .15f);
                yield return null;
            }
            Sfx.Play("catch", .5f);
        }
        void Update()
        {
            if (G == null || !glow) return;
            // asleep it shows a faint ember of its land's colour, brighter while you carry its Mandrake; awake, full colour
            bool calling = !Lit && Holding;
            lit = Mathf.MoveTowards(lit, Lit ? 1 : calling ? .3f + .12f * Mathf.Sin(Time.time * 5) : .1f, Time.deltaTime);
            float k = lit * (1 + .18f * Mathf.Sin(Time.time * 2 + id));
            mpb.SetVector("_Tint", Vector4.Lerp(dark, hue, Mathf.Clamp01(k * 1.4f)));
            mpb.SetFloat("_Emit", k * 1.8f);
            glow.SetPropertyBlock(mpb);
        }
    }
}
