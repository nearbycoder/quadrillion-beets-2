using UnityEngine;

namespace Beets
{
    /// <summary>What a lightning strike leaves behind: a crackling beet that refills the zap tools and pays out.</summary>
    public class Spark : Pickup
    {
        float life = 45;
        bool got;
        public static int Live;
        void OnEnable() => Live++;
        void OnDisable() => Live--;
        protected override string Set => "spark";
        protected override string Title => "the lightning beet";
        public override bool Taken => got;
        protected override void Awake()
        {
            base.Awake();
            spin = 200;
            bob = .12f;
            lift = .45f;
            glint = new Color(.55f, .85f, 1);
        }
        public override void Refresh() {}
        protected override float Reach => 1.6f;
        protected override void Update()
        {
            if (G == null || G.InMenu) return;
            if (!got && (life -= Time.deltaTime) < 0)
            {
                Fx.Sparkle(transform.position, glint, 10);
                Destroy(gameObject);
                return;
            }
            if (!got && Random.value < Time.deltaTime * 6) Fx.Sparkle(transform.position + Random.insideUnitSphere * .25f, glint, 1, 1.5f);
            base.Update();
        }
        protected override void Got()
        {
            got = true;
            double c = System.Math.Max(10, G.Price * 40);
            G.Earn(c);
            Sfx.Play("zap");
            Sfx.Play("coin", .7f);
            Fx.Coins(transform.position, 14);
            Fx.Sparkle(transform.position, glint, 26, 2.2f);
            Hud.I.Toast("Lightning beet!  Zap tools recharged");
            G.Player.belt.Fill();
            Pickups.FireRecharge();
            Collect.Achieve("spark");
        }
        protected override void AfterFly() => Destroy(gameObject);
    }
}
