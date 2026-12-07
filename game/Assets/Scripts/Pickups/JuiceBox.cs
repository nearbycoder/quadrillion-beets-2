using UnityEngine;

namespace Beets
{
    /// <summary>A floating, glowing power-up. Grab it for a short burst; a fresh one is back every sunrise.</summary>
    public class JuiceBox : Pickup
    {
        public string buff = "giant";
        Light glow;
        Renderer[] rs;
        Collider[] cs;
        bool shown = true;
        float check;
        protected override string Set => "juice";
        protected override string Title => Pickups.BuffName(buff);
        /// <summary>Taken today: the flag holds the sunrise it was drunk on, plus one.</summary>
        public override bool Taken => Collect.Num(key ??= "juice" + uid) == Clock.Sunrise + 1;
        string key; // lane X: made once, read every frame
        public override string Prompt => Taken || flying ? null : "[E] Grab the juice box  -  " + Pickups.BuffText(buff);
        protected override void Awake()
        {
            base.Awake();
            spin = 95;
            bob = .16f;
            lift = .55f;
            glint = Pickups.BuffColor(buff);
            rs = GetComponentsInChildren<Renderer>();
            cs = GetComponentsInChildren<Collider>();
            glow = new GameObject("Glow").AddComponent<Light>();
            glow.transform.SetParent(transform, false);
            glow.transform.localPosition = Vector3.up * .4f;
            glow.type = LightType.Point;
            glow.color = glint;
            glow.range = 3.2f;
            glow.intensity = 2.4f;
            glow.shadows = LightShadows.None;
            glow.enabled = false;
        }
        /// <summary>Stays switched on while taken, so it can notice the next sunrise and come back.</summary>
        public override void Refresh()
        {
            StopAllCoroutines();
            flying = false;
            transform.SetPositionAndRotation(p0, r0);
            transform.localScale = Vector3.one * Scale0;
            Show(!Taken);
        }
        void Show(bool on)
        {
            shown = on;
            foreach (var r in rs) r.enabled = on;
            foreach (var c in cs) c.enabled = on;
            if (!on) glow.enabled = false;
        }
        protected override void AfterFly()
        {
            flying = false;
            transform.SetPositionAndRotation(p0, r0);
            transform.localScale = Vector3.one * Scale0;
            Show(false);
        }
        protected override void Update()
        {
            if (G == null || G.InMenu) return;
            if ((check -= Time.deltaTime) < 0)
            {
                check = 1;
                if (!flying && shown == Taken)
                {
                    Show(!Taken);
                    if (shown && (G.Player.transform.position - p0).sqrMagnitude < 900) Fx.Sparkle(p0 + Vector3.up * .6f, glint, 20, 1.4f);
                }
                glow.enabled = shown && (G.Player.transform.position - p0).sqrMagnitude < 1600;
            }
            if (!shown && !flying) return;
            if (glow.enabled) glow.intensity = 2.1f + Mathf.Sin(Time.time * 4 + phase) * .6f;
            base.Update();
        }
        protected override void Got()
        {
            Collect.SetNum("juice" + uid, Clock.Sunrise + 1);
            Pickups.Drink(buff, transform.position);
        }
    }
}
