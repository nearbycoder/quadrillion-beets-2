using UnityEngine;

namespace Beets
{
    /// <summary>Windmill blades and other things that just turn. Anything turning about Z is driven by the wind: it
    /// picks up in the gusts and has the weight to take a while about it; a lamp (turning about Y) keeps time.</summary>
    public class Spinner : MonoBehaviour
    {
        public string part = "Blades";
        public Vector3 speed = new Vector3(0, 0, 22);
        Transform t;
        float rate = 1, seed;
        bool wind;
        void Awake()
        {
            t = Parts.Find(transform, part);
            wind = speed.y == 0;
            seed = (transform.position.x + transform.position.z) * .013f;
        }
        void Update()
        {
            if (!t) return;
            float dt = Time.deltaTime;
            if (wind)
            {
                // slow gusts that roll across the island (neighbours catch the same gust a moment apart)
                float g = Mathf.PerlinNoise(Time.time * .11f + seed, seed) * 1.1f + .45f;
                rate = Mathf.Lerp(rate, g * Weather.Wind, dt * .35f); // heavy blades: no sudden changes
            }
            t.Rotate(speed * (rate * dt), Space.Self);
        }
    }
}
