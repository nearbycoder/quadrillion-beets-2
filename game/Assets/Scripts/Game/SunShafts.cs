using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace Beets
{
    /// <summary>
    /// Sun shafts: rays of light fanning out from a low sun through the trees, the town and the clouds' gaps.
    /// Marches the depth buffer towards the sun at a quarter of the screen size, blurs it once along the rays and adds it
    /// over the picture. Env sets the strength and colour; Settings turns it on for High and Ultra on computers.
    /// At night the moon does the same, fainter and cool, through the trees and the clouds' edges.
    /// </summary>
    public class SunShafts : ScriptableRendererFeature
    {
        public Shader shader;
        public static bool On = true;
        /// <summary>Strength (0 off), the light's colour, and the direction towards the sun.</summary>
        public static float Power;
        public static Color Tint = Color.white;
        public static Vector3 Sun = Vector3.up;
        static readonly Color moonTint = new Color(.42f, .52f, .9f);
        /// <summary>Moon shafts: while the sun's are off, strongest with the moon high and a clear sky.</summary>
        static float MoonPower() => Env.Plain ? 0 : .28f * DayNight.Night * Mathf.Clamp01((DayNight.MoonDir.y - .02f) / .15f) * (1 - Weather.Storm)
                                                  * (1 - Shader.GetGlobalFloat("_BeetCave"));
        Material mat;
        Pass pass;

        public override void Create()
        {
            pass = new Pass { renderPassEvent = RenderPassEvent.BeforeRenderingPostProcessing };
            pass.ConfigureInput(ScriptableRenderPassInput.Depth);
        }
        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            if (!On || Power < .005f && MoonPower() < .005f || !shader || !Application.isPlaying) return;
            if (!mat) mat = CoreUtils.CreateEngineMaterial(shader);
            pass.mat = mat;
            renderer.EnqueuePass(pass);
        }
        protected override void Dispose(bool disposing) => CoreUtils.Destroy(mat);

        class Pass : ScriptableRenderPass
        {
            public Material mat;
            static readonly int sunId = Shader.PropertyToID("_ShaftSun"), tintId = Shader.PropertyToID("_ShaftTint");
            class Data
            {
                public Material mat;
                public int pass;
                public TextureHandle src;
            }
            public override void RecordRenderGraph(RenderGraph g, ContextContainer frame)
            {
                var res = frame.Get<UniversalResourceData>();
                var cd = frame.Get<UniversalCameraData>();
                if (cd.cameraType != CameraType.Game || !mat || res.isActiveTargetBackBuffer || !res.cameraDepthTexture.IsValid()) return;
                var cam = cd.camera;
                float moon = MoonPower();
                bool byMoon = Power < moon;
                var dir = byMoon ? DayNight.MoonDir : Sun;
                var sp = cam.WorldToViewportPoint(cam.transform.position + dir * 5000);
                if (sp.z <= 0) return;
                // fade out as the sun leaves the screen, and when looking away from it
                float off = Mathf.Max(Mathf.Abs(sp.x - .5f), Mathf.Abs(sp.y - .5f));
                float k = (byMoon ? moon : Power) * Mathf.Clamp01((1.25f - off) / .6f) * Mathf.Clamp01(Vector3.Dot(cam.transform.forward, dir) * 2);
                if (k < .005f) return;
                mat.SetVector(sunId, new Vector4(sp.x, sp.y, k, cam.aspect));
                mat.SetColor(tintId, byMoon ? moonTint.linear : Tint);
                var d = cd.cameraTargetDescriptor;
                d.width = Mathf.Max(1, d.width / 4);
                d.height = Mathf.Max(1, d.height / 4);
                d.msaaSamples = 1;
                d.depthStencilFormat = UnityEngine.Experimental.Rendering.GraphicsFormat.None;
                d.depthBufferBits = 0;
                d.colorFormat = RenderTextureFormat.RHalf;
                var a = UniversalRenderer.CreateRenderGraphTexture(g, d, "Shafts A", false, FilterMode.Bilinear);
                var b = UniversalRenderer.CreateRenderGraphTexture(g, d, "Shafts B", false, FilterMode.Bilinear);
                Blit(g, "Sun shafts mask", res.cameraDepthTexture, a, 0, true);
                Blit(g, "Sun shafts blur", a, b, 1, false);
                Blit(g, "Sun shafts add", b, res.activeColorTexture, 2, false);
            }
            void Blit(RenderGraph g, string name, TextureHandle src, TextureHandle dst, int p, bool globals)
            {
                using (var b = g.AddRasterRenderPass<Data>(name, out var d))
                {
                    d.mat = mat;
                    d.pass = p;
                    d.src = src;
                    b.UseTexture(src);
                    if (globals) b.UseAllGlobalTextures(true);
                    b.SetRenderAttachment(dst, 0);
                    b.SetRenderFunc(static (Data x, RasterGraphContext c) => Blitter.BlitTexture(c.cmd, x.src, new Vector4(1, 1, 0, 0), x.mat, x.pass));
                }
            }
        }
    }
}
