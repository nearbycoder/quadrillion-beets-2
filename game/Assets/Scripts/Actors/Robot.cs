using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Beets
{
    public enum RobotType
    {
        Plucker,
        Collector,
        Hauler,
        Drone // a collector that flies, so walls and water don't stop it
    }

    /// <summary>
    /// Farm robots. Pluckers pull beets, Collectors pack the loose ones into crates and Haulers
    /// drive crates to the nearest open chute. Each keeps to its own zone unless a beacon calls.
    /// Lane AB: no Update of their own. RobotRun ticks them all in one loop after the scripts' Update (a late game has ~31),
    /// with the stats they share worked out once a frame, and each robot's root pose kept in P/R while it thinks and
    /// written back once (it used to be read and written a dozen times a frame, and every robot read every other's).
    /// </summary>
    public class Robot : Interactable
    {
        public static readonly List<Robot> All = new List<Robot>();
        public RobotType type;
        public int cost;
        public bool Fixed { get; private set; }
        public bool Flying { get; private set; }
        public int[] hold;
        public int Held { get; private set; }
        public readonly List<Crate> load = new List<Crate>();

        Vector3 home0;
        Quaternion rot0;
        Vector3 home;
        int zone;
        Transform beacon;
        Renderer screen;
        Material face;
        Transform prop, armL, armR;
        readonly List<Transform> wheels = new List<Transform>(), rotors = new List<Transform>();
        Quaternion[] rotor0;
        Quaternion prop0;
        bool IsDrone => type == RobotType.Drone;
        List<Vector3> path;
        Vector3 goal;
        float think, work, happy, angry, speed, hop, stuck, blinkT, throwT;
        int target = -1, pets, skip;
        Crate crate;
        SellChute chute;
        bool lifted, arrived;
        Vector3 last;
        readonly List<int> hit = new List<int>();
        /// <summary>The root's pose while the robot thinks (RobotRun reads it from the transform before the frame's ticks
        /// and the tick writes it back once): the others read P for keeping apart, without asking the engine.</summary>
        internal Vector3 P;
        internal Quaternion R;
        internal Transform tr;
        internal bool InPack => Fixed && !lifted;
        /// <summary>Lane AB: driving or turning (the dev probe counts these).</summary>
        public bool Moving => Fixed && speed > .1f;

        void Awake()
        {
            All.Add(this);
            tr = transform;
            home0 = home = tr.position;
            rot0 = tr.rotation;
            prop = Part("Propeller");
            foreach (var t in GetComponentsInChildren<Transform>())
                if (t.name.StartsWith("Rotor")) rotors.Add(t);
            rotor0 = rotors.Select(t => t.localRotation).ToArray();
            if (prop) prop0 = prop.localRotation;
            armL = Part("ArmL");
            armR = Part("ArmR");
            for (int i = 0; i < 4; i++)
            {
                var w = Part("Wheel" + i);
                if (w) wheels.Add(w);
            }
            var s = Part("Screen");
            if (s && s.TryGetComponent(out screen))
                face = screen.material;
            else
                foreach (var r in GetComponentsInChildren<Renderer>())
                    for (int i = 0; i < r.sharedMaterials.Length; i++)
                        if (r.sharedMaterials[i] && r.sharedMaterials[i].name.StartsWith("Screen"))
                        {
                            screen = r;
                            face = r.materials[i];
                        }
            // everything visible hangs off a rig, so the body can lean, squash and twirl while the root keeps to
            // the navigation (its forward is the way it drives)
            rig = new GameObject("Rig").transform;
            rig.SetParent(tr, false);
            var kids = new List<Transform>();
            foreach (Transform c in tr)
                if (c != rig) kids.Add(c);
            foreach (var c in kids) c.SetParent(rig, true);
            phase = Random.value * 20;
            tr.GetPositionAndRotation(out P, out R);
        }
        void OnEnable() => RobotRun.Add(this);
        void OnDisable() => RobotRun.Remove(this);
        void OnDestroy() => All.Remove(this);
        public override void Refresh()
        {
            Fixed = Flying = lifted = false;
            Held = 0;
            hold = new int[G.Bag.Length];
            load.Clear();
            crate = null;
            chute = null;
            target = -1;
            path = null;
            happy = angry = 0;
            beacon = null;
            tr.SetParent(null);
            tr.SetPositionAndRotation(home0, rot0);
            home = home0;
            zone = zone0 != -99 ? zone0 : ZoneAt(home);
            if (prop) prop.gameObject.SetActive(false);
            Face(5);
        }
        public Vector3 Home => home;
        /// <summary>Lane AE: the land it works. ZoneAt asks the nearest beet still in the world's grid, and harvested beets
        /// leave it, so asked again on a load (after the save's harvest is unpacked) it could name the next land over: the
        /// Prairie Hauler came back as an Orchard one, parked at the Orchard chute and the Prairie's crates piled up. So the
        /// land is found once, with every beet planted (Start, after Game.Awake), and saved with the robot.</summary>
        public int Land => zone;
        int zone0 = -99;
        void Start()
        {
            if (zone0 == -99) zone0 = ZoneAt(home0);
        }
        public void Restore(RobotSave s)
        {
            Fixed = true;
            Flying = s.prop || IsDrone;
            if (prop) prop.gameObject.SetActive(Flying);
            tr.position = s.p;
            home = s.h != Vector3.zero ? s.h : s.p; // lane AE: its own home, not where it happened to stand (saves before round 7 have no h)
            zone = s.zs ? s.z : (home - home0).sqrMagnitude < .01f && zone0 != -99 ? zone0 : ZoneAt(home);
            // lane AE: and the beets it was holding (older saves dropped them as a crate instead)
            if (s.n != null && s.n.Length == hold.Length)
            {
                System.Array.Copy(s.n, hold, hold.Length);
                Held = 0;
                foreach (int k in hold) Held += k;
            }
            Face(1);
        }
        int ZoneAt(Vector3 p)
        {
            int i = G.Beets.FindFar(p, 70, ~0);
            return i >= 0 ? G.Beets.ZoneOf(i) : 1;
        }
        static readonly int moodId = Shader.PropertyToID("_Mood"), blinkId = Shader.PropertyToID("_Blink");
        float mood = -1, blink = -1;
        /// <summary>The screen's face; set only when it changes (it was two material writes a frame per robot).</summary>
        void Face(float m)
        {
            if (!face || m == mood) return;
            mood = m;
            face.SetFloat(moodId, m);
        }
        string Id => type.ToString();

        // ---- player interaction ---------------------------------------------------------
        /// <summary>Lane P3: a Drone runs on the Professor's Volt Cell power pack. Until his prof_drone deal (ten Volt Cells)
        /// sets "drones", the Drones out on the Ridge and beyond can't be fixed: the deal is what the cells buy.</summary>
        public bool NeedsPack => IsDrone && !Fixed && !G.Flags.Contains(DronesFlag);
        public const string DronesFlag = "drones";
        public override string Prompt => lifted                        ? null
                                         : NeedsPack                   ? "This Drone needs a power pack.  The Professor makes them from Volt Cells"
                                         : !Fixed                      ? $"[E] Fix this {Id}  -  {Money(cost)}"
                                         : G.Propellers > 0 && !Flying ? "[E] Attach a propeller"
                                         : angry > 0                   ? "It wants to be left alone"
                                                                       : "[E] Pet   (hold to carry)";
        public override void Use()
        {
            if (!Fixed)
            {
                if (NeedsPack)
                {
                    Sfx.Play("deny");
                    Hud.I.Toast($"Bring the Professor on Turbine Ridge ten Volt Cells  ({Mathf.Min(Beets.Collect.VoltCells, 10)} / 10)");
                    return;
                }
                if (!G.Pay(cost)) return;
                Fixed = true;
                Flying = IsDrone;
                Face(2);
                happy = 6;
                hop = 1;
                twirl = 0;
                Sfx.Play("robot_on", 1, tr.position);
                Fx.Sparkle(tr.position + Vector3.up, new Color(.5f, 1, .8f), 24);
                G.Achieve("robot");
                if (IsDrone) G.Achieve("drone");
                return;
            }
            if (G.Propellers > 0 && !Flying)
            {
                G.Propellers--;
                Flying = true;
                prop.gameObject.SetActive(true);
                happy = 10;
                Sfx.Play("upgrade");
                G.Dirty();
                return;
            }
            if (angry > 0) return;
            pets++;
            if (pets > 6)
            {
                pets = 0;
                Anger();
                return;
            }
            happy = 25;
            hop = 1;
            if (pets % 3 == 1) twirl = 0;
            Sfx.Play("robot_happy", .8f, tr.position);
            Fx.Sparkle(tr.position + Vector3.up * 1.4f, new Color(1, .5f, .7f), 7);
        }
        public override void HoldUse()
        {
            if (Fixed && angry <= 0) G.Player.Grab(this);
        }
        /// <summary>A snack or a kind word: works faster for a while and hops about.</summary>
        public void Cheer(float sec)
        {
            if (!Fixed || angry > 0) return;
            happy = Mathf.Max(happy, Mathf.Min(sec, 17)); // above 18 a robot thinks it is being petted too much
            hop = 1;
            Sfx.Play("robot_happy", .8f, tr.position);
        }
        public void Anger()
        {
            angry = 12;
            happy = 0;
            path = null;
            Face(3);
            Sfx.Play("robot_angry", 1, tr.position);
            G.Achieve("angry");
        }
        public void Lift(Transform cam)
        {
            lifted = true;
            Release();
            beacon = null;
            foreach (var c in GetComponentsInChildren<Collider>()) c.enabled = false;
            tr.SetParent(cam);
            tr.localPosition = new Vector3(0, -1.25f, 1.7f);
            tr.localRotation = Quaternion.Euler(0, 180, 0);
            Face(4);
        }
        public void Drop(Vector3 p)
        {
            lifted = false;
            foreach (var c in GetComponentsInChildren<Collider>()) c.enabled = true;
            tr.SetParent(null);
            tr.SetPositionAndRotation(p, Quaternion.Euler(0, G.Player.Yaw, 0));
            home = p;
            zone = ZoneAt(p);
            Face(1);
            Sfx.Play("land", .6f, p);
        }
        public static void CallTo(Transform b, int n)
        {
            foreach (var r in All)
                if (r.beacon)
                {
                    r.beacon = null;
                    r.path = null;
                }
            foreach (var r in All.Where(r => r.Fixed && !r.lifted)
                         .OrderBy(r => (r.transform.position - b.position).sqrMagnitude)
                         .Take(n))
            {
                r.beacon = b;
                r.Release();
                r.happy = 8;
                r.hop = 1;
            }
        }
        void Release()
        {
            target = -1;
            if (crate) crate.claimed = null;
            crate = null;
            path = null;
            chute = null;
        }

        // ---- brain -----------------------------------------------------------------------------
        float Rate => RobotRun.Harvest(zone) * (happy > 0 ? 1.15f : 1) * RobotRun.Overclock * (beacon ? RobotRun.BeaconBoost : 1);
        float Top => RobotRun.Move(type) * RobotRun.Speed(zone) * (Flying && !IsDrone ? 1.35f : 1) * (beacon ? 1.25f : 1) * RobotRun.Overclock;
        Vector3 Anchor => beacon ? beacon.position : home;
        float Area => beacon ? 16 : 75;
        int Zone => beacon ? -1 : zone;

        /// <summary>One frame of this robot (RobotRun calls it; the game is running and not paused).</summary>
        internal void Tick(float dt)
        {
            if (lifted)
            {
                Dangle(dt);
                return;
            }
            Vector3 p0 = P;
            Quaternion r0 = R;
            if (!Fixed)
            {
                if (Random.value < dt * .5f) Fx.Dust(P + Vector3.up * 1.1f, 1, .25f);
                Slump(dt);
                return;
            }
            happy -= dt;
            hop = Mathf.MoveTowards(hop, 0, dt * 1.8f);
            pets = happy < 18 ? 0 : pets;
            if (face)
            {
                blinkT -= dt;
                if (blinkT < -.12f) blinkT = Random.Range(2f, 5f);
                float b = blinkT < 0 ? 1 : 0;
                if (b != blink)
                {
                    blink = b;
                    face.SetFloat(blinkId, b);
                }
            }
            if (angry > 0) Angry(dt);
            else
            {
                Face(happy > 0 ? 2 : 1);
                work -= dt * Rate;
                think -= dt;
                switch (type)
                {
                case RobotType.Plucker:
                    Pluck(dt);
                    break;
                case RobotType.Collector:
                case RobotType.Drone:
                    Collect(dt);
                    break;
                default:
                    Haul(dt);
                    break;
                }
                Body(dt);
            }
            if (!Same(P, p0) || !Same(R, r0)) tr.SetPositionAndRotation(P, R);
        }
        // exact (== on vectors and quaternions is approximate, and a small step skipped there would be lost)
        static bool Same(Vector3 a, Vector3 b) => a.x == b.x && a.y == b.y && a.z == b.z;
        static bool Same(Quaternion a, Quaternion b) => a.x == b.x && a.y == b.y && a.z == b.z && a.w == b.w;
        void Angry(float dt)
        {
            angry -= dt;
            Vector3 to = RobotRun.PlayerPos - P;
            to.y = 0;
            if (to.magnitude < 22)
            {
                Go(RobotRun.PlayerPos, 1.7f, dt);
                throwT -= dt;
                if (to.magnitude < 2 && throwT < 0)
                {
                    throwT = 2;
                    G.Player.Knock(to.normalized * 7 + Vector3.up * 4);
                    G.Player.Shake(.4f);
                    Sfx.Play("bonk", .8f, P);
                }
            }
            if (angry <= 0) Face(1);
            Body(dt);
        }

        bool Seek(int mask, float reach, float dt)
        {
            var B = G.Beets;
            bool ok = target >= 0 && (mask >> (int)B.State[target] & 1) != 0 && !B.IsHoming(target);
            if (!ok)
            {
                target = -1;
                if (think > 0)
                {
                    speed = 0;
                    return false;
                }
                think = .35f + Random.value * .2f;
                target = B.Nearest(P, 4, mask, Zone);
                if (target < 0) target = B.FindFar(Anchor, Area, mask, Zone);
                path = null;
                arrived = false;
                if (target < 0)
                {
                    think = 2.5f;
                    return false;
                }
            }
            return Go(B.Pos[target], reach, dt);
        }
        void Pluck(float dt)
        {
            if (!Seek(BeetWorld.OnlyPlanted, 1.15f, dt)) return;
            if (work > 0) return;
            work = 1 / G.Stat("prate");
            var B = G.Beets;
            Vector3 a = B.Pos[target];
            B.Query(a, .75f + G.Stat("pcount") * .09f, BeetWorld.OnlyPlanted, hit, 40);
            int m = G.Count("pcount"), n = 0;
            bool any = false;
            foreach (int i in hit)
            {
                if (n++ >= m) break;
                if (B.Pull(i, G.Stat("ppower") * G.Bonus("power", zone), Vector3.up * 3 + Random.insideUnitSphere))
                {
                    any = true;
                    if (Near(45)) Fx.Dirt(B.Pos[i], 4);
                }
            }
            swing = 1;
            if (Near(25)) Sfx.Play(any ? "pop" : "tug", .3f, a);
        }
        void Collect(float dt)
        {
            int cap = IsDrone ? RobotRun.DroneBox : RobotRun.CollectorBox;
            if (Held >= cap || Held > 0 && target < 0 && idle > 4)
            {
                Box();
                return;
            }
            if (!Seek(BeetWorld.AnyLoose, 1.3f, dt))
            {
                idle = target < 0 ? idle + dt : 0;
                return;
            }
            idle = 0;
            if (work > 0) return;
            work = .55f;
            var B = G.Beets;
            B.Query(B.Pos[target], 1.3f, BeetWorld.AnyLoose, hit, 80);
            int m = Mathf.Min(G.Count(IsDrone ? "dpick" : "cpick"), cap - Held), n = 0;
            foreach (int i in hit)
            {
                if (n >= m) break;
                if (B.IsHoming(i)) continue;
                hold[B.Field[i]]++;
                Held++;
                B.Home(i, mouth);
                n++;
            }
            swing = 1;
            target = -1;
            think = 0;
            if (n > 0 && Near(25)) Sfx.Play("suck", .3f, P);
        }
        float idle;
        Transform _mouth;
        Transform mouth
        {
            get {
                if (!_mouth)
                {
                    _mouth = new GameObject("Mouth").transform;
                    _mouth.SetParent(tr, false);
                    _mouth.localPosition = new Vector3(0, 1, 0);
                }
                return _mouth;
            }
        }
        void Box()
        {
            if (Held == 0) return;
            var n = (int[])hold.Clone();
            System.Array.Clear(hold, 0, hold.Length);
            Held = 0;
            idle = 0;
            Vector3 at = P - R * Vector3.forward * 1.25f;
            if (IsDrone) at = Dry(at);
            Crate.Spawn(at + Vector3.up * .7f, n);
            if (Near(40)) Sfx.Play("box", .7f, P);
            hop = .6f;
        }

        /// <summary>Drones skim over water instead of following the sea bed; the cave floor is far below zero.</summary>
        float Ground(Vector3 p)
        {
            float h = G.W.Height(p.x, p.z);
            return IsDrone && h > -15 ? Mathf.Max(h, 0) : h;
        }
        /// <summary>A drone may be over a wall or a pond when its pod is full: drop the crate on the nearest dry ground.</summary>
        Vector3 Dry(Vector3 p)
        {
            var W = G.W;
            bool Ok(Vector3 q) => !W.Blocked(q.x, q.z) && (W.Height(q.x, q.z) > 0 || W.Height(q.x, q.z) < -15);
            if (Ok(p)) return new Vector3(p.x, W.Height(p.x, p.z), p.z);
            for (float r = 1.5f; r < 14; r += 1.5f)
                for (int k = 0; k < 12; k++)
                {
                    Vector3 q = p + Quaternion.Euler(0, k * 30, 0) * Vector3.forward * r;
                    if (Ok(q)) return new Vector3(q.x, W.Height(q.x, q.z), q.z);
                }
            return home;
        }

        void Haul(float dt)
        {
            int cap = RobotRun.HaulCap;
            if (load.Count < cap)
            {
                if (!crate || crate.hauled || crate.held || crate.claimed != this)
                {
                    crate = null;
                    if (think <= 0)
                    {
                        think = .6f;
                        // lane X: the nearest free crate by a loop (the LINQ made garbage twice a second per hauler)
                        float best = float.MaxValue;
                        foreach (var c in Crate.All)
                        {
                            if (!c || c.hauled || c.held || c.claimed) continue;
                            Vector3 cp = c.transform.position;
                            if (!(beacon ? (cp - beacon.position).magnitude < 60 : ZoneNear(c))) continue;
                            float d = (cp - P).sqrMagnitude;
                            if (d < best)
                            {
                                best = d;
                                crate = c;
                            }
                        }
                        if (crate)
                        {
                            crate.claimed = this;
                            path = null;
                        }
                    }
                }
                if (crate)
                {
                    if (Go(crate.transform.position, 1.5f, dt))
                    {
                        crate.Haul(rig, load.Count);
                        load.Add(crate);
                        crate = null;
                        path = null;
                        think = 0;
                        swing = 1;
                        if (Near(30)) Sfx.Play("pick", .6f, P);
                    }
                    return;
                }
            }
            if (load.Count == 0)
            {
                speed = 0;
                return;
            }
            if (!chute)
            {
                chute = NearestChute(P, beacon ? -1 : zone);
                if (!chute) chute = NearestChute(P, -1);
                path = null;
                if (!chute)
                {
                    speed = 0;
                    return;
                }
            }
            if (Go(chute.transform.position, 2.2f, dt))
            {
                // the crates are re-parented by the chute: the root must be where this frame put it first
                tr.SetPositionAndRotation(P, R);
                for (int i = 0; i < load.Count; i++) chute.Take(load[i]); // Take kills the crate; it leaves this list alone
                load.Clear();
                chute = null;
                path = null;
                hop = .8f;
                twirl = 0;
            }
        }
        /// <summary>SellChute.Nearest without its LINQ (garbage on every hauler trip): the first of the nearest open ones.</summary>
        static SellChute NearestChute(Vector3 p, int zone)
        {
            SellChute best = null;
            float bd = float.MaxValue;
            foreach (var c in SellChute.All)
                if (c.Open && (zone < 0 || c.zone == zone))
                {
                    float d = (c.transform.position - p).sqrMagnitude;
                    if (d < bd)
                    {
                        bd = d;
                        best = c;
                    }
                }
            return best;
        }
        /// <summary>The field a crate holds most of is in this robot's zone (worked out once per crate: its beets never change).</summary>
        bool ZoneNear(Crate c) => G.W.Meta.fields[c.Main].zone == zone;

        public override string ToString() =>
            $"{type} z{zone} at {tr.position:0.0} home {home:0.0} load {load.Count} held {Held} crate {(crate ? crate.transform.position.ToString("0.0") : "-")} " +
            $"chute {(chute ? chute.uid + chute.transform.position.ToString("0.0") : "-")} path {path?.Count ?? -1} blocked {G.W.Blocked(tr.position.x, tr.position.z)} " +
            $"route {(chute ? Nav.Path(tr.position, chute.transform.position, out _) != null : crate && Nav.Path(tr.position, crate.transform.position, out _) != null)}";

        // ---- moving ------------------------------------------------------------------------------
        float swing;
        bool Near(float d) => (P - RobotRun.PlayerPos).sqrMagnitude < d * d;
        /// <summary>How often this trip has run into something. Each time the robot reaches a little further, so
        /// nothing can stay out of its grasp for good.</summary>
        int jam;
        bool Go(Vector3 to, float reach, float dt)
        {
            bool there = Drive(to, jam > 7 ? 1e6f : reach + jam * .7f, dt);
            if (there) jam = 0;
            return there;
        }
        bool Drive(Vector3 to, float reach, float dt)
        {
            Vector3 p = P, d = to - p;
            d.y = 0;
            if (d.magnitude < reach)
            {
                speed = Mathf.MoveTowards(speed, 0, dt * 14);
                Turn(d, dt);
                arrived = true;
                path = null;
                return speed < .5f;
            }
            if (arrived && d.magnitude < reach * 1.35f)
            {
                Turn(d, dt);
                speed = 0;
                return true;
            }
            arrived = false;
            Vector3 next = to;
            if (!Flying)
            {
                if (path == null || (goal - to).sqrMagnitude > 2)
                {
                    path = Nav.Path(p, to, out bool busy);
                    goal = to;
                    if (busy)
                    {
                        path = null;
                        return false;
                    }
                    if (path == null)
                    {
                        jam++;
                        if (++skip > 3)
                        {
                            skip = 0;
                            P = home;
                        }
                        target = -1;
                        if (crate)
                        {
                            crate.claimed = null;
                            crate = null;
                        }
                        think = 1.5f;
                        return false;
                    }
                    skip = 0;
                }
                while (path.Count > 1 && Flat(path[0] - p) < .6f) path.RemoveAt(0);
                next = path[0];
            }
            Vector3 dir = next - p;
            dir.y = 0;
            Turn(dir, dt);
            Vector3 fwd = R * Vector3.forward;
            float face01 = Mathf.Clamp01(Vector3.Dot(fwd, dir.normalized));
            speed = Mathf.MoveTowards(speed, Top * (.15f + .85f * face01 * face01), dt * 9);
            Vector3 q = p + fwd * speed * dt;
            // keep apart: every robot's P is current (RobotRun reads them all before the ticks; a tick updates its own)
            var all = All;
            for (int k = 0; k < all.Count; k++)
            {
                var r = all[k];
                if (r == this || !r.InPack) continue;
                float sx = p.x - r.P.x, sz = p.z - r.P.z, mm = sx * sx + sz * sz;
                if (mm < 1.25f * 1.25f && mm > .0001f)
                {
                    float m = Mathf.Sqrt(mm), k2 = (1.25f - m) * dt * 2.5f / m;
                    q.x += sx * k2;
                    q.z += sz * k2;
                }
            }
            if (!Flying && G.W.Blocked(q.x, q.z) && !G.W.Blocked(p.x, p.z))
            {
                if (!G.W.Blocked(q.x, p.z))
                    q.z = p.z;
                else if (!G.W.Blocked(p.x, q.z))
                    q.x = p.x;
                else
                    q = new Vector3(p.x, 0, p.z);
            }
            P = new Vector3(q.x, p.y, q.z);
            if ((stuck += dt) > 2)
            {
                if (Flat(P - last) < .25f)
                {
                    jam++;
                    path = null;
                    target = -1;
                    P += R * Vector3.right * Random.Range(-.6f, .6f);
                }
                last = P;
                stuck = 0;
            }
            return false;
        }
        static float Flat(Vector3 v) => new Vector2(v.x, v.z).magnitude;
        void Turn(Vector3 d, float dt)
        {
            d.y = 0;
            if (d.sqrMagnitude > .01f)
                R = Quaternion.RotateTowards(Quaternion.Euler(0, R.eulerAngles.y, 0), Quaternion.LookRotation(d), dt * 260);
        }
        float roll, wheelRoll = float.NaN, rotorA, propA;
        void Body(float dt)
        {
            Vector3 p = P;
            float y = Ground(p) + (Flying ? (IsDrone ? 1.9f : .9f) + Mathf.Sin(Time.time * 2.2f + home.x) * .12f : 0) +
                      Mathf.Sin(hop * Mathf.PI) * .5f;
            p.y = Mathf.Lerp(p.y, y, dt * (Flying ? 4 : 18));
            P = p;
            roll += speed * dt * 190;
            rotorA += dt * 1800;
            if (Flying && prop) propA += dt * 1500;
            // wheels, rotors and propeller only while the camera can see the robot (the robots' layer is culled past
            // ~150 m): far off they kept turning, unseen, every frame
            if (RobotRun.Seen(p))
            {
                if (roll != wheelRoll)
                {
                    wheelRoll = roll;
                    var wr = Quaternion.Euler(roll, 0, 0);
                    for (int i = 0; i < wheels.Count; i++) wheels[i].localRotation = wr;
                }
                if (Flying && prop) prop.localRotation = prop0 * Quaternion.Euler(0, propA % 360, 0);
                if (rotors.Count > 0)
                {
                    var rr = Quaternion.Euler(0, rotorA % 360, 0);
                    for (int i = 0; i < rotors.Count; i++) rotors[i].localRotation = rotor0[i] * rr;
                }
            }
            swing = Mathf.MoveTowards(swing, 0, dt * 3.5f);
            if (!Flying && speed > .5f && Random.value < dt * 2 && Near(30)) Fx.Dust(p, 1, .3f);
            if (Near(70)) Pose(dt);
        }

        // ---- looks: leaning, squash and stretch, little celebrations (the rig only, never the root) ----------
        Transform rig;
        Vector3 lean, leanV;
        float sq = 1, sqV, twirl = -1, lastSpeed, lastYaw, hopWas, phase, look, lookV, lookT, lookTo, armA, armV;
        void Pose(float dt)
        {
            float t = Time.time + phase;
            float accel = (speed - lastSpeed) / dt, yawNow = R.eulerAngles.y, turn = Mathf.DeltaAngle(lastYaw, yawNow) / dt;
            lastSpeed = speed;
            lastYaw = yawNow;
            // inertia: tips back as it sets off, nods forward as it brakes, leans out of turns (a drone banks into them)
            Vector3 lt = new Vector3(Mathf.Clamp(-accel * 1.1f, -9, 9) + Mathf.Min(speed, 4) * .8f, 0,
                                     Mathf.Clamp(turn * Mathf.Min(speed, 4) * (Flying ? -.02f : .008f), -14, 14));
            float sqT = 1 + Mathf.Sin(t * 2.4f) * .008f;
            // pulling and scooping: lean in, yank back with a squash
            float w = Mathf.Sin(swing * Mathf.PI);
            lt.x += (swing > .5f ? 12 : -6) * w;
            sqT -= w * .07f;
            // hops stretch on the way up and squash on landing
            sqT += Mathf.Sin(hop * Mathf.PI) * .1f;
            if (hopWas > 0 && hop <= 0) sqV -= 2.4f;
            hopWas = hop;
            if (angry > 0)
            {
                lt.x += 7;
                lt += new Vector3(Random.Range(-3f, 3f), 0, Random.Range(-3f, 3f));
            }
            else if (happy > 0 && speed < .5f)
                lt.z += Mathf.Sin(t * 9) * 5; // happy wiggle
            // a curious look round when idle
            if ((lookT -= dt) < 0)
            {
                lookT = Random.Range(1.5f, 4.5f);
                lookTo = speed < .3f && Random.value < .6f ? Random.Range(-40f, 40f) : 0;
            }
            Motion.Spring(ref look, ref lookV, speed < .3f ? lookTo : 0, 1.6f, .5f, dt);
            float spin = 0;
            if (twirl >= 0)
            {
                twirl += dt / .65f;
                spin = Motion.Back(twirl, 1.2f) * 360;
                if (twirl >= 1) twirl = -1;
            }
            Motion.Spring(ref lean, ref leanV, lt, Flying ? 1.2f : 2.4f, .35f, dt);
            Motion.Spring(ref sq, ref sqV, sqT, 3.8f, .3f, dt);
            float bump = Flying ? 0 : (Mathf.PerlinNoise(roll * .02f, phase) - .5f) * .03f * Mathf.Min(speed, 3) / 3;
            rig.localPosition = new Vector3(0, bump, 0);
            rig.localRotation = Quaternion.Euler(lean.x, look + spin, lean.z);
            rig.localScale = Motion.Squash(sq);
            // arms: reach on a pull, up and waving when petted, holding up a load, a swing as it drives
            float a = Mathf.Sin(swing * Mathf.PI) * 62 - Mathf.Max(0, swing - .7f) * 40;
            if (happy > 23 || twirl >= 0) a += Mathf.Sin(t * 18) * 35 - 60;
            else if (load.Count > 0) a -= 30;
            else if (Held > 0) a += Mathf.Sin(t * 6) * 6 - 10;
            Motion.Spring(ref armA, ref armV, a, 4, .4f, dt);
            float drive = Mathf.Sin(t * 7) * 8 * Mathf.Min(speed, 3) / 3;
            if (armL) armL.localRotation = Quaternion.Euler(armA + drive, 0, 0);
            if (armR) armR.localRotation = Quaternion.Euler(armA - drive, 0, 0);
        }
        /// <summary>Not fixed yet: slumped to one side, twitching now and then.</summary>
        void Slump(float dt)
        {
            if (!Near(60)) return;
            if (Random.value < dt * .25f) leanV += new Vector3(Random.Range(-40f, 40f), Random.Range(-30f, 30f), Random.Range(-40f, 40f));
            Motion.Spring(ref lean, ref leanV, new Vector3(13, 0, 8), 2.5f, .25f, dt);
            rig.localRotation = Quaternion.Euler(lean.x, lean.y, lean.z);
            if (armL) armL.localRotation = Quaternion.Euler(35, 0, 0);
            if (armR) armR.localRotation = Quaternion.Euler(28 + lean.y * .3f, 0, 0);
        }
        /// <summary>Carried: it dangles and swings with the camera, wheels spinning on air.</summary>
        void Dangle(float dt)
        {
            float t = Time.time + phase, turn = Mathf.DeltaAngle(lastYaw, G.Player.Yaw) / dt;
            lastYaw = G.Player.Yaw;
            Motion.Spring(ref lean, ref leanV, new Vector3(Mathf.Sin(t * 2.1f) * 4, 0, Mathf.Clamp(turn * .05f, -20, 20) + Mathf.Sin(t * 1.7f) * 3), 1.4f, .2f, dt);
            rig.localRotation = Quaternion.Euler(lean.x, 0, lean.z);
            rig.localPosition = Vector3.zero;
            roll += dt * 400;
            wheelRoll = roll;
            foreach (var wh in wheels) wh.localRotation = Quaternion.Euler(roll, 0, 0);
            float a = Mathf.Sin(t * 5) * 20 - 40;
            if (armL) armL.localRotation = Quaternion.Euler(a, 0, 0);
            if (armR) armR.localRotation = Quaternion.Euler(-a - 80, 0, 0);
        }
    }
}
