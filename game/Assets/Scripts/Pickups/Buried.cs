using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A glinting X in the ground. Stab it with the pitchfork, scythe or mole, or press E while holding one, and a
    /// chest pops up full of coins. Three of them are on the Captain's map.
    /// </summary>
    public class Buried : Interactable
    {
        public int id;
        public float coins = 250;
        public bool map;
        public Transform chest;
        static readonly List<Buried> all = new List<Buried>();
        float glintT;
        Vector3 c0;
        public bool Dug => Collect.Has("dug", id);
        void OnEnable() => all.Add(this);
        void OnDisable() => all.Remove(this);
        void Awake()
        {
            if (chest) c0 = chest.localPosition;
        }
        public override float Range => 3.6f;
        public override string Prompt
        {
            get
            {
                if (Dug) return null;
                if (Pickups.Digs(G.Player.belt.Tool)) return "[E] Dig here";
                foreach (var t in G.Tools)
                    if (Pickups.Digs(t)) return "[E] Dig it up";
                return "Something is buried here. Dig it up with a pitchfork, scythe or mole";
            }
        }
        public override void Refresh()
        {
            StopAllCoroutines();
            foreach (var r in GetComponentsInChildren<Renderer>(true))
                if (!chest || !r.transform.IsChildOf(chest)) r.enabled = !Dug;
            if (chest)
            {
                chest.localPosition = c0;
                chest.gameObject.SetActive(false);
            }
            foreach (var c in GetComponents<Collider>()) c.enabled = !Dug;
        }
        public override void Use()
        {
            if (Dug) return;
            bool can = Pickups.Digs(G.Player.belt.Tool);
            foreach (var t in G.Tools) can |= Pickups.Digs(t);
            if (!can)
            {
                Sfx.Play("deny", .6f);
                Hud.I.Toast("You need something to dig with");
                return;
            }
            Dig();
        }
        /// <summary>A digging tool landed near here.</summary>
        public static void DigAt(Vector3 p, float r)
        {
            for (int i = all.Count - 1; i >= 0; i--)
            {
                var b = all[i];
                Vector3 d = b.transform.position - p;
                d.y *= .5f;
                if (!b.Dug && d.sqrMagnitude < r * r) b.Dig();
            }
        }
        void Dig()
        {
            G.Flags.Add(Collect.Key("dug", id));
            int n = Collect.Count("dug");
            double c = coins;
            G.Earn(c);
            Sfx.Play("dig");
            Sfx.Play("chest", .8f);
            Fx.Dirt(transform.position, 30);
            Fx.Dust(transform.position, 6, 1);
            Fx.Coins(transform.position + Vector3.up * .6f, 30);
            G.Player.Shake(.1f);
            string sub = $"+{Hud.Money(c)} coins  -  {n} of {Collect.TreasureCount} treasures";
            if (map)
            {
                int m = 0;
                foreach (var b in FindObjectsByType<Buried>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    if (b.map && b.Dug) m++;
                for (int k = 1; k <= m; k++) G.Flags.Add("treasure" + k); // the Captain asks for treasure3
                sub = $"+{Hud.Money(c)} coins  -  the Captain's treasure {m} of 3";
                Story.Event("treasure" + m);
            }
            Hud.I.Big(map ? "Pirate treasure!" : "Buried treasure!", sub, "c_treasure");
            Collect.Achieve("treasure");
            if (n >= Collect.TreasureCount) Collect.Achieve("treasures");
            foreach (var r in GetComponentsInChildren<Renderer>())
                if (!chest || !r.transform.IsChildOf(chest)) r.enabled = false;
            foreach (var col in GetComponents<Collider>()) col.enabled = false;
            if (chest) StartCoroutine(Pop());
            G.Dirty();
        }
        /// <summary>The chest leaps out of the hole, opens, showers coins, then sinks back down.</summary>
        IEnumerator Pop()
        {
            chest.gameObject.SetActive(true);
            var lid = Parts.Find(chest, "Lid");
            Vector3 low = c0 - Vector3.up * .9f, high = c0 + Vector3.up * .15f;
            for (float t = 0; t < 1; t += Time.deltaTime / .6f)
            {
                chest.localPosition = Vector3.LerpUnclamped(low, high, Cine.Bounce(t));
                yield return null;
            }
            for (float t = 0; t < 1; t += Time.deltaTime / .4f)
            {
                if (lid) lid.localRotation = Quaternion.Euler(-108 * Cine.Bounce(t), 0, 0);
                yield return null;
            }
            Fx.Coins(chest.position + Vector3.up * .5f, 26);
            Fx.Sparkle(chest.position + Vector3.up * .7f, new Color(1, .85f, .4f), 24, 1.6f);
            yield return new WaitForSeconds(4);
            for (float t = 0; t < 1; t += Time.deltaTime / 1.2f)
            {
                chest.localPosition = Vector3.Lerp(high, low, t * t);
                yield return null;
            }
            chest.gameObject.SetActive(false);
        }
        void Update()
        {
            if (G == null || G.InMenu || Dug) return;
            Vector3 d = G.Player.transform.position - transform.position;
            if (d.sqrMagnitude > 900 || (glintT -= Time.deltaTime) > 0) return;
            glintT = Random.Range(.6f, 1.6f);
            Fx.Sparkle(transform.position + Vector3.up * .08f + Random.insideUnitSphere * .3f, new Color(1, .93f, .6f), 2, .5f);
        }
    }
}
