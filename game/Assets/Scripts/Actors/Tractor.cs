using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// The rideable tractor. E (or the Tractor tool) gets on, the move stick drives (forward/back is the throttle,
    /// left/right steers and turns your view with it), E gets off. The header at the front rips up a wide strip of
    /// beets and throws them over the cab; with Combine they go straight into the bag. There is only ever one, and
    /// the Tractor tool calls it over when it's far away.
    /// </summary>
    public class Tractor : Interactable
    {
        public static Tractor I;
        public static bool Riding => I && I.riding;
        readonly List<int> hit = new List<int>(256);
        bool riding;
        float yaw, speed, roll, bumpT, fxT, hopT;
        Vector3 up = Vector3.up;
        System.Func<Vector3> seat;
        readonly List<Transform> wheels = new List<Transform>();
        Transform body;
        static int harvested;

        /// <summary>Bring the tractor to the player, or get on if it's already here.</summary>
        public static void Summon(Player p, bool mount)
        {
            var G = Game.I;
            if (!I)
            {
                var go = new GameObject("Tractor");
                I = go.AddComponent<Tractor>();
                I.uid = "tractor";
                I.body = Refs.Make("Tractor", Vector3.zero, default, go.transform).transform;
                if (!Refs.Has("Tractor")) I.body.localScale = new Vector3(1.8f, 1.4f, 2.6f);
                foreach (var t in I.body.GetComponentsInChildren<Transform>())
                    if (t.name.StartsWith("Wheel")) I.wheels.Add(t);
                var box = go.AddComponent<BoxCollider>();
                box.isTrigger = true; // something to look at for the prompt, never something to bump into
                box.center = new Vector3(0, 1.1f, 0);
                box.size = new Vector3(2, 2.2f, 3);
                I.seat = I.Seat;
                I.Spot(p, true);
                Sfx.Play("tractor_start", .9f, I.transform.position);
                return;
            }
            if (I.riding) return;
            if ((I.transform.position - p.transform.position).sqrMagnitude > 64)
            {
                Fx.Dust(I.transform.position, 6, 1.2f);
                I.Spot(p, false);
                Sfx.Play("tractor_start", .9f, I.transform.position);
            }
            else if (mount)
                I.Use();
        }
        /// <summary>Park next to the player on open ground, facing the way they look.</summary>
        void Spot(Player p, bool first)
        {
            var W = G.W;
            Vector3 me = p.transform.position, f = p.transform.forward, r = p.transform.right;
            Vector3 best = me + r * 3.2f;
            for (int ring = 0; ring < 4; ring++)
            {
                bool found = false;
                for (int k = 0; k < 8 && !found; k++)
                {
                    Vector3 q = me + Quaternion.Euler(0, 90 + k * 45, 0) * f * (3.2f + ring * 2);
                    if (Open(W, q, 1.4f))
                    {
                        best = q;
                        found = true;
                    }
                }
                if (found) break;
            }
            yaw = p.Yaw;
            speed = 0;
            best.y = W.Height(best.x, best.z);
            transform.SetPositionAndRotation(best, Quaternion.Euler(0, yaw, 0));
            Fx.Dust(best, 10, 1.4f);
            Fx.Sparkle(best + Vector3.up, new Color(1, .85f, .4f), 14, 2);
        }
        static bool Open(WorldData W, Vector3 q, float r)
        {
            for (int k = 0; k < 5; k++)
            {
                Vector3 s = q + (k == 0 ? Vector3.zero : Quaternion.Euler(0, k * 90, 0) * Vector3.forward * r);
                float h = W.Height(s.x, s.z);
                if (W.Blocked(s.x, s.z) || h < 0 && h > -15) return false;
            }
            return true;
        }
        Vector3 Seat() => transform.position + transform.up * 1.55f - transform.forward * .45f; // eye above the leaves, looking down on the header

        public override float Range => 4.2f;
        public override string Prompt => riding ? null : "[E] Drive the tractor";
        public override void Use()
        {
            if (riding) return;
            var P = G.Player;
            P.DropAll();
            riding = true;
            P.Ride = seat;
            P.RidePrompt = "[E] Get off";
            P.Turn(Mathf.DeltaAngle(P.Yaw, yaw));
            hopT = .4f;
            Sfx.Play("tractor_start", 1);
            Fx.Dust(transform.position, 6, 1);
        }
        public void GetOff()
        {
            if (!riding) return;
            riding = false;
            var P = G.Player;
            if (P.Ride == seat) P.Ride = null;
            P.RidePrompt = null;
            var W = G.W;
            Vector3 side = -transform.right * 2.1f, q = transform.position + side;
            if (!Open(W, q, .5f)) q = transform.position - side;
            if (!Open(W, q, .5f)) q = transform.position - transform.forward * 2.6f;
            q.y = W.Height(q.x, q.z);
            P.Place(q, P.Yaw);
            speed = 0;
            Sfx.Play("land", .5f);
        }
        public override void Refresh()
        {
            GetOff();
            if (!G.Tools.Contains("Tractor"))
            {
                I = null;
                Destroy(gameObject);
            }
        }
        void OnDestroy()
        {
            if (I == this) I = null;
        }

        float lastSpeed;
        Vector2 sway, swayV;
        void Update()
        {
            if (G == null || G.Paused) return;
            var P = G.Player;
            if (riding && (P.Ride != seat || G.InMenu))
            {
                // something else took the player (a cutscene, the lift, a load)
                riding = false;
                P.RidePrompt = null;
            }
            float dt = Mathf.Min(Time.deltaTime, .05f);
            var W = G.W;
            float top = G.Stat("trspeed") * G.Bonus("speed");
            Vector2 m = riding && !P.Frozen ? In.Move : Vector2.zero;
            float want = m.y >= 0 ? m.y * top : m.y * top * .45f;
            speed = Mathf.MoveTowards(speed, want, dt * (Mathf.Abs(want) > Mathf.Abs(speed) ? 7 : 5));
            float turn = m.x * 78 * Mathf.Clamp(Mathf.Abs(speed) / 3, .45f, 1) * (speed < -.2f ? -1 : 1);
            yaw += turn * dt;
            if (riding) P.Turn(turn * dt);
            Vector3 p = transform.position, f = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
            Vector3 q = p + f * speed * dt;
            if (Mathf.Abs(speed) > .05f && Bump(W, p, q, f))
            {
                if (Mathf.Abs(speed) > 2.5f && (bumpT -= dt) < 0)
                {
                    bumpT = .5f;
                    Sfx.Play("bonk", .6f, p);
                    if (riding) P.Shake(.25f);
                    Fx.Dust(p + f * 1.6f, 3, .8f);
                }
                speed *= -.25f;
                q = p;
            }
            bumpT -= dt;
            // ride the ground: average four wheel heights for height and tilt
            Vector3 r = new Vector3(f.z, 0, -f.x);
            float hf = W.Height(q + f * 1.2f), hb = W.Height(q - f * 1.2f), hl = W.Height(q - r * .9f), hr = W.Height(q + r * .9f);
            q.y = Mathf.Lerp(p.y, (hf + hb + hl + hr) * .25f + Mathf.Sin(hopT * Mathf.PI) * .25f, dt * 14);
            hopT = Mathf.Max(0, hopT - dt * 2.5f);
            Vector3 n = Vector3.Cross(f * 2.4f + Vector3.up * (hf - hb), r * 1.8f + Vector3.up * (hr - hl)).normalized;
            if (n.y < 0) n = -n;
            up = Vector3.Slerp(up, n, dt * 8);
            var rough = Mathf.Abs(speed) > .5f ? Mathf.Sin(Time.time * 31) * .6f * Mathf.Abs(speed) / top : 0;
            // weight on the springs: rears as it pulls away, nods as it brakes, leans out of turns
            float acc = (speed - lastSpeed) / dt;
            lastSpeed = speed;
            Motion.Spring(ref sway.x, ref swayV.x, Mathf.Clamp(-acc * .45f, -4, 4), 1.8f, .3f, dt);
            Motion.Spring(ref sway.y, ref swayV.y, Mathf.Clamp(turn * speed * .006f, -4, 4), 1.8f, .3f, dt);
            transform.SetPositionAndRotation(q, Quaternion.FromToRotation(Vector3.up, up) * Quaternion.Euler(rough + sway.x, yaw, sway.y));
            roll += speed * dt * 120;
            foreach (var w in wheels) w.localRotation = Quaternion.Euler(roll, 0, 0);
            if (riding)
            {
                Sfx.Loop("tractor_loop", .3f + .3f * Mathf.Abs(speed) / top, .8f + .5f * Mathf.Abs(speed) / top);
                if (In.UseDown && P.Aim == null)
                {
                    GetOff();
                    return;
                }
                if (speed > .6f) Harvest(dt, f, r, q);
            }
        }

        /// <summary>Walls, water and anything solid ahead stop the tractor; crates and other loose things get pushed.</summary>
        static readonly RaycastHit[] hits = new RaycastHit[8];
        bool Bump(WorldData W, Vector3 p, Vector3 q, Vector3 f)
        {
            Vector3 nose = q + f * (speed > 0 ? 1.5f : -1.5f);
            float h = W.Height(nose.x, nose.z);
            if (W.Blocked(nose.x, nose.z) || h < -.15f && h > -15 || h - p.y > 1.4f) return true;
            Vector3 d = f * (speed > 0 ? 1 : -1);
            int k = Physics.SphereCastNonAlloc(p + Vector3.up * 1.1f, .75f, d, hits, 1.1f + Mathf.Abs(speed) * Time.deltaTime, ~(1 << 2),
                                              QueryTriggerInteraction.Ignore);
            bool stop = false;
            for (int i = 0; i < k; i++)
            {
                var c = hits[i].collider;
                if (c.transform.IsChildOf(transform) || hits[i].normal.y > .6f) continue; // the ground itself is fine
                if (c.attachedRigidbody && !c.attachedRigidbody.isKinematic)
                {
                    c.attachedRigidbody.AddForce(d * Mathf.Abs(speed) * 1.4f + Vector3.up * 2, ForceMode.VelocityChange);
                    if (c.attachedRigidbody.TryGetComponent(out Crate box)) box.Stir(); // lane AB: PhysIdle steps physics for it
                }
                else if (hits[i].distance > 0 || hits[i].point != Vector3.zero)
                    stop = true;
            }
            return stop;
        }

        void Harvest(float dt, Vector3 f, Vector3 r, Vector3 at)
        {
            var B = G.Beets;
            float w = G.Stat("trwidth"), pw = G.Stat("trpower") * G.Bonus("power") * G.Bonus("harvest") * dt * 12;
            bool combine = G.Ability("Tractor");
            Vector3 c = at + f * 1.9f;
            B.Query(c, w * .5f + .9f, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, hit, 256);
            int n = 0;
            foreach (int i in hit)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - c;
                float along = Vector3.Dot(d, f);
                if (Mathf.Abs(Vector3.Dot(d, r)) > w * .5f || along < -.9f || along > .8f) continue;
                if (B.State[i] == BeetState.Planted)
                {
                    // out of a spout on the right; the cab drives past them, so they land in a windrow beside the cut strip
                    if (B.Pull(i, pw, f * (speed * .15f) + r * Random.Range(4.5f, 6.5f) + Vector3.up * Random.Range(2.4f, 3.4f)))
                    {
                        n++;
                        if (combine && G.Room > 0) G.Take(i, G.Player.bag);
                    }
                }
                else if (combine && G.Room > 0)
                    G.Take(i, G.Player.bag);
                else if (along > -.3f)
                    B.Shove(i, f * (speed * .15f) + r * 4.5f + Vector3.up * 2.5f);
            }
            if (n > 0)
            {
                harvested += n;
                if (harvested >= 1000) G.Achieve("t_tractor");
                if ((fxT -= dt) < 0)
                {
                    fxT = .06f;
                    Fx.Dirt(c + r * Random.Range(-w, w) * .5f, 4);
                    G.Player.Shake(.05f);
                    Sfx.Play("pop", .4f, c);
                }
            }
        }
    }
}
