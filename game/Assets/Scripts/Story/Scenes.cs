using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;
using Cursor = UnityEngine.Cursor;
using Random = UnityEngine.Random;
using Object = UnityEngine.Object;

namespace Beets
{
    /// <summary>
    /// Cutscenes and conversations, run on the Cine system: eased Catmull-Rom camera paths, letterbox, depth of field
    /// and voiced subtitles from dialogue.json. Every scene can be skipped (Esc, the menu button or the Skip button);
    /// whatever a scene changes in the game happens in its "apply" step, which runs whether it was watched or skipped.
    /// Everything copes with missing models: a scene without its props still plays, with the camera and the words.
    /// </summary>
    public static class Scenes
    {
        static Game G => Game.I;
        static Player P => G.Player;
        class Run
        {
            public string id;
            public IEnumerator body;
            public Action apply;
            public bool skip, bars, inline, done;
        }
        static Run now;
        static readonly List<Run> waiting = new List<Run>();
        static readonly List<GameObject> temp = new List<GameObject>();
        static bool skipping, music, talkCut;
        public static bool Busy => now != null || skipping;
        /// <summary>Lane P3: the arrival, the ending and the credits after it, which no banner should interrupt (a robot's
        /// "The Underroot 1 cleared!" landed on the Beetaloo waking up). Hud holds its centre banners and award cards till after.</summary>
        public static bool NoBanners => now != null && (now.id == "ending" || now.id == "post_credits" || now.id == "arrival");
        /// <summary>Award cards wait out the arrival and the ending, but not the scene after the credits: "The End" shows there,
        /// as it always has (the finale card after it hides the interface).</summary>
        public static bool NoAwards => now != null && (now.id == "ending" || now.id == "arrival");
        /// <summary>The ending's party: the cast are on stage and not at home.</summary>
        public static bool Party { get; private set; }
        public static bool Queued(string id) => now?.id == id || waiting.Exists(r => r.id == id);

        /// <summary>Play a scene as soon as nothing else is.</summary>
        public static void Queue(string id, IEnumerator body, Action apply = null, bool skip = true, bool bars = true)
        {
            if (Queued(id)) return;
            waiting.Add(new Run { id = id, body = body, apply = apply, skip = skip, bars = bars });
        }
        /// <summary>Called every frame by the director.</summary>
        public static void Pump()
        {
            if (now != null)
            {
                // the scene was stopped from outside, by going back to the title screen
                if (!Cine.Playing && !skipping) Drop();
                return;
            }
            if (waiting.Count == 0 || Cine.Playing || G.InMenu || G.Paused || Menus.I.Open || Menus.I.Extra != null) return;
            var r = waiting[0];
            waiting.RemoveAt(0);
            now = r;
            Cine.Play(Wrap(r), r.bars);
        }
        /// <summary>A scene inside another Cine moment that is already playing, such as a gate being unlocked.</summary>
        public static IEnumerator Inline(string id, IEnumerator body, Action apply = null)
        {
            var r = new Run { id = id, body = body, apply = apply, skip = true, inline = true };
            now = r;
            Curtain.Skip(true);
            yield return body;
            Close(r);
        }
        static IEnumerator Wrap(Run r)
        {
            RadioCard.Hide();
            if (!r.bars) Hud.I.Root.Q("hud").EnableInClassList("cine", true);
            Curtain.Skip(r.skip);
            yield return r.body;
            Close(r);
        }
        static void Close(Run r)
        {
            if (r.done) return;
            r.done = true;
            if (now == r) now = null;
            Clean();
            if (!r.bars && !r.inline) Hud.I.Root.Q("hud").EnableInClassList("cine", false);
            try
            {
                r.apply?.Invoke();
            }
            catch (Exception e)
            {
                Debug.LogException(e);
            }
        }
        static void Clean()
        {
            foreach (var g in temp)
                if (g) Object.Destroy(g);
            temp.Clear();
            TalkBox.Hide();
            Voice.Stop();
            Curtain.Skip(false);
            Curtain.Logo(0);
            Lens.Off();
            TalkKey.Off();
            foreach (var n in Npc.All) n.Talking = false;
            Cine.Unflash(.6f); // lane Y: Flash(clear, 0) dropped a scene's tint (the storm's dark) in one frame
            if (music)
            {
                music = false;
                Sfx.Music(Sfx.Cue(G.Zone));
            }
        }
        static void Drop()
        {
            if (now != null) now.done = true;
            now = null;
            waiting.Clear();
            Clean();
            EndParty();
        }
        /// <summary>Esc, the menu button or the Skip button. True if there was something to skip.</summary>
        public static bool Skip()
        {
            if (now == null || !now.skip || skipping || !Director.I) return false;
            Director.I.StartCoroutine(SkipNow(now));
            return true;
        }
        static IEnumerator SkipNow(Run r)
        {
            skipping = true;
            bool talk = r.id.StartsWith("talk", StringComparison.Ordinal);
            if (talk)
            {
                // lane Y: Cine.Abort dropped the close-up in one frame; end the conversation and let the camera ease back
                Voice.Fade(.12f);
                talkCut = true;
                skipping = false;
                yield break;
            }
            Voice.Fade(.3f);
            Hud.I.FadeTo(1);
            for (float t = 0; t < .3f; t += Time.unscaledDeltaTime) yield return null;
            Cine.Abort();
            Close(r);
            yield return null;
            yield return null; // the player's own view has drawn once under the black
            Hud.I.FadeTo(0);
            skipping = false;
        }
        static T Keep<T>(T o)
            where T : Object
        {
            if (o is GameObject g) temp.Add(g);
            else if (o is Component c) temp.Add(c.gameObject);
            return o;
        }
        static void Music(string cue)
        {
            music = true;
            Sfx.Music(cue);
        }

        /// <summary>For the screenshot harness: "story talk mayor", "story event first_sale", "story scene storm|stone|ending|arrival",
        /// "story flag X", "story skip".</summary>
        public static void Dev(string[] a)
        {
            switch (a.Length > 1 ? a[1] : "")
            {
            case "talk":
                var n = Npc.All.Where(x => x.id == a[2]).OrderBy(x => (x.transform.position - P.transform.position).sqrMagnitude).FirstOrDefault();
                if (n) Converse(n);
                break;
            case "event":
                Story.Event(a[2]);
                break;
            case "flag":
                G.Flags.Add(a[2]);
                break;
            case "skip":
                Skip();
                break;
            case "scene":
                switch (a[2])
                {
                case "arrival": Arrival(); break;
                case "storm": StormBridge(); break;
                case "stone": StoneWake(Object.FindFirstObjectByType<StandingStone>()); break;
                case "ending": if (Object.FindFirstObjectByType<BigLever>() is BigLever l) Ending(l); break;
                }
                break;
            }
        }

