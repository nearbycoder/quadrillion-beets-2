using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>A picnic blanket with bread, cheese and pickles. Sharing it cheers up a robot; it is restocked every sunrise.</summary>
    public class Snack : Interactable
    {
        readonly List<Renderer> food = new List<Renderer>();
        bool eaten;
        float check;
        bool Taken => Collect.Num(key ??= "snack" + uid) == Clock.Sunrise + 1;
        string key; // lane X: made once, read every frame
        Robot Buddy()
        {
            Robot best = null;
            float bd = 14 * 14;
            foreach (var r in Robot.All)
            {
                if (!r || !r.Fixed) continue;
                float d = (r.transform.position - transform.position).sqrMagnitude;
                if (d < bd)
                {
                    bd = d;
                    best = r;
                }
            }
            return best;
        }
        public override string Prompt => Taken ? null : Buddy() ? "[E] Share the snack with a robot" : "[E] Have a snack";
        void Awake()
        {
            // everything but the blanket is food
            foreach (var r in GetComponentsInChildren<Renderer>())
                if (r.gameObject != gameObject && !r.name.StartsWith("Blanket")) food.Add(r);
        }
        public override void Refresh() => Show(!Taken);
        void Show(bool on)
        {
            eaten = !on;
            foreach (var r in food) r.enabled = on;
        }
        public override void Use()
        {
            if (Taken) return;
            Collect.SetNum("snack" + uid, Clock.Sunrise + 1);
            Show(false);
            Sfx.Play("snack");
            Fx.Sparkle(transform.position + Vector3.up * .4f, new Color(1, .8f, .55f), 14);
            G.Buffs["speed"] = Mathf.Max(G.Buffs.TryGetValue("speed", out float s) ? s : 0, 25);
            var b = Buddy();
            if (b)
            {
                b.Cheer(40);
                Fx.Sparkle(b.transform.position + Vector3.up * 1.4f, new Color(1, .5f, .7f), 18, 1.4f);
                Hud.I.Toast("The robot loved it!  It works faster for a while, and so do you");
                Collect.Achieve("snack");
            }
            else
                Hud.I.Toast("Delicious.  A little spring in your step");
            if (Collect.Bump("snacks") >= 24) Collect.Achieve("snacks");
            G.Dirty();
        }
        void Update()
        {
            if (G == null || G.InMenu || (check -= Time.deltaTime) > 0) return;
            check = 2;
            if (eaten != Taken) Show(!Taken);
        }
    }
}
