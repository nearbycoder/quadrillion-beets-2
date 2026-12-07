using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane TR: set pieces for the sequel's trailer, for "at" lines in a film block (AutoTest "tr ..."). The story's own
    /// moments (the bridge, the Beetaloo waking, the party) are restaged here, without their cutscene camera, so the
    /// trailer's camera can film them from anywhere. Nothing here runs in the game itself.
    ///
    ///   tr bridge k                     the Storm Bridge, sunk (0) or up (1)
    ///   tr rise seconds                 the bridge heaves up out of the sea
    ///   tr strike x y z [r g b] [big]   lightning from the sky
    ///   tr sky x y z n seconds          n far strikes round a point, over some seconds
    ///   tr stones [gap]                 a strike on every Thunder Stone in turn, then all at once
    ///   tr wake                         every Thunder Stone lit
    ///   tr flicker seconds              the dead Beetaloo sputters, red and cyan
    ///   tr glow seconds [peak]                the Beetaloo wakes from the bottom up, red to gold, and its light column stands
    ///   tr lit k [x]                     the Beetaloo glowing gold (or not), at once
    ///   tr wave                         a wave of light rolls out from the Beetaloo over the island
    ///   tr party x z yaw [back]         everyone dances round a point, facing yaw; "back" stands the tall Mandrake Mother
    ///                                   behind the others instead of in the line (lane P2: up close she hid half the cast)
    ///   tr fireworks x z seconds [h0 h1 [r0 r1]]  fireworks over a point, bursting h0-h1 m up (22-34), shells r0-r1 m (10-14)
    ///   tr suck x z radius speed tx ty tz   every beet within reach flies to a point, the near ones first
    ///   tr hello id                     a character waves
    ///   tr npc id x z yaw               put a character somewhere
    ///   tr train id seconds             the Beet Rail train rolls into a station
    ///   tr npcs                         log where everyone is
    ///   tr nobots x z radius            working robots near a point leave the shot (a busy save's robots wander through
    ///                                   close-ups: lane P2, the MANDRAKES! shot)
    ///   tr fill x h z range power [r g b]   a soft, shadowless light h metres above the ground, for faces (lane P2: the
    ///                                   dusk party stood in the Beetaloo's shade)
    ///   tr hours from to seconds        a time-lapse: the time of day runs smoothly from one hour to another (an "hour"
    ///                                   line every 0.1 s stepped the shadows and the light ten times a second)
    /// </summary>
    public static class Trailer
    {
        static readonly Color gold = new Color(1, .78f, .3f), cyan = new Color(.55f, .9f, 1);
        static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
        static Game G => Game.I;
        static Vector3 Ground(float x, float z) => G.W.OnGround(x, z);

        public static void Cmd(MonoBehaviour host, string[] a)
        {
            switch (a[1])
            {
            case "bridge":
                StormBridge.Pose(F(a[2]));
                break;
            case "rise":
                host.StartCoroutine(StormBridge.Rise(F(a[2])));
                break;
            case "strike":
            {
                var c = a.Length > 7 ? new Color(F(a[5]), F(a[6]), F(a[7])) : cyan;
                Strike(new Vector3(F(a[2]), F(a[3]), F(a[4])), c, a.Length > 8 ? F(a[8]) : 1);
                break;
            }
            case "sky":
                host.StartCoroutine(Sky(new Vector3(F(a[2]), F(a[3]), F(a[4])), (int)F(a[5]), F(a[6])));
                break;
            case "stones":
                host.StartCoroutine(Stones(a.Length > 2 ? F(a[2]) : .24f));
                break;
            case "wake":
                for (int i = 0; i < 8; i++) G.Flags.Add("stone" + i);
                foreach (var i in Object.FindObjectsByType<Interactable>(FindObjectsInactive.Include, FindObjectsSortMode.None)) i.Refresh();
                break;
            case "flicker":
                host.StartCoroutine(Flicker(F(a[2])));
                break;
            case "glow":
                host.StartCoroutine(Glow(F(a[2]), a.Length > 3 ? F(a[3]) : .45f));
                break;
            case "lit":
                if (Loo) Cine.Glow(Loo, gold * (a.Length > 3 ? F(a[3]) : 1.2f), F(a[2]));
                break;
            case "wave":
                host.StartCoroutine(Wave());
                break;
            case "party":
                Party(Ground(F(a[2]), F(a[3])), F(a[4]), a.Length > 5 && a[5] == "back");
                break;
            case "fireworks":
                host.StartCoroutine(Fireworks(Ground(F(a[2]), F(a[3])), F(a[4]), a.Length > 6 ? F(a[5]) : 22, a.Length > 6 ? F(a[6]) : 34,
                                              a.Length > 8 ? F(a[7]) : 10, a.Length > 8 ? F(a[8]) : 14));
                break;
            case "suck":
                host.StartCoroutine(Suck(Ground(F(a[2]), F(a[3])), F(a[4]), F(a[5]), new Vector3(F(a[6]), F(a[7]), F(a[8]))));
                break;
            case "hello":
                foreach (var n in Npc.All.Where(n => n.id == a[2]))
                    typeof(Npc).GetField("wave", BindingFlags.NonPublic | BindingFlags.Instance)?.SetValue(n, 0f);
                break;
            case "npc":
            {
                var n = Npc.All.Find(x => x.id == a[2]);
                if (!n) break;
                n.gameObject.SetActive(true);
                // Put, with the new spot as home: Npc keeps its feet at home's height and turns to its own yaw each frame,
                // so moving only the transform left them facing the old way at the old height
                var at = Ground(F(a[3]), F(a[4]));
                typeof(Npc).GetField("home", BindingFlags.NonPublic | BindingFlags.Instance)?.SetValue(n, at);
                n.Put(at, F(a[5]));
                Debug.Log($"BEETS npc {n.id} put at {at:0.00} yaw {F(a[5]):0}");
                break;
            }
            case "train": // id seconds: the Beet Rail train rolls into a station
                host.StartCoroutine(Train((int)F(a[2]), F(a[3])));
                break;
            case "hours":
                host.StartCoroutine(Hours(F(a[2]), F(a[3]), F(a[4])));
                break;
            case "nobots":
            {
                Vector2 c = new Vector2(F(a[2]), F(a[3]));
                float r = F(a[4]);
                int n = 0;
                foreach (var b in Robot.All)
                    if (b.gameObject.activeSelf && (new Vector2(b.transform.position.x, b.transform.position.z) - c).sqrMagnitude < r * r)
                    {
                        b.gameObject.SetActive(false);
                        n++;
                    }
                Debug.Log($"BEETS nobots {n} robots hidden within {r:0} m of {c}");
                break;
            }
            case "fill":
            {
                var l = new GameObject("Trailer fill").AddComponent<Light>();
                l.type = LightType.Point;
                l.transform.position = Ground(F(a[2]), F(a[4])) + Vector3.up * F(a[3]);
                l.range = F(a[5]);
                l.intensity = F(a[6]);
                l.color = a.Length > 9 ? new Color(F(a[7]), F(a[8]), F(a[9])) : new Color(1, .82f, .66f);
                l.shadows = LightShadows.None;
                l.renderMode = LightRenderMode.ForcePixel;
                Film.extras.Add(l.gameObject);
                break;
            }
            case "npcs":
                foreach (var n in Npc.All) Debug.Log($"BEETS npc {n.id} at {n.transform.position:0.00} yaw {n.transform.eulerAngles.y:0} active {n.gameObject.activeInHierarchy} head {n.Head:0.00} scale {n.transform.lossyScale.y:0.00}");
                foreach (var s in Object.FindObjectsByType<StandingStone>(FindObjectsSortMode.None)) Debug.Log($"BEETS stone {s.id} at {s.transform.position:0.0}");
                if (Loo) Debug.Log($"BEETS beetaloo at {Box.center:0.0} size {Box.size:0.0}");
                foreach (var s in Station.All) Debug.Log($"BEETS station {s.id} zone {s.zone} at {s.transform.position:0.0} yaw {s.transform.eulerAngles.y:0} train {(s.train ? s.train.position.ToString("0.0") : "-")}");
                if (StormBridge.Any) Debug.Log($"BEETS bridge {StormBridge.Start0:0.0} to {StormBridge.End0:0.0}");
                break;
            }
        }

        // ---- lightning ------------------------------------------------------------------------------------------------
        static void Strike(Vector3 at, Color c, float big)
        {
            Vector3 sky = at + new Vector3(Random.Range(-9f, 9f), 60, Random.Range(-9f, 9f));
            Cine.Bolt(sky, at, c, .5f, .34f * big);
            Cine.Bolt(sky, at, Color.white, .3f, .14f * big);
            Sfx.Play("boom", .6f, at);
            Fx.Sparkle(at, c, 26, 3.2f);
            Film.Shake(.25f * big);
        }
        static IEnumerator Sky(Vector3 c, int n, float sec)
        {
            for (int i = 0; i < n; i++)
            {
                Vector3 a = c + new Vector3(Random.Range(-40f, 40f), 0, Random.Range(-40f, 40f));
                Cine.Bolt(a + new Vector3(Random.Range(-12f, 12f), 70, Random.Range(-12f, 12f)), a, i % 3 == 0 ? Color.white : cyan, .35f, .5f);
                Sfx.Play("boom", .3f, a, .5f);
                yield return new WaitForSeconds(sec / n * Random.Range(.5f, 1.5f));
            }
        }
        static IEnumerator Stones(float gap)
        {
            var st = Object.FindObjectsByType<StandingStone>(FindObjectsSortMode.None);
            Vector3 c = st.Aggregate(Vector3.zero, (s, x) => s + x.transform.position) / Mathf.Max(1, st.Length);
            System.Array.Sort(st, (p, q) => Mathf.Atan2(p.transform.position.z - c.z, p.transform.position.x - c.x)
                                            .CompareTo(Mathf.Atan2(q.transform.position.z - c.z, q.transform.position.x - c.x)));
            foreach (var s in st)
            {
                Strike(s.transform.position + Vector3.up * 3, cyan, .8f);
                Fx.Wake(s.transform.position, new Color(.7f, .45f, 1));
                yield return new WaitForSeconds(gap);
            }
            yield return new WaitForSeconds(gap);
            foreach (var s in st) Strike(s.transform.position + Vector3.up * 3, Color.white, 1.3f);
            Film.Shake(.8f);
        }

        // ---- the Beetaloo ---------------------------------------------------------------------------------------------
        static Transform Loo => Scenes.Find("Beetaloo");
        static Bounds Box
        {
            get {
                var t = Loo;
                if (!t) return new Bounds(Game.Beetaloo + Vector3.up * 14, new Vector3(26, 30, 26));
                var rs = t.GetComponentsInChildren<Renderer>();
                var b = rs[0].bounds;
                foreach (var r in rs) b.Encapsulate(r.bounds);
                return b;
            }
        }
        static IEnumerator Hours(float from, float to, float sec)
        {
            for (float t = 0; t < sec; t += Time.deltaTime)
            {
                DayNight.Set(Mathf.Lerp(from, to, t / sec));
                yield return null;
            }
            DayNight.Set(to);
        }
        static IEnumerator Flicker(float sec)
        {
            var bt = Loo;
            var bb = Box;
            Vector3 top = new Vector3(bb.center.x, bb.max.y, bb.center.z);
            float next = .3f;
            for (float t = 0; t < sec; t += Time.deltaTime)
            {
                float k = Mathf.PerlinNoise(t * 9, 3) > .62f ? Mathf.PerlinNoise(t * 31, 7) : 0;
                if (bt) Cine.Glow(bt, Color.Lerp(new Color(1, .2f, .25f), cyan, Mathf.PerlinNoise(t * 2, 1)) * 2, k * .8f);
                if (t > next)
                {
                    next = t + Random.Range(.9f, 1.8f);
                    Cine.Bolt(top + new Vector3(Random.Range(-20f, 20f), 45, Random.Range(-20f, 20f)), top + Vector3.up * Random.Range(-6f, 4f), cyan, .35f, .4f);
                    Sfx.Play("boom", .25f, top, .5f);
                }
                yield return null;
            }
            if (bt) Cine.Glow(bt, Color.black, 0);
        }
        static IEnumerator Glow(float sec, float peak)
        {
            var bt = Loo;
            var bb = Box;
            Vector3 bc = bb.center, foot = new Vector3(bc.x, bb.min.y, bc.z);
            float tall = bb.size.y, wide = Mathf.Max(bb.extents.x, bb.extents.z);
            for (float t = 0, next = 0; t < sec; t += Time.deltaTime)
            {
                float k = t / sec;
                if (bt) Cine.Glow(bt, Color.Lerp(new Color(1, .2f, .25f), gold, k) * 1.6f, Mathf.Min(1, k * 1.4f) * peak);
                if (t > next)
                {
                    next += sec / 10;
                    var r = Cine.Light(foot + Vector3.up * tall * k * .9f, wide * 1.05f, tall * .1f, Color.Lerp(new Color(1, .25f, .3f), gold, k), .6f);
                    r.life = 5;
                    Sfx.Play("zap", .3f, bc, .6f + k);
                }
                Film.Shake(k * .2f);
                yield return null;
            }
            Cine.Light(foot, wide * .45f, 140, gold, 1).life = 30;
            Strike(new Vector3(bc.x, bb.max.y, bc.z), gold, 1.5f);
            G.Flags.Add("lights");
        }
        static IEnumerator Wave()
        {
            Vector3 bc = Box.center;
            var spots = new List<Vector3>();
            foreach (var x in Object.FindObjectsByType<Interactable>(FindObjectsSortMode.None))
                if (x is Gate || x is StandingStone || x is Npc || x is SellChute || VoltPylonLike(x)) spots.Add(x.transform.position);
            spots.Sort((p, q) => (p - bc).sqrMagnitude.CompareTo((q - bc).sqrMagnitude));
            float t = 0;
            foreach (var p in spots)
            {
                float at = (p - bc).magnitude / 140;
                while (t < at)
                {
                    t += Time.deltaTime;
                    yield return null;
                }
                Cine.Light(p, 1.3f, 45, gold, .85f).life = 7;
                Fx.Sparkle(p + Vector3.up * 2, gold, 8, 2);
            }
        }
        static bool VoltPylonLike(Interactable x) => x.GetType().Name.Contains("Pylon");

        // ---- the party ------------------------------------------------------------------------------------------------
        static void Party(Vector3 pc, float yaw, bool back = false)
        {
            typeof(Scenes).GetProperty("Party", BindingFlags.Public | BindingFlags.Static)?.GetSetMethod(true)?.Invoke(null, new object[] { true });
            Vector3 face = Quaternion.Euler(0, yaw, 0) * Vector3.forward, right = Vector3.Cross(Vector3.up, face);
            int slot = 0, line = back ? 8 : 9;
            foreach (var id in new[] { "dj", "bolt", "trix", "mayor", "tilly", "prof", "mother", "captain", "sven", "dusty" })
            {
                var n = Npc.All.Find(x => x.id == id && x.gameObject.activeSelf) ?? Npc.All.Find(x => x.id == id);
                if (!n) continue;
                n.gameObject.SetActive(true);
                Vector3 at = id == "dj"               ? pc - face * 3.5f
                             : back && id == "mother" ? pc - face * 2.8f - right * 2.2f
                                                      : pc + Quaternion.Euler(0, (slot++ - (line - 1) * .5f) * (back ? 23 : 21), 0) * face * 4.2f;
                n.Dance(G.W.OnGround(at.x, at.z));
            }
        }
        static IEnumerator Fireworks(Vector3 c, float sec, float h0, float h1, float r0, float r1)
        {
            Color[] cols = { new Color(1, .3f, .5f), new Color(.4f, .9f, 1), new Color(1, .85f, .3f), new Color(.6f, 1, .4f), new Color(.85f, .5f, 1) };
            for (float t0 = Time.time; Time.time - t0 < sec;)
            {
                Vector3 a = c + new Vector3(Random.Range(-25f, 25f), 0, Random.Range(-25f, 25f)), b = a + new Vector3(Random.Range(-4f, 4f), Random.Range(h0, h1), Random.Range(-4f, 4f));
                var col = cols[Random.Range(0, cols.Length)];
                for (float k = 0; k < 1; k += Time.deltaTime / .8f)
                {
                    Fx.Sparkle(Vector3.Lerp(a, b, 1 - (1 - k) * (1 - k)), Color.Lerp(col, Color.white, .6f), 3, .3f);
                    yield return null;
                }
                // lane P2: no Fx.Burst here: its halos are laid flat for the ground, so in the sky they showed as hard rings
                // (portals, not fireworks). Sparkles alone were specks from 70 m, so Fx.Shell's big stars carry the burst
                Fx.Shell(b, col, Random.Range(r0, r1));
                Fx.Sparkle(b, Color.white, 30, 5);
                Sfx.Play("pop", .5f, b, Random.Range(.7f, 1.1f));
                yield return new WaitForSeconds(Random.Range(.05f, .3f));
            }
        }

        // ---- the Beet Rail --------------------------------------------------------------------------------------------
        static IEnumerator Train(int id, float sec)
        {
            var s = Station.All.Find(x => x.id == id);
            if (!s || !s.train) yield break;
            var roll = typeof(Station).GetMethod("Roll", BindingFlags.NonPublic | BindingFlags.Instance);
            s.train.gameObject.SetActive(true);
            Sfx.Play("train_arrive", 1, s.transform.position);
            for (float t = 0; t < 1; t += Time.deltaTime / sec)
            {
                float k = 1 - (1 - t) * (1 - t) * (1 - t);
                roll?.Invoke(s, new object[] { Vector3.right * Mathf.Lerp(-60, 0, k) });
                yield return null;
            }
            roll.Invoke(s, new object[] { Vector3.zero });
            Sfx.Play("train_whistle", .8f, s.train.position);
        }

        // ---- a whole field, airborne ----------------------------------------------------------------------------------
        static IEnumerator Suck(Vector3 c, float r, float speed, Vector3 to)
        {
            var B = G.Beets;
            var tgt = new GameObject("Trailer suck").transform;
            tgt.position = to;
            var ids = new List<int>();
            for (int i = 0; i < B.N; i++)
                if (B.State[i] != BeetState.Gone && B.Shown(i) && new Vector2(B.Pos[i].x - c.x, B.Pos[i].z - c.z).sqrMagnitude < r * r) ids.Add(i);
            ids.Sort((p, q) => (B.Pos[p] - to).sqrMagnitude.CompareTo((B.Pos[q] - to).sqrMagnitude));
            float d0 = ids.Count > 0 ? (B.Pos[ids[0]] - to).magnitude : 0, t = 0, pop = 0;
            foreach (int i in ids)
            {
                while ((B.Pos[i] - to).magnitude - d0 > t * speed)
                {
                    yield return null;
                    t += Time.deltaTime;
                }
                B.Home(i, tgt);
                if (t > pop)
                {
                    pop = t + .05f;
                    Fx.Dirt(B.Pos[i], 3);
                    Sfx.Play("pop", .35f, B.Pos[i], Random.Range(.8f, 1.4f));
                }
            }
        }
    }
}
