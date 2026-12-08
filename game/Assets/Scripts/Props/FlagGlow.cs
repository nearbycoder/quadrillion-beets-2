using UnityEngine;

namespace Beets
{
    /// <summary>Keeps a model's glowing parts (they use the Emit material, which glows by default) dark until a story
    /// flag is set, or until night falls, then fades them up and lets them pulse.</summary>
    public class FlagGlow : MonoBehaviour
    {
        public string part = "Glow", flag;
        public bool night, flicker;
        public Color dark = new Color(.14f, .13f, .17f);
        public float power = 1.8f;
        Renderer[] rs;
        MaterialPropertyBlock mpb;
        float lit = -1, xPos, lastK = -1;
        static readonly int TintId = Shader.PropertyToID("_Tint"), EmitId = Shader.PropertyToID("_Emit");
        /// <summary>The Storm Drain in the town square, for the tip about it.</summary>
        public static Transform Drain;
        void Awake()
        {
            if (flicker) Drain = transform;
            xPos = transform.position.x;
            var t = Parts.Find(transform, part);
            rs = t ? t.GetComponentsInChildren<Renderer>() : new Renderer[0];
            mpb = new MaterialPropertyBlock();
        }
        bool On => Game.I != null && ((!string.IsNullOrEmpty(flag) && Game.I.Flags.Contains(flag)) || (night && DayNight.LooksNight));
        void Update()
        {
            if (rs.Length == 0) return;
            float want = On ? 1 : 0;
            if (lit < 0) lit = want;
            lit = Mathf.MoveTowards(lit, want, Time.deltaTime * .6f);
            float k = lit * (1 + .12f * Mathf.Sin(Time.time * 2.3f + xPos));
            if (flicker && lit < .5f && Random.value < .015f) k = .9f; // the dead Storm Drain still crackles now and then
            if (Mathf.Abs(k - lastK) < 1e-4f) return;
            lastK = k;
            foreach (var r in rs)
            {
                r.GetPropertyBlock(mpb);
                mpb.SetColor(TintId, Color.Lerp(dark, Color.white, Mathf.Clamp01(k)));
                mpb.SetFloat(EmitId, k * power);
                r.SetPropertyBlock(mpb);
            }
        }
    }
}
