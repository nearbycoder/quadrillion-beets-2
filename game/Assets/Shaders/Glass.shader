Shader "Beets/Glass"
{
    // Windows, skylights, cold frames, bottles, lenses. Mostly the sky reflected (Fresnel: clear face-on, a mirror at a
    // grazing angle), a tint from the vertex colour that thickens towards the edges, a sharp sun glint and a soft streak
    // of sheen that slides across as you move. Lit by the ambient, so it doesn't glow at night.
    Properties { _Tint ("Tint", Color) = (0.7,0.95,1,0.28) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Blend SrcAlpha OneMinusSrcAlpha ZWrite Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "BeetsCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Tint;
            CBUFFER_END
            struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half3 c:COLOR; };
            V vert(A i) { V o; UNITY_SETUP_INSTANCE_ID(i); o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n); o.p = TransformWorldToHClip(o.w); o.c = Srgb(i.c.rgb); return o; }
            half4 frag(V i):SV_Target
            {
                half3 v = normalize(GetWorldSpaceViewDir(i.w)), n = normalize(i.n);
                Light L = GetMainLight(TransformWorldToShadowCoord(i.w), i.w, half4(1, 1, 1, 1));
                half sh = L.shadowAttenuation * CloudShade(i.w);
                half nv = saturate(abs(dot(n, v))); // a hair over 1 makes pow(1 - nv) NaN
                half f = 0.04 + 0.96 * pow(1 - nv, 5);
                half3 tint = lerp(half3(0.75, 0.9, 0.95), i.c, 0.8) * (_Tint.rgb * 0.6 + 0.4);
                half3 amb = SampleSH(n);
                // the glass itself: a faint body colour, deeper where you look through more of it (the edges)
                half thick = pow(1 - nv, 2);
                half3 body = tint * (amb * 0.8 + L.color * 0.25 * sh) * (0.8 + thick * 0.9);
                half3 env = EnvSky(reflect(-v, n)) * (0.8 + 0.2 * sh);
                half3 c = lerp(body, env, saturate(f * 1.1 + 0.05));
                // a broad diagonal streak of sheen that drifts with the view, like light along a pane
                half sw = frac(dot(i.w, half3(0.31, 0.47, 0.23)) * 0.6 + dot(v, half3(0.8, 0.3, -0.5)) * 0.35);
                half streak = smoothstep(0.12, 0.0, abs(sw - 0.5)) * 0.6 + smoothstep(0.05, 0.0, abs(sw - 0.62)) * 0.4;
                c += env * streak * 0.18 * (0.3 + sh * 0.7);
                half nh = saturate(dot(n, normalize(L.direction + v)));
                half s = (pow(nh, 600) * 9 + pow(nh, 80) * 0.35) * sh * (1 - _BeetCave);
                c += L.color * s;
                half a = saturate(_Tint.a * 0.55 + thick * 0.35 + f * 0.7 + s + streak * 0.08);
                return half4(BeetFog(c, i.w), a);
            }
            ENDHLSL
        }
    }
}
