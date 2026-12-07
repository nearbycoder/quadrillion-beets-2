using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A raised bed in the Allotments. Plant a golden seed and by the next sunrise a golden beet stands in it,
    /// ready to harvest for a big payout. It grows back for every sunrise after that.
    /// </summary>
    public class SeedBed : Interactable
    {
        public int id;
        Transform beet;
        float pop, sparkT;
        string planted, picked; // lane X: made once (these are read several times a frame)
        string Planted => planted ??= "planted_" + id; // holds the sunrise it was planted on
        string Picked => picked ??= "bedpick" + id;    // holds the sunrise of the last harvest
        public bool IsPlanted => Collect.Num(Planted, -1) >= 0;
        /// <summary>Ripe from the first sunrise after planting, once per sunrise.</summary>
        public bool Ripe => IsPlanted && Clock.Sunrise > Collect.Num(Planted) && Collect.Num(Picked, -1) < Clock.Sunrise;
        /// <summary>0 when planted or just harvested, 1 at the next sunrise.</summary>
        float Growth => !IsPlanted ? 0 : Ripe ? 1 : Clock.DayPart;
        public static double Payout => System.Math.Max(150, Game.I.Price * 400);
        public override float Range => 3.4f;
        public override string Prompt
        {
            get
            {
                if (!IsPlanted)
                    return Collect.SeedsHeld > 0 ? $"[E] Plant a golden seed  ({Collect.SeedsHeld} in your pocket)"
                                                 : "A seed bed. Golden seeds grow here";
                if (Ripe) return $"[E] Harvest the golden beet  (+{Hud.Money(Payout)})";
                float h = (1 - Clock.DayPart) * 24;
                return $"Golden beet growing  -  ripe at sunrise, in {Mathf.CeilToInt(h)} h";
            }
        }
        void Awake()
        {
            beet = new GameObject("Golden").transform;
            beet.SetParent(transform, false);
            beet.localPosition = Vector3.up * .28f;
            beet.gameObject.AddComponent<MeshFilter>();
            beet.gameObject.AddComponent<MeshRenderer>();
        }
        void Start()
        {
            if (!Pickups.I) return;
            beet.GetComponent<MeshFilter>().sharedMesh = Game.I.Beets.lod0;
            beet.GetComponent<MeshRenderer>().sharedMaterial = Pickups.I.Mat(new Color(1, .82f, .3f), .3f);
            Pose();
        }
        public override void Refresh() => Pose();
        public override void Use()
        {
            if (!IsPlanted)
            {
                if (Collect.SeedsHeld <= 0)
                {
                    Sfx.Play("deny", .5f);
                    Hud.I.Toast("Find golden seeds around the island to plant here");
                    return;
                }
                // the bed counts as harvested today so the first beet is ready at the next sunrise
                Collect.SetNum(Planted, Clock.Sunrise);
                Collect.SetNum(Picked, Clock.Sunrise);
                Sfx.Play("plant");
                Fx.Dirt(transform.position + Vector3.up * .3f, 18);
                Fx.Sparkle(transform.position + Vector3.up * .4f, new Color(1, .85f, .3f), 16);
                int n = Collect.BedsPlanted;
                Hud.I.Big("Golden seed planted", $"{n} of {Collect.SeedCount} beds  -  it will be ripe at sunrise", "c_seedbed");
                Collect.Achieve("plant");
                if (n >= Collect.SeedCount) Collect.Achieve("seeds");
                pop = 1;
                G.Dirty();
                return;
            }
            if (!Ripe)
            {
                Sfx.Play("deny", .4f);
                return;
            }
            Collect.SetNum(Picked, Clock.Sunrise);
            double c = Payout;
            G.Earn(c);
            Collect.Bump("bedharvest");
            Sfx.Play("golden");
            Sfx.Play("pop", .9f);
            Fx.Dirt(beet.position, 16);
            Fx.Coins(beet.position + Vector3.up * .4f, 30);
            Fx.Sparkle(beet.position + Vector3.up * .5f, new Color(1, .85f, .3f), 30, 2);
            Hud.I.Toast($"Golden beet harvested  +{Hud.Money(c)}");
            Collect.Achieve("harvestgold");
            pop = 1;
            G.Dirty();
        }
        void Pose()
        {
            float g = Growth;
            beet.gameObject.SetActive(IsPlanted);
            float s = Mathf.Lerp(.25f, 1.9f, Mathf.SmoothStep(0, 1, g)) * (1 + pop * .25f * Mathf.Sin(pop * 14));
            beet.localScale = Vector3.one * s;
            beet.localPosition = Vector3.up * Mathf.Lerp(.1f, .3f, g);
        }
        void Update()
        {
            if (G == null || G.InMenu) return;
            if ((G.Player.transform.position - transform.position).sqrMagnitude > 2500) return;
            pop = Mathf.MoveTowards(pop, 0, Time.deltaTime * 1.5f);
            Pose();
            if (Ripe && (sparkT -= Time.deltaTime) < 0)
            {
                sparkT = .3f;
                Fx.Sparkle(beet.position + Vector3.up * (.3f + Random.value * .5f), new Color(1, .85f, .3f), 2, .6f);
            }
        }
    }
}
