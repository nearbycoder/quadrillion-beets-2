using System.Collections.Generic;
using System.Linq;

namespace Beets
{
    public class Upgrade
    {
        public string id, group, name, desc, icon, unit;
        public float[] v, cost;
        public int Max => cost.Length;
    }
    public class Group
    {
        public string id, tab, name, icon, ability, abilityDesc;
        /// <summary>Where a tool you don't own yet comes from, for the upgrade book.</summary>
        public string where;
        public int souls;
        public List<Upgrade> ups = new List<Upgrade>();
    }

    public static class Upgrades
    {
        public static readonly List<Group> Groups = new List<Group>();
        public static readonly Dictionary<string, Upgrade> ById = new Dictionary<string, Upgrade>();
        public static readonly Dictionary<string, Group> GroupById = new Dictionary<string, Group>();
        static Group cur;

        static void G(string id, string tab, string name, string icon, string ability = null, string ad = null, int souls = 0)
        {
            cur = new Group { id = id, tab = tab, name = name, icon = icon, ability = ability, abilityDesc = ad, souls = souls };
            Groups.Add(cur);
            GroupById[id] = cur;
        }
        static void U(string id, string name, string icon, string desc, string unit, float[] v, float[] c)
        {
            var u = new Upgrade { id = id, group = cur.id, name = name, desc = desc, icon = icon, unit = unit, v = v, cost = c };
            cur.ups.Add(u);
            ById[id] = u;
        }
        static float[] A(params float[] f) => f;
        static void Where(string w) => cur.where = w;

