Shader "Hidden/Beets/Shafts"
{
    // Sun shafts for SunShafts.cs: 0 march the depth buffer towards the sun, 1 blur along the rays, 2 add over the picture.
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        ZWrite Off ZTest Always Cull Off
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
        float4 _ShaftSun;   // xy the sun on screen (0..1), z strength, w aspect
        half4 _ShaftTint;
        float Ign(float2 p) { return frac(52.9829189 * frac(dot(p, float2(0.06711056, 0.00583715)))); }
        ENDHLSL
        Pass
        {
            Name "Mask"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            half4 Frag(Varyings i) : SV_Target
            {
                float2 uv = i.texcoord;
                float2 st = (_ShaftSun.xy - uv) * (0.9 / 28);
                float2 p = uv + st * Ign(i.positionCS.xy);
                half acc = 0, w = 1, tw = 0;
                for (int k = 0; k < 28; k++)
                {
                    // open sky only; anything nearer than the far plane blocks the sun
                    half sky = step(0.995, Linear01Depth(SampleSceneDepth(saturate(p)), _ZBufferParams));
                    float2 o = (p - _ShaftSun.xy) * float2(_ShaftSun.w, 1);
                    half glow = saturate(1 - length(o) * 1.7);
                    acc += sky * glow * glow * w;
                    tw += w; w *= 0.95;
                    p += st;
                }
                return acc / tw;
            }
            ENDHLSL
        }
        Pass
        {
            Name "Blur"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            half4 Frag(Varyings i) : SV_Target
            {
                float2 uv = i.texcoord;
                float2 st = (_ShaftSun.xy - uv) * (0.35 / 8);
                float j = Ign(i.positionCS.xy);
                half acc = 0;
                for (int k = 0; k < 8; k++) acc += SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_LinearClamp, uv + st * (k + j)).r;
                return acc / 8;
            }
            ENDHLSL
        }
        Pass
        {
            Name "Add"
            Blend One One
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            half4 Frag(Varyings i) : SV_Target
            {
                half s = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_LinearClamp, i.texcoord).r;
                return half4(_ShaftTint.rgb * s * _ShaftSun.z * 0.8, 0);
            }
            ENDHLSL
        }
    }
}
