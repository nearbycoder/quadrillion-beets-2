using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>Everything the player can hold: view models, swings and what each tool does to the beets.</summary>
    [DefaultExecutionOrder(10)] // lane U: after Player.Update, so a click aims along this frame's view, not the last one's
    public partial class ToolBelt : MonoBehaviour
    {
        /// <summary>Every tool in the order of the bible's arsenal table.</summary>
        public static readonly string[] All = { "Hand",   "Pitchfork",   "Rake",    "Vacuum",  "Launcher",   "Boomerang", "Airstrike",
                                                "Beacon", "ZapHoe",      "GustFan", "Scythe",  "Lasso",      "Magnet",    "WaterCannon",
                                                "MoleBot", "BoomBox",    "TornadoJar", "Pogo", "Tractor",    "ThunderRod" };
        struct Pose
        {
            public Vector3 p, r;
            public float s;
            public Pose(Vector3 p, Vector3 r, float s)
            {
                this.p = p;
                this.r = r;
                this.s = s;
            }
        }
        static readonly Dictionary<string, Pose> poses = new Dictionary<string, Pose> {
            { "Hand", new Pose(new Vector3(.30f, -.36f, .50f), new Vector3(58, -14, -8), .8f) },
            { "Pitchfork", new Pose(new Vector3(.30f, -.42f, .42f), new Vector3(62, -8, 4), .62f) },
            { "Rake", new Pose(new Vector3(.30f, -.40f, .36f), new Vector3(56, -10, 4), .62f) },
            { "Vacuum", new Pose(new Vector3(.28f, -.30f, .42f), new Vector3(0, -5, 0), .55f) },
            { "Launcher", new Pose(new Vector3(.27f, -.28f, .42f), new Vector3(0, -4, 0), .55f) },
            { "Boomerang", new Pose(new Vector3(.32f, -.22f, .55f), new Vector3(60, 30, 0), .6f) },
            { "Airstrike", new Pose(new Vector3(.26f, -.28f, .50f), new Vector3(-8, 14, -4), .8f) },
            { "Beacon", new Pose(new Vector3(.34f, -.20f, .66f), new Vector3(6, 0, -8), .5f) },
            // the sequel's tools. Long tools have their shaft along +Y like the pitchfork, guns their barrel along +Z.
            { "ZapHoe", new Pose(new Vector3(.30f, -.42f, .42f), new Vector3(62, -8, 4), .62f) },
            { "GustFan", new Pose(new Vector3(.28f, -.30f, .42f), new Vector3(0, -5, 0), .55f) },
            { "Scythe", new Pose(new Vector3(.32f, -.40f, .40f), new Vector3(52, -18, 8), .6f) },
            { "Lasso", new Pose(new Vector3(.30f, -.30f, .50f), new Vector3(10, 20, -10), .7f) },
            { "Magnet", new Pose(new Vector3(.27f, -.27f, .55f), new Vector3(-10, -10, 0), .6f) },
            { "WaterCannon", new Pose(new Vector3(.27f, -.28f, .42f), new Vector3(0, -4, 0), .55f) },
            { "MoleBot", new Pose(new Vector3(.27f, -.30f, .44f), new Vector3(0, -4, 0), .55f) },
            { "BoomBox", new Pose(new Vector3(.30f, -.40f, .55f), new Vector3(0, -20, 0), .5f) },
            { "TornadoJar", new Pose(new Vector3(.26f, -.28f, .50f), new Vector3(-8, 14, -4), .75f) },
            { "Pogo", new Pose(new Vector3(.20f, -.80f, .62f), new Vector3(8, 0, -4), .7f) },
            { "Tractor", new Pose(new Vector3(.24f, -.26f, .50f), new Vector3(-10, 30, 0), .09f) },
            { "ThunderRod", new Pose(new Vector3(.28f, -.38f, .55f), new Vector3(20, -6, -6), .6f) },
        };
        /// <summary>A glove on a tool: where, which way the handle runs there, and where the arm leaves to, seen from the camera.</summary>
        struct Hold
        {
            public Vector3 p, axis, arm;
            public float s;
            public Hold(Vector3 p, Vector3 axis, Vector3 arm, float s = 1)
            {
                this.p = p;
                this.axis = axis;
                this.arm = arm;
                this.s = s;
            }
        }
        static readonly Dictionary<string, Hold[]> hands = new Dictionary<string, Hold[]> {
            { "Pitchfork", new[] { new Hold(new Vector3(0, .24f, 0), Vector3.up, new Vector3(-.5f, -1, -.4f)), new Hold(new Vector3(0, -.12f, 0), Vector3.up, new Vector3(.6f, -1, -.3f)) } },
            { "Rake", new[] { new Hold(new Vector3(0, .24f, 0), Vector3.up, new Vector3(-.5f, -1, -.4f)), new Hold(new Vector3(0, -.12f, 0), Vector3.up, new Vector3(.6f, -1, -.3f)) } },
            { "Vacuum", new[] { new Hold(new Vector3(0, .150f, -.02f), Vector3.forward, new Vector3(1, -.5f, -.3f)) } },
            { "Launcher", new[] { new Hold(new Vector3(0, .166f, -.03f), Vector3.forward, new Vector3(1, -.5f, -.3f)) } },
            { "Boomerang", new[] { new Hold(new Vector3(.24f, -.03f, 0), new Vector3(-.74f, .67f, 0), new Vector3(.4f, -1, -.4f)) } },
            { "Airstrike", new[] { new Hold(new Vector3(0, -.11f, .012f), Vector3.up, new Vector3(.4f, -1, -1), 1.25f) } },
            { "Beacon", new[] { new Hold(new Vector3(0, -.42f, 0), Vector3.up, new Vector3(.4f, -.6f, -1)) } },
            { "ZapHoe", new[] { new Hold(new Vector3(0, .24f, 0), Vector3.up, new Vector3(-.5f, -1, -.4f)), new Hold(new Vector3(0, -.12f, 0), Vector3.up, new Vector3(.6f, -1, -.3f)) } },
            { "Scythe", new[] { new Hold(new Vector3(0, .20f, 0), Vector3.up, new Vector3(-.5f, -1, -.4f)), new Hold(new Vector3(0, -.20f, 0), Vector3.up, new Vector3(.6f, -1, -.3f)) } },
            { "ThunderRod", new[] { new Hold(new Vector3(0, -.10f, 0), Vector3.up, new Vector3(.4f, -1, -.6f)) } },
            { "Pogo", new[] { new Hold(new Vector3(-.12f, .45f, 0), Vector3.right, new Vector3(-.4f, -1, -.5f)), new Hold(new Vector3(.12f, .45f, 0), Vector3.right, new Vector3(.5f, -1, -.4f)) } },
            { "GustFan", new[] { new Hold(new Vector3(0, .150f, -.02f), Vector3.forward, new Vector3(1, -.5f, -.3f)) } },
            { "WaterCannon", new[] { new Hold(new Vector3(0, .166f, -.03f), Vector3.forward, new Vector3(1, -.5f, -.3f)) } },
            { "MoleBot", new[] { new Hold(new Vector3(0, .166f, -.03f), Vector3.forward, new Vector3(1, -.5f, -.3f)) } },
            { "Lasso", new[] { new Hold(Vector3.zero, Vector3.up, new Vector3(.4f, -1, -.6f)) } },
            { "Magnet", new[] { new Hold(new Vector3(0, -.12f, 0), Vector3.up, new Vector3(.4f, -1, -.8f)) } },
            { "BoomBox", new[] { new Hold(new Vector3(0, .14f, 0), Vector3.right, new Vector3(.3f, -1, -.4f)) } },
            { "TornadoJar", new[] { new Hold(new Vector3(0, -.08f, 0), Vector3.up, new Vector3(.4f, -1, -1), 1.2f) } },
            { "Tractor", new[] { new Hold(Vector3.zero, Vector3.right, new Vector3(.4f, -1, -.4f)) } },
        };
        static string Model(string t) => t == "Airstrike" ? "Radio" : t;

        public int Slot { get; private set; }
        public string Tool => slotOk ? G.Tools[Slot] : "Hand";
        bool slotOk => G && Slot < G.Tools.Count;
        public float Cooldown01 { get; private set; }
        /// <summary>Somebody dug the ground here (pitchfork, scythe, mole): buried treasure listens for it.</summary>
        public static event System.Action<Vector3, float> Dug;
        static void DigAt(Vector3 p, float r) => Dug?.Invoke(p, r);
        Game G;
        BeetWorld B;
        Player P;
        Transform root, model, drum;
        float cd, cdMax = 1, swing = 1, kick, raise = 1, vacCarry;
        Vector2 sway;
        readonly List<int> hit = new List<int>();
        int away;
        Transform beacon;

        void Start()
        {
            if (root) return; // Equip may have run first
            G = Game.I;
            B = G.Beets;
            P = GetComponentInParent<Player>();
            root = new GameObject("View").transform;
            root.SetParent(P.cam.transform, false);
            G.Changed += SoulCheck;
        }

        public void Equip(int i)
        {
            if (!root) Start();
            Slot = Mathf.Clamp(i, 0, G.Tools.Count - 1);
            // the old tool drops out of view as the new one comes up
            if (outgoing) Destroy(outgoing.gameObject);
            outgoing = model;
            pend = 0; // a swing cut short by the switch lands nothing
            outT = 0;
            model = Refs.Make(Model(Tool), Vector3.zero, default, root).transform;
            var o = poses[Tool];
            model.localPosition = o.p;
            model.localRotation = Quaternion.Euler(o.r);
            model.localScale = Vector3.one * (Refs.Has(Model(Tool)) ? o.s : .12f); // a stand-in crate stays small
            if (hands.TryGetValue(Tool, out var hs))
                foreach (var h in hs) Glove(model, h, o.s, Quaternion.Euler(o.r));
            Dress(model);
            drum = Parts.Find(model, "Drum");
            fan = Parts.Find(model, "Fan") ?? Parts.Find(model, "Blades") ?? Parts.Find(model, "Rotor");
            OnEquip();
            raise = 1;
            swing = 1;
            cd = Mathf.Max(cd, .15f);
            Hud.I.Tools();
            Sfx.Play("equip", .4f);
        }
        static void Glove(Transform on, Hold h, float scale, Quaternion pose)
        {
            var g = Refs.Make("Grip", Vector3.zero, default, on).transform;
            g.localPosition = h.p;
            g.localRotation = Quaternion.LookRotation(-Vector3.ProjectOnPlane(Quaternion.Inverse(pose) * h.arm, h.axis), h.axis);
            g.localScale = Vector3.one * (h.s * .8f / scale);
        }
        static void Dress(Transform t)
        {
            foreach (var r in t.GetComponentsInChildren<Renderer>())
            {
                r.gameObject.layer = 2;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            }
        }

        // ---- the key in the left hand -----------------------------------------------------
        Transform keyHand;
        float keyT, keyUp;
        Gate[] gates;
        /// <summary>Hold the new key up for a moment.</summary>
        public void ShowKey(float sec) => keyT = sec;
        void KeyHand(float dt)
        {
            gates ??= FindObjectsByType<Gate>(FindObjectsSortMode.None);
            bool near = false;
            if (G.Keys > 0)
                foreach (var g in gates)
                    if (!g.Flag && G.HasKey(g.zone) && (g.transform.position - P.transform.position).sqrMagnitude < 81) near = true;
            keyT -= dt;
            keyUp = Mathf.MoveTowards(keyUp, near || keyT > 0 && G.Keys > 0 ? 1 : 0, dt * 2.6f);
            if (keyUp <= 0)
            {
                if (keyHand) Destroy(keyHand.gameObject);
                return;
            }
            if (!keyHand)
            {
                keyHand = new GameObject("KeyHand").transform;
                keyHand.SetParent(root, false);
                var k = Refs.Make("Key", Vector3.zero, default, keyHand).transform;
                k.localScale = Vector3.one * .34f;
                k.localPosition = new Vector3(0, -.02f, 0);
                k.localRotation = Quaternion.Euler(0, 70, 0);
                Glove(keyHand, new Hold(new Vector3(0, .02f, 0), Vector3.up, new Vector3(-.35f, 0, -1), .8f), 1, Quaternion.identity);
                Dress(keyHand);
            }
            float e = Cine.Ease(keyUp), t = Time.time;
            keyHand.localPosition = new Vector3(-.31f, -.37f - (1 - e) * .5f + Mathf.Sin(t * 1.5f) * .006f, .62f);
            keyHand.localRotation = Quaternion.Euler(-12, 24 + Mathf.Sin(t * 1.1f) * 4, 6);
        }

        void Update()
        {
            if (!G || G.InMenu)
            {
                if (root) root.gameObject.SetActive(false);
                return;
            }
            if (G.Paused || !model) return;
            float dt = Mathf.Min(Time.deltaTime, .05f);
            bool show = !P.Holding && !P.HoldingBot && !P.Frozen && !Tractor.Riding;
            if (root.gameObject.activeSelf != show) root.gameObject.SetActive(show);
            if (!Tractor.Riding)
            {
                int s = PageSlot(In.Slot);
                if (s >= 0 && s < G.Tools.Count && s != Slot) Equip(s);
                int w = In.Scroll;
                if (w != 0 && G.Tools.Count > 1) Equip((Slot + w + G.Tools.Count) % G.Tools.Count);
            }
            cd -= dt;
            Charge(dt);
            if (Feel.Old) Animate(dt);
            B.Hot = -1;
            In.Friction = 1;
            Passive(dt, show);
            if (show) Act(dt);
            Cooldown01 = cd > 0 ? Mathf.Clamp01(cd / cdMax) : Empty01;
            // lane U: pose the tool after acting, so a swing leaves its rest pose on the frame of the click (it began a
            // frame late before) and the hit-stop below lands on the impact frame
            if (!Feel.Old) Animate(dt);
            KeyHand(dt);
        }
        void Act(float dt)
        {
            if (In.OnPad && P.Aim != null) In.Friction = .6f; // aim assist: the sight lingers on what E would use
            if (Tool == "Hand") Highlight();
            if (Held(dt)) return;
            if (In.Alt && cd <= 0 && Tool != "Hand")
            {
                if (GrabLoose(3.4f, 1.25f, 4 + G.Count("hmulti") * 3) > 0)
                {
                    Wait(1 / (G.Stat("hspeed") * Harvest));
                }
                return;
            }
            bool go = In.Fire && (In.FireDown || Tool != "Hand" && Tool != "Scythe" || G.Lv("hold") > 0 && Tool == "Hand" ||
                                  Tool == "Scythe" && G.Ability("Scythe"));
            if (Tool == "Vacuum")
            {
                Vacuum(go, dt);
                return;
            }
            if (go && cd <= 0) Fire();
        }
        // ---- impact: one moment where the tool meets the ground, the beets move, the sound and the jolt land ----
        /// <summary>How long a swing takes from click to settled.</summary>
        float SwingTime => Mathf.Clamp(cdMax * .95f, .12f, .55f);
        /// <summary>Where in the swing (0..1) the tool strikes. Round 4 struck as late as 0.19 s after the click on a
        /// slow pitchfork, and its dig landed at 0.13 s, before the tines got there; now each strikes at a fixed short
        /// time (the anticipation stays, it just doesn't keep the player waiting) and its effect waits for exactly that.</summary>
        float Peak(float old, float at) => Feel.Old ? old : Mathf.Min(old, at / SwingTime);
        float stop;
        /// <summary>The impact frame: with beets popped the swing holds on its contact pose for a few frames (a hit-stop on
        /// the view model only: the world keeps time) and the view takes a directed jolt; a miss only jolts a little.</summary>
        void Punch(int n, float pitch, float yaw = 0)
        {
            if (Feel.Old) return;
            if (n > 0) stop = Mathf.Min(.03f + n * .004f, .07f);
            float k = n > 0 ? 1 : .4f;
            P.Kick(pitch * k, yaw * k);
        }
        /// <summary>Number keys pick from the page of ten the current tool is on; pressing the held tool's key again
        /// flips to the same place on the other page, so all twenty are two presses away at most.</summary>
        int PageSlot(int d)
        {
            if (d < 0 || In.Bot != null) return d;
            int page = Slot / 10, t = page * 10 + d;
            if (t == Slot) t = page == 0 ? d + 10 : d;
            return t < G.Tools.Count ? t : d;
        }
        float Harvest => G.Bonus("harvest");
        float Power => G.Bonus("power");
        void Wait(float t)
        {
            cd = cdMax = t;
            swing = 0;
        }

        // motion only: springs for the recoil, the look sway and the sprint, and the tool being put away
        Transform outgoing;
        float outT, rec, recV, sprint, sprintV;
        Vector2 swayV;
        void Animate(float dt)
        {
            raise = Mathf.MoveTowards(raise, 0, dt * 4);
            kick = Mathf.Lerp(kick, 0, dt * 9);
            if (stop > 0)
                stop -= dt;
            else
            {
                swing = Mathf.MoveTowards(swing, 1, dt / SwingTime);
                // the effect lands on the frame the pose reaches contact (a timer missed it by a frame or two)
                if (pend != 0 && swing >= pendAt) Land();
            }
            // the tool trails the look and swings past when the turn stops
            var l = In.Look / Mathf.Max(dt * 60, .25f);
            Vector2 st = Vector2.ClampMagnitude(l, 6);
            Motion.Spring(ref sway.x, ref swayV.x, st.x, 3.2f, .42f, dt);
            Motion.Spring(ref sway.y, ref swayV.y, st.y, 3.2f, .42f, dt);
            // recoil kicks back and bounces through rest
            Motion.Spring(ref rec, ref recV, kick, 5.5f, .32f, dt);
            Motion.Spring(ref sprint, ref sprintV, In.Sprint && P.Walk > .8f && P.Grounded ? 1 : 0, 2.2f, .7f, dt);
            if (outgoing)
            {
                outT += dt / .18f;
                outgoing.localPosition += new Vector3(.4f, -2.6f, -.3f) * dt;
                outgoing.localRotation *= Quaternion.Euler(-160 * dt, 0, 120 * dt);
                if (outT >= 1)
                {
                    Destroy(outgoing.gameObject);
                    outgoing = null;
                }
            }
            // a swing winds up, strikes and follows through
            float k = Motion.Strike(swing, Tool == "Hand" ? Peak(.32f, .05f) : .32f);
            var o = poses[Tool];
            Vector3 p = o.p, r = o.r;
            switch (Tool)
            {
            case "Hand":
                p += new Vector3(-.10f, -.02f - .16f * k, .26f * k);
                r += new Vector3(38 * k, 0, 10 * k);
                break;
            case "Pitchfork":
            {
                float a = Motion.Strike(swing, Peak(.35f, .1f));
                p += new Vector3(-.10f * a, .04f + .02f * a, .50f * a);
                r += new Vector3(50 * a, 0, 0);
                break;
            }
            case "Rake":
            {
                float a = Motion.Strike(swing, Peak(.25f, .09f));
                p += new Vector3(-.05f, -.06f * a, .55f * a);
                r += new Vector3(44 * a, 0, 0);
                break;
            }
            case "Boomerang":
                p.y -= away > 0 ? 1 : 0;
                r.x -= 50 * k;
                break;
            case "Beacon":
                p += new Vector3(0, -.2f, .3f) * k;
                break;
            case "Airstrike":
                p += new Vector3(-.1f, .12f, -.05f) * k;
                break;
            default:
                AnimateNew(ref p, ref r, k, dt);
                break;
            }
            p.z -= rec * .16f;
            p.y += rec * .015f;
            r.x -= rec * 9;
            r.y += rec * 2.5f;
            float t = Time.time, w = P.Walk;
            // coming up out of the holster: rises past its pose with a twist and settles
            float e = 1 - Motion.Back(1 - raise, 1.4f);
            r += new Vector3(30, 0, -22) * e;
            // breathing at rest; in step with the footsteps when walking; dips on a landing; lags a jump
            float still = 1 - w, u = P.Stride;
            p += new Vector3(Mathf.Sin(t * .8f) * .003f * still + Mathf.Sin(Mathf.PI * u) * .012f * w - sway.x * .004f,
                             Mathf.Sin(t * 1.6f) * .004f * still - .5f * (1 + Mathf.Cos(Mathf.PI * 2 * u)) * .016f * w -
                                 sway.y * .004f - e * .5f + P.Dip * .45f - Mathf.Clamp(P.Vy * .004f, -.03f, .03f),
                             0);
            r += new Vector3(Mathf.Sin(t * 1.6f) * .6f * still - P.Dip * 25, Mathf.Sin(Mathf.PI * u) * 1.5f * w, Mathf.Sin(t * .8f) * .5f * still);
            // sprinting: tipped down and to the side
            p += new Vector3(-.03f, -.04f, -.02f) * sprint;
            r += new Vector3(14, -12, 10) * sprint;
            model.localPosition = p;
            model.localRotation = Quaternion.Euler(r) * Quaternion.identity;
            root.localRotation = Quaternion.Euler(sway.y * .5f, -sway.x * .6f, 0);
            if (drum) drum.localRotation = Quaternion.Slerp(drum.localRotation, Quaternion.Euler(0, 0, drumTurn), dt * 12);
            if (fan) fan.Rotate(0, 0, fanSpin * dt * 2400, Space.Self);
        }
        float drumTurn, fanSpin;
        Transform fan;

        // ---- hand -----------------------------------------------------------------
        void Highlight()
        {
            Vector3 a = P.GroundAim(3.6f);
            if ((a - P.transform.position).sqrMagnitude > 14 * Pickups.Size * Pickups.Size) return;
            // aim assist: on a controller the hand catches the beet nearest the sight from further off
            int i = B.Nearest(a, In.OnPad ? 1.6f : 1.1f, BeetWorld.OnlyPlanted | 1 << (int)BeetState.Loose);
            B.Hot = i;
            if (i >= 0 && B.State[i] == BeetState.Planted) Hud.I.Grip = B.Grip01(i);
        }
        int GrabLoose(float reach, float r, int max)
        {
            if (G.Room <= 0 && !G.Ability("Body"))
            {
                G.BagFull();
                return 0;
            }
            B.Query(P.GroundAim(reach), r, BeetWorld.AnyLoose, hit, 200);
            int n = 0;
            foreach (int i in hit)
            {
                if (n >= max) break;
                if (!B.IsHoming(i) && G.Take(i, P.bag)) n++;
            }
            if (n > 0) Sfx.Play("pick", .5f);
            return n;
        }

        void Fire()
        {
            switch (Tool)
            {
            case "Hand":
                HandPull();
                break;
            case "Pitchfork":
                Fork();
                break;
            case "Rake":
                Rake();
                break;
            case "Launcher":
                Launch();
                break;
            case "Boomerang":
                if (away == 0)
                {
                    Wait(G.Stat("bspeed") / Harvest);
                    int n = G.Ability("Boomerang") ? 3 : 1;
                    away = n;
                    for (int i = 0; i < n; i++) Boomerang.Throw(P, (i - (n - 1) * .5f) * 22, () => away--);
                    Sfx.Play("throw");
                    if (!Feel.Old) P.Kick(.35f, -.5f);
                }
                break;
            case "Airstrike":
                Strike();
                break;
            case "Beacon":
                PlaceBeacon();
                break;
            default:
                FireNew();
                break;
            }
        }
        readonly BeetWorld.NearFirst near = new BeetWorld.NearFirst();
        void HandPull()
        {
            Wait(1 / (G.Stat("hspeed") * Harvest));
            int m = G.Count("hmulti");
            if (B.Hot < 0) return;
            Vector3 a = B.Pos[B.Hot];
            if (B.State[B.Hot] == BeetState.Loose)
            {
                B.Query(a, 1.1f + m * .1f, BeetWorld.AnyLoose, hit, 80);
                int n = 0;
                foreach (int i in hit)
                    if (n < 4 + m * 3 && !B.IsHoming(i) && G.Take(i, P.bag)) n++;
                if (n > 0) Sfx.Play("pick", .6f);
                return;
            }
            if (G.Room <= 0 && !G.Ability("Body"))
            {
                G.BagFull();
                return;
            }
            B.Query(a, .5f + m * .22f, BeetWorld.OnlyPlanted, hit, 60);
            near.At(B.Pos, a); // lane X: a kept comparer (the lambda over a was garbage on every pull)
            // lane Z: only the nearest m come first (Mono's List.Sort still made garbage on every pull, with a kept comparer)
            for (int k = 0, top = Mathf.Min(m, hit.Count); k < top; k++)
            {
                int best = k;
                for (int j = k + 1; j < hit.Count; j++)
                    if (near.Compare(hit[j], hit[best]) < 0) best = j;
                (hit[k], hit[best]) = (hit[best], hit[k]);
            }
            bool any = false;
            for (int k = 0; k < Mathf.Min(m, hit.Count); k++)
            {
                int i = hit[k];
                if (B.Pull(i, G.Stat("hpower") * Power, Vector3.up * 3))
                {
                    any = true;
                    Fx.Dirt(B.Pos[i], 9);
                    G.Take(i, P.bag);
                    if (Random.value * 100 < G.Stat("luck"))
                    {
                        G.Earn(1);
                        Fx.Coins(B.Pos[i], 3);
                        Sfx.Play("coin", .6f);
                    }
                }
                else
                    Fx.Dirt(B.Pos[i], 2);
            }
            if (any && G.Ability("Hand"))
            {
                B.Explode(a, 1.5f, G.Stat("hpower") * 2, .6f);
                Fx.Dust(a, 5);
            }
            Sfx.Play(any ? "pop" : "tug", any ? .8f : .45f);
            Punch(any ? 1 : 0, .55f);
        }

        // ---- pitchfork and rake -------------------------------------------------------
        void Fork()
        {
            Wait(1 / (G.Stat("pfspeed") * Harvest));
            if (!Feel.Old) Sfx.Play("whoosh", .16f);
            if (Feel.Old)
                StartCoroutine(Stab(Mathf.Min(.13f, cdMax * .3f)));
            else
                Pend(1, Peak(.35f, .1f));
        }
        IEnumerator Stab(float wait)
        {
            if (wait > 0) yield return new WaitForSeconds(wait);
            Vector3 f = P.transform.forward, a = P.GroundAim(2.6f), me = P.transform.position;
            a.y = me.y;
            if ((a - me).magnitude < .5f) a = me + f * .5f;
            float L = G.Stat("pflen"), W = G.Stat("pfwidth"), pw = G.Stat("pfpower") * Power;
            Sfx.Play("stab", .6f);
            int n = Dig(a + f * (L * .5f - .5f), f, W, L, pw);
            DigAt(a + f * (L * .5f - .5f), Mathf.Max(W, L) * .5f);
            P.Shake(Feel.Old ? n > 0 ? .16f : .08f : n > 0 ? .1f : .05f);
            Punch(n, 1.1f);
            if (!G.Ability("Pitchfork")) yield break;
            for (int k = 1; k <= 6; k++)
            {
                yield return new WaitForSeconds(.05f);
                Vector3 q = a + f * (L * .5f + k * 1.1f);
                if (G.W.Blocked(q.x, q.z)) break;
                Dig(q, f, W * .8f, 1.2f, pw * .6f);
            }
        }
        int Dig(Vector3 c, Vector3 f, float w, float l, float power)
        {
            c.y = G.W.Height(c.x, c.z);
            Vector3 r = new Vector3(f.z, 0, -f.x);
            B.Query(c, new Vector2(w, l).magnitude * .5f + .9f, BeetWorld.OnlyPlanted, hit);
            int n = 0, fx = 0;
            foreach (int i in hit)
            {
                Vector3 d = B.Pos[i] - c;
                if (Mathf.Abs(Vector3.Dot(d, r)) > w * .5f || Mathf.Abs(Vector3.Dot(d, f)) > l * .5f) continue;
                if (B.Pull(i, power, Vector3.up * Random.Range(2.4f, 4f) + Random.insideUnitSphere * .8f))
                {
                    n++;
                    if (fx++ < 10) Fx.Dirt(B.Pos[i], 5);
                }
            }
            if (n == 0)
                Fx.Dirt(c, 5);
            else
                Sfx.Play("pop", .7f, c);
            Fx.Ring(c + Vector3.up * .05f, new Color(.6f, .48f, .35f, .45f), Mathf.Max(w, l) * .5f, false);
            return n;
        }
        int pend;
        float pendAt;
        /// <summary>Lane U: an effect waiting for the swing to reach contact (1 fork, 2 rake, 3 zap hoe).</summary>
        void Pend(int what, float peak)
        {
            pend = what;
            pendAt = peak;
        }
        void Land()
        {
            int w = pend;
            pend = 0;
            if (w == 1 && Tool == "Pitchfork") StartCoroutine(Stab(0));
            else if (w == 2 && Tool == "Rake") RakeHit();
            else if (w == 3 && Tool == "ZapHoe") StartCoroutine(ZapLand(null));
        }
        void Rake()
        {
            Wait(1 / (G.Stat("rkspeed") * Harvest));
            if (P.Pitch > 74)
            {
                P.Shake(1);
                P.Knock(-P.transform.forward * 4 + Vector3.up * 3);
                Sfx.Play("bonk");
                G.Achieve("rake");
                return;
            }
            if (Feel.Old)
            {
                RakeHit();
                return;
            }
            // the tines reach the beets at the strike of the swing, so that is when they move
            Sfx.Play("whoosh", .14f);
            Pend(2, Peak(.25f, .09f));
        }
        void RakeHit()
        {
            Vector3 me = P.transform.position, f = P.transform.forward, r = P.transform.right;
            float L = G.Stat("rklen"), W = G.Stat("rkwidth");
            B.Query(me + f * L * .5f, L * .5f + W * .5f, BeetWorld.AnyLoose, hit);
            int n = 0;
            foreach (int i in hit)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - me;
                float z = Vector3.Dot(d, f), x = Vector3.Dot(d, r);
                if (z < .9f || z > L + .4f || Mathf.Abs(x) > W * .5f) continue;
                n++;
                if (G.Ability("Rake") && G.Room > 0)
                {
                    G.Take(i, P.bag);
                    continue;
                }
                Vector3 to = me + f * 1.15f - B.Pos[i];
                to.y = 0;
                B.Shove(i, to.normalized * Mathf.Min(G.Stat("rkpull") * 1.5f, to.magnitude * 2.6f) + Vector3.up * 1.1f);
            }
            Sfx.Play("rake", .6f);
            Fx.Dust(me + f * 1.8f, 3);
            Fx.Clippings(me + f * 1.8f + Vector3.up * .2f, 3);
            if (n > 0) P.Shake(Feel.Old ? .08f : .05f);
            Punch(n, .5f);
        }

        // ---- vacuum ------------------------------------------------------------------------
        float spinUp;
        void Vacuum(bool on, float dt)
        {
            spinUp = Mathf.MoveTowards(spinUp, on ? 1 : 0, dt * (on ? 4 : 2));
            Sfx.Loop("vacuum", spinUp * .4f, .6f + spinUp * .5f);
            if (!on) return;
            kick = Mathf.Max(kick, .15f + Mathf.PerlinNoise(Time.time * 20, 0) * .1f);
            float R = G.Stat("vrad"), D = G.Stat("vrange");
            Vector3 o = P.transform.position + Vector3.up * .2f, f = P.cam.transform.forward;
            Vector3 a = P.GroundAim(D);
            Vector3 c = Vector3.Lerp(o, a, .62f);
            float half = (a - o).magnitude * .5f + R;
            if (Random.value < dt * 30)
                Fx.Swirl(Vector3.Lerp(a, P.bag.position, Random.value * .5f) + Random.insideUnitSphere * .3f,
                         new Color(1, 1, 1, .35f));
            if (Random.value < dt * 24) Fx.Gust(a + Random.insideUnitSphere * R, (o - a).normalized * 7);
            if (G.Room <= 0 && !G.Ability("Body"))
            {
                G.BagFull();
                return;
            }
            B.Query(c, half, G.Ability("Vacuum") ? BeetWorld.AnyLoose | BeetWorld.OnlyPlanted : BeetWorld.AnyLoose, hit);
            vacCarry = Mathf.Min(vacCarry + G.Stat("vcount") * Harvest * dt, 20);
            Vector3 dir = (a - o);
            float len = Mathf.Max(dir.magnitude, .1f);
            dir /= len;
            bool tough = !Feel.Old, room = true;
            tugs.Clear();
            for (int k = 0; k < hit.Count && (tough || vacCarry >= 1); k++)
            {
                int i = hit[k];
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - o;
                float t = Vector3.Dot(d, dir);
                if (t < -.4f || t > len + R) continue;
                if ((d - dir * t).magnitude > R * Mathf.Lerp(.7f, 1.1f, t / len)) continue;
                if (tough && B.State[i] == BeetState.Planted)
                {
                    if (tugs.Count < 12) tugs.Add(i);
                    continue;
                }
                if (!room || vacCarry < 1) continue;
                if (!G.Take(i, P.bag))
                {
                    room = false;
                    continue;
                }
                vacCarry--;
                Sfx.Play("suck", .35f);
                if (B.State[i] == BeetState.Planted) Fx.Dirt(B.Pos[i], 4);
            }
            // Turbo Motor (lane U): planted beets in the nozzle are tugged against their grip like every other tool's, by
            // the vacuum's throughput spent as pulling power (TurboTug per beet a second, shared among up to 12 at once),
            // so a tough land's beets come up slower. Before, it swallowed them whole at any toughness (the Underroot
            // took the bot 8 minutes). Popped beets fly loose and the nozzle takes them as usual.
            if (tugs.Count > 0)
            {
                float pw = G.Stat("vcount") * Harvest * Power * TurboTug * dt / tugs.Count;
                int popped = 0;
                foreach (int i in tugs)
                {
                    Vector3 to = o - B.Pos[i];
                    if (B.Pull(i, pw, to.normalized * 3 + Vector3.up * 2.6f))
                    {
                        popped++;
                        Fx.Dirt(B.Pos[i], 4);
                    }
                }
                if (popped > 0) Sfx.Play("pop", .4f, a);
            }
        }
        readonly List<int> tugs = new List<int>(12);
        /// <summary>Turbo Motor's pulling power per beet of throughput (FarmBot's <c>-turbo</c> sets it for pacing runs).</summary>
        public static float TurboTug = 40;

        // ---- launcher, airstrike, beacon ------------------------------------------------------
        void Launch()
        {
            Wait(1 / (G.Stat("lrate") * Harvest));
            kick = 1;
            drumTurn += 60;
            Sfx.Play("launch");
            P.Shake(Feel.Old ? .2f : .12f);
            if (!Feel.Old) P.Kick(-1.3f, Random.Range(-.3f, .3f)); // recoil: the view jumps up and springs back
            var c = P.cam.transform;
            Fx.Muzzle(c.position + c.forward * .9f + c.right * .18f - c.up * .14f, c.forward, new Color(1, .6f, .3f));
            Grenade.Fire(c.position + c.forward * .7f + c.right * .18f - c.up * .14f,
                         c.forward * G.Stat("ldist") + Vector3.up * 1.5f + P.Vel * .4f, G.Stat("lrad"), G.Stat("lpower") * Power,
                         G.Ability("Launcher") ? 5 : 0);
        }
        void Strike()
        {
            Vector3 a = P.GroundAim(90);
            if (a.y < .4f && a.y > -15)
            {
                Hud.I.Toast("Aim at solid ground");
                Wait(.4f);
                return;
            }
            if (P.transform.position.y < -15)
            {
                Hud.I.Toast("No signal down here");
                Wait(.6f);
                return;
            }
            Wait(G.Stat("acool"));
            Sfx.Play("radio");
            Airstrike.Call(a, P.transform.forward);
            G.Achieve("strike");
        }
        void PlaceBeacon()
        {
            Wait(.8f);
            Vector3 a = P.GroundAim(5);
            if (G.W.Blocked(a.x, a.z))
            {
                Hud.I.Toast("Robots can't get there");
                return;
            }
            if (!beacon) beacon = Refs.Make("Beacon", a).transform;
            beacon.position = a;
            beacon.localScale = Vector3.one;
            Sfx.Play("beacon", 1, a);
            Fx.Sparkle(a + Vector3.up, new Color(.4f, 1, .9f), 24);
            Fx.Pillar(a, new Color(.4f, 1, .9f), 14, 1.3f);
            Robot.CallTo(beacon, G.Count("bnum"));
        }
        public void ClearBeacon()
        {
            if (beacon) Destroy(beacon.gameObject);
            beacon = null;
        }
    }

    public static class Parts
    {
        /// <summary>Find a model part by name; Blender may have added a numeric suffix.
        /// Lane Z: every name read is a new string, and a tool switch looked up a few parts in a model of dozens; where a
        /// part was found under a model of the same name, it is looked for at the same place first (one name read).</summary>
        public static Transform Find(Transform t, string n)
        {
            var key = (t.name, n);
            if (seen.TryGetValue(key, out var path))
            {
                var c = t;
                for (int i = 0; i < path.Length && c; i++) c = path[i] < c.childCount ? c.GetChild(path[i]) : null;
                if (c && Is(c.name, n)) return c;
            }
            t.GetComponentsInChildren(true, buf);
            Transform hit = null;
            foreach (var c in buf)
                if (Is(c.name, n))
                {
                    hit = c;
                    break;
                }
            buf.Clear();
            if (hit)
            {
                int d = 0;
                for (var c = hit; c != t; c = c.parent) d++;
                var at = new int[d];
                for (var c = hit; c != t; c = c.parent) at[--d] = c.GetSiblingIndex();
                seen[key] = at;
            }
            return hit;
        }
        static bool Is(string c, string n) =>
            c == n || c.Length > n.Length && (c.StartsWith(n, System.StringComparison.Ordinal) && (c[n.Length] == '.' || c[n.Length] == ' ') ||
                                              c[c.Length - n.Length - 1] == '_' && c.EndsWith(n, System.StringComparison.Ordinal));
        static readonly List<Transform> buf = new List<Transform>();
        static readonly Dictionary<(string, string), int[]> seen = new Dictionary<(string, string), int[]>();
    }
}
