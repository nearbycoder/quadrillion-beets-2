using System;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Beets
{
    /// <summary>
    /// Runs the parts of the pickups that are not one object: juice box effects, golden beets hidden among the
    /// ordinary ones, lightning beets from storms, and noticing each tug of a tool. Made automatically when the
    /// farm scene loads.
    /// </summary>
    [DefaultExecutionOrder(100)] // after the tool belt, so a tug shows up the frame it happens
    public class Pickups : MonoBehaviour
    {
        public static Pickups I;
        static Game G => Game.I;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (!I && FindFirstObjectByType<Game>()) new GameObject("Pickups").AddComponent<Pickups>();
        }
        void Awake()
        {
            I = this;
            ToolBelt.Dug += Buried.DigAt; // pitchfork stabs, scythe sweeps and the mole's tunnels
        }
        void OnDestroy() => ToolBelt.Dug -= Buried.DigAt;

        // ---- juice boxes ---------------------------------------------------------------------------
        static readonly Dictionary<string, (string name, string text, float sec, string icon, Color c)> buffs =
            new Dictionary<string, (string, string, float, string, Color)> {
                { "giant", ("Giant", "grow three times as big", 30, "jump", new Color(1, .55f, .25f)) },
                { "doublebag", ("Double Bag", "carry twice as many beets", 90, "capacity", new Color(.5f, .95f, .4f)) },
                { "zaphands", ("Zap Hands", "every tug zaps the beets around it", 45, "power", new Color(.45f, .8f, 1)) },
                { "overclock", ("Overclock", "every robot works twice as fast", 60, "robots", new Color(1, .35f, .6f)) },
                { "coinrain", ("Coin Rain", "every beet you sell rains coins", 60, "coin", new Color(1, .82f, .2f)) },
                // fountain and snack buffs, so the HUD can name them too
                { "speed", ("Swift", "run faster", 0, "sprint", new Color(.45f, .95f, 1)) },
                { "harvest", ("Wild", "harvest faster", 0, "speed", new Color(.6f, 1, .4f)) },
                { "income", ("Golden", "beets sell for more", 0, "price", new Color(1, .8f, .3f)) },
                { "power", ("Strong", "pull harder", 0, "power", new Color(1, .45f, .35f)) },
                { "luck", ("Lucky", "coins hide in the beets", 0, "luck", new Color(.5f, 1, .6f)) },
            };
        public static readonly string[] JuiceBuffs = { "giant", "doublebag", "zaphands", "overclock", "coinrain" };
        public static string BuffName(string b) => buffs.TryGetValue(b, out var v) ? v.name : b;
        public static string BuffText(string b) => buffs.TryGetValue(b, out var v) ? v.text : "";
        public static string BuffIcon(string b) => buffs.TryGetValue(b, out var v) ? v.icon : "star";
        public static Color BuffColor(string b) => buffs.TryGetValue(b, out var v) ? v.c : Color.white;
        public static bool On(string b) => G && G.Buffs.ContainsKey(b);
        /// <summary>Robots multiply their speed by this.</summary>
        public static float Overclock => On("overclock") ? 2 : 1;
        /// <summary>The bag multiplies its size by this.</summary>
        public static int BagBoost => On("doublebag") ? 2 : 1;
        /// <summary>How big the player is: 1, or up to 3 while giant. Reach and pickup range scale with it.</summary>
        public static float Size { get; private set; } = 1;

        public static void Drink(string buff, Vector3 at)
        {
            if (!buffs.TryGetValue(buff, out var b)) return;
            G.Buffs[buff] = b.sec;
            Sfx.Play("juicebox");
            Sfx.Play("drink", .6f);
            Fx.Sparkle(at, b.c, 30, 2);
            Fx.Splash(at + Vector3.up * .5f, b.c);
            Hud.I.Big(b.name + "!", Cap(b.text) + $" for {b.sec:0} seconds", "c_juice_" + buff);
            G.Flags.Add("drank_" + buff);
            Collect.Bump("juiced");
            Collect.Achieve("juicebox");
            if (Array.TrueForAll(JuiceBuffs, j => G.Flags.Contains("drank_" + j))) Collect.Achieve("juiceall");
            if (buff == "giant") Collect.Achieve("giantjuice");
            Story.Event("juicebox");
            G.Dirty();
        }
        static string Cap(string s) => s.Length > 0 ? char.ToUpper(s[0]) + s.Substring(1) : s;

        /// <summary>Lightning-beet pickups refill the Zap Hoe and the Thunder Rod; the tools listen here.</summary>
        public static event Action Recharge;
        public static void FireRecharge() => Recharge?.Invoke();

        // ---- storms ----------------------------------------------------------------------------------
        /// <summary>A lightning strike leaves a crackling beet behind. The weather calls this where lightning lands.</summary>
        public static void SpawnSpark(Vector3 p)
        {
            if (!G || !I) return;
            p.y = Mathf.Max(G.W.Height(p.x, p.z), p.y < -15 ? p.y : 0);
            var g = new GameObject("Spark");
            g.transform.position = p;
            var m = new GameObject("Beet");
            m.transform.SetParent(g.transform, false);
            m.transform.localScale = Vector3.one * 1.6f;
            m.AddComponent<MeshFilter>().sharedMesh = G.Beets.lod1;
            m.AddComponent<MeshRenderer>().sharedMaterial = I.Mat(new Color(.55f, .8f, 1), .9f);
            var halo = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            Destroy(halo.GetComponent<Collider>());
            halo.transform.SetParent(g.transform, false);
            halo.transform.localPosition = Vector3.up * .2f;
            halo.transform.localScale = Vector3.one * .9f;
            var hr = halo.GetComponent<Renderer>();
            hr.sharedMaterial = Refs.Mat("FX_Flash");
            hr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var mp = new MaterialPropertyBlock();
            mp.SetColor("_Tint", new Color(.45f, .75f, 1, .22f));
            hr.SetPropertyBlock(mp);
            var c = g.AddComponent<SphereCollider>();
            c.isTrigger = true;
            c.radius = .6f;
            c.center = Vector3.up * .3f;
            g.AddComponent<Spark>().uid = "spark";
            Fx.Sparkle(p + Vector3.up * .5f, new Color(.6f, .9f, 1), 30, 3);
        }

        // ---- materials ----------------------------------------------------------------------------------
        readonly Dictionary<Color, Material> mats = new Dictionary<Color, Material>();
        /// <summary>A shiny prop material in one colour, made once.</summary>
        public Material Mat(Color c, float emit = .25f)
        {
            if (mats.TryGetValue(c, out var m)) return m;
            var sh = Shader.Find("Beets/Prop");
            m = sh ? new Material(sh) : new Material(Refs.Mat("FX_Flash"));
            m.enableInstancing = true;
            m.SetColor("_Tint", c);
            m.SetFloat("_Spec", .85f);
            m.SetFloat("_Metal", .7f);
            m.SetFloat("_Emit", emit);
            m.SetFloat("_DetailAmt", .1f);
            m.SetColor("_Flash", new Color(c.r, c.g, c.b, .35f));
            return mats[c] = m;
        }
        Mesh gold;
        /// <summary>The beet's root alone, painted gold. Drawn over a planted golden beet so its leaves still sway.</summary>
        public Mesh GoldMesh
        {
            get
            {
                if (gold) return gold;
                var src = G.Beets.lod0;
                if (!src.isReadable) return gold = src;
                var v = src.vertices;
                var col = src.colors;
                var tri = src.triangles;
                bool Leaf(int i) => col.Length > i && col[i].g > col[i].r * 1.05f;
                var keep = new List<int>(tri.Length);
                for (int t = 0; t < tri.Length; t += 3)
                    if (!Leaf(tri[t]) && !Leaf(tri[t + 1]) && !Leaf(tri[t + 2]))
                        keep.AddRange(new[] { tri[t], tri[t + 1], tri[t + 2] });
                var gc = new Color[v.Length];
                for (int i = 0; i < v.Length; i++)
                {
                    float l = col.Length > i ? .55f + .45f * col[i].grayscale : 1, ao = col.Length > i ? col[i].a : 1;
                    gc[i] = new Color(1 * l, .78f * l, .22f * l, ao);
                }
                gold = new Mesh { name = "GoldenBeet", vertices = v, normals = src.normals, colors = gc, uv = src.uv };
                gold.SetTriangles(keep.Count > 0 ? keep : new List<int>(tri), 0);
                gold.RecalculateBounds();
                return gold;
            }
        }

        // ---- golden beets ---------------------------------------------------------------------------------
        /// <summary>About one beet in 4,000 is golden. A new handful is picked every sunrise and when a farm loads.</summary>
        public static readonly List<int> Golden = new List<int>();
        readonly List<bool> planted = new List<bool>();
        int pickedDay = -99;
        bool wasMenu = true;
        readonly List<Matrix4x4> draw = new List<Matrix4x4>(128);
        float sparkleT;
        void PickGolden()
        {
            var B = G.Beets;
            Golden.Clear();
            planted.Clear();
            pickedDay = Clock.Sunrise;
            int want = Mathf.Max(1, B.N / 4000);
            var rng = new System.Random(Game.Slot * 7919 + pickedDay * 104729 + G.NgPlus);
            for (int tries = 0; Golden.Count < want && tries < want * 40; tries++)
            {
                int i = rng.Next(B.N);
                if (B.State[i] != BeetState.Planted || Golden.Contains(i) || B.Pos[i].y < -15 && rng.Next(3) > 0) continue;
                Golden.Add(i);
                planted.Add(true);
            }
        }
        public static bool IsGolden(int beet) => Golden.Contains(beet);
        public static bool GoldenNear(Vector3 p, float r)
        {
            foreach (int i in Golden)
                if (G.Beets.State[i] == BeetState.Planted && (G.Beets.Pos[i] - p).sqrMagnitude < r * r) return true;
            return false;
        }
        void GoldenBeets()
        {
            var B = G.Beets;
            Vector3 me = G.Player.transform.position;
            draw.Clear();
            bool sparkle = (sparkleT -= Time.deltaTime) < 0;
            if (sparkle) sparkleT = .22f;
            for (int k = 0; k < Golden.Count; k++)
            {
                int i = Golden[k];
                var s = B.State[i];
                bool now = s == BeetState.Planted;
                if (planted[k] && !now && s != BeetState.Gone) Pulled(i);
                planted[k] = now;
                if (s == BeetState.Gone || !B.Shown(i)) continue;
                Vector3 p = B.Pos[i];
                float d = (p - me).sqrMagnitude;
                if (d > 6400) continue;
                draw.Add(Matrix4x4.TRS(p, B.Rot[i], Vector3.one * B.Scale[i] * 1.06f));
                if (sparkle && d < 1600) Fx.Sparkle(p + Vector3.up * (.35f + Random.value * .4f), new Color(1, .85f, .3f), 2, .7f);
            }
            if (draw.Count > 0)
                Graphics.RenderMeshInstanced(new RenderParams(Mat(new Color(1, .92f, .6f), .35f)) {
                    worldBounds = new Bounds(me, Vector3.one * 200), shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On,
                }, GoldMesh, 0, draw);
        }
        /// <summary>A golden beet pays a hundred beets' worth the moment it leaves the ground.</summary>
        void Pulled(int i)
        {
            Vector3 p = G.Beets.Pos[i];
            double c = Math.Max(25, G.Price * 100);
            G.Earn(c);
            int n = Collect.Bump("golden");
            bool big = GoldenMilestone(n);
            Sfx.Play("golden", big ? 1 : .6f);
            if (big) Sfx.Play("chest", .6f); // lane P3: the fanfare for the banner ones; the rest a coin's ring
            Fx.Coins(p, 30);
            Fx.Sparkle(p + Vector3.up * .4f, new Color(1, .85f, .3f), 40, 2.4f);
            // Lane P3: one in 4,000 is right for a field by hand, but a late farm (vacuum, launcher, a dozen robots) pulls a
            // golden beet every half minute, and the centre banner fired six times in 150 s. The banner is for the first
            // one and the milestones; the rest are a toast, with the same sound and coins.
            if (big) Hud.I.Big(n == 1 ? "Golden beet!" : $"Golden beet #{n}!", $"+{Hud.Money(c)} coins", "c_goldenbeet");
            else Hud.I.Toast($"Golden beet!  +{Hud.Money(c)} coins");
            if ((p - G.Player.transform.position).sqrMagnitude < 900) G.Player.Shake(.12f); // not for a robot's, across the land
            Story.Event("golden");
            Collect.Achieve("golden");
            if (n >= 10) Collect.Achieve("golden10");
        }

        public static bool GoldenMilestone(int n) => n == 1 || n == 10 || n == 25 || n == 50 || n == 100 || n == 250 || n == 500 || n % 1000 == 0;

        // ---- every tug ---------------------------------------------------------------------------------
        public static event Action<string, Vector3> Tug;
        float lastCool, coinT;
        long lastSold = -1;
        readonly List<int> tmp = new List<int>();
        static readonly string[] diggers = { "Pitchfork", "Scythe", "MoleBot", "Mole" };
        public static bool Digs(string tool) => Array.IndexOf(diggers, tool) >= 0;
        void Tugs()
        {
            var belt = G.Player.belt;
            float c = belt.Cooldown01;
            bool tug = c > lastCool + .3f && In.Fire;
            lastCool = c;
            if (!tug) return;
            string tool = belt.Tool;
            Vector3 a = G.Player.GroundAim(tool == "Hand" ? 3.6f : 2.6f);
            Tug?.Invoke(tool, a);
            if (Digs(tool)) Buried.DigAt(a, 2.2f * Size);
            if (tool == "Hand" && On("zaphands"))
            {
                int n = G.Beets.Explode(a, 1.9f * Size, G.Stat("hpower") * G.Bonus("power") * 1.6f, .45f);
                Sfx.Play("zap", .55f, a);
                Fx.Sparkle(a + Vector3.up * .3f, new Color(.5f, .85f, 1), 10 + n, 1.8f);
                Fx.Swirl(a + Vector3.up * .2f, new Color(.6f, .9f, 1));
            }
            if (On("luck") && Random.value < .22f)
            {
                G.Earn(Math.Max(1, G.Price * 4));
                Fx.Coins(a, 5);
                Sfx.Play("coin", .6f);
            }
        }
        /// <summary>Coin Rain: every beet sold anywhere while it lasts pays again and rains coins round the player.</summary>
        void CoinRain()
        {
            long s = G.TotalSold;
            if (lastSold < 0 || s < lastSold) lastSold = s;
            long d = s - lastSold;
            lastSold = s;
            if (!On("coinrain")) return;
            if (d > 0) G.Earn(d * G.Price);
            if ((coinT -= Time.deltaTime) > 0 || d == 0 && coinT > -.4f) return;
            coinT = .12f;
            var me = G.Player.transform.position;
            Fx.Coins(me + new Vector3(Random.Range(-4f, 4f), 3.5f * Size, Random.Range(-4f, 4f)), d > 0 ? 6 : 1);
        }

        // ---- giant ----------------------------------------------------------------------------------------
        void Giant()
        {
            var p = G.Player;
            float want = On("giant") ? p.transform.position.y < -15 ? 2 : 3 : 1;
            if (p.Ride != null) want = 1;
            if (Mathf.Approximately(Size, want)) return;
            float was = Size;
            Size = Mathf.MoveTowards(Size, want, Time.deltaTime * (want > Size ? 2.6f : 3.2f));
            p.transform.localScale = Vector3.one * Size;
            if (want > was && was <= 1.01f)
            {
                Sfx.Play("whoosh");
                Fx.Dust(p.transform.position, 12, 1.2f);
            }
            if (want < was && Size <= 1.01f) Sfx.Play("powerup_end");
            if (want > was) p.Shake(.05f);
        }

        void Update()
        {
            if (!G || !G.Player) return;
            if (Menus.I && Menus.I.PostcardOpen && In.UseDown) Menus.I.CloseScrap();
            if (G.InMenu)
            {
                wasMenu = true;
                if (Size != 1)
                {
                    Size = 1;
                    G.Player.transform.localScale = Vector3.one;
                }
                return;
            }
            if (wasMenu || Clock.Sunrise != pickedDay)
            {
                if (wasMenu) lastSold = -1;
                wasMenu = false;
                PickGolden();
            }
            Clock.Tick();
            Giant();
            if (G.Paused) return;
            Tugs();
            CoinRain();
        }
        void LateUpdate()
        {
            if (G && !G.InMenu && G.Player) GoldenBeets();
        }
    }
}
