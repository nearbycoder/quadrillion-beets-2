using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A Beet Rail platform. It joins the network the first time you walk up to it. Press E to pick a destination:
    /// the little train rolls in, the screen fades, and you step off at the other end as it pulls away.
    /// </summary>
    public class Station : Interactable
    {
        public int id, zone = -1;
        /// <summary>The train that stops here, parked out of sight until it is needed.</summary>
        public Transform train;
        public static readonly List<Station> All = new List<Station>();
        static bool riding;
        float look;
        Vector3 t0;
        Transform[] wheels;
        public bool Open => Collect.Has("rail", id);
        public string Title => zone >= 0 && Game.I.W.Meta.zones != null && zone < Game.I.W.Meta.zones.Length ? WorldData.ZoneName(zone) : "Beetsburg";
        public override float Range => 4;
        public override string Prompt => riding ? null : "[E] Beet Rail  -  ride the train";
        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);
        void Awake()
        {
            if (!train) return;
            t0 = train.localPosition;
            r0 = train.localRotation;
            wheels = new Transform[5];
            for (int i = 0; i < 5; i++) wheels[i] = Parts.Find(train, "Wheel" + i);
            train.gameObject.SetActive(false);
        }
        public override void Use()
        {
            if (riding) return;
            Unlock();
            Sfx.Play("train_whistle", .6f, transform.position);
            Menus.I.OpenRail(this);
        }
        void Unlock()
        {
            if (Open) return;
            int n = Collect.Add("rail", id);
            Sfx.Play("train_whistle", .8f, transform.position);
            Hud.I.Big("Beet Rail: " + Title, n <= 1 ? "Press [E] on a platform to ride to any station you have found" : $"{n} of {All.Count} stations open");
            if (n >= All.Count) Collect.Achieve("railall");
            G.Dirty();
        }
        /// <summary>Where a passenger stands: on top of the platform, whatever its height.</summary>
        public Vector3 Stand
        {
            get
            {
                Vector3 p = transform.TransformPoint(new Vector3(-1.5f, 0, .4f));
                // lane AE: look down from under the canopy (its eave is 4.2 m up, the platform 0.9 m): from 6 m up the ray
                // could meet the canopy roof first and set a passenger down on top of the shelter
                Vector3 o = transform.TransformPoint(new Vector3(-1.5f, 2.4f, .4f));
                if (Physics.Raycast(o, Vector3.down, out var h, 12, ~(1 << 2), QueryTriggerInteraction.Ignore)) p.y = Mathf.Max(h.point.y, G.W.Height(p.x, p.z));
                else p.y = Mathf.Max(p.y, G.W.Height(p.x, p.z));
                return p + Vector3.up * .05f;
            }
        }
        void Update()
        {
            if (G == null || G.InMenu || Open || (look -= Time.deltaTime) > 0) return;
            look = .5f;
            if ((G.Player.transform.position - transform.position).sqrMagnitude < 14 * 14) Unlock();
        }

        public void Ride(Station to)
        {
            if (riding || to == this || !to) return;
            StartCoroutine(Go(to));
        }
        /// <summary>Train in, fade, swap places, fade back, train out. Nothing is loaded or searched for on the way.</summary>
        IEnumerator Go(Station to)
        {
            riding = true;
            var p = G.Player;
            p.Frozen = true;
            Sfx.Play("train_arrive", 1, transform.position);
            if (train)
            {
                train.gameObject.SetActive(true);
                for (float t = 0; t < 1; t += Time.deltaTime / 2.2f)
                {
                    float k = 1 - (1 - t) * (1 - t) * (1 - t); // eases into the platform
                    Roll(Vector3.right * Mathf.Lerp(-45, 0, k));
                    yield return null;
                }
                train.localPosition = t0;
                Sfx.Play("train_whistle", .8f, train.position);
                yield return new WaitForSeconds(.35f);
            }
            else
                yield return new WaitForSeconds(.8f);
            Hud.I.FadeTo(1);
            yield return new WaitForSecondsRealtime(.4f);
            if (train) train.gameObject.SetActive(false);
            Vector3 at = to.Stand;
            p.Place(at, to.transform.eulerAngles.y); // stepping off, facing away from the track
            Collect.Bump("rides");
            Collect.Achieve("rail");
            if (to.train)
            {
                to.train.gameObject.SetActive(true);
                to.train.localPosition = to.t0;
            }
            // lane Y: let the new place draw before counting the hold, so a slow first frame there can't eat the fade
            yield return null;
            yield return null;
            for (float t = 0; t < .3f; t += Mathf.Min(Time.unscaledDeltaTime, .05f)) yield return null;
            Hud.I.FadeTo(0);
            Hud.I.Title(to.Title);
            p.Frozen = false;
            riding = false;
            if (to.train)
            {
                Sfx.Play("train_whistle", .7f, to.train.position);
                for (float t = 0; t < 1; t += Time.deltaTime / 3)
                {
                    to.Roll(Vector3.left * 50 * t * t); // backs out the way it came
                    yield return null;
                }
                to.train.gameObject.SetActive(false);
            }
        }
        /// <summary>Moves the train along its track and turns its wheels to match.</summary>
        void Roll(Vector3 off)
        {
            Vector3 was = train.localPosition;
            train.localPosition = t0 + off;
            float d = Vector3.Dot(train.localPosition - was, Vector3.right) * train.parent.lossyScale.x;
            foreach (var w in wheels)
                if (w) w.Rotate(d / .45f * Mathf.Rad2Deg, 0, 0, Space.Self);
        }
        // the train rocks on its springs: back as it pulls away, forward as it brakes, settling after it stops
        Quaternion r0;
        float pitch, pitchV, lastX, lastV;
        void LateUpdate()
        {
            if (!train || !train.gameObject.activeSelf) return;
            float dt = Mathf.Max(Time.deltaTime, 1e-4f), x = train.localPosition.x, v = (x - lastX) / dt;
            float a = Mathf.Clamp((v - lastV) / dt, -40, 40);
            lastX = x;
            lastV = v;
            Motion.Spring(ref pitch, ref pitchV, a * .1f, 1.6f, .25f, Mathf.Min(dt, .05f));
            float chug = Mathf.Sin(x * 2.1f) * .25f * Mathf.Clamp01(Mathf.Abs(v) / 6);
            // the track runs along X, so the train rocks about the parent's Z
            train.localRotation = Quaternion.AngleAxis(Mathf.Clamp(pitch, -4, 4) + chug, Vector3.forward) * r0;
        }
        /// <summary>Stations in the order of the areas, the town first.</summary>
        public static List<Station> Sorted()
        {
            var l = new List<Station>(All);
            l.Sort((a, b) => a.zone.CompareTo(b.zone) != 0 ? (a.zone < 0 ? -1 : b.zone < 0 ? 1 : a.zone.CompareTo(b.zone)) : a.id.CompareTo(b.id));
            return l;
        }
    }
}