        // ---- the camera ---------------------------------------------------------------------------------
        /// <summary>Glide the camera along a Catmull-Rom path at an even speed, easing in and out, looking along a second
        /// path. Starting from the player's own view it blends in, so nothing ever cuts.</summary>
        public static IEnumerator Fly(float sec, Vector3[] path, Vector3[] look, float blend = .9f)
        {
            const int S = 24;
            int me = ++Cine.Shot;
            // lane Y: carry on looking where the last shot looked, so one move can follow another without the aim jumping
            // (the arrival's second flight snapped 5 degrees: its look path started 4 m below where the first one ended)
            if (P.ShotW > .99f && look.Length > 1 && (path[0] - P.ShotPos).sqrMagnitude < 1)
            {
                Vector3 cur = P.ShotRot * Quaternion.Inverse(Sway(swayT)) * Vector3.forward;
                look = (Vector3[])look.Clone();
                look[0] = path[0] + cur * (look[0] - path[0]).magnitude;
            }
            int n = path.Length;
            var cum = new float[(n - 1) * S + 1];
            Vector3 prev = path[0];
            for (int i = 1; i < cum.Length; i++)
            {
                var p = CR(path, i / (float)S);
                cum[i] = cum[i - 1] + (p - prev).magnitude;
                prev = p;
            }
            float L = cum[cum.Length - 1], w0 = P.ShotW;
            int j = 0;
            for (float t = 0;; t += Cine.Dt)
            {
                if (Cine.Shot != me) yield break; // another move has taken the camera
                swayT += Cine.Dt;
                float k = Mathf.Clamp01(t / sec), e = k * k * k * (k * (6 * k - 15) + 10), want = e * L;
                while (j < cum.Length - 2 && cum[j + 1] < want) j++;
                float u = n == 1 ? 0 : (j + Mathf.Clamp01((want - cum[j]) / Mathf.Max(cum[j + 1] - cum[j], 1e-5f))) / S;
                Vector3 at = CR(path, u), to = CR(look, e * (look.Length - 1));
                P.ShotPos = at;
                P.ShotRot = Quaternion.LookRotation(to - at) * Sway(swayT);
                if (w0 < 1) P.ShotW = Mathf.Lerp(w0, 1, Mathf.SmoothStep(0, 1, Mathf.Clamp01(t / blend)));
                if (k >= 1) yield break;
                yield return null;
            }
        }
        static Vector3 CR(Vector3[] p, float u)
        {
            int n = p.Length;
            if (n == 1) return p[0];
            int i = Mathf.Clamp((int)u, 0, n - 2);
            float t = Mathf.Clamp01(u - i), t2 = t * t, t3 = t2 * t;
            Vector3 a = p[Mathf.Max(i - 1, 0)], b = p[i], c = p[i + 1], d = p[Mathf.Min(i + 2, n - 1)];
            return .5f * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3);
        }
        /// <summary>Lane Y: the sway's own clock, which runs on from one move to the next (each move used to start its sway
        /// from zero, a small jump in the aim at every join).</summary>
        static float swayT;
        /// <summary>Lane Y: while the words finish, the camera drifts on slowly instead of stopping dead, easing in from rest.
        /// It stops when another move takes the camera or the scene ends, and it keeps going through the ease back to the
        /// player, so that ease starts from a moving camera and not a frozen frame.</summary>
        static IEnumerator Drift(float speed, Vector3? along = null)
        {
            int me = ++Cine.Shot;
            Vector3 d = along ?? Flat(P.ShotRot * Vector3.forward);
            Quaternion r = P.ShotRot * Quaternion.Inverse(Sway(swayT));
            for (float t = 0; Cine.Playing && Cine.Shot == me; t += Cine.Dt)
            {
                swayT += Cine.Dt;
                P.ShotPos += d * (speed * Mathf.SmoothStep(0, 1, t / 1.5f) * Cine.Dt);
                P.ShotRot = r * Sway(swayT);
                yield return null;
            }
        }
        /// <summary>A hand-held camera is never quite still.</summary>
        static Quaternion Sway(float t) => Quaternion.Euler((Mathf.PerlinNoise(t * .35f, 3) - .5f) * .7f, (Mathf.PerlinNoise(7, t * .35f) - .5f) * .7f, 0);
        /// <summary>Points round a circle, for orbits.</summary>
        static Vector3[] Ring(Vector3 c, float r, float h, float a0, float a1, int n)
        {
            var p = new Vector3[n];
            for (int i = 0; i < n; i++)
            {
                float a = Mathf.Lerp(a0, a1, i / (n - 1f)) * Mathf.Deg2Rad;
                p[i] = Air(c + new Vector3(Mathf.Cos(a) * r, h, Mathf.Sin(a) * r), 1.5f);
            }
            return p;
        }
        /// <summary>Keep a camera point out of the ground.</summary>
        static Vector3 Air(Vector3 p, float clear = 2.5f)
        {
            float h = G.W.Height(p.x, p.z);
            if (p.y < h + clear) p.y = h + clear;
            return p;
        }
        static Vector3 Ground(Vector3 p) => G.W.OnGround(p.x, p.z);
        static readonly RaycastHit[] hits = new RaycastHit[16];
        /// <summary>A close camera point with nothing solid between it and what it looks at (the player and
        /// whoever is being filmed don't count): pulled in front of any rock or wall in the way.</summary>
        static Vector3 Clear(Vector3 cam, Vector3 at, Transform subject = null)
        {
            Vector3 v = cam - at;
            float d = v.magnitude, best = d;
            if (d < .01f) return cam;
            v /= d;
            int n = Physics.SphereCastNonAlloc(at, .25f, v, hits, d, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var t = hits[i].transform;
                if (hits[i].distance <= 0 || t.IsChildOf(P.transform) || subject && t.IsChildOf(subject)) continue;
                best = Mathf.Min(best, hits[i].distance);
            }
            return best < d ? at + v * Mathf.Max(best - .3f, .8f) : cam;
        }
        static Vector3 Flat(Vector3 v)
        {
            v.y = 0;
            return v.sqrMagnitude < 1e-4f ? Vector3.forward : v.normalized;
        }
        /// <summary>Hard cut to a new shot, through black.</summary>
        static IEnumerator CutTo(Vector3 from, Vector3 at) => Cine.Cut(() =>
                                                                       {
                                                                           P.ShotW = 1;
                                                                           P.ShotPos = from;
                                                                           P.ShotRot = Quaternion.LookRotation(at - from);
                                                                       });

        // ---- words ----------------------------------------------------------------------------------------
        static Line[] Cut(string id) => Story.Cuts.TryGetValue(id, out var l) ? l : new Line[0];
        /// <summary>Lines said one after another while the camera does something else.</summary>
        public class Speech
        {
            public bool done;
        }
        public static Speech Say(IEnumerable<Line> lines)
        {
            var s = new Speech();
            Cine.Side(Speak(lines.ToArray(), s));
            return s;
        }
        static IEnumerator Speak(Line[] ls, Speech s)
        {
            foreach (var l in ls) yield return SayOne(l);
            s.done = true;
        }
        /// <summary>One subtitle, held as long as its recording (or its reading time).</summary>
        public static IEnumerator SayOne(Line l, float gap = .3f)
        {
            if (l == null) yield break;
            TalkBox.Show(l, false);
            var n = Speaker(l.who);
            if (n) n.Talking = true;
            float hold = Mathf.Max(Voice.Say(l), l.text.Length / 52f + .7f) + gap;
            for (float t = 0; t < hold; t += Cine.Dt) yield return null;
            if (n) n.Talking = false;
        }
        static IEnumerator Until(Speech s, float most = 60)
        {
            for (float t = 0; !s.done && t < most; t += Time.deltaTime) yield return null;
        }
        static Npc Speaker(string who) => Npc.All.Find(n => n.id == who && n.isActiveAndEnabled);

        // ---- things in the world -------------------------------------------------------------------------
        static readonly Dictionary<string, Transform> found = new Dictionary<string, Transform>();
        /// <summary>A placed model by name ("Beetaloo", "CrashedTrain"), or null if the world does not have it yet.</summary>
        public static Transform Find(params string[] names)
        {
            foreach (var m in names)
            {
                if (found.TryGetValue(m, out var t) && t) return t;
                var w = GameObject.Find("World");
                if (!w) continue;
                foreach (Transform grp in w.transform)
                    foreach (Transform c in grp)
                        if (c.name == m || c.name.StartsWith(m + " ", StringComparison.Ordinal))
                        {
                            found[m] = c;
                            return c;
                        }
            }
            return null;
        }
        static Bounds Box(Transform t, Bounds fallback)
        {
            if (!t) return fallback;
            var rs = t.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return new Bounds(t.position, Vector3.one * 4);
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }
        static Bounds Beetaloo => Box(Find("Beetaloo"), new Bounds(Game.Beetaloo + Vector3.up * 14, new Vector3(26, 30, 26)));
        static Vector3 Town => Ground(Vector3.zero) + Vector3.up * 2;
        static GameObject Prefab(string n) => Refs.I && Refs.I.prefabs.Exists(p => p && p.name == n) ? Refs.Make(n, Vector3.zero) : null;
        static readonly Color violet = new Color(.72f, .5f, 1), cyan = new Color(.55f, .9f, 1), gold = new Color(1, .78f, .3f);
        /// <summary>Lightning from the sky.</summary>
        static void Strike(Vector3 at, Color c, float big = 1)
        {
            Vector3 sky = at + new Vector3(Random.Range(-9f, 9f), 60, Random.Range(-9f, 9f));
            Cine.Bolt(sky, at, c, .5f, .34f * big);
            Cine.Bolt(sky, at, Color.white, .3f, .14f * big);
            Snd("thunder_near", "boom", .6f, at);
            Fx.Sparkle(at, c, 26, 3.2f);
            P.Shake(.25f * big);
        }
        static readonly Dictionary<string, bool> has = new Dictionary<string, bool>();
        /// <summary>A sound from the sequel's list, or an older one until it has been recorded.</summary>
        static void Snd(string want, string old, float vol = 1, Vector3? at = null, float pitch = 0)
        {
            if (!has.TryGetValue(want, out bool ok))
                has[want] = ok = Resources.Load<AudioClip>("Audio/" + want) || Resources.Load<AudioClip>("Audio/" + want + "_1");
            Sfx.Play(ok ? want : old, vol, at, pitch);
        }

