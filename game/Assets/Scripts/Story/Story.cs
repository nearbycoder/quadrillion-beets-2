using System;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>One spoken or written line. The key names its recording in Resources/Voice (see blender/voice.py).</summary>
    public class Line
    {
        public string who, text, key;
    }
    /// <summary>Something a character says when you press E on them.</summary>
    public class Talk
    {
        public string id, npc, give;
        public string[] when, set;
        public bool once;
        public Line[] lines;
        public bool Idle => id.EndsWith("_idle");
    }
    /// <summary>Bolt (or someone) on the radio when an event happens.</summary>
    public class Call
    {
        public string on;
        public string[] when;
        public bool repeat;
        public Line[] lines;
    }
    public class Speaker
    {
        public string id, name;
        public Color color;
    }

    /// <summary>
    /// The sequel's story hub. Gameplay code reports what happened with Event("name"); the radio and the
    /// characters react to it. Names match the "on" values in design/dialogue.json. This class also holds the
    /// dialogue itself and answers the conditions written in it (see design/src/dialogue.py).
    /// </summary>
    public static class Story
    {
        public static event Action<string> OnEvent;
        public static void Event(string name)
        {
            if (!string.IsNullOrEmpty(name)) OnEvent?.Invoke(name);
        }
        /// <summary>Esc or the menu button during a cutscene or a conversation. True if something was skipped,
        /// so the pause menu should not open as well.</summary>
        public static bool Skip() => Scenes.Skip();
        /// <summary>A conversation, cutscene or radio call has the player's attention.</summary>
        public static bool Busy => Scenes.Busy || TalkBox.Open;

        // ---- the words ---------------------------------------------------------------------------
        public static readonly Dictionary<string, Speaker> Speakers = new Dictionary<string, Speaker>();
        public static readonly List<Talk> Talks = new List<Talk>();
        public static readonly List<Call> Radio = new List<Call>();
        public static readonly Dictionary<string, Line[]> Cuts = new Dictionary<string, Line[]>(), Barks = new Dictionary<string, Line[]>();
        public static readonly Dictionary<int, Line[]> Gates = new Dictionary<int, Line[]>();
        static bool loaded;
        public static void Load()
        {
            if (loaded) return;
            loaded = true;
            var ta = Resources.Load<TextAsset>("Story/dialogue");
            if (!ta)
            {
                Debug.LogWarning("BEETS no Resources/Story/dialogue.json: run python3 blender/voice.py --sync");
                return;
            }
            var d = Json.Obj(Json.Parse(ta.text));
            foreach (var s in Json.Obj(d.Get("speakers")))
            {
                var o = Json.Obj(s.Value);
                ColorUtility.TryParseHtmlString(o.Str("color") ?? "#ffffff", out var c);
                Speakers[s.Key] = new Speaker { id = s.Key, name = o.Str("name") ?? s.Key, color = c };
            }
            foreach (var x in Json.Arr(d.Get("talks")))
            {
                var o = Json.Obj(x);
                Talks.Add(new Talk { id = o.Str("id"), npc = o.Str("npc"), give = o.Str("give"), once = o.Bool("once"),
                                     when = Json.Strings(o.Get("when")), set = Json.Strings(o.Get("set")),
                                     lines = Lines(o.Get("lines"), o.Str("id")) });
            }
            var count = new Dictionary<string, int>();
            foreach (var x in Json.Arr(d.Get("radio")))
            {
                var o = Json.Obj(x);
                string on = o.Str("on");
                count.TryGetValue(on, out int n);
                var ls = Lines(o.Get("lines"), "radio_" + on, n);
                count[on] = n + ls.Length;
                Radio.Add(new Call { on = on, repeat = o.Bool("repeat"), when = Json.Strings(o.Get("when")), lines = ls });
            }
            foreach (var c in Json.Obj(d.Get("cutscenes"))) Cuts[c.Key] = Lines(c.Value, "cut_" + c.Key);
            foreach (var g in Json.Obj(d.Get("gates"))) Gates[int.Parse(g.Key)] = Lines(g.Value, "gate_" + g.Key);
            foreach (var b in Json.Obj(d.Get("barks")))
            {
                var l = Json.Arr(b.Value);
                var r = new Line[l.Count];
                for (int i = 0; i < r.Length; i++)
                    r[i] = l[i] is string s ? new Line { who = b.Key, text = s, key = $"bark_{b.Key}_{i}" } : ReadLine(l[i], null);
                Barks[b.Key] = r;
            }
        }
        /// <summary>Lines are [speaker, text, key]. A copy without keys still plays; the fallback key follows the same
        /// scheme as blender/voice.py, which is the one that writes them.</summary>
        static Line[] Lines(object o, string prefix, int first = 0)
        {
            var l = Json.Arr(o);
            var r = new Line[l.Count];
            for (int i = 0; i < r.Length; i++) r[i] = ReadLine(l[i], prefix + "_" + (first + i));
            return r;
        }
        static Line ReadLine(object o, string key)
        {
            var a = Json.Arr(o);
            var l = new Line { who = a.Count > 0 ? a[0] as string : "", text = a.Count > 1 ? a[1] as string : "" };
            l.key = a.Count > 2 ? a[2] as string : l.who == "you" || l.who == "town" ? null : key;
            return l;
        }
        public static Speaker Who(string id)
        {
            Load();
            if (id != null && Speakers.TryGetValue(id, out var s)) return s;
            return new Speaker { id = id, name = id ?? "", color = Color.white };
        }

        // ---- conditions ------------------------------------------------------------------------------
        static Game G => Game.I;
        /// <summary>Numbers a condition can compare, as in "stones>=4". Other systems may add their own. Collectables are
        /// flags named set_N (see Collect); stones, pylons, goats and treasure are name+N.</summary>
        public static readonly Dictionary<string, Func<int>> Counters =
            new Dictionary<string, Func<int>> { { "stones", () => Numbered("stone") },
                                                { "pylons", () => Numbered("pylon") },
                                                { "bobbles", () => Collect.Count("bobble") },
                                                { "voltcells", () => Collect.Count("voltcell") },
                                                { "postcards", () => Collect.Count("postcard") },
                                                { "tapes", () => Collect.Count("tape") },
                                                { "seeds", () => Collect.Count("seed") },
                                                { "goats", () => Numbered("goat") },
                                                { "treasure", () => Numbered("treasure") },
                                                { "step", () => G.Step },
                                                { "coins", () => (int)Math.Min(G.Coins, int.MaxValue) },
                                                { "keys", () => G.Keys },
                                                { "mandrakes", () => G.Mandrakes },
                                                { "tools", () => G.Tools.Count } };
        /// <summary>How many flags are a name followed only by digits, such as stone0 … stone7.</summary>
        public static int Numbered(string name)
        {
            int n = 0;
            foreach (var f in G.Flags)
            {
                if (f.Length <= name.Length || !f.StartsWith(name, StringComparison.Ordinal)) continue;
                bool digits = true;
                for (int i = name.Length; i < f.Length && digits; i++) digits = char.IsDigit(f[i]);
                if (digits) n++;
            }
            return n;
        }
        public static bool When(string[] all)
        {
            if (all == null) return true;
            foreach (var c in all)
                if (!Test(c)) return false;
            return true;
        }
        public static bool Test(string c)
        {
            if (string.IsNullOrEmpty(c)) return true;
            bool not = c[0] == '!';
            return Eval(not ? c.Substring(1) : c) != not;
        }
        static bool Eval(string c)
        {
            int at = c.IndexOf(':');
            if (at > 0)
            {
                string v = c.Substring(at + 1);
                switch (c.Substring(0, at))
                {
                case "flag": return G.Flags.Contains(v);
                case "gate": return GateOpen(int.Parse(v));
                case "zone": return G.Zone == int.Parse(v);
                case "has": return G.Tools.Contains(v);
                case "done": return ZoneDone(int.Parse(v));
                case "seen": return Said(v);
                }
            }
            else
                foreach (var op in ops)
                {
                    int i = c.IndexOf(op, StringComparison.Ordinal);
                    if (i <= 0) continue;
                    string name = c.Substring(0, i);
                    int want = int.Parse(c.Substring(i + op.Length)), have = Counters.TryGetValue(name, out var f) ? f() : Numbered(name);
                    switch (op)
                    {
                    case ">=": return have >= want;
                    case "<=": return have <= want;
                    case "==": return have == want;
                    case ">": return have > want;
                    case "<": return have < want;
                    }
                }
            Debug.LogWarning("BEETS story condition? " + c);
            return false;
        }
        static readonly string[] ops = { ">=", "<=", "==", ">", "<" };
        static Gate[] gates;
        /// <summary>Whether the way into an area is open: its gate, or for Volt Island the Storm Bridge.</summary>
        public static bool GateOpen(int zone)
        {
            if (zone == 9) return G.Flags.Contains("bridge");
            if (gates == null || gates.Length > 0 && !gates[0])
                gates = UnityEngine.Object.FindObjectsByType<Gate>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            foreach (var g in gates)
                if (g.zone == zone) return G.Flags.Contains(g.uid);
            return G.Flags.Contains("seen" + zone);
        }
        /// <summary>An area with no fields in it yet (the world is still being built) does not count as cleared.</summary>
        public static bool ZoneDone(int z)
        {
            var f = G.W.Meta.fields;
            bool any = false;
            for (int i = 0; i < f.Length; i++)
                if (f[i].zone == z)
                {
                    any = true;
                    if (!G.FieldIsDone(i)) return false;
                }
            return any;
        }

        // ---- characters -----------------------------------------------------------------------------
        public static bool Said(string talk)
        {
            if (!saidKey.TryGetValue(talk, out var k)) saidKey[talk] = k = "said_" + talk; // lane X: asked for every line, every second
            return G.Flags.Contains(k);
        }
        static readonly Dictionary<string, string> saidKey = new Dictionary<string, string>();
        /// <summary>What a character says next: something new if there is anything, else their standing line.</summary>
        public static Talk Pick(string npc)
        {
            Load();
            Talk again = null;
            foreach (var t in Talks)
            {
                if (t.npc != npc || !When(t.when)) continue;
                if (t.once)
                {
                    if (!Said(t.id)) return t;
                }
                else if (again == null)
                    again = t;
            }
            return again;
        }
        /// <summary>Something new to say, so the character can show it.</summary>
        public static bool News(string npc)
        {
            var t = Pick(npc);
            return t != null && t.once;
        }
        static readonly Dictionary<string, int> lastBark = new Dictionary<string, int>();
        /// <summary>After their standing line has been heard once, characters chat about whatever they like.</summary>
        public static Line[] Script(Talk t)
        {
            if (t == null || !t.Idle || !Said(t.id) || !Barks.TryGetValue(t.npc, out var b) || b.Length == 0) return t?.lines;
            lastBark.TryGetValue(t.npc, out int last);
            int n = b.Length + 1, i = UnityEngine.Random.Range(0, n - 1);
            if (i >= last) i++; // never the same one twice running; the last slot is the standing line itself
            lastBark[t.npc] = i;
            return i < b.Length ? new[] { b[i] } : t.lines;
        }
        /// <summary>A talk has been heard: remember it, set its flags and hand over its gift.</summary>
        public static void Done(Talk t)
        {
            if (t == null) return;
            bool first = G.Flags.Add("said_" + t.id);
            if (t.set != null)
                foreach (var f in t.set) G.Flags.Add(f);
            if (first && !string.IsNullOrEmpty(t.give)) Give(t.give);
            G.Dirty();
            Event("talk_" + t.id);
        }
        /// <summary>A tool id, "coins:N", "key:N", "flag:X" or "volt:N" (spends N Volt Cells).</summary>
        public static void Give(string what)
        {
            int at = what.IndexOf(':');
            string kind = at > 0 ? what.Substring(0, at) : "tool", v = at > 0 ? what.Substring(at + 1) : what;
            switch (kind)
            {
            case "coins":
                G.Earn(double.Parse(v, System.Globalization.CultureInfo.InvariantCulture));
                Sfx.Play("sell");
                Fx.Coins(G.Player.transform.position + G.Player.transform.forward + Vector3.up, 20);
                break;
            case "key":
                G.GiveKey(int.Parse(v));
                Sfx.Play("field");
                Hud.I.Big(Game.KeyName(int.Parse(v)), "Press [E] at its gate");
                break;
            case "flag":
                G.Flags.Add(v);
                break;
            case "volt": // the Professor builds something out of your Volt Cells
                if (Collect.SpendVoltCells(int.Parse(v))) Sfx.Play("buy");
                break;
            default:
                if (!G.Tools.Contains(v)) G.Flags.Add("owed_" + v);
                Owed();
                break;
            }
            G.Dirty();
        }
        /// <summary>Tools are handed over as soon as the game knows them; one promised before its upgrades exist waits.</summary>
        public static void Owed()
        {
            List<string> give = null;
            foreach (var f in G.Flags)
                if (f.StartsWith("owed_", StringComparison.Ordinal) && Upgrades.GroupById.ContainsKey(f.Substring(5)))
                    (give ??= new List<string>()).Add(f);
            if (give == null) return;
            foreach (var f in give)
            {
                G.Flags.Remove(f);
                G.GiveTool(f.Substring(5));
            }
        }
    }
}
