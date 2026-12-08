using System.Collections;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Something small that floats, turns and glints until you walk into it or press E, then hops into your pocket.
    /// Each set says what finding it does in Got().
    /// </summary>
    public abstract class Pickup : Interactable
    {
        public int id;
        protected Vector3 p0;
        protected Quaternion r0;
        protected float phase, spin = 70, bob = .1f, lift = .25f;
        protected Color glint = new Color(1, .9f, .45f);
        protected bool flying;
        float glintT;
        protected abstract string Set { get; }
        protected abstract string Title { get; }
        public virtual bool Taken => Collect.Has(Set, id);
        public override string Prompt => Taken || flying ? null : "[E] Pick up " + Title;
        protected virtual void Awake()
        {
            p0 = transform.position;
            r0 = transform.rotation;
            phase = p0.x * .37f + p0.z * .61f;
        }
        public override void Refresh()
        {
            StopAllCoroutines();
            flying = false;
            transform.SetPositionAndRotation(p0, r0);
            transform.localScale = Vector3.one * Scale0;
            gameObject.SetActive(!Taken);
        }
        float scale0 = -1;
        protected float Scale0 => scale0 < 0 ? scale0 = transform.localScale.x : scale0;
        public override void Use() => Grab();
        protected virtual float Reach => 1.35f;
        public void Grab()
        {
            if (flying || Taken || G == null) return;
            flying = true;
            Got();
            G.Dirty();
            StartCoroutine(Fly());
        }
        /// <summary>Records the find and tells the player. The flag is set before the little flight so it cannot be taken twice.</summary>
        protected abstract void Got();
        /// <summary>Up, a spin, then into the camera.</summary>
        IEnumerator Fly()
        {
            _ = Scale0;
            Vector3 a = transform.position;
            for (float t = 0; t < 1; t += Time.deltaTime / .55f)
            {
                var cam = G.Player.cam.transform;
                Vector3 b = cam.position + cam.forward * .6f - cam.up * .25f, up = a + Vector3.up * .9f;
                float k = t < .45f ? Cine.Bounce(t / .45f) : 1;
                Vector3 p = t < .45f ? Vector3.Lerp(a, up, k) : Vector3.Lerp(up, b, (t - .45f) / .55f * ((t - .45f) / .55f));
                transform.position = p;
                transform.Rotate(0, Time.deltaTime * 900, 0, Space.World);
                transform.localScale = Vector3.one * Scale0 * (t < .45f ? 1 + .35f * Mathf.Sin(t / .45f * Mathf.PI) : Mathf.Lerp(1, .15f, (t - .45f) / .55f));
                yield return null;
            }
            AfterFly();
        }
        protected virtual void AfterFly() => gameObject.SetActive(false);

        static int playerFrame = -1;
        static Vector3 playerPos;
        protected static Vector3 PlayerPos(Game g)
        {
            if (playerFrame != Time.frameCount)
            {
                playerFrame = Time.frameCount;
                playerPos = g.Player.transform.position;
            }
            return playerPos;
        }
        protected virtual void Update()
        {
            if (G == null || G.InMenu || flying) return;
            Vector3 me = PlayerPos(G), d = me - p0;
            float far = d.sqrMagnitude;
            if (far > 3600) return; // nobody is looking from 60 m
            Animate(Time.time + phase);
            if (far < 625 && (glintT -= Time.deltaTime) < 0)
            {
                glintT = Random.Range(.5f, 1.4f);
                Fx.Sparkle(transform.position + Vector3.up * .3f, glint, 2, .4f);
            }
            float s = Pickups.Size, r = Reach * s;
            if (G.Paused || G.Player.Frozen || Cine.Playing || Taken) return;
            if (d.y > -.6f && d.y < 2.2f * s && new Vector2(d.x, d.z).sqrMagnitude < r * r) Grab();
        }
        protected virtual void Animate(float t)
        {
            transform.position = p0 + Vector3.up * (lift + Mathf.Sin(t * 2.1f) * bob);
            transform.rotation = Quaternion.Euler(0, t * spin, 0) * r0;
        }
    }
}
