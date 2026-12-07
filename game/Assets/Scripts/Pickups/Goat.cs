using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A stubborn snow goat. Walk into it to shove it along; get it into the pen by Sven's camp. Goats dig their heels in
    /// now and then.
    /// </summary>
    public class Goat : Interactable
    {
        public int id;
        Vector3 home, vel;
        float yaw, stubborn, bleatT = 3, wander;
        static Vector3? pen;
        const float PenR = 7;
        public bool Penned => Collect.Has("goatpen", id);
        public override string Prompt => Penned ? "A happy goat" : "Walk into the goat to push it towards Sven's camp";
        public override float Range => 2.6f;
        public static Vector3 Pen
        {
            get
            {
                if (pen != null) return pen.Value;
                // the pen is beside Sven, wherever the world put him
                var w = GameObject.Find("World/npc");
                if (w)
                    foreach (Transform t in w.transform)
                        if (t.name.StartsWith("NpcSven"))
                            return (pen = t.position + t.forward * 6 + t.right * 4).Value;
                float a = 170 * Mathf.Deg2Rad;
                return (pen = Game.I.W.OnGround(Mathf.Cos(a) * 200, Mathf.Sin(a) * 200)).Value;
            }
        }
        void Awake()
        {
            home = transform.position;
            yaw = transform.eulerAngles.y;
            head = Part("Head");
            if (head) head0 = head.localRotation;
            phase = Random.value * 30;
        }
        // looks only: the head grazes, watches you, butts and shakes; the body braces when it digs its heels in
        Transform head;
        Quaternion head0;
        Vector3 hd, hdV;
        float phase, bleatUp, brace, braceV;
        void Look(float dt, Vector3 d, bool shove)
        {
            if (!head) return;
            float t = Time.time + phase, far = d.magnitude;
            Vector3 want;
            if (stubborn > 0) // head down, shaking no
                want = new Vector3(24, Mathf.Sin(t * 11) * 22, 0);
            else if (shove)
                want = new Vector3(16, 0, Mathf.Sin(t * 9) * 6);
            else if (far < 9) // watch the player
            {
                Vector3 to = transform.InverseTransformDirection(-d);
                want = new Vector3(-6, Mathf.Clamp(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -55, 55), Mathf.Sin(t * .7f) * 8);
            }
            else // graze, chewing
                want = new Vector3(Mathf.PerlinNoise(t * .15f, phase) > .45f ? 38 + Mathf.Sin(t * 7) * 3 : -4, Mathf.Sin(t * .3f) * 20, 0);
            bleatUp = Mathf.MoveTowards(bleatUp, 0, dt * 2);
            want.x -= bleatUp * 30;
            Motion.Spring(ref hd, ref hdV, want, 2.2f, .45f, dt);
            head.localRotation = head0 * Quaternion.Euler(hd);
            Motion.Spring(ref brace, ref braceV, stubborn > 0 ? -7 : 0, 3, .3f, dt);
            if (vel.sqrMagnitude <= .01f) transform.rotation = Quaternion.Euler(brace, yaw, 0);
        }
        public override void Refresh()
        {
            vel = Vector3.zero;
            Vector3 p = Penned ? Pen + Quaternion.Euler(0, id * 120, 0) * Vector3.forward * 2.5f : home;
            p.y = G.W.Height(p.x, p.z);
            transform.position = p;
        }
        public override void Use()
        {
            Sfx.Play("goat", 1, transform.position);
            stubborn = .8f;
        }
        void Update()
        {
            if (G == null || G.InMenu || G.Paused) return;
            float dt = Time.deltaTime;
            Vector3 p = transform.position, me = G.Player.transform.position, d = p - me;
            d.y = 0;
            if (d.sqrMagnitude > 3600) return;
            if ((bleatT -= dt) < 0)
            {
                bleatT = Random.Range(4f, 11f);
                if (d.sqrMagnitude < 900)
                {
                    Sfx.Play("goat", .7f, p);
                    bleatUp = 1;
                }
            }
            stubborn -= dt;
            float s = Pickups.Size, touch = .95f * s + .55f;
            Vector3 pv = G.Player.Vel;
            pv.y = 0;
            bool shove = !Penned && d.sqrMagnitude < touch * touch && pv.magnitude > 1 && Vector3.Dot(pv.normalized, d.normalized) > .35f;
            if (shove && stubborn < -2.5f && Random.value < dt * .35f)
            {
                stubborn = Random.Range(.8f, 1.6f); // digs its heels in
                Sfx.Play("goat", 1, p);
                Fx.Dust(p, 3);
            }
            Vector3 want = Vector3.zero;
            if (shove && stubborn <= 0)
                want = Vector3.Project(pv, d.normalized) * .92f + d.normalized * .4f;
            else if (Penned && (wander -= dt) < 0)
            {
                wander = Random.Range(2f, 6f);
                Vector3 to = Pen + Random.insideUnitSphere * (PenR * .6f) - p;
                to.y = 0;
                vel = to.normalized * .6f;
            }
            if (shove || !Penned) vel = Vector3.Lerp(vel, want, dt * 8);
            if (vel.sqrMagnitude > .01f) Step(p, vel * dt);
            if (d.sqrMagnitude < 40 * 40) Look(dt, d, shove);
            if (!Penned && (transform.position - Pen).sqrMagnitude < PenR * PenR)
            {
                G.Flags.Add(Collect.Key("goatpen", id));
                int n = Collect.Count("goatpen");
                for (int k = 1; k <= n; k++) G.Flags.Add("goat" + k); // Sven waits for goat3
                Story.Event("goat" + n);
                Collect.Found(transform.position + Vector3.up, new Color(1, 1, 1), "goat", "Goat home!", $"{n} of 3 goats back in Sven's pen", "c_goat");
                if (n >= Collect.GoatCount) Collect.Achieve("goats");
                G.Dirty();
            }
        }
        /// <summary>Walks the goat over the heightfield: up small steps, off any ledge, never through walls.</summary>
        void Step(Vector3 p, Vector3 m)
        {
            Vector3 q = p + m;
            float h = G.W.Height(q.x, q.z), h0 = G.W.Height(p.x, p.z);
            if (G.W.Blocked(q.x, q.z) || h - h0 > .5f || q.y < -15 != p.y < -15)
            {
                vel = Vector3.zero;
                return;
            }
            q.y = h > p.y - .05f ? h : Mathf.MoveTowards(p.y, h, Time.deltaTime * 9); // drops off ledges
            transform.position = q;
            if (m.sqrMagnitude > 1e-6f) yaw = Mathf.MoveTowardsAngle(yaw, Mathf.Atan2(m.x, m.z) * Mathf.Rad2Deg, Time.deltaTime * 400);
            transform.rotation = Quaternion.Euler(0, yaw, Mathf.Sin(Time.time * 18) * 3 * Mathf.Clamp01(m.magnitude / Time.deltaTime));
        }
    }
}
