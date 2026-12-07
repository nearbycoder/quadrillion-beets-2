using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using Unity.Collections;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace Beets
{
    /// <summary>
    /// "-rec name seconds" with "-play": records what the bot plays, frame by frame, with the HUD and the game's sound,
    /// to &lt;out&gt;/name.mp4 and &lt;out&gt;/name.wav. The bot steps game time 1/30 s a frame, so every frame
    /// recorded is a frame of the video, and it plays back at the game's own speed. The batch capture target is 1920x1080
    /// with the tier's MSAA; the interface is drawn to its own texture and laid over the 3D view here. Quits when done.
    /// </summary>
    [DefaultExecutionOrder(400)]
    public class Rec : MonoBehaviour
    {
        const int Fps = 30;
        RenderTexture rt, ui;
        Texture2D a, b;
        byte[] frame;
        Process ff;
        float secs, clock;
        int frames;
        string dir, name;
        readonly List<float> wav = new List<float>();
        bool heard, on;

        public void Begin(RenderTexture view, RenderTexture hud, string outDir, string clip, float seconds)
        {
            rt = view;
            ui = hud;
            dir = outDir;
            name = clip;
            secs = seconds;
            int w = rt.width, h = rt.height;
            a = new Texture2D(w, h, TextureFormat.RGBA32, false);
            b = new Texture2D(w, h, TextureFormat.RGBA32, false);
            frame = new byte[w * h * 4];
            Directory.CreateDirectory(dir);
            ff = Process.Start(new ProcessStartInfo("/opt/homebrew/bin/ffmpeg",
                                                    $"-v error -y -f rawvideo -pix_fmt rgba -s {w}x{h} -r {Fps} -i - -vf vflip,format=yuv420p " +
                                                    $"-c:v libx264 -preset veryfast -crf 16 \"{Path.Combine(dir, name + ".mp4")}\"") {
                UseShellExecute = false, RedirectStandardInput = true
            });
            AudioListener.volume = 1;
            Sfx.Master = .8f;
            heard = AudioRenderer.Start();
            on = true;
            Debug.Log($"BEETS rec {name}: {w}x{h} at {Fps} fps for {secs} s, sound {heard}");
        }

        void LateUpdate()
        {
            if (!on) return;
            if (Time.captureDeltaTime <= 0) return; // the bot has not taken over yet (it sets 1/30 s a frame)
            var ua = UnityEngine.Rendering.Universal.UniversalRenderPipeline.asset;
            int m = ua ? ua.msaaSampleCount : 1;
            if (rt.antiAliasing != m)
            {
                Camera.main.targetTexture = null;
                rt.Release();
                rt.antiAliasing = m;
                rt.Create();
                Camera.main.targetTexture = rt;
            }
            Camera.main.Render(); // batch mode never draws cameras on its own
            if (heard)
            {
                var s = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * 2, Allocator.Temp);
                AudioRenderer.Render(s);
                wav.AddRange(s);
                s.Dispose();
            }
            Read(rt, a);
            Read(ui, b);
            var p = a.GetRawTextureData<Color32>();
            var q = b.GetRawTextureData<Color32>();
            for (int i = 0, j = 0; i < p.Length; i++, j += 4)
            {
                Color32 x = p[i], y = q[i];
                int k = 255 - y.a;
                frame[j] = (byte)Mathf.Min(255, y.r + x.r * k / 255);
                frame[j + 1] = (byte)Mathf.Min(255, y.g + x.g * k / 255);
                frame[j + 2] = (byte)Mathf.Min(255, y.b + x.b * k / 255);
                frame[j + 3] = 255;
            }
            ff.StandardInput.BaseStream.Write(frame, 0, frame.Length);
            frames++;
            if ((clock += 1f / Fps) >= secs) Finish();
        }

        static void Read(RenderTexture r, Texture2D t)
        {
            var o = RenderTexture.active;
            RenderTexture.active = r;
            t.ReadPixels(new Rect(0, 0, r.width, r.height), 0, 0);
            RenderTexture.active = o;
        }

        void Finish()
        {
            on = false;
            ff.StandardInput.Close();
            ff.WaitForExit();
            if (heard) AudioRenderer.Stop();
            using (var w = new BinaryWriter(File.Create(Path.Combine(dir, name + ".wav"))))
            {
                int rate = AudioSettings.outputSampleRate, n = wav.Count * 2;
                w.Write("RIFF".ToCharArray());
                w.Write(36 + n);
                w.Write("WAVEfmt ".ToCharArray());
                w.Write(16);
                w.Write((short)1);
                w.Write((short)2);
                w.Write(rate);
                w.Write(rate * 4);
                w.Write((short)4);
                w.Write((short)16);
                w.Write("data".ToCharArray());
                w.Write(n);
                foreach (float v in wav) w.Write((short)(Mathf.Clamp(v, -1, 1) * 32767));
            }
            Debug.Log($"BEETS rec {name} done: {frames} frames, {wav.Count / 2} sound samples");
            Application.Quit();
        }
    }
}
