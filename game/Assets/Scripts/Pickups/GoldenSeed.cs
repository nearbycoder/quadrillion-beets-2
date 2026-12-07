using System.Collections;
using UnityEngine;

namespace Beets
{
    public class GoldenSeed : Pickup
    {
        protected override string Set => "seed";
        protected override string Title => "the golden seed";
        protected override void Awake()
        {
            base.Awake();
            spin = 120;
            glint = new Color(1, .82f, .2f);
        }
        protected override void Got()
        {
            int n = Collect.Add("seed", id);
            Collect.Found(transform.position, new Color(1, .8f, .2f), "seed", "Golden seed",
                          $"{n} of 20 found  -  plant it in a seed bed in the Allotments", "c_seed");
        }
    }
}
