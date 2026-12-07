using System.Runtime.InteropServices;
using UnityEngine;

namespace Beets
{
    /// <summary>
    /// Lane R: on the web the recorded lines are not in the download. Inside it the browser build re-encodes each 40 kbps
    /// line as AAC at 70-130 kbps, about a fifth of the whole download; instead the build (BeetsBuild.Web) ships the
    /// original MP3s beside it in StreamingAssets/Voice, and a line is fetched when Voice wants it (a few KB each, read
    /// ahead with the rest of its conversation). The browser decodes it off the game's thread (Plugins/WebGL/VoiceWeb.jslib)
    /// and the samples become an ordinary clip, so it plays through the same sources as everywhere else.
    /// The build moves the lines out only once Voice.cs calls this (it checks).
    /// </summary>
    public static class VoiceWeb
    {
        /// <summary>Lines come over the network (the web build), not from Resources.</summary>
        public static bool On => Application.platform == RuntimePlatform.WebGLPlayer;

        /// <summary>A line on its way.</summary>
        public sealed class Job
        {
            internal int id;
            /// <summary>Arrived (or failed: no recording, no network).</summary>
            public bool isDone => State(id) != 0;
        }

#if UNITY_WEBGL && !UNITY_EDITOR
        [DllImport("__Internal")] static extern int VoiceWeb_Fetch(string url);
        [DllImport("__Internal")] static extern int VoiceWeb_State(int id);
        [DllImport("__Internal")] static extern int VoiceWeb_Rate(int id);
        [DllImport("__Internal")] static extern void VoiceWeb_Take(int id, float[] dst, int n);
        static int State(int id) => VoiceWeb_State(id);
#else
        static int VoiceWeb_Fetch(string url) => 0;
        static int State(int id) => -1;
        static int VoiceWeb_Rate(int id) => 0;
        static void VoiceWeb_Take(int id, float[] dst, int n) { }
#endif

        /// <summary>Start fetching a line; poll isDone, then take the clip with <see cref="Take"/>.</summary>
        public static Job Fetch(string key) =>
            new Job { id = VoiceWeb_Fetch(Application.streamingAssetsPath + "/Voice/" + System.Uri.EscapeDataString(key) + ".mp3") };

        /// <summary>The fetched line, named by its key (null if there is no recording); the job is done with after this.</summary>
        public static AudioClip Take(Job job, string key)
        {
            if (job == null) return null;
            int frames = State(job.id), rate = frames > 0 ? VoiceWeb_Rate(job.id) : 0;
            if (frames <= 0 || rate <= 0)
            {
                VoiceWeb_Take(job.id, null, 0); // lets the browser's copy go
                return null;
            }
            var pcm = new float[frames];
            VoiceWeb_Take(job.id, pcm, frames);
            var c = AudioClip.Create(key, frames, 1, rate, false);
            c.SetData(pcm, 0);
            return c;
        }

        /// <summary>Let a said line go (it was made at run time: Resources.UnloadAsset would refuse it).</summary>
        public static void Drop(AudioClip c)
        {
            if (c) Object.Destroy(c);
        }
    }
}