        // ---- conversations ---------------------------------------------------------------------------------
        public static void Converse(Npc n)
        {
            if (Cine.Playing || Busy || TalkBox.Open || G.Paused) return;
            var t = Story.Pick(n.id);
            var lines = Story.Script(t) ?? new[] { new Line { who = n.id, text = "..." } };
            n.Hop();
            Snd("talk_blip", "click", .6f);
            waiting.Insert(0, new Run { id = "talk_" + n.id, body = Conversation(n, lines), apply = () => Talked(t), skip = true, bars = false });
            Pump();
        }
        static void Talked(Talk t)
        {
            Story.Done(t);
            // everyone met: an achievement
            foreach (var id in new[] { "bolt", "trix", "mayor", "tilly", "prof", "mother", "captain", "sven", "dusty" })
                if (!Story.Talks.Exists(x => x.npc == id && Story.Said(x.id))) return;
            G.Achieve("talk");
        }
        // lane W: the close-up's lens. The player's camera is a wide 72 degrees (Player.cs), which up close bends a face and
        // shows half the field; a conversation uses a portrait lens instead, eased in and out with the shot. The near plane
        // moves out too, so grass and leaves right in front of the lens don't fill the frame. Lane Y: both are the player's
        // ShotFov/ShotNear now (Player blends them with ShotW); before, Player forced 60 and a render hook here lerped again.
        const float TalkFov = 32;
        static readonly System.Collections.Generic.List<Renderer> talkRends = new System.Collections.Generic.List<Renderer>();
        /// <summary>Lane Y: turn the player's own view towards a point, so that easing back from a shot that looked at it
        /// is a short move (the player's yaw and pitch are what the camera eases back to).</summary>
        static void Face(Vector3 p)
        {
            Vector3 d = p - (P.transform.position + Vector3.up * 1.62f);
            P.Turn(Mathf.DeltaAngle(P.Yaw, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg));
            P.Tilt(Mathf.Clamp(-Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg, -60, 60));
        }
        static IEnumerator Conversation(Npc n, Line[] lines)
        {
            Vector3 eye = P.transform.position + Vector3.up * 1.62f, head = n.Head; // lane Y: the body, not a camera that may still be easing
            Vector3 f = Flat(eye - head), right = Vector3.Cross(Vector3.up, f); // f: the way the face turns, to the player
            // lane W: frame head and shoulders for everyone, whatever their size: a little more of the body for small folk
            // (Prof, Bolt, Trix), whose faces are most of them. Through the portrait lens that needs this much distance.
            float eyeH = Mathf.Max(head.y - n.transform.position.y, .3f);
            float frame = Mathf.Clamp(.62f + eyeH * .5f, 1f, 1.45f);
            // and room above for whatever they wear on top (Mother's leaves, the Mayor's hat): the eyes sit 40% down, so the
            // 40% above must hold it with a little sky to spare
            float top = head.y;
            n.GetComponentsInChildren(false, talkRends);
            foreach (var r in talkRends) if (r.enabled && !(r is ParticleSystemRenderer)) top = Mathf.Max(top, r.bounds.max.y);
            talkRends.Clear();
            frame = Mathf.Clamp((top - head.y) / .34f, frame, 1.75f);
            float back = frame / (2 * Mathf.Tan(TalkFov * .5f * Mathf.Deg2Rad));
            // a three-quarter view from the player's side, at eye level or a touch above (never looking down on them),
            // falling back to the other side or straight on if a wall or tree is in the way
            Vector3 from = head, aim = head;
            float best = -1;
            // lane Y: when something low is in the way (Tilly's counter), first try the camera a little higher, looking over it,
            // before pulling it in: pulled in to the 0.8 m minimum the portrait lens filled the frame with half a face
            foreach (float lift in new[] { 0f, .3f, .6f })
            {
                foreach (float side in new[] { 1f, -1f, 0f })
                {
                    var dir = Quaternion.AngleAxis(24 * side, Vector3.up) * f;
                    var want = Air(head + dir * back + Vector3.up * (.05f + back * .03f + lift), .95f); // above the grass for small folk
                    var got = Clear(want, head, n.transform);
                    float k = (got - head).magnitude / back - (side == 0 ? .05f : 0) - lift * .1f;
                    if (k > best + .02f)
                    {
                        best = k;
                        from = got;
                        // eyes 40% of the way down, under a little headroom and above the dialogue box; the face a little off centre, towards the side
                        // it isn't turned to, so it looks into the frame
                        aim = head - Vector3.up * frame * .1f - Vector3.Cross(Vector3.up, dir) * frame * .07f * side;
                    }
                }
                if (best > .9f) break;
            }
            // lane P5: a camera pulled in by a wall (Tilly, inside her Shed, was filmed from 0.8 m) widens the lens just enough
            // to keep the head-and-shoulders frame, instead of filling the screen with half a face
            P.ShotFov = Mathf.Clamp(2 * Mathf.Atan(frame * .5f / Mathf.Max((from - head).magnitude, .1f)) * Mathf.Rad2Deg, TalkFov, 58);
            P.ShotNear = Mathf.Min(.6f, (from - head).magnitude * .45f);
            Lens.Focus((from - head).magnitude);
            TalkKey.On(from, head, n.transform);
            // lane Y: .7 s, not .55: the lens closes from 72 to 32 degrees as the camera swings round, and in .55 s that read as a snap zoom
            Cine.Side(Cine.Look(from, aim, .7f));
            bool bot = In.Bot != null;
            talkCut = false;
            foreach (var l in lines)
            {
                if (talkCut) break;
                TalkBox.Show(l, true);
                var who = l.who == n.id ? n : Speaker(l.who);
                Voice.Say(l);
                for (float t = 0;; t += Time.deltaTime)
                {
                    GrassField.Part(n.transform.position, from); // lane P3: no meadow across the face
                    if (who) who.Talking = Voice.Speaking || TalkBox.Typing;
                    if (talkCut) break;
                    bool go = bot ? t > 1.2f && !TalkBox.Typing && !Voice.Speaking : t > .2f && TalkBox.Pressed;
                    if (go)
                    {
                        if (TalkBox.Typing)
                            TalkBox.Finish();
                        else
                            break;
                    }
                    yield return null;
                }
                if (who) who.Talking = false;
                Voice.Stop();
            }
            TalkBox.Hide();
            Face(head - Vector3.up * .15f);
            TalkKey.Off();
        }

