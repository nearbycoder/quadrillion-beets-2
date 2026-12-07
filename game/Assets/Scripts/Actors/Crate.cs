using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.LowLevel;

namespace Beets
{
    /// <summary>A box of beets that can be carried, thrown into a chute or hauled by robots.
    /// Lane AB: crates pile up where no hauler works (hundreds in a long game), so a sleeping crate must cost next to
    /// nothing. They have no Update of their own (one loop checks each every half second, as before), and PhysIdle asks
    /// AnyAwake, which looks only at the crates something has stirred (spawned, thrown, put down, bumped, pushed, a
    /// neighbour taken away) plus a few of the rest each step, instead of asking PhysX about every crate every step.</summary>
    public class Crate : Interactable
    {
        public static readonly List<Crate> All = new List<Crate>();
        public int[] n;
        public int Count;
        /// <summary>The field this crate holds most of (haulers keep to their zone's crates by it; lane AB: worked out once).</summary>
        public int Main;
        public bool hauled, held;
        public Robot claimed;
        public Vector3 thrownFrom;
        public bool thrown;
        Rigidbody rb;
        Collider col;
        Vector3 safe, at;
        float t;
        int rescues;
        bool stirred, dead;
        static readonly List<Crate> awake = new List<Crate>();
        static int sweep;

        public static Crate Spawn(Vector3 p, int[] n)
        {
            var go = Refs.Make("Crate", p, Quaternion.Euler(0, Random.Range(0, 360), 0));
            var c = go.AddComponent<Crate>();
            c.n = n;
            c.Count = n.Sum();
            for (int i = 0; i < n.Length; i++)
                if (n[i] > n[c.Main]) c.Main = i;
            c.safe = p;
            var b = go.AddComponent<BoxCollider>();
            b.center = new Vector3(0, .34f, 0);
            b.size = new Vector3(.95f, .68f, .7f);
            c.col = b;
            c.rb = go.AddComponent<Rigidbody>();
            c.rb.mass = 12;
            c.rb.linearDamping = .1f;
            c.rb.angularDamping = 1.5f;
            c.rb.interpolation = RigidbodyInterpolation.Interpolate;
            c.rb.collisionDetectionMode = CollisionDetectionMode.Continuous;
            c.at = p;
            All.Add(c);
            c.Stir();
            return c;
        }
        public void Kill()
        {
            All.Remove(this);
            dead = true;
            StirNear(at);
            if (this) Destroy(gameObject);
        }
        void OnDestroy()
        {
            All.Remove(this);
            dead = true;
        }

