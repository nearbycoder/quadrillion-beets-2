using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Beets
{
    /// <summary>
    /// Lane RL / TR2-A: the Beet Express's line for the arrival (meta.json "rail", from world.py) and how the train is set on
    /// it. Shared by Scenes.ArrivalBody and the trailer's dev commands, so what is checked in a test is what the game plays.
    /// A static class, not a MonoBehaviour.
    /// </summary>
    public static class RailLine
    {
        /// <summary>Where the train's front axle goes, every railStep metres, from inside the tunnel under the Frostbeet Peaks to
        /// the end of the rails (y the rail top), then off the end through the garden wall into the wreck (y the ground).
        /// Distances are metres along it from its start.</summary>
        [Serializable]
        public class Path
        {
            public float[] rail;
            public float railFace, railDark, railEnd, railStep = .5f;
            public int N => rail == null ? 0 : rail.Length / 3;
            public float Length => (N - 1) * railStep;
            Vector3 Pt(int i) => new Vector3(rail[i * 3], rail[i * 3 + 1], rail[i * 3 + 2]);
            public Vector3 At(float s)
            {
                float u = Mathf.Clamp(s / railStep, 0, N - 1.0001f);
                int i = (int)u;
                return Vector3.Lerp(Pt(i), Pt(i + 1), u - i);
            }
            public Vector3 Left(float s) => Vector3.Cross(Flat(At(s + 1) - At(s - 1)), Vector3.up);
            /// <summary>The arc length of the point of the line nearest p (on the ground plane), searched between lo and hi.</summary>
            public float Nearest(Vector3 p, float lo = 0, float hi = 1e9f)
            {
                float best = 1e9f, bs = lo;
                for (float s = Mathf.Max(0, lo); s <= Mathf.Min(Length, hi); s += .05f)
                {
                    Vector3 q = At(s) - p;
                    float d = q.x * q.x + q.z * q.z;
                    if (d < best)
                    {
                        best = d;
                        bs = s;
                    }
                }
                return bs;
            }
        }

        static Vector3 Flat(Vector3 v)
        {
            v.y = 0;
            return v.sqrMagnitude < 1e-4f ? Vector3.forward : v.normalized;
        }

        /// <summary>The line, or (world data from before it had one) a straight run in over the ground, as the scene was.</summary>
        public static Path Load(Vector3 cp, Vector3 dir)
        {
            var t = Resources.Load<TextAsset>("World/meta");
            var r = t ? JsonUtility.FromJson<Path>(t.text) : null;
            if (r != null && r.N > 40) return r;
            var pts = new List<float>();
            for (float s = -64; s <= 1.46f; s += .5f)
            {
                var p = Game.I.W.OnGround((cp + dir * s).x, (cp + dir * s).z);
                pts.AddRange(new[] { p.x, p.y, p.z });
            }
            return new Path { rail = pts.ToArray(), railFace = 18, railDark = 18, railEnd = 99 };
        }

        /// <summary>Train (town.py): the front axle is 1.45 m ahead of its origin, the engine's back axle 0.95 m behind it,
        /// the carriage's axles 4.45 and 8.05 m behind it.</summary>
        public const float Front = 1.45f, Engine = 2.4f, CarFront = 5.9f, Axles = 9.5f;

        /// <summary>The Beet Express for the arrival: a copy of the stations' Train (wheels that turn), without colliders. Its
        /// carriage's wheels are moved under the Carriage part, so the carriage can follow the curve on its own (Pose).</summary>
        public static GameObject MakeTrain(Transform crashed)
        {
            var model = Object.FindObjectsByType<Station>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(st => st.train).FirstOrDefault(tr => tr);
            GameObject train = null;
            if (Refs.I && Refs.I.prefabs.Exists(p => p && p.name == "Train")) train = Refs.Make("Train", Vector3.zero);
            else if (model) train = Object.Instantiate(model.gameObject);
            else if (crashed) train = Object.Instantiate(crashed.gameObject);
            if (!train) return null;
            foreach (var c in train.GetComponentsInChildren<Collider>()) Object.Destroy(c);
            var car = train.transform.Find("Carriage");
            if (car)
                foreach (var n in new[] { "Wheel3", "Wheel4" })
                {
                    var w = train.transform.Find(n);
                    if (w) w.SetParent(car, true);
                }
            train.SetActive(true);
            return train;
        }

        /// <summary>Sets the train on the line with its front axle s metres along it: the engine on its own two end axles, and
        /// the carriage (if the model has one) on its own, so on the bend every wheel stays on the rails. TR2-A: the train
        /// was one rigid body laid on the chord from its front to its last axle; round the 22 m bend that put the middle of
        /// it up to half a metre inside the curve, off the rails.</summary>
        public static void Pose(Transform train, Path line, float s)
        {
            var car = train.Find("Carriage");
            Vector3 a = line.At(s), b = line.At(s - (car ? Engine : Axles)), f = (a - b).normalized;
            train.SetPositionAndRotation(a - f * Front, Quaternion.LookRotation(f));
            if (!car) return;
            Vector3 c = line.At(s - CarFront), d = line.At(s - Axles);
            car.SetPositionAndRotation(c, Quaternion.LookRotation((c - d).normalized));
        }
    }
}
