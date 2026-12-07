using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// The collection sets and their counters. Everything lives in Game.Flags, so saves need no new fields:
    /// one flag per item found (<c>bobble_7</c>, <c>postcard_3</c>, <c>tape_2</c>, <c>seed_5</c>, <c>voltcell_12</c>),
    /// milestone flags the dialogue reads (<c>bobble1</c>, <c>tape1</c>, <c>seed1</c>, <c>goat1..3</c>,
    /// <c>treasure1..3</c>) and a few numbers kept as <c>name:value</c> flags.
    /// </summary>
    public static class Collect
    {
        static Game G => Game.I;

        public static readonly string[] Bobbles = { "Bolt", "Trix", "Mayor", "Tilly", "Professor", "Mother Mandrake", "Captain",
                                                    "Sven", "Dusty", "DJ Shallot", "Plucker", "Collector", "Hauler", "Drone",
                                                    "Mandrake", "Boom Beet", "Scarecrow", "Goat", "Bee", "Snowbeet", "Chef",
                                                    "Cactus", "Pirate", "Viking", "Ninja", "Wizard", "Astronaut", "King",
                                                    "Beet in Boots", "Golden Beet" };
        /// <summary>The picture of a bobblehead in Resources/Icons ("Beet in Boots" is c_bobble_BeetInBoots).</summary>
        public static string BobbleIcon(int id) => "c_bobble_" + string.Concat(Bobbles[Mathf.Clamp(id, 0, Bobbles.Length - 1)].Split(' ')
                                                                                .Select(w => char.ToUpper(w[0]) + w.Substring(1)));
        public static readonly (string title, string text)[] Postcards = {
            ("Greetings from Beetsburg!", "Weather here is lovely. Apart from the lightning. And the beets. Wish you were here. - Aunt Chard"),
            ("Dear Mum", "The Beetaloo went BANG and now my garden has 400 beets in it. I only planted one. Is that normal. - Kevin"),
            ("To the Council", "I wish to complain about the lightning. Yours, the Mayor. P.S. I am the council. P.P.S. Noted."),
            ("Wish you were here", "Bog is lovely this time of year. Smells of eggs. Mother Mandrake screamed at me. 10/10. - Gourd"),
            ("Sorry about the fence", "The goats did it. Then the lightning did it again. Then the goats. - Sven"),
            ("Lost: one ship", "Last seen: the sea. Now seen: the docks. Answers to \"Pickle Queen\". - Capt. R."),
            ("Postcard from the Orchard", "The bees have unionised. They want better flowers. I've offered them beets. Talks are ongoing."),
            ("Do not open", "Contains: a postcard. - The Post Office"),
            ("Greetings from the Ridge", "Turbine number 7 is spinning backwards. Trix says this is \"technically fine\". - Prof. K"),
            ("Dear Diary", "Today I found a beet shaped like the Mayor. I sold it. Felt good. - Dusty"),
            ("Holiday Snaps", "Took a photo of the Beetaloo for you. Then it exploded. Photo attached. (It is just a cloud.)"),
            ("Peaks report", "Snowed. Snowed again. A beet froze into a perfect cube. Sold it as modern art. - Sven"),
            ("Notice", "The Beet Rail will resume service when the beets are off the tracks. The beets are not off the tracks."),
            ("Hi from the Underroot", "It is dark down here. Very dark. I am writing this by the glow of a mushroom. He says hi."),
            ("Ahoy", "Buried my best treasure. Forgot where. Drew a map. Forgot how to read. - Redbeard"),
            ("Canyon Weekly", "A geyser launched Old Pete into the clouds on Tuesday. He landed on Thursday. In good spirits."),
            ("Thank-you card", "Thank you for the lovely robot. It pulled up my whole lawn. I did not have beets in my lawn. - Gran"),
            ("Wanted", "A brave beet to turn the lights back on. Must have boots. - Trix (Beetsburg Electric, est. by me)"),
            ("From the Shed", "The jukebox has played the polka 4,112 times since the storm. Send help. Send tapes. - Tilly"),
            ("Moon report", "The moon looked very close last night. Bolt says it is \"just the moon\". Bolt has never seen the moon."),
            ("Seaside rock", "Bought a stick of rock from the Beach. It says BEETSBURG all the way through. Ate the B. Now it says EETSBURG."),
            ("Storm warning", "If the stones start glowing, stand well back. If they start singing, stand further back. - Mother M."),
            ("PS", "There is a cove behind the waterfall on the Beach. Nobody knows about it. Except you now. And whoever reads this."),
            ("The Beetaloo", "They say when it switches on, the whole island dances. They say that about a lot of things. This time it's true."),
        };
        /// <summary>Tape i plays music cue i, in the order of design/audio.json.</summary>
        public static readonly string[] Tapes = { "Electric Beetaloo (Title Theme)", "Beetsburg by Day", "Beetsburg by Night",
                                                  "Sugarbeet Prairie", "Wobbly Orchard", "Soggy Bottom Bog", "Turbine Ridge",
                                                  "Brine Beach", "Frostbeet Peaks", "Borscht Canyon", "The Underroot",
                                                  "Volt Island", "The Storm Bridge", "Electric Beetaloo (Party Mix)" };
        public static readonly string[] TapeCues = { "title", "town_day", "town_night", "prairie", "orchard", "bog", "ridge",
                                                     "beach", "peaks", "canyon", "underroot", "volt", "bridge", "party" };
        public const int SeedCount = 20, VoltCount = 40, TreasureCount = 12, GoatCount = 3;

        // ---- flags --------------------------------------------------------------------------------
        // lane X: the pickups, beds, juice boxes and stations ask about their flags every frame; building "set_id" and
        // "name:" strings for it was most of the game's garbage (~4 KB a frame, a GC every ~25 s). Keys are made once.
        static readonly Dictionary<string, string[]> keys = new Dictionary<string, string[]>();
        public static string Key(string set, int id)
        {
            if (id < 0 || id >= 4096) return set + "_" + id;
            if (!keys.TryGetValue(set, out var a) || id >= a.Length)
            {
                var b = new string[Mathf.Max(64, Mathf.NextPowerOfTwo(id + 1))];
                if (a != null) Array.Copy(a, b, a.Length);
                keys[set] = a = b;
            }
            return a[id] ??= set + "_" + id;
        }
        public static bool Has(string set, int id) => G && G.Flags.Contains(Key(set, id));
        /// <summary>How many of a set have been found: counts the flags named <c>set_N</c>.</summary>
        public static int Count(string set)
        {
            if (!G) return 0;
            int n = 0, l = set.Length;
            foreach (var f in G.Flags)
                if (f.Length > l + 1 && f[l] == '_' && char.IsDigit(f[l + 1]) && f.StartsWith(set, StringComparison.Ordinal)) n++;
            return n;
        }
        /// <summary>Marks an item found. Returns how many of the set that makes, or 0 if it was found already.</summary>
        public static int Add(string set, int id)
        {
            if (!G.Flags.Add(Key(set, id))) return 0;
            int n = Count(set);
            if (n == 1)
            {
                G.Flags.Add(set + "1"); // what dialogue conditions such as flag:tape1 ask for
                Story.Event(set + "1");
            }
            G.Dirty();
            return n;
        }
        /// <summary>A number kept in a flag as <c>name:value</c>.</summary>
        public static int Num(string name, int d = 0)
        {
            if (!G) return d;
            // lane X: read once a frame (each read scanned every flag: ~100 reads a frame by the beds and juice boxes),
            // and without making strings. The memo is dropped each frame, when the flags change size, and by SetNum.
            if (numsFrame != Time.frameCount || numsCount != G.Flags.Count)
            {
                nums.Clear();
                numsFrame = Time.frameCount;
                numsCount = G.Flags.Count;
            }
            if (!nums.TryGetValue(name, out int v))
            {
                v = None;
                int l = name.Length;
                foreach (var f in G.Flags)
                    if (f.Length > l + 1 && f[l] == ':' && string.CompareOrdinal(f, 0, name, 0, l) == 0 && Int(f, l + 1, out int x))
                    {
                        v = x;
                        break;
                    }
                nums[name] = v;
            }
            return v == None ? d : v;
        }
        const int None = int.MinValue;
        static readonly Dictionary<string, int> nums = new Dictionary<string, int>();
        static int numsFrame = -1, numsCount = -1;
        /// <summary>The integer from s[at] to the end (as SetNum writes it), without a Substring.</summary>
        static bool Int(string s, int at, out int v)
        {
            v = 0;
            bool neg = s[at] == '-';
            if (neg && ++at >= s.Length) return false;
            long n = 0;
            for (int i = at; i < s.Length; i++)
            {
                int c = s[i] - '0';
                if (c < 0 || c > 9 || (n = n * 10 + c) > int.MaxValue) return false;
            }
            v = (int)(neg ? -n : n);
            return true;
        }
        public static void SetNum(string name, int v)
        {
            string p = name + ":";
            G.Flags.RemoveWhere(f => f.StartsWith(p, StringComparison.Ordinal));
            G.Flags.Add(p + v);
            numsFrame = -1;
        }
        public static int Bump(string name, int by = 1)
        {
            int v = Num(name) + by;
            SetNum(name, v);
            return v;
        }

        // ---- the sets other systems ask about ------------------------------------------------------
        public static int BobbleCount => Count("bobble");
        public static int VoltFound => Count("voltcell");
        /// <summary>Volt Cells in hand: found minus spent at the Professor's.</summary>
        public static int VoltCells => VoltFound - Num("voltspent");
        public static bool SpendVoltCells(int n)
        {
            if (VoltCells < n)
            {
                Sfx.Play("deny");
                Hud.I.Toast($"You need {n} Volt Cells");
                return false;
            }
            Bump("voltspent", n);
            Sfx.Play("voltcell");
            G.Dirty();
            return true;
        }
        public static int SeedsFound => Count("seed");
        public static int BedsPlanted => Count("planted");
        public static int SeedsHeld => SeedsFound - BedsPlanted;
        public static int GoldenBeets => Num("golden");

        // ---- story events this session (for tips that wait on weather and night) -----------------------
        static readonly HashSet<string> heard = new HashSet<string>();
        public static bool Heard(string e) => heard.Contains(e);
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Listen()
        {
            heard.Clear();
            Story.OnEvent -= Hear;
            Story.OnEvent += Hear;
            // the dialogue's "bobbles>=10" and friends count these sets
            Story.Counters["bobbles"] = () => BobbleCount;
            Story.Counters["voltcells"] = () => VoltCells;
            Story.Counters["postcards"] = () => Count("postcard");
            Story.Counters["tapes"] = () => Count("tape");
            Story.Counters["seeds"] = () => SeedsFound;
            Story.Counters["goats"] = () => Count("goatpen");
            Story.Counters["golden"] = () => GoldenBeets;
        }
        static void Hear(string e) => heard.Add(e);

        /// <summary>The shared moment of finding something: sparkle, sound, a big title and the award.</summary>
        public static void Found(Vector3 at, Color c, string sfx, string title, string sub, string icon = null)
        {
            Sfx.Play(sfx);
            Sfx.Play("field", .55f);
            Fx.Sparkle(at, c, 28, 1.8f);
            Fx.Swirl(at, c);
            Hud.I.Big(title, sub, icon);
            G.Player.Shake(.08f);
        }
        public static void Achieve(string id)
        {
            if (G && Array.Exists(Achievements.All, a => a.id == id)) G.Achieve(id);
        }
    }

    /// <summary>
    /// Time for the things that grow and respawn. Each farm counts its own sunrises in its flags, from DayNight's
    /// sunrise; with the day locked in the settings, every 24 minutes of play counts as one. Keep any switch-over in here.
    /// </summary>
    public static class Clock
    {
        const float DaySeconds = DayNight.DayMinutes * 60;
        public static float Hour => DayNight.Hour;
        public static bool Night => DayNight.IsNight;
        /// <summary>Sunrises this farm has seen; this is what goes up when golden beets ripen and juice boxes come back.</summary>
        public static int Sunrise => Collect.Num("sunrise");
        /// <summary>0 at one sunrise, 1 at the next.</summary>
        public static float DayPart => DayNight.LockDay ? Mathf.Clamp01(((Game.I ? Game.I.PlayTime : 0) - Collect.Num("sunriseT")) / DaySeconds)
                                                        : Mathf.Repeat(Hour - 6, 24) / 24;
        static bool hooked;
        /// <summary>Called every frame while playing by Pickups.</summary>
        public static void Tick()
        {
            if (!hooked)
            {
                hooked = true;
                DayNight.Sunrise += () =>
                {
                    if (Game.I && !Game.I.InMenu && !DayNight.LockDay) Dawn();
                };
            }
            if (DayNight.LockDay && Game.I.PlayTime - Collect.Num("sunriseT") > DaySeconds) Dawn();
        }
        static void Dawn()
        {
            Collect.Bump("sunrise");
            Collect.SetNum("sunriseT", (int)Game.I.PlayTime);
            Game.I.Dirty();
        }
    }
}