        // ---- arrival ---------------------------------------------------------------------------------------
        static Transform crashed;
        /// <summary>Lane RL: the buffer stop and the garden wall's rubble, put away while the train is on its way and shown
        /// again as it goes through them, or when the scene ends or is skipped.</summary>
        static readonly List<GameObject> smashed = new List<GameObject>();
        /// <summary>The opening: over the sea at dawn, past the dark Beetaloo, and the Beet Express arriving too fast.</summary>
        public static void Arrival() => Queue("arrival", ArrivalBody(), () =>
                                                                       {
                                                                           G.Flags.Add("cut_arrival");
                                                                           if (crashed) crashed.gameObject.SetActive(true);
                                                                           foreach (var g in smashed)
                                                                               if (g) g.SetActive(true);
                                                                           Story.Event("arrived");
                                                                       });
        /// <summary>Lane RL: the Beet Express's line, from world.py (meta.json "rail"): where the train's front axle goes, every
        /// railStep metres, from inside the tunnel under the Frostbeet Peaks to the end of the rails (y the rail top), then off
        /// the end through the garden wall into the wreck (y the ground). Distances are metres along it from its start.</summary>
        [Serializable]
        class RailPath
        {
            public float[] rail;
            public float railFace, railDark, railEnd, railStep = .5f;
            public int N => rail == null ? 0 : rail.Length / 3;
            public float Length => (N - 1) * railStep;
            Vector3 Pt(int i) => new Vector3(rail[i * 3], rail[i * 3 + 1], rail[i * 3 + 2]);
            public Vector3 At(float s)
            {
                float u = Mathf.Clamp(s / railStep, 0, N - 1.0001f);
                int i = (int)u;
                return Vector3.Lerp(Pt(i), Pt(i + 1), u - i);
            }
            public Vector3 Left(float s) => Vector3.Cross(Flat(At(s + 1) - At(s - 1)), Vector3.up);
            /// <summary>The line, or (world data from before it had one) a straight run in over the ground, as the scene was.</summary>
            public static RailPath Load(Vector3 cp, Vector3 dir)
            {
                var t = Resources.Load<TextAsset>("World/meta");
                var r = t ? JsonUtility.FromJson<RailPath>(t.text) : null;
                if (r != null && r.N > 40) return r;
                var pts = new List<float>();
                for (float s = -64; s <= 1.46f; s += .5f)
                {
                    var p = Ground(cp + dir * s);
                    pts.AddRange(new[] { p.x, p.y, p.z });
                }
                return new RailPath { rail = pts.ToArray(), railFace = 18, railDark = 18, railEnd = 99 };
            }
        }
        static IEnumerator ArrivalBody()
        {
            var lines = Cut("arrival");
            Vector3 eye = P.transform.position + Vector3.up * 1.62f, fwd = Quaternion.Euler(0, P.Yaw, 0) * Vector3.forward;
            var bb = Beetaloo;
            Vector3 town = Town, volt = bb.center, top = new Vector3(bb.center.x, bb.max.y, bb.center.z);
            crashed = Find("CrashedTrain", "BeetExpress", "TrainCrash");
            var line = crashed ? RailPath.Load(crashed.position, Flat(crashed.forward)) : null;
            Black(); // lane Y: at once: the fade's .22 s let the Allotments show for a moment before the opening
            P.ShotW = 1;
            P.ShotPos = new Vector3(-150, 120, -400);
            P.ShotRot = Quaternion.LookRotation(town - P.ShotPos);
            Music("title");
            Snd("train_whistle", "whoosh", .4f);
            yield return Cine.Wait(.5f);
            Hud.I.FadeTo(0);
            Cine.Side(LogoCard(1.2f, 4.4f));

            // 1-2: over the sea, along the coast and past Volt Island, where the dead Beetaloo flickers. Lane Y: the pass stays
            // outside the Beetaloo's crown (it ended 40 m from the trunk and the swoop back flew through the leaves), on the
            // seaward side, and the swoop back climbs over the south of the island
            Cine.Side(Flicker(top, 5.5f, 3));
            float rim = Mathf.Max(bb.extents.x, bb.extents.z) + 34;
            Vector3 pass = Air(new Vector3(volt.x + rim * .55f, Mathf.Max(48, bb.max.y + 6), volt.z - rim * .83f), 20);
            yield return Fly(12, new[] { P.ShotPos, new Vector3(40, 108, -340), new Vector3(240, 82, -210), Air(new Vector3(335, 48, -70), 20), pass },
                             new[] { town, town + Vector3.right * 120, volt, volt, volt + Vector3.up * 4 }, 0);

            // 3: swoop back across the island to the Allotments; the station announcement starts on the way in, so the train
            // hits the buffers on "faster than expected" and not after a long wait on the wreck. Lane RL: it ends high over the
            // Whispering Woods looking down the Beet Express's line to the tunnel it comes out of, so the move down is short
            Vector3 land = crashed ? crashed.position : P.transform.position, end = Air(land + new Vector3(30, 22, -20), 12), endAt = land;
            if (line != null)
            {
                float sv = line.railFace + 44;
                end = Air(line.At(sv) + line.Left(sv) * 16 + Vector3.up * 15, 12);
                endAt = line.At(line.railFace + 6) + Vector3.up * 2;
            }
            var speech = Say(lines.Take(2));
            yield return Fly(7, new[] { P.ShotPos, Air(new Vector3(volt.x - rim * .3f, Mathf.Max(70, bb.max.y + 14), volt.z - rim * 1.05f), 30), Air(new Vector3(230, 72, -40), 30),
                                        Air(new Vector3(40, 62, -60), 30), end },
                             new[] { volt + Vector3.up * 4, (volt + town) * .5f, town, town, endAt }, 0);

            // 4-5: the Beet Express comes out of its tunnel under the Frostbeet Peaks, along its line through the woods, through
            // the buffer stop and the garden wall, and does not stop. Lane RL: it used to slide in over bare grass from nowhere.
            // The camera comes down beside the line, looking up it at the portal; the train comes out of the dark at it, and as
            // it passes the camera is taken along beside it, then runs on into the garden to see it stop.
            if (crashed)
            {
                Vector3 cp = crashed.position, dir = Flat(crashed.forward);
                const float front = 1.45f, axles = 9.5f;        // Train (town.py): front axle ahead of its origin, front to back axle
                const float wait = .6f, v0 = 13, vb = 21, vf = 10; // m/s out of the portal, at the buffer stop, into the wreck
                float s0 = line.railDark - 2.2f, sR = line.railEnd, sF = line.Length;     // the nose starts just inside the dark
                float t1 = 2 * (Mathf.Min(sR, sF) - s0) / (v0 + vb), t2 = 2 * Mathf.Max(0, sF - sR) / (vb + vf), run = wait + t1 + t2;
                // Lane RL: the whole train (as at the stations, wheels that turn), not a copy of the wreck with its heap of soil
                var model = Object.FindObjectsByType<Station>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(st => st.train).FirstOrDefault(tr => tr);
                var train = Prefab("Train") ?? Prefab("BeetExpress") ?? (model ? Object.Instantiate(model.gameObject) : null);
                if (!train) train = Object.Instantiate(crashed.gameObject);
                foreach (var c in train.GetComponentsInChildren<Collider>()) Object.Destroy(c);
                train.SetActive(true);
                Keep(train);
                var wheels = train.GetComponentsInChildren<Transform>().Where(w => w.name.StartsWith("Wheel", StringComparison.Ordinal)).ToArray();
                float S(float t)
                {
                    t -= wait;
                    if (t <= 0) return s0;
                    if (t < t1) return s0 + v0 * t + .5f * (vb - v0) / t1 * t * t;
                    t = Mathf.Min(t - t1, t2);
                    return sR + vb * t + .5f * (vf - vb) / Mathf.Max(t2, 1e-3f) * t * t;
                }
                void Pose(float s)
                {
                    Vector3 a = line.At(s), b = line.At(s - axles), f = (a - b).normalized;
                    train.transform.SetPositionAndRotation(a - f * front, Quaternion.LookRotation(f));
                }
                // the buffer stop and the rubble of the wall come out as the train goes through them
                smashed.Clear();
                var stop = Find("BufferStop");
                if (stop) smashed.Add(stop.gameObject);
                var breach = Find("WallBreach");
                var whole = new List<GameObject>();
                Vector3 hole = line.At(sF);
                float sW = sF;
                if (breach)
                {
                    var bits = breach.parent.Cast<Transform>().Where(c => c.name.StartsWith("WallBreach ", StringComparison.Ordinal)).ToList();
                    hole = bits.Aggregate(Vector3.zero, (a, c) => a + c.position) / Mathf.Max(1, bits.Count);
                    // the wall stands whole until the train goes through it: a copy of an Allotment wall length where each broken
                    // one is (they are the same 4 m), unless the walls are static-batched (then only the rubble waits)
                    var brick = Find("BrickWall");
                    foreach (var b in brick ? bits : new List<Transform>())
                    {
                        var w = Object.Instantiate(brick.gameObject, b.position, b.rotation);
                        if (w.GetComponentsInChildren<Renderer>().Any(r => r.isPartOfStaticBatch))
                        {
                            Object.Destroy(w);
                            break;
                        }
                        foreach (var c in w.GetComponentsInChildren<Collider>()) Object.Destroy(c);
                        Keep(w);
                        whole.Add(w);
                    }
                    if (whole.Count == bits.Count) smashed.AddRange(bits.Select(b => b.gameObject));
                    else
                    {
                        foreach (var w in whole) Object.Destroy(w);
                        whole.Clear();
                        smashed.AddRange(bits.SelectMany(b => b.GetComponentsInChildren<Transform>(true)).Where(t => t.name == "Rubble").Select(t => t.gameObject));
                    }
                    float best = 1e9f;
                    for (float s = sR; s <= sF; s += .25f)
                    {
                        Vector3 q = line.At(s) - hole;
                        float d = q.x * q.x + q.z * q.z;
                        if (d < best)
                        {
                            best = d;
                            sW = s;
                        }
                    }
                }
                foreach (var g in smashed) g.SetActive(false);
                crashed.gameObject.SetActive(false);
                Pose(s0);
                Vector3 mouth = line.At(line.railFace) + Vector3.up * 2.6f, end0 = line.At(Mathf.Min(sR, sF));
                float sc = line.railFace + 26;                     // the camera's first place: down the line from the portal, on its left
                Vector3 c1 = Air(line.At(sc) + line.Left(sc) * 6.5f + Vector3.up * 2.4f, 1.5f);
                Vector3 c9 = Air(cp + Vector3.Cross(dir, Vector3.up) * 9 + dir * 6 + Vector3.up * 3.4f, 2.5f); // in the garden, ahead
                Vector3 p0 = P.ShotPos;
                Quaternion r0 = P.ShotRot;
                float tR = wait + t1, last = s0, puff = 0;
                bool going = false, hitStop = false, hitWall = false;
                Snd("train_arrive", "elevator", .9f, mouth);
                yield return Cine.Over(run, k =>
                                            {
                                                float t = k * run, s = S(t);
                                                Pose(s);
                                                var tr = train.transform;
                                                Vector3 o = tr.position, f = tr.forward, l = Vector3.Cross(Flat(f), Vector3.up);
                                                foreach (var w in wheels) w.Rotate(Vector3.right, (s - last) / (w.localPosition.y > .5f ? .55f : .42f) * Mathf.Rad2Deg, Space.Self);
                                                last = s;
                                                if (!going && t >= wait)
                                                {
                                                    going = true;
                                                    Snd("train_whistle", "whoosh", .8f, mouth);
                                                }
                                                if (s < sR && s > line.railFace - 1 && (puff += Cine.Dt) > .08f)
                                                {
                                                    puff = 0;
                                                    Fx.Smoke(tr.TransformPoint(0, 3.7f, 2.3f), 1, .7f);
                                                }
                                                if (!hitStop && s >= sR)
                                                {
                                                    hitStop = true;
                                                    if (stop) stop.gameObject.SetActive(true);
                                                    Fx.Dirt(end0 + Vector3.up * .6f, 18);
                                                    Fx.Dust(end0, 12, 1.4f);
                                                    Sfx.Play("bonk", .8f, end0);
                                                    P.Shake(.3f);
                                                }
                                                if (!hitWall && s >= sW - 1.6f && breach) // the nose is 1.85 m ahead of the front axle
                                                {
                                                    hitWall = true;
                                                    foreach (var g in whole) Object.Destroy(g);
                                                    foreach (var g in smashed) g.SetActive(true);
                                                    Fx.Dust(hole + Vector3.up, 24, 1.8f);
                                                    Fx.Dirt(hole + Vector3.up * 1.2f, 26);
                                                    Sfx.Play("boom", .45f, hole);
                                                    P.Shake(.35f);
                                                }
                                                if (s > sR && Random.value < .35f) Fx.Dust(o - f * 2, 1, .7f); // ploughing the garden
                                                // the camera: in from the swoop to beside the line, looking up it at the portal, then at the train
                                                // as it comes; taken along beside it as it passes; then on into the garden, ahead of where it stops
                                                float k1 = Mathf.SmoothStep(0, 1, Mathf.Clamp01(t / 1.4f));
                                                float seen = Mathf.SmoothStep(0, 1, Mathf.Clamp01((s - line.railFace + 1) / 12));
                                                Vector3 cam = Vector3.Lerp(p0, c1, k1), at = Vector3.Lerp(mouth, o + f * 3.3f + Vector3.up * 1.3f, seen);
                                                float w2 = Mathf.SmoothStep(0, 1, Mathf.Clamp01((s - front - (sc - 9)) / 13));
                                                cam = Vector3.Lerp(cam, o + l * 6.5f + Vector3.up * 2.6f - f, w2);
                                                at = Vector3.Lerp(at, o + f * 5 + Vector3.up * 1.2f, w2);
                                                float e = Mathf.SmoothStep(0, 1, Mathf.Clamp01((t - (tR - .3f)) / Mathf.Max(.1f, run - tR + .3f)));
                                                cam = Vector3.Lerp(cam, c9, e) + Vector3.up * (2.2f * Mathf.Sin(e * Mathf.PI)); // up over the garden wall
                                                at = Vector3.Lerp(at, o - f * 1.5f + Vector3.up * 1.1f, e);
                                                P.ShotPos = Air(cam, 1.5f);
                                                var want = Quaternion.LookRotation(at - P.ShotPos) * Sway(swayT += Cine.Dt);
                                                P.ShotRot = k1 < 1 ? Quaternion.Slerp(r0, want, k1) : want;
                                            });
                Object.Destroy(train);
                crashed.gameObject.SetActive(true);
                foreach (var g in smashed)
                    if (g) g.SetActive(true);
                Fx.Dust(cp, 30, 2.2f);
                Fx.Dirt(cp + Vector3.up, 30);
                Sfx.Play("boom", .9f, cp);
                Sfx.Play("bonk", .8f, cp);
                Hud.I.Flash(new Color(1, 1, 1, .35f), .04f);
                P.Shake(.7f);
                yield return Cine.Wait(.12f);
                Cine.Unflash(.35f);
            }
            else
            {
                // no wreck in this world: come down behind where the player stands and look past them
                Vector3 g = Ground(P.transform.position + fwd * 12);
                yield return Fly(4.5f, new[] { P.ShotPos, Clear(Air(P.transform.position - fwd * 7 + Vector3.up * 6, 4), g + Vector3.up) }, new[] { g, g }, 0);
                Sfx.Play("boom", .9f, g);
                Fx.Dust(g, 24, 2);
                P.Shake(.6f);
            }
            yield return Until(speech, 12);
            Cine.Side(Drift(.35f, Flat(crashed ? crashed.position - P.ShotPos : P.ShotRot * Vector3.forward)));
            yield return SayOne(lines.ElementAtOrDefault(2));

            // 6-7: boots on the step; Bolt rolls up
            yield return Cine.Cut(() =>
                                  {
                                      P.ShotW = 1;
                                      P.ShotPos = eye;
                                      P.ShotRot = Quaternion.LookRotation(fwd - Vector3.up * .12f);
                                  });
            var bolt = BoltActor(Ground(eye + fwd * 10));
            Vector3 b0 = bolt ? bolt.position : Vector3.zero, b1 = Ground(eye + fwd * 2.7f);
            if (bolt)
            {
                Snd("robot_on", "robot_happy", .7f, b0);
                yield return Cine.Over(2.2f, k =>
                                             {
                                                 Vector3 p = Vector3.Lerp(b0, b1, Cine.Ease(k));
                                                 p.y = G.W.Height(p.x, p.z) + Mathf.Abs(Mathf.Sin(k * 18)) * .04f;
                                                 bolt.position = p;
                                                 bolt.rotation = Quaternion.LookRotation(Flat(eye - p));
                                                 // lane Y: a rate per second, not per frame (it followed faster at higher frame rates)
                                                 P.ShotRot = Quaternion.Slerp(P.ShotRot, Quaternion.LookRotation(p + Vector3.up * .7f - eye), 1 - Mathf.Exp(-Cine.Dt * 5));
                                             });
            }
            Lens.Focus(2.7f);
            Vector3 bp = (bolt ? bolt.position : b1) + Vector3.up * .55f;
            yield return Cine.Look(eye, bp, .6f);
            // lane Y: Bolt's three lines were 17 s of a locked-off frame; the camera leans in a little as he talks, then on the
            // last ("start with these ones") turns to the beds, and the player is left looking where it looks, so handing
            // control back is no move at all
            var talk = Say(lines.Skip(3));
            Vector3 lean = eye + (bp - eye).normalized * .45f - Vector3.up * .05f;
            int said = 0;
            Cine.Side(Cine.Over(14, k => { if (said == 0 && P.ShotW > .99f && !talk.done) P.ShotPos = Vector3.Lerp(eye, lean, Cine.Ease(k)); }));
            Vector3 beds = Ground(eye + Vector3.Cross(Vector3.up, fwd) * -2.5f + fwd * 3.5f);
            for (float t = 0; !talk.done; t += Cine.Dt)
            {
                if (bolt) bolt.position = new Vector3(bolt.position.x, G.W.Height(bolt.position.x, bolt.position.z) + Mathf.Abs(Mathf.Sin(t * 9)) * .03f, bolt.position.z);
                if (said == 0 && TalkBox.Current != null && TalkBox.Current == lines.ElementAtOrDefault(5))
                {
                    said = 1;
                    Face(beds);
                    var to = Quaternion.Euler(P.Pitch, P.Yaw, 0);
                    Vector3 p0 = P.ShotPos;
                    var r0 = P.ShotRot;
                    Cine.Shot++;
                    Cine.Side(Cine.Over(1.8f, k =>
                                             {
                                                 k = Cine.Ease(k);
                                                 P.ShotPos = Vector3.Lerp(p0, eye, k);
                                                 P.ShotRot = Quaternion.Slerp(r0, to, k);
                                             }));
                    if (bolt) Cine.Side(RollAway(bolt, Ground(bolt.position - fwd * 14 + Vector3.Cross(Vector3.up, fwd) * 6)));
                }
                yield return null;
            }
            if (bolt && said == 0) Cine.Side(RollAway(bolt, Ground(bolt.position - fwd * 14 + Vector3.Cross(Vector3.up, fwd) * 6)));
        }
        /// <summary>Lane Y: black on this frame, without the fade's transition.</summary>
        static void Black()
        {
            var e = Hud.I.Root.Q("fade");
            e.style.transitionDuration = new List<TimeValue> { new TimeValue(0) };
            Hud.I.FadeTo(1);
            e.schedule.Execute(() => e.style.transitionDuration = StyleKeyword.Null).StartingIn(50);
        }
        /// <summary>The logo fades in over the first shot and away again.</summary>
        static IEnumerator LogoCard(float at, float hold)
        {
            yield return Cine.Wait(at);
            yield return Cine.Over(.8f, Curtain.Logo);
            yield return Cine.Wait(hold);
            yield return Cine.Over(.8f, k => Curtain.Logo(1 - k));
        }
        /// <summary>Lightning flickering in the clouds over the dead Beetaloo.</summary>
        static IEnumerator Flicker(Vector3 top, float at, int n)
        {
            yield return Cine.Wait(at);
            for (int i = 0; i < n; i++)
            {
                Vector3 a = top + new Vector3(Random.Range(-20f, 20f), 45, Random.Range(-20f, 20f));
                Cine.Bolt(a, top + Vector3.up * Random.Range(2f, 12f), cyan, .35f, .4f);
                Snd("thunder_far", "boom", .35f);
                yield return Cine.Wait(Random.Range(.5f, 1.3f));
            }
        }
        /// <summary>A stand-in Bolt for scenes away from his dock.</summary>
        static Transform BoltActor(Vector3 at)
        {
            var src = Npc.All.Find(n => n.id == "bolt");
            GameObject g;
            if (src)
            {
                g = Object.Instantiate(src.gameObject);
                g.SetActive(true);
                Object.Destroy(g.GetComponent<Npc>());
                foreach (var c in g.GetComponentsInChildren<Collider>()) Object.Destroy(c);
            }
            else
                g = Prefab("RobotPlucker");
            if (!g) return null;
            Keep(g);
            g.transform.position = at;
            return g.transform;
        }
        static IEnumerator RollAway(Transform b, Vector3 to)
        {
            Vector3 a = b.position;
            yield return Cine.Over(2.5f, k =>
                                         {
                                             if (!b) return;
                                             Vector3 p = Vector3.Lerp(a, to, k * k);
                                             p.y = G.W.Height(p.x, p.z);
                                             b.position = p;
                                             b.rotation = Quaternion.Slerp(b.rotation, Quaternion.LookRotation(Flat(to - a)), .1f);
                                         });
        }

