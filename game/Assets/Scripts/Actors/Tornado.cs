using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A little tornado from the Tornado Jar. It wanders towards loose beets, swallows them, rips planted ones
    /// loose once upgraded, and every few seconds spits what it has eaten into the nearest chute. Pooled.
    /// </summary>
    public class Tornado : MonoBehaviour
    {
        static readonly List<Tornado> pool = new List<Tornado>();
        public static int Active;
        readonly List<int> hit = new List<int>(64);
        int[] n;
        int count, delivered, target = -1;
        float life, max, R, power, speed, seekT, spitT, fxT, knockT, t, seed;
        Vector3 pos, vel, home;
        Transform funnel, top;
        bool real;

        public static Tornado Spawn(Vector3 at, Vector3 dir)
        {
            Tornado o = null;
            foreach (var x in pool)
                if (!x.gameObject.activeSelf)
                {
                    o = x;
                    break;
                }
            if (!o)
            {
                o = new GameObject("Tornado").AddComponent<Tornado>();
                o.real = Refs.Has("Tornado");
                if (o.real) o.funnel = Refs.Make("Tornado", Vector3.zero, default, o.transform).transform;
                o.top = new GameObject("Mouth").transform;
                o.top.SetParent(o.transform, false);
                pool.Add(o);
            }
            var G = Game.I;
            if (o.n == null || o.n.Length != G.Bag.Length) o.n = new int[G.Bag.Length];
            System.Array.Clear(o.n, 0, o.n.Length);
            o.life = o.max = G.Stat("tnlife");
            o.R = G.Stat("tnrad");
            o.power = G.Stat("tnpower") * G.Bonus("power");
            o.speed = G.Stat("tnspeed");
            o.count = o.delivered = 0;
            o.target = -1;
            o.seekT = o.spitT = o.t = 0;
            o.seed = Random.value * 50;
            dir.y = 0;
            o.vel = dir.normalized * o.speed;
            o.pos = o.home = at;
            o.transform.position = at;
            o.gameObject.SetActive(true);
            Active++;
            Fx.Dust(at, 8, 1.2f);
            return o;
        }

        void Update()
        {
            var G = Game.I;
            if (G.Paused) return;
            float dt = Mathf.Min(Time.deltaTime, .04f);
            var B = G.Beets;
            var W = G.W;
            t += dt;
            life -= dt;
            float grow = Mathf.Clamp01(t * 2) * Mathf.Clamp01(life * 1.5f);
            if (life <= 0)
            {
                Spit(G);
                Active--;
                gameObject.SetActive(false);
                Fx.Dust(pos, 6, 1);
                return;
            }
            // steer: loose beets first, then planted ones it can tear up, otherwise drift
            if ((seekT -= dt) < 0)
            {
                seekT = .6f;
                target = B.FindFar(pos, 18, BeetWorld.AnyLoose);
                if (target < 0 && power > 0) target = B.FindFar(pos, 14, BeetWorld.OnlyPlanted);
            }
            Vector3 want = vel;
            if (target >= 0 && B.State[target] != BeetState.Gone)
            {
                want = B.Pos[target] - pos;
                want.y = 0;
            }
            if ((pos - home).sqrMagnitude > 45 * 45) want = home - pos;
            want.y = 0;
            want = Quaternion.Euler(0, (Mathf.PerlinNoise(seed, t * .5f) - .5f) * 70, 0) * want.normalized * speed;
            vel = Vector3.Lerp(vel, want, dt * 1.6f);
            Vector3 next = pos + vel * dt;
            if (W.Blocked(next.x, next.z) || W.Height(next.x, next.z) < -.3f && W.Height(next.x, next.z) > -15)
            {
                vel = -vel;
                target = -1;
                seekT = 1;
            }
            else
                pos = next;
            pos.y = W.Height(pos.x, pos.z);
            transform.position = pos;
            top.position = pos + Vector3.up * (1.2f + R * .5f);
            if (funnel)
            {
                funnel.localScale = Vector3.one * (R * .5f * (.3f + .7f * grow));
                funnel.localRotation = Quaternion.Euler(Mathf.Sin(t * 2.3f) * 7, t * 900, Mathf.Cos(t * 1.9f) * 7);
            }
            // eat loose beets, loosen planted ones
            B.Query(pos, R * grow, BeetWorld.AnyLoose, hit, 48);
            foreach (int i in hit)
                if (!B.IsHoming(i))
                {
                    n[B.Field[i]]++;
                    count++;
                    B.Home(i, top);
                }
            if (power > 0)
            {
                B.Query(pos, R * .8f * grow, BeetWorld.OnlyPlanted, hit, 40);
                foreach (int i in hit) B.Pull(i, power * dt, Vector3.up * 5 + Random.insideUnitSphere * 2);
            }
            if ((spitT += dt) > 3.5f && count > 0) Spit(G);
            // a lift for a player who walks into it
            var P = G.Player;
            Vector3 d = P.transform.position - pos;
            d.y = 0;
            if ((knockT -= dt) < 0 && d.magnitude < R * .9f && P.transform.position.y < pos.y + 3)
            {
                knockT = 1.6f;
                P.Knock(Vector3.Cross(Vector3.up, d.normalized) * 5 + d.normalized * 2 + Vector3.up * 8);
                Sfx.Play("whoosh", .7f);
            }
            Look(dt, grow, d.magnitude);
        }

        /// <summary>The funnel is mostly particles, so it works before (or without) a model.</summary>
        void Look(float dt, float grow, float far)
        {
            if ((fxT -= dt) < 0 && far < 70)
            {
                fxT = real ? .05f : .025f;
                float h = Random.value, a = t * 9 + Random.value * 6.3f, r = (.25f + h * 1.1f) * R * .6f * grow;
                Fx.Swirl(pos + new Vector3(Mathf.Cos(a) * r, .2f + h * (2 + R) * grow, Mathf.Sin(a) * r), new Color(.92f, .95f, 1, .5f));
                Fx.Swirl(pos + new Vector3(-Mathf.Cos(a) * r * .6f, .1f + h * 1.2f * grow, -Mathf.Sin(a) * r * .6f), new Color(.8f, .7f, .55f, .45f));
                if (Random.value < .25f) Fx.Dust(pos, 1, .6f + R * .2f);
                if (Random.value < .1f) Fx.Dirt(pos + Vector3.up * .3f, 2);
                if (Random.value < .12f) Fx.Leaves(pos + new Vector3(Mathf.Cos(a) * r, 1 + h * 2, Mathf.Sin(a) * r), 1, new Color(.4f, .65f, .15f), new Color(.85f, .7f, .2f));
            }
            Sfx.Loop("tornado", Mathf.Clamp01(1 - far / 40) * .55f * grow, 1);
        }

        void Spit(Game G)
        {
            spitT = 0;
            if (count <= 0) return;
            var c = SellChute.Nearest(pos, -1);
            if (c)
            {
                Vector3 to = c.transform.position + Vector3.up * 1.2f;
                Arcs.Curve(top.position, to, new Color(.95f, .55f, .75f, .9f), .7f, .22f, 4 + (to - pos).magnitude * .08f);
                G.Sell(n, to);
                Fx.Sparkle(top.position, Color.white, 10, 2);
            }
            else
                Crate.Spawn(pos + Vector3.up, (int[])n.Clone());
            delivered += count;
            if (delivered >= 100) G.Achieve("t_tornado");
            count = 0;
            System.Array.Clear(n, 0, n.Length);
        }
    }
}
