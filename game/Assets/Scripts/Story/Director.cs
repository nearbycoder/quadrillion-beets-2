using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Runs the story while you play: Bolt's radio calls (queued, never over a cutscene or a conversation, with a blip
    /// on and off), the cutscenes the world earns (the arrival, each Thunder Stone, the Storm Bridge), where the cast
    /// stand, and the name tags over their heads. It watches the game for the story events nothing else reports, so
    /// gameplay code only has to call Story.Event for the rest. It adds itself to the scene.
    /// </summary>
    [DefaultExecutionOrder(60)]
    public class Director : MonoBehaviour
    {
        public static Director I;
        Game G;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (FindFirstObjectByType<Game>() && !FindFirstObjectByType<Director>()) new GameObject("Story").AddComponent<Director>();
        }
        void Awake() => I = this;
        void Start()
        {
            G = Game.I;
            Story.Load();
            Story.OnEvent += On;
        }
        void OnDestroy() => Story.OnEvent -= On;

        bool playing;
        float pollT, placeT, owedT, idleT;
        void Update()
        {
            if (!G) return;
            float dt = Time.unscaledDeltaTime;
            Lens.Tick(dt);
            TalkKey.Tick(dt);
            if (G.InMenu)
            {
                if (playing) Leave();
                playing = false;
                return;
            }
            if (!playing)
            {
                playing = true;
                Enter();
            }
            Scenes.Pump();
            if (G.Paused) return;
            TalkBox.Tick(dt);
            Npc.Tags();
            Radio(dt);
            Idle(dt);
            if ((pollT -= dt) < 0)
            {
                pollT = .4f;
                Poll();
            }
            if ((placeT -= dt) < 0)
            {
                placeT = 1;
                Npc.PlaceAll();
            }
            if ((owedT -= dt) < 0)
            {
                owedT = 5;
                Story.Owed();
            }
        }

        // ---- the radio -------------------------------------------------------------------------------------
        readonly List<Call> calls = new List<Call>();
        readonly Dictionary<string, float> lastAt = new Dictionary<string, float>();
        readonly Dictionary<string, int> lastPick = new Dictionary<string, int>();
        Call call;
        int line;
        float lineT, quiet;
        void On(string name)
        {
            if (!G || G.InMenu) return;
            Story.Load();
            bool fresh = !G.Flags.Contains("radio_" + name);
            List<Call> again = null;
            foreach (var c in Story.Radio)
            {
                if (c.on != name || !Story.When(c.when)) continue;
                if (!c.repeat)
                {
                    if (fresh) calls.Add(c);
                }
                else
                    (again ??= new List<Call>()).Add(c);
            }
            if (fresh && calls.Exists(c => c.on == name))
            {
                G.Flags.Add("radio_" + name);
                G.Flags.Add(Owe + name); // saved with the farm until the call has played (lane AE: a save in between lost it)
            }
            if (again == null || fresh && calls.Exists(c => c.on == name)) return;
            // the ones that come round again: one at a time, not too often, and never the same one twice running
            float now = Time.unscaledTime, gap = name == "idle" ? 240 : name == "field_done" ? 50 : 40;
            if (lastAt.TryGetValue(name, out float t) && now - t < gap || calls.Count > 1) return;
            lastAt[name] = now;
            lastPick.TryGetValue(name, out int last);
            int i = again.Count == 1 ? 0 : Random.Range(0, again.Count - 1);
            if (again.Count > 1 && i >= last) i++;
            lastPick[name] = i;
            calls.Add(again[i]);
        }
        /// <summary>Flag of a one-off call that was queued but has not finished playing yet.</summary>
        const string Owe = "radio_owe_";
        /// <summary>A loaded farm still owes these calls: queue them again (if they still make sense).</summary>
        void Replay()
        {
            Story.Load();
            var owed = new List<string>();
            foreach (var f in G.Flags)
                if (f.StartsWith(Owe)) owed.Add(f.Substring(Owe.Length));
            foreach (var name in owed)
            {
                bool any = false;
                foreach (var c in Story.Radio)
                    if (c.on == name && !c.repeat && Story.When(c.when))
                    {
                        calls.Add(c);
                        any = true;
                    }
                if (!any) G.Flags.Remove(Owe + name);
            }
        }
        void Radio(float dt)
        {
            bool blocked = Cine.Playing || Scenes.Busy || TalkBox.Open || Menus.I.Open || Menus.I.Extra != null;
            if (call != null && blocked)
            {
                // something more important: hang up, and call back from the start afterwards (lane Y: the line fades
                // over a fifth of a second; a hard stop clicked and cut the word in half)
                Voice.Fade(.2f);
                RadioCard.Hide();
                calls.Insert(0, call);
                call = null;
                quiet = 1.5f;
                return;
            }
            if (call == null)
            {
                if ((quiet -= dt) > 0 || blocked || calls.Count == 0) return;
                call = calls[0];
                calls.RemoveAt(0);
                line = -1;
                lineT = .35f;
                Snd("radio_on", "robot_on");
            }
            if ((lineT -= dt) > 0) return;
            if (++line >= call.lines.Length)
            {
                Snd("radio_off", "click");
                RadioCard.Hide();
                if (!call.repeat && !calls.Exists(c => c.on == call.on)) G.Flags.Remove(Owe + call.on);
                call = null;
                quiet = 2.5f;
                return;
            }
            var l = call.lines[line];
            RadioCard.Show(l);
            lineT = Mathf.Max(Voice.Say(l, true), Voice.Estimate(l.text)) + .5f;
        }
        static readonly Dictionary<string, bool> has = new Dictionary<string, bool>();
        static void Snd(string want, string old)
        {
            if (!has.TryGetValue(want, out bool ok)) has[want] = ok = Resources.Load<AudioClip>("Audio/" + want) || Resources.Load<AudioClip>("Audio/" + want + "_1");
            Sfx.Play(ok ? want : old, .55f);
        }
        /// <summary>Nobody has touched anything for a while: Bolt checks in.</summary>
        void Idle(float dt)
        {
            bool still = In.Move.sqrMagnitude < .01f && In.Look.sqrMagnitude < .01f && !In.Fire && !In.Use && !Cine.Playing && !Story.Busy && !Menus.I.Open;
            idleT = still ? idleT + dt : 0;
            if (idleT < 150) return;
            idleT = 0;
            Story.Event("idle");
        }

        // ---- watching the game ------------------------------------------------------------------------------
        int stones, pylons, robots, mandrakes, zone = -99;
        /// <summary>Back into a farm (new or loaded): start from what is already true, so nothing old is announced.</summary>
        void Enter()
        {
            calls.Clear();
            call = null;
            stones = Story.Numbered("stone");
            pylons = Story.Numbered("pylon");
            robots = Fixed();
            mandrakes = G.Mandrakes;
            zone = G.Zone;
            for (int z = 0; z < 12; z++)
                if (G.Flags.Contains("seen" + z)) Hush("zone" + z);
            if (G.TotalSold > 0) Hush("first_sale");
            if (G.Level.Count > 0) Hush("first_upgrade");
            if (G.Coins >= 1e3) Hush("coins_1k");
            if (G.Coins >= 1e5) Hush("coins_100k");
            if (G.Coins >= 1e6) Hush("coins_1m");
            for (int k = 1; k <= stones; k++) Hush("stone" + k);
            for (int k = 1; k <= pylons; k++) Hush("pylon" + k);
            if (robots > 0) Hush("robot_fixed");
            Replay();
            Story.Owed();
            Npc.PlaceAll();
            if (G.Step == 0 && G.TotalSold == 0 && G.NgPlus == 0 && !G.Flags.Contains("cut_arrival") && In.Bot == null) Scenes.Arrival();
            // a save from before the bridge cutscene could play
            if (stones >= Game.Stones && !G.Flags.Contains("bridge")) Scenes.StormBridge();
        }
        void Leave()
        {
            calls.Clear();
            call = null;
            RadioCard.Hide();
            Voice.Stop();
            TalkBox.Hide();
        }
        void Hush(string name)
        {
            G.Flags.Add("radio_" + name);
            G.Flags.Add("ev_" + name);
        }
        /// <summary>An event that only ever happens once.</summary>
        void Once(string name)
        {
            if (G.Flags.Add("ev_" + name)) Story.Event(name);
        }
        /// <summary>Working robots. Lane P2: also notes the full set (a Plucker, a Collector and a Hauler), which is what
        /// the Professor waits for before he hands over the Magnet (dialogue.json prof_magnet); nothing used to set it.
        /// Checked on loading too, so a save that already has the set gets the flag.</summary>
        int Fixed()
        {
            int n = 0, kinds = 0;
            foreach (var r in Robot.All)
                if (r.Fixed)
                {
                    n++;
                    if (r.type != RobotType.Drone) kinds |= 1 << (int)r.type;
                }
            if (kinds == 7 && G.Flags.Add("fixed_all_types"))
            {
                G.Achieve("robotset");
                G.Dirty();
            }
            return n;
        }
        void Poll()
        {
            // the lead's gameplay code reports sales, upgrades, zones and gates itself; these are the rest
            int n = Fixed();
            if (n > robots) Story.Event("robot_fixed");
            robots = n;
            if (Crate.All.Count > 0) Once("crate");
            if (G.Mandrakes > mandrakes) Story.Event("mandrake_caught");
            mandrakes = G.Mandrakes;
            if (G.Zone != zone)
            {
                zone = G.Zone;
                // the island is reached: on to the pylons
                if (zone == 9 && G.Step == 10) G.Advance(11);
            }

            n = Story.Numbered("stone");
            if (n > stones)
            {
                for (int k = stones + 1; k <= n; k++) Once("stone" + k);
                if (n >= Game.Stones && !G.Flags.Contains("bridge"))
                    Scenes.StormBridge();
                else
                    Woke();
            }
            stones = n;
            n = Story.Numbered("pylon");
            if (n > pylons)
            {
                for (int k = pylons + 1; k <= n; k++) Once("pylon" + k);
                if (n >= Game.Pylons) G.Advance(12);
            }
            pylons = n;
        }
        /// <summary>The stone that has just woken: the lit one nearest the player.</summary>
        void Woke()
        {
            StandingStone best = null;
            float bd = 1e9f;
            foreach (var s in FindObjectsByType<StandingStone>(FindObjectsSortMode.None))
            {
                float d = (s.transform.position - G.Player.transform.position).sqrMagnitude;
                if (s.Lit && d < bd)
                {
                    bd = d;
                    best = s;
                }
            }
            if (best) Scenes.StoneWake(best);
        }
    }
}
