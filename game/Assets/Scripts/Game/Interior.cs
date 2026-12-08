using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Beets
{
    /// <summary>
    /// A room you walk into (the Shed) and the light inside it. Within its walls everything is lit by the room, not
    /// the open sky: warm light bounced off the boards by day, the lamps at night (Interior.hlsl, used by Prop.shader),
    /// and shiny things reflect the room (a reflection probe of it on High and Ultra). Sun and moonlight hang in the
    /// dusty air as beams through the skylights, windows and doors (RoomAir.shader marches the shadow map; Medium up),
    /// and at night light spills out of the doors. The room nearest the camera is the live one.
    /// </summary>
    public class Interior : MonoBehaviour
    {
        public Material air;
        /// <summary>Room space: origin on the floor at the centre. Half width and half depth to the middle of the walls,
        /// height to the ridge, and how far the roof falls per metre out from the ridge.</summary>
        public Vector3 size = new Vector3(6.95f, 8.78f, 9.95f);
        public float slope = 4 / 7f;
        public Vector3 probeAt = new Vector3(0, 2.4f, 0);
        /// <summary>What the walls and floor bounce back: warm wood.</summary>
        public Color wood = new Color(.62f, .42f, .26f);
        /// <summary>Night lights: (x, y, z, power) in room space. Lamps hanging inside, and a glow out of each door.</summary>
        public Vector4[] lamps = { new Vector4(0, 3.1f, -5, 2.2f), new Vector4(0, 3.1f, 5, 2.2f), new Vector4(0, 2.4f, 11.4f, 3.2f), new Vector4(0, 2.4f, -11.4f, 2.6f) };

        static readonly List<Interior> all = new List<Interior>();
        static Interior live;
        static int frame = -1;
        Renderer box;
        ReflectionProbe probe;
        int probeId = -1;
        float probeHour = -99, probeLit = -1;
        bool cube, taken;
        readonly List<Light> lights = new List<Light>();

        static readonly int w2l = Shader.PropertyToID("_BeetRoomW2L"), l2w = Shader.PropertyToID("_BeetRoomL2W"), sizeId = Shader.PropertyToID("_BeetRoomSize"),
                            onId = Shader.PropertyToID("_BeetRoomOn"), upId = Shader.PropertyToID("_BeetRoomUp"), sideId = Shader.PropertyToID("_BeetRoomSide"),
                            downId = Shader.PropertyToID("_BeetRoomDown"), reflId = Shader.PropertyToID("_BeetRoomRefl"), probeId_ = Shader.PropertyToID("_BeetRoomProbe"),
                            cubeId = Shader.PropertyToID("_BeetRoomCube"), airId = Shader.PropertyToID("_BeetRoomAir");

        void OnEnable() => all.Add(this);
        void OnDisable()
        {
            all.Remove(this);
            if (live == this)
            {
                live = null;
                Shader.SetGlobalVector(onId, Vector4.zero);
            }
        }

        void Start()
        {
            // the air: a box the size of the room, drawn from inside
            var g = GameObject.CreatePrimitive(PrimitiveType.Cube);
            g.name = "Room air";
            Destroy(g.GetComponent<Collider>());
            g.transform.SetParent(transform, false);
            var s = transform.lossyScale;
            g.transform.localPosition = new Vector3(0, size.y / 2, 0);
            g.transform.localScale = new Vector3(size.x * 2 / s.x, size.y / s.y, size.z * 2 / s.z);
            box = g.GetComponent<Renderer>();
            box.sharedMaterial = air;
            box.shadowCastingMode = ShadowCastingMode.Off;
            box.receiveShadows = false;
            box.lightProbeUsage = LightProbeUsage.Off;
            box.reflectionProbeUsage = ReflectionProbeUsage.Off;
            box.enabled = false;
            foreach (var p in lamps)
            {
                var l = new GameObject("Room light").AddComponent<Light>();
                l.transform.SetParent(transform, false);
                l.transform.position = Room(p);
                l.type = LightType.Point;
                l.color = new Color(1, .74f, .46f);
                l.range = 9;
                l.intensity = p.w;
                l.shadows = LightShadows.None;
                l.enabled = false;
                lights.Add(l);
            }
        }
        Vector3 Room(Vector3 p) => Pose().MultiplyPoint3x4(p);
        /// <summary>Room space to world: the building's place and turn, no scale (metres stay metres).</summary>
        Matrix4x4 Pose() => Matrix4x4.TRS(transform.position, transform.rotation, Vector3.one);

        void LateUpdate()
        {
            var cam = Camera.main;
            if (!cam) return;
            var c = cam.transform.position;
            if (frame != Time.frameCount)
            {
                frame = Time.frameCount;
                live = null;
                float best = 1e9f;
                foreach (var r in all)
                {
                    float d = (r.transform.position - c).sqrMagnitude;
                    if (d < best)
                    {
                        best = d;
                        live = r;
                    }
                }
            }
            float q = Shader.GetGlobalFloat("_BeetQ");
            bool small = Settings.Phone || Game.Web || Settings.MobileGpu, near = (transform.position - c).sqrMagnitude < 70 * 70;
            bool on = q >= 1 && !Env.Plain && near;
            float lit = Lamps.Lit;
            // night lights: warm pools inside and on the ground outside the doors
            for (int i = 0; i < lights.Count; i++)
            {
                var l = lights[i];
                l.enabled = on && lit > .01f;
                l.intensity = lamps[i].w * lit * (1 + Lamps.Flicker(i * 3.7f) * .05f);
            }
            if (live != this) return;

            var pose = Pose();
            Shader.SetGlobalMatrix(w2l, pose.inverse);
            Shader.SetGlobalMatrix(l2w, pose);
            Shader.SetGlobalVector(sizeId, new Vector4(size.x, size.y, size.z, slope));
            // what lights the room: the sky through the skylights, doors and windows, bounced warm off the wood;
            // the sunlit patches on the floor; and the lamps at night
            var sun = RenderSettings.sun;
            float sunK = sun ? sun.intensity * Mathf.Clamp01(-sun.transform.forward.y * 2) * (1 - DayNight.Night) : 0;
            Color sky = RenderSettings.ambientSkyColor.linear, side = RenderSettings.ambientEquatorColor.linear, gnd = RenderSettings.ambientGroundColor.linear;
            Color w = wood.linear, sc = sun ? sun.color.linear : Color.black;
            Color lamp = new Color(1, .62f, .32f) * lit;
            float dim = 1 - .55f * lit; // at night the lamps, not the sky, light the room
            Color up = sky * .5f * dim * Tint(w, .35f) + lamp * .12f;
            Color sd = side * .48f * dim * Tint(w, .5f) + sc * sunK * .05f * w + lamp * .2f;
            Color dn = gnd * .35f + sc * sunK * .13f * w + side * .2f * w + lamp * .1f;
            Shader.SetGlobalVector(upId, up);
            Shader.SetGlobalVector(sideId, sd);
            Shader.SetGlobalVector(downId, dn);
            Shader.SetGlobalVector(reflId, (sd * 1.2f + up * .6f + dn * .6f) * .6f);
            // a live mirror of the room on High and Ultra, retaken as the light changes
            cube = q >= 2 && !small && on;
            if (cube && !probe) MakeProbe();
            bool ready = false;
            if (probe)
            {
                probe.enabled = cube;
                if (cube)
                {
                    if (probeId >= 0 && probe.IsFinishedRendering(probeId))
                    {
                        probeId = -1;
                        taken = true;
                    }
                    float dh = Mathf.Abs(Mathf.DeltaAngle(DayNight.Shown * 15, probeHour * 15)) / 15;
                    if (probeId < 0 && (dh > .75f || Mathf.Abs(lit - probeLit) > .25f || probeHour < -50))
                    {
                        probeHour = DayNight.Shown;
                        probeLit = lit;
                        probe.timeSlicingMode = taken ? ReflectionProbeTimeSlicingMode.IndividualFaces : ReflectionProbeTimeSlicingMode.AllFacesAtOnce;
                        probeId = probe.RenderProbe();
                    }
                    ready = taken && probe.realtimeTexture;
                    if (ready) Shader.SetGlobalTexture(cubeId, probe.realtimeTexture);
                }
            }
            Shader.SetGlobalVector(probeId_, probeAt);
            Shader.SetGlobalVector(onId, new Vector4(on ? 1 : 0, ready ? 1 : 0, ready ? Mathf.Max(0, probe.realtimeTexture.mipmapCount - 2) : 0, lit));
            // the beams: computers from Medium up, while the sun or a bright moon casts shadows
            bool beams = on && !small && sun && sun.shadows != LightShadows.None && sun.intensity > .04f;
            box.enabled = beams;
            if (beams)
            {
                float moon = DayNight.Night;
                Shader.SetGlobalVector(airId, new Vector4(Mathf.Lerp(.11f, .055f, moon), q >= 3 ? 20 : q >= 2 ? 14 : 8, Mathf.Lerp(.6f, .4f, moon), 1));
            }
        }
        static Color Tint(Color w, float k) => Color.Lerp(Color.white, w * (1 / Mathf.Max(w.maxColorComponent, .01f)), k);

        void MakeProbe()
        {
            QualitySettings.realtimeReflectionProbes = true;
            var g = new GameObject("Room probe");
            g.transform.SetParent(transform, false);
            g.transform.position = Room(probeAt);
            probe = g.AddComponent<ReflectionProbe>();
            probe.mode = ReflectionProbeMode.Realtime;
            probe.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
            probe.timeSlicingMode = ReflectionProbeTimeSlicingMode.AllFacesAtOnce;
            probe.resolution = 128;
            probe.hdr = true;
            probe.size = new Vector3(size.x * 2, size.y, size.z * 2);
            probe.center = new Vector3(0, size.y / 2 - probeAt.y, 0);
            probe.boxProjection = false;
            probe.nearClipPlane = .1f;
            probe.farClipPlane = 60;
            probe.shadowDistance = 30;
            probe.importance = 0; // our own shaders read it (Interior.hlsl); Unity's lit shaders keep the sky
            probe.clearFlags = ReflectionProbeClearFlags.Skybox;
            probe.cullingMask = ~(1 << 5); // no UI
        }
    }
}
