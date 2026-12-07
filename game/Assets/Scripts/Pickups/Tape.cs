using System.Collections;
using UnityEngine;

namespace Beets
{
    public class Tape : Pickup
    {
        protected override string Set => "tape";
        protected override string Title => "the cassette";
        protected override void Awake()
        {
            base.Awake();
            glint = new Color(.7f, .9f, 1);
        }
        protected override void Got()
        {
            int n = Collect.Add("tape", id);
            Collect.Found(transform.position, new Color(.6f, .85f, 1), "tape", "Cassette: " + Collect.Tapes[Mathf.Clamp(id, 0, 13)],
                          $"Tape {n} of 14  -  play it on the jukebox in the Shed", "c_tape");
            Collect.Achieve("tape1");
            if (n >= Collect.Tapes.Length) Collect.Achieve("tapes");
        }
    }
}
