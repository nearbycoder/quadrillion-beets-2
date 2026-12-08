using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Now and then a storm rolls in: the sky darkens, the wind gets up, it rains, and lightning strikes the fields,
    /// knocking beets loose. Env reads Storm and Wind to dress the world for it.
    /// </summary>
    public class Weather : MonoBehaviour
    {
        /// <summary>0 fair, 1 full storm.</summary>
        public static float Storm { get; private set; }
        /// <summary>Wind strength, 1 normal.</summary>
        public static float Wind { get; private set; } = 1;
        /// <summary>False keeps the weather fair, e.g. during the opening or a cutscene.</summary>
        public static bool Allowed = true;
        static int force; // -1 never, 0 natural, 1 now
        /// <summary>Start (true) or stop (false) a storm now; null hands it back to chance.</summary>
        public static void Force(bool? on)
        {
            force = on == null ? 0 : on.Value ? 1 : -1;
            if (on == null) Rush = 1;
        }
        /// <summary>Lane Y: how many times faster than usual the sky changes; the Storm Bridge scene rolls its storm in over a
        /// few seconds (it used to Snap it in, a pop on the first frame) and clears it at the end.</summary>
        public static float Rush = 1;
        /// <summary>Tests: jump straight to what was forced instead of rolling in.</summary>
        public static void Snap() => Storm = force > 0 ? 1 : force < 0 ? 0 : Storm;

        float want, calm, left, nextBolt, roof, roofT;
        readonly System.Collections.Generic.List<int> near = new System.Collections.Generic.List<int>(4096);
        bool told;
        ParticleSystem rain;
        Transform cam;

        static Weather I;
        /// <summary>Tests and cutscenes: a lightning strike right now.</summary>
        public static void Strike()
        {
            if (I && I.cam) I.Bolt(Game.I, true);
        }
        void Start()
        {
            I = this;
            calm = Random.Range(600, 900); // the first storm waits until the player has found their feet
            rain = MakeRain();
        }
        ParticleSystem MakeRain()
        {
            var go = new GameObject("Rain");
            go.transform.SetParent(transform, false);
            var p = go.AddComponent<ParticleSystem>();
            p.Stop();
            var m = p.main;
            m.loop = true;
            m.playOnAwake = false;
            m.startLifetime = .8f;
            m.startSpeed = 0;
            m.startSize3D = true;
            m.startSizeX = .025f;
            m.startSizeY = .7f;
            m.startSizeZ = 1;
            m.startColor = new Color(.75f, .82f, 1, .38f);
            m.simulationSpace = ParticleSystemSimulationSpace.World;
            m.maxParticles = Settings.Phone || Game.Web || Settings.MobileGpu ? 700 : 2200;
            var v = p.velocityOverLifetime;
            v.enabled = true;
            v.space = ParticleSystemSimulationSpace.World;
            v.x = new ParticleSystem.MinMaxCurve(-3.5f, -2.5f);
            v.y = new ParticleSystem.MinMaxCurve(-24, -20);
            v.z = new ParticleSystem.MinMaxCurve(-2, -1);
            var sh = p.shape;
            sh.shapeType = ParticleSystemShapeType.Box;
            sh.scale = new Vector3(34, 1, 34);
            go.transform.localRotation = Quaternion.identity;
            var e = p.emission;
            e.rateOverTime = 0;
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.velocityScale = .045f;
            r.lengthScale = 1;
            r.sharedMaterial = Mat("FX_Rain") ?? Mat("FX_Puff");
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            return p;
        }

        /// <summary>A material the scene builder made, or null if this build doesn't have it yet.</summary>
        public static Material Mat(string n) => Refs.I ? Refs.I.materials.Find(x => x && x.name == n) : null;
        void Update()
        {
            var G = Game.I;
            float dt = G && (G.Paused || G.InMenu) ? 0 : Time.deltaTime;
            if (force != 0) want = force > 0 ? 1 : 0;
            else if (!Allowed) want = 0;
            else if (want > 0)
            {
                if ((left -= dt) <= 0)
                {
                    want = 0;
                    calm = Random.Range(480, 1080);
                }
            }
            else if ((calm -= dt) <= 0)
            {
                want = 1;
                left = Random.Range(120, 240);
                told = false;
            }
            Storm = Mathf.MoveTowards(Storm, want, dt / 35 * Rush);
            flashT -= Time.deltaTime;
            Flash = flashT <= 0 ? 0 : flashT * (Mathf.Sin(Time.time * 60) > -.3f ? 1.4f : .3f);
            Wind = 1 + Storm * .7f;
            if (Storm > .5f && !told)
            {
                told = true;
                Story.Event("storm");
            }
            if (!cam && Camera.main) cam = Camera.main.transform;
            if (!cam) return;
            bool cave = cam.position.y < -15;
            // keep the rain off when there is a roof overhead
            if ((roofT -= Time.deltaTime) <= 0)
            {
                roofT = .25f;
                roof = Physics.Raycast(cam.position + Vector3.up * .3f, Vector3.up, 25, ~(1 << 2), QueryTriggerInteraction.Ignore) ? 1 : 0;
            }
            float r = cave ? 0 : Mathf.Clamp01(Storm * 1.6f - .3f) * (1 - roof);
            var e = rain.emission;
            e.rateOverTime = r * rain.main.maxParticles / .8f;
            if (r > 0 && !rain.isPlaying) rain.Play();
            if (r <= 0 && rain.isPlaying && rain.particleCount == 0) rain.Stop();
            rain.transform.position = cam.position + cam.forward * 6 + Vector3.up * 13;
            if (r > 0) Sfx.Loop("rain_loop", .5f * r * (roof > 0 ? .5f : 1));
            if (Storm > .65f && !cave && dt > 0 && (nextBolt -= dt) <= 0)
            {
                nextBolt = Random.Range(5f, 14f) / Storm;
                Bolt(G);
            }
        }

        /// <summary>A flash, and sometimes a strike on a field near the player that throws beets in the air.</summary>
        void Bolt(Game G, bool must = false)
        {
            bool strike = G && G.Beets && (must || Random.value < .45f);
            Vector3 at = default;
            if (strike)
            {
                // a planted beet between 18 and 70 metres away, in the direction the player is looking if possible
                var B = G.Beets;
                float best = -1;
                near.Clear();
                B.Query(cam.position, 70, BeetWorld.OnlyPlanted, near, 4000);
                for (int k = 0; k < 40 && near.Count > 0; k++)
                {
                    int i = near[Random.Range(0, near.Count)];
                    var d = B.Pos[i] - cam.position;
                    float m = d.magnitude;
                    if (m < 18 || m > 70) continue;
                    float s = Vector3.Dot(d / m, cam.forward) + Random.value;
                    if (s > best)
                    {
                        best = s;
                        at = B.Pos[i];
                    }
                }
                strike = best > -1;
            }
            float dist = strike ? Vector3.Distance(at, cam.position) : Random.Range(150, 600);
            Post.Flash(strike ? 1 : .45f);
            flashT = strike ? .9f : .45f;
            StartCoroutine(Thunder(dist, strike));
            if (!strike) return;
            var top = at + new Vector3(Random.Range(-12, 12), 70, Random.Range(-12, 12));
            Cine.Bolt(top, at, new Color(.75f, .85f, 1), .35f, .35f);
            Cine.Bolt(top + Vector3.right * 2, at + Random.insideUnitSphere, new Color(.9f, .8f, 1), .25f, .18f);
            G.Beets.Explode(at, 4.5f, 99999, 1.3f);
            Fx.Strike(at);
            Fx.Sparkle(at + Vector3.up, new Color(.7f, .9f, 1), 24, 3);
            Pickups.SpawnSpark(at + Vector3.up * .6f);
            Story.Event(string.Format(System.Globalization.CultureInfo.InvariantCulture, "lightning:{0:0.0},{1:0.0},{2:0.0}", at.x, at.y, at.z));
        }
        System.Collections.IEnumerator Thunder(float dist, bool near)
        {
            yield return new WaitForSeconds(Mathf.Min(dist / 343, 2.5f)); // sound is slower than light
            Sfx.Play(near || dist < 120 ? "thunder_near" : "thunder_far", near ? 1 : Mathf.Lerp(.8f, .4f, dist / 600));
        }
        static float flashT;
        /// <summary>How bright the lightning is right now, flickering as it fades.</summary>
        public static float Flash { get; private set; }
    }
}
