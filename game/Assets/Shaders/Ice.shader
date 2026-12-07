Shader "Beets/Ice"
{
    // Frozen water (the Peaks' frozen fall). Opaque, so it sorts and shadows like rock, but it looks deep: a blue
    // interior seen through the surface (two noise layers sampled further along the view ray), pale cracks and
    // bubbles inside, frost on top, light glowing through the thin parts, the sky in it at grazing angles and glints.
    Properties { _Tint ("Tint", Color) = (1,1,1,1) _Deep ("Deep", Color) = (0.06,0.30,0.58,1) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "BeetsCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _Tint, _Deep;
        CBUFFER_END
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _BEETS_LOW
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; };
            V vert(A i)
            {
                V o; UNITY_SETUP_INSTANCE_ID(i);
                o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n);
                o.p = TransformWorldToHClip(o.w); o.c = half4(Srgb(i.c.rgb), i.c.a);
                return o;
            }
            #define NZ(q) SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, q)
            half Tri(float3 p, half3 b) { return NZ(p.zy).g * b.x + NZ(p.xz).g * b.y + NZ(p.xy).g * b.z; }
            half4 frag(V i):SV_Target
            {
                half3 n = normalize(i.n), v = normalize(GetWorldSpaceViewDir(i.w));
                half3 b = pow(abs(n), 4); b /= b.x + b.y + b.z;
                half3 alb = i.c.rgb * _Tint.rgb;
                // frost and snow gather on the white tops (clear blue ice, like the pool, stays clear)
                half frost = saturate(n.y * 1.6 - 0.6) * smoothstep(0.55, 0.85, dot(alb, half3(0.3, 0.4, 0.3)));
                half nv = saturate(dot(n, v));
                half3 c;
            #if !defined(_BEETS_LOW)
                // a gentle lumpiness so the glints crawl over it
                half2 bump = half2(NZ(i.w.xy * 0.9).r, NZ(i.w.zy * 0.9 + 0.3).r) - 0.5;
                n = normalize(n + half3(bump.x, 0, bump.y) * 0.35 * (1 - frost));
                // the interior: look further in along the view ray and find bubbles, cracks and deep blue
                float3 r1 = i.w - v * 0.35, r2 = i.w - v * 0.9;
                half n1 = Tri(r1 * 0.55, b), n2 = Tri(r2 * 0.3 + 3.7, b);
                half crack = smoothstep(0.018, 0.0, abs(n1 - 0.5)) * 0.7 + smoothstep(0.014, 0.0, abs(n2 - 0.52)) * 0.4;
                half bubbles = smoothstep(0.86, 0.9, NZ(r1.xy * 0.9 + r1.z * 0.4).b) * 0.3;
                half depth = saturate(0.35 + (1 - nv) * -0.3 + n2 * 0.5);
                half3 inside = lerp(alb, _Deep.rgb, depth * (1 - frost));
                alb = lerp(inside, half3(0.95, 0.98, 1), saturate(crack * 0.6 + bubbles + frost * 0.85));
            #endif
                BeetMat mt = BeetMatOf(0.75 * (1 - frost * 0.6));
                c = BeetLightM(i.w, i.p, n, alb, i.c.a, 0.55 * (1 - frost), v, 0.9, mt);
                // light comes through the thin parts, blue-green
                Light L = GetMainLight(TransformWorldToShadowCoord(i.w), i.w, half4(1, 1, 1, 1));
                half sh = L.shadowAttenuation * CloudShade(i.w);
                c += _Deep.rgb * 1.4 * L.color * pow(saturate(dot(-v, L.direction) * 0.6 + 0.4), 3) * (1 - frost) * 0.35 * sh;
                // the sky at grazing angles, then glints
                half f = 0.03 + 0.97 * pow(1 - nv, 5);
                c = lerp(c, EnvSky(reflect(-v, n)) * (0.75 + 0.25 * sh), f * 0.7 * (1 - frost * 0.5));
                half nh = saturate(dot(n, normalize(L.direction + v)));
                half glint = smoothstep(0.8, 0.88, NZ(i.w.xz * 2.1 + i.w.y * 1.3).b);
                c += L.color * (pow(nh, 400) * 6 + pow(nh, 30) * glint * 2.5) * sh * (1 - _BeetCave);
                return half4(BeetFog(c, i.w), 1);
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
            float4 vert(A i):SV_POSITION { UNITY_SETUP_INSTANCE_ID(i); return ShadowPos(TransformObjectToWorld(i.p.xyz), TransformObjectToWorldNormal(i.n)); }
            half4 frag():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            float4 vert(A i):SV_POSITION { UNITY_SETUP_INSTANCE_ID(i); return TransformObjectToHClip(i.p.xyz); }
            half frag(float4 p:SV_POSITION):SV_Target { return p.z; }
            ENDHLSL
        }
    }
}