        // ---- which crates may be moving -------------------------------------------------------------
        /// <summary>Something may have set this crate moving: PhysIdle looks at it until it is asleep again.</summary>
        public void Stir()
        {
            if (stirred || dead) return;
            stirred = true;
            awake.Add(this);
        }
        /// <summary>A crate went (sold, picked up, hauled off): the ones resting against it may fall.</summary>
        static void StirNear(Vector3 p)
        {
            for (int i = 0; i < All.Count; i++)
                if ((All[i].at - p).sqrMagnitude < 2.5f * 2.5f) All[i].Stir();
        }
        bool Moving => !dead && rb && !rb.isKinematic && !rb.IsSleeping();
        /// <summary>PhysIdle, once a fixed step: is any crate awake (non-kinematic and not asleep)?</summary>
        public static bool AnyAwake()
        {
            // a few of the others each step, in case something woke one without a word (a whole pile is covered in seconds)
            int n = All.Count;
            for (int k = 0; k < 16 && k < n; k++)
            {
                sweep = (sweep + 1) % n;
                var c = All[sweep];
                if (!c.stirred && c.Moving) c.Stir();
            }
            bool any = false;
            for (int i = awake.Count - 1; i >= 0; i--)
            {
                var c = awake[i];
                if (c && c.Moving)
                {
                    any = true;
                    continue;
                }
                if (c) c.stirred = false;
                awake[i] = awake[awake.Count - 1];
                awake.RemoveAt(awake.Count - 1);
            }
            return any;
        }
        public override string Prompt => hauled || held ? null : $"[E] Carry crate  ({Count} beets)";
        public override void Use() => G.Player.Grab(this);
        public void Hold(Transform cam)
        {
            held = true;
            claimed = null;
            rb.isKinematic = true;
            rb.interpolation = RigidbodyInterpolation.None; // lane P: interpolation would drag it a physics step behind the view
            col.enabled = false;
            StirNear(at);
            transform.SetParent(cam);
            transform.localPosition = new Vector3(0, -.92f, 1.15f);
            transform.localRotation = Quaternion.identity;
        }
        public void Release(Vector3 v)
        {
            transform.SetParent(null);
            transform.localScale = Vector3.one;
            held = hauled = false;
            col.enabled = true;
            rb.isKinematic = false;
            rb.interpolation = RigidbodyInterpolation.Interpolate;
            rb.linearVelocity = v;
            rb.angularVelocity = Random.insideUnitSphere * v.magnitude * .25f;
            thrownFrom = at = transform.position;
            thrown = v.magnitude > 5;
            Stir();
        }
        public void Haul(Transform t, int slot)
        {
            hauled = true;
            rb.isKinematic = true;
            rb.interpolation = RigidbodyInterpolation.None;
            col.enabled = false;
            StirNear(at);
            transform.SetParent(t);
            transform.localPosition = new Vector3(0, .34f + slot * .5f, -.62f);
            transform.localRotation = Quaternion.identity;
            transform.localScale = Vector3.one * .72f;
        }
        void OnCollisionEnter(Collision c)
        {
            Stir(); // hit by something moving (or hitting something): awake
            if (thrown && c.collider.GetComponentInParent<Target>() is Target t) t.Hit();
        }
        // ---- every crate, one loop (it was an Update each) -----------------------------------------------
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                if (loop.subSystemList[i].type != typeof(UnityEngine.PlayerLoop.Update)) continue;
                var subs = new List<PlayerLoopSystem>(loop.subSystemList[i].subSystemList);
                int k = subs.FindIndex(x => x.type == typeof(UnityEngine.PlayerLoop.Update.ScriptRunBehaviourUpdate));
                subs.Insert(k < 0 ? subs.Count : k + 1, new PlayerLoopSystem { type = typeof(Crate), updateDelegate = TickAll });
                loop.subSystemList[i].subSystemList = subs.ToArray();
            }
            PlayerLoop.SetPlayerLoop(loop);
        }
        static void TickAll()
        {
            if (All.Count == 0 || Game.I == null) return;
            long t0 = CpuProbe.Now;
            float dt = Time.deltaTime;
            for (int i = 0; i < All.Count; i++)
            {
                var c = All[i];
                if (!c.hauled && !c.held && (c.t -= dt) <= 0) c.Check();
            }
            CpuProbe.Add(CpuProbe.Crates, t0);
        }
        /// <summary>Twice a second: fallen out of the world goes back to the last safe spot; resting on open ground is safe.</summary>
        void Check()
        {
            t = .5f;
            Vector3 p = at = transform.position;
            float h = G.W.Height(p.x, p.z);
            if (p.y < h - 1.2f || p.y < .2f && p.y > -15 || p.y < -80)
            {
                // the round-7 story run: on Volt Island a crate holding the island's last 88 beets fell through and was
                // never saved (so the island could never be cleared). Setting transform.position on an interpolated body
                // is undone by the physics pose, so only the velocity reset took and it sank 3 m/s for ever: move the body
                // itself. A spot that keeps failing gives up on "safe": the nearest open chute catches the crate and sells it.
                Vector3 to = safe + Vector3.up;
                if (++rescues > 2 && SellChute.All.Count > 0)
                {
                    SellChute best = null;
                    float bd = float.MaxValue;
                    foreach (var c in SellChute.All)
                    {
                        if (!c.Open) continue;
                        float d = (c.transform.position - p).sqrMagnitude;
                        if (d < bd)
                        {
                            bd = d;
                            best = c;
                        }
                    }
                    if (best) to = best.transform.position + Vector3.up * 1.2f;
                }
                rb.position = to;
                transform.position = to;
                rb.linearVelocity = rb.angularVelocity = Vector3.zero;
                at = to;
                Stir();
            }
            else if (!G.W.Blocked(p.x, p.z) && rb.linearVelocity.sqrMagnitude < .1f)
            {
                safe = p;
                rescues = 0;
            }
        }
    }
}
