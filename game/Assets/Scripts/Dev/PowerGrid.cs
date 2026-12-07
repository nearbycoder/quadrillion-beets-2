using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane TR2-A: the town's power, for the "Radio Beetsburg" trailer only (made by "tr2 power ..." in a shot list; never
    /// present in the game). After DayNight and Lamps have lit the night for this frame, it scales every lamp, lantern,
    /// window and spill light, and the glowing bulbs of the lamp posts, by a power level per light:
    ///
    ///   off        everything dark: the Big Zap's dead town
    ///   sputter s  dark, but a share s (0..1) of the lights catch for a moment now and then: the grid dying
    ///   wave x z speed [width]   the power comes back from (x, z): a ring that spreads at speed m/s; each light stutters
    ///              on over width metres (two or three blinks) and stays on
    ///   on         back to the game's own lighting
    ///   wave x z speed width peak   lane TR2-C: as wave, but each light comes on hot (peak times its own level) and
    ///              settles to half way between that and its own level: the power-on blooming bright
    ///
    /// Only lights and per-renderer material blocks are touched (the _Lit of Window slots, the _Emit of lamp bulb slots);
    /// "on" puts them back. One MonoBehaviour in this file.
    /// </summary>
    [DefaultExecutionOrder(250)]
    public class PowerGrid : MonoBehaviour
    {
        static PowerGrid me;
        enum Mode { On, Off, Wave }
        Mode mode = Mode.On;
        float sputter, speed = 60, width = 10, t0, peak = 1;
        Vector3 origin;

        struct Lamp
        {
            public Light l;
            public Vector3 p;
            public float seed;
        }
        struct Slot
        {
            public Renderer r;
            public int i;
            public Vector3 p;
            public float seed, v; // v: the slot's own value (1 for _Lit, the material's _Emit for bulbs)
        }
        readonly List<Lamp> lamps = new List<Lamp>();
        readonly List<Slot> windows = new List<Slot>(), bulbs = new List<Slot>();
        MaterialPropertyBlock mpb;
        static readonly int litId = Shader.PropertyToID("_Lit"), emitId = Shader.PropertyToID("_Emit");

        static bool Lampish(Transform t)
        {
            for (; t; t = t.parent)
            {
                string n = t.name.ToLowerInvariant();
                if (n.Contains("lamp") || n.Contains("lantern") || n.Contains("window") || n.Contains("streetlight") || n.Contains("torch") || n == "light" || n.StartsWith("light ") || n.StartsWith("spill light"))
                    return true;
                // lane TR2-B: the grid's own gear goes dark with it: the Professor's lab (its Glow is the workshop window and
                // the coil's sparks) and the free-standing Tesla coils
                if (n == "lab" || n.StartsWith("lab ") || n.StartsWith("lab(") || n.StartsWith("teslacoil")) return true;
                if (n.StartsWith("crashedtrain")) return false;
            }
            return false;
        }

        void Collect()
        {
            mpb = new MaterialPropertyBlock();
            foreach (var l in FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (l.type != LightType.Directional && Lampish(l.transform))
                    lamps.Add(new Lamp { l = l, p = l.transform.position, seed = Hash(l.transform.position) });
            foreach (var r in FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (r is ParticleSystemRenderer) continue;
                var ms = r.sharedMaterials;
                bool lampish = Lampish(r.transform);
                for (int i = 0; i < ms.Length; i++)
                {
                    var m = ms[i];
                    if (!m || !m.shader) continue;
                    if (m.shader.name == "Beets/Window")
                    {
                        if (r.transform.root.name.StartsWith("CrashedTrain")) continue;
                        windows.Add(new Slot { r = r, i = i, p = r.bounds.center, seed = Hash(r.bounds.center), v = 1 });
                    }
                    else if (lampish && m.HasProperty(emitId) && m.GetFloat(emitId) > .01f)
                        bulbs.Add(new Slot { r = r, i = i, p = r.bounds.center, seed = Hash(r.bounds.center), v = m.GetFloat(emitId) });
                }
            }
            Debug.Log($"BEETS power: {lamps.Count} lights, {windows.Count} window slots, {bulbs.Count} bulb slots");
        }
        /// <summary>lane TR2-B (tr2 glowlog): which slots of a renderer the grid drives.</summary>
        public static string Slots(Renderer r) =>
            !me ? "no grid" : string.Join(",", me.windows.FindAll(s => s.r == r).ConvertAll(s => "win" + s.i)) + " " +
                              string.Join(",", me.bulbs.FindAll(s => s.r == r).ConvertAll(s => "bulb" + s.i));
        static float Hash(Vector3 p) => Mathf.Repeat(Mathf.Sin(p.x * 12.9898f + p.z * 78.233f + p.y * 3.7f) * 43758.5453f, 1);

        /// <summary>tr2 power off | sputter s | wave x z speed [width] | on</summary>
        public static void Cmd(string[] a)
        {
            if (!me)
            {
                me = new GameObject("Trailer power").AddComponent<PowerGrid>();
                me.Collect();
            }
            float F(int i) => float.Parse(a[i], System.Globalization.CultureInfo.InvariantCulture);
            switch (a[2])
            {
            case "off":
                me.mode = Mode.Off;
                me.sputter = 0;
                break;
            case "sputter":
                me.mode = Mode.Off;
                me.sputter = F(3);
                break;
            case "wave":
                me.mode = Mode.Wave;
                me.origin = new Vector3(F(3), 0, F(4));
                me.speed = F(5);
                me.width = a.Length > 6 ? F(6) : 10;
                me.peak = a.Length > 7 ? F(7) : 1; // lane TR2-C
                me.t0 = Time.time;
                break;
            case "on":
                me.mode = Mode.On;
                me.Apply(_ => 1);
                break;
            }
        }

        float Level(Vector3 p, float seed)
        {
            float t = Time.time;
            if (mode == Mode.Off)
            {
                if (sputter <= 0 || seed > sputter) return 0;
                float n = Mathf.PerlinNoise(t * 2.3f, seed * 50);
                return n > .62f ? Mathf.PerlinNoise(t * 37, seed * 90) * .9f : 0;   // a catch, a buzz, gone
            }
            // the wave: dark ahead of the front, a stutter in it, steady behind it
            float d = new Vector2(p.x - origin.x, p.z - origin.z).magnitude;
            float u = ((t - t0) * speed - d) / Mathf.Max(width, .1f) - seed * .35f;
            if (u <= 0) return 0;
            if (u >= 1) return 1 + (peak - 1) * (.5f + .5f * Mathf.Exp(-(u - 1) * 1.2f)); // lane TR2-C: hot, then settling
            return Mathf.PerlinNoise(seed * 31, u * 9) > .42f ? Mathf.Lerp(.35f, 1, u) * Mathf.Lerp(1, peak, u) : .03f;
        }

        void Apply(System.Func<(Vector3 p, float seed), float> k)
        {
            foreach (var x in lamps)
                if (x.l)
                    x.l.intensity *= k((x.p, x.seed));
            foreach (var s in windows) Block(s, litId, k((s.p, s.seed)));
            foreach (var s in bulbs) Block(s, emitId, k((s.p, s.seed)));
        }
        void Block(Slot s, int id, float k)
        {
            if (!s.r) return;
            s.r.GetPropertyBlock(mpb, s.i);
            mpb.SetFloat(id, s.v * k);
            s.r.SetPropertyBlock(mpb, s.i);
        }

        void LateUpdate()
        {
            if (mode == Mode.On) return;
            Apply(x => Level(x.p, x.seed));
        }
    }
}
