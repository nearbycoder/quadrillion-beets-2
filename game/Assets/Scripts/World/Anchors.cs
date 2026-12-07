using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Where the ambient life gathers: lamps for moths, hives and sunflowers for bees, lily pads for fish, fires for
    /// embers, power gear for sparks. Found once by name in the built scene, so the scene builder needs no changes.
    /// </summary>
    public static class Anchors
    {
        public static readonly List<Vector3> Lamps = new List<Vector3>(), Hives = new List<Vector3>(), Flowers = new List<Vector3>(),
                                             Lily = new List<Vector3>(), Fires = new List<Vector3>(), Volts = new List<Vector3>(),
                                             Blossom = new List<Vector3>(), Fruit = new List<Vector3>(), Shrooms = new List<Vector3>(),
                                             Spouts = new List<Vector3>();
        public static bool Ready { get; private set; }
        public static void Scan()
        {
            if (Ready) return;
            Ready = true;
            foreach (var l in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (l.type == LightType.Point && l.transform.position.y > -15 && l.color.r > l.color.b) Lamps.Add(l.transform.position);
            foreach (var g in UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects()) Walk(g.transform, 0);
        }
        static void Walk(Transform t, int depth)
        {
            string n = t.name;
            Vector3 p = t.position;
            if (n.StartsWith("Beehive")) Hives.Add(p + Vector3.up * .8f);
            else if (n.StartsWith("Sunflower") || n.StartsWith("FlowerBed") || n.StartsWith("Planter")) Flowers.Add(p + Vector3.up * .9f);
            else if (n.StartsWith("LilyPad")) Lily.Add(p);
            else if (n.StartsWith("BaseCamp ")) Fires.Add(Part(t, "Fire", new Vector3(0, .3f, 1.5f)));
            else if (n.StartsWith("Shed ")) Fires.Add(t.TransformPoint(2.6f, 1.3f, -6.6f)); // the stove
            else if (n.StartsWith("Substation") || n.StartsWith("TeslaCoil") || n.StartsWith("VoltPylon") || n.StartsWith("StormDrain"))
                Volts.Add(Part(t, "Glow", new Vector3(0, 3, 0)));
            else if (n.StartsWith("PowerPole")) Volts.Add(p + Vector3.up * 7);
            else if (n.StartsWith("TreePink")) Blossom.Add(p + Vector3.up * 4);
            else if (n.StartsWith("TreeApple") || n.StartsWith("TreePear")) Fruit.Add(p + Vector3.up * 4);
            else if ((n.StartsWith("GlowShroom") || n.StartsWith("GlowRoot")) && p.y > -15) Shrooms.Add(p + Vector3.up * .5f);
            else if (n.StartsWith("Fountain ")) Spouts.Add(Part(t, "Water", new Vector3(0, 1, 0)));
            if (depth < 3)
                for (int i = 0; i < t.childCount; i++) Walk(t.GetChild(i), depth + 1);
        }
        static Vector3 Part(Transform t, string n, Vector3 or)
        {
            var c = Parts.Find(t, n);
            return c ? c.position : t.TransformPoint(or);
        }
        /// <summary>The nearest anchor within r of p, or false.</summary>
        public static bool Near(List<Vector3> l, Vector3 p, float r, out Vector3 at)
        {
            float best = r * r;
            at = default;
            bool any = false;
            for (int i = 0; i < l.Count; i++)
            {
                float d = (l[i] - p).sqrMagnitude;
                if (d < best)
                {
                    best = d;
                    at = l[i];
                    any = true;
                }
            }
            return any;
        }
        /// <summary>Any anchor within r of p, picked at random (a few tries), or false.</summary>
        public static bool Any(List<Vector3> l, Vector3 p, float r, out Vector3 at)
        {
            at = default;
            if (l.Count == 0) return false;
            for (int k = 0; k < 12; k++)
            {
                var q = l[Random.Range(0, l.Count)];
                if ((q - p).sqrMagnitude < r * r)
                {
                    at = q;
                    return true;
                }
            }
            return Near(l, p, r, out at);
        }
    }
}
