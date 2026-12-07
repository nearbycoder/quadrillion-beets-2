using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Plays the game through the normal controls at high speed and logs when it reaches each milestone
    /// ("BEETS [mm:ss] ..."), to check that the game can be finished and how long each part takes. The route is the
    /// sequel's story: clear the Allotments, then in key order work each land until it has given the next gate's key and
    /// its own Mandrake, take that Mandrake to the land's Thunder Stone, and on to the next land (the Underroot last); cross
    /// the Storm Bridge, light the four Volt Pylons with the island's Mandrakes, clear Volt Island and pull the big lever.
    /// It rides the Beet Rail for long trips and skips cutscenes. "-full" clears every field (the Underroot, the Cove and
    /// the Summit too) before crossing to the island; "-watch" lets the cutscenes play; "-checks" first walks
    /// into the Cove, round the Beetaloo and over the Storm Bridge and fixes the mine lift, and logs "BEETS CHECK" lines.
    /// Every five game minutes it logs the frame rate since the last log and a census of what might pile up, and every
    /// hour (and at the start and the end) "BENCH": the frame rate and CPU a frame at one fixed spot in town ("-profile"
    /// adds what each kind of script costs). Instead of playing, "-fling" throws beets about and counts those that never
    /// stop, and "-robots" fixes every robot and measures them working against switched off; "-oldsettle" brings back
    /// the old settling rule for beets to compare. "-spread" plays like a person who spends across the whole upgrade book
    /// (every Shed tool and every group they own, cheapest first) instead of the bot's four tools, for pacing; "-share
    /// 7:.5,8:.6" and "-resist 7:400" try other Mandrake shares and field toughness by land, "-oldlift" the flat lift price.
    /// </summary>
    public class FarmBot : MonoBehaviour
    {
        Game G;
        Player P;
        BeetWorld B;
        In.BotInput I;
        public bool Done;
        float limit, real0;
        int f0, lastI, tries, skipped, aimMiss, warps;
        bool rail;
        readonly HashSet<string> said = new HashSet<string>();
        readonly List<int> tmp = new List<int>();
        readonly List<(float t, string s)> miles = new List<(float, string)>();
        readonly float[] inZone = new float[16];
        float lastLog, lastBench, rLog, maxAbove;
        int fLog;
        double cLog;
        static readonly string[] args = WebArgs.Get(); // the command line, or the page's query on the web (lane V)
        readonly bool full = args.Contains("-full"), watch = args.Contains("-watch"), checks = args.Contains("-checks"),
                      spread = args.Contains("-spread");
        /// <summary>"-share 7:.5,8:.6" style overrides of a per-land table, for pacing sweeps without a rebuild.</summary>
        static void Tune(string flag, float[] table)
        {
            int i = System.Array.IndexOf(args, flag);
            if (i < 0 || i + 1 >= args.Length) return;
            foreach (var kv in args[i + 1].Split(','))
            {
                var p = kv.Split(':');
                if (p.Length == 2 && int.TryParse(p[0], out int z) && z >= 0 && z < table.Length &&
                    float.TryParse(p[1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float v))
                    table[z] = v;
            }
            Debug.Log($"BEETS tune {flag} {string.Join(" ", table.Select(v => v.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture)))}");
        }
        /// <summary>The tools the bot knows how to use; it buys and upgrades only these.</summary>
        static readonly string[] kit = { "Hand", "Pitchfork", "Vacuum", "Launcher" };
        static readonly int[] mainland = { 0, 1, 2, 3, 4, 5, 6, 7, 8 }, everything = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11 };
        string Clock => T(G.PlayTime);
        static string T(float s) => $"{(int)s / 3600}:{(int)s / 60 % 60:00}:{(int)s % 60:00}";
        void Say(string s)
        {
            if (said.Add(s)) Debug.Log($"BEETS [{Clock}] {s}  (coins {G.Coins:0}, sold {G.TotalSold})");
        }
        /// <summary>A milestone: logged, and listed again in the summary at the end.</summary>
        void Mile(string s)
        {
            if (!said.Add(s)) return;
            miles.Add((G.PlayTime, s));
            Debug.Log($"BEETS [{Clock}] *** {s}  (coins {G.Coins:0}, sold {G.TotalSold}, step {G.Step})");
            if (keep) Keep(s);
            if (saveTest) rtDue.Add(s);
        }
        static string Name(int z) => WorldData.ZoneName(z);
        /// <summary>Lane AB: "-keep" saves the game at every milestone to &lt;out&gt;/keep/ (late-game test states for "-continue").</summary>
        readonly bool keep = args.Contains("-keep");
        void Keep(string what)
        {
            if (G.InMenu) return;
            bool was = Game.NoSave;
            Game.NoSave = false;
            G.Save();
            Game.NoSave = was;
            string dir = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(G.SavePath), "keep");
            System.IO.Directory.CreateDirectory(dir);
            var slug = new string(what.Select(c => char.IsLetterOrDigit(c) ? c : '_').ToArray());
            if (slug.Length > 40) slug = slug.Substring(0, 40);
            try { System.IO.File.Copy(G.SavePath, System.IO.Path.Combine(dir, $"{(int)G.PlayTime:00000}_{slug}.json"), true); }
            catch (System.Exception e) { Debug.LogWarning("BEETS keep: " + e.Message); }
        }

        // ---- lane AE (round 7): save and load ---------------------------------------------------------------------------
        /// <summary>"-savetest": after each milestone (every land, the stones, the gates, Volt Island, either side of the big
        /// lever) "Save and quit" to the title and Continue, as a player would, and check the game comes back as it was
        /// saved ("BEETS RT ... OK" or "FAIL"). Mid-cutscene, on the mine lift and on the Beet Rail (where the bot can't stop
        /// to reload) it keeps the save for a cold reload in a new process: "-continue save.json -verify 10" loads it, checks
        /// it the same way and plays on for 10 game minutes. Every save is kept in &lt;out&gt;/rt/.</summary>
        readonly bool saveTest = args.Contains("-savetest");
        readonly List<string> rtDue = new List<string>();
        int snaps, rtOk, rtBad;
        string Snap(string tag)
        {
            bool was = Game.NoSave;
            Game.NoSave = false;
            G.Save();
            Game.NoSave = was;
            string dir = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(G.SavePath), "rt");
            System.IO.Directory.CreateDirectory(dir);
            var slug = new string(tag.Select(c => char.IsLetterOrDigit(c) ? c : '_').ToArray());
            if (slug.Length > 48) slug = slug.Substring(0, 48);
            string f = System.IO.Path.Combine(dir, $"{snaps++:00}_{(int)G.PlayTime:00000}_{slug}.json");
            try { System.IO.File.Copy(G.SavePath, f, true); }
            catch (System.Exception e) { Debug.LogWarning("BEETS snap: " + e.Message); }
            Debug.Log($"BEETS [{Clock}] SNAP {tag} at {P.transform.position:0.0} zone {G.Zone} ride {P.Ride != null} scene {Scenes.Busy} -> {f}");
            return f;
        }
        /// <summary>"Save and quit" (pause menu), then Continue on the title, then check.</summary>
        IEnumerator RoundTrip(string tag)
        {
            I.move = Vector2.zero;
            I.fire = I.fireDown = false;
            while (Cine.Playing || Scenes.Busy) yield return null;
            Snap(tag);
            var s = G.Peek();
            var homes = Robot.All.Where(r => r.Fixed).ToDictionary(r => r.uid, r => (r.Home, r.Land));
            G.Paused = false;
            G.Save();
            Menus.I.Title();
            yield return null;
            yield return null;
            G.Continue();
            Garbage.Begin();
            Hud.I.ShowHud(true);
            Menus.I.SendMessage("Dev");
            yield return Verify(s, "RT " + tag, Compare(s, homes));
        }
        /// <summary>Compare the game just loaded with the save it came from, then watch it for a few seconds: the player
        /// stays where they were saved (no fall, no respawn loop), can move, and no scene or fade is left hanging.</summary>
        /// <summary>The loaded game against its save, in the frame of the load (a frame later the robots have already
        /// pulled a beet or two). Flags the story director adds on a load (it marks a land's radio call heard once the land
        /// has been seen) are listed apart, as a note.</summary>
        List<string> Compare(SaveData s, Dictionary<string, (Vector3 home, int land)> homes = null)
        {
            var bad = new List<string>();
            void Eq(string what, object a, object b)
            {
                if (!Equals(a, b)) bad.Add($"{what} {a} != {b}");
            }
            if (s == null) bad.Add("no save");
            else
            {
                Eq("coins", System.Math.Round(G.Coins), System.Math.Round(s.coins));
                if (Mathf.Abs(G.PlayTime - s.time) > 1) bad.Add($"time {G.PlayTime} != {s.time}");
                Eq("step", G.Step, s.step);
                Eq("souls", G.Souls, s.souls);
                Eq("propellers", G.Propellers, s.props);
                Eq("ngplus", G.NgPlus, s.ngplus);
                Eq("finished", G.Finished, s.finished);
                Eq("sold", G.TotalSold, s.total);
                Eq("tools", string.Join(",", G.Tools), string.Join(",", s.tools));
                var more = G.Flags.Except(s.flags).ToList();
                var lost = s.flags.Except(G.Flags).Where(f => !f.StartsWith("radio_owe_")).ToList(); // an owed call may play before the check
                if (lost.Count > 0 || more.Any(f => !f.StartsWith("radio_") && !f.StartsWith("ev_")))
                    bad.Add($"flags {G.Flags.Count} != {s.flags.Count}: +{string.Join(" ", more)} -{string.Join(" ", lost)}");
                else if (more.Count > 0) hushed = "  (hushed on load: " + string.Join(" ", more) + ")";
                if (!G.Ach.SetEquals(s.ach)) bad.Add("achievements");
                foreach (var kv in s.ups) Eq("level " + kv.k, G.Lv(kv.k), kv.v);
                for (int f = 0; f < s.sold.Length; f++) Eq("field sold " + f, B.Sold[f], s.sold[f]);
                for (int f = 0; f < s.bag.Length; f++) Eq("bag " + f, G.Bag[f], s.bag[f]);
                if (B.Pack() != s.beets) bad.Add("beets differ");
                var fixedNow = new HashSet<string>(Robot.All.Where(r => r.Fixed).Select(r => r.uid));
                var fixedSave = new HashSet<string>(s.robots.Select(r => r.home));
                if (!fixedNow.SetEquals(fixedSave)) bad.Add($"robots {fixedNow.Count} != {fixedSave.Count}");
                Eq("crated beets", Crate.All.Sum(c => c.n.Sum()), s.crates.Sum(c => c.n.Sum()));
                Eq("crates", Crate.All.Count, s.crates.Count);
                Eq("beets in robots' hands", Robot.All.Where(r => r.Fixed).Sum(r => r.Held), s.robots.Sum(r => r.n != null ? r.n.Sum() : 0));
                Eq("mandrakes", Mandrake.All.Count, s.mandrakeAt.Count);
                Eq("held", string.Join(",", G.Held), string.Join(",", s.held));
                if (s.woke != null) Eq("woke", string.Join(",", G.Woke), string.Join(",", s.woke));
                float d = (P.transform.position - s.pos).magnitude;
                if (d > 1) bad.Add($"placed {d:0.0} m from the save");
                // a robot keeps its home (the land it works) through a reload
                if (homes != null)
                    foreach (var r in Robot.All)
                        if (r.Fixed && homes.TryGetValue(r.uid, out var h))
                        {
                            if ((r.Home - h.home).magnitude > .5f) bad.Add($"{r.type} {r.uid} home moved {(r.Home - h.home).magnitude:0} m");
                            if (r.Land != h.land) bad.Add($"{r.type} {r.uid} now works {Name(r.Land)}, not {Name(h.land)}");
                        }
                // and a saved one its own land
                foreach (var rs in s.robots)
                    if (rs.zs && Robot.All.Find(x => x.uid == rs.home) is Robot r && r.Land != rs.z)
                        bad.Add($"{r.type} {r.uid} works {Name(r.Land)}, saved {Name(rs.z)}");
            }
            return bad;
        }
        string hushed = "";
        IEnumerator Verify(SaveData s, string tag, List<string> bad)
        {
            // a few seconds of play with the bot's hands off
            Vector3 last = P.transform.position;
            float jump = 0, low = 1e9f;
            int frozen = 0, frames = 0;
            for (float t = 0; t < 5; t += Time.deltaTime, frames++)
            {
                I.move = Vector2.zero;
                yield return null;
                Vector3 p = P.transform.position;
                jump = Mathf.Max(jump, (p - last).magnitude);
                low = Mathf.Min(low, p.y);
                last = p;
                if (P.Frozen) frozen++;
            }
            if (s != null)
            {
                float drift = (P.transform.position - s.pos).magnitude;
                if (drift > 3) bad.Add($"moved {drift:0.0} m in 5 s (fell or respawned) to {P.transform.position:0.0}, lowest y {low:0.0}");
            }
            if (jump > 6) bad.Add($"jumped {jump:0.0} m in a frame");
            if (frozen > frames / 2) bad.Add("frozen");
            if (Cine.Playing) bad.Add("a cutscene is playing");
            if (G.InMenu || G.Paused || Menus.I.Open) bad.Add("in a menu");
            if (!G.Finished && G.Goals().Count == 0) bad.Add("no objective");
            if (bad.Count == 0) rtOk++;
            else rtBad++;
            Debug.Log($"BEETS [{Clock}] {tag} {(bad.Count == 0 ? "OK" : "FAIL: " + string.Join("; ", bad))} (zone {G.Zone} at {P.transform.position:0.0}, coins {G.Coins:0}, robots {Robot.All.Count(r => r.Fixed)}, crates {Crate.All.Count}, mandrakes {Mandrake.All.Count}){hushed}");
            hushed = "";
        }

        public IEnumerator Run(float minutes)
        {
            G = Game.I;
            P = G.Player;
            B = G.Beets;
            I = In.Bot;
            limit = minutes * 60;
            Tune("-share", Mandrake.Share);
            Tune("-resist", BeetWorld.resist);
            Elevator.OldPrice = args.Contains("-oldlift");
            int ti = System.Array.IndexOf(args, "-turbo"); // lane U: Turbo Motor's pull per beet of throughput, for pacing runs
            if (ti >= 0 && ti + 1 < args.Length) ToolBelt.TurboTug = float.Parse(args[ti + 1], System.Globalization.CultureInfo.InvariantCulture);
            if (spread) Debug.Log("BEETS spread: spends across the whole upgrade book");
            // lane AB: "-continue save.json" plays on from a saved game (the late-game test states) instead of a new one
            int ci = System.Array.IndexOf(args, "-continue");
            int vi = System.Array.IndexOf(args, "-verify"); // lane AE: a cold reload of a kept save, checked, then N game minutes of play
            bool ngplus = args.Contains("-ngplus");          // lane AE: New Game+ from a finished save
            SaveData saved = null;
            List<string> coldBad = null;
            if (ci >= 0 && ci + 1 < args.Length)
            {
                System.IO.File.Copy(args[ci + 1], G.SavePath, true);
                saved = G.Peek();
                if (ngplus)
                {
                    G.NewGame(true);
                    Debug.Log($"BEETS NG+ from {args[ci + 1]} (finished {saved?.finished}, ngplus {saved?.ngplus}): NG+{G.NgPlus} coins {G.Coins:0} (was {saved?.coins:0}) tools {string.Join(",", G.Tools)} step {G.Step} souls {G.Souls} planted {B.Planted.Sum()} of {B.N} robots {Robot.All.Count(r => r.Fixed)} crates {Crate.All.Count} flags {G.Flags.Count} price x{G.Price / Mathf.Max(.0001f, G.Stat("price") * G.Bonus("income")):0.00}");
                }
                else
                {
                    G.Continue();
                    if (vi >= 0) coldBad = Compare(saved);
                    Debug.Log($"BEETS continued from {args[ci + 1]} at {Clock}: coins {G.Coins:0} tools {G.Tools.Count} robots {Robot.All.Count(r => r.Fixed)} crates {Crate.All.Count} bag {G.BagCount}/{G.Capacity} finished {G.Finished}");
                    if (vi < 0) G.Finished = false; // a finished save plays on (the ending's lever is already pulled)
                }
            }
            else G.NewGame();
            NearestIn(0, default); // lane Z: its lists now (3 MB of growing), then collect, as the title's Go does for a player
            Garbage.Begin(); // lane Z: collect, and from here the collector runs only when told (Game/Garbage.cs)
            Menus.I.SendMessage("Dev");
            Hud.I.ShowHud(true);
            // lane P2: the Director leaves the arrival out whenever the bot drives (In.Bot is set), so a -watch run of a new
            // game now starts it here, as a player's new game does, and plays (and records) the real opening
            if (watch && ci < 0 && !args.Contains("-checks")) Scenes.Arrival();
            Time.captureDeltaTime = 1 / 30f;
            real0 = Time.realtimeSinceStartup;
            f0 = Time.frameCount;
            yield return null;
            if (vi >= 0 && saved != null && !ngplus)
            {
                yield return Verify(saved, "VERIFY " + System.IO.Path.GetFileName(args[ci + 1]), coldBad ?? new List<string>());
                G.Finished = false;
            }
            if (vi >= 0 && vi + 1 < args.Length && float.TryParse(args[vi + 1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float vm))
                limit = G.PlayTime + vm * 60;
            if (checks)
            {
                yield return Checks();
                G.NewGame();
                yield return null;
            }
            BeetWorld.OldSettle = args.Contains("-oldsettle");
            if (args.Contains("-fling") || args.Contains("-robots"))
            {
                if (args.Contains("-fling")) yield return FlingTest();
                if (args.Contains("-robots")) yield return RobotsBench();
                Done = true;
                yield break;
            }
            yield return Bench("start");
            G.FieldDone += f =>
            {
                var m = G.W.Meta.fields[f];
                Say($"cleared {Name(m.zone)} {m.num} ({m.count:N0} beets)");
                if (G.ZoneDone(m.zone)) Mile($"cleared all of {Name(m.zone)}");
            };
            StartCoroutine(Watch());
            while (G.PlayTime < limit && !G.Finished)
            {
                yield return Errands();
                if (G.Finished) break;
                if (rtDue.Count > 0)
                {
                    string tag = string.Join(" + ", rtDue);
                    rtDue.Clear();
                    yield return RoundTrip(tag);
                }
                yield return Harvest();
                yield return Sell();
                Shop();
                Watchdog();
                if (G.PlayTime - lastLog > 300)
                {
                    lastLog = G.PlayTime;
                    float now = Time.realtimeSinceStartup;
                    Debug.Log(
                        $"BEETS [{Clock}] ... coins {G.Coins:0} sold {G.TotalSold} fps {(Time.frameCount - f0) / (now - real0):0} (last 5 min {(Time.frameCount - fLog) / Mathf.Max(.01f, now - rLog):0}) target {Name(Zone)} left {Left(Zone)} bag {G.Capacity} tools {string.Join(",", G.Tools)} robots {Robot.All.Count(r => r.Fixed)} crates {Crate.All.Count} mand {G.Mandrakes} stones {Story.Numbered("stone")} pylons {Story.Numbered("pylon")} step {G.Step}");
                    Debug.Log($"BEETS [{Clock}] census {(Cpu - cLog) / Mathf.Max(1, Time.frameCount - fLog):0.00} ms CPU a frame (last 5 min); {Census()}");
                    cLog = Cpu;
                    fLog = Time.frameCount;
                    rLog = now;
                }
                if (G.PlayTime - lastBench > 3600) yield return Bench("hour " + (int)(G.PlayTime / 3600));
            }
            if (keep) Keep("end");
            yield return Bench("end");
            if (G.Finished) Mile("FINISHED THE GAME");
            else Say("time limit");
            Debug.Log("BEETS levels " + string.Join(" ", G.Level.Select(l => l.Key + l.Value)));
            Debug.Log($"BEETS cutscenes skipped {skipped}, aim fallbacks {aimMiss}, nav warps {warps}, real time {Time.realtimeSinceStartup - real0:0} s");
            if (saveTest || vi >= 0) Debug.Log($"BEETS savetest round trips OK {rtOk} FAIL {rtBad}, saves kept {snaps}");
            // where the time went: game time spent in each area and how much of it was sold
            for (int z = 0; z < G.W.Meta.zones.Length; z++)
            {
                int all = 0, sold = 0;
                for (int f = 0; f < G.W.Meta.fields.Length; f++)
                    if (G.W.Meta.fields[f].zone == z)
                    {
                        all += G.W.Meta.fields[f].count;
                        sold += B.Sold[f];
                    }
                Debug.Log($"BEETS area {z} {Name(z),-20} time {T(inZone[z])}  sold {sold,6:N0} / {all,6:N0}");
            }
            Debug.Log($"BEETS area -1 {"Beetsburg",-20} time {T(inZone[15])}");
            float was = 0;
            foreach (var (t, s) in miles)
            {
                Debug.Log($"BEETS milestone {T(t)}  (+{T(t - was)})  {s}");
                was = t;
            }
            Done = true;
        }

        /// <summary>Nothing sold for ten minutes: say why, and after the second time give up on that area.</summary>
        long soldAt = -1;
        float progT;
        readonly Dictionary<int, int> stalls = new Dictionary<int, int>();
        readonly HashSet<int> skip = new HashSet<int>();
        void Watchdog()
        {
            if (G.TotalSold != soldAt || G.Finished)
            {
                soldAt = G.TotalSold;
                progT = G.PlayTime;
                return;
            }
            if (G.PlayTime - progT < 600) return;
            progT = G.PlayTime;
            int z = Zone;
            Vector3 p = P.transform.position;
            int pl = B.FindFar(p, 400, BeetWorld.OnlyPlanted, z), lo = B.FindFar(p, 400, BeetWorld.AnyLoose, z);
            string Beet(int i) => i < 0 ? "none" : $"{B.Pos[i]:0.0} {B.State[i]} homing {B.IsHoming(i)} field {B.Field[i]} blocked {G.W.Blocked(B.Pos[i].x, B.Pos[i].z)}";
            Debug.Log($"BEETS [{Clock}] STALL in {Name(z)}: me {p:0.0} region {Region(p)} bag {G.BagCount}/{G.Capacity} left {Left(z)} planted {Beet(pl)} loose {Beet(lo)} crates {Crate.All.Count} frozen {P.Frozen} cine {Cine.Playing} scene {Scenes.Busy} menu {Menus.I.Open}");
            for (int f = 0; f < G.W.Meta.fields.Length; f++)
                if (G.W.Meta.fields[f].zone == z && B.Sold[f] < G.W.Meta.fields[f].count)
                    Debug.Log($"BEETS stall field {f} ({Name(z)} {G.W.Meta.fields[f].num}) sold {B.Sold[f]}/{G.W.Meta.fields[f].count} planted {B.Planted[f]} bag {G.Bag[f]}");
            foreach (var c in Crate.All) Debug.Log($"BEETS stall crate {c.Count} at {c.transform.position:0.0} hauled {c.hauled} claimed {c.claimed}");
            foreach (var r in Robot.All)
                if (r.Fixed) Debug.Log("BEETS stall " + r);
            stalls.TryGetValue(z, out int n);
            stalls[z] = ++n;
            if (n >= 2 && z != 9 && skip.Add(z)) Mile($"GAVE UP on {Name(z)} with {Left(z):N0} beets left");
        }

        /// <summary>Skips cutscenes, closes postcards and the like, and logs each story step as it comes.</summary>
        int sceneSnaps, liftSnaps, railSnaps;
        float sceneT, rideT;
        bool sceneSnapped, rideSnapped;
        IEnumerator Watch()
        {
            int step = -1, stones = 0, pylons = 0, mand = 0, zone = -2, woke = 0;
            var seen = new HashSet<Mandrake>();
            while (!Done)
            {
                if (!G.Paused && !G.InMenu) inZone[G.Zone >= 0 && G.Zone < 15 ? G.Zone : 15] += Time.deltaTime;
                // lane AE: -savetest keeps a save a second into each of the first eight scenes (and the ending) before skipping
                if (saveTest && Scenes.Busy && (sceneSnaps < 8 || Scenes.Queued("ending")) && !sceneSnapped)
                {
                    if ((sceneT += Time.deltaTime) > 1)
                    {
                        sceneSnapped = true;
                        sceneSnaps++;
                        Snap($"mid-scene {sceneSnaps}{(Scenes.Queued("ending") ? " ending" : "")} in {Name(G.Zone)}");
                    }
                }
                else if (!watch && Scenes.Busy && Scenes.Skip()) skipped++;
                if (!Scenes.Busy)
                {
                    sceneT = 0;
                    sceneSnapped = false;
                }
                // and two seconds into a ride: the mine lift (a camera move with the player on the cage) and the Beet Rail
                bool lift = saveTest && Cine.Playing && P.Ride != null && !Scenes.Busy, train = saveTest && rail && P.Frozen;
                if (lift || train)
                {
                    if ((rideT += Time.deltaTime) > 2 && !rideSnapped && (lift ? liftSnaps < 4 : railSnaps < 3))
                    {
                        rideSnapped = true;
                        Snap(lift ? $"on the lift {++liftSnaps} from {(Region(P.transform.position) == 1 ? "the Underroot" : "the surface")}" : $"on the Beet Rail {++railSnaps}");
                    }
                }
                else
                {
                    rideT = 0;
                    rideSnapped = false;
                }
                if (!rail && Menus.I.Open && !Cine.Playing) Menus.I.CloseScrap();
                if (G.Step != step)
                {
                    step = G.Step;
                    var goals = G.Goals();
                    Mile($"step {step}: {(goals.Count > 0 ? goals[goals.Count - 1].text : "-")}");
                }
                int n = Story.Numbered("stone");
                if (n > stones) Mile($"Thunder Stone {stones = n} of {Game.Stones} awake");
                n = Story.Numbered("pylon");
                if (n > pylons) Mile($"Volt Pylon {pylons = n} of {Game.Pylons} lit");
                foreach (var m in Mandrake.All)
                    if (seen.Add(m))
                        Mile($"Mandrake {++woke} woke in {Name(m.zone)} ({Mandrake.Harvested(m.zone):N0} of {Mandrake.Total(m.zone):N0} pulled there){(StandingStone.Wants(m.zone) && !G.Held.Contains(m.zone) ? "  <- for the " + Mandrake.Land(m.zone) + " Stone" : "")}");
                if (G.Mandrakes > mand) Say($"caught a {Mandrake.Land(G.Held[G.Held.Count - 1])} Mandrake ({G.Mandrakes} in hand: {string.Join(",", G.Held.Select(Mandrake.Land))})");
                mand = G.Mandrakes;
                if (G.Zone != zone)
                {
                    zone = G.Zone;
                    if (zone >= 0)
                    {
                        Mile("first time in " + Name(zone));
                        if (said.Add("kit" + zone))
                            Debug.Log($"BEETS [{Clock}] arrive {Name(zone)}: hand {G.Stat("hpower"):0} fork {(G.Tools.Contains("Pitchfork") ? G.Stat("pfpower") : 0):0} launcher {(G.Tools.Contains("Launcher") ? G.Stat("lpower") : 0):0} vacuum {(G.Tools.Contains("Vacuum") ? G.Stat("vcount") : 0):0}/s bag {G.Capacity} robots {Robot.All.Count(r => r.Fixed)} plucker {G.Stat("ppower"):0} coins {G.Coins:0}");
                    }
                }
                if (G.Flags.Contains("bridge")) Mile("the Storm Bridge is up");
                yield return null;
            }
        }

        /// <summary>What a stuck walker is up against: the colliders within a metre of it, by name and position.</summary>
        static string Touching(Vector3 p)
        {
            var near = Physics.OverlapCapsule(p + Vector3.up * .3f, p + Vector3.up * 1.6f, 1.0f, ~0, QueryTriggerInteraction.Ignore);
            return near.Length == 0 ? "nothing" : string.Join(", ", near.Where(c => !c.GetComponentInParent<Player>())
                                                                        .Select(c => $"{c.transform.root.name}/{c.name} {c.transform.position:0.0}").Distinct().Take(8));
        }

        // ---- checks and measurements -------------------------------------------------------------
        Elevator lift;
        Elevator Lift => lift ? lift : lift = FindObjectsByType<Elevator>(FindObjectsSortMode.None).First(e => e.to == "cave");
        /// <summary>What there is in the scene that could pile up over a long run.</summary>
        string Census()
        {
            int loose = 0, parts = 0, systems = 0;
            for (int i = 0; i < B.N; i++)
                if (B.State[i] == BeetState.Loose || B.State[i] == BeetState.Flying) loose++;
            foreach (var ps in FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None))
            {
                systems++;
                parts += ps.particleCount;
            }
            int all = FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None).Length;
            int live = FindObjectsByType<Transform>(FindObjectsSortMode.None).Length;
            int lights = FindObjectsByType<Light>(FindObjectsSortMode.None).Length;
            int audio = FindObjectsByType<AudioSource>(FindObjectsSortMode.None).Count(a => a.isPlaying);
            return $"transforms {live} active / {all} with inactive, particles {parts} in {systems} systems, lights {lights}, sounds {audio}, crates {Crate.All.Count}, robots {Robot.All.Count(r => r.Fixed)}, mandrakes {Mandrake.All.Count}, loose beets {loose} ({B.Flying} moving), beets drawn {B.Drawn}, flags {G.Flags.Count}, mono {UnityEngine.Profiling.Profiler.GetMonoUsedSizeLong() >> 20} MB, gc {System.GC.GetTotalMemory(false) >> 20} MB";
        }
        /// <summary>The frame rate at one fixed spot in town, looking out over the square, so runs and hours compare.</summary>
        IEnumerator Bench(string tag)
        {
            lastBench = G.PlayTime;
            while (Cine.Playing) yield return null;
            Vector3 was = P.transform.position;
            float yaw = P.Yaw;
            P.Place(G.W.OnGround(-20, 0) + Vector3.up * .1f, 90);
            P.LookAt(new Vector3(40, G.W.Height(-20, 0) + 1.6f, 0));
            for (int i = 0; i < 30; i++) yield return null;
            float r0 = Time.realtimeSinceStartup;
            double c0 = Cpu;
            for (int i = 0; i < 300; i++) yield return null;
            Debug.Log($"BEETS [{Clock}] BENCH {tag}: {300 / (Time.realtimeSinceStartup - r0):0} fps, {(Cpu - c0) / 300:0.00} ms CPU a frame at the town spot; {Census()}");
            if (args.Contains("-profile")) yield return Profile(tag);
            P.Place(was, yaw);
            yield return null;
        }
        /// <summary>Milliseconds of CPU the whole process has used (all threads): other programs on a busy machine hardly
        /// change it, unlike the frame rate.</summary>
        // lane V: iOS and the web cannot read the process's CPU time (NotSupportedException killed the bot there): 0 instead
        static bool noCpu = Application.platform == RuntimePlatform.IPhonePlayer || Application.platform == RuntimePlatform.WebGLPlayer;
        static double Cpu
        {
            get
            {
                if (noCpu) return 0;
                try { return System.Diagnostics.Process.GetCurrentProcess().TotalProcessorTime.TotalMilliseconds; }
                catch (System.Exception) { noCpu = true; return 0; }
            }
        }
        /// <summary>"-profile": what each kind of script costs right now. Each one is switched off for a few frames in turn,
        /// between frames with everything on, and the milliseconds a frame saves are logged, biggest first; the camera too.</summary>
        IEnumerator Profile(string tag)
        {
            float ms = 0;
            IEnumerator Measure(int n)
            {
                yield return null;
                double c0 = Cpu;
                for (int i = 0; i < n; i++) yield return null;
                ms = (float)(Cpu - c0) / n;
            }
            var keep = new HashSet<string> { "Game", "Player", "FarmBot", "Cine", "Menus", "In", "Hud" };
            var groups = FindObjectsByType<MonoBehaviour>(FindObjectsSortMode.None)
                             .Where(m => m.enabled && m.GetType().Namespace == "Beets" && !keep.Contains(m.GetType().Name))
                             .GroupBy(m => m.GetType().Name).ToList();
            var cost = new List<(float d, string n, int k)>();
            var cam = P.cam;
            for (int g = -1; g < groups.Count; g++)
            {
                yield return Measure(60);
                float on = ms;
                if (g < 0) cam.enabled = false;
                else
                    foreach (var m in groups[g]) m.enabled = false;
                yield return Measure(60);
                float off = ms;
                if (g < 0) cam.enabled = true;
                else
                    foreach (var m in groups[g])
                        if (m) m.enabled = true;
                yield return Measure(60);
                cost.Add(((on + ms) * .5f - off, g < 0 ? "(rendering: camera off)" : groups[g].Key, g < 0 ? 1 : groups[g].Count()));
            }
            Debug.Log($"BEETS [{Clock}] PROFILE {tag}: " + string.Join(", ", cost.OrderByDescending(c => c.d).Take(14).Select(c => $"{c.n} x{c.k} {c.d:0.00} ms")));
        }
        /// <summary>"-fling": beets thrown from every field the way the tools throw them (seeded), then how many are still
        /// moving a while later. Each moving beet costs every frame; ones that never stop pile up over a long game.</summary>
        IEnumerator FlingTest()
        {
            Random.InitState(7);
            int n = 0;
            for (int i = 0; i < B.State.Length && n < 5000; i += 37)
                if (B.State[i] == BeetState.Planted)
                {
                    B.Loosen(i, new Vector3(Random.Range(-7f, 7f), Random.Range(3f, 9f), Random.Range(-7f, 7f)));
                    n++;
                }
            float t0 = G.PlayTime;
            foreach (int s in new[] { 2, 5, 10, 20, 40, 80 })
            {
                while (G.PlayTime < t0 + s) yield return null;
                Debug.Log($"BEETS [{Clock}] FLING {n} thrown, {s} s later {B.Flying} still moving");
            }
        }
        /// <summary>"-robots": every robot fixed at once, then the CPU a frame at the town spot as game time goes by, in turns
        /// with the robots working and switched off (medians of five each): a cost per robot shows as the gap between them,
        /// a cost that grows by itself as both climbing.</summary>
        IEnumerator RobotsBench()
        {
            P.Place(G.W.OnGround(-20, 0) + Vector3.up * .1f, 90);
            P.LookAt(new Vector3(40, G.W.Height(-20, 0) + 1.6f, 0));
            var bots = Robot.All.ToList();
            IEnumerator Pair(string tag)
            {
                var on = new List<double>();
                var off = new List<double>();
                for (int k = 0; k < 5; k++)
                    for (int s = 0; s < 2; s++)
                    {
                        foreach (var r in bots) r.enabled = s == 0;
                        for (int i = 0; i < 10; i++) yield return null;
                        double c0 = Cpu;
                        for (int i = 0; i < 90; i++) yield return null;
                        (s == 0 ? on : off).Add((Cpu - c0) / 90);
                    }
                foreach (var r in bots) r.enabled = true;
                double Med(List<double> l) => l.OrderBy(v => v).ElementAt(l.Count / 2);
                Debug.Log($"BEETS [{Clock}] ROBOTS {tag}: {Med(on):0.00} ms CPU a frame working, {Med(off):0.00} switched off; {Census()}");
            }
            yield return Pair("none fixed");
            foreach (var r in bots)
                if (!r.Fixed) r.Restore(new RobotSave { p = r.transform.position });        // drones fly whatever the save says
            float t0 = G.PlayTime;
            foreach (int m in new[] { 1, 3, 6, 10, 15, 20, 30, 40 })
            {
                while (G.PlayTime < t0 + m * 60) yield return null;
                yield return Pair($"{bots.Count(r => r.Fixed)} fixed, {m} min");
            }
        }
        /// <summary>"-checks": the world fixes, through the same walking the bot (and Nav, for robots) uses.</summary>
        IEnumerator Checks()
        {
            var W = G.W;
            Vector3 Polar(float r, float deg) => W.OnGround(r * Mathf.Cos(deg * Mathf.Deg2Rad), r * Mathf.Sin(deg * Mathf.Deg2Rad));
            IEnumerator Route(string name, params Vector3[] way)
            {
                P.Place(way[0] + Vector3.up * .2f, 0);
                for (int i = 0; i < 10; i++) yield return null;
                int w0 = warps;
                float t0 = G.PlayTime;
                maxAbove = 0;
                for (int i = 1; i < way.Length; i++) yield return Walk(way[i], 1.5f);
                float miss = Flat(P.transform.position - way[way.Length - 1]);
                bool ok = warps == w0 && miss < 3 && maxAbove < 2.5f;
                Debug.Log($"BEETS CHECK {(ok ? "OK" : "FAIL")} {name}: warps {warps - w0}, at most {maxAbove:0.0} m above the ground, ended {miss:0.0} m from the goal, {G.PlayTime - t0:0} s");
            }
            // Smuggler's Cove: from the Beach path, through the slot behind the waterfall and into the cove
            yield return Route("walk into Smuggler's Cove", Polar(185, 262), Polar(228, 248));
            // Borscht Canyon: past the rock stack at (167, -247.5) where the -full run stuck on its foot at (176, -251.5) between
            // two cacti, from the open floor on one side to the other and back
            yield return Route("walk past the Canyon rock stack", W.OnGround(181, -246), W.OnGround(168, -259), W.OnGround(181, -246));
            // the Beetaloo: right round it on the island, past the collar
            yield return Route("walk round the Beetaloo", W.OnGround(318, -6), W.OnGround(372, -16), W.OnGround(396, 10), W.OnGround(372, 35),
                               W.OnGround(348, 12), W.OnGround(372, -16));
            // and close past it, quarter by quarter, where the bot walked into its buttresses and head-height cables (r 16: the
            // cables now lie on the ground and go under by r 14.6, in the cells kept for them)
            Vector3 Loo(float deg) => W.OnGround(372 + 16 * Mathf.Cos(deg * Mathf.Deg2Rad), 10 + 16 * Mathf.Sin(deg * Mathf.Deg2Rad));
            yield return Route("walk close round the Beetaloo", Loo(240), Loo(330), Loo(60), Loo(150), Loo(240), Loo(150), Loo(60), Loo(330), Loo(240));
            // the Storm Bridge: closed to the navigation mask while sunk, open when raised
            Vector3 a = W.OnGround(264, 10), b = W.OnGround(314, 10);
            Nav.SearchesLeft = 9;
            bool sunk = Nav.Path(a, b, out _, 400000) != null;
            G.Flags.Add("bridge");
            StormBridge.Pose(1);
            Nav.SearchesLeft = 9;
            var path = Nav.Path(a, b, out _, 400000);
            float deck = W.Height(289, 10);
            Debug.Log($"BEETS CHECK {(!sunk && path != null && deck > 2 ? "OK" : "FAIL")} Storm Bridge in the navigation mask: a path while sunk {sunk}, raised {(path == null ? "none" : path.Count + " points")}, ground mid-span {deck:0.0} m");
            yield return Route("walk over the Storm Bridge by Nav", a, b);
            yield return Route("walk back over the Storm Bridge by Nav", b, a);
            G.Flags.Remove("bridge");
            StormBridge.Pose(0);
            Nav.SearchesLeft = 9;
            Debug.Log($"BEETS CHECK {(Nav.Path(a, b, out _, 400000) == null && W.Height(289, 10) < 0 ? "OK" : "FAIL")} Storm Bridge sunk again: mask and heights put back ({W.Height(289, 10):0.0} m)");
            // the mine lift: costs its fix once, then rides
            G.Coins = 1300;
            P.Place(Lift.transform.position + Lift.transform.forward * 3, 0);
            yield return null;
            string prompt = Lift.Prompt;
            bool broken = !Lift.Working;
            int cost = Lift.Cost;
            yield return Use(Lift, 2.5f);
            double paid = 1300 - G.Coins;
            var low = FindObjectsByType<Elevator>(FindObjectsSortMode.None).First(e => e.to != "cave");
            int w1 = warps;
            yield return RideLift(Lift);
            bool down = Region(P.transform.position) == 1;
            float outside = Vector3.Dot(P.transform.position - low.transform.position, low.transform.forward);
            Debug.Log($"BEETS CHECK {(broken && Lift.Working && paid == cost && cost == 650 && down && outside > 2 && warps == w1 ? "OK" : "FAIL")} mine lift: \"{prompt}\", paid {paid:0}, rode down {down}, stepped {outside:0.0} m out of the cage, warps {warps - w1}");
            yield return Travel(low.transform.position + low.transform.forward * 8, 1.5f);     // a walk about down there first
            yield return RideLift(low);
            outside = Vector3.Dot(P.transform.position - Lift.transform.position, Lift.transform.forward);
            Debug.Log($"BEETS CHECK {(Region(P.transform.position) == 0 && outside > 2 && warps == w1 ? "OK" : "FAIL")} mine lift back up, stepped {outside:0.0} m out of the cage, warps {warps - w1}");
        }

        // ---- where to farm ----------------------------------------------------------------------
        bool Bridge => G.Flags.Contains("bridge");
        /// <summary>Whether an area can be reached yet. The Allotments are where you start; the Underroot is down the lift
        /// on the Ridge, the Cove behind the waterfall on the Beach, the Summit up the Peaks; the island needs the bridge.</summary>
        bool Reachable(int z) => z switch
        {
            0 => true,
            < Game.Gated => G.IsOpen(z),
            8 => G.IsOpen(4) && (Lift.Working || G.Coins > Lift.Cost * 1.2f),
            9 => Bridge,
            10 => G.IsOpen(5),
            11 => G.IsOpen(6),
            12 => G.IsOpen(3), // Whispering Woods, off the Bog
            _ => false
        };
        int Left(int z)
        {
            if (skip.Contains(z)) return 0;
            int n = 0;
            for (int i = 0; i < G.W.Meta.fields.Length; i++)
                if (G.W.Meta.fields[i].zone == z) n += G.W.Meta.fields[i].count - B.Sold[i];
            return n;
        }
        /// <summary>A land that still has a Mandrake to wake (Mandrake.Due).</summary>
        bool Spawnable(int z) => Mandrake.Wakes(z) && G.Woke[z] < Mandrake.Holds(z) && Left(z) > 0;
        /// <summary>The story route works a land's key field first, as its objective says (−1: anywhere in the land).</summary>
        int Focus(int z)
        {
            if (full || Bridge) return -1;
            for (int i = 0; i < G.W.Meta.fields.Length; i++)
            {
                var f = G.W.Meta.fields[i];
                if (f.zone == z && f.reward == "key" && B.Sold[i] < f.count) return i;
            }
            return -1;
        }
        List<int>[] beetsOf;
        /// <summary>The nearest beet of one field still to pull up or pick up.</summary>
        int NearestIn(int field, Vector3 p)
        {
            if (beetsOf == null)
            {
                beetsOf = new List<int>[G.W.Meta.fields.Length];
                for (int f = 0; f < beetsOf.Length; f++) beetsOf[f] = new List<int>();
                for (int i = 0; i < B.N; i++) beetsOf[B.Field[i]].Add(i);
            }
            int best = -1;
            float bd = 1e9f;
            foreach (int i in beetsOf[field])
                if ((B.State[i] == BeetState.Planted || B.State[i] == BeetState.Loose) && !B.IsHoming(i) && (B.Pos[i] - p).sqrMagnitude < bd)
                {
                    bd = (B.Pos[i] - p).sqrMagnitude;
                    best = i;
                }
            return best;
        }
        /// <summary>The story route: what a land still owes the story, the next gate's key (its key field) and the
        /// Mandrake for its own Thunder Stone.</summary>
        bool Owes(int z)
        {
            if (skip.Contains(z)) return false;
            for (int i = 0; i < G.W.Meta.fields.Length; i++)
            {
                var f = G.W.Meta.fields[i];
                if (f.zone == z && f.reward == "key" && B.Sold[i] < f.count) return true;
            }
            return StandingStone.Wants(z) && !G.Held.Contains(z) && !Mandrake.All.Exists(m => m.zone == z);
        }
        int[] Order => full ? everything : mainland;
        int PylonsLeft => Game.Pylons - Story.Numbered("pylon");
        /// <summary>The area to farm: the next one in key order, then the island once the bridge is up.</summary>
        int Zone
        {
            get {
                var o = Order;
                if (Bridge)
                {
                    // the island fields wake three Mandrakes, the pylons want four
                    if (PylonsLeft > G.Mandrakes + Mandrake.All.Count && (Left(9) == 0 || !Spawnable(9)))
                        foreach (int z in everything)
                            if (Reachable(z) && Spawnable(z)) return z;
                    if (Left(9) > 0 && (!full || o.All(z => !Reachable(z) || Left(z) == 0))) return 9;
                }
                if (!full && !Bridge)
                    foreach (int z in o)
                        if (Reachable(z) && Owes(z)) return z;
                foreach (int z in o)
                    if (Reachable(z) && Left(z) > 0) return z;
                return Bridge ? 9 : 0;
            }
        }
        /// <summary>0 the mainland, 1 the Underroot, 2 Volt Island: the three places the navigation mask does not join.</summary>
        static int Region(Vector3 p) => p.y < -15 ? 1 : p.x > 304 ? 2 : 0;
        int RegionOf(int zone) => zone == 8 ? 1 : zone == 9 ? 2 : 0;

        // ---- moving about ----------------------------------------------------------------
        /// <summary>Walk somewhere, on the Beet Rail if that is much quicker.</summary>
        IEnumerator Travel(Vector3 to, float reach)
        {
            // no path leads out of the Underroot, only the lift: a story errand (the bridge going up) can start down there
            if (Region(P.transform.position) == 1 && Region(to) != 1)
                yield return RideLift(FindObjectsByType<Elevator>(FindObjectsSortMode.None).First(e => e.to != "cave"));
            // nor into it: the robots keep pulling the Underroot, so its later Mandrakes can wake while the bot is up top
            // (round 4: chasing one from Volt Island by Nav was a NO PATH warp)
            if (Region(to) == 1 && Region(P.transform.position) != 1 && Lift.Working)
                yield return RideLift(Lift);
            yield return Rail(to);
            yield return GoTo(to, reach);
        }
        /// <summary>Ride a lift, then step out of the cage at the other end through its door (its front): walking straight
        /// for the goal from inside ran into the back of the cage.</summary>
        IEnumerator RideLift(Elevator e)
        {
            yield return Use(e, 2.5f);
            yield return Settle();
            // the ride is no cutscene, so Settle can end while the cage is still moving: walking then (stuck, held to the
            // cage floor) warped the bot at both ends
            for (float t = 0; P.Ride != null && t < 30; t += Time.deltaTime) yield return null;
            var off = FindObjectsByType<Elevator>(FindObjectsSortMode.None).OrderBy(x => (x.transform.position - P.transform.position).sqrMagnitude).First();
            // straight out, not by Nav: the cage stands in a blocked disc of the mask, so a path from inside it could set
            // off through the back of the cage
            Vector3 door = off.transform.position + off.transform.forward * 3.5f;
            for (float t = 0; t < 4 && Flat(door - P.transform.position) > 1; t += Time.deltaTime)
            {
                P.LookAt(door + Vector3.up * 1.6f);
                I.move = Vector2.up;
                yield return null;
            }
            I.move = Vector2.zero;
        }
        IEnumerator Rail(Vector3 to)
        {
            Vector3 me = P.transform.position;
            if (Region(me) == 1 || Region(to) == 1) yield break;
            var open = Station.All.Where(s => s.Open).ToList();
            if (open.Count < 2) yield break;
            var a = open.OrderBy(s => Flat(s.transform.position - me)).First();
            var b = open.OrderBy(s => Flat(s.transform.position - to)).First();
            float walk = Flat(to - me), via = Flat(a.transform.position - me) + Flat(to - b.transform.position);
            if (a == b || via + 60 > walk) yield break;
            rail = true;
            yield return Use(a, 3);
            if (Menus.I.Open) Menus.I.CloseScrap();
            a.Ride(b);
            yield return null;
            // lane AE: where the ride set the player down, against the platform (Station.Stand): a cold-loaded run
            // ended up 3.4 m above the platform, on the canopy roof, three times out of three; the old Stand looked down from
            // 6 m, which is above the canopy (eave 4.2 m, ridge 4.65 m)
            Vector3 stand = b.Stand, sp = b.transform.TransformPoint(new Vector3(-1.5f, 0, .4f));
            string old = Physics.Raycast(sp + Vector3.up * 6, Vector3.down, out var oh, 12, ~(1 << 2), QueryTriggerInteraction.Ignore)
                ? $"{oh.collider.name} {oh.point.y - sp.y:0.00} m up" : "nothing";
            for (float t = 0; P.Frozen && Flat(P.transform.position - b.transform.position) > 12 && t < 30; t += Time.deltaTime) yield return null;
            Vector3 down = P.transform.position;
            yield return Settle();
            rail = false;
            Vector3 got = P.transform.position;
            if (Flat(got - b.transform.position) < 12)
            {
                Say($"rode the Beet Rail from {a.Title} to {b.Title}");
                Debug.Log($"BEETS [{Clock}] RAIL set down {down.y - sp.y:0.00} m above the station base, {got.y - sp.y:0.00} m after settling (Stand {stand.y - sp.y:0.00} m; a ray from 6 m meets {old})");
                // step off the platform the way the ride faces you (away from the track) before asking Nav: from the
                // platform a path could set off back towards the track, and the stuck wiggle there climbed the shelter
                Vector3 off = b.transform.position + b.transform.forward * 4.5f;
                for (float t = 0; t < 2.5f && Flat(off - P.transform.position) > 1; t += Time.deltaTime)
                {
                    P.LookAt(off + Vector3.up * 1.6f);
                    I.move = Vector2.up;
                    yield return null;
                }
                I.move = Vector2.zero;
            }
            else
                Say($"RAIL RIDE FAILED from {a.Title} to {b.Title}, at {P.transform.position:0}");
        }
        /// <summary>The raised Storm Bridge is in the navigation mask (StormBridge.Deck), so the walk goes over it like
        /// any other path; say so the first time each way.</summary>
        IEnumerator GoTo(Vector3 to, float reach)
        {
            int from = Region(P.transform.position);
            yield return Walk(to, reach);
            int now = Region(P.transform.position);
            if (from != now && from != 1 && now != 1)
                Mile(now == 2 ? "walked over the Storm Bridge to Volt Island (navigation mask)" : "walked back over the Storm Bridge (navigation mask)");
        }
        IEnumerator Walk(Vector3 to, float reach)
        {
            float t = 0, stuck = 0;
            Vector3 last = P.transform.position;
            List<Vector3> path = null;
            int re = 0;
            while (t < 120)
            {
                Vector3 p = P.transform.position, d = to - p;
                d.y = 0;
                if (d.magnitude < reach) break;
                if (path == null)
                {
                    Nav.SearchesLeft = 9;
                    path = Nav.Path(p, to, out _, 400000);
                    if (path == null)
                    {
                        warps++;
                        Debug.Log($"BEETS [{Clock}] NO PATH {p:0} -> {to:0}, warping");
                        P.Place(G.W.OnGround(to.x, to.z) + Vector3.up * .2f, 0);
                        break;
                    }
                }
                while (path.Count > 1 && Flat(path[0] - p) < .7f) path.RemoveAt(0);
                maxAbove = Mathf.Max(maxAbove, p.y - G.W.Height(p.x, p.z));
                P.LookAt(new Vector3(path[0].x, P.cam.transform.position.y, path[0].z));
                I.move = Vector2.up;
                I.sprint = true;
                I.jump = stuck > .5f;
                yield return null;
                t += Time.deltaTime;
                stuck += Time.deltaTime;
                if (Flat(P.transform.position - last) > .5f)
                {
                    last = P.transform.position;
                    stuck = 0;
                }
                else if (stuck > 1.6f)
                {
                    path = null;
                    stuck = 0;
                    if (++re > 3)
                    {
                        warps++;
                        Debug.Log($"BEETS [{Clock}] STUCK at {p:0.0} going to {to:0.0}, warping; touching {Touching(p)}");
                        P.Place(G.W.OnGround(to.x, to.z) + Vector3.up * .2f, 0);
                        break;
                    }
                    I.move = new Vector2(Random.Range(-1f, 1f), -1);
                    yield return new WaitForSeconds(.5f);
                }
            }
            if (t >= 120) Debug.Log($"BEETS [{Clock}] walk timed out at {P.transform.position:0} going to {to:0}");
            I.move = Vector2.zero;
            I.jump = false;
        }
        static float Flat(Vector3 v) => new Vector2(v.x, v.z).magnitude;
        /// <summary>Which side of a closed gate the player can get to.</summary>
        float Side(Interactable g)
        {
            Vector3 a = g.transform.position + g.transform.forward * 2.6f;
            Nav.SearchesLeft = 9;
            return Nav.Path(P.transform.position, a, out _, 400000) != null ? 1 : -1;
        }
        IEnumerator Use(Interactable i, float reach = 1.9f)
        {
            Vector3 at = i.transform.position;
            if (i is Gate) at += i.transform.forward * 2.6f * Side(i);
            else at += i.transform.forward * .3f;
            yield return Travel(at, i is Gate ? 1 : reach);
            for (int k = 0; k < 8; k++)
            {
                if (!i) yield break; // the target can be destroyed while we walk or aim
                var c = i.GetComponentInChildren<Collider>();
                P.LookAt(k % 2 == 0 && c ? c.bounds.center : i.transform.position + Vector3.up * (.3f + k * .2f));
                yield return null;
                yield return null;
                if (P.Aim == i)
                {
                    I.useDown = true;
                    yield return null;
                    I.useDown = false;
                    yield return null;
                    while (Cine.Playing) yield return null;
                    yield break;
                }
                Vector3 to = i.transform.position - P.transform.position;
                if (Flat(to) > 1.3f)
                {
                    P.LookAt(i.transform.position);
                    I.move = Vector2.up;
                    yield return new WaitForSeconds(.12f);
                    I.move = Vector2.zero;
                }
            }
            aimMiss++;
            Say($"CAN'T AIM at {i.GetType().Name} {i.uid} aim={P.Aim} dist={Flat(i.transform.position - P.transform.position):0.0}");
            i.Use();
            yield return null;
            while (Cine.Playing) yield return null;
        }
        /// <summary>Screen fades run in real time, so wait for the player to be able to move again.</summary>
        IEnumerator Settle()
        {
            yield return new WaitForSeconds(.5f);
            for (float t = 0; P.Frozen && t < 30; t += Time.deltaTime) yield return null;
            yield return new WaitForSeconds(.5f);
        }

        // ---- errands: Mandrakes, keys, gates, tools, the story, robots ----------------------------------
        IEnumerator Chase()
        {
            foreach (var m in Mandrake.All.ToArray())
            {
                float t = 0;
                while (m && t < 40)
                {
                    if (Region(m.transform.position) != Region(P.transform.position) || !Nav.Line(P.transform.position, m.transform.position))
                    {
                        yield return Travel(m.transform.position, 4);
                        t += 1;
                        if (!m) break;
                    }
                    P.LookAt(m.transform.position + Vector3.up * .6f);
                    I.move = Vector2.up;
                    I.sprint = true;
                    if (P.Aim == m)
                    {
                        I.useDown = true;
                        yield return null;
                        I.useDown = false;
                    }
                    yield return null;
                    t += Time.deltaTime;
                }
                I.move = Vector2.zero;
                if (m)
                    Say($"mandrake got away at {m.transform.position:0} me {P.transform.position:0} blocked {G.W.Blocked(m.transform.position.x, m.transform.position.z)}");
            }
        }
        IEnumerator Errands()
        {
            yield return Chase();

            // keys, then the gates they open
            foreach (var k in FindObjectsByType<KeyPedestal>(FindObjectsSortMode.None))
                if (k.IsKey && !k.Flag && k.Ready && (k.field < 0 ? G.IsOpen(0) : Reachable(G.W.Meta.fields[k.field].zone)))
                {
                    yield return new WaitForSeconds(.3f);
                    yield return Use(k);
                    if (k.Flag) Mile($"took the {Game.KeyName(k.gate)}");
                }
            for (int z = 0; z < Game.Gated; z++)
                if (!G.IsOpen(z) && G.HasKey(z))
                {
                    var g = G.GateTo(z);
                    yield return Use(g, 3);
                    for (float t = 0; !g.Flag && t < 6; t += Time.deltaTime) yield return null;
                    yield return new WaitForSeconds(1);
                    if (g.Flag) Mile("opened " + Gate.Where(z));
                    else Say("GATE WOULD NOT OPEN: " + Gate.Where(z));
                }
            if (!G.IsOpen(0)) yield break;

            // tools from the Shed
            foreach (var s in FindObjectsByType<ToolShop>(FindObjectsSortMode.None))
                if (!G.Tools.Contains(s.tool) && s.price > 0 && (spread || kit.Contains(s.tool)) && G.Coins > s.price * 1.1f)
                {
                    yield return Use(s, 2.2f);
                    if (G.Tools.Contains(s.tool)) Mile("bought the " + s.tool);
                }

            // each land's Mandrake to its own Thunder Stone: on the story route straight away, with -full when near the
            // square or a few at a time
            int lit = Story.Numbered("stone");
            float home = Flat(P.transform.position);
            int want = G.Held.Count(h => h < 0 || StandingStone.Wants(h));
            if (want > 0 && (!full || home < 160 || want >= 2 || want + lit >= Game.Stones || Left(Zone) == 0))
            {
                foreach (var s in FindObjectsByType<StandingStone>(FindObjectsSortMode.None).OrderBy(s => (s.transform.position - P.transform.position).sqrMagnitude))
                    if (!s.Lit && G.Held.Exists(h => h == s.Land || h < 0))
                    {
                        yield return Use(s, 2.2f);
                        yield return new WaitForSeconds(1.5f);
                        if (s.Lit) Mile($"the {Mandrake.Land(s.Land)} Stone is awake ({Story.Numbered("stone")} of {Game.Stones})");
                    }
                if (Story.Numbered("stone") >= Game.Stones)
                    for (float t = 0; !Bridge && t < 90; t += Time.deltaTime) yield return null;
            }
            // spare Mandrakes go to an awake stone for Beet Souls while in town (after the bridge, to the pylons)
            if (!Bridge && home < 160 && G.Held.Exists(StandingStone.IsSpare))
            {
                var s = FindObjectsByType<StandingStone>(FindObjectsSortMode.None).Where(x => x.Lit)
                            .OrderBy(x => (x.transform.position - P.transform.position).sqrMagnitude).FirstOrDefault();
                for (int k = 0; s && k < 30 && G.Held.Exists(StandingStone.IsSpare); k++)
                {
                    int n = G.Mandrakes;
                    yield return Use(s, 2.2f);
                    yield return new WaitForSeconds(1.5f);
                    if (G.Mandrakes == n) break;
                    Say($"traded a spare Mandrake for a soul ({G.Souls} souls)");
                }
            }

            // the island: pylons, then the lever
            if (Bridge && G.Mandrakes > 0)
                foreach (var s in FindObjectsByType<SoulPylon>(FindObjectsSortMode.None).OrderBy(s => s.id))
                    if (G.Mandrakes > 0 && !G.Flags.Contains("pylon" + s.id))
                    {
                        yield return Use(s, 2.8f); // the pylon base holds you ~2.3 m off its front, so 2.2 stuck and warped
                        yield return new WaitForSeconds(2.5f);
                    }
            var lever = FindFirstObjectByType<BigLever>();
            if (lever && lever.Ready)
            {
                Mile("pulling the big lever");
                if (saveTest)
                {
                    rtDue.Clear();
                    yield return RoundTrip("before the big lever");
                    lever = FindFirstObjectByType<BigLever>();
                }
                yield return Use(lever, 2.5f);
                for (float t = 0; !G.Finished && t < 180; t += Time.deltaTime) yield return null;
                if (G.Finished && saveTest) yield return RoundTrip("after the big lever (finished)");
                if (G.Finished) yield break;
                Say("THE LEVER DID NOTHING");
            }

            // robots near the fields being worked
            int zone = Zone;
            foreach (var r in Robot.All.ToArray())
                if (!r.Fixed && !r.NeedsPack && r.cost < G.Coins * .6f && Region(r.transform.position) == RegionOf(zone) &&
                    G.W.ZoneAt(r.transform.position.x, r.transform.position.z) is int rz && (rz < 0 || Reachable(rz)) &&
                    G.W.Meta.fields.Any(f => f.zone == zone && Flat(new Vector3(f.x, 0, f.z) - r.transform.position) < 70))
                {
                    // only from the same side of the bridge and the lift; Harvest takes the bot over first
                    if (Region(P.transform.position) != Region(r.transform.position)) continue;
                    Nav.SearchesLeft = 9;
                    if (Nav.Path(P.transform.position, r.transform.position, out _, 400000) == null) continue;
                    yield return Use(r);
                    if (r.Fixed) Say($"fixed {r.type} for {r.cost} in {Name(zone)}");
                }
        }
        void Shop()
        {
            if (spread)
            {
                SpreadShop();
                return;
            }
            for (int n = 0; n < 40; n++)
            {
                var u = Upgrades.Groups
                            .Where(g => g.tab == "Player" && g.id != "Fount" || g.tab == "Tools" && kit.Contains(g.id) && G.Tools.Contains(g.id) ||
                                        g.tab == "Robots" && Robot.All.Any(r => r.Fixed && r.type.ToString() == g.id))
                            .SelectMany(g => g.ups)
                            .Where(q => !G.Maxed(q) && q.id != "vision" && q.id != "jump")
                            .OrderBy(q => G.Cost(q) * (q.id == "bag" || q.id == "price" ? .45f : 1))
                            .FirstOrDefault();
                float next = G.Tools.Contains("Vacuum")      ? G.Tools.Contains("Launcher") ? 1e9f : 1600
                             : G.Tools.Contains("Pitchfork") ? 600
                                                             : 1e9f;
                if (u != null && next < 1e8f && G.Cost(u) > next * .14f) break;
                if (u == null || G.Cost(u) > G.Coins * (G.Tools.Count < 2 && G.TotalSold > 120 ? .4f : .75f)) break;
                G.Buy(u);
            }
            Abilities();
        }
        void Abilities()
        {
            foreach (var g in Upgrades.Groups)
                if (g.ability != null && !G.Ability(g.id) && G.Maxed(g) && G.Souls >= g.souls)
                {
                    G.BuyAbility(g);
                    Say("ability " + g.ability);
                }
        }
        /// <summary>"-spread": a person's spending, not the bot's. Every group they own gets a turn (the player's own, every
        /// tool bought or found, the robots fixed), cheapest first, and coins are kept back for the next Shed tool.</summary>
        void SpreadShop()
        {
            float next = 1e9f;
            foreach (var t in FindObjectsByType<ToolShop>(FindObjectsSortMode.None))
                if (t.price > 0 && !G.Tools.Contains(t.tool)) next = Mathf.Min(next, t.price);
            for (int n = 0; n < 60; n++)
            {
                var u = Upgrades.Groups
                            .Where(g => g.tab == "Player" || g.tab == "Tools" && G.Tools.Contains(g.id) ||
                                        g.tab == "Robots" && Robot.All.Any(r => r.Fixed && r.type.ToString() == g.id))
                            .SelectMany(g => g.ups)
                            .Where(q => !G.Maxed(q))
                            .OrderBy(q => G.Cost(q))
                            .FirstOrDefault();
                if (u == null || G.Cost(u) > G.Coins * .75f) break;
                if (next < 1e8f && G.Cost(u) > next * .14f && G.Coins - G.Cost(u) < next * 1.1f) break;
                G.Buy(u);
            }
            Abilities();
        }

        // ---- harvesting ------------------------------------------------------------------------------
        int idles;
        IEnumerator Harvest()
        {
            int z = Zone;
            bool cave = Region(P.transform.position) == 1;
            if (z == 8 && !cave)
            {
                if (!Lift.Working)
                {
                    double c0 = G.Coins;
                    yield return Use(Lift, 2.5f);
                    if (Lift.Working) Mile($"paid {c0 - G.Coins:0} to fix the mine lift (had {c0:0})");
                    else
                    {
                        Say("COULD NOT FIX the mine lift");
                        yield break;
                    }
                }
                yield return RideLift(Lift);
                Say("rode the lift down to the Underroot, now at " + P.transform.position.ToString("0"));
            }
            if (z != 8 && cave)
                yield return RideLift(FindObjectsByType<Elevator>(FindObjectsSortMode.None).First(e => e.to != "cave"));
            // go to the nearest unfinished field of the area if it is out of reach from here (the key field on the story route)
            int focus = Focus(z);
            if (focus >= 0)
            {
                int k = NearestIn(focus, P.transform.position);
                if (k >= 0 && Flat(B.Pos[k] - P.transform.position) > 40)
                {
                    Say($"heading for the key field {Name(z)} {G.W.Meta.fields[focus].num}");
                    yield return Travel(B.Pos[k], 4);
                }
            }
            int far = -1;
            float fd = 1e9f;
            for (int f = 0; f < G.W.Meta.fields.Length; f++)
            {
                var m = G.W.Meta.fields[f];
                float d = Flat(new Vector3(m.x, 0, m.z) - P.transform.position);
                if (m.zone == z && B.Sold[f] < m.count && d < fd)
                {
                    fd = d;
                    far = f;
                }
            }
            if (far >= 0 && fd > 90)
            {
                var m = G.W.Meta.fields[far];
                int b = B.FindFar(new Vector3(m.x, 0, m.z), 60, BeetWorld.AnyLoose | BeetWorld.OnlyPlanted, z);
                Say($"heading for {Name(z)} {m.num}");
                yield return Travel(b >= 0 ? B.Pos[b] : G.W.OnGround(m.x, m.z), 4);
            }
            // the last beets of an area can be loose and scattered well away from the fields
            int next = B.FindFar(P.transform.position, 400, BeetWorld.AnyLoose | BeetWorld.OnlyPlanted, z);
            if (next >= 0 && Flat(B.Pos[next] - P.transform.position) > 60) yield return Travel(B.Pos[next], 4);
            bool idle = B.FindFar(P.transform.position, 150, BeetWorld.AnyLoose | BeetWorld.OnlyPlanted, z) < 0;
            // a Hauler only carries crates round its own area
            bool hauler = Robot.All.Any(r => r.Fixed && r.type == RobotType.Hauler && G.W.ZoneAt(r.transform.position.x, r.transform.position.z) == z);
            // lane AE: the key field's last beets can sit in a robot's crate (Turbine Ridge has no Hauler): with nothing of it
            // left to pull, the field is never sold out and the route stalled until the watchdog gave up on the land
            int key = Focus(z);
            bool keyCrated = key >= 0 && NearestIn(key, P.transform.position) < 0 && Crate.All.Any(c => c && c.n != null && c.n[key] > 0);
            if (keyCrated) Say($"the rest of {Name(z)} {G.W.Meta.fields[key].num} is in a crate: carrying it");
            if (idle || keyCrated || !hauler && Crate.All.Count > 2)
                foreach (var c in Crate.All.ToArray())
                {
                    if (!c || c.hauled || c.claimed || (c.transform.position - P.transform.position).magnitude > 160) continue;
                    P.Equip(0);
                    yield return Use(c);
                    if (P.Holding != c)
                    {
                        Say("could not lift crate " + c.Count);
                        continue;
                    }
                    yield return Use(Chute(), 2.1f);
                    if (P.Holding)
                    {
                        Say("CRATE SALE FAILED");
                        P.DropAll();
                    }
                    else
                        Say("sold a crate by hand");
                }
            if (idle && ++idles == 30)
            {
                Nav.SearchesLeft = 99;
                Debug.Log($"BEETS [{Clock}] idle in {Name(z)} at {P.transform.position:0}, {Left(z)} left");
                foreach (var r in Robot.All)
                    if (r.Fixed) Debug.Log("BEETS idle " + r);
                foreach (var c in Crate.All) Debug.Log($"BEETS idle crate {c.Count} at {c.transform.position:0.0} hauled {c.hauled} claimed {c.claimed}");
            }
            if (!idle) idles = 0;
            if (idle)
            {
                yield return new WaitForSeconds(3);
                yield break;
            }
            float t0 = G.PlayTime;
            bool vac = G.Tools.Contains("Vacuum"), fork = G.Tools.Contains("Pitchfork"), gun = G.Tools.Contains("Launcher");
            while (G.Room > 0 && G.PlayTime - t0 < 150)
            {
                int loose = B.Nearest(P.transform.position, fork || vac ? 14 : 5, BeetWorld.AnyLoose, z);
                B.Query(P.transform.position, 7, BeetWorld.AnyLoose, tmp);
                bool collect = loose >= 0 && (tmp.Count > (vac ? 40 : 12) || !fork);
                int i = collect ? loose : B.FindFar(P.transform.position, 120, BeetWorld.OnlyPlanted, z);
                if (focus >= 0 && !collect && (i < 0 || B.Field[i] != focus))
                {
                    int k = B.Sold[focus] >= G.W.Meta.fields[focus].count ? -1 : NearestIn(focus, P.transform.position);
                    if (k >= 0) i = k;
                    else focus = -1; // lane AE: nothing of it left to pull (the rest is in the bag, a robot or a crate): work on
                }
                if (i < 0) i = B.FindFar(P.transform.position, 120, BeetWorld.AnyLoose, z);
                if (i < 0) break;
                collect = B.State[i] != BeetState.Planted;
                if (i == lastI)
                    tries++;
                else
                {
                    lastI = i;
                    tries = 0;
                }
                string want = collect ? vac ? "Vacuum" : "Hand" : gun && tries < 3 ? "Launcher" : fork ? "Pitchfork" : "Hand";
                if (P.belt.Tool != want) P.Equip(G.Tools.IndexOf(want));
                yield return GoTo(B.Pos[i], want == "Launcher" ? 8 : want == "Pitchfork" ? 1.8f : 1.5f);
                Vector3 a = B.Pos[i];
                float t = 0;
                while (t < (want == "Vacuum"     ? 1.2f
                            : want == "Launcher" ? .5f
                                                 : 3) &&
                       G.Room > 0 && (want == "Vacuum" || B.State[i] == (collect ? B.State[i] : BeetState.Planted)) &&
                       B.State[i] != BeetState.Gone)
                {
                    if (collect)
                    {
                        if (B.IsHoming(i)) break;
                        a = B.Pos[i];
                    }
                    P.LookAt(a);
                    I.fire = I.fireDown = true;
                    yield return null;
                    t += Time.deltaTime;
                }
                I.fire = I.fireDown = false;
                if (t > 2.9f)
                    Say($"beet {i} ({B.State[i]}) would not come out with {want}: at {B.Pos[i]:0.0} me {P.transform.position:0.0} hot {B.Hot} aim {P.GroundAim(3.6f):0.0} blocked {G.W.Blocked(B.Pos[i].x, B.Pos[i].z)} grip {B.Grip01(i):0.0}");
            }
        }
        /// <summary>The nearest open chute the player can walk to.</summary>
        SellChute Chute()
        {
            Vector3 p = P.transform.position;
            int r = Region(p);
            return SellChute.All.Where(c => c.Open && Region(c.transform.position) == r && (c.zone < 0 || Reachable(c.zone)))
                       .OrderBy(c => (c.transform.position - p).sqrMagnitude)
                       .FirstOrDefault() ?? SellChute.Nearest(p, -1);
        }
        IEnumerator Sell()
        {
            if (G.BagCount == 0) yield break;
            var c = Chute();
            yield return Use(c, 2.1f);
            if (G.BagCount > 0) Say("SALE FAILED at " + c.uid);
        }
    }
}
