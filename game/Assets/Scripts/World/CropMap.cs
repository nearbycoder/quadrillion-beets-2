using UnityEngine;

namespace Beets
{
    /// <summary>
    /// A coarse map (2 m texels) of how much of the ground is still planted with beets, for the Terrain shader. Beyond the
    /// distance where the beets themselves stop being drawn, the terrain paints rows of leaves where this says there are
    /// beets, so far fields read as crops from the air, and a harvested field reads as bare soil. No allocations.
    /// Lane AB: kept up to date as beets are planted and pulled (BeetWorld calls Planted), and uploaded at most every
    /// 24 frames when something changed. It used to recount a 24th of all the beets every frame and redo every texel
    /// after each sweep (~0.1-0.4 ms a frame of BeetWorld.Draw); the texture is the same, without the sweep's lag.
    /// </summary>
    public static class CropMap
    {
        const float T = 2;
        const int Every = 24;
        static Texture2D tex;
        static byte[] px;
        static int[] texOf, total, count;
        static int tw, th, lastFrame = -1, wait;
        static bool dirty;
        static float farWas = -1;

        public static void Init(WorldData w, int n)
        {
            tw = Mathf.CeilToInt(w.W / T) + 1;
            th = Mathf.CeilToInt(w.H / T) + 1;
            texOf = new int[n];
            total = new int[tw * th];
            count = new int[tw * th];
            px = new byte[tw * th];
            for (int i = 0; i < n; i++)
            {
                int u = Mathf.Clamp((int)((w.BeetX[i] - w.X0) / T), 0, tw - 1), v = Mathf.Clamp((int)((w.BeetZ[i] - w.Z0) / T), 0, th - 1);
                texOf[i] = v * tw + u;
                total[texOf[i]]++;
            }
            if (tex) Object.Destroy(tex);
            tex = new Texture2D(tw, th, TextureFormat.R8, false, true) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp, name = "BeetCrop" };
            // Init comes right after BeetWorld planted everything
            for (int k = 0; k < px.Length; k++)
            {
                count[k] = total[k];
                px[k] = (byte)(total[k] > 0 ? 255 : 0);
            }
            Upload();
            Shader.SetGlobalTexture("_BeetCrop", tex);
            Shader.SetGlobalVector("_BeetCropRect", new Vector4(w.X0, w.Z0, 1f / (tw * T), 1f / (th * T)));
            dirty = false;
            wait = 0;
        }

        /// <summary>Beet i was planted (+1) or stopped being planted (-1).</summary>
        public static void Planted(int i, int d)
        {
            if (texOf == null) return;
            int k = texOf[i], t = total[k];
            int c = count[k] = Mathf.Clamp(count[k] + d, 0, t);
            byte b = (byte)(t > 0 ? c * 255 / t : 0);
            if (px[k] != b)
            {
                px[k] = b;
                dirty = true;
            }
        }

        /// <summary>Once a frame from BeetWorld.Draw; far = the distance the beets stop drawing at (the terrain takes over there).</summary>
        public static void Step(BeetState[] state, float far)
        {
            if (texOf == null || Time.frameCount == lastFrame) return;
            lastFrame = Time.frameCount;
            if (far != farWas)
            {
                farWas = far;
                Shader.SetGlobalFloat("_BeetFar", far);
            }
            if (++wait < Every || !dirty) return;
            wait = 0;
            dirty = false;
            Upload();
        }

        static void Upload()
        {
            long t0 = DeepTrace.T0;
            tex.GetPixelData<byte>(0).CopyFrom(px); // lane X: SetPixelData(array) boxes an element (garbage) on every upload
            tex.Apply(false, false);
            DeepTrace.Sec("cropmap", t0);
        }
    }
}
