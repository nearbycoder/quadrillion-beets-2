using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// The town after dark: windows light up one by one through the evening (Window.shader reads _BeetWin), warm light
    /// spills from the Town Hall, the stations and the huts onto the ground in front of them, and flames flicker
    /// (campfires strongly, lanterns a little). Street lamps themselves are switched by DayNight.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public class Lamps : MonoBehaviour
    {
        /// <summary>0 by day, 1 once the evening is in: how many windows are lit, how bright the night lights are.</summary>
        public static float Lit;
        /// <summary>A smooth wobble, -1..1, different for every seed.</summary>
        public static float Flicker(float seed) =>
            (Mathf.PerlinNoise(Time.time * 7.3f, seed) - .5f) * 1.4f + (Mathf.PerlinNoise(Time.time * 19f, seed + 9.1f) - .5f) * .6f;

        /// <summary>Spill lights by building: model name, then (x, y, z) in the building's space, power, range.</summary>
        static readonly (string m, Vector3 at, float power, float range)[] spills = {
            ("TownHall", new Vector3(0, 4.3f, 7.2f), 3.4f, 11), ("TownHall", new Vector3(-6.4f, 1.9f, 6.5f), 1.4f, 5.5f), ("TownHall", new Vector3(6.4f, 1.9f, 6.5f), 1.4f, 5.5f),
            ("TownHall", new Vector3(-3.7f, 1.9f, -6.5f), 1.3f, 5.5f), ("TownHall", new Vector3(3.7f, 1.9f, -6.5f), 1.3f, 5.5f),
            ("TownHall", new Vector3(-8.9f, 1.9f, 0), 1.3f, 5.5f), ("TownHall", new Vector3(8.9f, 1.9f, 0), 1.3f, 5.5f),
            ("Station", new Vector3(-7.5f, 3.35f, 1.6f), 1.6f, 7), ("Station", new Vector3(7.5f, 3.35f, 1.6f), 1.6f, 7),
            ("Station", new Vector3(0, 3.2f, -.3f), 1.8f, 8), ("Station", new Vector3(-6.2f, 1.9f, 2.5f), 1, 4),
            ("BeachHut", new Vector3(0, 2, 2.1f), 1.1f, 5), ("MaintHut", new Vector3(0, 2.05f, 2.3f), 1.6f, 6),
        };
        readonly List<(Light l, float p)> spill = new List<(Light, float)>(), fire = new List<(Light, float)>();
        readonly List<Light> lanterns = new List<Light>();
        static readonly int winId = Shader.PropertyToID("_BeetWin");

        void Start()
        {
            var world = GameObject.Find("World");
            if (!world) return;
            var camps = new List<Vector3>();
            foreach (Transform grp in world.transform)
                foreach (Transform b in grp)
                {
                    string n = b.name;
                    if (n.StartsWith("Campfire")) camps.Add(b.position);
                    if (n.StartsWith("CrashedTrain")) Dark(b); // nobody home in a wreck
                    if (n.StartsWith("Lantern"))
                        foreach (var l in b.GetComponentsInChildren<Light>())
                            lanterns.Add(l);
                    foreach (var s in spills)
                        if (n.StartsWith(s.m) && (n.Length == s.m.Length || n[s.m.Length] == ' '))
                        {
                            var l = new GameObject("Spill light").AddComponent<Light>();
                            l.transform.SetParent(b, false);
                            l.transform.position = b.position + b.rotation * s.at;
                            l.type = LightType.Point;
                            l.color = new Color(1, .72f, .44f);
                            l.range = s.range;
                            l.intensity = 0;
                            l.shadows = LightShadows.None;
                            l.enabled = false;
                            spill.Add((l, s.power));
                        }
                }
            // the light that goes with each campfire (a "glow" Light placed beside it)
            var glow = world.transform.Find("glow");
            if (glow)
                foreach (Transform g in glow)
                    foreach (var c in camps)
                        if ((g.position - c).sqrMagnitude < 9)
                            foreach (var l in g.GetComponentsInChildren<Light>())
                                fire.Add((l, l.intensity));
        }

        static void Dark(Transform t)
        {
            var mpb = new MaterialPropertyBlock();
            mpb.SetFloat("_Lit", 0);
            foreach (var r in t.GetComponentsInChildren<Renderer>())
            {
                var ms = r.sharedMaterials;
                for (int i = 0; i < ms.Length; i++)
                    if (ms[i] && ms[i].shader.name == "Beets/Window") r.SetPropertyBlock(mpb, i);
            }
        }

        void LateUpdate()
        {
            Lit = Mathf.SmoothStep(0, 1, (DayNight.Night - .12f) / .5f);
            float late = DayNight.Shown < 4.6f ? 1 : 0; // the small hours: the odd window flutters
            Shader.SetGlobalVector(winId, new Vector4(Lit, late, 0, 0));
            bool on = Shader.GetGlobalFloat("_BeetQ") >= 1 && !Env.Plain && Lit > .01f;
            for (int i = 0; i < spill.Count; i++)
            {
                var (l, p) = spill[i];
                if (!l) continue;
                l.enabled = on;
                l.intensity = p * Lit * (1 + Flicker(i * 1.37f) * .04f);
            }
            if (Env.Plain) return;
            // flames: campfires dance; lanterns (lit by DayNight this frame) waver a touch
            for (int i = 0; i < fire.Count; i++)
                if (fire[i].l)
                    fire[i].l.intensity = fire[i].p * (.86f + Flicker(i * 2.9f + 40) * .22f);
            for (int i = 0; i < lanterns.Count; i++)
                if (lanterns[i] && lanterns[i].enabled)
                    lanterns[i].intensity *= 1 + Flicker(i * 4.3f + 80) * .07f;
        }
    }
}
