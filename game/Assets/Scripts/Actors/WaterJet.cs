using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>The Water Cannon's stream: a wobbling arc of water from the nozzle to where it lands.</summary>
    public class WaterJet : MonoBehaviour
    {
        LineRenderer core, spray;
        const int N = 16;
        float t;
        public static WaterJet Make()
        {
            var j = new GameObject("WaterJet").AddComponent<WaterJet>();
            j.core = Line(j.transform, new Color(.6f, .86f, 1, .85f));
            j.spray = Line(j.transform, new Color(.4f, .7f, 1, .3f));
            j.core.widthCurve = AnimationCurve.Linear(0, .3f, 1, 1); // thin at the nozzle, fanning out
            j.gameObject.SetActive(false);
            return j;
        }
        static LineRenderer Line(Transform p, Color c)
        {
            var l = new GameObject("Jet").AddComponent<LineRenderer>();
            l.transform.SetParent(p, false);
            l.sharedMaterial = Arcs.Glow;
            l.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            l.positionCount = N;
            l.startColor = l.endColor = c;
            l.numCapVertices = 3;
            return l;
        }
        /// <summary>Draw this frame's stream. Call every frame while firing.</summary>
        public void Draw(Vector3 a, Vector3 b, float power)
        {
            if (!gameObject.activeSelf) gameObject.SetActive(true);
            t += Time.deltaTime;
            float len = (b - a).magnitude, lift = len * .06f;
            for (int i = 0; i < N; i++)
            {
                float u = i / (N - 1f);
                Vector3 q = Vector3.Lerp(a, b, u) + Vector3.up * (lift * 4 * u * (1 - u));
                float w = Mathf.Sin(t * 40 + u * 18) * .03f * u;
                core.SetPosition(i, q + new Vector3(w, w * .5f, -w));
                spray.SetPosition(i, q + new Vector3(-w, w, w) * 2.5f);
            }
            core.widthMultiplier = .09f + power * .05f;
            spray.widthMultiplier = .13f + .04f * Mathf.Sin(t * 31) + power * .06f;
        }
        public void Off()
        {
            if (gameObject.activeSelf) gameObject.SetActive(false);
        }
    }

    /// <summary>The Flood ability's puddle: it keeps bubbling planted beets up out of the mud for a while.</summary>
    public class Puddle : MonoBehaviour
    {
        static readonly List<Puddle> pool = new List<Puddle>();
        readonly List<int> hit = new List<int>(64);
        Vector3 c;
        float r, power, life, fxT;

        public static void Make(Vector3 at, float r, float power)
        {
            Puddle p = null, oldest = null;
            foreach (var x in pool)
            {
                if (!x.gameObject.activeSelf)
                {
                    p = x;
                    break;
                }
                if (!oldest || x.life < oldest.life) oldest = x;
            }
            if (!p && pool.Count >= 6) p = oldest;
            if (!p)
            {
                p = new GameObject("Puddle").AddComponent<Puddle>();
                pool.Add(p);
            }
            // two puddles in the same place just make one longer puddle
            foreach (var x in pool)
                if (x != p && x.gameObject.activeSelf && (x.c - at).sqrMagnitude < r * r)
                {
                    x.life = 7;
                    return;
                }
            p.c = at;
            p.r = r;
            p.power = power;
            p.life = 7;
            p.gameObject.SetActive(true);
        }
        void Update()
        {
            var G = Game.I;
            if (G.Paused) return;
            float dt = Mathf.Min(Time.deltaTime, .04f);
            if ((life -= dt) <= 0)
            {
                gameObject.SetActive(false);
                return;
            }
            if ((fxT -= dt) > 0) return;
            fxT = .12f;
            var B = G.Beets;
            Vector2 o = Random.insideUnitCircle * r;
            Vector3 q = c + new Vector3(o.x, 0, o.y);
            q.y = G.W.Height(q.x, q.z) + .05f;
            Fx.Drip(q, new Color(.5f, .8f, 1));
            if (Random.value < .5f) Fx.Splash(q, new Color(.55f, .45f, .35f));
            B.Query(c, r, BeetWorld.OnlyPlanted, hit, 24);
            foreach (int i in hit)
                if (B.Pull(i, power * .12f, Vector3.up * Random.Range(3.5f, 5) + Random.insideUnitSphere * .6f)) Fx.Splash(B.Pos[i]);
        }
    }
}
