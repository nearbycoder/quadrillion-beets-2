Shader "Beets/Screen"
{
    // Robot face, drawn with distance fields. _Mood: 0 off, 1 idle, 2 happy, 3 angry, 4 surprised, 5 broken
    // Behind a sheet of curved glass (lane K): the sky and the sun glint off it, the face glows through with a soft
    // phosphor bloom, faint scanlines and a slow refresh band, darker towards the bezel.
    Properties { _Mood ("Mood", Float) = 5 _Blink ("Blink offset", Float) = 0 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "BeetsCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Mood, _Blink;
            CBUFFER_END
            struct V { float4 p:SV_POSITION; float2 uv:TEXCOORD0; float3 w:TEXCOORD1; half3 n:TEXCOORD2; };
            V vert(float4 p:POSITION, float3 n:NORMAL, float2 uv:TEXCOORD0)
            {
                V o; o.w = TransformObjectToWorld(p.xyz); o.p = TransformWorldToHClip(o.w); o.n = TransformObjectToWorldNormal(n); o.uv = uv; return o;
            }
            float box(float2 p, float2 b, float r) { float2 q = abs(p) - b + r; return length(max(q, 0)) + min(max(q.x, q.y), 0) - r; }
            float seg(float2 p, float2 a, float2 b) { float2 pa = p - a, ba = b - a; return length(pa - ba * saturate(dot(pa, ba) / dot(ba, ba))); }
            float face(float2 p, float m)
            {
                float2 e = float2(abs(p.x) - 0.28, p.y - 0.08);
                float bl = frac(_Time.y * 0.23 + _Blink) > 0.965 ? 0.12 : 1; float d;
                if (m < 0.5) d = 1;
                else if (m < 1.5) { d = box(e, float2(0.055, 0.17 * bl), 0.05); d = min(d, box(p - float2(0, -0.28), float2(0.09, 0.018), 0.018)); }
                else if (m < 2.5) { d = min(seg(e, float2(-0.11, -0.05), float2(0, 0.09)), seg(e, float2(0, 0.09), float2(0.11, -0.05))) - 0.028; d = min(d, abs(length(p - float2(0, -0.2)) - 0.13) < 0.026 && p.y < -0.22 ? -0.01 : 1); }
                else if (m < 3.5) { d = box(e + float2(0, 0.03), float2(0.08, 0.09), 0.04); d = max(d, -(0.08 - (e.y + 0.03) + (-e.x) * -0.7)) ; d = min(d, seg(float2(abs(p.x), p.y), float2(0, -0.25), float2(0.13, -0.33)) - 0.022); }
                else if (m < 4.5) { d = box(e, float2(0.06, 0.2), 0.06); d = min(d, abs(length(p - float2(0, -0.27)) - 0.07) - 0.022); }
                else { d = min(seg(e, float2(-0.09, -0.09), float2(0.09, 0.09)), seg(e, float2(-0.09, 0.09), float2(0.09, -0.09))) - 0.025; d = min(d, seg(p, float2(-0.1, -0.27), float2(0.1, -0.31)) - 0.02); d += frac(_Time.y * 1.7 + _Blink) > 0.86 ? 0.5 : 0; }
                return d;
            }
            half4 frag(V i):SV_Target
            {
                float2 p = (i.uv - 0.5) * float2(1.6, 1); float m = _Mood;
                float d = face(p, m);
                // the lit pixels, a tight halo round them and a wide soft bloom inside the glass
                float f = smoothstep(0.012, -0.008, d), glow = exp(-max(d, 0) * 14) * 0.26 + exp(-max(d, 0) * 4.5) * 0.07;
                half3 k = m > 2.5 && m < 3.5 ? half3(1.0, 0.22, 0.05) : m > 4.5 ? half3(0.65, 0.85, 0.1) : half3(0.55, 1.0, 0.12);
                // fine scanlines (fade out at a distance before they can shimmer) and a slow refresh band rolling down
                float sl = i.uv.y * 64;
                half scan = 1 - 0.22 * (0.5 + 0.5 * sin(sl * 6.2832)) * saturate(1.4 - fwidth(sl) * 1.6);
                float bd = frac(i.uv.y + _Time.y * 0.11) - 0.5;
                half band = 1 + 0.18 * exp(-bd * bd * 900);
                half vig = smoothstep(0.74, 0.3, length(p * float2(0.62, 1)));
                half3 c = (half3(0.010, 0.026, 0.020) + k * 0.025 * vig + k * (f * 2.3 + glow) * band) * scan * vig;
                c *= 1 + _BeetAtmo.x * 0.4;
                // the glass: a slight dome, so the sky slides across it and the sun leaves a hot little glint
                half3 n = normalize(i.n);
                half3 T, B; BeetFrame(i.w, i.uv, n, T, B);
                float2 bq = (i.uv - 0.5) * 2;
                half3 gn = normalize(n - (T * bq.x + B * bq.y) * 0.32);
                half3 Vv = normalize(GetWorldSpaceViewDir(i.w));
                half nv = saturate(dot(gn, Vv));
                half fr = 0.035 + 0.965 * pow(1 - nv, 5);
                Light L = GetMainLight(TransformWorldToShadowCoord(i.w), i.w, half4(1, 1, 1, 1));
                half sh = L.shadowAttenuation;
                c += EnvSky(reflect(-Vv, gn)) * (fr * 0.85 + 0.055) * (1 - _BeetCave * 0.7);
                half nh = saturate(dot(gn, normalize(L.direction + Vv)));
                c += L.color * sh * (pow(nh, 900) * 9 + pow(nh, 90) * 0.1);
                // a soft sheen along the top edge of the glass, where it catches the sky
                c += _BeetSkyTop.rgb * smoothstep(0.62, 0.95, i.uv.y) * smoothstep(1.0, 0.9, i.uv.y) * 0.05;
                return half4(BeetFog(c, i.w), 1);
            }
            ENDHLSL
        }
        UsePass "Beets/Prop/ShadowCaster"
        UsePass "Beets/Prop/DepthOnly"
    }
}
