Shader "Beets/Sky"
{
    // Gradient sky, sun and halo, two drifting cloud layers, stars and a moon at night, storm cloud.
    // DayNight sets the colours on the material every frame; Film's moods still override them.
    Properties { _Top ("Top", Color) = (0.06,0.36,0.86,1) _Mid ("Mid", Color) = (0.22,0.66,0.97,1) _Hor ("Horizon", Color) = (0.74,0.93,1,1)
                 _Cloud ("Clouds", Color) = (1,1,1,1) _Shade ("Cloud shade", Color) = (0.60,0.74,0.93,1) }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" } Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fragment _ _BEETS_LOW
            #include "BeetsCommon.hlsl"
            half4 _Top, _Mid, _Hor, _Cloud, _Shade;
            struct V { float4 p:SV_POSITION; float3 d:TEXCOORD0; };
            V vert(float4 p:POSITION) { V o; o.p = TransformObjectToHClip(p.xyz); o.d = p.xyz; return o; }
            float cl(float2 u)
            {
                float a = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u * 0.11, 0).a;
                float b = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u * 0.36 + 0.2, 0).r;
            #if defined(_BEETS_LOW)
                return a * 0.66 + b * 0.38;
            #else
                float c = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u * 1.1, 0).g;
                return a * 0.62 + b * 0.36 + c * 0.13;
            #endif
            }
            float hash(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
            half4 frag(V i):SV_Target
            {
                float3 d = normalize(i.d); float y = max(d.y, 0);
                float3 L = normalize(_MainLightPosition.xyz);
                half night = _BeetAtmo.x, storm = _BeetAtmo.y, flash = _BeetAtmo.z;
                // gradient, with the horizon melting into the fog colour so far land and sky meet softly
                half3 c = lerp(_Hor.rgb, _Mid.rgb, smoothstep(0, 0.22, y)); c = lerp(c, _Top.rgb, smoothstep(0.15, 0.85, y));
                float sd = saturate(dot(d, L));
                // warm glow round a low sun
                c += _Hor.rgb * pow(sd, 5) * 0.35 * saturate(1 - L.y * 2.5) * (1 - night);
                // lane S: and a clear, bright corona hugging it, so dawn and dusk have a sun to look at, not a pale smear
                half3 sT = _MainLightColor.rgb / max(max(_MainLightColor.r, _MainLightColor.g), max(_MainLightColor.b, 0.01));
                c += sT * (pow(sd, 48) * 0.5 + pow(sd, 14) * 0.12) * saturate(1 - L.y * 3) * (1 - night) * (1 - storm) * smoothstep(-0.04, 0.02, d.y);
                // a wide warm glow round a low sun, and the pink band that rises opposite it at dawn and dusk
                half low = saturate(1 - abs(L.y) * 4) * (1 - night * 0.7);
                c += _Hor.rgb * pow(sd, 2) * 0.12 * low * smoothstep(-0.02, 0.15, d.y);
                half anti = saturate(-dot(normalize(d.xz + 1e-4), normalize(L.xz + 1e-4)) * 0.6 + 0.4);
                c += half3(0.60, 0.30, 0.42) * low * anti * anti * smoothstep(0.0, 0.07, y) * smoothstep(0.32, 0.08, y) * 0.32 * (1 - _BeetAtmo.y);
                // by day: the air glows white-gold round the sun and deepens away from it, with a thin bright band of haze
                // along the horizon, so the sky has depth instead of one even blue
                half day = (1 - night) * (1 - low * 0.6) * (1 - storm);
                half3 sunTint = _MainLightColor.rgb / max(max(_MainLightColor.r, _MainLightColor.g), max(_MainLightColor.b, 0.01));
                c += sunTint * (pow(sd, 3) * 0.16 + pow(sd, 12) * 0.12) * day;
                c *= lerp(1, half3(0.84, 0.90, 1.0), saturate(-dot(d, L) * 0.8 + 0.2) * smoothstep(0.1, 0.8, y) * day);
                c = lerp(c, _Hor.rgb * half3(1.04, 1.03, 1.0), exp(-y * 30) * smoothstep(-0.01, 0.01, d.y) * 0.25 * day);
                c = lerp(c, unity_FogColor.rgb, smoothstep(0.10, 0.0, d.y) * 0.85);

                // stars and moon, behind the clouds
                half3 sky = c;
                if (night > 0.01)
                {
                    float3 q = d * 260;
                    float3 cell = floor(q);
                    float h = hash(cell);
                    float3 off = float3(hash(cell + 7.1), hash(cell + 3.7), hash(cell + 1.3)) - 0.5;
                    float st = smoothstep(0.08, 0.0, length(frac(q) - 0.5 - off * 0.6)) * step(0.965, h);
                    st *= 0.6 + 0.4 * sin(_Time.y * (2 + h * 5) + h * 40);
                    sky += half3(0.85, 0.9, 1.0) * st * 2.2 * night * smoothstep(0.02, 0.2, d.y);
                    // the Milky Way, a faint band
                    float band = exp(-pow(dot(d, normalize(float3(0.3, 0.55, 0.78))) * 4.5, 2));
                    half mw = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, d.xz / (y + 0.3) * 0.4, 0).b;
                    sky += half3(0.30, 0.26, 0.48) * band * mw * 0.22 * night;
                    float3 M = normalize(_BeetMoon.xyz);
                    float md = dot(d, M);
                    float disc = smoothstep(0.99955, 0.99975, md);
                    // phase: a second, offset disc takes a bite out of the moon
                    float3 side = normalize(cross(M, float3(0, 1, 0)) + 1e-4);
                    float3 Ms = normalize(M + side * (_BeetMoon.w - 0.5) * 0.06);
                    float bite = smoothstep(0.99955, 0.99975, dot(d, Ms)) * (1 - abs(_BeetMoon.w - 0.5) * 2) ;
                    half crater = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, (d.xz - M.xz) * 18, 0).g;
                    half moon = disc * (1 - bite * 0.92);
                    sky += half3(1.0, 0.97, 0.86) * moon * (1.6 - crater * 0.5) * night;
                    sky += half3(0.55, 0.6, 0.9) * (pow(saturate(md), 600) * 0.35 + pow(saturate(md), 40) * 0.06) * night;
                }
                c = sky;

                // sun disc and halo
                half above = smoothstep(-0.03, 0.02, d.y);
                half3 sunC = _MainLightColor.rgb / max(max(_MainLightColor.r, _MainLightColor.g), max(_MainLightColor.b, 0.01));
                half disc = (pow(sd, 1100) * 5 + pow(sd, 260) * 0.6) * above * (1 - night);
                half halo = pow(sd, 24) * 0.16 + pow(sd, 6) * 0.05;

                // two cloud layers: low puffy cumulus, high thin streaks; storms fill the sky
                half cover = saturate(_BeetCloud.x + storm);
                float2 u = d.xz / (y + 0.16) * 0.9 + _Time.y * _BeetCloud.yz;
                float k = cl(u), s = cl(u + L.xz * 0.10);
                half th = lerp(0.66, 0.30, cover);
                half m = smoothstep(th - 0.03, th + 0.05, k) * smoothstep(0.015, 0.12, d.y);
                half dens = smoothstep(th, th + 0.25, k);
                half3 cc = lerp(_Cloud.rgb, _Shade.rgb, saturate(smoothstep(-0.02, 0.07, s - th + 0.02) * 0.85 + dens * 0.25));
                cc += sunC * pow(sd, 10) * (1 - dens) * 0.9 * (1 - night);  // silver lining
                // thick cloud has a heavier, bluer core, and far clouds sink into the haze near the horizon
                cc = lerp(cc, cc * half3(0.80, 0.84, 0.95), dens * dens * 0.6 * (1 - night));
                cc = lerp(cc, lerp(_Hor.rgb, unity_FogColor.rgb, 0.5), exp(-y * 9) * 0.55 * (1 - storm));
                cc = lerp(cc, cc * half3(0.38, 0.40, 0.46), storm * (0.6 + dens * 0.4));
                cc += half3(0.8, 0.85, 1.0) * flash * (0.6 + dens);
                half3 high = 0;
                half hm = 0;
            #if !defined(_BEETS_LOW)
                float2 u2 = d.xz / (y + 0.35) * 0.55 + _Time.y * _BeetCloud.yz * 0.45 + 13.1;
                half w1 = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u2 * float2(0.05, 0.16), 0).b;
                half w2 = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u2 * 0.5, 0).r;
                hm = smoothstep(0.55, 0.85, w1 + (w2 - 0.5) * 0.35) * _BeetCloud.w * smoothstep(0.05, 0.3, d.y) * 0.55 * (1 - storm);
                high = lerp(_Cloud.rgb, _Hor.rgb, 0.35) + sunC * pow(sd, 6) * 0.5 * (1 - night);
            #endif
                c = lerp(c, high, hm);
                c += sunC * (disc * (1 - m) * (1 - hm * 0.6) + halo * (1 - m * 0.7) * (1 - storm * 0.8)) * (1 - night * 0.9);
                c = lerp(c, cc, m * 0.96);
                // the storm darkens the whole sky towards grey-violet
                c = lerp(c, half3(0.20, 0.22, 0.27) * (1 - night * 0.7) + flash * 0.5, storm * 0.8 * smoothstep(-0.05, 0.3, d.y));
                c = lerp(c, half3(0.012, 0.01, 0.012), _BeetCave);
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
