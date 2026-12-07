using UnityEngine;

namespace Beets
{
    /// <summary>A Borscht Canyon geyser. It hisses, then blows a column of hot beet juice every few seconds, and
    /// anyone standing on it goes up with it.</summary>
    public class Geyser : MonoBehaviour
    {
        public float every = 5.5f, lift = 24, radius = 1.9f;
        static readonly Color juice = new Color(.86f, .2f, .35f);
        float t;
        void Start() => t = (transform.position.x * 7.3f + transform.position.z * 3.1f) % every; // out of step with its neighbours
        void Update()
        {
            var G = Game.I;
            if (G == null || G.Paused) return;
            t += Time.deltaTime;
            Vector3 p = transform.position;
            float phase = t % every;
            if (phase > every - 1.2f && Random.value < .3f) Fx.Dust(p + Vector3.up * .3f, 1, .3f); // the warning hiss
            if (phase < Time.deltaTime && t > Time.deltaTime)
            {
                Sfx.Play("launch", .8f, p, .7f);
                Fx.Splash(p + Vector3.up * .5f, juice);
            }
            if (phase > 1.4f) return;
            if (Random.value < .6f) Fx.Splash(p + Vector3.up * Random.Range(.5f, 7f), juice);
            var P = G.Player;
            Vector3 d = P.transform.position - p;
            if (new Vector2(d.x, d.z).magnitude < radius && d.y > -1 && d.y < 4 && P.Vy < lift * .5f)
            {
                P.Knock(new Vector3(d.x, lift, d.z));
                P.Shake(.2f);
                G.Achieve("geyser");
            }
        }
    }
}
