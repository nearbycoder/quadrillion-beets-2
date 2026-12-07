using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Beets
{
    /// <summary>
    /// Stops drawing small props long before the far plane. Also switches the ambient occlusion pass off while the camera
    /// is high above everything (fly-overs, the balloon): it fades out by 80 m, so up there it would cost a full-screen
    /// pass and show nothing.
    /// Lane R: up there it also hands the static scenery (10 solids, 11 trees, 12 cliffs) past its tier's distance over
    /// to FarDraw's instanced copies (a fly-over sees the whole island: about a quarter fewer draws). On the ground the
    /// scenery stays ordinary renderers all the way out: measured, that is cheaper there than the copies.
    /// </summary>
    public class LayerCull : MonoBehaviour
    {
        public float[] distances;
        /// <summary>Settings: this tier wants ambient occlusion, and the pass that draws it.</summary>
        public static bool Ao;
        public static ScriptableRendererFeature AoPass;
        /// <summary>Test harness: 0 keeps the pass on however high the camera is.</summary>
        public static bool AoByHeight = true;
        /// <summary>Settings: the tier's distances for the static scenery layers, used while the camera is high.</summary>
        public static readonly float[] Scenery = new float[32];
        /// <summary>Test harness: false hands the scenery over to FarDraw on the ground too.</summary>
        public static bool FarByHeight = true;
        bool high;
        Camera cam;
        float next;
        void Start()
        {
            cam = GetComponent<Camera>();
            Far(true);
        }
        /// <summary>The scenery layers' distances for where the camera is now (0 = drawn by its renderers to the far plane).</summary>
        public void Far(bool apply = false)
        {
            if (distances == null || distances.Length < 32) return;
            bool far = high || !FarByHeight;
            for (int l = 10; l <= 12; l++)
            {
                float want = far ? Scenery[l] : 0;
                if (distances[l] != want)
                {
                    distances[l] = want;
                    apply = true;
                }
            }
            if (!cam) cam = GetComponent<Camera>();
            if (apply && cam) cam.layerCullDistances = distances;
        }
        void LateUpdate()
        {
            if (Time.unscaledTime < next) { if (AoPass) Apply(); return; }
            next = Time.unscaledTime + .25f;
            Settings.Rescale(); // a window resized by hand keeps its tier's pixel budget
            if (WorldData.I != null)
            {
                // clearance over the highest ground within ~70 m: the occlusion's reach plus a margin
                Vector3 p = transform.position;
                float top = -1e4f;
                for (int z = -1; z <= 1; z++)
                    for (int x = -1; x <= 1; x++)
                        top = Mathf.Max(top, WorldData.I.Height(p.x + x * 50, p.z + z * 50));
                float up = p.y - top;
                high = up > (high ? 55 : 65);
            }
            Far();
            if (AoPass) Apply();
        }
        void Apply()
        {
            bool on = Ao && !(high && AoByHeight);
            if (AoPass.isActive != on) AoPass.SetActive(on);
        }
    }
}
