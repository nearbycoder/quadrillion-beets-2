Shader "Beets/Foliage"
{
    Properties { _Leaf ("Leaf cluster", 2D) = "white" {} _Cut ("Cutoff", Range(0,1)) = 0.35 _Sway ("Sway", Float) = 0.12 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="TransparentCutout" "Queue"="AlphaTest" "AlwaysRenderMotionVectors"="true" }
        Cull Off
        HLSLINCLUDE
        #include "BeetsCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half _Cut, _Sway;
        CBUFFER_END
        TEXTURE2D(_Leaf); SAMPLER(sampler_Leaf);
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
        struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half3 c:COLOR; float2 uv:TEXCOORD2; half2 f:TEXCOORD3; };
        // t is the time the wind is taken at: now, or last frame for the motion vectors
        V BaseAt(A i, float t)
        {
            V o; UNITY_SETUP_INSTANCE_ID(i);
            o.w = TransformObjectToWorld(i.p.xyz);
            o.n = TransformObjectToWorldNormal(i.n);
            // the whole crown sways with the wind at its root, the same gusts that roll over the grass
            float3 root = GetObjectToWorldMatrix()._m03_m13_m23;
            float gust, g = WindGustT(root, t, gust);
            float up = saturate(i.p.y * 0.3);
            o.w.xz += _BeetWind.xy * g * _Sway * up;
            o.w.y += sin(t * 3 + i.uv.x * 5 + o.w.x * 2 + o.w.z) * 0.035;
            // and each leaf card flutters on its own, harder in a gust: corners get different phases, so cards twist
            float ph = dot(o.w, float3(2.3, 1.7, 2.9));
            float fl = (0.25 + gust * 1.3) * max(_BeetWind.z, 0.25) * up;
            o.w += o.n * sin(t * 7.3 + ph) * 0.05 * fl;
            o.p = TransformWorldToHClip(o.w); o.c = Srgb(i.c.rgb); o.uv = i.uv;
            o.f = half2(saturate(gust * up), frac(ph * 0.159));
            return o;
        }
        V Base(A i) { return BaseAt(i, _Time.y); }
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            AlphaToMask On
            HLSLPROGRAM
            #pragma vertex Base
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            half4 frag(V i):SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_Leaf, sampler_Leaf, i.uv);
                half a = saturate((t.a - _Cut) / max(fwidth(t.a), 0.001) + 0.5);
                clip(a - 0.05);
                half3 n = normalize(i.n);
                half3 V = normalize(GetWorldSpaceViewDir(i.w));
                half3 alb = i.c * (t.r * 1.55 + 0.22);
                // a little hue drift from tree to tree so a wood is not one flat green
                half nz = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.02).b;
                alb *= lerp(half3(0.92, 1.0, 0.82), half3(1.08, 1.0, 1.1), nz);
                // in a gust the leaves turn and flash their paler undersides: the shimmer that runs through a wood
                half flip = saturate(sin(_Time.y * 5.1 + i.f.y * 6.283) * 1.6 - 0.6) * i.f.x;
                alb = lerp(alb, alb * half3(1.18, 1.22, 0.92) + half3(0.03, 0.035, 0.01), flip * 0.7);
                half sn = SnowAt(i.w, n.y * 0.8 + 0.25);
                alb = lerp(alb, half3(0.82, 0.88, 0.96) * (0.75 + t.r * 0.4), sn);
                half ao = saturate(0.55 + t.r * 0.7);
                // rim anti-aliasing: far crowns turn their cards within a pixel, where a rim can only sparkle
                half3 dn = fwidth(i.n); half sv = saturate(dot(dn, dn) * 4);
                half3 c = BeetLight(i.w, i.p, n, alb, ao, 0.95 * (1 - sn), 0, V, 0.45 * (1 - sv * 0.6));
                // looking towards a low sun, the thin outer leaves of a crown glow: light through the canopy
                half thru = pow(saturate(dot(-V, _MainLightPosition.xyz)), 5) * saturate(dot(i.c, half3(0.4, 0.8, 0.2)) * 2.2 - 0.1);
                c += alb * _MainLightColor.rgb * thru * (1 - t.r * 0.5) * 0.55 * (1 - sn) * (1 - _BeetCave);
                c += alb * half3(0.25, 0.75, 0.55) * _BeetAtmo.w * 0.10 * ao * (1 - sn);
                return half4(BeetFog(c, i.w), a);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" } ColorMask 0
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            V vert(A i) { V o = Base(i); o.p = ShadowPos(o.w, _LightDirection); return o; }
            half4 frag(V i):SV_Target { clip(SAMPLE_TEXTURE2D(_Leaf, sampler_Leaf, i.uv).a - _Cut); return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex Base
            #pragma fragment frag
            #pragma multi_compile_instancing
            half frag(V i):SV_Target { clip(SAMPLE_TEXTURE2D(_Leaf, sampler_Leaf, i.uv).a - _Cut); return i.p.z; }
            ENDHLSL
        }
        Pass
        {
            // Swaying crowns carry their own motion (drawn only when URP's TAA asks), so leaves don't ghost under TAA
            Name "MotionVectors" Tags { "LightMode"="MotionVectors" } ColorMask RG
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _BEETS_MVSTILL // harness A/B: camera motion only
            struct MVOut { float4 p:SV_POSITION; float2 uv:TEXCOORD2; float4 now:TEXCOORD0; float4 was:TEXCOORD1; };
            MVOut vert(A i)
            {
                V v = Base(i); MVOut o; o.p = v.p; o.uv = v.uv;
                // a far crown's sway is under a pixel: drop the whole tree here and leave it to the camera's motion
                if (distance(GetObjectToWorldMatrix()._m03_m13_m23, _WorldSpaceCameraPos) > 70) o.p = float4(-9, -9, 0.5, 1);
            #if defined(_BEETS_MVSTILL)
                float3 w0 = v.w;
            #else
                float3 w0 = BaseAt(i, _Time.y - unity_DeltaTime.x).w;
            #endif
                o.now = mul(_NonJitteredViewProjMatrix, float4(v.w, 1));
                o.was = mul(_PrevViewProjMatrix, float4(w0, 1));
                return o;
            }
            float4 frag(MVOut i):SV_Target
            {
                clip(SAMPLE_TEXTURE2D(_Leaf, sampler_Leaf, i.uv).a - _Cut);
                float2 v = i.now.xy / i.now.w - i.was.xy / i.was.w;
            #if UNITY_UV_STARTS_AT_TOP
                v.y = -v.y;
            #endif
                return float4(v * 0.5, 0, 0);
            }
            ENDHLSL
        }
    }
}
