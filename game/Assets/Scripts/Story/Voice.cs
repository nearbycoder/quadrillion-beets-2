using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Plays the recorded line for a piece of dialogue, from Resources/Voice/&lt;key&gt;. Lines without a recording
    /// still get a sensible length from their text. The radio voice goes through a tinny little speaker.
    /// Lane Q: a line is never read from disk while it is due (that froze the frame it started on). The first line of
    /// every conversation, call, cutscene and gate, and every bark, load in the background from the start (about 3 MB),
    /// and while a line plays the next two of its conversation load the same way.
    /// </summary>
    public class Voice : MonoBehaviour
    {
        static Voice I;
        /// <summary>The voice slider in the settings.</summary>
        public static float Vol = 1;
        AudioSource near, radio, now, near2, radio2, tail;
        AudioClip clip, tailClip;
        float tailRate;
        /// <summary>Loaded clips (null = no recording); openers are kept, the rest unloaded once said.</summary>
        static readonly Dictionary<string, AudioClip> ready = new Dictionary<string, AudioClip>();
        static readonly Dictionary<string, ResourceRequest> loading = new Dictionary<string, ResourceRequest>();
        /// <summary>Lines on their way over the network (the web build: VoiceWeb).</summary>
        static readonly Dictionary<string, VoiceWeb.Job> fetching = new Dictionary<string, VoiceWeb.Job>();
        static readonly HashSet<string> keep = new HashSet<string>();
        /// <summary>Each line's key -> the next line's key in the same conversation.</summary>
        static readonly Dictionary<string, string> after = new Dictionary<string, string>();
        static readonly Queue<string> todo = new Queue<string>();
        static bool indexed;
        readonly float[] buf = new float[256];
        /// <summary>How loud the speaking voice is right now, 0 to 1, for flapping mouths.</summary>
        public static float Level { get; private set; }
        static Voice Get()
        {
            if (!I) I = new GameObject("Voice").AddComponent<Voice>();
            return I;
        }
        void Awake()
        {
            I = this;
            near = Source(gameObject);
            near2 = Source(gameObject);
            radio = RadioSource();
            radio2 = RadioSource();
        }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Object.FindFirstObjectByType<Game>()) Get();
        }
        /// <summary>Which lines follow which, and the openers to load now.</summary>
        static void Index()
        {
            indexed = true;
            void Chain(Line[] ls, bool all)
            {
                if (ls == null) return;
                for (int i = 0; i < ls.Length; i++)
                {
                    var k = ls[i]?.key;
                    if (k == null) continue;
                    if (i == 0 || all) Want(k, true);
                    if (i + 1 < ls.Length && ls[i + 1]?.key != null) after[k] = ls[i + 1].key;
                }
            }
            foreach (var t in Story.Talks) Chain(t.lines, false);
            foreach (var c in Story.Radio) Chain(c.lines, false);
            foreach (var c in Story.Cuts.Values) Chain(c, false);
            foreach (var g in Story.Gates.Values) Chain(g, false);
            foreach (var b in Story.Barks.Values) Chain(b, true); // said at random
            Debug.Log($"BEETS voice: {keep.Count} openers loading in the background, {after.Count} lines with a next");
        }
        static void Want(string k, bool opener = false)
        {
            if (opener) keep.Add(k);
            if (ready.ContainsKey(k) || loading.ContainsKey(k) || fetching.ContainsKey(k)) return;
            loading[k] = null; // queued
            todo.Enqueue(k);
        }
        /// <summary>The clip for a key: loaded already, or finished now (a sync load, logged, only if nothing foresaw it).</summary>
        static AudioClip Take(string k)
        {
            if (ready.TryGetValue(k, out var c)) return c;
            if (VoiceWeb.On)
            {
                // the web can't wait for a line: one still on its way is read out silently (it's kept for next time)
                if (fetching.TryGetValue(k, out var op) && op.isDone)
                {
                    fetching.Remove(k);
                    return ready[k] = VoiceWeb.Take(op, k);
                }
                if (!fetching.ContainsKey(k))
                {
                    loading.Remove(k);
                    fetching[k] = VoiceWeb.Fetch(k);
                }
                FrameTrace.Note("voice late " + k);
                return null;
            }
            if (loading.TryGetValue(k, out var rq) && rq != null)
            {
                loading.Remove(k);
                if (!rq.isDone) FrameTrace.Note("voice wait " + k);
                return ready[k] = rq.asset as AudioClip; // waits if not done yet
            }
            loading.Remove(k);
            var sw = System.Diagnostics.Stopwatch.StartNew();
            c = Resources.Load<AudioClip>("Voice/" + k);
            FrameTrace.Note($"voice sync {k} {sw.Elapsed.TotalMilliseconds:0.0}ms");
            return ready[k] = c;
        }
        AudioSource RadioSource()
        {
            var r = new GameObject("Radio");
            r.transform.SetParent(transform, false);
            var s = Source(r); // the source first: a filter added before it gets nothing to attach to
            r.AddComponent<AudioHighPassFilter>().cutoffFrequency = 420;
            r.AddComponent<AudioLowPassFilter>().cutoffFrequency = 3600;
            r.AddComponent<AudioDistortionFilter>().distortionLevel = .18f;
            return s;
        }
        static AudioSource Source(GameObject g)
        {
            var s = g.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.spatialBlend = 0;
            s.priority = 16; // above every sound effect
            return s;
        }
        /// <summary>Start a line. Returns how long it lasts.</summary>
        public static float Say(Line l, bool onRadio = false)
        {
            var v = Get();
            v.Halt();
            var c = l?.key != null ? Take(l.key) : null;
            // the next two lines of this conversation, in the background while this one plays
            string nk = l?.key;
            for (int i = 0; i < 2 && nk != null && after.TryGetValue(nk, out nk); i++) Want(nk);
            if (!c) return Estimate(l?.text);
            v.clip = c;
            v.now = onRadio ? v.radio : v.near;
            v.now.clip = c;
            v.now.volume = Vol * (onRadio ? 1.15f : 1);
            v.now.Play();
            return c.length;
        }
        static readonly List<string> done = new List<string>();
        static void Settle()
        {
            done.Clear();
            foreach (var kv in loading)
                if (kv.Value != null && kv.Value.isDone) done.Add(kv.Key);
            foreach (var k in done)
            {
                ready[k] = loading[k].asset as AudioClip;
                loading.Remove(k);
            }
            done.Clear();
            foreach (var kv in fetching)
                if (kv.Value.isDone) done.Add(kv.Key);
            foreach (var k in done)
            {
                ready[k] = VoiceWeb.Take(fetching[k], k);
                fetching.Remove(k);
            }
        }
        /// <summary>Reading time for a line nobody has recorded yet.</summary>
        public static float Estimate(string text) => Mathf.Clamp(.8f + (text?.Length ?? 0) * .058f, 1.4f, 9);
        public static void Stop()
        {
            if (I) I.Halt();
        }
        /// <summary>Lane Y: let the line go over some seconds (a skip, a hang-up) instead of cutting it mid-word.</summary>
        public static void Fade(float sec)
        {
            if (I) I.Halt(sec);
        }
        public static bool Speaking => I && I.now && I.now.isPlaying;
        /// <summary>Stop the line. Lane Y: a line still sounding fades out over a few hundredths of a second on its own
        /// source while the next line starts on the pair's other one: a hard Stop() mid-waveform clicks.</summary>
        void Halt(float sec = .04f)
        {
            if (now && now.isPlaying && now.volume > 0)
            {
                EndTail();
                tail = now;
                tailClip = clip;
                tailRate = now.volume / Mathf.Max(sec, .01f);
                if (now == near) (near, near2) = (near2, near);
                else (radio, radio2) = (radio2, radio);
                clip = null;
            }
            else if (now) now.Stop();
            now = null;
            Drop(clip);
            clip = null;
            Level = 0;
        }
        /// <summary>A said line goes (openers stay for the next time); unloading one still loading would wait for it.</summary>
        static void Drop(AudioClip c)
        {
            if (c && !keep.Contains(c.name) && ready.TryGetValue(c.name, out var r) && r == c)
            {
                ready.Remove(c.name);
                if (VoiceWeb.On) VoiceWeb.Drop(c); else Resources.UnloadAsset(c);
            }
        }
        void EndTail()
        {
            if (!tail) return;
            tail.Stop();
            tail.clip = null;
            if (tailClip != clip) Drop(tailClip);
            tail = null;
            tailClip = null;
        }
        void Update()
        {
            if (!indexed && Story.Talks.Count > 0) Index();
            // a few background loads at a time; each finished one moves to ready
            int busy = 0;
            foreach (var kv in loading)
                if (kv.Value != null && !kv.Value.isDone) busy++;
            foreach (var kv in fetching)
                if (!kv.Value.isDone) busy++;
            while (busy < 4 && todo.Count > 0)
            {
                var k = todo.Dequeue();
                if (!loading.ContainsKey(k)) continue;
                if (VoiceWeb.On)
                {
                    loading.Remove(k);
                    fetching[k] = VoiceWeb.Fetch(k);
                }
                else
                    loading[k] = Resources.LoadAsync<AudioClip>("Voice/" + k);
                busy++;
            }
            if (loading.Count > 0 || fetching.Count > 0) Settle();
            if (tail && (tail.volume -= tailRate * Mathf.Min(Time.unscaledDeltaTime, .05f)) <= 0) EndTail();
            var G = Game.I;
            bool hold = G && G.Paused;
            if (now)
            {
                now.volume = Vol * (now == radio ? 1.15f : 1);
                // the pause menu stops time but not sound
                if (hold && now.isPlaying)
                    now.Pause();
                else if (!hold && !now.isPlaying && now.time > 0 && now.time < now.clip.length - .05f)
                    now.UnPause();
            }
            float lv = 0;
            if (now && now.isPlaying)
            {
                now.GetOutputData(buf, 0);
                float s = 0;
                for (int i = 0; i < buf.Length; i++) s += buf[i] * buf[i];
                lv = Mathf.Clamp01(Mathf.Sqrt(s / buf.Length) * 7 / Mathf.Max(Vol, .05f));
            }
            Level = Mathf.Lerp(Level, lv, Time.unscaledDeltaTime * 18);
        }
    }
}
