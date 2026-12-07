Shader "Beets/Water"
{
    // The sea, and with _Bog the murky ponds of the bog, with lily pads.
    Properties { _Shallow ("Shallow", Color) = (0.25,0.85,0.85,1) _Deep ("Deep", Color) = (0.03,0.28,0.62,1)
                 _Bog ("Bog", Range(0,1)) = 0 _Clear ("Depth for deep colour, m", Float) = 5.5 _Waves ("Wave scale", Float) = 1 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-50" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Blend SrcAlpha OneMinusSrcAlpha ZWrite On
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _BEETS_LOW
            #include "BeetsCommon.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            // the cheap path has no depth texture (Settings turns it off with _BEETS_LOW): the ground's height map instead
            TEXTURE2D(_BeetGround); SAMPLER(sampler_BeetGround); float4 _BeetGroundRect;
            CBUFFER_START(UnityPerMaterial)
                half4 _Shallow, _Deep; half _Bog, _Clear, _Waves;
            CBUFFER_END
            struct A { float4 p:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; };
            V vert(A i) { V o; UNITY_SETUP_INSTANCE_ID(i); o.w = TransformObjectToWorld(i.p.xyz); o.p = TransformWorldToHClip(o.w); return o; }
            float hash2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            half4 frag(V i):SV_Target
            {
                float3 vd = GetWorldSpaceViewDir(i.w); float3 v = normalize(vd);
            #if defined(_BEETS_LOW)
                // straight down to the ground; where the ground lies above (water in a cave), as if fairly deep
                float bedY = SAMPLE_TEXTURE2D_LOD(_BeetGround, sampler_BeetGround, (i.w.xz - _BeetGroundRect.xy) * _BeetGroundRect.zw, 0).r;
                // along the view ray, as the full path measures it (it reads deeper when seen at a slant)
                float depth = _BeetGroundRect.z > 0 && bedY < i.w.y + 1 ? max(0, i.w.y - bedY) * min(saturate(v.y * 2 + 0.15) / max(v.y, 0.08), 4) : 3;
            #else
                float2 uv = i.p.xy / _ScaledScreenParams.xy;
                float sceneZ = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams), z = i.p.w;
                float depth = max(0, sceneZ - z) * saturate(v.y * 2 + 0.15);
            #endif
                half bog = max(_Bog, BogAt(i.w));
                float2 q = i.w.xz / lerp(_Waves, 1.6, bog * (1 - _Bog));
                float far = saturate(length(vd) / 220), farU = length(vd) / 220; // far off, the sea smooths into a clean reflection of the sky
                float calm = 1 - bog * 0.7;
                // scrolling normals: two broad swells and a fine chop, stronger in a storm
                half a = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, q * 0.035 + _Time.y * 0.012).r;
                half b = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, q * 0.052 - _Time.y * float2(0.016, 0.009)).g;
                half rough = (0.42 + _BeetAtmo.y * 0.5) * calm * (1 - far * 0.75);
                half3 n = half3((a - b) * rough, 1, (a + b - 1) * rough);
                // long swells under the chop, big enough to read from the air and the cliffs: they don't smooth away far off
                float2 sq = i.w.xz * 0.0065 + _Time.y * float2(0.0021, 0.0013);
                half4 sw = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, sq);
                n.xz += (sw.rg - 0.5) * 0.32 * calm * (0.4 + far * 0.6) * (1 - bog);
            #if !defined(_BEETS_LOW)
                half2 f2 = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, q * 0.31 + _Time.y * float2(0.05, -0.03)).rg
                         - SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, q * 0.23 - _Time.y * float2(0.035, 0.045)).gb;
                n.xz += f2 * 0.3 * calm * (1 - far);
                // lane S: wind lanes and slicks, the long patterns a breeze writes on open water: calm slicks lie dark and
                // glassy, rough lanes scatter more sky and glint. Hundreds of metres long, so the sea has life from the air
                float2 wdir = normalize(_BeetWind.xy + 1e-4);
                float2 lq = float2(dot(i.w.xz, wdir), dot(i.w.xz, float2(-wdir.y, wdir.x))) * float2(0.0032, 0.0105) + _Time.y * float2(-0.0035, 0.0006);
                half ln = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, lq).g;
                half open_ = (1 - bog) * smoothstep(2.5, 9, depth);
                half slick = smoothstep(0.56, 0.7, ln) * open_, lane = smoothstep(0.36, 0.22, ln) * open_;
                n.xz *= 1 - slick * 0.65 + lane * 0.35;
            #else
                half slick = 0, lane = 0;
            #endif
                // rain rings when it storms
                if (_BeetAtmo.y > 0.05)
                {
                    float2 g = i.w.xz * 1.6; float2 cell = floor(g);
                    float h = hash2(cell), t = frac(_Time.y * 0.9 + h);
                    float r = length(frac(g) - 0.5 - (float2(hash2(cell + 3.1), h) - 0.5) * 0.5);
                    float ring = sin((r - t * 0.45) * 60) * smoothstep(0.02, 0.0, abs(r - t * 0.45) - 0.03) * (1 - t);
                    n.xz += ring * 0.5 * _BeetAtmo.y * step(h, _BeetAtmo.y);
                }
                n = normalize(n);
                half3 deep = lerp(_Deep.rgb, half3(0.05, 0.11, 0.04), bog), shallow = lerp(_Shallow.rgb, half3(0.20, 0.30, 0.08), bog);
                // light is soaked up red first, then green: turquoise over sand, ink-blue in the deep
                half3 tr3 = exp(-depth / lerp(_Clear, 1.2, bog) * half3(3.2, 1.35, 0.95));
                // and further out, past the shelf, the blue goes to ink: the sea gets bands of colour by depth
                deep = lerp(deep * half3(0.42, 0.62, 0.92), deep, saturate(exp(-depth * 0.045) + bog));
                half3 c = lerp(deep, shallow, tr3);
                // the swells: lighter, greener where a wave stands up to the light, darker in the troughs
                c *= lerp(1, 0.86 + sw.b * 0.34, (1 - bog) * (1 - tr3.b * 0.6));
                c *= 1 - slick * 0.16 + lane * 0.1;
                // murk: the bog shows nothing below a hand's depth, and has floating scum
                half scum = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.09 + _Time.y * 0.003).a;
                c = lerp(c, c * half3(1.25, 1.3, 0.7) + half3(0.03, 0.04, 0), smoothstep(0.55, 0.7, scum) * bog * 0.8);
                half nv = saturate(dot(v, n));
                half f = pow(1 - nv, 4) * (1 - bog * 0.4);
                half3 r = reflect(-v, n);
                Light L = GetMainLight(TransformWorldToShadowCoord(i.w), i.w, half4(1, 1, 1, 1));
                half sh = L.shadowAttenuation * CloudShade(i.w);
                half3 amb = SampleSH(half3(0, 1, 0));
                c *= (0.45 + 0.55 * sh) * saturate(L.color * 0.4 + amb * 0.75 + 0.1);
            #if !defined(_BEETS_LOW)
                // caustics: a web of light on the sand under clear shallow water, in the sun
                UNITY_BRANCH if (depth < 3.2 && bog < 0.9 && far < 0.6 && _BeetPlain < 0.5)
                {
                float3 bed = _WorldSpaceCameraPos + (i.w - _WorldSpaceCameraPos) * (sceneZ / max(z, 1e-3));
                float2 cq = bed.xz * 0.45 + L.direction.xz * (i.w.y - bed.y) * 0.3;
                half ca = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, cq * 0.21 + _Time.y * float2(0.021, 0.013), 0).r;
                half cb = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, cq * 0.27 - _Time.y * float2(0.017, 0.024), 0).g;
                half web = pow(saturate(1 - abs(ca - cb) * 5.5), 6);
                c += L.color * web * sh * smoothstep(3.2, 0.25, depth) * smoothstep(0.02, 0.2, depth) * 0.55 * (1 - bog) * (1 - _BeetCave) * (1 - _BeetAtmo.y) * (1 - far * 1.6);
                }
                // sunlight through the backs of the waves glows sea-green
                half crest = saturate((a + b - 0.92) * 2.2);
                c += shallow * L.color * pow(saturate(dot(-v, L.direction) * 0.8 + 0.2), 3) * crest * sh * 0.45 * (1 - bog) * (1 - far * 0.6);
            #endif
                c = lerp(c, EnvSky(r) * (0.8 + 0.2 * sh), saturate(f * 0.75 + 0.08));
                // sun glitter: a soft highlight and sharp sparkles where the chop faces the sun
                half3 h = normalize(L.direction + v);
                half nh = saturate(dot(n, h));
                half spark = pow(nh, 900) * 14 + pow(nh, 160) * 0.5;
                // far off, a broad path of glitter runs out towards the sun, broken up by the swells
                spark += pow(nh, 40) * smoothstep(0.45, 0.8, sw.a) * 1.4 * far * (1 - bog);
            #if !defined(_BEETS_LOW)
                half glint = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.9 + _Time.y * 0.15).b;
                spark += pow(nh, 60) * smoothstep(0.82, 0.9, glint) * 6 * (1 - far);
            #endif
                c += L.color * spark * sh * (1 - _BeetCave) * (1 - bog * 0.8) * (1 - _BeetAtmo.y * 0.7);
            #if !defined(_BEETS_LOW)
                // low sun (lane N): the glitter path. Countless facets of the chop tilt just so to throw the sun at the eye,
                // so under a low sun (or moon) a road of sparkles runs out to the horizon, dancing points close by
                half lowSun = saturate(1.25 - L.direction.y * 2.6) * saturate(L.direction.y * 12 + 0.2);
                UNITY_BRANCH if (lowSun > 0.01 && bog < 0.9)
                {
                    half3 hg = normalize(L.direction + v);
                    half t2 = (1 - hg.y * hg.y) / max(hg.y * hg.y, 0.02); // tan^2 of the tilt a facet needs
                    half sl = 0.018 + 0.025 * saturate(_BeetWind.z) + _BeetAtmo.y * 0.05; // windier: a wider road
                    half path = exp(-t2 / sl);
                    float2 gq = i.w.xz * 0.55 + _Time.y * float2(0.21, -0.17);
                    half g1 = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, gq).b;
                    half g2 = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, gq * 1.37 - _Time.y * float2(0.3, 0.24)).r;
                    half pts = lerp(smoothstep(0.5, 0.72, g1 * g2 * 2.2) * 8, 1.1, far); // far off they merge into one bright road
                    c += L.color * path * pts * lowSun * sh * (1 - _BeetCave) * (1 - bog) * (1 - _BeetAtmo.y * 0.8) * 1.4;
                }
            #endif
                // shoreline foam: a solid lip at the edge and bands that wash in
                half band = smoothstep(0.60, 0.66, a * 0.6 + b * 0.5) * 0.08 * (1 - bog) * (1 - far);
                half edge = depth * 1.1 + (a - 0.5) * 1.1;
                // the washing bands break up into lacy foam
                half lace = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.42 + float2(_Time.y * 0.03, 0)).g;
                half foam = smoothstep(0.55, 0.42, edge + (lace - 0.5) * 0.25)
                          + smoothstep(0.10, 0.04, abs(frac(edge * 0.8 - _Time.y * 0.16) - 0.5)) * smoothstep(1.9, 0.5, edge) * 0.8 * smoothstep(0.35, 0.6, lace);
                // surf on the shallows and reefs off the shore, and whitecaps out at sea that grow with the wind
                half shoal = smoothstep(3.2, 1.2, depth) * smoothstep(0.35, 0.9, depth) * smoothstep(0.55, 0.72, lace * 0.7 + sw.g * 0.6) * 0.6;
            #if !defined(_BEETS_LOW)
                half wc = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.03 - _Time.y * float2(0.006, 0.004)).a;
                shoal += smoothstep(0.9 - _BeetAtmo.y * 0.18 - (_BeetWind.z - 1) * 0.1, 0.95, wc * 0.75 + sw.r * 0.4) * smoothstep(4, 9, depth)
                       * (1 - smoothstep(0.7, 1.6, farU / (1 + _BeetAir * 0.8))) * (0.45 + lane * 0.3); // past ~250 m they'd only sparkle as noise
            #endif
                foam = max(foam, shoal);
                foam *= 1 - bog * 0.75;
                half3 foamC = half3(1, 1, 1) * (0.55 + 0.45 * sh) * saturate(L.color * 0.5 + amb * 0.6);
                c = lerp(c, foamC, saturate(foam + band));
                half alpha = saturate(0.55 + depth * 0.4 + foam + bog * 0.35);
                // lily pads on the bog: one in some cells, a round leaf with a notch, and now and then a flower
                if (_Bog > 0.5)
                {
                    float2 g = i.w.xz * 0.55; float2 cell = floor(g);
                    float hh = hash2(cell);
                    float2 o = frac(g) - 0.5 - (float2(hash2(cell + 1.7), hash2(cell + 9.2)) - 0.5) * 0.45;
                    float rad = 0.18 + hh * 0.14;
                    float ang = atan2(o.y, o.x) + hh * 6.28;
                    half pad = smoothstep(rad + 0.01, rad - 0.01, length(o)) * step(0.45, hh);
                    pad *= 1 - smoothstep(0.92, 0.95, frac(ang / 6.28318)); // the notch
                    half3 padC = lerp(half3(0.10, 0.30, 0.04), half3(0.28, 0.52, 0.10), saturate(length(o) / rad)) * (0.6 + 0.5 * sh) * saturate(L.color * 0.6 + amb);
                    half flower = smoothstep(0.06, 0.04, length(o - 0.05)) * step(0.85, hh);
                    padC = lerp(padC, half3(1.0, 0.55, 0.75) * saturate(L.color * 0.6 + amb), flower);
                    c = lerp(c, padC, pad * smoothstep(0.15, 0.4, depth));
                    alpha = max(alpha, pad);
                }
                return half4(BeetFog(c, i.w), alpha);
            }
            ENDHLSL
        }
    }
}
