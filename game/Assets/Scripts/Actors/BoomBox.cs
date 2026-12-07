using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// The Boom Box, set down on the field. It pumps for a moment, then drops the bass: a ring of shockwave
    /// races outwards and throws every beet it crosses into the air. With Encore it drops a second, bigger one.
    /// </summary>
    public class BoomBox : MonoBehaviour
    {
        static readonly List<BoomBox> pool = new List<BoomBox>();
        readonly List<int> hit = new List<int>(4096);
        readonly List<float> dist = new List<float>(4096);
        Transform body;
        LineRenderer ring;
        Vector3 c;
        float t, R, power, ringR, ringMax, ringT, ringPow, nextDrop;
        int drops, done, count;

        public static void Drop(Vector3 at, float yaw, float r, float power, bool encore)
        {
            BoomBox b = null;
            foreach (var x in pool)
                if (!x.gameObject.activeSelf)
                {
                    b = x;
                    break;
                }
            if (!b)
            {
                b = new GameObject("BoomBox").AddComponent<BoomBox>();
                pool.Add(b);
                b.body = Refs.Make("BoomBox", Vector3.zero, default, b.transform).transform;
                if (!Refs.Has("BoomBox")) b.body.localScale = Vector3.one * .55f;
                b.ring = new GameObject("Ring").AddComponent<LineRenderer>();
                b.ring.transform.SetParent(b.transform, false);
                b.ring.sharedMaterial = Arcs.Glow;
                b.ring.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                b.ring.loop = true;
                b.ring.positionCount = 48;
            }
            b.c = at;
            b.transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            b.R = r;
            b.power = power;
            b.drops = encore ? 2 : 1;
            b.done = b.count = 0;
            b.t = 0;
            b.nextDrop = 1.05f;
            b.ringMax = 0;
            b.ring.enabled = false;
            b.gameObject.SetActive(true);
            Sfx.Play("land", .7f, at);
            Fx.Dust(at, 4, .6f);
        }

        void Update()
        {
            var G = Game.I;
            if (G.Paused) return;
            float dt = Mathf.Min(Time.deltaTime, .04f);
            t += dt;
            // drop in, then pump to a beat that speeds up into the drop
            float fall = Mathf.Clamp01(t / .2f);
            float beat = done < drops ? Mathf.Pow(Mathf.Abs(Mathf.Sin(t * t * 9)), 6) : 0;
            body.localPosition = Vector3.up * ((1 - fall * fall) * .9f);
            body.localScale = Vector3.one * (Refs.Has("BoomBox") ? 1 : .55f) *
                              (1 + beat * .14f + (done < drops ? Mathf.Clamp01((t - nextDrop + .25f) * 4) * .12f : 0));
            if (beat > .6f && Random.value < .3f) Fx.Sparkle(c + Vector3.up * .6f, new Color(1, .4f, .8f), 2, 1);
            if (done < drops && t >= nextDrop)
            {
                float k = done == 0 ? 1 : 1.4f;
                Bass(R * k, power * (done == 0 ? 1 : 1.3f));
                done++;
                nextDrop = t + 1.3f;
            }
            if (ringMax > 0) Wave(G, dt);
            if (done >= drops && ringMax <= 0 && t > nextDrop - .5f)
            {
                Fx.Dust(c + Vector3.up * .3f, 5, .7f);
                Fx.Sparkle(c + Vector3.up * .5f, new Color(1, .5f, .85f), 12, 1.5f);
                if (count >= 150) G.Achieve("t_bass");
                gameObject.SetActive(false);
            }
        }

        void Bass(float r, float p)
        {
            var G = Game.I;
            G.Beets.Query(c, r, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, hit);
            dist.Clear();
            foreach (int i in hit)
            {
                Vector3 d = G.Beets.Pos[i] - c;
                d.y = 0;
                dist.Add(d.magnitude);
            }
            ringMax = r;
            ringR = 0;
            ringT = 0;
            ringPow = p;
            ring.enabled = true;
            Sfx.Play("bassdrop", 1, c);
            Fx.Boom2(c + Vector3.up * .5f, 1.2f, new Color(1, .45f, .8f));
            Critters.Scare(c, 30);
            Fx.Dust(c, 10, 1.2f);
            var P = G.Player;
            float far = (P.transform.position - c).magnitude;
            P.Shake(Mathf.Clamp01(1.1f - far / (r * 2.5f)) * .7f);
            if (far < 2.8f) P.Knock((P.transform.position - c).normalized * 3 + Vector3.up * 6);
        }

        void Wave(Game G, float dt)
        {
            var B = G.Beets;
            float r0 = ringR;
            ringT += dt;
            ringR = ringMax * Mathf.Sqrt(Mathf.Clamp01(ringT / .6f));
            int fx = 0;
            for (int k = 0; k < hit.Count; k++)
            {
                float d = dist[k];
                if (d <= r0 || d > ringR) continue;
                int i = hit[k];
                if (B.State[i] == BeetState.Gone || B.IsHoming(i)) continue;
                Vector3 o = B.Pos[i] - c;
                o.y = 0;
                o = d > .01f ? o / d : Vector3.forward;
                float near = 1 - d / ringMax;
                var v = o * (1.5f + 2.5f * near) + Vector3.up * Random.Range(4f, 6.5f) * (.7f + .5f * near);
                if (B.State[i] == BeetState.Planted)
                {
                    if (B.Pull(i, ringPow * (.6f + .4f * near), v))
                    {
                        count++;
                        if (fx++ < 3) Fx.Dirt(B.Pos[i], 3);
                    }
                }
                else
                    B.Shove(i, v);
            }
            // the ring itself hugs the ground
            var W = G.W;
            float f = Mathf.Clamp01(ringT / .6f);
            for (int k = 0; k < 48; k++)
            {
                float a = k / 48f * Mathf.PI * 2;
                float x = c.x + Mathf.Cos(a) * ringR, z = c.z + Mathf.Sin(a) * ringR;
                ring.SetPosition(k, new Vector3(x, W.Height(x, z) + .55f, z)); // over the leaves
            }
            ring.widthMultiplier = Mathf.Lerp(1.3f, .25f, f);
            var col = Color.Lerp(new Color(1, .3f, .75f, .95f), new Color(.5f, .75f, 1, 0), f * f);
            ring.startColor = ring.endColor = col;
            if (Random.value < .8f)
            {
                float a = Random.value * Mathf.PI * 2;
                Vector3 q = c + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * ringR;
                q.y = W.Height(q.x, q.z);
                Fx.Dust(q, 1, .7f);
            }
            if (ringT >= .6f)
            {
                ringMax = 0;
                ring.enabled = false;
            }
        }
    }
}