        // ---- gates -------------------------------------------------------------------------------------------
        /// <summary>The end of a gate being unlocked (Gate.Unlock): the camera pushes through and over the new area. The
        /// first gate, out of the Allotments, shows the dark town and the Beetaloo instead.</summary>
        public static IEnumerator GateScene(Gate g)
        {
            if (!G.Flags.Add("cut_gate" + g.zone)) yield break;
            yield return Inline("gate" + g.zone, g.zone == 0 ? TownReveal(g) : Sweep(g));
        }
        static IEnumerator Sweep(Gate g)
        {
            Vector3 gp = g.transform.position, toP = Flat(P.transform.position - gp), into = -toP;
            var speech = Say(Story.Gates.TryGetValue(g.zone, out var l) ? l : new Line[0]);
            Lens.Off();
            yield return Fly(5.4f, new[] { P.ShotPos, Air(gp + Vector3.up * 3.4f + toP * 1.2f, 2.8f), Air(gp + into * 16 + Vector3.up * 8, 6), Air(gp + into * 30 + Vector3.up * 14, 10) },
                             new[] { gp + Vector3.up * 1.5f, gp + into * 22, gp + into * 60 + Vector3.up * 2 });
            // lane Y: the flight stopped dead and held for up to 11 s; it drifts on into the new land while the line plays
            Cine.Side(Drift(.6f));
            yield return Until(speech, 10);
        }
        static IEnumerator TownReveal(Gate g)
        {
            Vector3 gp = g.transform.position, toP = Flat(P.transform.position - gp), into = -toP;
            var bb = Beetaloo;
            Vector3 town = Town, volt = bb.center, top = new Vector3(bb.center.x, bb.max.y, bb.center.z);
            Story.Gates.TryGetValue(0, out var first);
            var speech = Say((first ?? new Line[0]).Concat(Cut("town_reveal").Take(1)));
            Vector3 high = Air(gp + into * 10 + Vector3.up * 15, 12);
            yield return Fly(6, new[] { P.ShotPos, Air(gp + Vector3.up * 4.5f + toP * 1.5f, 3), Air(gp + into * 4 + Vector3.up * 11, 8), high },
                             new[] { gp + Vector3.up * 1.5f, town, town });
            // lane Y: drift on over the town while the words play (it held a still frame for 8 s)
            Cine.Side(Drift(.5f));
            yield return Until(speech, 14);
            // and out there, on the horizon: lane Y: a long lens, so the Beetaloo fills the frame instead of being a speck
            speech = Say(Cut("town_reveal").Skip(1));
            Cine.Side(Flicker(top, 1.6f, 3));
            Vector3 h0 = P.ShotPos;
            float fov0 = P.ShotFov;
            Cine.Side(Cine.Over(4.5f, k => P.ShotFov = Mathf.Lerp(fov0, 28, k * k * k * (k * (6 * k - 15) + 10))));
            yield return Fly(4.5f, new[] { h0, h0 + Vector3.up * 1.5f + Flat(volt - h0) * 3 }, new[] { town, volt + Vector3.up * 6 });
            yield return Until(speech, 10);
            yield return Cine.Wait(.4f);
        }

