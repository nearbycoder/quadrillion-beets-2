using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>A bowl of something good. Drinking empties it and the spout slowly fills it again.</summary>
    public class Fountain : Interactable
    {
        public string buff;
        Transform water, stream;
        // lane N: one shared system of droplets for every fountain, splashed up where the spout lands (no allocation)
        static ParticleSystem spray;
        float sprayAcc;
        static readonly int Atmo = Shader.PropertyToID("_BeetAtmo"), Hor = Shader.PropertyToID("_BeetSkyHor"),
                            Fill = Shader.PropertyToID("_Fill"), TintId = Shader.PropertyToID("_Tint");
        float wait, total = 1, level = 1, y0;
        Vector3 pos;
        bool posed;
        MaterialPropertyBlock m;
        Renderer wr, sr;
        static readonly Dictionary<string, string> text =
            new Dictionary<string, string> { { "speed", "Swift water: run 40% faster" },
                                             { "income", "Golden water: beets sell for 20% more" },
                                             { "harvest", "Wild water: harvest 40% faster" },
                                             { "power", "Strong water: pull 40% harder" },
                                             { "luck", "Lucky water: coins hide in the beets you pull" } };
        Color Tone => buff == "speed"    ? new Color(.45f, .95f, 1.05f)
                      : buff == "income" ? new Color(1.5f, 1.05f, .42f)
                      : buff == "power"  ? new Color(1.4f, .55f, .45f)
                      : buff == "luck"   ? new Color(.55f, 1.3f, .75f)
                                         : new Color(.75f, 1.25f, .5f);
        void Awake()
        {
            pos = transform.position;
            water = Part("Water");
            stream = Part("Stream");
            m = new MaterialPropertyBlock();
            if (water) y0 = water.localPosition.y;
            wr = water ? water.GetComponent<Renderer>() : null;
            sr = stream ? stream.GetComponent<Renderer>() : null;
        }
        public override string Prompt => wait > 0 ? $"Refilling  {Mathf.CeilToInt(wait)}s"
                                         : Clock.Night && transform.position.y > -15 ? "The fountain sleeps until morning"
                                                                                     : "[E] Drink  -  " + text[buff];
        public override void Refresh()
        {
            wait = 0;
            level = 1;
            Pose();
        }
        public override void Use()
        {
            if (wait > 0 || Clock.Night && transform.position.y > -15)
            {
                Sfx.Play("deny", .6f);
                return;
            }
            G.Buffs[buff] = G.Stat("fdur");
            total = wait = G.Stat("frefill") + G.Stat("fdur") * .5f;
            Sfx.Play("drink");
            Fx.Splash(transform.TransformPoint(new Vector3(0, 1.1f, .12f)), Tone);
            Hud.I.Toast(text[buff]);
            G.Achieve("fountain");
            G.Flags.Add("fount_" + buff);
            if (System.Array.TrueForAll(new[] { "speed", "harvest", "income", "power", "luck" }, b => G.Flags.Contains("fount_" + b))) Collect.Achieve("fountains");
            G.Dirty();
        }
        /// <summary>The bowl is round inside, so the surface has to shrink as it drops or it would poke through the stone.</summary>
        void Pose()
        {
            if (!water) return;
            float r = level < .3f ? Mathf.Lerp(.30f, .47f, level / .3f) : level < .75f ? Mathf.Lerp(.47f, .55f, (level - .3f) / .45f) : Mathf.Lerp(.55f, .572f, (level - .75f) * 4);
            water.localPosition = new Vector3(water.localPosition.x, y0 - .145f * (1 - level), water.localPosition.z);
            water.localScale = new Vector3(r / .572f, 1, r / .572f);
            water.gameObject.SetActive(level > .02f);
            m.SetColor(TintId, Tone);
            m.SetFloat(Fill, level); // lane S: Flow.shader mirrors more of the bowl's wall as the level drops
            wr.SetPropertyBlock(m);
            posed = true;
            if (!stream) return;
            // the spout runs while the bowl is filling and trickles once it is full
            bool run = wait <= 0 || wait < total - 1.2f;
            stream.gameObject.SetActive(run);
            float w = wait > 0 ? 1 : .62f;
            stream.localScale = new Vector3(w, 1, w);
            sr.SetPropertyBlock(m);
        }
        void Update()
        {
            if (G == null || G.Paused) return;
            bool moving = !posed || wait > 0 || level < 1;
            if (moving)
            {
                if (wait > 0) wait -= Time.deltaTime;
                float want = wait > 0 ? Mathf.Clamp01(1 - wait / total) : 1;
                level = Mathf.MoveTowards(level, want, Time.deltaTime * (want < level ? 1.1f : .6f));
                Pose();
            }
            var cam = G.Player ? G.Player.cam : null;
            if (stream && stream.gameObject.activeSelf && cam &&
                (cam.transform.position - pos).sqrMagnitude < 900)
                Splash(transform.TransformPoint(new Vector3(0, 1.045f - .145f * (1 - level), -.165f)), wait > 0 ? 1 : .62f);
        }
        /// <summary>Drops jumping out of the churn where the spout lands, more while it pours hard to refill.</summary>
        void Splash(Vector3 p, float hard)
        {
            if (!spray && !(spray = MakeSpray())) return;
            sprayAcc += Time.deltaTime * 46 * hard * hard;
            int n = Mathf.Min((int)sprayAcc, 8);
            sprayAcc -= n;
            if (n == 0) return;
            // the drops are unlit: tint them by the sky and the bowl's colour, and dim them at night so they don't glow
            Vector4 at = Shader.GetGlobalVector(Atmo), hz = Shader.GetGlobalVector(Hor);
            var sky = new Color(hz.x, hz.y, hz.z);
            Color c = Color.Lerp(Color.Lerp(Color.white, sky, .3f), Tone * .55f + Color.white * .45f, .35f) *
                      Mathf.Clamp(sky.maxColorComponent * 1.3f, .1f, 1) * Mathf.Lerp(1, .35f, Mathf.Clamp01(at.x));
            c.a = .9f;
            for (int i = 0; i < n; i++)
            {
                var r = Random.insideUnitCircle;
                spray.Emit(new ParticleSystem.EmitParams { position = p + new Vector3(r.x, 0, r.y) * .035f,
                                                           velocity = new Vector3(r.x * .55f, Random.Range(.45f, 1.15f) * (.6f + .4f * hard), r.y * .55f),
                                                           startColor = c, startSize = Random.Range(.012f, .03f), startLifetime = Random.Range(.25f, .45f) }, 1);
            }
        }
        static ParticleSystem MakeSpray()
        {
            var mat = Weather.Mat("FX_Disc");
            if (!mat) return null;
            var p = new GameObject("Fountain spray").AddComponent<ParticleSystem>();
            p.Stop();
            var mm = p.main;
            mm.loop = false;
            mm.playOnAwake = false;
            mm.gravityModifier = 1;
            mm.simulationSpace = ParticleSystemSimulationSpace.World;
            mm.maxParticles = 300;
            var em = p.emission;
            em.enabled = false;
            var sh = p.shape;
            sh.enabled = false;
            var col = p.colorOverLifetime; // drops wink out as they fall back in
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                      new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(.9f, .6f), new GradientAlphaKey(0, 1) });
            col.color = g;
            var rd = p.GetComponent<ParticleSystemRenderer>();
            rd.sharedMaterial = mat;
            rd.renderMode = ParticleSystemRenderMode.Stretch; // streaks in flight
            rd.velocityScale = .03f;
            rd.lengthScale = 1.2f;
            rd.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rd.receiveShadows = false;
            p.Play();
            return p;
        }
    }
}
