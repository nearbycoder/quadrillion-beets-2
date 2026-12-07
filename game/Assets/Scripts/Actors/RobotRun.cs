using System.Collections.Generic;
using UnityEngine;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;

namespace Beets
{
    /// <summary>
    /// Lane AB: ticks every enabled robot in one loop, just after the scripts' Update (where each robot's own Update ran
    /// before; coroutines such as the test bot still come after). The stats a robot asks for every frame (its zone's
    /// harvest and speed bonus, its move stat, the overclock, box sizes) are worked out here once a frame instead of
    /// a few dictionary lookups per robot, and each robot's root pose is read once up front so keeping apart needs no
    /// engine calls. A static class on the player loop (like PhysIdle): no scene object.
    /// </summary>
    public static class RobotRun
    {
        static readonly List<Robot> on = new List<Robot>();
        public static void Add(Robot r)
        {
            if (!on.Contains(r)) on.Add(r);
        }
        public static void Remove(Robot r) => on.Remove(r);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                if (loop.subSystemList[i].type != typeof(Update)) continue;
                var subs = new List<PlayerLoopSystem>(loop.subSystemList[i].subSystemList);
                int k = subs.FindIndex(s => s.type == typeof(Update.ScriptRunBehaviourUpdate));
                subs.Insert(k < 0 ? subs.Count : k + 1, new PlayerLoopSystem { type = typeof(RobotRun), updateDelegate = Step });
                loop.subSystemList[i].subSystemList = subs.ToArray();
            }
            PlayerLoop.SetPlayerLoop(loop);
        }

        // ---- shared once a frame ------------------------------------------------------------------
        public static Vector3 PlayerPos { get; private set; }
        public static float Overclock { get; private set; }
        public static float BeaconBoost { get; private set; }
        public static int CollectorBox { get; private set; }
        public static int DroneBox { get; private set; }
        public static int HaulCap { get; private set; }
        static readonly float[] move = new float[4];
        static readonly float[] harvest = new float[16], speed = new float[16];
        static readonly int[] harvestF = new int[16], speedF = new int[16];
        static int frame = -1;
        static Vector3 camPos;
        static float seen2;
        static Camera cam;
        static LayerCull cull;

        public static float Move(RobotType t) => move[(int)t];
        /// <summary>Game.Bonus("harvest", zone), asked by every robot every frame: once per zone a frame.</summary>
        public static float Harvest(int zone)
        {
            if (zone < 0 || zone >= harvest.Length) return Game.I.Bonus("harvest", zone);
            if (harvestF[zone] != frame)
            {
                harvestF[zone] = frame;
                harvest[zone] = Game.I.Bonus("harvest", zone);
            }
            return harvest[zone];
        }
        public static float Speed(int zone)
        {
            if (zone < 0 || zone >= speed.Length) return Game.I.Bonus("speed", zone);
            if (speedF[zone] != frame)
            {
                speedF[zone] = frame;
                speed[zone] = Game.I.Bonus("speed", zone);
            }
            return speed[zone];
        }
        /// <summary>Within the robots' draw distance of the camera (their layer is culled past it): wheels and rotors turn.</summary>
        public static bool Seen(Vector3 p) => (p - camPos).sqrMagnitude < seen2;

        static void Shared(Game G)
        {
            frame = Time.frameCount;
            PlayerPos = G.Player.transform.position;
            Overclock = Pickups.Overclock;
            BeaconBoost = (1 + G.Stat("bboost") / 100) * (G.Ability("Beacon") ? 2 : 1);
            CollectorBox = G.Count("cbox");
            DroneBox = G.Count("dbox");
            HaulCap = G.Count("hcap");
            move[(int)RobotType.Plucker] = G.Stat("pmove");
            move[(int)RobotType.Collector] = G.Stat("cmove");
            move[(int)RobotType.Hauler] = G.Stat("hmove");
            move[(int)RobotType.Drone] = G.Stat("dmove");
            var c = Camera.main;
            if (c != cam)
            {
                cam = c;
                cull = c ? c.GetComponent<LayerCull>() : null;
            }
            camPos = c ? c.transform.position : PlayerPos;
            float d = cull && cull.distances != null && cull.distances.Length > 9 && cull.distances[9] > 0 ? cull.distances[9] + 15 : 1e5f;
            seen2 = d * d;
        }

        static void Step()
        {
            if (on.Count == 0) return;
            long t0 = CpuProbe.Now;
            Nav.SearchesLeft = 2; // refilled each frame so robots take turns
            var G = Game.I;
            if (G == null || G.Paused || !G.Player) return;
            Shared(G);
            float dt = Mathf.Min(Time.deltaTime, .05f);
            var all = Robot.All;
            for (int i = 0; i < all.Count; i++)
            {
                var r = all[i];
                if (r) r.tr.GetPositionAndRotation(out r.P, out r.R);
            }
            for (int i = 0; i < on.Count; i++)
            {
                var r = on[i];
                if (r) r.Tick(dt);
            }
            CpuProbe.Add(CpuProbe.Robots, t0);
        }
    }
}