        // ---- Thunder Stones ------------------------------------------------------------------------------------
        /// <summary>A stone wakes: a low angle on it, lightning, and the runes light up.</summary>
        public static void StoneWake(StandingStone s) => Queue("stone" + s.id, StoneBody(s));
        static IEnumerator StoneBody(StandingStone s)
        {
            Vector3 sp = s.transform.position, toP = Flat(P.transform.position - sp), side = Vector3.Cross(Vector3.up, toP);
            Lens.Focus(4.5f);
            yield return Cine.Look(Clear(Air(sp + toP * 4.6f + side * 1.3f + Vector3.up * .45f, .4f), sp + Vector3.up * 1.2f, s.transform), sp + Vector3.up * 2.4f, .8f);
            var speech = Say(Cut("stone_wake"));
            yield return Cine.Wait(.35f);
            Snd("stone_wake", "stone", 1, sp);
            Strike(sp + Vector3.up * 3, violet);
            yield return Cine.Wait(.25f);
            Strike(sp + Vector3.up * 3, violet, .7f);
            for (int i = 0; i < 16; i++)
            {
                float a = i * Mathf.PI / 8;
                Fx.Sparkle(sp + new Vector3(Mathf.Cos(a), .15f, Mathf.Sin(a)) * 1.8f, violet, 4, 1.4f);
            }
            yield return Fly(2.4f, new[] { P.ShotPos, P.ShotPos + Vector3.up * .8f - toP * .6f }, new[] { sp + Vector3.up * 2.4f, sp + Vector3.up * 3.2f });
            yield return Until(speech, 6);
        }

        // ---- the Storm Bridge --------------------------------------------------------------------------------------
        /// <summary>The eighth stone: a storm over the square, eight strikes, and the bridge rises out of the sea.</summary>
        public static void StormBridge() => Queue("storm_bridge", StormBody(), () =>
                                                                             {
                                                                                 G.Flags.Add("bridge");
                                                                                 Weather.Force(null); // the storm clears by itself
                                                                                 Beets.StormBridge.Pose(1);
                                                                                 G.Advance(10);
                                                                                 G.Achieve("portal");
                                                                                 if (!G.Tools.Contains("ThunderRod")) Story.Give("ThunderRod");
                                                                                 Story.Event("bridge");
                                                                                 G.Dirty();
                                                                                 G.Save();
                                                                             });
        static IEnumerator StormBody()
        {
            var lines = Cut("storm_bridge");
            var stones = Object.FindObjectsByType<StandingStone>(FindObjectsSortMode.None);
            Vector3 c = Town;
            if (stones.Length > 0) c = stones.Aggregate(Vector3.zero, (a, s) => a + s.transform.position) / stones.Length;
            Array.Sort(stones, (a, b) => Mathf.Atan2(a.transform.position.z - c.z, a.transform.position.x - c.x)
                                         .CompareTo(Mathf.Atan2(b.transform.position.z - c.z, b.transform.position.x - c.x)));
            Story.Event("storm_start");
            Music("bridge");
            var dark = new Color(.05f, .03f, .12f, .42f);
            Hud.I.Flash(dark, 2.5f);
            // the sky closes in at once (Bolt's "a storm is coming" call would be late by now). Lane Y: rolled in over two
            // and a half seconds, with the tint, instead of snapped on the first frame
            G.Flags.Add("radio_storm");
            Weather.Force(true);
            Weather.Rush = 14;
            var speech = Say(lines.Take(3));
            float a0 = Mathf.Atan2(P.transform.position.z - c.z, P.transform.position.x - c.x) * Mathf.Rad2Deg;
            yield return Fly(6.5f, Ring(c, 36, 22, a0 - 30, a0 + 40, 4), new[] { c + Vector3.up * 2 }, 2.2f);
            foreach (var s in stones)
            {
                Strike(s.transform.position + Vector3.up * 3, cyan, .8f);
                yield return Cine.Wait(.24f);
            }
            yield return Cine.Wait(.3f);
            foreach (var s in stones) Strike(s.transform.position + Vector3.up * 3, Color.white, 1.3f);
            Hud.I.Flash(new Color(1, 1, 1, .85f), .04f);
            P.Shake(.8f);
            yield return Cine.Wait(.14f);
            Hud.I.Flash(dark, .5f);
            yield return Until(speech, 10);

            // the east coast: the sea churns and the bridge comes up
            bool b = Beets.StormBridge.Any;
            Vector3 s0 = b ? Beets.StormBridge.Start0 : new Vector3(272, 2, 10), s1 = b ? Beets.StormBridge.End0 : new Vector3(306, 2, 10), m = (s0 + s1) / 2;
            Vector3 along = Flat(s1 - s0), side = Vector3.Cross(Vector3.up, along);
            if (G.W.Height(m.x + side.x * 30, m.z + side.z * 30) > G.W.Height(m.x - side.x * 30, m.z - side.z * 30)) side = -side;
            Vector3 from = m + side * 30 + Vector3.up * 9 - along * 12;
            yield return CutTo(from, m);
            Story.Event("bridge_rising");
            Snd("bridge_rise", "elevator", 1, m);
            speech = Say(lines.Skip(3));
            Cine.Side(Fly(9, new[] { from, from + along * 14 + Vector3.up * 2 }, new[] { s0, m, s1 }, 0));
            if (b)
                yield return Beets.StormBridge.Rise(7.5f);
            else
                for (float t = 0; t < 7; t += Cine.Dt)
                {
                    if (Random.value < .2f) Fx.Splash(Vector3.Lerp(s0, s1, Random.value) + Vector3.up * .3f);
                    yield return null;
                }
            // the storm clears. Lane Y: the dark tint fades as the sky clears over five seconds (a gold tint swapped in for
            // the dark one in a single frame, a sepia pop)
            Cine.Unflash(3);
            Weather.Force(false);
            Weather.Rush = 7;
            yield return Until(speech, 14);
            yield return Cine.Wait(.6f);
        }

