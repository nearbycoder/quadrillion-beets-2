using System.Collections;
using UnityEngine;

namespace Beets
{
    public class VoltCell : Pickup
    {
        protected override string Set => "voltcell";
        protected override string Title => "the Volt Cell";
        protected override void Awake()
        {
            base.Awake();
            spin = 150;
            glint = new Color(.45f, .85f, 1);
        }
        protected override void Got()
        {
            int n = Collect.Add("voltcell", id);
            Sfx.Play("voltcell");
            Sfx.Play("coin", .5f);
            Fx.Sparkle(transform.position, new Color(.4f, .85f, 1), 22, 1.6f);
            if (n == 10 || n == Collect.VoltCount)
                Hud.I.Big($"{n} Volt Cells!", n == 10 ? "The Professor on Turbine Ridge can build you something" : "Every Volt Cell on the island", "c_voltcell");
            else
                Hud.I.Toast($"Volt Cell  {n} / {Collect.VoltCount}");
            Collect.Achieve("voltcell1");
            if (n >= Collect.VoltCount) Collect.Achieve("voltcells");
        }
    }
}
