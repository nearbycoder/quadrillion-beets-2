using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    public class Sfx : MonoBehaviour
    {
        static Sfx I;
        /// <summary>Clips by name. Takes such as pop_1 and pop_2 are one sound, and each play picks a different take.</summary>
        readonly Dictionary<string, List<AudioClip>> clips = new Dictionary<string, List<AudioClip>>();
        readonly List<AudioSource> pool = new List<AudioSource>();
        readonly Dictionary<string, float> last = new Dictionary<string, float>();
        AudioSource amb, ambOld;
        /// <summary>Lane Y: each track's and each ambience source's place in its fade, 0 to 1; the volume follows it on an
        /// equal-power curve, so a cross-fade keeps the same loudness all the way through instead of dipping in the middle.</summary>
        readonly Dictionary<AudioSource, float> gain = new Dictionary<AudioSource, float>();
        float duck = 1, level = .55f;
        /// <summary>One source for each track, so they can cross-fade and carry on from where they left off.</summary>
        readonly Dictionary<string, AudioSource> score = new Dictionary<string, AudioSource>();
        readonly Dictionary<string, int> asked = new Dictionary<string, int>();
        readonly Dictionary<string, AudioSource> loops = new Dictionary<string, AudioSource>();
        string want;
        int at;
        public static float Master = .8f, MusicVol = .5f;
        void Awake()
        {
            I = this;
            foreach (var c in Resources.LoadAll<AudioClip>("Audio"))
            {
                string n = c.name.TrimEnd('0', '1', '2', '3', '4', '5', '6', '7', '8', '9').TrimEnd('_');
                if (!clips.TryGetValue(n, out var l)) clips[n] = l = new List<AudioClip>();
                l.Add(c);
            }
            // lane U: 29 sounds the sequel plays (design/audio.json) were never recorded, so those calls were silent: the
            // Zap Hoe, Scythe, Thunder Rod, Pogo, Lasso, fan, water cannon and others made no sound on their impact
            // frame. Until they are, each borrows a recorded one at another pitch.
            foreach (var st in stand)
                if (!clips.ContainsKey(st.Key) && clips.TryGetValue(st.Value.Item1, out var from))
                {
                    clips[st.Key] = from;
                    standPitch[st.Key] = st.Value.Item2;
                }
            for (int i = 0; i < 28; i++)
            {
                var s = new GameObject("sfx").AddComponent<AudioSource>();
                s.transform.parent = transform;
                s.playOnAwake = false;
                s.dopplerLevel = 0;
                s.rolloffMode = AudioRolloffMode.Linear;
                s.maxDistance = 45;
                s.minDistance = 3;
                pool.Add(s);
            }
            foreach (var c in Resources.LoadAll<AudioClip>("Score")) Track(c.name, c);
            if (score.Count == 0) // a copy of the project without the recorded soundtrack
            {
                Track("farm", clips["music_day"][0]);
                Track("cave", clips["music_cave"][0]);
            }
            amb = gameObject.AddComponent<AudioSource>();
            amb.loop = true;
            amb.volume = 0;
            ambOld = gameObject.AddComponent<AudioSource>();
            ambOld.loop = true;
            ambOld.volume = 0;
            StartCoroutine(Preload());
        }
        /// <summary>Lane P: the effects are imported "decompress on load" without preloading, so each one's first play
        /// decoded it on the spot (a stall the first time you pull, sell, jump...). Decode them all now, a few a frame
        /// while the title is up; one asked for sooner still loads on demand as before.</summary>
        System.Collections.IEnumerator Preload()
        {
            int n = 0;
            foreach (var l in clips.Values)
                foreach (var c in l)
                    if (c && c.loadType == AudioClipLoadType.DecompressOnLoad && c.loadState == AudioDataLoadState.Unloaded)
                    {
                        c.LoadAudioData();
                        if (++n % 3 == 0) yield return null;
                    }
        }
        readonly HashSet<string> once = new HashSet<string>();
        void Track(string n, AudioClip c)
        {
            var s = score[n] = gameObject.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.clip = c;
            s.loop = n != "bridge"; // the Storm Bridge cue is a 30 s one-shot that ends on a held chord (design/audio.json)
            s.volume = 0;
        }
        static readonly Dictionary<string, (string, float)> stand = new Dictionary<string, (string, float)> {
            { "zap", ("fuse", 1.5f) },          { "zaphoe_swing", ("whoosh", 1.15f) }, { "scythe", ("whoosh", .8f) },
            { "thunder_rod", ("boom", .8f) },   { "bassdrop", ("boom", .55f) },        { "uncork", ("pop", .7f) },
            { "pogo", ("jump", 1.25f) },        { "lasso_throw", ("whoosh", 1.3f) },   { "lasso_yank", ("tug", .85f) },
            { "mole", ("rake", .7f) },          { "dig", ("rake", .85f) },             { "tornado", ("whoosh", .6f) },
            { "water_cannon", ("vacuum", 1.35f) }, { "fan", ("vacuum", .8f) },         { "magnet", ("vacuum", .6f) },
            { "tractor_loop", ("vacuum", .45f) }, { "tractor_start", ("robot_on", .8f) }, { "goat", ("squeak", .55f) },
            { "voltcell", ("upgrade", 1.2f) },  { "golden", ("coin", .8f) },           { "snack", ("drink", 1.1f) },
            { "juicebox", ("drink", .95f) },    { "powerup_end", ("close", .8f) },     { "postcard", ("open", 1.1f) },
            { "plant", ("pick", .9f) },         { "jukebox", ("click", 1) },           { "train_arrive", ("elevator", .9f) },
        };
        readonly Dictionary<string, float> standPitch = new Dictionary<string, float>();
        float PitchOf(string n) => standPitch.TryGetValue(n, out float k) ? k : 1;
        /// <summary>Lane P3, tests only ("-sfxtally"): every sound by name, as (copies, summed squared gain at the listener; loops
        /// add gain² × seconds). Null, and free, in play.</summary>
        public static Dictionary<string, Vector2> Tally, LoopTally;
        /// <summary>Lane P3: per sound, (leaky count, when last played); see Play.</summary>
        readonly Dictionary<string, Vector2> rate = new Dictionary<string, Vector2>();
        const float RateSec = 3;
        /// <summary>Lane P3: a track's trim, to the others' loudness (most cues measure −17.2 to −18.2 LUFS; volt.wav −16.8).</summary>
        static float Trim(string cue) => cue == "volt" ? .92f : 1;
        static void Count(Dictionary<string, Vector2> d, string n, float g2)
        {
            d.TryGetValue(n, out var v);
            d[n] = new Vector2(v.x + 1, v.y + g2);
        }
        public static void Play(string n, float vol = 1, Vector3? p = null, float pitch = 0)
        {
            if (!I || !I.clips.TryGetValue(n, out var c)) return;
            float t = Time.unscaledTime;
            if (I.last.TryGetValue(n, out float l) && t - l < .03f) return;
            I.last[n] = t;
            // lane Y: a free source if there is one; taking the next in turn cut off a sound still playing there, a click
            int n0 = I.pool.Count, pick = (I.at + 1) % n0;
            for (int i = 1; i <= n0; i++)
                if (!I.pool[(I.at + i) % n0].isPlaying)
                {
                    pick = (I.at + i) % n0;
                    break;
                }
            // lane P1: copies of one sound add up instead of stacking. The Launcher at full rate (2.1 shots a second) laid three
            // or four booms over each other and the game clipped (seen on Volt Island at -13 dB RMS for seconds). Each new copy
            // is quieter by the square root of how many are already sounding, so a burst stays about as loud as a few.
            int same = 0;
            for (int i = 0; i < n0; i++)
                if (I.pool[i].isPlaying && i != pick && c.Contains(I.pool[i].clip)) same++;
            // lane P3: and a sound asked for over and over (the late game's Launcher booms, Vacuum sucks and pops, two a second
            // or ten) is quieter the faster it comes: a leaky count over about three seconds, above 1.5 (a Launcher boom a second
            // settles near 3, so about 3 dB down; Vacuum sucks at five a second about 10 dB). One-offs and
            // a few in a row are untouched, and footsteps keep their level. Volt Island's late fields made the densest bursts
            // of all: −19.3 LUFS in play against −22 to −24.5 elsewhere, and peaks at −0.1 dBFS.
            I.rate.TryGetValue(n, out var r);
            float k = r.x * Mathf.Exp(-(t - r.y) / RateSec) + 1;
            I.rate[n] = new Vector2(k, t);
            float dense = n.StartsWith("step", System.StringComparison.Ordinal) ? 1 : 1 / Mathf.Sqrt(1 + .6f * Mathf.Max(0, k - 1.5f));
            var s = I.pool[I.at = pick];
            s.clip = c[Random.Range(0, c.Count)];
            s.volume = vol / Mathf.Sqrt(1 + same) * dense;
            s.pitch = (pitch > 0 ? pitch : Random.Range(.93f, 1.07f)) * I.PitchOf(n);
            s.spatialBlend = p.HasValue ? .85f : 0;
            if (p.HasValue) s.transform.position = p.Value;
            s.Play();
            if (Tally != null && Camera.main)
            {
                float g = s.volume;
                if (p.HasValue) // the pool's linear roll-off, 3 to 45 m, at a spatial blend of .85
                    g *= .15f + .85f * Mathf.Clamp01(1 - ((p.Value - Camera.main.transform.position).magnitude - 3) / 42);
                Count(Tally, n, g * g);
            }
        }
        /// <summary>Keep a loop alive this frame at the given volume; it fades out when no longer asked for.</summary>
        public static void Loop(string n, float vol, float pitch = 1)
        {
            if (!I || !I.clips.TryGetValue(n, out var c)) return;
            if (!I.loops.TryGetValue(n, out var s))
            {
                s = I.gameObject.AddComponent<AudioSource>();
                s.clip = c[0];
                s.loop = true;
                s.volume = 0;
                I.loops[n] = s;
            }
            I.asked[n] = Time.frameCount;
            if (vol > 0 && !s.isPlaying) s.Play();
            s.volume = Mathf.MoveTowards(s.volume, vol, Time.unscaledDeltaTime * 4);
            if (LoopTally != null) Count(LoopTally, n, s.volume * s.volume * Time.unscaledDeltaTime);
            s.pitch = Mathf.Lerp(s.pitch, pitch * I.PitchOf(n), Time.unscaledDeltaTime * 6);
            if (s.volume <= 0 && s.isPlaying) s.Stop();
        }
        /// <summary>The music cue for each area, by zone id (see design/audio.json); −1 is Beetsburg.</summary>
        static readonly string[] cues = { "town", "prairie", "orchard", "bog", "ridge", "beach", "peaks", "canyon", "underroot", "volt", "beach", "peaks", "orchard" }; // 12 Whispering Woods
        /// <summary>Set by the day and night cycle; the town has a night version of its theme.</summary>
        public static bool Night;
        public static string Cue(int zone)
        {
            string c = zone >= 0 && zone < cues.Length ? cues[zone] : "town";
            return c == "town" ? (Night ? "town_night" : "town_day") : c;
        }
        /// <summary>Picked by the jukebox in the Shed; null goes back to the music for the area.</summary>
        public static string Override;
        /// <summary>
        /// Cross-fade to a track from design/audio.json. A track that has not been recorded falls back to its nearest
        /// relative, and in the end to the first game's two tracks, so the game always has music.
        /// </summary>
        public static void Music(string n)
        {
            if (!I) return;
            if (Override != null) n = Override;
            foreach (var t in new[] { n, n == "town_night" ? "town_day" : null, n == "underroot" ? "cave" : null, "town_day", "farm" })
                if (t != null && I.score.ContainsKey(t))
                {
                    I.want = t;
                    return;
                }
        }
        /// <summary>Ambient loop under each track.</summary>
        static string Ambience(string track) =>
            track == "underroot" || track == "cave" ? "amb_cave" : track == "bog" ? "amb_bog" : track == "beach" ? "amb_beach"
            : track == "peaks" ? "amb_wind" : track == "canyon" ? "amb_canyon" : track == "ridge" ? "amb_turbines"
            : track == "town_night" || Night ? "amb_night" : track == "town_day" || track == "title" ? "amb_town" : "amb_day";
        /// <summary>Browsers unpack a whole track into memory, so there only the one that is playing stays loaded.</summary>
        static bool Ready(AudioClip c)
        {
            if (!Game.Web || c.loadState == AudioDataLoadState.Loaded) return true;
            if (c.loadState == AudioDataLoadState.Unloaded) c.LoadAudioData();
            return false;
        }
        /// <summary>What is audible now, for tests.</summary>
        public static string Playing => string.Join(" ", System.Linq.Enumerable.Select(
            System.Linq.Enumerable.Where(I.score, t => t.Value.isPlaying), t => $"{t.Key}:{t.Value.volume:0.00}@{t.Value.time:0.0}"));
        void Update()
        {
            AudioListener.volume = Master;
            foreach (var l in loops)
                if (asked[l.Key] < Time.frameCount - 2 && l.Value.isPlaying)
                {
                    l.Value.volume -= Time.unscaledDeltaTime * 2;
                    if (l.Value.volume <= 0) l.Value.Stop();
                }
            if (want == null) return;
            // lane Y: a long frame (the first frame in the cave after the lift took 1.35 s) no longer jumps a fade along by
            // a quarter of its length in one step
            float dt = Mathf.Min(Time.unscaledDeltaTime, .05f);
            // under dialogue the music dips to 60% (the ambience to 80%) quickly, and comes back slowly after the last line
            bool talk = Voice.Speaking;
            duck = Mathf.MoveTowards(duck, talk ? .6f : 1, dt * (talk ? 2.5f : .5f));
            level = Mathf.MoveTowards(level, Cine.Playing ? .4f : .55f, dt * .15f);
            float full = MusicVol * level * duck, rate = Cine.Playing ? 1 / 1.4f : 1 / 2.6f;
            foreach (var t in score)
            {
                var m = t.Value;
                bool on = t.Key == want;
                if (!on) once.Remove(t.Key);
                if (on && !m.isPlaying && (m.loop || !once.Contains(t.Key)) && Ready(m.clip))
                {
                    m.Play();
                    if (!m.loop) once.Add(t.Key); // a one-shot cue plays once each time it is asked for, then stays quiet
                }
                float g = Fade(m, on ? 1 : 0, dt * rate);
                m.volume = full * Trim(t.Key) * Mathf.Sin(g * Mathf.PI / 2);
                if (on || g > 0 || !m.isPlaying) continue;
                if (!Game.Web) m.Pause();
                else
                {
                    m.Stop();
                    m.clip.UnloadAudioData();
                }
            }
            string an = Ambience(want);
            if (!clips.ContainsKey(an)) an = want == "cave" || want == "underroot" ? "amb_cave" : "amb_day";
            var a = clips[an][0];
            // lane Y: the new ambience fades in on a second source while the old one fades out (one source faded out, then
            // in: a second of near silence between areas)
            if (amb.clip != a)
            {
                (amb, ambOld) = (ambOld, amb);
                if (amb.clip != a || !amb.isPlaying)
                {
                    amb.clip = a;
                    gain[amb] = 0;
                    amb.volume = 0;
                    amb.Play();
                }
            }
            float ad = .35f * (duck * .5f + .5f);
            amb.volume = ad * Mathf.Sin(Fade(amb, 1, dt / 2.2f) * Mathf.PI / 2);
            ambOld.volume = ad * Mathf.Sin(Fade(ambOld, 0, dt / 1.6f) * Mathf.PI / 2);
            if (ambOld.volume <= 0 && ambOld.isPlaying) ambOld.Stop();
        }
        float Fade(AudioSource s, float to, float step)
        {
            if (!gain.TryGetValue(s, out float g)) g = 0;
            return gain[s] = Mathf.MoveTowards(g, to, step);
        }
    }
}