        // ---- the ending --------------------------------------------------------------------------------------------
        static BigLever lever;
        /// <summary>The big lever: the Beetaloo lights up, the island lights up, and everyone dances.</summary>
        public static void Ending(BigLever l)
        {
            lever = l;
            Queue("ending", EndingBody(l), () =>
                                           {
                                               EndParty();
                                               G.Finished = true;
                                               G.Flags.Add("finished");
                                               G.Flags.Add("lights");
                                               G.Advance(13);
                                               G.Achieve("end");
                                               if (lever) lever.Pose(1);
                                               Story.Event("finished");
                                               G.Dirty();
                                               G.Save();
                                               Queue("post_credits", PostCredits(), Finale);
                                           });
        }
        /// <summary>Lane P4: the ending's sky. 20.25 is just after sunset: the sun gone, a deep violet sky with an ember glow
        /// low in the west, lamps on; a day sky starts from DuskFrom, the warm late afternoon.</summary>
        const float EndDusk = 20.25f, DuskFrom = 18.4f;
        static readonly List<Npc> dancers = new List<Npc>();
        static void EndParty()
        {
            DayNight.Show(-1); // lane P4: the player's own hour again, under the black after the credits (or a skip)
            if (!Party) return;
            Party = false;
            foreach (var n in dancers)
                if (n)
                    n.GoHome();
            dancers.Clear();
            Curtain.NoCredits();
            Npc.PlaceAll();
        }
        static IEnumerator EndingBody(BigLever l)
        {
            var lines = Cut("ending");
            Line L(int i) => lines.ElementAtOrDefault(i);
            Vector3 lp = l.transform.position, toP = Flat(P.transform.position - lp), side = Vector3.Cross(Vector3.up, toP);
            var bt = Find("Beetaloo");
            var bb = Beetaloo;
            Vector3 bc = bb.center, foot = new Vector3(bc.x, bb.min.y, bc.z);
            float tall = bb.size.y, wide = Mathf.Max(bb.extents.x, bb.extents.z);

            // 1: the lever
            Lens.Focus(2.6f);
            yield return Cine.Look(Clear(lp + toP * 2.5f + side * 1.3f + Vector3.up * 1.5f, lp + Vector3.up, l.transform), lp + Vector3.up, .7f);
            yield return SayOne(L(0));
            yield return l.Pull();
            P.Shake(.3f);
            Lens.Off();

            // 2-3: the Beetaloo wakes, red then gold, from the bottom up
            Vector3 out1 = Flat(lp - bc);
            Vector3 low = Air(foot + out1 * (wide * 1.9f + 6) + Vector3.up * 2, 1.5f);
            // lane P4: dusk falls as the island lights up, so the party's fireworks show whatever hour the player finishes
            // (in daylight the shells were faint). Under this cut a day sky jumps to late afternoon, then the sun goes down
            // through the Beetaloo waking and the wave of light; a night sky eases to dusk. The clock itself runs on, and
            // EndParty gives the player's hour back under the black after the credits.
            float hr = DayNight.Hour;
            yield return Cine.Cut(() =>
                                  {
                                      P.ShotW = 1;
                                      P.ShotPos = low;
                                      P.ShotRot = Quaternion.LookRotation(foot + Vector3.up * tall * .25f - low);
                                      DayNight.Show(EndDusk, 16, hr >= 6 && hr < DuskFrom ? DuskFrom : -1);
                                  });
            Snd("beetaloo_on", "elevator", 1, bc);
            var speech = Say(new[] { L(1), L(2) });
            var rings = new List<Beam>();
            Cine.Side(Fly(4.5f, new[] { low, low + Vector3.up * tall * .5f - out1 * 3 }, new[] { foot + Vector3.up * tall * .25f, bc + Vector3.up * tall * .45f }, 0));
            for (float t = 0, next = 0; t < 4.5f; t += Cine.Dt)
            {
                float k = t / 4.5f;
                if (bt) Cine.Glow(bt, Color.Lerp(new Color(1, .2f, .25f), gold, k) * 2.2f, Mathf.Min(1, k * 1.4f));
                if (t > next)
                {
                    next += .45f;
                    var r = Cine.Light(foot + Vector3.up * tall * k * .9f, wide * 1.05f, tall * .1f, Color.Lerp(new Color(1, .25f, .3f), gold, k), .6f);
                    r.life = 5;
                    rings.Add(Keep(r));
                    Sfx.Play("zap", .3f, bc, .6f + k);
                }
                P.Shake(k * .25f);
                yield return null;
            }
            var column = Keep(Cine.Light(foot, wide * .45f, 140, gold, 1));
            Strike(new Vector3(bc.x, bb.max.y, bc.z), gold, 1.5f);
            Hud.I.Flash(new Color(1, .9f, .6f, .6f), .05f);
            yield return Cine.Wait(.15f);
            Cine.Unflash(.4f);
            yield return Until(speech, 12);

            // 4: a wave of light rolls out across the whole island
            Story.Event("lights_on");
            G.Flags.Add("lights");
            Vector3 wfrom = bc + Vector3.up * (tall + 45) + Vector3.right * 40 + Vector3.forward * -30;
            yield return CutTo(wfrom, Town);
            var spots = new List<Vector3> { Town };
            foreach (var x in Object.FindObjectsByType<Interactable>(FindObjectsSortMode.None))
                if (x is Gate || x is StandingStone || x is Npc || x is SellChute) spots.Add(x.transform.position);
            spots.Sort((a, b) => (a - bc).sqrMagnitude.CompareTo((b - bc).sqrMagnitude));
            Cine.Side(Wave(spots, bc));
            yield return Fly(6.5f, new[] { wfrom, wfrom + new Vector3(-60, -10, 25) }, new[] { (bc + Town) / 2, Town }, 0);

            // 5: the party
            Party = true;
            Music("party");
            Vector3 pc = Ground(lp + out1 * 10);
            Vector3 face = Flat(pc - bc);
            dancers.Clear();
            var cast = new[] { "dj", "bolt", "trix", "mayor", "tilly", "prof", "mother", "captain", "sven", "dusty" };
            int slot = 0;
            foreach (var id in cast)
            {
                var n = Npc.All.Find(x => x.id == id && x.gameObject.activeSelf) ?? Npc.All.Find(x => x.id == id);
                if (!n) continue;
                n.gameObject.SetActive(true);
                Vector3 at;
                if (id == "dj")
                    at = pc - face * 3.5f;
                else
                {
                    float a = (slot++ - 4) * 21 * Mathf.Deg2Rad;
                    at = pc + (Quaternion.Euler(0, a * Mathf.Rad2Deg, 0) * face) * 4.2f;
                }
                n.Dance(Ground(at));
                dancers.Add(n);
            }
            Cine.Side(Fireworks(pc + face * -12));
            // lane P4: a warm, shadowless light over the dance floor (the party's lanterns): at the ending's dusk the cast
            // stood as silhouettes against the afterglow. The trailer's party shot (D07) is lit the same way (tr fill).
            var fill = Keep(new GameObject("Party fill").AddComponent<Light>());
            fill.type = LightType.Point;
            fill.transform.position = pc + Vector3.up * 3.5f + face * 2;
            fill.range = 16;
            fill.intensity = 5;
            fill.color = new Color(1, .82f, .66f);
            fill.shadows = LightShadows.None;
            fill.renderMode = LightRenderMode.ForcePixel;
            Vector3 orbitC = pc + Vector3.up * 1.2f;
            // lane P4: the light column, at full strength for the wake and the wave, is turned down under the cut. Over the party
            // it stood beside every camera as a flat, blown-out yellow wall (a quarter of the credits' frame).
            Vector3 p0 = Air(pc + face * 12 + Vector3.up * 3.5f, 2);
            yield return Cine.Cut(() =>
                                  {
                                      P.ShotW = 1;
                                      P.ShotPos = p0;
                                      P.ShotRot = Quaternion.LookRotation(orbitC - p0);
                                      if (column) column.Set(.45f);
                                      // lane P5: and the Beetaloo's own glow, from the wake's 2.2x gold to the trailer's 1.2x: behind the
                                      // party and the credits it burned out to a flat pale-yellow shape, and the white names over it were lost
                                      if (bt) Cine.Glow(bt, gold * 1.2f, 1);
                                  });
            for (int i = 3; i < lines.Length - 1; i++)
            {
                var who = dancers.Find(d => d.id == lines[i].who);
                if (who)
                {
                    Vector3 h = who.Head, to = Flat(P.ShotPos - h);
                    Lens.Focus(2.8f);
                    Vector3 cf = Clear(h + to * 2.8f + Vector3.up * .2f + Vector3.Cross(Vector3.up, to) * .6f, h, who.transform);
                    Cine.Side(Cine.Look(cf, h - Vector3.up * .3f, PanSec(cf, h - Vector3.up * .3f, .6f)));
                }
                yield return SayOne(lines[i]);
            }
            // Bolt has the last word
            var bolt = dancers.Find(d => d.id == "bolt");
            if (bolt)
            {
                bolt.Dancing = false;
                Vector3 h = bolt.Head, to = Flat(P.ShotPos - h);
                Vector3 cf = Clear(h + to * 2.4f + Vector3.up * .15f, h, bolt.transform);
                Cine.Side(Cine.Look(cf, h - Vector3.up * .25f, PanSec(cf, h - Vector3.up * .25f, .7f)));
            }
            yield return SayOne(lines.LastOrDefault(), 1);
            if (bolt) bolt.Dancing = true;
            Lens.Off();

            // 6: credits roll up the side over the party. Lane Y: through black onto the orbit; the orbit started 10-15 m from
            // Bolt's close-up with no blend, a 438 m/s jump on screen
            float a1 = Mathf.Atan2(face.z, face.x) * Mathf.Rad2Deg;
            var ring = Ring(pc, 13, 4, a1 - 70, a1 + 70, 7);
            yield return Cine.Cut(() =>
                                  {
                                      P.ShotPos = ring[0];
                                      P.ShotRot = Quaternion.LookRotation(orbitC - ring[0]);
                                      TalkBox.Hide(); // lane P4: Bolt's last line stayed up through the credits, under the names
                                  });
            var roll = Curtain.Credits(Credits());
            Cine.Side(Fly(42, ring, new[] { orbitC }, 0));
            for (float t = 0; t < 40; t += Cine.Dt)
            {
                float H = Hud.I.Root.resolvedStyle.height, h = roll.resolvedStyle.height;
                if (!float.IsNaN(h)) roll.style.translate = new Translate(0, -(t / 40) * (h + H));
                yield return null;
            }
            foreach (var r in rings)
                if (r)
                    r.Kill();
            if (column) column.Kill();
            Hud.I.FadeTo(1);
            yield return Cine.Wait(.8f);
        }
        /// <summary>Lane AD: a move from one dancer to the next takes as long as its turn and travel need: the flat .6 s looks
        /// panned at about 200 degrees a second. Eased (smoothstep), so the peak is 1.5x the average: here about 110 deg/s, 9 m/s.</summary>
        static float PanSec(Vector3 from, Vector3 at, float min)
        {
            float a = Quaternion.Angle(P.ShotRot, Quaternion.LookRotation(at - from)), d = (P.ShotPos - from).magnitude;
            return Mathf.Clamp(Mathf.Max(a / 75f, d / 6f), min, 1.4f);
        }
        static IEnumerator Wave(List<Vector3> spots, Vector3 from)
        {
            float t = 0;
            foreach (var p in spots)
            {
                float at = (p - from).magnitude / 140;
                while (t < at)
                {
                    t += Cine.Dt;
                    yield return null;
                }
                var b = Keep(Cine.Light(p, 1.3f, 45, gold, .85f));
                b.life = 7;
                Fx.Sparkle(p + Vector3.up * 2, gold, 8, 2);
            }
        }
        static IEnumerator Fireworks(Vector3 c)
        {
            Color[] cols = { new Color(1, .3f, .5f), new Color(.4f, .9f, 1), new Color(1, .85f, .3f), new Color(.6f, 1, .4f), new Color(.85f, .5f, 1) };
            while (Party)
            {
                // lane P3: burst in the sky of the shot on screen. Round c, 22-34 m up, they were 50 degrees above the party's
                // cameras (12-13 m from the cast, looking level at them) and never in frame. Now 40-55 m out along the
                // camera's view, a tenth to half way up its frame (above that the letterbox cuts them), beside or behind the Beetaloo.
                Vector3 b, a;
                if (P && P.cam)
                {
                    Vector3 fw = P.ShotRot * Vector3.forward, dir = Quaternion.AngleAxis(Random.Range(-28f, 28f), Vector3.up) * Flat(fw);
                    float half = P.cam.fieldOfView * .5f,
                          el = Mathf.Clamp(Mathf.Asin(Mathf.Clamp(fw.y, -1, 1)) * Mathf.Rad2Deg + half * Random.Range(.1f, .55f), 6, 60) * Mathf.Deg2Rad,
                          d = Random.Range(40f, 55f);
                    b = P.ShotPos + dir * (Mathf.Cos(el) * d) + Vector3.up * (Mathf.Sin(el) * d);
                    a = Ground(b + new Vector3(Random.Range(-4f, 4f), 0, Random.Range(-4f, 4f)));
                    b.y = Mathf.Max(b.y, a.y + 14);
                }
                else
                {
                    a = c + new Vector3(Random.Range(-25f, 25f), 0, Random.Range(-25f, 25f));
                    b = a + new Vector3(Random.Range(-4f, 4f), Random.Range(22f, 34f), Random.Range(-4f, 4f));
                }
                var col = cols[Random.Range(0, cols.Length)];
                for (float k = 0; k < 1 && Party; k += Time.deltaTime / .8f)
                {
                    Fx.Sparkle(Vector3.Lerp(a, b, 1 - (1 - k) * (1 - k)), Color.Lerp(col, Color.white, .6f), 3, .3f);
                    yield return null;
                }
                // lane P3: Fx.Shell as the trailer's (lane P2): Sparkle's stars alone read as specks from the party camera
                Fx.Shell(b, col, Random.Range(10f, 14f));
                Fx.Sparkle(b, Color.white, 30, 5);
                Snd("firework", "pop", .5f, b, Random.Range(.7f, 1.1f));
                yield return new WaitForSeconds(Random.Range(.1f, .5f));
            }
        }
        static string[] Credits()
        {
            var l = new List<string> { "#Quadrillion Beets 2", "Electric Beetaloo", "", "#Starring" };
            foreach (var id in new[] { "bolt", "trix", "mayor", "tilly", "prof", "mother", "captain", "sven", "dusty", "dj" })
                l.Add(Story.Who(id).name);
            l.AddRange(new[] { "and you, the Beet in Boots", "", "#Also starring", $"{G.TotalSold:N0} beets", "", "#Made with", "Unity, Blender and Python",
                               "and a great deal of beetroot", "", "#Thank you for playing" });
            return l.ToArray();
        }

