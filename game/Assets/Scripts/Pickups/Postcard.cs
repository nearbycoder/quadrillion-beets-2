using System.Collections;
using UnityEngine;

namespace Beets
{
    public class Postcard : Pickup
    {
        protected override string Set => "postcard";
        protected override string Title => "the postcard";
        protected override void Awake()
        {
            base.Awake();
            spin = 0;
            bob = .06f;
            glint = new Color(1, 1, .9f);
        }
        protected override void Animate(float t)
        {
            // flutters like it is caught on the breeze
            transform.position = p0 + Vector3.up * (lift + Mathf.Sin(t * 1.7f) * bob);
            transform.rotation = r0 * Quaternion.Euler(Mathf.Sin(t * 2.3f) * 12, t * 25, Mathf.Sin(t * 3.1f) * 8);
        }
        protected override void Got()
        {
            int n = Collect.Add("postcard", id);
            Sfx.Play("postcard");
            Fx.Sparkle(transform.position, new Color(1, .95f, .8f), 16);
            Collect.Achieve("postcard1");
            if (n >= Collect.Postcards.Length) Collect.Achieve("postcards");
            Story.Event("postcard");
        }
        protected override void AfterFly()
        {
            base.AfterFly();
            if (Menus.I) Menus.I.OpenPostcard(id, true);
        }
    }
}
