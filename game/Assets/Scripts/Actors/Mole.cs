using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>A robot mole from the Mole Bot. Pops out, dives, burrows a wiggly tunnel that throws up every beet it
    /// passes, then surfaces for a look round and goes home. Moles are pooled.</summary>
    public class Mole : MonoBehaviour
    {
        static readonly List<Mole> pool = new List<Mole>();
        readonly List<int> hit = new List<int>(64);
        Vector3 pos, dir;
        float left, width, speed, power, t, seed, stepD, fxT, digD;
        int state, count; // 0 pop out, 1 burrow, 2 surface
        Transform body;
        Vector3 size = Vector3.one;
        public static int Total; // beets the last finished tunnel popped

        public static void Release(Vector3 at, Vector3 dir, float len, float width, float speed, float power)
        {
            Mole m = null;
            foreach (var x in pool)
                if (!x.gameObject.activeSelf)
                {
                    m = x;
                    break;
                }
            if (!m)
            {
                m = new GameObject("Mole").AddComponent<Mole>();
                m.body = Refs.Make("Mole", Vector3.zero, default, m.transform).transform;
                if (!Refs.Has("Mole")) m.body.localScale = Vector3.one * .45f;
                m.size = m.body.localScale;
                pool.Add(m);
            }
            dir.y = 0;
            m.dir = dir.normalized;
            m.pos = at;
            m.left = len;
            m.width = width;
            m.speed = speed;
            m.power = power;
            m.t = 0;
            m.state = 0;
            m.count = 0;
            m.stepD = m.digD = 0;
            m.seed = Random.value * 100;
            m.gameObject.SetActive(true);
            m.Place(-.6f, 0);
            Fx.Dirt(at, 12);
            Fx.Dust(at, 3);
            Sfx.Play("mole", .8f, at);
        }

        void Place(float up, float tilt)
        {
            var W = Game.I.W;
            pos.y = W.Height(pos.x, pos.z);
            transform.SetPositionAndRotation(pos + Vector3.up * up, Quaternion.LookRotation(dir) * Quaternion.Euler(tilt, 0, 0));
        }

        void Update()
        {
            var G = Game.I;
            if (G.Paused) return;
            float dt = Mathf.Min(Time.deltaTime, .04f);
            t += dt;
            if (state == 0) // pop up with a hop, then dive nose first
            {
                float k = t / .45f;
                Place(Mathf.Sin(Mathf.Min(k, 1) * Mathf.PI) * .55f - .1f - Mathf.Max(0, k - .7f) * .9f, -30 + 80 * k);
                body.localScale = Vector3.Scale(size, Motion.Squash(1 + Mathf.Sin(Mathf.Min(k, 1) * Mathf.PI) * .3f)); // springs out long
                if (k >= 1)
                {
                    state = 1;
                    t = 0;
                    Fx.Dirt(pos, 8);
                }
                return;
            }
            if (state == 2) // surface, look both ways, dive
            {
                float k = t / 1.1f;
                float up = k < .25f ? Mathf.Lerp(-.5f, .05f, k / .25f) : k < .8f ? .05f : Mathf.Lerp(.05f, -.7f, (k - .8f) / .2f);
                Place(up, 0);
                transform.rotation = Quaternion.LookRotation(dir) * Quaternion.Euler(0, Mathf.Sin(k * 14) * 40 * (k < .8f ? 1 : 0), 0);
                // pops up squashed, sniffs (a little stretch with each look), then dives long
                float s = k < .25f ? .75f + k : k < .8f ? 1 + Mathf.Abs(Mathf.Sin(k * 14)) * .06f : 1.25f;
                body.localScale = Vector3.Scale(size, Motion.Squash(s));
                if (k >= 1)
                {
                    Fx.Dirt(pos, 6);
                    Total = count;
                    if (count >= 80) G.Achieve("t_mole");
                    gameObject.SetActive(false);
                }
                return;
            }
            // burrow: steer with a wiggle and turn away from walls and water
            var W = G.W;
            Vector3 head = Quaternion.Euler(0, Mathf.Sin(t * 3.1f + seed) * 34 + (Mathf.PerlinNoise(seed, t * .7f) - .5f) * 40, 0) * dir;
            float step = speed * dt;
            Vector3 next = pos + head * step;
            if (Bad(W, next))
            {
                bool ok = false;
                for (int a = 40; a <= 160 && !ok; a += 40)
                    for (int s = -1; s <= 1 && !ok; s += 2)
                    {
                        var d2 = Quaternion.Euler(0, a * s, 0) * dir;
                        if (!Bad(W, pos + d2 * 1.2f))
                        {
                            dir = d2;
                            ok = true;
                        }
                    }
                if (!ok)
                {
                    Surface();
                    return;
                }
                head = dir;
                next = pos + head * step;
            }
            pos = next;
            left -= step;
            stepD += step;
            digD += step;
            Place(-.32f + Mathf.Abs(Mathf.Sin(t * 22)) * .05f, Mathf.Sin(t * 22) * 6);
            transform.rotation = Quaternion.LookRotation(head) * Quaternion.Euler(Mathf.Sin(t * 22) * 6, 0, Mathf.Sin(t * 17) * 8);
            if (stepD > .45f)
            {
                stepD = 0;
                Pop(G.Beets);
            }
            if (digD > 1.2f)
            {
                digD = 0;
                ToolBelt.DugHere(pos, width * .5f);
            }
            if ((fxT -= dt) < 0)
            {
                fxT = .05f;
                Fx.Dirt(pos + head * .3f, 2);
                if (Random.value < .3f) Fx.Dust(pos, 1, .4f);
            }
            if (left <= 0) Surface();
        }
        static bool Bad(WorldData W, Vector3 p) => W.Blocked(p.x, p.z) || W.Height(p.x, p.z) < -.2f && W.Height(p.x, p.z) > -15;
        void Surface()
        {
            Pop(Game.I.Beets);
            state = 2;
            t = 0;
            Fx.Dirt(pos, 12);
            Sfx.Play("mole", .6f, pos);
        }
        void Pop(BeetWorld B)
        {
            B.Query(pos, width * .5f + .2f, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, hit, 64);
            int fx = 0;
            foreach (int i in hit)
            {
                if (B.IsHoming(i)) continue;
                if (B.State[i] == BeetState.Planted)
                {
                    if (B.Pull(i, power, Vector3.up * Random.Range(3.2f, 4.8f) + Random.insideUnitSphere * .8f))
                    {
                        count++;
                        if (fx++ < 3) Fx.Dirt(B.Pos[i], 4);
                    }
                }
                else
                    B.Shove(i, Vector3.up * 3 + Random.insideUnitSphere);
            }
            if (fx > 0) Sfx.Play("pop", .5f, pos);
        }
    }
}
