using System.IO;
using UnityEngine;

namespace Beets
{
    /// <summary>Takes the small picture of a farm that the save list shows.</summary>
    [DefaultExecutionOrder(190)]
    public class Thumb : MonoBehaviour
    {
        static bool want;
        static float last = -99;
        static string At(int slot) => Path.ChangeExtension(Game.PathOf(slot), "jpg");
        public static void Take()
        {
            if (!Game.NoSave && Time.unscaledTime - last > 40) want = true;
        }
        /// <summary>The last picture loaded for each slot: My Farms reloads them on every open, so the previous one is
        /// destroyed here instead of leaking a texture per open (the old panel showing it is already closed).</summary>
        static readonly System.Collections.Generic.Dictionary<int, Texture2D> loaded = new System.Collections.Generic.Dictionary<int, Texture2D>();
        public static Texture2D Load(int slot)
        {
            try
            {
                if (loaded.TryGetValue(slot, out var old) && old) Destroy(old);
                loaded.Remove(slot);
                if (!File.Exists(At(slot))) return null;
                var t = new Texture2D(2, 2);
                if (!t.LoadImage(File.ReadAllBytes(At(slot))))
                {
                    Destroy(t);
                    return null;
                }
                loaded[slot] = t;
                return t;
            }
            catch
            {
                return null;
            }
        }
        /// <summary>The beets and grass are only queued for drawing once everything else has updated.</summary>
        void LateUpdate()
        {
            if (!want) return;
            want = false;
            last = Time.unscaledTime;
            var cam = Game.I.Player.cam;
            var rt = RenderTexture.GetTemporary(480, 270, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var was = cam.targetTexture;
            var part = cam.rect;
            cam.rect = new Rect(0, 0, 1, 1);
            cam.targetTexture = rt;
            cam.Render();
            cam.targetTexture = was;
            cam.rect = part;
            // lane P: read the picture back without stalling for the GPU, and encode and write it on a worker thread
            // (ReadPixels + EncodeToJPG + the write held this frame ~10 ms)
            string path = At(Game.Slot);
            if (!SystemInfo.supportsAsyncGPUReadback) // WebGL, old GL
            {
                var t = new Texture2D(480, 270, TextureFormat.RGB24, false);
                var old = RenderTexture.active;
                RenderTexture.active = rt;
                t.ReadPixels(new Rect(0, 0, 480, 270), 0, 0);
                RenderTexture.active = old;
                RenderTexture.ReleaseTemporary(rt);
                try
                {
                    File.WriteAllBytes(path, t.EncodeToJPG(82));
                }
                catch
                {
                    // a farm without a picture still plays
                }
                Destroy(t);
                return;
            }
            UnityEngine.Rendering.AsyncGPUReadback.Request(rt, 0, TextureFormat.RGB24, r =>
            {
                RenderTexture.ReleaseTemporary(rt);
                if (r.hasError) return;
                var px = r.GetData<byte>().ToArray();
                void Write()
                {
                    try
                    {
                        File.WriteAllBytes(path, ImageConversion.EncodeArrayToJPG(px, UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8_SRGB, 480, 270, 0, 82));
                    }
                    catch
                    {
                        // a farm without a picture still plays
                    }
                }
                System.Threading.Tasks.Task.Run(Write);
            });
        }
    }
}
