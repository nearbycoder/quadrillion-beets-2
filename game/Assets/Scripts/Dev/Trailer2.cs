using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane TR2-A: set pieces for the second trailer ("Radio Beetsburg"), for "at" lines in a film block (AutoTest "tr2 ...").
    /// A static class, not a MonoBehaviour. Nothing here runs in the game itself.
    ///
    ///   tr2 railcheck                     log where the rails of the Beet Express's line really are against meta.json's path,
    ///                                     and where the arrival's train sits on them (wheels, body), every few metres
    ///   tr2 express s0 v0 v1 seconds      the Beet Express on its line: front axle from s0 metres, speed v0 to v1 m/s
    ///   tr2 expressat s                   park the Beet Express with its front axle s metres along the line
    ///   tr2 expressoff                    take it away
    ///   tr2 power off|sputter s|wave x z speed [width]|on   the town's lights dead, dying, or coming back in a ring
    ///                                     (Dev/PowerGrid.cs)
    ///   tr2 ring x z speed radius         lane TR2-B: beets burst up in a ring from a point, its front kicking dirt and sparks
    ///   tr2 glowlog x z radius            lane TR2-B: log the glowing renderers and lights near a point (power debugging)
    ///   tr2 flash k                       lane TR2-C: a lightning flash lights the whole shot for a moment (Film.Flash)
    ///   tr2 finished 1|0                  pretend the game is finished, so the DJ stays out (for his "live from" shot)
    /// </summary>
    public static class Trailer2
    {
        static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
        static Game G => Game.I;

        public static void Cmd(MonoBehaviour host, string[] a)
        {
            switch (a[1])
            {
            case "railcheck":
                RailCheck();
                break;
            case "express":
                host.StartCoroutine(Express(F(a[2]), F(a[3]), F(a[4]), F(a[5])));
                break;
            case "expressat":
                Park(F(a[2]));
                break;
            case "expressoff":
                if (train) Object.Destroy(train);
                break;
            case "power": // off | sputter s | wave x z speed [width] | on: see Dev/PowerGrid.cs
                PowerGrid.Cmd(a);
                break;
            case "ring": // x z speed radius: lane TR2-B, the beets burst up in a ring from a strike, the front kicking dirt and sparks
                host.StartCoroutine(Ring(G.W.OnGround(F(a[2]), F(a[3])), F(a[4]), F(a[5]), host));
                break;
            case "glowlog": // x z radius: lane TR2-B, log every renderer near a point that glows, and what the grid does with it
            {
                var c = new Vector3(F(a[2]), 0, F(a[3]));
                float r = F(a[4]);
                foreach (var rd in Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                {
                    var b = rd.bounds.center;
                    if (rd is ParticleSystemRenderer || new Vector2(b.x - c.x, b.z - c.z).sqrMagnitude > r * r) continue;
                    var mats = string.Join(";", rd.sharedMaterials.Where(m => m).Select(m => m.name + "/" + m.shader.name +
                        (m.HasProperty("_Emit") ? $"/emit {m.GetFloat("_Emit"):0.00}" : "") + (m.HasProperty("_Lit") ? $"/lit {m.GetFloat("_Lit"):0.00}" : "")));
                    string path = rd.name;
                    for (var t = rd.transform.parent; t; t = t.parent) path = t.name + "/" + path;
                    Debug.Log($"BEETS glowlog {path} layer {rd.gameObject.layer} on {rd.enabled} block {rd.HasPropertyBlock()} static {rd.isPartOfStaticBatch} grid [{PowerGrid.Slots(rd)}] {mats}");
                }
                foreach (var l in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (new Vector2(l.transform.position.x - c.x, l.transform.position.z - c.z).sqrMagnitude < r * r)
                        Debug.Log($"BEETS glowlog light {l.name} under {(l.transform.parent ? l.transform.parent.name : "-")} on {l.enabled} intensity {l.intensity:0.00}");
                break;
            }
            case "flash": // k: lane TR2-C, lightning that reveals the dead town
                Film.Flash(F(a[2]));
                break;
            case "finished": // 1|0: film the after-the-party cast in a new game (Npc keeps the DJ hidden until the game is finished)
                Game.I.Finished = a[2] == "1";
                Debug.Log($"BEETS tr2 finished {Game.I.Finished}");
                break;
            }
        }

        // ---- every volt into the ground: the beets ring ------------------------------------------------------------------
        /// <summary>The beets come up from c in a ring (Film.Grow), and the ring's front reads from afar: dirt, cyan sparks
        /// and a glowing halo travel out with it.</summary>
        static IEnumerator Ring(Vector3 c, float speed, float far, MonoBehaviour host)
        {
            host.StartCoroutine(Film.Grow(c, speed, far));
            var col = new Color(.45f, .95f, 1f);
            Fx.Glow(c + Vector3.up * .6f, col, 7, .6f);
            float next = 0;
            for (float t = 0; t * speed < far + 1.5f; t += Time.deltaTime)
            {
                if (t >= next)
                {
                    next = t + .045f;
                    float r = t * speed;
                    int n = Mathf.Clamp((int)(r * 1.1f), 6, 44);
                    float a0 = Random.value * Mathf.PI * 2;
                    for (int i = 0; i < n; i++)
                    {
                        float ang = a0 + i * Mathf.PI * 2 / n;
                        var p = G.W.OnGround(c.x + Mathf.Cos(ang) * r, c.z + Mathf.Sin(ang) * r);
                        if (i % 3 == 0) Fx.Dirt(p, 5);
                        Fx.Sparks(p + Vector3.up * .15f, col, 3, 2.4f, .35f);
                    }
                    Fx.Ring(c + Vector3.up * .08f, col, Mathf.Max(r, .5f));
                }
                yield return null;
            }
        }

        // ---- the Beet Express ----------------------------------------------------------------------------------------
        static GameObject train;
        static RailLine.Path line;
        static Transform[] wheels;
        static float last;
        static RailLine.Path Line()
        {
            if (line != null) return line;
            var cw = Scenes.Find("CrashedTrain", "BeetExpress", "TrainCrash");
            return line = cw ? RailLine.Load(cw.position, Vector3.ProjectOnPlane(cw.forward, Vector3.up).normalized) : null;
        }
        static void Park(float s)
        {
            if (Line() == null) return;
            if (!train)
            {
                train = RailLine.MakeTrain(Scenes.Find("CrashedTrain"));
                if (!train) return;
                Film.extras.Add(train);
                wheels = train.GetComponentsInChildren<Transform>().Where(w => w.name.StartsWith("Wheel", System.StringComparison.Ordinal)).ToArray();
                last = s;
            }
            RailLine.Pose(train.transform, line, s);
            foreach (var w in wheels) w.Rotate(Vector3.right, (s - last) / (w.localPosition.y > .5f ? .55f : .42f) * Mathf.Rad2Deg, Space.Self);
            last = s;
        }
        static IEnumerator Express(float s0, float v0, float v1, float sec)
        {
            float puff = 0;
            for (float t = 0; t <= sec; t += Time.deltaTime)
            {
                float s = s0 + v0 * t + .5f * (v1 - v0) / sec * t * t;
                Park(s);
                if (train && s > Line().railFace - 1 && (puff += Time.deltaTime) > .08f)
                {
                    puff = 0;
                    Fx.Smoke(train.transform.TransformPoint(0, 3.7f, 2.3f), 1, .7f);
                }
                yield return null;
            }
        }

        // ---- measuring the train against its rails ------------------------------------------------------------------
        static readonly RaycastHit[] hits = new RaycastHit[32];
        /// <summary>The top of whatever is highest straight below a point (ignoring the train and triggers).</summary>
        static float Top(Vector3 p, out string what)
        {
            what = "-";
            int n = Physics.RaycastNonAlloc(p + Vector3.up * 3, Vector3.down, hits, 8, ~0, QueryTriggerInteraction.Ignore);
            float y = -1e9f;
            for (int i = 0; i < n; i++)
            {
                if (train && hits[i].transform.IsChildOf(train.transform)) continue;
                if (hits[i].point.y > y)
                {
                    y = hits[i].point.y;
                    what = hits[i].transform.name;
                }
            }
            return y;
        }
        static void RailCheck()
        {
            var L = Line();
            if (L == null)
            {
                Debug.Log("BEETS railcheck no line");
                return;
            }
            Debug.Log($"BEETS railcheck line N {L.N} face {L.railFace} dark {L.railDark} end {L.railEnd} length {L.Length:0.0}");
            // 1) the rail mesh: scan across the line at each station, find the two rail heads (the highest narrow bumps)
            for (float s = L.railFace - 2; s <= L.railEnd - .5f; s += 4)
            {
                Vector3 a = L.At(s), l = L.Left(s);
                var tops = new List<(float o, float y)>();
                string what = "-";
                for (float o = -1.6f; o <= 1.6f; o += .01f)
                {
                    float y = Top(a + l * o, out var w);
                    if (Mathf.Abs(o) < .02f) what = w;
                    tops.Add((o, y));
                }
                float ymax = tops.Max(q => q.y);
                var head = tops.Where(q => q.y > ymax - .025f).ToList();
                var lft = head.Where(q => q.o > 0).ToList();
                var rgt = head.Where(q => q.o < 0).ToList();
                float cl = lft.Count > 0 ? lft.Average(q => q.o) : float.NaN, cr = rgt.Count > 0 ? rgt.Average(q => q.o) : float.NaN;
                Debug.Log($"BEETS railcheck rails s {s:0.0} path {a:0.00} heads left {cl:+0.00;-0.00} right {cr:+0.00;-0.00} centre {(cl + cr) / 2:+0.000;-0.000} " +
                          $"gauge {cl - cr:0.000} head y-path {ymax - a.y:+0.000;-0.000} under {what}");
            }
            // 2) the train as the arrival poses it: each wheel's centre against the line, and its tread against the rail top
            Park(L.railFace);
            if (!train) return;
            Debug.Log($"BEETS railcheck train {train.name} scale {train.transform.lossyScale:0.000} parts {string.Join(",", train.GetComponentsInChildren<Transform>().Select(t => t.name + t.localPosition.ToString("0.00")))}");
            foreach (var r in train.GetComponentsInChildren<Renderer>())
                Debug.Log($"BEETS railcheck renderer {r.name} static {r.isPartOfStaticBatch} enabled {r.enabled} bounds {r.bounds.center:0.00} {r.bounds.size:0.00}");
            for (float s = L.railFace; s <= L.railEnd; s += 6)
            {
                Park(s);
                var sb = new System.Text.StringBuilder();
                foreach (var w in wheels.OrderBy(w => w.name))
                {
                    Vector3 c = w.position;
                    float ws = L.Nearest(c, s - 12, s + 2);
                    Vector3 q = L.At(ws);
                    float side = Vector3.Dot(c - q, L.Left(ws)), r = w.name == "Wheel3" || w.name == "Wheel4" ? .42f : .55f;
                    sb.Append($" {w.name} side {side:+0.000;-0.000} tread-rail {c.y - r - q.y:+0.000;-0.000}");
                }
                var body = train.GetComponentsInChildren<Renderer>().First().bounds.center;
                float bs = L.Nearest(body, s - 12, s + 2);
                Debug.Log($"BEETS railcheck train s {s:0.0} body side {Vector3.Dot(body - L.At(bs), L.Left(bs)):+0.000;-0.000}{sb}");
            }
            Object.Destroy(train);
        }
    }
}
