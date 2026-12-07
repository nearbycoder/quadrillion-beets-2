using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Explains each thing on the farm the first time the player comes across it. The same texts fill the
    /// Guide page of the menu, so nothing is lost if a card is missed.
    /// </summary>
    public class Tips : MonoBehaviour
    {
        public class Tip
        {
            public string id, icon, title, text, flag;
            public Func<bool> when;
            public bool Seen => Game.I.Flags.Contains(flag);
        }
        public static readonly List<Tip> All = new List<Tip>();
        static Game G => Game.I;
        Interactable[] things;
        readonly Queue<Tip> queue = new Queue<Tip>();
        float look, busy;

        static Vector3 Me => G.Player.transform.position;
        bool Near<T>(float r, Func<T, bool> ok = null)
            where T : Interactable
        {
            foreach (var i in things)
                if (i is T t && t && t.isActiveAndEnabled && (t.transform.position - Me).sqrMagnitude < r * r && (ok == null || ok(t)))
                    return true;
            return false;
        }
        /// <summary>Close enough to make out, and roughly in the middle of the screen.</summary>
        bool Sees<T>(float r)
            where T : Interactable
        {
            var c = G.Player.cam.transform;
            return Near<T>(r, t =>
                              {
                                  Vector3 d = t.transform.position + Vector3.up - c.position;
                                  return !t.Flag && Vector3.Dot(d.normalized, c.forward) > .9f &&
                                         (!Physics.Raycast(c.position, d, out var h, d.magnitude - 1.5f, ~(1 << 2), QueryTriggerInteraction.Ignore) ||
                                          h.collider.GetComponentInParent<Interactable>() == t);
                              });
        }
        void Add(string id, string icon, string title, string text, Func<bool> when) =>
            All.Add(new Tip { id = id, flag = "tip_" + id, icon = icon, title = title, text = text, when = when });

        void Start()
        {
            things = FindObjectsByType<Interactable>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            All.Clear();
            Add("move", "person", "Getting around", "Walk with [WASD] and look with [MOUSE]. Hold [SHIFT] to run and press [SPACE] to jump.", () => true);
            Add("chute", "chute", "Beet chutes", "Sell everything in your basket here with [E]. Chutes with a price on them can be bought, so the next trip is shorter.",
                () => G.BagCount > 0 && Near<SellChute>(7));
            Add("field", "trophy", "Clearing a field", "Every field pays a reward once all of its beets are sold. The card in the corner shows how many are left and what you get.",
                () => G.Step >= 3 && G.Field >= 0);
            Add("key", "key", "Keys", "A key waits on its pedestal, dim and grey, until its field is cleared. Then it lights up in gold and you can take it. Each key opens one gate.",
                () => Near<KeyPedestal>(9, k => k.IsKey && !k.Flag));
            Add("gate", "lock", "Locked gates", "Each gate has its own key. Press [E] at the gate to see where that key is. The map shows every gate too.",
                () => Near<Gate>(9, g => !g.Flag));
            Add("shop", "t_Pitchfork", "The Shed", "Tools on the wall are for sale. Each one harvests in its own way. Swap between them with [SCROLL].", () => Near<ToolShop>(5, t => t.price > 0));
            Add("robot", "robots", "Broken robots", "Pay once to fix a robot and it works for you for good. Pluckers pull beets, collectors pack them into crates and haulers sell the crates.",
                () => Near<Robot>(6, r => !r.Fixed));
            Add("crate", "capacity", "Crates", "Pick a crate up with [E], then drop it by a chute to sell it, or throw it with [LMB].", () => Crate.All.Any(c => (c.transform.position - Me).sqrMagnitude < 25));
            Add("target", "accuracy", "Bullseye targets", "Hit the bullseyes with anything you can throw or fire: a crate, a grenade, the boomerang. Some hang under balloons. Each is worth 25 coins, and every fifth one gives a Beet Soul.",
                () => Sees<Target>(34));
            Add("fountain", "fountain", "Fountains", "Take a drink with [E] for a short boost. The water needs a while to fill up again.", () => Near<Fountain>(7));
            Add("chest", "chest", "Treasure chests", "Chests are hidden off the beaten path and full of coins.", () => Near<Chest>(7, c => !c.Flag));
            Add("propeller", "propeller", "Propellers", "Fix one to any working robot and it can fly straight over hedges, cliffs and water.", () => G.Propellers > 0 || Near<KeyPedestal>(8, k => !k.IsKey && !k.Flag));
            Add("rescue", "refill", "Lost beets", "Beets that rolled somewhere out of reach go back to their fields when you pull this lever.", () => Near<RescueLever>(5));
            Add("boom", "power", "Boom beets", "It is about to blow! Pull its fuse with [E] for coins, or step back and let it dig up the field for you.",
                () => FindFirstObjectByType<BoomBeet>());
            Add("mandrake", "mandrake", "Mandrakes", "Each land wakes its own as you harvest it. Chase one until it tires, then catch it with [E]. Its land's Thunder Stone wants it.",
                () => Mandrake.All.Any(m => (m.transform.position - Me).sqrMagnitude < 900));
            Add("stone", "stone", "Thunder Stones", "Each stone stands for one land and wakes for a Mandrake from it, for a Beet Soul. Wake all eight and the Storm Bridge rises.", () => Near<StandingStone>(8));
            Add("soul", "soul", "Beet Souls", "Souls buy special abilities. Max out a tool in the upgrade menu to unlock its ability.", () => G.Souls > 0);
            Add("drain", "bolt", "The Storm Drain", "It crackles because the Big Zap is still down there. It wakes when the Beetaloo does.", () => FlagGlow.Drain && (FlagGlow.Drain.position - Me).sqrMagnitude < 64 && !G.Flags.Contains("lights"));
            Add("lift", "lift", "The mine lift", "Fix it once, then step in and press [E] to ride down to the Underroot, a cave full of glowing beets. The same lift brings you back.", () => Near<Elevator>(8));
            Add("giant", "power", "The giant beet", "Keep heaving with [E]. More pulling power gets it out faster, and something is stuck underneath.", () => Near<GiantBeet>(12, g => !g.Flag));
            Add("pylon", "soul", "Volt Pylons", "The island wakes four Mandrakes as you clear it: one for each pylon round the Beetaloo. Light all four and clear the island to wake it.", () => Near<SoulPylon>(14));
            // the sequel's pickups and collectables (design/dialogue.json "tips")
            Add("talk", "person", "People", "Walk up to someone and press [E] to talk. Some of them have errands for you.", () => Near<Npc>(6));
            Add("rail", "distance", "Beet Rail", "Every area you have walked to gets a station. Press [E] on a platform to ride the train to any of them, or to buy a Battery Pack.",
                () => Near<Station>(10));
            Add("night", "vision", "Night", "Beets glow faintly after dark. The robots keep working; the fountains do not.", () => Clock.Night && G.Player.transform.position.y > -15);
            Add("storm", "bolt", "Storms", "Lightning knocks beets loose and leaves crackling pickups that refill the Zap Hoe and the Thunder Rod.",
                () => Weather.Storm > .5f || Spark.Live > 0);
            Add("juicebox", "power", "Juice Boxes", "A floating power-up. Grab it for a short burst: giant, double bag, zap hands, overclock or coin rain.",
                () => Near<JuiceBox>(9, j => !j.Taken));
            Add("bobble", "star", "Bobbleheads", "The Mayor lost 30. Each one you find goes on his shelves at town hall.", () => Collect.BobbleCount > 0 || Near<Bobble>(6, b => !b.Taken));
            Add("postcard", "picture", "Postcards", "Read them in the Scrapbook from the pause menu. A few of them are clues.", () => Collect.Count("postcard") > 0 && !Menus.I.ScrapOpen);
            Add("tape", "music", "Cassettes", "Each tape is a song. Play them on the jukebox in the Shed.", () => Collect.Count("tape") > 0);
            Add("seed", "sprout", "Golden seeds", "Plant them in the seed beds in the Allotments. Each grows a golden beet that pays every sunrise.",
                () => Collect.SeedsFound > 0 || Near<SeedBed>(6));
            Add("voltcell", "bolt", "Volt Cells", "The Professor on Turbine Ridge turns them into robot parts.", () => Collect.VoltFound > 0);
            Add("buried", "chest", "Buried treasure", "A glinting X in the ground. Dig it up with the pitchfork, the scythe or the mole.", () => Near<Buried>(8, b => !b.Dug));
            Add("geyser", "jump", "Geysers", "Stand on one when it rumbles and it will launch you into the air.", () => G.Zone == 7 && G.Player.transform.position.y < 8);
            Add("tractor", "t_Hand", "Tractor", "Press [E] to get in and out. It harvests a wide strip as you drive.", () => G.Tools.Contains("Tractor"));
            Add("goat", "person", "Lost goats", "Walk into a goat to shove it along. Sven wants all three back in the pen by his camp.", () => Near<Goat>(8, g => !g.Penned));
            Add("golden", "coin", "Golden beets", "About one beet in 4,000 is solid gold. Look for the sparkle; it pays a hundred times over.",
                () => Pickups.GoldenNear(Me, 14));
        }

        void Update()
        {
            if (G == null || G.InMenu || G.Paused || Cine.Playing || Menus.I.Open || In.Bot != null && !Force) return;
            float dt = Time.deltaTime;
            if (busy > 0 && (busy -= dt) <= 0)
            {
                Hud.I.Tip(null);
                busy = -.6f;
            }
            if (busy < 0) busy = Mathf.Min(0, busy + dt);
            if ((look -= dt) < 0)
            {
                look = .35f;
                foreach (var t in All)
                    if (!t.Seen && t.when())
                    {
                        G.Flags.Add(t.flag);
                        queue.Enqueue(t);
                        break;
                    }
            }
            if (busy != 0 || queue.Count == 0) return;
            var q = queue.Dequeue();
            Hud.I.Tip(q);
            busy = 4.5f + q.text.Length / 17f;
        }
        public static bool Force; // the screenshot harness turns tips on
        public void Clear()
        {
            queue.Clear();
            busy = 0;
            Hud.I.Tip(null);
        }
    }
}
