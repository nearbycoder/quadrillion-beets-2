using System.Linq;
using UnityEngine;

namespace Beets
{
    /// <summary>A Volt Pylon round the Beetaloo. Each wants a Mandrake; four lit ones and a cleared island ready the lever.
    /// The island wakes one Mandrake per pylon while it is being cleared (Mandrake.Mark), so nobody has to go back.</summary>
    public class SoulPylon : Interactable
    {
        public int id;
        Transform orb, bob;
        float lit, y0;
        Renderer r;
        MaterialPropertyBlock mpb;
        void Awake()
        {
            orb = Part("Orb");
            bob = orb;
            if (!orb) orb = Part("Glow");
            mpb = new MaterialPropertyBlock();
            if (orb)
            {
                y0 = orb.localPosition.y;
                r = orb.GetComponent<Renderer>();
            }
        }
        string flag;
        bool Lit => G.Flags.Contains(flag ??= "pylon" + id); // asked every frame: build the name once
        public override string Prompt => Lit ? null : G.Mandrakes > 0 ? "[E] Offer a Mandrake" : "The pylon wants a Mandrake";
        public override void Refresh() => lit = Lit ? 1 : 0;
        public override void Use()
        {
            if (Lit) return;
            // any Mandrake will do; a spare first, in case a stone on the mainland still wants one
            int i = G.Held.FindIndex(StandingStone.IsSpare);
            if (i < 0) i = G.Held.Count - 1;
            if (i < 0)
            {
                Sfx.Play("deny");
                return;
            }
            G.Held.RemoveAt(i);
            G.Souls++;
            G.Flags.Add(flag ??= "pylon" + id);
            StartCoroutine(Light());
            G.Dirty();
            G.Save();
        }
        System.Collections.IEnumerator Light()
        {
            int n = G.Flags.Count(f => f.StartsWith("pylon"));
            yield return StandingStone.Offer(transform, new Vector3(0, 1.15f, 1.55f), new Color(.5f, .9f, 1));
            Sfx.Play("stone");
            G.Player.Shake(.4f);
            Fx.Sparkle(transform.position + Vector3.up * 5, new Color(.5f, .9f, 1), 50, 3);
            Fx.Wake(transform.position, new Color(.5f, .9f, 1));
            Cine.Bolt(transform.position + Vector3.up * 5.1f, Game.Beetaloo + Vector3.up * 30, new Color(.6f, .95f, 1), 1.2f, .2f);
            Hud.I.Big($"Volt Pylon {n} of {Game.Pylons}", n < Game.Pylons ? "+1 Beet Soul" : "+1 Beet Soul.  Clear the island, then pull the lever");
            if (n >= Game.Pylons) G.Advance(12);
        }
        void Update()
        {
            if (G == null || !orb || !r) return;
            lit = Mathf.MoveTowards(lit, Lit ? 1 : 0, Time.deltaTime);
            if (bob)
            {
                var p = bob.localPosition;
                p.y = y0 + Mathf.Sin(Time.time * 1.4f + id) * .12f * lit;
                bob.localPosition = p;
                bob.Rotate(0, Time.deltaTime * 60 * lit, 0);
            }
            mpb.SetColor("_Tint", Color.Lerp(new Color(.15f, .16f, .2f), new Color(.6f, 1.2f, 1.5f), lit));
            mpb.SetFloat("_Emit", lit * 2);
            r.SetPropertyBlock(mpb);
        }
    }
}
