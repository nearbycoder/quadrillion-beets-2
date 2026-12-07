using UnityEngine;

namespace Beets
{
    /// <summary>Small helpers for procedural animation: springs for weight and follow-through, and easing curves.</summary>
    public static class Motion
    {
        /// <summary>A damped spring that pulls x towards a target; stable at any frame time (implicit step).
        /// freq is in Hz; damp 1 settles without overshoot, below 1 wobbles.</summary>
        public static float Spring(ref float x, ref float v, float target, float freq, float damp, float dt)
        {
            float w = freq * 6.2832f, f = 1 + 2 * dt * damp * w, oo = w * w, hoo = dt * oo, hhoo = dt * hoo, inv = 1 / (f + hhoo);
            float nx = (f * x + dt * v + hhoo * target) * inv;
            v = (v + hoo * (target - x)) * inv;
            return x = nx;
        }
        public static Vector3 Spring(ref Vector3 x, ref Vector3 v, Vector3 target, float freq, float damp, float dt)
        {
            Spring(ref x.x, ref v.x, target.x, freq, damp, dt);
            Spring(ref x.y, ref v.y, target.y, freq, damp, dt);
            Spring(ref x.z, ref v.z, target.z, freq, damp, dt);
            return x;
        }
        /// <summary>0 to 1, overshooting a little before it settles.</summary>
        public static float Back(float k, float s = 1.7f)
        {
            k = Mathf.Clamp01(k) - 1;
            return 1 + (s + 1) * k * k * k + s * k * k;
        }
        /// <summary>A swing that winds up, strikes at <paramref name="peak"/> (0..1 of the swing), then follows through
        /// past rest and settles. Returns roughly -.15 (wind-up) .. 1 (the hit) .. 0.</summary>
        public static float Strike(float s, float peak)
        {
            float a = peak * .35f;
            if (s < a) return -.15f * Mathf.Sin(s / a * Mathf.PI * .5f);
            if (s < peak)
            {
                float u = (s - a) / (peak - a);
                return Mathf.Lerp(-.15f, 1, u * u * (2 - u));
            }
            return 1 - Back((s - peak) / (1 - peak), 1.2f);
        }
        /// <summary>Volume-keeping squash: y scaled by s, x and z the other way.</summary>
        public static Vector3 Squash(float s) => new Vector3(1 / Mathf.Sqrt(s), s, 1 / Mathf.Sqrt(s));
        static readonly Vector3 none = Vector3.zero;
        /// <summary>Is a point close enough to the camera to be worth animating in detail?</summary>
        public static bool Near(Vector3 p, float d)
        {
            var c = Game.I && Game.I.Player ? Game.I.Player.cam.transform.position : none;
            return (p - c).sqrMagnitude < d * d;
        }
    }
}
