using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace Beets
{
    [Serializable]
    public class KV
    {
        public string k;
        public int v;
    }
    [Serializable]
    public class RobotSave
    {
        public string type, home;
        public Vector3 p, h; // where it stood, and its home (lane AE: Restore made p the home, so robots wandered off their land with each reload)
        public bool prop;
        public int[] n; // lane AE: the beets in its hands (they used to be dropped as a crate at each load, so crates piled up with reloads)
        public int z;   // lane AE: the land it works (Robot.Land); zs is false in older saves
        public bool zs;
    }
    [Serializable]
    public class CrateSave
    {
        public Vector3 p;
        public int[] n;
    }
    [Serializable]
    public class SaveData
    {
        public int version = 4; // 3: Quadrillion Beets 2; 4: Mandrakes belong to a land (held, woke, mandrakeZone)
        public double coins;
        public int keys, mandrakes, souls, props, step, ngplus;
        public float time;
        public long total;
        public List<KV> ups = new List<KV>();
        public List<string> flags = new List<string>(), tools = new List<string>(), ach = new List<string>();
        public int[] sold, bag;
        public string beets;
        public List<RobotSave> robots = new List<RobotSave>();
        public List<CrateSave> crates = new List<CrateSave>();
        public List<Vector3> mandrakeAt = new List<Vector3>();
        public List<int> held = new List<int>(), mandrakeZone = new List<int>();
        public int[] woke;
        public Vector3 pos;
        public float yaw;
        public bool finished;
    }

    /// <summary>Economy, progression and save state. Everything else asks this class.</summary>
    public class Game : MonoBehaviour
    {
        public static Game I;
        public double Coins;
        public int Souls, Propellers, Step, NgPlus;
        /// <summary>Mandrakes in hand, by the land each woke in (−1: from a save made before they had one).</summary>
        public readonly List<int> Held = new List<int>();
        public int Mandrakes => Held.Count;
        /// <summary>How many Mandrakes each land (zone) has woken so far (Mandrake.Due).</summary>
        public int[] Woke;
        public long TotalSold;
        public float PlayTime;
        public bool Finished;
        public readonly Dictionary<string, int> Level = new Dictionary<string, int>();
        public readonly HashSet<string> Flags = new HashSet<string>(), Ach = new HashSet<string>();
        public readonly List<string> Tools = new List<string> { "Hand" };
        public int[] Bag;
        public int BagCount;
        public WorldData W;
        public BeetWorld Beets;
        public GrassField Grass;
        public Player Player;
        public bool Paused, InMenu = true;
        public readonly Dictionary<string, float> Buffs = new Dictionary<string, float>();
        public event Action Changed;
        public event Action<int> FieldDone;
        public static string SaveDir;
        /// <summary>Three farms can be kept side by side.</summary>
        public const int Slots = 3;
        public static int Slot
        {
            get => Mathf.Clamp(PlayerPrefs.GetInt("slot", 0), 0, Slots - 1);
            set => PlayerPrefs.SetInt("slot", value);
        }
        public static string PathOf(int slot) => Path.Combine(SaveDir ?? Application.persistentDataPath,
                                                       slot == 0 ? "save.json" : $"save{slot + 1}.json");
        public string SavePath => PathOf(SaveDir != null ? 0 : Slot);
        public static bool NoSave;
        float autosave = 15;
        bool[] done;

        void Awake()
        {
            I = this;
            Application.targetFrameRate = 120;
            if (Settings.Phone || Settings.MobileGpu) gameObject.AddComponent<Pace>();
#if ENABLE_WINMD_SUPPORT && !UNITY_EDITOR
            // On an Xbox, B also means Back, and an app that does not answer Back is closed.
            UnityEngine.WSA.Application.InvokeOnUIThread(
                () => Windows.UI.Core.SystemNavigationManager.GetForCurrentView().BackRequested += (s, e) => e.Handled = true, false);
#endif
            W = WorldData.Load();
            Bag = new int[W.Meta.fields.Length];
            done = new bool[Bag.Length];
            Woke = new int[W.Meta.zones.Length];
            Beets = FindFirstObjectByType<BeetWorld>();
            Beets.Init(W);
            Grass = FindFirstObjectByType<GrassField>();
            Grass.Init(W);
            Player = FindFirstObjectByType<Player>();
            gates = FindObjectsByType<Gate>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            plinths = FindObjectsByType<KeyPedestal>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            stones = FindObjectsByType<StandingStone>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            pylons = FindObjectsByType<SoulPylon>(FindObjectsInactive.Include, FindObjectsSortMode.None);
        }
        Gate[] gates;
        KeyPedestal[] plinths;
        StandingStone[] stones;
        SoulPylon[] pylons;

        // ---- keys ------------------------------------------------------------------------------
        /// <summary>The order the areas open in. Each key is earned in the area before its gate.</summary>
        static readonly int[] chain = { 0, 1, 2, 3, 4, 5, 6, 7 };
        public const int Gated = 8;
        static readonly string[] keyNames = { "Allotments key", "Prairie key", "Orchard key", "Bog key", "Ridge key", "Beach key",
                                              "Peaks key", "Canyon key" };
        public static string KeyName(int zone) => keyNames[Mathf.Clamp(zone, 0, Gated - 1)];
        // lane X: asked every frame (ToolBelt): no strings made, no LINQ
        static readonly string[] holdKey = Enumerable.Range(0, 16).Select(z => "holdkey" + z).ToArray();
        static string HoldKey(int zone) => zone >= 0 && zone < holdKey.Length ? holdKey[zone] : "holdkey" + zone;
        public bool HasKey(int zone) => Flags.Contains(HoldKey(zone));
        public int Keys
        {
            get
            {
                // lane AB: the 16 possible key flags, not every flag (a late game has hundreds; the HUD asks on each change)
                int n = 0;
                foreach (var k in holdKey)
                    if (Flags.Contains(k)) n++;
                return n;
            }
        }
        public void GiveKey(int zone) => Flags.Add(HoldKey(zone));
        public void UseKey(int zone) => Flags.Remove(HoldKey(zone));
        public Gate GateTo(int zone) // lane X: loops, not Array.Find with a lambda (the goals ask several times a second)
        {
            foreach (var g in gates)
                if (g.zone == zone) return g;
            return null;
        }
        public bool IsOpen(int zone) => zone >= Gated || !GateTo(zone) || GateTo(zone).Flag;
        KeyPedestal PlinthFor(int zone)
        {
            foreach (var k in plinths)
                if (k.IsKey && k.gate == zone) return k;
            return null;
        }
        /// <summary>One line saying where the key to a gate is.</summary>
        public string KeyHint(int zone)
        {
            if (HasKey(zone)) return "You have the " + KeyName(zone);
            var k = PlinthFor(zone);
            if (k.field < 0) return $"The {KeyName(zone)} is in the Shed";
            var f = W.Meta.fields[k.field];
            return k.Ready ? $"The {KeyName(zone)} is waiting on its pedestal in {WorldData.ZoneName(f.zone)}"
                           : $"Sell all of {WorldData.ZoneName(f.zone)} {f.num} to earn the {KeyName(zone)}";
        }
        public void GateOpened(int zone)
        {
            Advance(zone == 0 ? 6 : zone == 1 ? 7 : 8);
            Story.Event("gate_open");
            Story.Event("gate" + zone);
            Dirty();
            Save();
        }

        // ---- stats -------------------------------------------------------------------------
        public int Lv(string id) => Level.TryGetValue(id, out int v) ? v : 0;
        public float Stat(string id)
        {
            var u = Upgrades.ById[id];
            return u.v[Mathf.Min(Lv(id), u.v.Length - 1)];
        }
        public int Count(string id) => Mathf.RoundToInt(Stat(id));
        public bool Ability(string g)
        {
            if (!abilityKey.TryGetValue(g, out var k)) abilityKey[g] = k = "ability_" + g; // lane X: asked every frame
            return Flags.Contains(k);
        }
        static readonly Dictionary<string, string> abilityKey = new Dictionary<string, string>();
        public float Cost(Upgrade u) => u.cost[Mathf.Min(Lv(u.id), u.Max - 1)];
        public bool Maxed(Upgrade u) => Lv(u.id) >= u.Max;
        public bool Maxed(Group g) => g.ups.All(Maxed);
        public bool Buy(Upgrade u)
        {
            if (Maxed(u) || Coins < Cost(u))
            {
                Sfx.Play("deny");
                return false;
            }
            Coins -= Cost(u);
            Level[u.id] = Lv(u.id) + 1;
            Sfx.Play("upgrade");
            if (Step == 2) Advance(3);
            Story.Event("first_upgrade");
            if (Upgrades.Tab("Robots").All(Maxed)) Achieve("maxbots");
            if (Upgrades.Tab("Player").All(Maxed)) Achieve("maxall");
            Dirty();
            return true;
        }
        public bool BuyAbility(Group g)
        {
            if (Ability(g.id) || !Maxed(g) || Souls < g.souls)
            {
                Sfx.Play("deny");
                return false;
            }
            Souls -= g.souls;
            Flags.Add("ability_" + g.id);
            Sfx.Play("stone");
            Hud.I.Toast(g.ability + " unlocked!");
            Dirty();
            return true;
        }
        public bool Pay(float c)
        {
            if (Coins < c)
            {
                Sfx.Play("deny");
                Hud.I.Toast("Not enough coins");
                return false;
            }
            Coins -= c;
            Sfx.Play("buy");
            Dirty();
            return true;
        }
        public void Earn(double c, bool show = true)
        {
            Coins += c;
            if (show) Hud.I.Gain(c);
            Dirty();
        }
        public void Dirty() => Changed?.Invoke();

        /// <summary>Field bonuses are local until the whole zone is cleared, then they follow you everywhere.</summary>
        public float Bonus(string type, int zone = -2)
        {
            if (zone == -2) zone = Zone;
            // every robot asks every frame, and working it out is fields x fields once most are done: remember it until
            // a field is finished (Complete, Load and NewGame forget it)
            if (!fieldBonus.TryGetValue((type, zone), out float b))
            {
                for (int i = 0; i < done.Length; i++)
                {
                    if (!done[i]) continue;
                    var f = W.Meta.fields[i];
                    if (f.zone != zone && !ZoneDone(f.zone)) continue;
                    if (f.reward == type) b += type == "income" ? .03f : .06f;
                    if (type == "income" && f.reward == "bigincome") b += .15f;
                }
                fieldBonus[(type, zone)] = b;
            }
            if (Buffs.ContainsKey(type)) b += type == "income" ? .2f : .4f;
            return 1 + b;
        }
        readonly Dictionary<(string, int), float> fieldBonus = new Dictionary<(string, int), float>();
        public float Price => Stat("price") * Bonus("income") * (1 + NgPlus * .25f);
        public bool FieldIsDone(int f) => done[f];
        public bool ZoneDone(int z)
        {
            for (int i = 0; i < done.Length; i++)
                if (W.Meta.fields[i].zone == z && !done[i]) return false;
            return true;
        }

        // ---- where am I -----------------------------------------------------------------------
        public int Zone { get; private set; } = -1;
        public int Field { get; private set; } = -1;
        float locT;
        void Locate()
        {
            if ((locT -= Time.deltaTime) > 0) return;
            locT = .25f;
            Vector3 p = Player.transform.position;
            int i = Beets.Nearest(p, 7, ~0);
            if (i >= 0)
                Field = Beets.Field[i];
            else
            {
                float bd = 1e9f;
                int bf = -1;
                for (int f = 0; f < W.Meta.fields.Length; f++)
                {
                    var m = W.Meta.fields[f];
                    float d = Vector2.Distance(new Vector2(m.x, m.z), new Vector2(p.x, p.z)), r = Mathf.Sqrt(m.count * .085f) + 7;
                    if (d < r && d < bd)
                    {
                        bd = d;
                        bf = f;
                    }
                }
                Field = bf;
            }
            int z = Field >= 0 ? W.Meta.fields[Field].zone : HubZone(p);
            if (z != Zone)
            {
                Zone = z;
                if (z >= 0 && Flags.Add("seen" + z))
                {
                    Hud.I.Title(WorldData.ZoneName(z));
                    Story.Event("zone" + z);
                    if (Enumerable.Range(0, W.Meta.zones.Length).All(i => Flags.Contains("seen" + i))) Achieve("explorer");
                }
            }
            WakeBare();
        }
        /// <summary>Away from any field, the zone map from world.py says which area this is (−1 is Beetsburg).</summary>
        int HubZone(Vector3 p)
        {
            int z = W.ZoneAt(p.x, p.z);
            return z < 0 || z >= W.Meta.zones.Length ? -1 : z;
        }

        // ---- bag and selling ---------------------------------------------------------------------
        public int Capacity => Count("bag") * Pickups.BagBoost; // the Double Bag juice box
        public int Room => Capacity - BagCount;
        public bool Take(int beet, Transform into)
        {
            if (Room <= 0)
            {
                BagFull();
                if (Room <= 0) return false;
            }
            if (Beets.IsHoming(beet)) return false;
            Bag[Beets.Field[beet]]++;
            BagCount++;
            Beets.Home(beet, into);
            Achieve("first");
            if (Step == 0 && BagCount + TotalSold >= 5) Advance(1);
            Dirty();
            return true;
        }
        float fullT;
        public void BagFull()
        {
            if (Ability("Body") && BagCount >= 50)
            {
                var n = (int[])Bag.Clone();
                Array.Clear(Bag, 0, Bag.Length);
                BagCount = 0;
                Crate.Spawn(Player.transform.position - Player.transform.forward * 1.1f + Vector3.up * .8f, n);
                Sfx.Play("box");
                Dirty();
                return;
            }
            if (Time.time > fullT)
            {
                fullT = Time.time + 1.5f;
                Hud.I.Toast("Your bag is full");
                Story.Event("bag_full");
                Sfx.Play("deny", .4f);
            }
        }
        public double Sell(int[] n, Vector3 at)
        {
            int c = 0;
            for (int i = 0; i < n.Length; i++)
                if (n[i] > 0)
                {
                    c += n[i];
                    Beets.Sold[i] += n[i];
                }
            if (c == 0) return 0;
            double v = c * Price;
            TotalSold += c;
            Earn(v);
            Sfx.Play("sell", .9f, at);
            Fx.Sell(at, c);
            if (Step == 1) Advance(2);
            Story.Event("first_sale");
            if (Coins >= 1e3) Story.Event("coins_1k");
            if (Coins >= 1e5) Story.Event("coins_100k");
            if (Coins >= 1e6) Story.Event("coins_1m");
            for (int i = 0; i < n.Length; i++)
                if (n[i] > 0 && !done[i] && Beets.Sold[i] >= W.Meta.fields[i].count) Complete(i);
            Dirty();
            return v;
        }
        public void SellBag(Vector3 at)
        {
            if (BagCount == 0)
            {
                Hud.I.Toast("Nothing to sell yet");
                Sfx.Play("deny", .5f);
                return;
            }
            var n = (int[])Bag.Clone();
            Array.Clear(Bag, 0, Bag.Length);
            BagCount = 0;
            Sell(n, at);
        }
        static readonly Dictionary<string, string> rewardText =
            new Dictionary<string, string> { { "speed", "Movement +6%" },
                                             { "harvest", "Harvest speed +6%" },
                                             { "income", "Income +3%" },
                                             { "power", "Pull power +6%" },
                                             { "key", "Key" },
                                             { "propeller", "Propeller" },
                                             { "bigincome", "Income +15%" } };
        /// <summary>Achievement for clearing each area, by zone id (see design/world.md).</summary>
        public static readonly string[] ZoneAch = { "allotments", "prairie", "orchard", "bog",  "ridge",  "beach",
                                                    "peaks",      "canyon",  "underroot", "volt", "cove", "summit" };
        public static string RewardText(string r) => rewardText[r];
        /// <summary>What clearing a field pays, naming the key if it is one.</summary>
        public string RewardOf(int f)
        {
            string r = W.Meta.fields[f].reward;
            return r == "key" ? KeyName(Array.Find(plinths, k => k.field == f).gate) : RewardText(r);
        }
        void Complete(int f)
        {
            done[f] = true;
            fieldBonus.Clear();
            var m = W.Meta.fields[f];
            Sfx.Play("field");
            Hud.I.Big(WorldData.ZoneName(m.zone) + " " + m.num + " cleared!",
                      m.reward == "key"         ? KeyName(Array.Find(plinths, k => k.field == f).gate) + " unlocked!  Look for the golden light"
                      : m.reward == "propeller" ? "Propeller unlocked!  Look for the golden light"
                                                : RewardText(m.reward));
            if (f == 0 && Step < 4) Advance(4);
            if (ZoneDone(m.zone))
            {
                Achieve(ZoneAch[m.zone]);
                if (m.zone == 0) Story.Event("allotments_done");
            }
            Story.Event("field_done");
            FieldDone?.Invoke(f);
            Save();
        }
        public void OnUprooted(int beet)
        {
            Fx.Uproot(Beets.Pos[beet], beet);
            int f = Beets.Field[beet];
            var m = W.Meta.fields[f];
            bool secret = m.zone >= 10;
            // each land wakes its own Mandrakes as it is harvested; near the player, so a robot far off does not wake one
            if ((Beets.Pos[beet] - Player.transform.position).sqrMagnitude < 60 * 60 && Mandrake.Due(m.zone))
                WakeMandrake(m.zone, Beets.Pos[beet]);
            if (m.zone >= 2 && !secret && UnityEngine.Random.value < .0011f)
            {
                BoomBeet.Spawn(Beets.Pos[beet]);
                Story.Event("boom");
            }
        }

        void WakeMandrake(int zone, Vector3 at)
        {
            Woke[zone]++;
            Mandrake.Spawn(at, zone);
            Story.Event("mandrake_spawn");
            Hud.I.Objective();
        }
        /// <summary>A land the robots have pulled bare can't wake its Mandrake from a beet, so it wakes in front of you.</summary>
        void WakeBare()
        {
            int z = Zone;
            if (!Mandrake.Due(z) || Mandrake.Planted(z) > 40 || Cine.Playing) return;
            Vector3 p = Player.transform.position, a = p + Player.transform.forward * 7;
            WakeMandrake(z, W.Blocked(a.x, a.z) ? W.OnGround(p.x, p.z) : W.OnGround(a.x, a.z));
        }

        // ---- objectives -------------------------------------------------------------------------------
        public struct Goal
        {
            public string text, icon;
            public Vector3? at;
            public Goal(string t, string i = "star", Vector3? p = null)
            {
                text = t;
                icon = i;
                at = p;
            }
        }
        /// <summary>What to do next: the way to the next area, and the story of the standing stones alongside it. The
        /// HUD asks twice a second and the map ten times, so the list is reused (read it before the next call) and each
        /// line is only formatted again when one of its names or numbers changes; the pins are worked out every time.</summary>
        public List<Goal> Goals()
        {
            var l = goalList;
            l.Clear();
            if (Step == 0)
                l.Add(new Goal(Say("Pull up beets with [LMB]   {2} / 5", null, null, Math.Min(BagCount + TotalSold, 5)), "beet"));
            else if (Step == 1)
                l.Add(new Goal("Sell your beets at the chute  [E]", "chute",
                               SellChute.Nearest(Player.transform.position, -1)?.transform.position + Vector3.up * 1.6f));
            else if (Step == 2)
                l.Add(new Goal("Press [TAB] and buy an upgrade", "price"));
            else
            {
                if (NextKey() is Goal k) l.Add(k);
                if (Step >= 8 && StoryGoal() is Goal t) l.Add(t);
            }
            return l;
        }
        readonly List<Goal> goalList = new List<Goal>(2);
        readonly Dictionary<string, (string a, string b, long x, long y, long z, string s)> said =
            new Dictionary<string, (string, string, long, long, long, string)>();
        /// <summary>A goal line from its format ({0} {1} names, {2} {3} {4} numbers), kept until one of them changes.</summary>
        string Say(string fmt, string a, string b, long x, long y = 0, long z = 0)
        {
            if (said.TryGetValue(fmt, out var c) && c.a == a && c.b == b && c.x == x && c.y == y && c.z == z) return c.s;
            string s = string.Format(fmt, a, b, x, y, z);
            said[fmt] = (a, b, x, y, z, s);
            return s;
        }
        int unlockZ = -1;
        string unlockText;
        Goal? NextKey()
        {
            foreach (int z in chain)
            {
                var g = GateTo(z);
                if (g.Flag) continue;
                if (HasKey(z))
                {
                    if (unlockZ != z) unlockText = "Unlock " + Gate.Where(unlockZ = z);
                    return new Goal(unlockText, "lock", g.transform.position + Vector3.up * 1.9f);
                }
                var k = PlinthFor(z);
                Vector3 at = k.transform.position + Vector3.up * 2;
                if (k.field < 0) return new Goal(Say("Fetch the {0} from the Shed", KeyName(z), null, 0), "key", at);
                if (k.Ready) return new Goal(Say("Take the {0} from its pedestal", KeyName(z), null, 0), "key", at);
                var f = W.Meta.fields[k.field];
                return new Goal(Say("{0}: sell all of {1} {2}   {3:N0} / {4:N0}", KeyName(z), WorldData.ZoneName(f.zone), f.num,
                                    Beets.Sold[k.field], f.count), "key", at);
            }
            return null;
        }
        public const int Stones = 8, Pylons = 4;
        /// <summary>
        /// The story after the Orchard opens: each of the eight farm lands wakes a Mandrake for its own Thunder Stone in
        /// the square, which raise the Storm Bridge (step 10); Volt Island wakes four more for the Volt Pylons as it is
        /// cleared (step 11); then the big lever (step 12).
        /// </summary>
        Goal? StoryGoal()
        {
            int lit = Story.Numbered("stone"), py = Story.Numbered("pylon");
            Vector3 me = Player.transform.position;
            Mandrake run = null; // the nearest loose Mandrake (loops, not LINQ: asked ten times a second)
            float best = float.MaxValue;
            foreach (var m in Mandrake.All)
            {
                float d = (m.transform.position - me).sqrMagnitude;
                if (d < best) (best, run) = (d, m);
            }
            Vector3? loose = run ? run.transform.position + Vector3.up * 1.6f : (Vector3?)null;
            Vector3? Nearest<T>(T[] all, Func<T, bool> todo, float up) where T : Component
            {
                T near = null;
                float nd = float.MaxValue;
                foreach (var x in all)
                {
                    if (!todo(x)) continue;
                    float d = (x.transform.position - me).sqrMagnitude;
                    if (d < nd) (nd, near) = (d, x);
                }
                return near ? near.transform.position + Vector3.up * up : (Vector3?)null;
            }
            if (Step <= 9)
            {
                // a Mandrake in hand that a sleeping stone wants: take it to its stone
                foreach (int h in Held)
                    if (h < 0)
                        return new Goal(Say("Offer your Mandrake to a sleeping Thunder Stone   {2} / {3} awake", null, null, lit, Stones), "stone",
                                        Nearest(stones, x => !x.Lit, 2.6f));
                    else if (StandingStone.Wants(h))
                        return new Goal(Say("Offer the {0} Mandrake to the {0} Stone in the square   {2} / {3} awake", Mandrake.Land(h), null, lit, Stones),
                                        "stone", Nearest(stones, x => x.Land == h, 2.6f));
                if (run)
                    return new Goal(StandingStone.Wants(run.zone) ? Say("Catch the {0} Mandrake!", Mandrake.Land(run.zone), null, 0) : "Catch the Mandrake!",
                                    "mandrake", loose);
                int z = NextLand();
                if (z < 0) return null;
                bool here = Zone == z, open = z == 8 ? IsOpen(4) : IsOpen(z);
                string where = WorldData.ZoneName(z);
                if (!open) return new Goal(Say("Thunder Stones   {2} / {3} awake.  The next Mandrake sleeps in {0}", where, null, lit, Stones), "stone");
                if (Mandrake.Due(z))
                    return new Goal(Say("Pull a beet in {0}: its Mandrake is ready to wake", where, null, 0), "mandrake", here ? null : LandMark(z));
                if (lit == 0 && Woke.Sum() == 0 && !Flags.Contains("met_mother"))
                    return new Goal("Something is stirring in the Bog. Find out what wakes the Thunder Stones", "mandrake");
                return new Goal(Say("Harvest {0} to wake its Mandrake   {2:N0} / {3:N0}", where, null, Math.Min(Mandrake.Harvested(z), Mandrake.Mark(z, 0)), Mandrake.Mark(z, 0)),
                                "mandrake", here ? null : LandMark(z));
            }
            if (Step == 10) return new Goal("Cross the Storm Bridge to Volt Island", "gate", new Vector3(290, 8, 10));
            if (Step == 11)
                return Mandrakes > 0 ? new Goal(Say("Light the Volt Pylons with Mandrakes   {2} / {3}", null, null, py, Pylons), "soul",
                                                Nearest(pylons, x => !Flags.Contains("pylon" + x.id), 3))
                       : run         ? new Goal("Catch the Mandrake!", "mandrake", loose)
                       : Mandrake.Due(9) ? new Goal("Pull a beet on Volt Island: a Mandrake is ready to wake", "mandrake")
                                     : new Goal(Say("Harvest Volt Island to wake Mandrakes for the pylons   {2} / {3} lit", null, null, py, Pylons), "mandrake",
                                                Zone == 9 ? null : new Vector3(290, 8, 10));
            if (Step == 12)
                return ZoneDone(9) ? new Goal("Pull the big lever at the Beetaloo", "power", Beetaloo + Vector3.up * 2)
                                   : new Goal("Clear every field on Volt Island", "beet");
            return null;
        }
        /// <summary>The land whose Mandrake to look for next: the one you are in if its stone sleeps, else the first in
        /// key order that can be reached, else the first that can't yet. −1 when every sleeping stone's Mandrake is out.</summary>
        int NextLand()
        {
            bool Todo(int z) => StandingStone.Wants(z) && !Held.Contains(z);
            if (Zone >= 1 && Zone <= 8 && Todo(Zone)) return Zone;
            int later = -1;
            for (int z = 1; z <= 8; z++)
                if (Todo(z))
                {
                    if (z == 8 ? IsOpen(4) : IsOpen(z)) return z;
                    if (later < 0) later = z;
                }
            return later;
        }
        Elevator lift;
        /// <summary>Where to point for a land: its gate, or for the Underroot the mine lift on the Ridge.</summary>
        Vector3? LandMark(int z)
        {
            if (z == 8)
            {
                if (!lift) lift = FindObjectsByType<Elevator>(FindObjectsSortMode.None).FirstOrDefault(e => e.to == "cave");
                return lift ? lift.transform.position + Vector3.up * 2.5f : (Vector3?)null;
            }
            var g = GateTo(z);
            return g ? g.transform.position + Vector3.up * 1.9f : (Vector3?)null;
        }
        public static readonly Vector3 Beetaloo = new Vector3(372, 6, 10);
        public void Advance(int s)
        {
            if (s > Step)
            {
                Step = s;
                Hud.I.Objective();
                Dirty();
            }
        }
        public void Achieve(string id)
        {
            if (!Ach.Add(id)) return;
            Ach a = null; // lane X: a loop (a lambda over id was allocated on every call, i.e. every pluck)
            foreach (var x in Achievements.All)
                if (x.id == id)
                {
                    a = x;
                    break;
                }
            if (a == null)
            {
                Debug.LogWarning("No achievement " + id);
                return;
            }
            Hud.I.Achievement(a);
            Sfx.Play("ach", .7f);
        }
        public void GiveTool(string t)
        {
            if (Tools.Contains(t)) return;
            Tools.Add(t);
            Hud.I.Big("New tool: " + Upgrades.GroupById[t].name, "Swap tools with [SCROLL]");
            Sfx.Play("field");
            if (Tools.Count >= 20) Achieve("tools");
            Story.Event("new_tool");
            if (t == "Tractor") Story.Event("tractor");
            Player.Equip(Tools.Count - 1);
            Dirty();
            Save();
        }

        void Update()
        {
            long t0 = CpuProbe.Now;
            Tick();
            CpuProbe.Add(CpuProbe.Game, t0);
        }
        void Tick()
        {
            if (!InMenu) Locate();
            if (Paused || InMenu) return;
            PlayTime += Time.deltaTime;
            foreach (var k in Buffs.Keys.ToArray())
                if ((Buffs[k] -= Time.deltaTime) <= 0)
                {
                    Buffs.Remove(k);
                    Dirty();
                }
            if ((autosave -= Time.deltaTime) < 0)
            {
                autosave = Web ? 15 : 60;
                Save();
            }
        }
        void LateUpdate()
        {
            var cam = Camera.main;
            if (!cam) return;
            Shader.SetGlobalVector("_PlayerPos", InMenu ? new Vector3(0, -99, 0) : Player.transform.position);
            if (InMenu || Film.Free) Shader.SetGlobalVector("_PlayerPos", cam.transform.position + Vector3.down * 6);
            // lane AB: the beets' pick runs as a job while the grass is picked and queued
            Beets.DrawBegin(cam);
            try { Grass.Draw(cam); }
            finally { Beets.DrawEnd(); }
        }
        void OnApplicationQuit()
        {
            if (!InMenu) Save(sync: true, thumb: false);
            else FlushSave();
        }
        /// <summary>Phones and consoles stop an app without quitting it, so save as soon as it goes to the background.</summary>
        void OnApplicationPause(bool away)
        {
            if (away && !InMenu && (Web || Console || Application.isMobilePlatform || Settings.MobileGpu)) Save(sync: true, thumb: false);
        }
        /// <summary>A browser tab can close without a word, so the web version saves more often.</summary>
        public static bool Web => Application.platform == RuntimePlatform.WebGLPlayer;
        /// <summary>The Xbox version is a Universal Windows app.</summary>
        public static bool Console => Application.platform == RuntimePlatform.WSAPlayerX64;
        void OnApplicationFocus(bool here)
        {
            if (!here && Web && !InMenu) Save();
        }

        // ---- save / load ---------------------------------------------------------------------------------
        static readonly object saveLock = new object();
        static System.Threading.Tasks.Task saveTask;
        public static void FlushSave()
        {
            var t = saveTask;
            if (t != null && !t.IsCompleted)
            {
                try { t.Wait(3000); } catch { }
            }
        }
        static void WriteSaveFile(string path, string json)
        {
            lock (saveLock)
            {
                try
                {
                    File.WriteAllText(path + ".tmp", json);
                    if (File.Exists(path)) File.Delete(path);
                    File.Move(path + ".tmp", path);
                }
                catch (Exception e)
                {
                    Debug.LogWarning("Save failed: " + e.Message);
                }
            }
        }
        public bool HasSave
        {
            get
            {
                FlushSave();
                return File.Exists(SavePath);
            }
        }
        public SaveData Peek(int slot = -1)
        {
            FlushSave();
            try
            {
                string f = slot < 0 ? SavePath : PathOf(slot);
                return File.Exists(f) ? JsonUtility.FromJson<SaveData>(File.ReadAllText(f)) : null;
            }
            catch
            {
                return null;
            }
        }
        public void Save() => Save(sync: false, thumb: true);
        public void Save(bool sync, bool thumb)
        {
            if (NoSave || InMenu) return;
            if (thumb && !Menus.I.Open) Thumb.Take();
            var s = new SaveData { version = 4,          coins = Coins,        keys = Keys,        mandrakes = Mandrakes,
                                   souls = Souls,        props = Propellers, step = Step,
                                   ngplus = NgPlus,      time = PlayTime,    total = TotalSold,
                                   sold = Beets.Sold,    bag = Bag,          beets = Beets.Pack(),
                                   pos = Player.SafePos, yaw = Player.Yaw,   finished = Finished };
            foreach (var k in Level) s.ups.Add(new KV { k = k.Key, v = k.Value });
            s.flags.AddRange(Flags);
            s.tools.AddRange(Tools);
            s.ach.AddRange(Ach);
            foreach (var r in Robot.All)
                if (r.Fixed)
                {
                    s.robots.Add(new RobotSave { type = r.type.ToString(), home = r.uid, p = r.transform.position, h = r.Home, prop = r.Flying,
                                                 n = r.Held > 0 ? (int[])r.hold.Clone() : null, z = r.Land, zs = true });
                    // a Hauler's load goes back on the ground beside it, one above another (all at one point they burst apart)
                    for (int k = 0; k < r.load.Count; k++)
                        s.crates.Add(new CrateSave { p = r.transform.position + Vector3.up * (1 + k * .9f), n = r.load[k].n });
                }
            foreach (var c in Crate.All)
                if (!c.hauled) s.crates.Add(new CrateSave { p = c.transform.position, n = c.n });
            foreach (var m in Mandrake.All)
            {
                s.mandrakeAt.Add(m.transform.position);
                s.mandrakeZone.Add(m.zone);
            }
            s.held.AddRange(Held);
            s.woke = (int[])Woke.Clone();
            string path = SavePath;
            string json = JsonUtility.ToJson(s);
            if (sync || Web)
            {
                FlushSave();
                WriteSaveFile(path, json);
            }
            else
            {
                var prev = saveTask;
                saveTask = System.Threading.Tasks.Task.Run(() =>
                {
                    if (prev != null)
                        try { prev.Wait(); } catch { }
                    WriteSaveFile(path, json);
                });
            }
            Hud.I.Saved();
        }
        public void NewGame(bool plus = false)
        {
            SaveData old = plus ? Peek() : null;
            ResetState();
            if (old != null)
            {
                NgPlus = old.ngplus + 1;
                Coins = old.coins;
                Souls = old.souls;
                TotalSold = old.total;
                foreach (var k in old.ups) Level[k.k] = k.v;
                Tools.Clear();
                Tools.AddRange(old.tools);
                foreach (var a in old.ach) Ach.Add(a);
                foreach (var f in old.flags)
                    if (f.StartsWith("ability_") || f.StartsWith("target")) Flags.Add(f);
                Step = 3;
            }
            Begin(Player.Spawn, W.Meta.spawn.yaw);
        }
        public void Continue()
        {
            var s = Peek();
            if (s == null)
            {
                NewGame();
                return;
            }
            ResetState();
            Coins = s.coins;
            Souls = s.souls;
            Propellers = s.props;
            Step = s.step;
            NgPlus = s.ngplus;
            PlayTime = s.time;
            TotalSold = s.total;
            Finished = s.finished;
            foreach (var k in s.ups) Level[k.k] = k.v;
            foreach (var f in s.flags) Flags.Add(f);
            foreach (var a in s.ach) Ach.Add(a);
            Tools.Clear();
            Tools.AddRange(s.tools);
            s.sold.CopyTo(Beets.Sold, 0);
            s.bag.CopyTo(Bag, 0);
            BagCount = Bag.Sum();
            Beets.Unpack(s.beets);
            for (int i = 0; i < done.Length; i++) done[i] = Beets.Sold[i] >= W.Meta.fields[i].count;
            fieldBonus.Clear();
            foreach (var c in s.crates) Crate.Spawn(c.p, c.n);
            bool lands = s.version >= 4 && s.held != null && s.woke != null;
            if (lands)
            {
                Held.AddRange(s.held);
                Array.Copy(s.woke, Woke, Math.Min(s.woke.Length, Woke.Length));
            }
            else
            {
                // version 3: one Mandrake woke per big field once it fell below 55% planted, and they had no land.
                // Count those as woken (no second helping) and let the ones in hand wake any sleeping stone.
                for (int i = 0; i < s.mandrakes; i++) Held.Add(-1);
                for (int i = 0; i < done.Length; i++)
                {
                    var m = W.Meta.fields[i];
                    if (Mandrake.Wakes(m.zone) && m.count >= 2000 && Beets.Planted[i] < m.count * .55f)
                        Woke[m.zone] = Math.Min(Woke[m.zone] + 1, Mandrake.Holds(m.zone));
                }
            }
            for (int i = 0; i < s.mandrakeAt.Count; i++)
            {
                Vector3 p = s.mandrakeAt[i];
                int z = lands && s.mandrakeZone != null && i < s.mandrakeZone.Count ? s.mandrakeZone[i] : W.ZoneAt(p.x, p.z);
                if (!lands && !Mandrake.Wakes(z)) z = -1; // an old one loose in town: any sleeping stone will take it
                Mandrake.Spawn(p, z);
            }
            Begin(s.pos, s.yaw);
            foreach (var r in s.robots)
            {
                var b = Robot.All.Find(x => x.uid == r.home);
                if (b) b.Restore(r);
            }
        }
        void ResetState()
        {
            Coins = 0;
            Souls = Propellers = Step = NgPlus = 0;
            Held.Clear();
            Array.Clear(Woke, 0, Woke.Length);
            TotalSold = 0;
            PlayTime = 0;
            Finished = false;
            Level.Clear();
            Flags.Clear();
            Ach.Clear();
            Buffs.Clear();
            Tools.Clear();
            Tools.Add("Hand");
            Array.Clear(Bag, 0, Bag.Length);
            BagCount = 0;
            Array.Clear(done, 0, done.Length);
            fieldBonus.Clear();
            foreach (var c in Crate.All.ToArray()) c.Kill();
            foreach (var m in Mandrake.All.ToArray()) Destroy(m.gameObject);
            Cine.Abort();
            Beets.ReplantAll();
            Zone = Field = -1;
        }
        void Begin(Vector3 p, float yaw)
        {
            InMenu = false;
            Paused = false;
            foreach (var i in FindObjectsByType<Interactable>(FindObjectsInactive.Include, FindObjectsSortMode.None)) i.Refresh();
            Player.Place(p, yaw);
            Player.Equip(0);
            Hud.I.Objective();
            Dirty();
        }
    }
}
