using UnityEngine;

namespace Beets
{
    /// <summary>A beet with legs. It bursts out of the soil and has to be chased down. Every Mandrake belongs to the land
    /// (zone) it woke in: each of the eight farm lands wakes its own as you harvest it, and only that land's Thunder Stone
    /// takes it (StandingStone). Volt Island wakes one for each Volt Pylon while you clear it.</summary>
    public class Mandrake : Interactable
    {
        public static readonly System.Collections.Generic.List<Mandrake> All = new System.Collections.Generic.List<Mandrake>();
        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);
        Transform legL, legR, armL, armR;
        float t, tired, speed, dirT, scream;
        Vector3 dir;
        bool caught;
        Vector3 home;
        /// <summary>The land it woke in; −1 for one carried over from a save made before Mandrakes had a land.</summary>
        public int zone = -1;
        public static Mandrake Spawn(Vector3 p, int zone)
        {
            var go = Refs.Make("Mandrake", p);
            var m = go.AddComponent<Mandrake>();
            var c = go.AddComponent<CapsuleCollider>();
            c.isTrigger = true;
            c.center = new Vector3(0, .7f, 0);
            c.radius = .75f;
            c.height = 1.8f;
            m.home = p;
            m.zone = zone;
            Sfx.Play("mandrake", 1, p);
            Fx.Boom(p, 1.4f, new Color(.8f, .3f, .6f));
            if (Time.timeSinceLevelLoad > 2)
                Hud.I.Toast(StandingStone.Wants(zone) ? $"The {Land(zone)} Mandrake is awake! Catch it!" : "A Mandrake is loose! Catch it!");
            return m;
        }

        // ---- which land wakes a Mandrake, and when --------------------------------------------------------------
        // A land holds one Mandrake per big field (the island one per pylon). The first wakes once Share[land] of it has
        // been pulled up, so every land takes a real share of play but never a full clear; the rest are spread out to
        // 90% (souls for tool abilities). The island's come early, so the pylons are lit while it is being cleared.
        /// <summary>How much of each land (by zone) is pulled up before its first Mandrake wakes. It climbs through the
        /// story: by the Canyon and the Underroot the kit is bought out and the abilities are coming in, and a flat 30% made
        /// them a few minutes each against a quarter of an hour for the early lands. Frostbeet Peaks (lane U, round 5) is
        /// the largest land so far and tougher than the Beach, so 30% took a spread-spending player 35 minutes against
        /// 17-25 for the rest; 22% takes 25 (bot story route 19 -> 17).</summary>
        public static readonly float[] Share = { 0, .3f, .3f, .3f, .3f, .3f, .22f, .55f, .85f };
        static int[] total, holds;
        static Game G0 => Game.I;
        static void Count()
        {
            if (total != null) return;
            var m = G0.W.Meta;
            total = new int[m.zones.Length];
            holds = new int[m.zones.Length];
            foreach (var f in m.fields)
            {
                total[f.zone] += f.count;
                if (f.count >= 2000) holds[f.zone]++;
            }
            if (holds.Length > 9) holds[9] = Game.Pylons;
        }
        /// <summary>A farm land with a Thunder Stone (1..8), or Volt Island (9).</summary>
        public static bool Wakes(int z) => z >= 1 && z <= 9;
        /// <summary>Short name of a land, as on its stone: "Prairie", "Bog", "Underroot".</summary>
        public static string Land(int z) => z >= 0 && z < G0.W.Meta.zones.Length ? G0.W.Meta.zones[z].key : "Spare";
        public static int Total(int z)
        {
            Count();
            return total[z];
        }
        public static int Holds(int z)
        {
            Count();
            return holds[z];
        }
        public static int Planted(int z)
        {
            int n = 0;
            var f = G0.W.Meta.fields;
            for (int i = 0; i < f.Length; i++)
                if (f[i].zone == z) n += G0.Beets.Planted[i];
            return n;
        }
        public static int Harvested(int z) => Total(z) - Planted(z);
        /// <summary>Beets pulled up in a land before its k-th Mandrake wakes, rounded to a hundred.</summary>
        public static int Mark(int z, int k)
        {
            int n = Holds(z);
            float a = z == 9 ? .08f : Share[z], b = z == 9 ? .74f : .9f, f = n <= 1 ? a : a + (b - a) * Mathf.Min(k, n - 1) / (n - 1);
            return Mathf.Max(100, Mathf.RoundToInt(Total(z) * f / 100) * 100);
        }
        /// <summary>The next Mandrake of a land is ready to wake. They sleep until the Orchard opens (Mother's story),
        /// one runs about at a time, and a land whose stone still sleeps always has one more, so nobody can get stuck.</summary>
        /// Asked for every beet pulled up, so it allocates nothing and asks the gate last.
        public static bool Due(int z)
        {
            if (!Wakes(z)) return false;
            for (int i = 0; i < All.Count; i++)
                if (All[i].zone == z) return false;
            int k = G0.Woke[z], need = StandingStone.Wants(z) && !G0.Held.Contains(z) ? Mark(z, 0)
                                     : k < Holds(z)                                  ? Mark(z, k)
                                                                                     : int.MaxValue;
            return Harvested(z) >= need && G0.IsOpen(2);
        }

