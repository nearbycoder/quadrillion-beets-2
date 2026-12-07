using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>The jukebox in the Shed: play any tape you have found, anywhere on the island.</summary>
    public class Jukebox : Interactable
    {
        float noteT;
        public override string Prompt => "[E] Jukebox" + (Sfx.Override != null ? "  -  playing " + Collect.Tapes[Playing] : "");
        static int Playing => Mathf.Max(0, System.Array.IndexOf(Collect.TapeCues, Sfx.Override));
        public override void Use()
        {
            Sfx.Play("jukebox");
            Menus.I.OpenJukebox();
        }
        /// <summary>Puts a tape on, or takes it off with -1 so each area plays its own music again.</summary>
        public static void Play(int tape)
        {
            if (tape < 0 || tape >= Collect.TapeCues.Length || !Collect.Has("tape", tape))
            {
                Sfx.Override = null;
                Sfx.Music(Game.I.Player.transform.position.y < -15 ? "underroot" : Sfx.Cue(Game.I.Zone));
                Hud.I.Toast("Back to the music of each area");
                return;
            }
            Sfx.Override = Collect.TapeCues[tape];
            Sfx.Music(Sfx.Override);
            Hud.I.Toast("Now playing: " + Collect.Tapes[tape]);
            Collect.Achieve("jukebox");
        }
        Renderer glow;
        MaterialPropertyBlock mp;
        void Awake()
        {
            var g = Part("Glow");
            if (g) glow = g.GetComponent<Renderer>();
            mp = new MaterialPropertyBlock();
        }
        void Update()
        {
            if (G == null || G.InMenu) return;
            if (glow && (G.Player.transform.position - transform.position).sqrMagnitude < 900)
            {
                // the bubble tubes pulse along with whatever is playing
                float e = Sfx.Override == null ? 1.1f : 1.3f + Mathf.Abs(Mathf.Sin(Time.time * 4.2f)) * 1.6f;
                mp.SetFloat("_Emit", e);
                glow.SetPropertyBlock(mp);
            }
            if (Sfx.Override == null || (noteT -= Time.deltaTime) > 0) return;
            noteT = .45f;
            if ((G.Player.transform.position - transform.position).sqrMagnitude < 900)
                Fx.Sparkle(transform.position + Vector3.up * 1.6f + Random.insideUnitSphere * .3f,
                           Color.HSVToRGB(Time.time * .2f % 1, .6f, 1), 2, .8f);
        }
    }
}
