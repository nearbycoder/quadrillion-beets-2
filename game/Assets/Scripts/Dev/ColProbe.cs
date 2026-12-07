using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane X dev tool. "-colprobe" (with -shots and a "new" game): checks the convex colliders PhysX had to simplify
    /// ("partial hull will be used": Log, Snowman, Stalagmite1 since mesh compression, and older rocks/props).
    /// For each model: how far its visible mesh sticks out of the hull (where the player could walk into it), how far
    /// the hull reaches past the mesh (an invisible bump), then the player walks into a few of each from four sides,
    /// and beets in reach of each are counted with any that lie inside a hull (could not be harvested).
    /// Logs "BEETS colprobe ..." lines.
    /// </summary>
    public class ColProbe : MonoBehaviour
    {
        static readonly string[] Watch = { "Log", "Snowman", "Stalagmite1" };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-colprobe") < 0) return;
            new GameObject("ColProbe").AddComponent<ColProbe>();
        }

        IEnumerator Start()
        {
            while (Game.I == null || Game.I.InMenu || !Game.I.Player) yield return null;
            yield return new WaitForSeconds(2);
            var G = Game.I;
            var byName = new Dictionary<string, List<MeshCollider>>();
            foreach (var c in FindObjectsByType<MeshCollider>(FindObjectsSortMode.None))
            {
                if (!c.convex || !c.sharedMesh || !c.enabled) continue;
                string n = c.sharedMesh.name;
                if (!byName.TryGetValue(n, out var l)) byName[n] = l = new List<MeshCollider>();
                l.Add(c);
            }
            Physics.SyncTransforms();
            // 1. the hull against the mesh, per model (the first copy; they share a mesh, scale aside)
            foreach (var kv in byName)
            {
                var c = kv.Value[0];
                var mf = c.GetComponent<MeshFilter>();
                var vs = (mf && mf.sharedMesh ? mf.sharedMesh : c.sharedMesh).vertices;
                var t = c.transform;
                float outMax = 0, outSum = 0;
                int outN = 0;
                foreach (var v in vs)
                {
                    var p = t.TransformPoint(v);
                    float d = (Physics.ClosestPoint(p, c, t.position, t.rotation) - p).magnitude;
                    if (d > .02f) outN++;
                    outSum += d;
                    outMax = Mathf.Max(outMax, d);
                }
                // the hull past the mesh: from points on the hull's bounds pulled to the hull, how far to the nearest mesh vertex
                var hb = c.bounds;
                var rb = c.TryGetComponent<Renderer>(out var r) ? r.bounds : hb;
                bool watch = System.Array.IndexOf(Watch, kv.Key) >= 0;
                // the hull past the mesh (an invisible bump): rays from 200 directions at the hull and at the exact mesh
                float padMax = 0, padSum = 0;
                int padN = 0;
                if (watch)
                {
                    var exact = new GameObject("ColProbe exact") { layer = 2 };
                    exact.transform.SetPositionAndRotation(t.position, t.rotation);
                    exact.transform.localScale = t.lossyScale;
                    var ec = exact.AddComponent<MeshCollider>();
                    ec.sharedMesh = mf && mf.sharedMesh ? mf.sharedMesh : c.sharedMesh;
                    Physics.SyncTransforms();
                    var rnd = new System.Random(1);
                    float far = hb.extents.magnitude * 3;
                    for (int k = 0; k < 200; k++)
                    {
                        var dir = new Vector3((float)rnd.NextDouble() * 2 - 1, (float)rnd.NextDouble() * 1.2f - .2f, (float)rnd.NextDouble() * 2 - 1).normalized;
                        var o = hb.center + dir * far;
                        var ray = new Ray(o, -dir);
                        if (!c.Raycast(ray, out var hh, far * 2)) continue;
                        float pad = ec.Raycast(ray, out var he, far * 2) ? he.distance - hh.distance : 0;
                        padMax = Mathf.Max(padMax, pad);
                        padSum += pad;
                        padN++;
                    }
                    Destroy(exact);
                }
                if (watch || outMax > .1f)
                    Debug.Log($"BEETS colprobe hull {kv.Key} x{kv.Value.Count}: {vs.Length} verts, {outN} outside the hull by >2 cm, " +
                              $"max {outMax * 100:0} cm, mean {outSum / Mathf.Max(1, vs.Length) * 100:0.0} cm" +
                              (watch ? $"; hull past the mesh (rays {padN}): mean {padSum / Mathf.Max(1, padN) * 100:0} cm, max {padMax * 100:0} cm" : ""));
            }
            // 2. walk into them, 3. beets round them
            var P = G.Player;
            var cc = P.GetComponent<CharacterController>();
            In.Bot ??= new In.BotInput();
            var hits = new List<int>();
            foreach (var name in Watch)
            {
                if (!byName.TryGetValue(name, out var list)) { Debug.Log($"BEETS colprobe {name}: no convex collider"); continue; }
                int tested = 0;
                foreach (var c in list)
                {
                    if (tested >= 4) break;
                    var b = c.bounds;
                    if (b.center.y < -15 != (P.transform.position.y < -15) && b.center.y < -15)
                    {
                        // the cave: fine, Place puts us there
                    }
                    tested++;
                    var sb = new StringBuilder();
                    float worst = 0;
                    for (int k = 0; k < 4; k++)
                    {
                        float yaw = k * 90 + 20;
                        var dir = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
                        float back = Mathf.Max(b.extents.x, b.extents.z) + 3;
                        var start = b.center - dir * back;
                        start = G.W.OnGround(start.x, start.z);
                        if (start.y < -15 != b.center.y < -15) start.y = b.min.y + .1f; // in the cave the map height is the surface
                        P.Place(start, yaw);
                        In.Bot.move = new Vector2(0, 1);
                        float gapMin = 1e9f;
                        for (float s = 0; s < 2.5f; s += Time.deltaTime)
                        {
                            P.LookAt(new Vector3(b.center.x, P.cam.transform.position.y, b.center.z)); // keep heading at it
                            yield return null;
                            var pc = P.transform.position + cc.center;
                            gapMin = Mathf.Min(gapMin, (Physics.ClosestPoint(pc, c, c.transform.position, c.transform.rotation) - pc).magnitude - cc.radius);
                        }
                        In.Bot.move = Vector2.zero;
                        yield return null;
                        // how deep the player's capsule went into the visible mesh: mesh vertices inside the capsule
                        var mf = c.GetComponent<MeshFilter>();
                        var vs = (mf && mf.sharedMesh ? mf.sharedMesh : c.sharedMesh).vertices;
                        Vector3 pp = P.transform.position;
                        float rad = cc.radius, lo = pp.y + cc.center.y - cc.height * .5f, hi = pp.y + cc.center.y + cc.height * .5f;
                        float pen = 0;
                        foreach (var v in vs)
                        {
                            var w = c.transform.TransformPoint(v);
                            if (w.y < lo + .25f || w.y > hi) continue; // the step offset lets it climb low edges
                            float dd = new Vector2(w.x - pp.x, w.z - pp.z).magnitude;
                            pen = Mathf.Max(pen, rad - dd);
                        }
                        float moved = (new Vector2(pp.x - start.x, pp.z - start.z)).magnitude;
                        worst = Mathf.Max(worst, pen);
                        sb.Append($" [{yaw:0}: moved {moved:0.0} m, closest to the hull {gapMin * 100:0} cm, into mesh at the end {Mathf.Max(0, pen) * 100:0} cm, climbed {pp.y - start.y:0.00} m]");
                    }
                    // beets within 3 m of it, and any inside its hull
                    G.Beets.Query(b.center, Mathf.Max(b.extents.x, b.extents.z) + 3, BeetWorld.OnlyPlanted, hits);
                    int inside = 0;
                    foreach (int i in hits)
                    {
                        var p = G.Beets.Pos[i] + Vector3.up * .15f;
                        if ((Physics.ClosestPoint(p, c, c.transform.position, c.transform.rotation) - p).sqrMagnitude < 1e-6f) inside++;
                    }
                    Debug.Log($"BEETS colprobe walk {name} at {b.center:F1}: worst into mesh {Mathf.Max(0, worst) * 100:0} cm;{sb}; beets near {hits.Count}, inside the hull {inside}");
                }
            }
            Debug.Log("BEETS colprobe done");
        }
    }
}
