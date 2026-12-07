using System.Collections.Generic;
using UnityEngine;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;

namespace Beets
{
    /// <summary>
    /// Lane R: steps PhysX only while a crate is moving. Crates are the game's only rigidbodies; everything else (the
    /// player's CharacterController, raycasts and overlaps) needs collider poses, not a simulation. With no crate awake,
    /// each fixed step only syncs moved colliders (bobbing targets, windmill blades, pickups) for the queries.
    /// Why: a PhysX step hands its work to the job workers and waits for them. That costs ~0.2 ms a frame normally, but on
    /// a busy machine the wait stretched single steps to 50-240 ms (lane Q's "slow FixedUpdate" bursts); with nothing
    /// to simulate there is nothing to wait for. Sleeping crates stay asleep either way (PhysX doesn't wake a body for a
    /// moved static collider), and anything that wakes one (Release, Spawn, AddForce) steps physics from the next step.
    /// </summary>
    public static class PhysIdle
    {
        /// <summary>Off: Unity steps physics every fixed step as before (harness A/B: `-physprobe -physidleab`).</summary>
        public static bool On = true;
        public static bool Idle { get; private set; }

        // before the scene, so harness hooks added after it (PhysProbe's timer) wrap this one
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            for (int i = 0; i < loop.subSystemList.Length; i++)
            {
                if (loop.subSystemList[i].type != typeof(FixedUpdate)) continue;
                var subs = new List<PlayerLoopSystem>(loop.subSystemList[i].subSystemList);
                subs.Insert(0, new PlayerLoopSystem { type = typeof(PhysIdle), updateDelegate = Step });
                loop.subSystemList[i].subSystemList = subs.ToArray();
            }
            PlayerLoop.SetPlayerLoop(loop);
        }

        static void Step()
        {
            bool idle = On && !Moving();
            if (idle != Idle)
            {
                Idle = idle;
                Physics.simulationMode = idle ? SimulationMode.Script : SimulationMode.FixedUpdate;
            }
            if (idle) Physics.SyncTransforms();
        }

        // lane AB: it asked every crate here, every step (four engine calls each; a long game piles up hundreds of crates)
        static bool Moving() => Crate.AnyAwake();
    }
}