        static Upgrades()
        {
            // ---- player ----------------------------------------------------------------
            G("Hand", "Player", "Bare Hands", "t_Hand", "Ground Pound",
              "Your hands hit so hard that nearby beets jump out of the soil", 1);
            U("hold", "Hold to Pull", "hold", "Keep the button held to keep pulling", "", A(0, 1), A(1));
            U("hpower", "Grip", "power", "Pull beets out with fewer tugs", "Pull power", A(20, 30, 42, 56, 75, 100, 140, 200),
              A(1.5f, 3, 7, 18, 45, 110, 260));
            U("hspeed", "Quick Hands", "speed", "Tug more often", "Tugs per second",
              A(2.4f, 2.8f, 3.3f, 3.9f, 4.6f, 5.5f, 6.5f, 8), A(2, 4, 9, 22, 50, 120, 280));
            U("hmulti", "Armful", "multi", "Grab several beets at once", "Beets at once", A(1, 2, 3, 5), A(10, 60, 260));
            U("luck", "Lucky Roots", "luck", "Sometimes there is a coin stuck to the beet", "Coin chance %", A(0, 2, 4, 7, 10),
              A(8, 35, 120, 320));
            G("Body", "Player", "Farmer", "person", "Auto-Boxing", "A full bag packs itself into a crate and drops it behind you",
              2);
            U("bag", "Bigger Bag", "capacity", "Carry more beets", "Capacity", A(5, 15, 50, 100, 200, 350, 500, 750, 1000),
              A(1, 4, 14, 40, 100, 220, 450, 900));
            U("sprint", "Sprint", "sprint", "Hold Shift to run", "Run speed %", A(100, 130, 145, 160, 180), A(5, 25, 90, 240));
            U("jump", "Spring Boots", "jump", "Jump higher", "Jump height m", A(1.1f, 1.5f, 2f, 2.6f, 3.3f, 4.2f),
              A(12, 40, 110, 260, 520));
            U("vision", "Beet Vision", "vision", "Press V to make every beet glow", "Seconds", A(0, 6, 10, 16), A(6, 30, 90));
            G("Sell", "Player", "Beet Chutes", "chute");
            U("price", "Better Prices", "price", "Every beet sells for more", "Coins per beet",
              A(.25f, .40f, .60f, .85f, 1.15f, 1.5f), A(45, 180, 600, 1700, 3800));
            U("suction", "Suction", "radius", "Chutes swallow loose beets around them", "Radius m", A(0, 1.8f, 2.6f, 3.6f, 5),
              A(40, 140, 380, 900));
            G("Fount", "Player", "Fountains", "fountain");
            U("fdur", "Long Drink", "duration", "Fountain buffs last longer", "Seconds", A(60, 90, 130, 180, 240),
              A(20, 60, 160, 380));
            U("frefill", "Fresh Spring", "refill", "Fountains refill faster", "Refill seconds", A(240, 180, 130, 90, 60),
              A(20, 60, 160, 380));
            // ---- tools ------------------------------------------------------------------
            G("Pitchfork", "Tools", "Pitchfork", "t_Pitchfork", "Faultline",
              "Every stab sends a crack racing forward through the rows", 1);
            Where("Sold in the Shed");
            U("pfpower", "Digging Power", "power", "Dig up beets with fewer stabs", "Dig power",
              A(80, 100, 125, 155, 190, 235, 290, 360, 450), A(6, 14, 32, 70, 150, 300, 560, 950));
            U("pfspeed", "Stab Speed", "speed", "Dig more often", "Stabs per second", A(1.5f, 1.7f, 1.95f, 2.2f, 2.6f, 3f, 3.6f),
              A(8, 20, 50, 120, 280, 600));
            U("pfwidth", "Wide Tines", "width", "Dig a wider patch", "Width m", A(1.3f, 1.6f, 1.9f, 2.25f, 2.65f, 3.2f),
              A(10, 30, 80, 200, 480));
            U("pflen", "Long Reach", "length", "Dig a longer patch", "Length m", A(1.3f, 1.6f, 1.95f, 2.3f, 2.75f, 3.4f),
              A(10, 30, 80, 200, 480));
            G("Rake", "Tools", "Rake", "t_Rake", "Magnet Tines", "Raked beets jump straight into your bag", 1);
            Where("Sold in the Shed");
            U("rkspeed", "Rake Speed", "speed", "Rake more often", "Rakes per second", A(1.2f, 1.5f, 1.9f, 2.4f, 3f),
              A(12, 35, 90, 220));
            U("rkwidth", "Wide Rake", "width", "Rake a wider patch", "Width m", A(1.8f, 2.3f, 2.9f, 3.6f, 4.5f),
              A(12, 35, 90, 220));
            U("rklen", "Long Rake", "length", "Rake from farther away", "Reach m", A(2.6f, 3.3f, 4.1f, 5f, 6.2f),
              A(12, 35, 90, 220));
            U("rkpull", "Hard Rake", "gather", "Drag beets closer together", "Strength", A(3.6f, 4.6f, 5.8f, 7.2f),
              A(25, 80, 200));
            G("Vacuum", "Tools", "Beet Vacuum", "t_Vacuum", "Turbo Motor", "The vacuum rips beets straight out of the ground", 3);
            Where("Sold in the Shed");
            U("vcount", "Throughput", "capacity", "Swallow more beets", "Beets per second", A(14, 22, 32, 46, 64, 90, 125, 170),
              A(30, 75, 160, 320, 600, 1000, 1600));
            U("vrad", "Wide Nozzle", "radius", "Suck from a wider area", "Radius m", A(.9f, 1.2f, 1.5f, 1.9f, 2.4f, 3f),
              A(30, 80, 190, 420, 850));
            U("vrange", "Long Hose", "distance", "Suck from farther away", "Range m", A(2.6f, 3.2f, 3.9f, 4.7f, 5.8f, 7f),
              A(30, 80, 190, 420, 850));
            G("Launcher", "Tools", "Beet Launcher", "t_Launcher", "Cluster Beets", "Every shot bursts into five more", 2);
            Where("Sold in the Shed");
            U("lrad", "Bigger Boom", "radius", "Blast a larger area", "Blast radius m", A(2.4f, 2.9f, 3.5f, 4.2f, 5f),
              A(120, 300, 700, 1500));
            U("lrate", "Quick Drum", "speed", "Fire more often", "Shots per second", A(.8f, 1.1f, 1.5f, 2.1f), A(120, 350, 900));
            U("lpower", "Hotter Beets", "power", "Loosen tougher beets", "Blast power", A(180, 260, 380, 600), A(100, 280, 700));
            U("ldist", "Long Barrel", "toss", "Fire farther", "Velocity m/s", A(17, 22, 28, 36), A(60, 160, 380));
            G("Boomerang", "Tools", "Boomerang", "t_Boomerang", "Triplets", "Throw three at once", 2);
            Where("Buried under something enormous");
            U("bwidth", "Wide Arc", "width", "Cut a wider path", "Width m", A(1.4f, 1.9f, 2.5f, 3.2f), A(250, 600, 1300));
            U("brange", "Strong Throw", "distance", "Fly farther", "Range m", A(14, 19, 25, 32), A(200, 480, 1000));
            U("bspeed", "Quick Catch", "speed", "Throw again sooner", "Cooldown s", A(1.2f, .9f, .6f, .35f), A(200, 480, 1000));
            G("Airstrike", "Tools", "Airstrike", "t_Radio", "Cleanup Crew",
              "Drones follow the plane and collect every loose beet", 3);
            Where("Hidden somewhere high up");
            U("acool", "Hotline", "speed", "Call the plane more often", "Cooldown s", A(45, 34, 25, 17, 10),
              A(300, 700, 1500, 3000));
            U("abombs", "Payload", "multi", "Drop more bombs", "Bombs", A(6, 9, 13, 18), A(400, 1000, 2200));
            U("arad", "Heavy Bombs", "radius", "Bigger craters", "Blast radius m", A(4, 4.8f, 5.8f, 7), A(400, 1000, 2200));
            G("Beacon", "Tools", "Robo-Beacon", "t_Beacon", "Overclock", "Robots near the beacon work at double speed", 1);
            Where("Sold in the Shed");
            U("bnum", "Signal", "robots", "Call more robots", "Robots called", A(2, 4, 7, 12, 20), A(60, 180, 450, 1000));
            U("bboost", "Good Vibes", "bolt", "Robots near the beacon work faster", "Speed bonus %", A(20, 35, 55, 80),
              A(90, 260, 650));
            // ---- the sequel's twelve. Prices follow when each one turns up: the world has three times the beets,
            // so a tool found late (Lasso, Thunder Rod) costs what the late areas pay.
            G("ZapHoe", "Tools", "Zap Hoe", "t_ZapHoe", "Storm Chain", "Every jump of the lightning forks in two", 2);
            Where("Trix has one going spare");
            U("zjumps", "Conductor", "multi", "Lightning jumps to more beets", "Jumps", A(6, 9, 13, 18, 25), A(150, 400, 1000, 2400));
            U("zpower", "Voltage", "power", "Every jump hits harder", "Zap power", A(120, 170, 240, 340, 480), A(120, 320, 800, 2000));
            U("zrange", "Long Arc", "distance", "Lightning jumps farther", "Jump m", A(2.2f, 2.8f, 3.5f, 4.4f), A(200, 550, 1400));
            U("zcells", "Battery", "bolt", "Hold more charge; it refills by itself", "Charges", A(8, 12, 18, 26), A(180, 500, 1300));
            G("GustFan", "Tools", "Gust Fan", "t_GustFan", "Gale", "The fan sucks as well as blows: use your other button to pull beets to you", 2);
            Where("Sold in the Shed");
            U("fforce", "Blast", "power", "Blow beets harder", "Wind m/s", A(7, 9, 11.5f, 14.5f, 18), A(80, 220, 550, 1300));
            U("frange", "Long Nozzle", "distance", "Blow from farther away", "Range m", A(5, 6.5f, 8, 10), A(100, 280, 700));
            U("fwidth", "Wide Spread", "width", "Blow a wider cone", "Cone degrees", A(30, 38, 46, 56), A(100, 280, 700));
            G("Scythe", "Tools", "Scythe", "t_Scythe", "Reaper Spin", "Keep the button held to keep spinning", 2);
            Where("Sold in the Shed");
            U("syrad", "Long Blade", "radius", "Reach farther round you", "Radius m", A(2.4f, 2.9f, 3.5f, 4.2f, 5), A(200, 520, 1300, 3000));
            U("sypower", "Sharp Edge", "power", "Loosen tougher beets", "Cut power", A(140, 200, 280, 400, 560), A(180, 480, 1200, 2800));
            U("syspeed", "Quick Spin", "speed", "Spin more often", "Spins per second", A(.7f, .9f, 1.15f, 1.45f), A(260, 700, 1800));
            G("Lasso", "Tools", "Lasso", "t_Lasso", "Stampede", "The rope drags you along the row as it yanks", 3);
            Where("Dusty Rhubarb, out in Borscht Canyon");
            U("lsrange", "Long Rope", "distance", "Rope beets from farther away", "Range m", A(10, 13, 17, 22), A(1200, 3000, 7000));
            U("lsrow", "Big Loop", "length", "Rope a longer row", "Row m", A(4, 6, 8.5f, 11.5f, 15), A(1000, 2500, 6000, 13000));
            U("lspower", "Hard Yank", "power", "Yank tougher beets", "Yank power", A(200, 300, 450, 650), A(1100, 2800, 6500));
            U("lsspeed", "Quick Coil", "speed", "Throw again sooner", "Cooldown s", A(1.6f, 1.2f, .9f, .6f), A(1400, 3500, 8000));
            G("Magnet", "Tools", "Magnet", "t_Magnet", "Lodestone", "The magnet works at half strength while you hold any other tool", 2);
            Where("Professor Kohlrabi is testing one");
            U("mgrad", "Strong Field", "radius", "Pull from farther away", "Radius m", A(6, 8, 10.5f, 13.5f, 17), A(400, 1000, 2400, 5500));
            U("mgrate", "Quick Catch", "capacity", "Bag more beets", "Beets per second", A(20, 32, 48, 70, 100), A(350, 900, 2200, 5000));
            U("mgforce", "Attraction", "gather", "Beets fly to you faster", "Pull m/s", A(5, 7, 9.5f, 12.5f), A(300, 800, 2000));
            G("WaterCannon", "Tools", "Water Cannon", "t_WaterCannon", "Flood", "Leaves puddles that keep popping beets", 3);
            Where("Captain Redbeard, down at the docks");
            U("wcrange", "Pressure", "distance", "Squirt farther", "Range m", A(9, 12, 15, 19), A(600, 1500, 3600));
            U("wcpower", "Soak", "power", "Float beets out faster", "Soak per second", A(260, 380, 550, 800, 1150), A(500, 1300, 3200, 7500));
            U("wcwidth", "Wide Jet", "width", "Soak a wider line", "Width m", A(.9f, 1.2f, 1.6f, 2.1f), A(550, 1400, 3400));
            G("MoleBot", "Tools", "Mole Bot", "t_MoleBot", "Mole Family", "Three moles at once", 3);
            Where("Sold in the Shed");
            U("mllen", "Long Tunnel", "length", "Moles dig farther", "Tunnel m", A(12, 16, 21, 27, 35), A(350, 900, 2200, 5000));
            U("mlwidth", "Wide Paws", "width", "Moles dig a wider tunnel", "Width m", A(1.2f, 1.5f, 1.9f, 2.4f), A(400, 1000, 2500));
            U("mlspeed", "Turbo Drill", "speed", "Moles dig faster", "Speed m/s", A(5, 6.5f, 8.5f, 11), A(380, 950, 2400));
            U("mlpower", "Diamond Drill", "power", "Pop tougher beets", "Dig power", A(200, 300, 450, 700), A(300, 800, 2000));
            G("BoomBox", "Tools", "Boom Box", "t_BoomBox", "Encore", "A second, bigger drop", 3);
            Where("Bolt will bring it once a Thunder Stone wakes");
            U("bxrad", "Subwoofer", "radius", "A wider shockwave", "Radius m", A(7, 9, 11.5f, 14.5f, 18), A(400, 1000, 2500, 6000));
            U("bxpower", "Bass Boost", "power", "Shake tougher beets loose", "Bass power", A(160, 230, 330, 470, 650), A(380, 950, 2400, 5500));
            U("bxcool", "Quick Remix", "speed", "Drop the bass more often", "Cooldown s", A(12, 9, 6.5f, 4.5f), A(500, 1300, 3200));
            G("TornadoJar", "Tools", "Tornado Jar", "t_TornadoJar", "Twister Twins", "Two tornadoes from every jar", 3);
            Where("Sven Swede keeps one at base camp");
            U("tnlife", "Long Wind", "duration", "Tornadoes last longer", "Seconds", A(10, 14, 19, 25), A(900, 2200, 5200));
            U("tnrad", "Big Twister", "radius", "Eat beets from wider around", "Radius m", A(2, 2.6f, 3.3f, 4.2f, 5.2f), A(800, 2000, 4800, 10000));
            U("tnpower", "Uprooter", "power", "Tornadoes tear planted beets loose too", "Uproot per second", A(0, 80, 160, 280, 450),
              A(1000, 2500, 6000, 13000));
            U("tnspeed", "Gusty", "sprint", "Tornadoes wander faster", "Speed m/s", A(2.5f, 3.5f, 4.6f), A(1200, 3000));
            G("Pogo", "Tools", "Pogo Stick", "t_Pogo", "Moon Bounce", "Keep the button held in the air to float down slowly", 2);
            Where("Somewhere very high up");
            U("pgheight", "Big Spring", "jump", "Bounce higher", "Bounce m", A(4, 5.5f, 7.5f, 10, 13), A(500, 1300, 3200, 7500));
            U("pgrad", "Crater", "radius", "Pound a wider patch", "Radius m", A(2, 2.6f, 3.3f, 4.2f), A(600, 1500, 3600));
            U("pgpower", "Heavy Landing", "power", "Pound tougher beets loose", "Pound power", A(150, 220, 320, 460, 650),
              A(450, 1100, 2700, 6200));
            G("Tractor", "Tools", "Tractor", "t_Tractor", "Combine", "The tractor bags beets as it goes", 4);
            Where("Sold in the Shed");
            U("trspeed", "Big Engine", "sprint", "Drive faster", "Top speed m/s", A(8, 9.5f, 11, 13), A(1500, 3800, 9000));
            U("trwidth", "Wide Header", "width", "Harvest a wider strip", "Width m", A(2.6f, 3.4f, 4.3f, 5.4f, 6.8f), A(1800, 4500, 10000, 22000));
            U("trpower", "Torque", "power", "Rip out tougher beets", "Harvest power", A(250, 360, 520, 750), A(1600, 4000, 9500));
            G("ThunderRod", "Tools", "Thunder Rod", "t_ThunderRod", "Supercell", "Three strikes at once", 4);
            Where("Waiting at the far end of the Storm Bridge");
            U("tdlen", "Long Bolt", "length", "Lightning carves a longer line", "Length m", A(12, 16, 21, 27, 35), A(2500, 6000, 14000, 30000));
            U("tdwidth", "Wide Strike", "width", "A wider line", "Width m", A(1.6f, 2.1f, 2.7f, 3.4f), A(2200, 5500, 13000));
            U("tdpower", "Gigawatts", "power", "Blast tougher beets", "Strike power", A(400, 600, 900, 1400), A(2000, 5000, 12000));
            U("tdcells", "Capacitor", "bolt", "Store more strikes; they recharge by themselves", "Charges", A(2, 3, 4, 6), A(3000, 7500, 16000));
            // ---- robots ------------------------------------------------------------------
            G("Plucker", "Robots", "Pluckers", "t_RobotPlucker");
            U("pmove", "Wheels", "sprint", "Pluckers drive faster", "Speed m/s", A(1.6f, 2.2f, 3f, 4f), A(60, 200, 520));
            U("prate", "Pull Speed", "speed", "Pluckers pull more often", "Pulls per second",
              A(1.2f, 1.6f, 2.1f, 2.8f, 3.6f, 4.6f), A(50, 130, 300, 650, 1300));
            U("pcount", "Grabbers", "multi", "Pluckers pull more beets at once", "Beets at once", A(2, 3, 5, 7, 10),
              A(70, 200, 520, 1200));
            U("ppower", "Servo Power", "power", "Pluckers pull harder", "Pull power", A(60, 95, 150, 240, 380),
              A(60, 170, 420, 950));
            G("Collector", "Robots", "Collectors", "t_RobotCollector");
            U("cmove", "Wheels", "sprint", "Collectors drive faster", "Speed m/s", A(1.8f, 2.5f, 3.4f, 4.5f), A(60, 200, 520));
            U("cpick", "Big Scoops", "gather", "Collectors pick up more at once", "Beets at once", A(3, 5, 8, 12, 18, 26),
              A(50, 130, 320, 700, 1400));
            U("cbox", "Bigger Boxes", "capacity", "More beets in every crate", "Beets per crate", A(50, 80, 120, 180, 260, 400),
              A(60, 150, 340, 720, 1400));
            G("Hauler", "Robots", "Haulers", "t_RobotHauler");
            U("hmove", "Wheels", "sprint", "Haulers drive faster", "Speed m/s", A(2f, 2.8f, 3.8f, 5f, 6.5f),
              A(60, 170, 420, 900));
            U("hcap", "Forklift", "capacity", "Haulers carry more crates", "Crates", A(1, 2, 3, 4), A(220, 600, 1400));
            G("Drone", "Robots", "Drones", "t_RobotDrone");
            U("dmove", "Rotors", "sprint", "Drones fly faster", "Speed m/s", A(3, 4, 5.2f, 6.6f), A(400, 1100, 2800));
            U("dpick", "Claw", "gather", "Drones pick up more at once", "Beets at once", A(4, 7, 11, 16, 24), A(350, 900, 2200, 5000));
            U("dbox", "Cargo Pod", "capacity", "More beets in every crate", "Beets per crate", A(60, 100, 160, 240, 360),
              A(400, 1000, 2400, 5200));
        }
        public static IEnumerable<Group> Tab(string t) => Groups.Where(g => g.tab == t);
    }

