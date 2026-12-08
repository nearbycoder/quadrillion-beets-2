using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>
    /// One of the cast. Press E to talk. All their motion is procedural: they breathe and shift their weight, glance
    /// about, turn to look at you (body first, then feet), track you with their eyes, blink, wave when you come over,
    /// act out each line (brows and gestures follow its mood), hop when greeted and dance at the party. Parts (Head,
    /// EyeL/R, BrowL/R, Mouth, ArmL/R) are all optional and all hang straight off the root, so whatever moves the Head
    /// (which is the whole body above the legs, pivot at the hips) carries the face and arms with it. Bolt is a robot:
    /// Screen, Wheel0-3 and Antenna instead of a face.
    /// A character can have several placements, each with a "when" condition, and appears at the first that holds;
    /// with only one, characters who travel (Trix) are moved instead.
    /// </summary>
    public class Npc : Interactable
    {
        public string id;
        /// <summary>Conditions, space separated, for this placement to be the one in use.</summary>
        public string when;
        public static readonly List<Npc> All = new List<Npc>();
        public bool Talking, Dancing;
        public bool News { get; private set; }
        Label nameTag;
        public string Name => Story.Who(id).name;
        public override float Range => 3.6f;
        public override string Prompt => Dancing ? null : "[E] Talk to " + Name;
        public override void Use() => Scenes.Converse(this);

        /// <summary>A part and its rest pose, posed each frame relative to the body.</summary>
        struct Bit
        {
            public Transform t;
            public Vector3 p, s;
            public Quaternion r;
            public Bit(Transform x)
            {
                t = x;
                p = x ? x.localPosition : Vector3.zero;
                r = x ? x.localRotation : Quaternion.identity;
                s = x ? x.localScale : Vector3.one;
            }
            /// <summary>Carried by the body (turned by q and squashed by sq about the hips), then its own offset.</summary>
            public void Pose(Vector3 hip, Quaternion q, Vector3 sq, Vector3 dp, Quaternion dr, Vector3 ds)
            {
                if (!t) return;
                t.localPosition = hip + q * (Vector3.Scale(sq, p - hip) + dp);
                t.localRotation = q * r * dr;
                t.localScale = Vector3.Scale(Vector3.Scale(s, sq), ds);
            }
        }
        Bit head, mouth, eyeL, eyeR, browL, browR, armL, armR, antenna;
        Transform[] wheels;
        Material screen;
        bool bot;
        Vector3 home, hip;
        Quaternion rot0;
        float yaw, yaw0, phase, flap, scale0 = 1, partyY, face = .2f;
        int style;

        void Awake()
        {
            All.Add(this);
            head = new Bit(Part("Head"));
            mouth = new Bit(Part("Mouth"));
            eyeL = new Bit(Part("EyeL"));
            eyeR = new Bit(Part("EyeR"));
            browL = new Bit(Part("BrowL"));
            browR = new Bit(Part("BrowR"));
            armL = new Bit(Part("ArmL"));
            armR = new Bit(Part("ArmR"));
            antenna = new Bit(Part("Antenna"));
            hip = head.t ? head.p : Vector3.zero;
            if (eyeL.t && eyeR.t) face = Mathf.Clamp(Vector3.Distance(eyeL.p, eyeR.p), .08f, .6f);
            var sc = Part("Screen");
            faceT = sc;
            if (sc && sc.TryGetComponent(out Renderer r)) screen = r.material;
            bot = !head.t && sc;
            // cheeks and eyes: Character.shader reads _Blush and _Shine per character (see Looks)
            if (!bot)
            {
                var rs = new List<Renderer>();
                foreach (var nm in new[] { "Head", "EyeL", "EyeR" })
                    if (Part(nm) is Transform pt && pt.TryGetComponent(out Renderer pr)) rs.Add(pr);
                looks = rs.ToArray();
            }
            var ws = new List<Transform>();
            for (int i = 0; i < 4; i++)
                if (Part("Wheel" + i) is Transform w) ws.Add(w);
            wheels = ws.ToArray();
            wheel0 = new Quaternion[wheels.Length];
            for (int i = 0; i < wheels.Length; i++) wheel0[i] = wheels[i].localRotation;
            home = transform.position;
            rot0 = transform.rotation;
            yaw = yaw0 = transform.eulerAngles.y;
            phase = Random.value * 10;
            blinkT = Random.Range(1f, 4f);
            glanceT = Random.Range(1f, 4f);
            style = id == null ? 0 : (id.Length * 7 + id[0]) % 3;
            // something for the player's aim to hit, if the scene builder gave it nothing
            if (!GetComponentInChildren<Collider>())
            {
                var c = gameObject.AddComponent<CapsuleCollider>();
                c.center = new Vector3(0, .8f, 0);
                c.height = 1.6f;
                c.radius = .45f;
            }
        }
        void OnDestroy()
        {
            All.Remove(this);
            nameTag?.RemoveFromHierarchy();
        }
        /// <summary>Where to look when talking to them: between the eyes (the Head part pivots at the hips), or
        /// Bolt's screen.</summary>
        public Vector3 Head => eyeL.t && eyeR.t ? (eyeL.t.position + eyeR.t.position) * .5f
                               : faceT ? faceT.position
                               : head.t ? head.t.position + Vector3.up * .5f * transform.lossyScale.y
                                        : transform.position + Vector3.up * 1.2f;
        Transform faceT;
        public Vector3 Home => home;
        /// <summary>A happy hop: crouch, spring up, land with a squash.</summary>
        public void Hop()
        {
            hopT = 0;
            landed = false;
        }
        /// <summary>Stand somewhere else (the ending's party, or Trix moving on).</summary>
        public void Put(Vector3 p, float faceYaw)
        {
            transform.position = p;
            yaw = yaw0 = faceYaw;
            transform.rotation = Quaternion.Euler(0, yaw, 0);
        }
        public void GoHome()
        {
            Dancing = false;
            partyY = 0;
            transform.SetPositionAndRotation(home, rot0);
            yaw = yaw0 = rot0.eulerAngles.y;
        }

        // ---- motion state ----------------------------------------------------------------------------------
        // body: pitch (lean forward +), twist (yaw about the hips), roll (lean to its left +), as springs
        Vector3 body, bodyV;
        float sq = 1, sqV, hang, hangV, hopT = -1, air, blink, blinkT, blink2, glanceT, glanceYaw, glancePitch;
        float wave = -1, greetCD, spin = -1, twistWas, roll, ant1, ant1V, ant2, ant2V, eyeYaw, eyePitch;
        Vector3 browNow, browV, lastPos;
        Vector2 armLNow, armRNow, armLV, armRV; // (side raise, forward) degrees
        Quaternion[] wheel0;
        bool landed, away = true;
        // the line being acted out
        Line line;
        int mood, gesture, beat;
        float gestT, moodT;

        void Update()
        {
            var G = Game.I;
            if (G == null || G.InMenu) return;
            var cam = G.Player.cam.transform;
            Vector3 me = G.Player.transform.position, p = transform.position;
            float d2 = (me - p).sqrMagnitude;
            // how near the view is: the camera (a cutscene's, or the trailer camera, which parks the player out of the
            // picture) can be close to someone the player is far from
            float v2 = Mathf.Min(d2, (cam.position - p).sqrMagnitude);
            if (v2 > 70 * 70 && !Dancing && !Talking) return;
            float dt = Mathf.Min(Time.deltaTime, .05f), t = Time.time + phase;
            bool near = d2 < 9 * 9;

            // ---- the line they are saying, and its mood
            var cur = TalkBox.Current;
            if (Talking && cur != null && cur.who == id && cur != line)
            {
                line = cur;
                mood = Mood(cur.text);
                gesture = Gesture(mood, beat++);
                gestT = 0;
                moodT = 2.5f;
                bodyV.x -= 9; // a little nod into each new line
                if (mood == 5) sqV += 1.2f;
            }
            if (!Talking && (moodT -= dt) < 0) mood = 0;
            gestT += dt;
            // the player says something to us: listen with the head on one side
            bool listen = cur != null && cur.who == "you" && d2 < 6 * 6 && line != null && moodT > -4;

            // ---- say hello when the player walks up
            if (d2 > 13 * 13) away = true;
            greetCD -= dt;
            if (away && near && d2 > 2.5f * 2.5f && !Talking && !Dancing && greetCD < 0 && !Story.Busy)
            {
                wave = 0;
                greetCD = 25;
                away = false;
            }
            else if (near) away = false;

            // ---- turn to the player when close, back to where they were facing when not; the body leads the feet
            float want = yaw0;
            Vector3 look = cam.position;
            if (Dancing)
                want = Quaternion.LookRotation(Flat(cam.position - p)).eulerAngles.y + (style == 2 ? 0 : Mathf.Sin(t * 2.6f) * 25);
            else if (near || Talking)
                want = Quaternion.LookRotation(Flat(me - p)).eulerAngles.y;
            float before = yaw;
            yaw = Mathf.MoveTowardsAngle(yaw, want, dt * (Dancing ? 400 : 120) * Mathf.Clamp01(Mathf.Abs(Mathf.DeltaAngle(yaw, want)) / 30 + .15f));
            float turning = Mathf.DeltaAngle(before, yaw) / Mathf.Max(dt, 1e-4f);
            // glance about when nobody is near
            if ((glanceT -= dt) < 0)
            {
                glanceT = Random.Range(2.2f, 6f);
                bool back = Random.value < .4f;
                glanceYaw = back ? 0 : Random.Range(-32f, 32f);
                glancePitch = back ? 0 : Random.Range(-7f, 4f);
            }
            bool watch = near || Talking || listen || Dancing;
            float lookYaw = watch ? Mathf.Clamp(Mathf.DeltaAngle(yaw, Quaternion.LookRotation(Flat(look - p)).eulerAngles.y), -35, 35) : glanceYaw;
            if (Mathf.Abs(lookYaw - twistWas) > 22) BlinkNow(); // people blink as they look somewhere new
            twistWas = lookYaw;

            // ---- body springs: breathing, weight shift, look, gestures
            float breath = Mathf.Sin(t * 1.75f);
            Vector3 bodyT = new Vector3(watch ? -2 : glancePitch * .5f, lookYaw * (bot ? 0 : .8f),
                                        Mathf.Sin(t * .37f) * 1.6f + Mathf.Sin(t * .91f) * .6f);
            float sqT = 1 + breath * .012f;
            if (Talking)
            {
                bodyT.x += 2 + flap * 2.5f;
                sqT += flap * .02f;
            }
            if (listen) bodyT.z += 6;
            if (mood == 2) bodyT.z += Talking ? 5 : 0;
            if (mood == 4) bodyT.x += 4;
            if (mood == 3) bodyT.x += 3;
            if (mood == 1 || mood == 5) bodyT.x -= 3;
            // little steps while turning on the spot
            float shuffle = !bot && Mathf.Abs(turning) > 35 ? Mathf.Abs(Mathf.Sin(t * 15)) * .022f : 0;

            // ---- hop: crouch, spring, land
            air = 0;
            if (hopT >= 0)
            {
                hopT += dt / .8f;
                if (hopT < .22f)
                    sqT = .84f;
                else if (hopT < .78f)
                {
                    float a = (hopT - .22f) / .56f;
                    air = Mathf.Sin(a * Mathf.PI) * .34f;
                    sqT = 1.1f - a * .14f;
                }
                else if (!landed)
                {
                    landed = true;
                    sqV -= 2.6f;
                }
                if (hopT >= 1) hopT = -1;
            }

            // ---- dance
            float danceY = 0;
            Vector2 aL = Vector2.zero, aR = Vector2.zero; // arm targets: (raise, forward)
            if (Dancing)
            {
                float b = t * 5.2f, beat01 = Mathf.Abs(Mathf.Sin(b));
                switch (style)
                {
                case 0: // bounce and pump
                    danceY = beat01 * .3f;
                    bodyT += new Vector3(-4, Mathf.Sin(b) * 10, Mathf.Sin(b) * 8);
                    aL = new Vector2(70 + Mathf.Sin(b) * 50, -30);
                    aR = new Vector2(70 - Mathf.Sin(b) * 50, -30);
                    sqT = 1 + (beat01 - .5f) * .12f;
                    break;
                case 1: // hands in the air, swaying
                    danceY = beat01 * .16f;
                    bodyT += new Vector3(0, Mathf.Sin(b * .5f) * 20, Mathf.Sin(b * .5f) * 14);
                    aL = new Vector2(150 + Mathf.Sin(b * 2) * 18, -10);
                    aR = new Vector2(150 - Mathf.Sin(b * 2) * 18, -10);
                    sqT = 1 + (beat01 - .5f) * .08f;
                    break;
                default: // the twist, with a spin every few bars
                    danceY = beat01 * .2f;
                    bodyT += new Vector3(-3, Mathf.Sin(b) * 32, 0);
                    aL = new Vector2(85, -40 + Mathf.Sin(b) * 40);
                    aR = new Vector2(85, -40 - Mathf.Sin(b) * 40);
                    if (spin < 0 && Mathf.Repeat(t, 7) < dt) spin = 0;
                    break;
                }
            }
            if (spin >= 0)
            {
                spin += dt / .7f;
                danceY += Mathf.Sin(Mathf.Min(spin, 1) * Mathf.PI) * .25f;
                if (spin >= 1) spin = -1;
            }

            // ---- arms: wave hello, act out the line, or hang and breathe
            if (!Dancing)
            {
                aL = aR = new Vector2(breath * 2.5f, 0);
                if (Talking || moodT > 0)
                {
                    float e = Mathf.Clamp01(gestT / .25f) * Mathf.Clamp01((2.2f - gestT) / .6f), k = e + flap * .35f;
                    switch (gesture)
                    {
                    case 0: aR += new Vector2(28, -50) * k; break;                          // beat, right
                    case 1: aL += new Vector2(28, -50) * k; break;                          // beat, left
                    case 2: aL += new Vector2(60, -30) * k; aR += new Vector2(60, -30) * k; break; // arms open
                    case 3: aL += new Vector2(35, -28) * k; aR += new Vector2(35, -28) * k; bodyT.z += 4 * e; break; // shrug
                    case 4: aR += new Vector2(12, -82) * k; break;                          // point
                    case 5: aL += new Vector2(-12, -38) * k; aR += new Vector2(-12, -38) * k; break; // hands together
                    }
                    if (Talking) // keep the hands busy with the words
                    {
                        aL.x += flap * 8;
                        aR.x += flap * 10;
                    }
                }
                if (wave >= 0)
                {
                    wave += dt / 1.9f;
                    float e = Mathf.Clamp01(wave / .18f) * Mathf.Clamp01((1 - wave) / .2f);
                    aR = Vector2.Lerp(aR, new Vector2(128 + Mathf.Sin(wave * 40) * 22, -18), e);
                    bodyT.z -= 5 * e;
                    bodyT.x -= 3 * e;
                    if (wave >= 1) wave = -1;
                }
                // arms fly up a little in a hop
                aL.x += air * 120;
                aR.x += air * 120;
            }
            Motion.Spring(ref body, ref bodyV, bodyT, Dancing ? 3.2f : 1.8f, .45f, dt);
            Motion.Spring(ref sq, ref sqV, sqT, 3.6f, .32f, dt);
            Motion.Spring(ref hang, ref hangV, body.z * .3f, 1.3f, .25f, dt);
            Motion.Spring(ref armLNow.x, ref armLV.x, aL.x, 2.6f, .5f, dt);
            Motion.Spring(ref armLNow.y, ref armLV.y, aL.y, 2.6f, .5f, dt);
            Motion.Spring(ref armRNow.x, ref armRV.x, aR.x, wave >= 0 ? 4 : 2.6f, .5f, dt);
            Motion.Spring(ref armRNow.y, ref armRV.y, aR.y, 2.6f, .5f, dt);

            // ---- the root: feet stay down except to hop and dance
            transform.position = new Vector3(p.x, home.y + air + shuffle + (Dancing ? partyY + danceY : 0), p.z);
            float spun = spin >= 0 ? Cine.Ease(spin) * 360 : 0;
            if (bot)
            {
                transform.rotation = Quaternion.Euler(body.x * .6f, yaw + spun + body.y * .5f, body.z * .8f);
                transform.localScale = Motion.Squash(sq) * scale0;
            }
            else
            {
                transform.rotation = Quaternion.Euler(0, yaw + spun, 0);
                transform.localScale = Vector3.one * scale0;
            }

            // ---- the body above the hips, and everything on it
            Quaternion q = bot ? Quaternion.identity : Quaternion.Euler(body.x, body.y, body.z);
            Vector3 S = bot ? Vector3.one : Motion.Squash(sq);
            head.Pose(hip, q, S, Vector3.zero, Quaternion.identity, Vector3.one);
            float hangZ = (hang - body.z) * .8f; // arms hang a beat behind the body
            float aSign = bot ? 0 : 1;
            armL.Pose(hip, q, S, Vector3.zero, bot ? Quaternion.Euler(-armLNow.x * .8f + armLNow.y * .4f, 0, 0)
                                                     : Quaternion.Euler(armLNow.y, 0, -armLNow.x + hangZ * aSign), Vector3.one);
            armR.Pose(hip, q, S, Vector3.zero, bot ? Quaternion.Euler(-armRNow.x * .8f + armRNow.y * .4f, 0, 0)
                                                     : Quaternion.Euler(armRNow.y, 0, armRNow.x + hangZ * aSign), Vector3.one);
            if (v2 > 35 * 35 && !Talking)
            {
                // the face is too small to animate from here, but it still rides on the body: left where it was, the eyes,
                // brows and mouth hung in the air while the body breathed, swayed and turned under them
                eyeL.Pose(hip, q, S, Vector3.zero, Quaternion.identity, Vector3.one);
                eyeR.Pose(hip, q, S, Vector3.zero, Quaternion.identity, Vector3.one);
                browL.Pose(hip, q, S, Vector3.zero, Quaternion.identity, Vector3.one);
                browR.Pose(hip, q, S, Vector3.zero, Quaternion.identity, Vector3.one);
                mouth.Pose(hip, q, S, Vector3.zero, Quaternion.identity, new Vector3(1, .4f, 1)); // the resting smile, as below
                return;
            }

            // blink, sometimes twice, slower when sad
            if ((blinkT -= dt) < 0)
            {
                BlinkNow();
                blinkT = Random.Range(1.8f, 5.5f);
                if (Random.value < .2f) blink2 = .28f;
            }
            if (blink2 > 0 && (blink2 -= dt) <= 0) BlinkNow();
            blink = Mathf.Max(0, blink - dt * (mood == 3 ? 5 : 7.5f));
            float eye = blink > 0 ? Mathf.Lerp(1, .08f, Mathf.Sin(blink * Mathf.PI)) : 1;
            eye *= mood == 5 ? 1.12f : mood == 1 && Talking ? .86f : mood == 4 ? .9f : 1;
            // eyes follow what they look at, with a little dart now and then
            Vector3 to = Quaternion.Inverse(q) * transform.InverseTransformDirection(look - (eyeL.t ? eyeL.t.position : Head));
            float ey = watch ? Mathf.Clamp(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -14, 14) : glanceYaw * .3f;
            float ep = watch ? Mathf.Clamp(-Mathf.Atan2(to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg, -9, 9) : glancePitch;
            eyeYaw = Mathf.Lerp(eyeYaw, ey, dt * 18);
            eyePitch = Mathf.Lerp(eyePitch, ep, dt * 18);
            // the whole eye part turns, ink rim and all, about a point on the skin: at the full angle one edge of the rim
            // lifted about a fifth of the eye's size off the face and the other sank in, so the eyes looked stuck on and
            // floating as they glanced about. A third of the angle keeps the dart and the gaze but the rim on the skin.
            var er = Quaternion.Euler(eyePitch * .33f, eyeYaw * .33f, 0);
            var es = new Vector3(1, eye, 1);
            eyeL.Pose(hip, q, S, Vector3.zero, er, es);
            eyeR.Pose(hip, q, S, Vector3.zero, er, es);

            // brows: the mood of the line, a flash to say hello, a lift on the loud words
            Vector3 bt = BrowFor(mood) * face;
            if (wave >= 0 && wave < .5f) bt.x += .08f * face;
            if (Talking && (mood == 1 || mood == 5)) bt.x += flap * .03f * face;
            if (listen) bt += new Vector3(.03f, .05f, 0) * face;
            Motion.Spring(ref browNow, ref browV, bt, 3.5f, .55f, dt);
            browL.Pose(hip, q, S, new Vector3(0, browNow.x + browNow.y, 0), Quaternion.Euler(0, 0, browNow.z), Vector3.one);
            browR.Pose(hip, q, S, new Vector3(0, browNow.x, 0), Quaternion.Euler(0, 0, -browNow.z), Vector3.one);

            // mouth: the recorded voice if there is one, else a chatter; a smile that suits the mood
            float open = 0;
            if (Talking)
                open = Voice.Speaking ? Voice.Level : TalkBox.Typing ? .5f + .5f * Mathf.Sin(t * 22) * Mathf.Abs(Mathf.Sin(t * 5.3f)) : 0;
            flap = Mathf.Lerp(flap, open, dt * 20);
            float smile = mood == 1 || Dancing || wave >= 0 ? .62f : mood == 3 || mood == 4 ? .26f : .4f;
            mouth.Pose(hip, q, S, Vector3.zero, Quaternion.identity, new Vector3(1 + flap * .15f, smile + flap * 1.5f, 1));

            if (bot) Bot(dt, turning, t);
            else Looks(dt);
        }

        // ---- looks: a flush on excited lines and at the party, eyes that brighten while they talk (and well up on the
        // sad lines). Material values only; the block is only touched when they change.
        Renderer[] looks;
        MaterialPropertyBlock lookB;
        float blushNow, shineNow = 1, blushSet, shineSet = 1;
        static readonly int BlushId = Shader.PropertyToID("_Blush"), ShineId = Shader.PropertyToID("_Shine");
        void Looks(float dt)
        {
            if (looks == null || looks.Length == 0) return;
            float bt = Dancing || Talking && (mood == 1 || mood == 5) ? 1 : hopT >= 0 || wave >= 0 ? .55f : 0;
            float st = Talking ? (mood == 3 ? 1.7f : 1.35f) : 1;
            blushNow = Mathf.MoveTowards(blushNow, bt, dt * (bt > blushNow ? 1.6f : .45f));
            shineNow = Mathf.MoveTowards(shineNow, st, dt * .8f);
            if (Mathf.Abs(blushNow - blushSet) < .02f && Mathf.Abs(shineNow - shineSet) < .02f) return;
            blushSet = blushNow;
            shineSet = shineNow;
            lookB ??= new MaterialPropertyBlock();
            foreach (var r in looks)
            {
                r.GetPropertyBlock(lookB);
                lookB.SetFloat(BlushId, blushSet);
                lookB.SetFloat(ShineId, shineSet);
                r.SetPropertyBlock(lookB);
            }
        }
        void BlinkNow() => blink = Mathf.Max(blink, .999f);

        /// <summary>Bolt: face on the screen, wheels that turn as he does, and an antenna on a spring.</summary>
        void Bot(float dt, float turning, float t)
        {
            if (screen)
                screen.SetFloat("_Mood", mood == 5 || mood == 2 && Talking ? 4 : mood == 1 || Dancing || hopT >= 0 || wave >= 0 ? 2 : 1);
            Vector3 p = transform.position, v = (p - lastPos) / Mathf.Max(dt, 1e-4f);
            lastPos = p;
            roll += turning * dt * 1.7f + (Dancing ? Mathf.Sin(t * 5.2f) * 120 * dt : 0);
            for (int i = 0; i < wheels.Length; i++)
                wheels[i].localRotation = wheel0[i] * Quaternion.Euler(wheels[i].localPosition.x < 0 ? roll : -roll, 0, 0);
            if (!antenna.t) return;
            // the antenna lags behind every lean, turn and bounce
            Motion.Spring(ref ant1, ref ant1V, -bodyV.x * .25f - v.y * 6, 2.8f, .12f, dt);
            Motion.Spring(ref ant2, ref ant2V, -bodyV.z * .25f - turning * .04f, 2.8f, .12f, dt);
            antenna.t.localRotation = antenna.r * Quaternion.Euler(Mathf.Clamp(ant1, -30, 30), 0, Mathf.Clamp(ant2, -30, 30));
        }

        /// <summary>Brow pose for a mood, in eye-spacings: (raise both, raise the left more, tilt the inner ends up).</summary>
        static Vector3 BrowFor(int m) => m switch
        {
            1 => new Vector3(.07f, 0, 0),
            2 => new Vector3(.02f, .08f, 0),
            3 => new Vector3(.03f, 0, 13),
            4 => new Vector3(-.05f, 0, -12),
            5 => new Vector3(.13f, 0, 4),
            _ => Vector3.zero
        };
        /// <summary>How a line sounds from its words: 0 plain, 1 excited, 2 asking, 3 worried, 4 stern, 5 surprised.</summary>
        static int Mood(string s)
        {
            if (string.IsNullOrEmpty(s)) return 0;
            bool ex = s.IndexOf('!') >= 0, q = s.IndexOf('?') >= 0;
            if (Has(s, "?!") || Has(s, "!?") || s.StartsWith("Ah!", System.StringComparison.Ordinal) || s.StartsWith("Oh", System.StringComparison.Ordinal) ||
                Has(s, "whoa") || Has(s, "wow"))
                return 5;
            if (Has(s, "sorry") || Has(s, "sad") || Has(s, "weep") || Has(s, "lost") || Has(s, "dark") || Has(s, "afraid") ||
                Has(s, "worr") || Has(s, "miss") || Has(s, "broke") || s.StartsWith("...", System.StringComparison.Ordinal) && !ex)
                return 3;
            if (Has(s, "don't") || Has(s, "do not") || s.StartsWith("No", System.StringComparison.Ordinal) || Has(s, "never") || Has(s, "careful"))
                return 4;
            if (ex) return 1;
            if (q) return 2;
            return 0;
        }
        static bool Has(string s, string w) => s.IndexOf(w, System.StringComparison.OrdinalIgnoreCase) >= 0;
        /// <summary>Which gesture goes with a line: 0/1 a beat with one hand, 2 arms open, 3 shrug, 4 point, 5 hands
        /// together, -1 none.</summary>
        static int Gesture(int mood, int n) => mood switch
        {
            1 => n % 2 == 0 ? 2 : n % 4 == 1 ? 0 : 1,
            2 => 3,
            3 => 5,
            4 => 4,
            5 => 2,
            _ => n % 3 == 2 ? -1 : n % 2
        };
        void Start() => scale0 = transform.localScale.y;
        /// <summary>Dancing on a stage: the ground may be higher than where they were placed.</summary>
        public void Dance(Vector3 p)
        {
            Dancing = true;
            transform.position = p;
            partyY = p.y - home.y;
        }
        static Vector3 Flat(Vector3 v)
        {
            v.y = 0;
            return v.sqrMagnitude < 1e-4f ? Vector3.forward : v;
        }

        // ---- which placement is in use ---------------------------------------------------------------
        /// <summary>Show each character at exactly one of their placements, the first whose condition holds.</summary>
        public static void PlaceAll()
        {
            var G = Game.I;
            // lane X: runs every second; the lists and the split conditions are kept (it made ~2 KB of garbage a call)
            var by = placeBy;
            foreach (var kv in by) kv.Value.Clear();
            foreach (var n in All)
            {
                if (!by.TryGetValue(n.id ?? "", out var l)) by[n.id ?? ""] = l = new List<Npc>();
                l.Add(n);
            }
            foreach (var kv in by)
            {
                var l = kv.Value;
                if (l.Count == 0) continue;
                if (Scenes.Party) continue; // the ending owns everyone
                Npc use = null;
                bool any = false;
                foreach (var n in l)
                    if (!string.IsNullOrEmpty(n.when))
                    {
                        any = true;
                        if (use == null && Story.When(Words(n.when))) use = n;
                    }
                if (!any && l.Count > 1 && Stages.TryGetValue(kv.Key, out var conds))
                    // several placements in the order the story visits them, without conditions written on them
                    for (int i = Mathf.Min(l.Count, conds.Length) - 1; i >= 0 && use == null; i--)
                        if (Story.When(Words(conds[i]))) use = l[i];
                if (!any && use == null) use = l[0];
                if (kv.Key == "dj" && !G.Finished) use = null; // only at the party
                foreach (var n in l)
                    if (n.gameObject.activeSelf != (n == use)) n.gameObject.SetActive(n == use);
                if (use != null && l.Count == 1 && !any) use.Travel();
            }
        }
        static readonly Dictionary<string, List<Npc>> placeBy = new Dictionary<string, List<Npc>>();
        static readonly Dictionary<string, string[]> words = new Dictionary<string, string[]>();
        static string[] Words(string s)
        {
            if (!words.TryGetValue(s, out var w)) words[s] = w = s.Split(' ');
            return w;
        }
        /// <summary>Where the travelling characters are at each point in the story, newest last.</summary>
        static readonly Dictionary<string, string[]> Stages =
            new Dictionary<string, string[]> { { "trix", new[] { "", "gate:4", "flag:bridge" } } };
        /// <summary>One placement but a character who moves on: stand next to whoever is there.</summary>
        void Travel()
        {
            if (id != "trix" && id != "dj" || Dancing) return;
            Vector3 to = home;
            float face = rot0.eulerAngles.y;
            if (id == "trix" && Story.Test("flag:bridge"))
            {
                var l = FindFirstObjectByType<BigLever>();
                to = l ? l.transform.position + l.transform.right * 2.6f + l.transform.forward * 1.5f : Game.I.W.OnGround(352, 4);
            }
            else if (id == "trix" && Story.Test("gate:4"))
            {
                var prof = All.Find(n => n.id == "prof");
                to = prof ? prof.Home + prof.transform.right * 2.4f : Game.I.W.OnGround(24, 236);
            }
            to.y = Game.I.W.Height(to.x, to.z);
            // lane P5: off the beet rows. The DJ's after-the-party spot is in Volt Island's north field and Trix's by the
            // lever is at its edge; where beets grow round them (a field not yet cleared, or replanted) a small character
            // stood buried to the eyes and the talk close-up showed only leaves. Searched once per spot (this runs every second).
            if ((to - offFrom).sqrMagnitude > .01f)
            {
                offFrom = to;
                offTo = OffBeets(to);
                if (Flat(offTo - to).sqrMagnitude > 9) offYaw = Mathf.Atan2(to.x - offTo.x, to.z - offTo.z) * Mathf.Rad2Deg; // face where they were put
                else offYaw = float.NaN;
            }
            to = offTo;
            if (!float.IsNaN(offYaw))
            {
                face = offYaw;
                rot0 = Quaternion.Euler(0, face, 0); // GoHome after the party turns them this way too
            }
            if ((to - home).sqrMagnitude < .01f) return;
            home = to;
            Put(to, face);
        }
        Vector3 offFrom = new Vector3(0, -1e6f, 0), offTo;
        float offYaw = float.NaN;
        static readonly List<Vector2> nearBeets = new List<Vector2>();
        /// <summary>Lane P5: the nearest standing spot within 24 m with no beet row (the world's beet slots, whatever has been
        /// pulled) closer than 2.6 m, on open ground no more than a metre above or below; the spot itself if there is none.</summary>
        static Vector3 OffBeets(Vector3 p)
        {
            var w = Game.I.W;
            const float clear = 2.6f, most = 24;
            nearBeets.Clear();
            float reach = (most + clear) * (most + clear);
            for (int i = 0; i < w.BeetCount; i++)
            {
                float dx = w.BeetX[i] - p.x, dz = w.BeetZ[i] - p.z;
                if (dx * dx + dz * dz < reach) nearBeets.Add(new Vector2(w.BeetX[i], w.BeetZ[i]));
            }
            if (nearBeets.Count == 0) return p;
            for (float r = 0; r <= most; r += .5f)
                for (int a = 0; a < (r == 0 ? 1 : 36); a++)
                {
                    float x = p.x + r * Mathf.Sin(a * 10 * Mathf.Deg2Rad), z = p.z + r * Mathf.Cos(a * 10 * Mathf.Deg2Rad);
                    float h = w.Height(x, z);
                    if (Mathf.Abs(h - p.y) > 1.2f) continue;
                    bool ok = true;
                    for (int dx = -1; dx <= 1 && ok; dx++)
                        for (int dz = -1; dz <= 1 && ok; dz++)
                            ok = !w.Blocked(x + dx, z + dz);
                    for (int i = 0; i < nearBeets.Count && ok; i++)
                        ok = (nearBeets[i] - new Vector2(x, z)).sqrMagnitude >= clear * clear;
                    if (ok) return new Vector3(x, h, z);
                }
            return p;
        }

        // ---- name tags -------------------------------------------------------------------------------
        static float newsT;
        static VisualElement tagHud;
        const string Bang = "<size=150%><color=#ffd23f>!</color></size>";
        string tagNews;
        float tagOp = -1;
        /// <summary>Names over heads nearby, and a "!" over anyone with something new to say.</summary>
        public static void Tags()
        {
            if (Menus.I && Menus.I.Open) return;
            var G = Game.I;
            if (tagHud == null || tagHud.panel == null) tagHud = Hud.I.Root.Q("hud");
            var hud = tagHud;
            var cam = G.Player.cam;
            bool hide = Cine.Playing || Story.Busy;
            bool ask = (newsT -= Time.unscaledDeltaTime) < 0;
            if (ask) newsT = 1;
            Vector3 cp = cam.transform.position, cf = cam.transform.forward;
            Vector2 hudPos = hud.worldBound.position;
            foreach (var n in All)
            {
                if (n.nameTag == null || n.nameTag.panel == null)
                {
                    n.nameTag = hud.Text("", "h");
                    n.nameTag.usageHints = UsageHints.DynamicTransform;
                    var s = n.nameTag.style;
                    s.position = Position.Absolute;
                    s.left = 0;
                    s.top = 0;
                    s.fontSize = 22;
                    s.width = 300;
                    s.marginLeft = -150;
                    s.unityTextAlign = TextAnchor.LowerCenter;
                    s.textShadow = new TextShadow { offset = new Vector2(0, 2), blurRadius = 5, color = new Color(0, 0, 0, .95f) };
                    s.color = Story.Who(n.id).color;
                    n.tagOp = -1;
                }
                if (ask && n.isActiveAndEnabled) n.News = Story.News(n.id);
                Vector3 top = n.Head + Vector3.up * .75f, v = top - cp;
                float d = v.magnitude;
                bool on = !hide && n.isActiveAndEnabled && !n.Dancing && d < 32 && Vector3.Dot(v, cf) > 0 && (d < 12 || n.News);
                n.nameTag.Show(on);
                if (!on) continue;
                var q = RuntimePanelUtils.CameraTransformWorldToPanel(hud.panel, top, cam) - hudPos;
                n.nameTag.style.translate = new Translate(q.x, q.y - 34);
                // lane X: the four texts a tag can have, made once (this ran every frame for everyone in view)
                string t = d < 12 ? (n.News ? n.tagNews ??= n.Name + "  " + Bang : n.Name) : n.News ? Bang : "";
                if (n.nameTag.text != t) n.nameTag.text = t;
                float op = Mathf.Clamp01((32 - d) / 6);
                if (Mathf.Abs(op - n.tagOp) > .01f)
                {
                    n.tagOp = op;
                    n.nameTag.style.opacity = op;
                }
            }
        }
    }
}
