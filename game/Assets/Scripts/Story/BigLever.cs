using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>The big lever at the Beetaloo's door. Four lit pylons and a cleared island, and it starts the ending.</summary>
    public class BigLever : Interactable
    {
        Transform handle;
        float pose;
        void Awake() => handle = Part("Handle") ?? Part("Lever") ?? Part("Arm");
        public override float Range => 3.8f;
        int Pylons => Story.Numbered("pylon");
        public bool Ready => Pylons >= 4 && Story.ZoneDone(9) && !G.Finished;
        public override string Prompt => G.Finished ? null
                                         : Ready    ? "[E] Pull the big lever"
                                         : Pylons < 4 ? $"The lever is dead.  Volt Pylons lit   {Pylons} / 4"
                                                      : "Clear every field on Volt Island, then pull";
        public override void Use()
        {
            if (!Ready)
            {
                Sfx.Play("deny");
                StartCoroutine(Jiggle());
                return;
            }
            Scenes.Ending(this);
        }
        public override void Refresh() => Pose(G.Finished ? 1 : 0);
        public void Pose(float k)
        {
            pose = k;
            if (handle) handle.localRotation = Quaternion.Euler(Mathf.Lerp(-38, 38, k), 0, 0);
        }
        IEnumerator Jiggle()
        {
            for (float t = 0; t < .35f; t += Time.deltaTime)
            {
                if (handle) handle.localRotation = Quaternion.Euler(-38 + Mathf.Sin(t * 50) * 4 * (1 - t / .35f), 0, 0);
                yield return null;
            }
            Pose(pose);
        }
        public IEnumerator Pull()
        {
            Sfx.Play("lever", 1, transform.position);
            yield return Cine.Over(.5f, k => Pose(Cine.Bounce(k)));
            Sfx.Play("unlock", 1, transform.position);
            Fx.Sparkle(transform.position + Vector3.up * 1.2f, new Color(1, .85f, .4f), 30, 2.4f);
            Fx.Burst(transform.position + Vector3.up * 1.2f, new Color(1, .85f, .4f), 1.3f);
        }
    }
}
