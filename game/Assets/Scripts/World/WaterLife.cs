using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Beets
{
    /// <summary>
    /// Life round moving water: mist billowing up from the waterfall's plunge pool and drifting off on the wind (seen
    /// from far off), spray thrown up where the curtain, the runnels and the spill land, and the fall's roar; ice
    /// crystals glinting in the air and a breath of cold mist at the frozen fall. The falls are found once by name in
    /// the built scene. Everything is emitted by hand into three shared systems with fixed pools (no allocation), only
    /// near the camera, at rates that follow the graphics quality.
    /// </summary>
    public class WaterLife : MonoBehaviour
    {
        readonly List<Transform> falls = new List<Transform>(), ice = new List<Transform>();
        ParticleSystem mist, spray, glint;
        Transform cam;
        float aMist, aVeil, aSpray, aSmall, aGlint, aCold, roarT;
        bool ok;
        static readonly float[] Q = { .35f, .7f, 1, 1.35f };
        static readonly int Atmo = Shader.PropertyToID("_BeetAtmo"), Hor = Shader.PropertyToID("_BeetSkyHor"),
                            WindId = Shader.PropertyToID("_BeetWind"), BeetQ = Shader.PropertyToID("_BeetQ");
        // where the water lands, in the Waterfall model's space (waterfall() in blender/landmarks.py): the curtain's foot
        // and its half width, then the two runnels and the spill into the stream (xyz, half width)
        static readonly Vector3 Foot = new Vector3(0, .95f, 5.12f);
        const float FootW = 2.9f;
        static readonly Vector4[] Small = { new Vector4(-5.8f, 1, 4.65f, .3f), new Vector4(7, .5f, 5, .3f), new Vector4(4.85f, .25f, 5.65f, .55f) };

        void Start()
        {
            var puff = Weather.Mat("FX_Puff");
            var disc = Weather.Mat("FX_Disc");
            var star = Weather.Mat("FX_Star");
            if (!puff || !disc || !star) return;
            foreach (var g in SceneManager.GetActiveScene().GetRootGameObjects()) Walk(g.transform, 0);
            if (falls.Count + ice.Count == 0) return;
            mist = Make("Mist", puff, -.012f, 200);
            spray = Make("Spray", disc, 1, 500);
            glint = Make("Ice glint", star, 0, 80);
            var r = spray.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.velocityScale = .045f;
            r.lengthScale = 1.1f;
            var s = mist.sizeOverLifetime;
            s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, .45f, 1, 1.7f));
            Fade(mist, 0, .25f, .8f);
            Fade(spray, 1, .5f, .8f);
            Fade(glint, 0, .3f, 1);
            var n = mist.noise; // mist curls as it rises
            n.enabled = true;
            n.strength = .35f;
            n.frequency = .25f;
            n.scrollSpeed = .2f;
            n.quality = ParticleSystemNoiseQuality.Low;
            var l = mist.limitVelocityOverLifetime; // and slows as it spreads
            l.enabled = true;
            l.limit = 30;
            l.drag = .6f;
            var gs = glint.sizeOverLifetime;
            gs.enabled = true;
            gs.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, .2f), new Keyframe(.2f, 1.2f), new Keyframe(.4f, .5f),
                                                                           new Keyframe(.6f, 1.1f), new Keyframe(.8f, .4f), new Keyframe(1, 0)));
            ok = true;
        }
        void Walk(Transform t, int depth)
        {
            if (t.name.StartsWith("Waterfall ")) falls.Add(t);
            else if (t.name.StartsWith("FrozenFall ")) ice.Add(t);
            else if (depth < 3)
                for (int i = 0; i < t.childCount; i++) Walk(t.GetChild(i), depth + 1);
        }
        ParticleSystem Make(string name, Material m, float g, int max)
        {
            var go = new GameObject("Water " + name);
            go.transform.parent = transform;
            var p = go.AddComponent<ParticleSystem>();
            p.Stop();
            var mm = p.main;
            mm.loop = false;
            mm.playOnAwake = false;
            mm.gravityModifier = g;
            mm.simulationSpace = ParticleSystemSimulationSpace.World;
            mm.maxParticles = max;
            var em = p.emission;
            em.enabled = false;
            var sh = p.shape;
            sh.enabled = false;
            var rd = go.GetComponent<ParticleSystemRenderer>();
            rd.sharedMaterial = m;
            rd.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rd.receiveShadows = false;
            return p;
        }
        static void Fade(ParticleSystem p, float a0, float at, float mid)
        {
            var c = p.colorOverLifetime;
            c.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                      new[] { new GradientAlphaKey(a0, 0), new GradientAlphaKey(1, at * .4f), new GradientAlphaKey(mid, at), new GradientAlphaKey(0, 1) });
            c.color = g;
        }
        static void Emit(ParticleSystem s, Vector3 p, Vector3 v, Color c, float size, float life)
        {
            s.Emit(new ParticleSystem.EmitParams { position = p, velocity = v, startColor = c, startSize = size, startLifetime = life,
                                                   rotation = Random.Range(0, 360f) }, 1);
        }
        /// <summary>How many to emit this frame for a rate per second, carrying the fraction over.</summary>
        static int Count(ref float acc, float rate, float dt)
        {
            acc += rate * dt;
            int n = (int)acc;
            acc -= n;
            return Mathf.Min(n, 24);
        }

        void Update()
        {
            if (!ok || Game.I == null) return;
            if (!cam)
            {
                var c = Camera.main;
                if (!c) return;
                cam = c.transform;
            }
            float dt = Time.deltaTime;
            if (dt <= 0) return;
            Vector3 cp = cam.position;
            float q = Q[Mathf.Clamp((int)Shader.GetGlobalFloat(BeetQ), 0, 3)];
            Vector4 at = Shader.GetGlobalVector(Atmo), hz = Shader.GetGlobalVector(Hor), wv = Shader.GetGlobalVector(WindId);
            // the particles are unlit: tint them by the sky and dim them at night so the mist doesn't glow
            float night = Mathf.Clamp01(at.x);
            var sky = new Color(hz.x, hz.y, hz.z);
            Color lit = Color.Lerp(Color.white, sky, .3f) * Mathf.Clamp(sky.maxColorComponent * 1.3f, .08f, 1) * Mathf.Lerp(1, .4f, night);
            lit.a = 1;
            var wind = new Vector3(wv.x, 0, wv.y) * Mathf.Max(wv.z, .3f);

            foreach (var t in falls)
            {
                Vector3 foot = t.TransformPoint(Foot), right = t.right, fwd = t.forward;
                float d = Vector3.Distance(cp, foot);
                if (d > 170) continue;
                // mist: big soft puffs off the pool, drifting out and up, and a finer veil off the lower curtain
                var mc = lit * .82f; // lane S: a grey-blue veil of spray, not a white card
                mc.a = Mathf.Lerp(.13f, .07f, night); // a veil you see through, not a wall
                mc.a *= Mathf.Lerp(.25f, 1, Mathf.InverseLerp(6, 34, d)); // lane N: close by, many puffs stack up into a cream wall
                for (int i = Count(ref aMist, 5.5f * q, dt); i > 0; i--)
                    Emit(mist, foot + right * Random.Range(-FootW, FootW) + fwd * Random.Range(-.2f, 1.4f) + Vector3.up * Random.Range(0, .8f),
                         Vector3.up * Random.Range(.4f, 1.1f) + fwd * Random.Range(.3f, 1.1f) + wind * .45f, mc, Random.Range(2f, 3.2f), Random.Range(4f, 6f));
                mc.a *= .7f;
                for (int i = Count(ref aVeil, 2 * q, dt); i > 0; i--)
                    Emit(mist, t.TransformPoint(Random.Range(-2.6f, 2.6f), Random.Range(1.5f, 6), 5.2f),
                         Vector3.up * Random.Range(.1f, .4f) + fwd * Random.Range(.4f, 1f) + wind * .3f, mc, Random.Range(.9f, 1.8f), Random.Range(2.5f, 4f));
                if (d > 75) continue;
                // spray: drops thrown up and out where the curtain lands, then the runnels and the spill
                var sc = lit;
                sc.a = .85f;
                for (int i = Count(ref aSpray, 55 * q, dt); i > 0; i--)
                    Emit(spray, foot + right * Random.Range(-FootW, FootW) + Vector3.up * Random.Range(0, .3f),
                         Vector3.up * Random.Range(2.5f, 5.5f) + fwd * Random.Range(.5f, 2.8f) + right * Random.Range(-.9f, .9f), sc, Random.Range(.035f, .085f),
                         Random.Range(.5f, .95f));
                for (int i = Count(ref aSmall, 24 * q, dt); i > 0; i--)
                {
                    var s = Small[Random.Range(0, Small.Length)];
                    Emit(spray, t.TransformPoint(s.x + Random.Range(-s.w, s.w), s.y + .05f, s.z + Random.Range(-.2f, .2f)),
                         Vector3.up * Random.Range(1.2f, 2.6f) + Random.insideUnitSphere * .9f, sc, Random.Range(.03f, .06f), Random.Range(.35f, .6f));
                }
                // the roar: low, overlapping splashes from along the foot
                if (d < 42 && (roarT -= dt) < 0)
                {
                    roarT = Random.Range(.22f, .34f);
                    Sfx.Play("splash", .34f * (1 - d / 42), foot + right * Random.Range(-FootW, FootW), Random.Range(.48f, .7f));
                }
            }
            foreach (var t in ice)
            {
                Vector3 c0 = t.TransformPoint(0, 3, 1), right = t.right, fwd = t.forward;
                float d = Vector3.Distance(cp, c0);
                if (d > 55) continue;
                // ice crystals in the air: tiny glints that catch the light, fewer at night
                var gc = new Color(.75f, .9f, 1, 1) * Mathf.Lerp(1, .35f, night);
                for (int i = Count(ref aGlint, 12 * q * (1 - night * .5f), dt); i > 0; i--)
                    Emit(glint, c0 + right * Random.Range(-4, 4f) + fwd * Random.Range(-.2f, 3.5f) + Vector3.up * Random.Range(-2.5f, 4.5f),
                         wind * .25f + Vector3.down * Random.Range(.02f, .12f), gc, Random.Range(.03f, .075f), Random.Range(1.5f, 3f));
                // and a breath of cold mist creeping off the frozen pool
                var cc = lit;
                cc.a = .16f;
                for (int i = Count(ref aCold, 1.4f * q, dt); i > 0; i--)
                    Emit(mist, t.TransformPoint(Random.Range(-3, 3f), .3f, Random.Range(.5f, 2.6f)), fwd * Random.Range(.15f, .4f) + wind * .2f + Vector3.up * .05f, cc,
                         Random.Range(1.5f, 2.6f), Random.Range(4, 6f));
            }
        }
    }
}
