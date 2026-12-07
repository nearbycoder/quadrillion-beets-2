using System.Collections;
using UnityEngine;

namespace Beets
{
    /// <summary>One of the Mayor's thirty lost bobbleheads. Its head nods the whole time.</summary>
    public class Bobble : Pickup
    {
        Transform head;
        Quaternion h0;
        protected override string Set => "bobble";
        protected override string Title => Name;
        public string Name => Collect.Bobbles[Mathf.Clamp(id, 0, Collect.Bobbles.Length - 1)];
        protected override void Awake()
        {
            base.Awake();
            spin = 40;
            lift = .15f;
            head = Part("Head");
            if (head) h0 = head.localRotation;
        }
        protected override void Animate(float t)
        {
            base.Animate(t);
            Nod(head, h0, transform, t);
        }
        /// <summary>A bobblehead's head on its spring, or the whole figure rocking if it has no separate head.</summary>
        public static void Nod(Transform head, Quaternion h0, Transform body, float t, float amp = 1)
        {
            float a = Mathf.Sin(t * 7.3f) * 9 * amp, b = Mathf.Sin(t * 5.1f + 1) * 6 * amp;
            if (head)
                head.localRotation = h0 * Quaternion.Euler(a, 0, b);
            else
                body.rotation *= Quaternion.Euler(a * .35f, 0, b * .35f);
        }
        protected override void Got()
        {
            int n = Collect.Add("bobble", id);
            Collect.Found(transform.position, new Color(1, .85f, .4f), "bobble", Name,
                          n >= 30 ? "All 30 bobbleheads! Tell the Mayor" : $"Bobblehead {n} of 30  -  it is on the shelf at town hall", Collect.BobbleIcon(id));
            Collect.Achieve("bobble1");
            if (n >= 10) Collect.Achieve("bobble10");
            if (n >= 30) Collect.Achieve("bobbles");
            Story.Event("bobble");
            BobbleShelf.RefreshAll();
        }
    }
}