    public class Ach
    {
        public string id, name, desc;
        public Ach(string i, string n, string d)
        {
            id = i;
            name = n;
            desc = d;
        }
    }
    public static class Achievements
    {
        public static readonly Ach[] All = {
            new Ach("first", "Root Cause", "Pull your first beet"),
            new Ach("allotments", "Plot Twist", "Sell every beet in the Allotments"),
            new Ach("prairie", "Little Beet On The Prairie", "Sell every beet on Sugarbeet Prairie"),
            new Ach("orchard", "Apple Of My Eye", "Sell every beet in Wobbly Orchard"),
            new Ach("bog", "Bog Standard", "Sell every beet in Soggy Bottom Bog"),
            new Ach("ridge", "Gone With The Wind", "Sell every beet on Turbine Ridge"),
            new Ach("beach", "Life's A Beach", "Sell every beet on Brine Beach"),
            new Ach("peaks", "Peak Performance", "Sell every beet in Frostbeet Peaks"),
            new Ach("canyon", "Soup Of The Day", "Sell every beet in Borscht Canyon"),
            new Ach("underroot", "Rooted In Darkness", "Sell every beet in the Underroot"),
            new Ach("volt", "Shock And Awe", "Sell every beet on Volt Island"),
            new Ach("cove", "Smooth Smuggler", "Clear Smuggler's Cove"),
            new Ach("summit", "On Top Of The World", "Clear the Summit Patch"),
            new Ach("explorer", "Grand Tour", "Set foot in every area"),
            new Ach("chest", "Finders Keepers", "Open a chest"),
            new Ach("fountain", "Stay Hydrated", "Drink from a fountain"),
            new Ach("chute", "Down The Hatch", "Unlock another beet chute"),
            new Ach("robot", "Percussive Maintenance", "Fix a robot"),
            new Ach("angry", "Personal Space", "Make a robot angry"),
            new Ach("mandrake", "Screaming Salad", "Catch a Mandrake"),
            new Ach("stone", "Wakey Wakey", "Wake a Thunder Stone"),
            new Ach("portal", "Bridge Over Troubled Water", "Raise the Storm Bridge"),
            new Ach("boom", "Beet Down", "Get blown up by a boom beet"),
            new Ach("defuse", "Cool As A Cucumber", "Defuse a boom beet"),
            new Ach("rake", "Classic Slapstick", "Get hit by your own rake"),
            new Ach("elevator", "Going Down", "Ride the mine lift to the Underroot"),
            new Ach("dunk", "Nothing But Net", "Throw a crate into a chute from 12 m away"),
            new Ach("strike", "Air Mail", "Call an airstrike"),
            new Ach("giant", "The Root Of All Evil", "Pull up the giant beet"),
            new Ach("tools", "Fully Stocked", "Own all 20 tools"),
            new Ach("geyser", "Old Faithful", "Ride a Borscht Canyon geyser"),
            new Ach("maxbots", "Industrial Revolution", "Max out every robot upgrade"),
            new Ach("maxall", "Unbeetable", "Max out every player upgrade"),
            new Ach("drone", "Frequent Flyer", "Fix a Drone"),
            new Ach("robotset", "The Full Set", "Fix a Plucker, a Collector and a Hauler"),
            new Ach("targets", "Sharpshooter", "Hit every target"),
            new Ach("end", "Electric Beetaloo", "Switch the Beetaloo back on"),
            new Ach("talk", "People Person", "Talk to everyone in Beetsburg and beyond"),
            // tools
            new Ach("t_zap", "Shocking Behaviour", "Zap 25 beets with one swing of the Zap Hoe"),
            new Ach("t_fan", "Shoot The Breeze", "Blow a beet straight into a chute"),
            new Ach("t_scythe", "Grim Reaper", "Loosen 60 beets with one spin of the Scythe"),
            new Ach("t_lasso", "Yee-Haw", "Lasso a Mandrake"),
            new Ach("t_magnet", "Magnetic Personality", "Pull 300 beets with one hold of the Magnet"),
            new Ach("t_water", "Making A Splash", "Float 100 beets out with one squirt of the Water Cannon"),
            new Ach("t_mole", "Whack-A-Mole", "Let a mole pop 80 beets in one tunnel"),
            new Ach("t_bass", "Drop The Beet", "Shake 150 beets loose with one drop of the bass"),
            new Ach("t_tornado", "Twister Sister", "Let a tornado deliver 100 beets to a chute"),
            new Ach("t_pogo", "Boing", "Pound 30 beets loose with one landing"),
            new Ach("t_tractor", "Tractor Factor", "Harvest 1,000 beets from the tractor seat"),
            new Ach("t_thunder", "Ride The Lightning", "Strike 120 beets with one Thunder Rod"),
            new Ach("t_souls", "Fully Charged", "Unlock the Beet Soul ability of every new tool"),
            // ---- pickups and collectables ----
            new Ach("bobble1", "Nodding Acquaintance", "Find one of the Mayor's bobbleheads"),
            new Ach("bobble10", "Head Count", "Find ten bobbleheads"),
            new Ach("bobbles", "Bobble Bonanza", "Find all thirty bobbleheads"),
            new Ach("postcard1", "Wish You Were Here", "Pick up a postcard"),
            new Ach("postcards", "Return To Sender", "Find all 24 postcards"),
            new Ach("tape1", "Mixtape", "Find a cassette tape"),
            new Ach("tapes", "Greatest Hits", "Find all 14 tapes"),
            new Ach("jukebox", "Press Play", "Play a tape on the jukebox"),
            new Ach("plant", "Seed Money", "Plant a golden seed in the Allotments"),
            new Ach("seeds", "Golden Years", "Plant all twenty golden seeds"),
            new Ach("harvestgold", "Sunrise Payday", "Harvest a golden beet from a seed bed"),
            new Ach("golden", "Heart Of Gold", "Pull up a golden beet"),
            new Ach("golden10", "Gold Rush", "Pull up ten golden beets"),
            new Ach("voltcell1", "Positive Attitude", "Find a Volt Cell"),
            new Ach("voltcells", "Battery Included", "Find all forty Volt Cells"),
            new Ach("juicebox", "Juiced", "Grab a juice box"),
            new Ach("juiceall", "Five A Day", "Try all five juice boxes"),
            new Ach("giantjuice", "Fee Fi Fo Yum", "Grow to giant size"),
            new Ach("treasure", "X Marks The Spot", "Dig up buried treasure"),
            new Ach("treasures", "Buried Pleasure", "Dig up all twelve treasures"),
            new Ach("goats", "Kid Gloves", "Push all three goats back to Sven's pen"),
            new Ach("snack", "Robot Picnic", "Share a snack with a robot"),
            new Ach("snacks", "Moveable Feast", "Eat at 24 picnics"),
            new Ach("rail", "All Aboard", "Ride the Beet Rail"),
            new Ach("railall", "Ticket To Ride", "Open every Beet Rail station"),
            new Ach("spark", "Bottled Lightning", "Grab a lightning beet in a storm"),
            new Ach("fountains", "Tasting Notes", "Drink from all five kinds of fountain"),
        };
    }
}
