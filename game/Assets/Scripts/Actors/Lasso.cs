using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A thrown lasso. The loop sails out, settles round a row of beets (or round a Mandrake), the rope snaps tight
    /// and everything in the loop is yanked out towards the player. With Stampede the rope drags the player too.
    /// </summary>
    public class Lasso : MonoBehaviour
    {
        static readonly List<Lasso> pool = new List<Lasso>();
        readonly List<int> hit = new List<int>(128);
        LineRenderer rope, loop;
        Player P;
        Vector3 at, dir, from;
        float t, fly, row, power;
        int state; // 0 flying, 1 tight, 2 coiling back
        bool stampede;
        Mandrake mandrake;
        static readonly Color Hemp = new Color(.86f, .66f, .38f);
        static Material rope0;
        /// <summary>A plain, solid line: the particle material with a white texture.</summary>
        static Material Rope
        {
            get {
                if (!rope0)
                {
                    rope0 = new Material(Refs.Mat("FX_Disc")) { name = "FX_Rope" };
                    rope0.SetTexture("_MainTex", Texture2D.whiteTexture);
                    rope0.SetFloat("_Boost", 1);
                }
                return rope0;
            }
        }

        public static void Throw(Player p, Vector3 at, float row, float power, bool stampede)
        {
            Lasso l = null;
            foreach (var x in pool)
                if (!x.gameObject.activeSelf)
                {
                    l = x;
                    break;
                }
            if (!l)
            {
                l = new GameObject("Lasso").AddComponent<Lasso>();
                l.rope = Line(l.transform, 14, false);
                l.loop = Line(l.transform, 20, true);
                pool.Add(l);
            }
            l.P = p;
            l.dir = p.transform.forward;
            l.row = row;
            l.power = power;
            l.stampede = stampede;
            l.state = 0;
            l.t = 0;
            l.mandrake = null;
            // a Mandrake anywhere near the throw gets roped instead
            Vector3 me = p.transform.position;
            Vector3 seg = at - me;
            seg.y = 0;
            float best = 1e9f, len = seg.magnitude + 2;
            foreach (var m in Mandrake.All)
            {
                if (!m) continue;
                Vector3 d = m.transform.position - me;
                d.y = 0;
                float along = Vector3.Dot(d, seg.normalized);
                if (along < 0 || along > len) continue;
                float off = (d - seg.normalized * along).magnitude;
                if (off < 2.2f && along < best)
                {
                    best = along;
                    l.mandrake = m;
                }
            }
            l.at = l.mandrake ? l.mandrake.transform.position : at;
            l.fly = .18f + (l.at - me).magnitude / 34;
            l.gameObject.SetActive(true);
        }
        static LineRenderer Line(Transform t, int n, bool closed)
        {
            var l = new GameObject("Rope").AddComponent<LineRenderer>();
            l.transform.SetParent(t, false);
            l.sharedMaterial = Rope;
            l.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            l.positionCount = n;
            l.loop = closed;
            l.widthMultiplier = .045f;
            l.textureMode = LineTextureMode.Stretch;
            l.startColor = l.endColor = Hemp;
            return l;
        }
        Vector3 Hand => P.cam.transform.position + P.cam.transform.right * .28f - P.cam.transform.up * .22f + P.cam.transform.forward * .5f;

        void Update()
        {
            var G = Game.I;
            if (G.Paused) return;
            float dt = Mathf.Min(Time.deltaTime, .04f);
            t += dt;
            from = Hand;
            if (mandrake) at = mandrake.transform.position;
            Vector3 c = at, end = at;
            float spin = 0, size = 1;
            if (state == 0)
            {
                float k = Mathf.Clamp01(t / fly);
                end = Vector3.Lerp(from, at + Vector3.up * .3f, k) + Vector3.up * (Mathf.Sin(k * Mathf.PI) * (1 + fly * 4));
                c = end;
                spin = t * 900;
                size = .55f + .45f * k;
                if (k >= 1)
                {
                    state = 1;
                    t = 0;
                    Yank(G);
                }
            }
            else if (state == 1)
            {
                c = end = at + Vector3.up * .25f;
                if (t > .22f)
                {
                    state = 2;
                    t = 0;
                }
            }
            else
            {
                float k = Mathf.Clamp01(t / .3f);
                c = end = Vector3.Lerp(at + Vector3.up * .25f, from, k * k);
                size = 1 - k;
                if (k >= 1)
                {
                    gameObject.SetActive(false);
                    return;
                }
            }
            // rope: sags while flying, snaps straight when tight
            float sag = state == 0 ? .6f : state == 1 ? -.15f * Mathf.Sin(t * 60) * (1 - t / .22f) : .2f;
            for (int i = 0; i < 14; i++)
            {
                float u = i / 13f;
                rope.SetPosition(i, Vector3.Lerp(from, end, u) - Vector3.up * (sag * 4 * u * (1 - u)));
            }
            // the loop: a spinning ring in the air, then stretched round the row on the ground
            bool onRow = state > 0 && !mandrake;
            Vector3 f = dir, r = new Vector3(dir.z, 0, -dir.x);
            float a0 = onRow ? row * .5f * size : .8f * size, b0 = onRow ? .7f * size : .8f * size;
            Vector3 mid = onRow ? at + f * (row * .5f - .3f) + Vector3.up * .2f : c;
            var W = G.W;
            for (int i = 0; i < 20; i++)
            {
                float a = i / 20f * Mathf.PI * 2 + spin * Mathf.Deg2Rad;
                Vector3 q = mid + f * (Mathf.Cos(a) * a0) + r * (Mathf.Sin(a) * b0);
                if (onRow) q.y = W.Height(q.x, q.z) + .2f;
                else if (mandrake && state > 0) q.y = at.y + .6f;
                loop.SetPosition(i, q);
            }
        }

        void Yank(Game G)
        {
            Sfx.Play("lasso_yank", .9f, at);
            P.Shake(.18f);
            if (mandrake)
            {
                Fx.Sparkle(mandrake.transform.position + Vector3.up, new Color(1, .5f, .9f), 20, 2);
                Fx.Dust(mandrake.transform.position, 4);
                mandrake.Use();
                G.Achieve("t_lasso");
                mandrake = null;
                return;
            }
            var B = G.Beets;
            Vector3 me = P.transform.position, f = dir, rt = new Vector3(dir.z, 0, -dir.x);
            Vector3 mid = at + f * (row * .5f - .3f);
            B.Query(mid, row * .5f + 1, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, hit, 400);
            int n = 0;
            foreach (int i in hit)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - mid;
                if (Mathf.Abs(Vector3.Dot(d, f)) > row * .5f + .2f || Mathf.Abs(Vector3.Dot(d, rt)) > .8f) continue;
                Vector3 to = me - B.Pos[i];
                to.y = 0;
                float dist = to.magnitude;
                var v = to / Mathf.Max(dist, .1f) * Mathf.Min(7, 2 + dist * .45f) + Vector3.up * Random.Range(4.5f, 6.5f);
                if (B.State[i] == BeetState.Planted)
                {
                    if (B.Pull(i, power, v))
                    {
                        n++;
                        if (n < 6) Fx.Dirt(B.Pos[i], 5);
                    }
                }
                else
                    B.Shove(i, v);
            }
            Fx.Dust(mid, 4, .8f);
            if (stampede)
            {
                Vector3 go = at + f * row - me;
                go.y = 0;
                P.Knock(go.normalized * Mathf.Min(16, 6 + go.magnitude) + Vector3.up * 3.5f);
            }
        }
    }
}