        // ---- after the credits -----------------------------------------------------------------------------------------
        static IEnumerator PostCredits()
        {
            var lines = Cut("post_credits");
            Vector3 spot = Ground(P.Spawn + new Vector3(4, 0, 3));
            var bolt = BoltActor(spot);
            Vector3 dir = Flat(Town - spot);
            if (bolt) bolt.rotation = Quaternion.LookRotation(dir);
            Vector3 eye = Air(spot + dir * 3.4f + Vector3.Cross(Vector3.up, dir) * 1.2f + Vector3.up * .5f, .4f);
            Hud.I.FadeTo(1);
            yield return Cine.Wait(.4f);
            P.ShotW = 1;
            P.ShotPos = eye;
            P.ShotRot = Quaternion.LookRotation(spot + Vector3.up * .5f - eye);
            Hud.I.Flash(new Color(0, .01f, .06f, .55f), .01f);
            Hud.I.FadeTo(0);
            Lens.Focus(3.4f);
            yield return SayOne(lines.ElementAtOrDefault(0), .6f);
            yield return SayOne(lines.ElementAtOrDefault(1), .2f);
            // one more
            Vector3 pop = Ground(spot + dir * 1.4f);
            Fx.Dirt(pop, 14);
            Sfx.Play("pop", 1, pop);
            var beet = Prefab("GiantBeet");
            if (beet)
            {
                Keep(beet);
                beet.transform.localScale *= .12f;
                Cine.Side(Cine.Over(.5f, k => beet.transform.position = pop - Vector3.up * .3f * (1 - Cine.Bounce(k))));
            }
            yield return Cine.Wait(.6f);
            yield return SayOne(lines.ElementAtOrDefault(2), .5f);
            yield return SayOne(lines.ElementAtOrDefault(3), .8f);
            Hud.I.FadeTo(1);
            yield return Cine.Wait(1.2f);
        }
        /// <summary>The last card, as in the first game: what you did, and keep farming or go back to the title.</summary>
        static void Finale()
        {
            Hud.I.Flash(Color.clear, 0);
            if (Director.I) Director.I.StartCoroutine(FinaleCard());
        }
        static IEnumerator FinaleCard()
        {
            while (Cine.Playing) yield return null;
            P.Frozen = true;
            Hud.I.ShowHud(false);
            var c = Hud.I.Root.El("fill", "credits");
            c.pickingMode = PickingMode.Position;
            var lg = c.El("logo");
            lg.style.backgroundImage = Ui.Tex("logo");
            lg.style.width = 760;
            lg.style.height = 380;
            c.Text($"You sold {G.TotalSold:N0} beets in {(int)G.PlayTime / 3600}h {(int)G.PlayTime / 60 % 60}m", "h").style.fontSize = 34;
            c.Text("The lights are back on in Beetsburg.").style.marginBottom = 30;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            Hud.I.FadeTo(0);
            Menus.I.Extra = c;
            void Done()
            {
                Menus.I.Extra = null;
                In.Hush();
                c.RemoveFromHierarchy();
                P.Frozen = false;
            }
            c.Button("Keep farming", "btn alt", () =>
                                                {
                                                    Done();
                                                    Hud.I.ShowHud(true);
                                                    Cursor.lockState = CursorLockMode.Locked;
                                                    Cursor.visible = false;
                                                    G.Save();
                                                });
            c.Button("Title screen", "btn", () =>
                                            {
                                                Done();
                                                G.Save();
                                                Menus.I.Title();
                                            });
            if (!Settings.Phone) c.Button("Buy me a coffee", "btn gold", Menus.Coffee);
        }
    }

    /// <summary>
    /// Depth of field for cutscenes: a global volume of its own holding only a Gaussian depth of field, faded in and out
    /// by weight, so the main post-processing profile (owned by the graphics code) is never touched. Off on low quality.
    /// </summary>
    public static class Lens
    {
        static Volume v;
        static DepthOfField dof;
        static float want, dist = 6;
        public static void Focus(float d)
        {
            Make();
            want = GrassField.Quality < .5f ? 0 : 1;
            dist = d;
        }
        /// <summary>The lens volume, off. Prewarm makes it at start-up so its blur passes are compiled before the first
        /// cutscene (made there, they stalled its first frame 60-75 ms).</summary>
        public static void Make()
        {
            if (!v)
            {
                var g = new GameObject("StoryLens");
                Object.DontDestroyOnLoad(g);
                v = g.AddComponent<Volume>();
                v.isGlobal = true;
                v.priority = 50;
                v.weight = 0;
                var p = ScriptableObject.CreateInstance<VolumeProfile>();
                dof = p.Add<DepthOfField>(true);
                dof.mode.Override(DepthOfFieldMode.Gaussian);
                dof.highQualitySampling.Override(false);
                dof.gaussianMaxRadius.Override(1.2f);
                v.sharedProfile = p;
                v.enabled = false;
            }
        }
        public static void Off() => want = 0;
        public static void Tick(float dt)
        {
            if (!v) return;
            v.weight = Mathf.MoveTowards(v.weight, want, dt * 2.5f);
            v.enabled = v.weight > 0;
            dof.gaussianStart.value = Mathf.Lerp(dof.gaussianStart.value, dist + 1.2f, dt * 4);
            dof.gaussianEnd.value = Mathf.Lerp(dof.gaussianEnd.value, dist * 4 + 10, dt * 4);
        }
    }

    /// <summary>
    /// Lane Y: a soft key light on whoever the player is talking to, when their face would otherwise be in the dark: at
    /// night, or out of the sun (Tilly behind her counter in the Shed was a silhouette at a 32-degree lens). A warm point
    /// light above and to one side of the camera, no shadows, eased in and out; it does nothing in daylight.
    /// </summary>
    public static class TalkKey
    {
        static Light l;
        static float want, k;
        static readonly RaycastHit[] hits = new RaycastHit[8];
        public static void On(Vector3 cam, Vector3 head, Transform who)
        {
            if (!l)
            {
                var g = new GameObject("TalkKey");
                Object.DontDestroyOnLoad(g);
                l = g.AddComponent<Light>();
                l.type = LightType.Point;
                l.shadows = LightShadows.None;
                l.color = new Color(1, .88f, .75f);
                l.intensity = 0;
                l.enabled = false;
            }
            // out of the sun: anything between the face and the sun that is not the speaker
            float shade = 0;
            if (DayNight.SunDir.y > .02f)
            {
                int n = Physics.RaycastNonAlloc(head, DayNight.SunDir, hits, 120, ~0, QueryTriggerInteraction.Ignore);
                for (int i = 0; i < n; i++)
                    if (!who || !hits[i].transform.IsChildOf(who))
                    {
                        shade = .85f;
                        break;
                    }
            }
            want = Mathf.Max(DayNight.Night, shade);
            Vector3 to = head - cam;
            float d = to.magnitude;
            Vector3 side = Vector3.Cross(Vector3.up, to / Mathf.Max(d, .01f));
            l.transform.position = cam + to * .3f + Vector3.up * .45f + side * .55f;
            l.range = d * 2 + 1;
        }
        public static void Off() => want = 0;
        public static void Tick(float dt)
        {
            if (!l) return;
            k = Mathf.MoveTowards(k, want, dt * 2);
            l.intensity = k * 2.2f;
            l.enabled = k > 0;
        }
    }
}
