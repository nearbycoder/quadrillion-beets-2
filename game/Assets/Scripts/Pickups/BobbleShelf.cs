using System.Collections;
using UnityEngine;

namespace Beets
{
    /// <summary>The copy of a found bobblehead on the town hall shelves. Give it a flick.</summary>
    public class BobbleShelf : Interactable
    {
        public int id;
        Transform head;
        Quaternion h0, r0;
        float poke;
        public override float Range => 2.6f;
        public override string Prompt => Collect.Has("bobble", id) ? Collect.Bobbles[Mathf.Clamp(id, 0, 29)] : null;
        void Awake()
        {
            head = Part("Head");
            if (head) h0 = head.localRotation;
            r0 = transform.rotation;
            enabled = false;
        }
        public override void Refresh() => gameObject.SetActive(Collect.Has("bobble", id));
        public override void Use()
        {
            poke = 1.6f;
            enabled = true;
            Sfx.Play("squeak", .7f, transform.position);
        }
        void Update()
        {
            if (poke <= 0)
            {
                enabled = false;
                return;
            }
            poke -= Time.deltaTime;
            transform.rotation = r0;
            Bobble.Nod(head, h0, transform, Time.time * 1.4f, poke * poke * .9f);
            if (poke <= 0)
            {
                transform.rotation = r0;
                if (head) head.localRotation = h0;
                enabled = false;
            }
        }
        public static void RefreshAll()
        {
            foreach (var s in FindObjectsByType<BobbleShelf>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                bool was = s.gameObject.activeSelf;
                s.Refresh();
                if (!was && s.gameObject.activeSelf) s.Use();
            }
        }
    }
}