        void Start()
        {
            legL = Part("LegL");
            legR = Part("LegR");
            armL = Part("ArmL");
            armR = Part("ArmR");
            dir = Random.insideUnitSphere;
            dir.y = 0;
            tired = 16;
            look = transform.rotation;
            scale0 = transform.localScale;
        }
        // looks only: which way it faces, lean, squash and stretch
        Quaternion look;
        Vector3 scale0;
        float sq = 1, sqV, lean, leanV, flail;
        public override float Range => 3.4f;
        public override string Prompt => caught ? null : "[E] Catch it!";
        public override void Use()
        {
            if (caught) return;
            caught = true;
            bool stone = StandingStone.Wants(zone) && !G.Held.Contains(zone);
            G.Held.Add(zone);
            Sfx.Play("catch");
            Fx.Sparkle(transform.position + Vector3.up, new Color(1, .5f, .9f), 30, 2);
            G.Achieve("mandrake");
            int pylons = Game.Pylons - Story.Numbered("pylon");
            Hud.I.Big(stone ? $"{Land(zone)} Mandrake caught!" : "Mandrake caught!",
                      stone                       ? $"Take it to the {Land(zone)} Stone in the square"
                      : G.Step >= 10 && pylons > 0 ? "Offer it to a Volt Pylon"
                                                   : "A spare: an awake Thunder Stone trades it for a Beet Soul");
            if (G.Step == 8) G.Advance(9);
            G.Dirty();
            Destroy(gameObject);
        }
        void Update()
        {
            if (G == null || G.Paused || caught) return;
            float dt = Mathf.Min(Time.deltaTime, .05f);
            t += dt;
            Vector3 p = transform.position, d = p - G.Player.transform.position;
            d.y = 0;
            float far = d.magnitude;
            bool flee = far < 11;
            tired = flee ? tired - dt : Mathf.Min(16, tired + dt * .5f);
            float want = flee ? (tired > 0 ? 5.4f : 2.4f) : t % 7 < 2.5f ? 1.3f : 0;
            if ((dirT -= dt) < 0)
            {
                dirT = flee ? .22f : 2.4f;
                Vector3 w = flee ? d.normalized : Random.insideUnitSphere;
                if (flee) w += (home - p).normalized * Mathf.Clamp01((home - p).magnitude / 45);
                w.y = 0;
                w.Normalize();
                float best = -9;
                for (int k = 0; k < 12; k++)
                {
                    Vector3 q = Quaternion.Euler(0, k * 30, 0) * w;
                    float s = Vector3.Dot(q, w);
                    for (float r = 1; r < 5; r++)
                        if (G.W.Blocked(p.x + q.x * r, p.z + q.z * r))
                        {
                            s -= 3 / r;
                            break;
                        }
                    if (s > best)
                    {
                        best = s;
                        dir = q;
                    }
                }
            }
            speed = Mathf.Lerp(speed, want, dt * 5);
            if (speed > .2f) look = Quaternion.Slerp(look, Quaternion.LookRotation(dir), dt * 9);
            Vector3 n = p + dir * speed * dt;
            if (G.W.Blocked(n.x, n.z))
            {
                n = p;
                dirT = 0;
            }
            n.y = G.W.Height(n.x, n.z) + Mathf.Abs(Mathf.Sin(t * 11)) * .12f * Mathf.Min(1, speed);
            transform.position = n;
            float s0 = Mathf.Sin(t * (6 + speed * 3)) * Mathf.Min(1, speed) * 48;
            if (legL) legL.localRotation = Quaternion.Euler(s0, 0, 0);
            if (legR) legR.localRotation = Quaternion.Euler(-s0, 0, 0);
            float up = flee ? 0 : -160; // modelled with its arms in the air
            // fleeing: arms flail over its head, faster the closer you are
            flail = Mathf.Lerp(flail, flee ? 1 : 0, dt * 6);
            float fl = Mathf.Sin(t * (15 + 10 * Mathf.Clamp01((11 - far) / 11))) * 28 * flail;
            if (armL) armL.localRotation = Quaternion.Euler(up - s0 * .5f, 0, fl);
            if (armR) armR.localRotation = Quaternion.Euler(up + s0 * .5f, 0, fl);
            if (flee && (scream -= dt) < 0)
            {
                scream = Random.Range(1.2f, 2.4f);
                Sfx.Play("mandrake", .55f, p);
                sqV += 2.2f; // throws its head back to scream
                leanV -= 90;
            }
            // squash on each footfall, stretch between; lean into the run, waddle side to side; tremble when cornered
            float stride = Mathf.Abs(Mathf.Sin(t * 11)), run = Mathf.Min(1, speed);
            Motion.Spring(ref sq, ref sqV, 1 + (stride - .45f) * .16f * run + Mathf.Sin(t * 2.3f) * .015f, 5, .35f, dt);
            Motion.Spring(ref lean, ref leanV, speed / 5.4f * 16, 2.5f, .4f, dt);
            float shiver = flee && tired <= 0 ? Mathf.Sin(t * 60) * 3 : 0;
            transform.rotation = look * Quaternion.Euler(lean, shiver, Mathf.Sin(t * 5.5f) * 7 * run);
            transform.localScale = Vector3.Scale(scale0, Motion.Squash(sq));
            if (Random.value < dt * 4) Fx.Sparkle(p + Vector3.up, new Color(1, .5f, .9f), 1, .5f);
        }
    }
}
