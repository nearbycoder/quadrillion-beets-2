using System;
using System.Collections;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>
    /// Short scripted moments: the camera moves somewhere, something happens, the camera comes back.
    /// Holding the use button plays them faster.
    /// </summary>
    public class Cine : MonoBehaviour
    {
        static Cine I;
        public static bool Playing { get; private set; }
        static Player P => Game.I.Player;
        /// <summary>Frame time for scripted moments.</summary>
        public static float Dt => Time.deltaTime * pace;
        static float hurry, pace = 1;
        void Awake() => I = this;
        /// <summary>Lane Y: holding use speeds a scene up, and letting go slows it down, over a fifth of a second: a sudden
        /// 3.5x jolted every camera move and turn mid-flight.</summary>
        void Update() => pace = Mathf.MoveTowards(pace, Playing && In.Use && Time.time > hurry ? 3.5f : 1, Time.unscaledDeltaTime * 12);

        /// <summary>Play a scene with the player's controls switched off.</summary>
        public static void Play(IEnumerator scene, bool bars = true)
        {
            if (Playing) return;
            I.StartCoroutine(I.Run(scene, bars));
        }
        /// <summary>Run something alongside play, without taking control away.</summary>
        public static void Side(IEnumerator scene) => I.StartCoroutine(scene);
        IEnumerator Run(IEnumerator scene, bool bars)
        {
            Playing = true;
            hurry = Time.time + .5f;
            P.Frozen = true;
            Hud.I.Bars(bars);
            yield return scene;
            yield return Back(.45f);
            End();
        }
        static void End()
        {
            Playing = false;
            P.ShotW = 0;
            P.ShotFov = 60;
            P.ShotNear = 0;
            P.Ride = null;
            P.Frozen = false;
            Hud.I.Bars(false);
        }
        /// <summary>Back to the title screen in the middle of a scene.</summary>
        public static void Abort()
        {
            if (!I) return;
            I.StopAllCoroutines();
            End();
        }

        // ---- camera ------------------------------------------------------------------------
        /// <summary>Lane Y: bumped by every camera move, so a move that is still running knows another has taken over.</summary>
        public static int Shot;
        public static IEnumerator Look(Vector3 from, Vector3 at, float sec)
        {
            Shot++;
            var q = Quaternion.LookRotation(at - from);
            if (P.ShotW < .01f)
            {
                P.ShotPos = from;
                P.ShotRot = q;
                yield return Over(sec, k => P.ShotW = Mathf.SmoothStep(0, 1, k));
                yield break;
            }
            Vector3 p0 = P.ShotPos;
            var r0 = P.ShotRot;
            yield return Over(sec, k =>
                                   {
                                       k = Mathf.SmoothStep(0, 1, k);
                                       P.ShotPos = Vector3.Lerp(p0, from, k);
                                       P.ShotRot = Quaternion.Slerp(r0, q, k);
                                   });
        }
        /// <summary>Lane Y: back to the player's eyes. The ease takes longer the further the shot has to travel (a flat
        /// .45 s whipped the camera back from 30 m away at 80-110 m/s); from a shot far across the island it dips through
        /// black instead of flying back over the hills. Under a fade that is already black it just lets go.</summary>
        public static IEnumerator Back(float sec)
        {
            float w = P.ShotW;
            if (w <= 0) yield break;
            if (Faded)
            {
                P.ShotW = 0;
                yield break;
            }
            Vector3 eye = P.transform.position + Vector3.up * 1.62f;
            float d = (P.ShotPos - eye).magnitude, turn = Quaternion.Angle(P.ShotRot, Quaternion.Euler(P.Pitch, P.Yaw, 0));
            if (d > 60)
            {
                yield return Dip(() => P.ShotW = 0);
                yield break;
            }
            sec = Mathf.Max(sec, Mathf.Min(.4f + d * .035f + turn * .002f, 1.6f));
            // lane AD: and longer when the lens has far to open: back from a conversation's 32 degree portrait lens to the
            // 72 degree view is a 2.5x zoom, which in .5 s read as a lurch; about .45 s more per doubling of the view's width
            float f0 = Mathf.Tan(P.ShotFov * .5f * Mathf.Deg2Rad), f1 = Mathf.Tan(Mathf.Max(Player.Fov, 1) * .5f * Mathf.Deg2Rad);
            sec = Mathf.Min(sec + Mathf.Abs(Mathf.Log(f1 / Mathf.Max(f0, 1e-3f), 2)) * .45f * w, 2.2f);
            yield return Over(sec, k => P.ShotW = w * (1 - k * k * k * (k * (6 * k - 15) + 10)));
        }
        public static IEnumerator Over(float sec, Action<float> f)
        {
            for (float t = 0; t < sec; t += Dt)
            {
                f(t / sec);
                yield return null;
            }
            f(1);
        }
        public static IEnumerator Wait(float sec)
        {
            for (float t = 0; t < sec; t += Dt) yield return null;
        }

        // ---- shared pieces -------------------------------------------------------------------
        static Mesh tube;
        /// <summary>A column of light standing at a point.</summary>
        public static Beam Light(Vector3 p, float radius, float height, Color c, float power = 1)
        {
            if (!tube)
            {
                const int n = 28;
                var v = new Vector3[(n + 1) * 2];
                var nm = new Vector3[v.Length];
                var uv = new Vector2[v.Length];
                var t = new int[n * 6];
                for (int i = 0; i <= n; i++)
                {
                    float a = i * Mathf.PI * 2 / n;
                    for (int k = 0; k < 2; k++)
                    {
                        nm[i * 2 + k] = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                        v[i * 2 + k] = nm[i * 2 + k] + Vector3.up * k;
                        uv[i * 2 + k] = new Vector2(i / (float)n, k);
                    }
                    if (i == n) break;
                    int b = i * 2, o = i * 6;
                    t[o] = b;
                    t[o + 1] = b + 1;
                    t[o + 2] = b + 2;
                    t[o + 3] = b + 2;
                    t[o + 4] = b + 1;
                    t[o + 5] = b + 3;
                }
                tube = new Mesh { name = "Beam", vertices = v, normals = nm, uv = uv, triangles = t };
            }
            var g = new GameObject("Beam");
            g.transform.position = p;
            g.transform.localScale = new Vector3(radius, height, radius);
            g.AddComponent<MeshFilter>().sharedMesh = tube;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = Refs.Mat("FX_Beam");
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var b2 = g.AddComponent<Beam>();
            b2.color = c;
            b2.power = power;
            return b2;
        }
        /// <summary>A crackling arc between two points.</summary>
        public static void Bolt(Vector3 a, Vector3 b, Color c, float life, float width = .09f)
        {
            var l = new GameObject("Bolt").AddComponent<LineRenderer>();
            l.sharedMaterial = Refs.Mat("FX_Bolt");
            l.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            l.textureMode = LineTextureMode.Stretch;
            l.startColor = l.endColor = c;
            l.gameObject.AddComponent<Arc>().Set(a, b, life, width);
        }
        /// <summary>Hide a part of a model and throw a copy of it, which tumbles to the ground and shrinks away.</summary>
        public static void Toss(Transform t, Vector3 v, float spin, float floor, float life = 2.4f)
        {
            if (!t || !t.gameObject.activeInHierarchy) return;
            var g = Instantiate(t.gameObject, t.position, t.rotation);
            g.transform.localScale = t.lossyScale;
            foreach (var c in g.GetComponentsInChildren<Collider>()) Destroy(c);
            t.gameObject.SetActive(false);
            var d = g.AddComponent<Debris>();
            d.v = v;
            d.spin = UnityEngine.Random.onUnitSphere * spin;
            d.floor = floor;
            d.life = life;
        }
        /// <summary>Light a model up from inside.</summary>
        public static void Glow(Transform t, Color c, float k)
        {
            mpb ??= new MaterialPropertyBlock();
            c.a = k;
            foreach (var r in t.GetComponentsInChildren<Renderer>())
            {
                r.GetPropertyBlock(mpb);
                mpb.SetColor("_Flash", c);
                r.SetPropertyBlock(mpb);
            }
        }
        static MaterialPropertyBlock mpb;
        /// <summary>Quick cut to black and back around a change of scene.</summary>
        public static IEnumerator Cut(Action mid) => Dip(mid);
        /// <summary>Lane Y: fade to black, change things, and fade back only once the new view has drawn: the first frame
        /// somewhere new can be slow (the cave after the lift took 1.35 s with a cold cache), and the fade runs on the real
        /// clock, so fading up in the same frame as the change let that frame eat the fade and showed the old shot
        /// half-faded for a frame.</summary>
        public static IEnumerator Dip(Action mid, float hold = .06f)
        {
            Hud.I.FadeTo(1);
            for (float t = 0; t < .26f; t += Time.unscaledDeltaTime) yield return null;
            Shot++; // a cut ends whatever move or drift was running
            mid();
            yield return null;
            yield return null;
            for (float t = 0; t < hold; t += Mathf.Min(Time.unscaledDeltaTime, .05f)) yield return null;
            Hud.I.FadeTo(0);
        }
        static UnityEngine.UIElements.VisualElement fade, flash;
        /// <summary>Lane Y: fade a Hud.Flash tint away over some seconds, keeping its colour (Flash(clear, 0) swaps the colour
        /// at once, so a dark or golden tint vanished in one frame).</summary>
        public static void Unflash(float sec)
        {
            if (flash == null && Hud.I) flash = Hud.I.Root.Q("flash");
            if (flash == null) return;
            flash.style.transitionDuration = new System.Collections.Generic.List<UnityEngine.UIElements.TimeValue> { new UnityEngine.UIElements.TimeValue(sec) };
            flash.style.opacity = 0;
        }
        /// <summary>The screen is (nearly) black.</summary>
        public static bool Faded
        {
            get {
                if (fade == null && Hud.I) fade = Hud.I.Root.Q("fade");
                return fade != null && fade.resolvedStyle.opacity > .95f;
            }
        }
        public static float Ease(float k) => k * k * (3 - 2 * k);
        public static float Bounce(float k) => 1 - Mathf.Pow(1 - k, 3) * Mathf.Cos(k * 7);
    }

    public class Beam : MonoBehaviour
    {
        public Color color;
        public float power = 1, life = -1;
        float now;
        bool dying;
        MaterialPropertyBlock m;
        Renderer r;
        public void Kill() => dying = true;
        /// <summary>Lane P4: a new strength at once (under a cut), not eased to.</summary>
        public void Set(float p) => power = now = p;
        void Update()
        {
            now = Mathf.MoveTowards(now, dying ? 0 : power, Time.deltaTime * (dying ? 1.6f : 2.2f));
            if (life > 0 && (life -= Time.deltaTime) <= 0) dying = true;
            if (dying && now <= 0)
            {
                Destroy(gameObject);
                return;
            }
            m ??= new MaterialPropertyBlock();
            r ??= GetComponent<Renderer>();
            var c = color;
            c.a = now;
            m.SetColor("_Tint", c);
            r.SetPropertyBlock(m);
        }
    }
    public class Arc : MonoBehaviour
    {
        Vector3 a, b;
        float life, max, width, t;
        LineRenderer l;
        public void Set(Vector3 a_, Vector3 b_, float life_, float w)
        {
            a = a_;
            b = b_;
            life = max = life_;
            width = w;
            l = GetComponent<LineRenderer>();
            l.positionCount = 14;
            Shape();
        }
        void Shape()
        {
            float k = (b - a).magnitude * .055f;
            for (int i = 0; i < 14; i++)
            {
                float u = i / 13f;
                l.SetPosition(i, Vector3.Lerp(a, b, u) + UnityEngine.Random.insideUnitSphere * k * Mathf.Sin(u * Mathf.PI) * 2);
            }
        }
        void Update()
        {
            if ((life -= Time.deltaTime) < 0)
            {
                Destroy(gameObject);
                return;
            }
            if ((t -= Time.deltaTime) < 0)
            {
                t = .045f;
                Shape();
            }
            l.widthMultiplier = width * (.5f + UnityEngine.Random.value) * Mathf.Clamp01(life / max * 3);
        }
    }
    public class Debris : MonoBehaviour
    {
        public Vector3 v, spin;
        public float floor, life;
        Vector3 s0;
        void Update()
        {
            float dt = Time.deltaTime;
            v.y -= 15 * dt;
            var p = transform.position + v * dt;
            if (p.y < floor)
            {
                p.y = floor;
                v = new Vector3(v.x * .5f, v.y < -1.5f ? -v.y * .35f : 0, v.z * .5f);
                spin *= .55f;
            }
            transform.position = p;
            transform.Rotate(spin * dt, Space.World);
            life -= dt;
            if (s0 == default) s0 = transform.localScale;
            if (life < .4f) transform.localScale = s0 * Mathf.Max(0, life / .4f);
            if (life < 0) Destroy(gameObject);
        }
    }
}
