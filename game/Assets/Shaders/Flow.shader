Shader "Beets/Flow"
{
    // Moving water that isn't the sea. _Kind picks the look:
    // (_Kind sets the keyword _KIND_*; the scene builder enables it on each material)
    //  0 surface: fountain bowls and spouts (Water2), the waterfall's plunge pool (Pool). Rings spread from _Ring.xy
    //    (object space xz) at a wavelength scaled by _Ring.z; vertical faces get falling streaks.
    //  1 fall: a falling sheet. UV x = width code + across (floor = width in metres, frac = 0..1 across), UV y = metres
    //    down from the lip. Fast streaks, white aerated water at the lip and base (white vertex colour), ragged edges.
    //  2 stream: UV x as for falls, UV y = metres downstream. Flowing ripples, foam lines along both banks.
    //  3 foam: churning white water, boils in the vertex shader.
    // Depth tint and soft edge foam use the camera depth texture (off on Low, where it may not exist).
    Properties
    {
        _Tint ("Tint", Color) = (1,1,1,1)
        [KeywordEnum(Surface, Fall, Stream, Foam)] _Kind ("Kind", Float) = 0
        _Speed ("Flow speed m/s", Float) = 6
        _Ring ("Rings: centre xz (object), wavelength scale, strength", Vector) = (0,-0.285,1,1)
        _Deep ("Deep colour", Color) = (0.04,0.26,0.30,1)
        _Clear ("Depth for deep colour, m", Float) = 0.9
        _Foam ("Foam amount", Float) = 0
        _Boil ("Boil (foam: metres)", Float) = 0
        _Churn ("Fountain: landing radius m, churn, sparkle, rim radius (object)", Vector) = (0,0,0,0)
        _Fill ("Fountain: how full the bowl is (Fountain.cs)", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-10" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _BEETS_LOW
            #pragma shader_feature_local _KIND_SURFACE _KIND_FALL _KIND_STREAM _KIND_FOAM
            #include "BeetsCommon.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Tint, _Deep; float4 _Ring, _Churn; float _Kind, _Speed, _Clear, _Foam, _Boil, _Fill;
            CBUFFER_END
            struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; float3 l:TEXCOORD2; float2 uv:TEXCOORD3; };
            #define NOISE(q) SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, q)
            V vert(A i)
            {
                V o; UNITY_SETUP_INSTANCE_ID(i);
                o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n);
                if (_Boil > 0) // white water heaves: two slow noises along the normal
                {
                    half b = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, o.w.xz * 0.21 + o.w.y * 0.13 + _Time.y * float2(0.11, -0.07), 0).g
                           + SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, o.w.zx * 0.37 - _Time.y * float2(0.05, 0.13), 0).r;
                    o.w += o.n * (b - 1) * _Boil;
                }
                o.p = TransformWorldToHClip(o.w); o.c = half4(Srgb(i.c.rgb), i.c.a); o.l = i.p.xyz; o.uv = i.uv;
                return o;
            }
            // how far the scene behind lies past this pixel, in metres (large when there's no depth texture)
            float Behind(float4 p)
            {
            #if defined(_BEETS_LOW)
                return 0.6;
            #else
                return max(0, LinearEyeDepth(SampleSceneDepth(p.xy / _ScaledScreenParams.xy), _ZBufferParams) - p.w);
            #endif
            }
            half4 frag(V i):SV_Target
            {
                float t = _Time.y;
                half3 v = normalize(GetWorldSpaceViewDir(i.w)), n = normalize(i.n);
                Light L = GetMainLight(TransformWorldToShadowCoord(i.w), i.w, half4(1, 1, 1, 1));
                half sh = L.shadowAttenuation * CloudShade(i.w) * (1 - _BeetCave * 0.7);
                half3 amb = SampleSH(half3(0, 1, 0));
                // water is lit like everything else, so it dims at dusk and doesn't glow at night
                half3 lit = L.color * (0.25 + 0.55 * sh) + amb * 0.85;
                half3 base = i.c.rgb * _Tint.rgb;
                half aer = saturate((dot(i.c.rgb, half3(0.33, 0.34, 0.33)) - 0.8) * 5); // authored white = aerated water
                float behind = Behind(i.p);
                half3 c; half a;
            #if defined(_KIND_FALL)
                {
                    // ---- a falling sheet -------------------------------------------------------------------------
                    float W = max(1, floor(i.uv.x)), u = frac(i.uv.x), x = u * W, y = i.uv.y;
                    float sp = _Speed * (0.55 + 0.45 * saturate(y / 6)); // it speeds up as it falls
                    half s1 = NOISE(float2(x * 0.52, y * 0.020 - t * sp * 0.020)).b;
                    half s2 = NOISE(float2(x * 0.40 + 0.37, y * 0.024 - t * sp * 0.029)).g;
                    half pk = NOISE(float2(x * 0.08 + 0.11, y * 0.045 - t * sp * 0.05)).r; // pulses that ride down it
                    half st = saturate((s1 * 0.65 + s2 * 0.55 + pk * 0.35 - 0.62) * 2.4);
                    half ed = min(u, 1 - u) * W; // metres in from the nearer edge
                    half rag = NOISE(float2(y * 0.05 - t * sp * 0.05, u * 0.3 + 0.5)).g;
                    half edge = smoothstep(0.0, 0.08 + rag * 0.35, ed);
                    half foot = smoothstep(0.3, 0.0, behind);        // white where it hits the pool or rock
                    half white = saturate(st * 0.62 + aer * 0.7 + foot * 0.65 + (1 - edge) * 0.25); // keep the blue-green body showing between the streaks
                    // up close (lane N) the broad streaks would read as one white wall: split them into ropes and gaps
                    half nearF = saturate(1.6 - i.p.w * (1.0 / 18));
                    half fine = NOISE(float2(x * 2.4 + 0.21, y * 0.07 - t * sp * 0.07)).g;
                    // lane S: from mid-range too the curtain is ropes and sheets of water, not one white card: coarser ropes
                    // (they don't alias at range), with clear green-blue water between them
                    half rope = NOISE(float2(x * 0.95 + 0.63, y * 0.03 - t * sp * 0.03)).b;
                    half ropeK = smoothstep(0.32, 0.68, rope + st * 0.35);
                    white *= lerp(lerp(0.30, 1.05, ropeK), 0.32 + fine * 0.9, nearF) * (1 - foot * 0.25);
                    half3 body = lerp(base * half3(0.24, 0.46, 0.54), half3(0.72, 0.79, 0.84), white);
                    body *= lerp(1, saturate(dot(n, L.direction) * 0.5 + 0.62), 0.5); // a sheet facing away from the sun is in its own shade
                    // the streaks ripple the surface: tilt the normal across them for moving glints
                    half3 tilt = cross(n, half3(0, 1, 0));
                    n = normalize(n + tilt * (s1 - s2) * 0.9 + half3(0, 1, 0) * (pk - 0.5) * 0.4);
                    half f = pow(1 - saturate(dot(n, v)), 4);
                    c = body * lit;
                    c += base * L.color * pow(saturate(dot(-v, L.direction) * 0.7 + 0.3), 3) * (1 - white * 0.5) * 0.55 * sh; // sun through the sheet
                    c = lerp(c, EnvSky(reflect(-v, n)), f * 0.45 * (1 - white));
                    c += L.color * pow(saturate(dot(n, normalize(L.direction + v))), 70) * 1.4 * sh * (0.4 + st);
                    a = lerp(0.34, 0.95, saturate(white * 1.1 + aer * 0.4 + foot * 0.6)) * edge * saturate(behind * 4 + 0.15);
                    c *= 1 - _BeetAtmo.x * 0.4; // white water is the brightest thing about at night: keep it moonlit, not glowing
                }
            #elif defined(_KIND_FOAM)
                {
                    // ---- churning white water --------------------------------------------------------------------
                    float2 q = i.w.xz + i.w.y * 0.6;
                    half f1 = NOISE(q * 0.55 + float2(t * 0.21, -t * 0.17)).b, f2 = NOISE(q * 0.31 - float2(t * 0.09, t * 0.23)).g;
                    half fo = saturate((f1 + f2 - 0.72) * 2.2);
                    half nv = saturate(dot(n, v));
                    // lane S: churned water is mostly green-grey with white only on the crests, and torn, so the pool shows through
                    c = lerp(half3(0.22, 0.36, 0.40), half3(0.74, 0.78, 0.80), fo) * lit * _Tint.rgb;
                    c += L.color * pow(saturate(dot(-v, L.direction)), 4) * 0.18 * sh; // backlit spray glows
                    a = saturate(smoothstep(0.08, 0.55, fo) * 0.85 + 0.1) * smoothstep(0.0, 0.45, nv) * saturate(behind * 3) * _Tint.a; // soft rims and contacts
                }
            #else
                {
                    // ---- a surface: fountain bowls, the plunge pool, the stream ------------------------------------
                    half flat = smoothstep(0.6, 0.8, n.y);
                    half3 m = half3(0, 1, 0); half foam = 0, ringc = 0, glint = 0;
                #if defined(_KIND_STREAM)
                    {
                        float W = max(1, floor(i.uv.x)), u = frac(i.uv.x), x = u * W, y = i.uv.y, sp = _Speed;
                        half2 r1 = NOISE(float2(x * 0.16, y * 0.10 - t * sp * 0.10)).rg - NOISE(float2(x * 0.23 + 0.3, y * 0.17 - t * sp * 0.13)).gb;
                        m = normalize(half3(r1.x * 0.9, 1, r1.y * 0.9));
                        // foam lines hug both banks, torn into strands by the current; flecks drift down the middle
                        half bank = 1 - saturate(min(u, 1 - u) * W / 0.55);
                        half fl = NOISE(float2(x * 0.55, y * 0.06 - t * sp * 0.06)).b;
                        foam = smoothstep(0.45, 0.75, bank * 0.85 + fl * 0.55 - 0.1);
                        foam += smoothstep(0.62, 0.72, NOISE(float2(x * 0.3 + 0.7, y * 0.09 - t * sp * 0.09)).b) * 0.45 * (1 - bank);
                        foam += saturate(1 - y / 6) * smoothstep(0.35, 0.6, fl) * 0.8; // still white where it leaves the pool
                    }
                #else
                    {
                        float2 q = i.l.xz - _Ring.xy; float d = length(q), k = _Ring.z;
                        half ring = sin(d * 46 * k - t * 9) * exp(-d * 4.2 * k);
                        half nz = NOISE(i.w.xz * 0.35 + t * 0.05).r - 0.5;
                        half churn = exp(-d * 1.6 * k) * _Foam;
                        half2 cn = (NOISE(i.w.xz * 0.6 + t * float2(0.13, -0.11)).gb - 0.5) * churn * 1.6;
                        m = normalize(half3(q.x / max(d, 0.01) * ring * 0.35 * _Ring.w + nz * 0.25 + cn.x, 1,
                                            q.y / max(d, 0.01) * ring * 0.35 * _Ring.w + nz * 0.2 + cn.y));
                        ringc = smoothstep(0.35, 0.9, ring) * 0.5 * _Ring.w;
                        // foam rings drift out from where the water lands, breaking up as they go
                        half lace = NOISE(i.w.xz * 0.45 + t * float2(0.02, 0.03)).g;
                        half band = smoothstep(0.55, 0.85, sin(d * 7 * k - t * 2.2) * 0.5 + 0.5) * smoothstep(0.45, 0.62, lace);
                        foam = (band * exp(-d * 0.5 * k) * 0.45 + smoothstep(0.25, 0.85, churn * (0.7 + lace * 0.6))) * _Foam;
                        // a fountain bowl (lane N): the spout's water boils white where it lands, a torn ring of foam stands
                        // round the splash, bubbles drift out from it and gather as lace round the rim; the chop glints
                        UNITY_BRANCH if (_Churn.y > 0)
                        {
                            float R = _Churn.x, e = d / R;
                            half boil = exp(-e * e);
                            float2 bq = i.l.xz * 9;
                            half b1 = NOISE(bq + float2(t * 1.7, -t * 1.3)).g, b2 = NOISE(bq * 1.7 - float2(t * 1.1, t * 2.1)).b;
                            m = normalize(m + half3(b1 - 0.5, 0, b2 - 0.5) * (boil * 2.2 + 0.06));
                            half fr = exp(-(e - 1.3) * (e - 1.3) * 2.5) * smoothstep(0.3, 0.75, b2 + b1 * 0.5);
                            // bubbles carried outward: two phases of a scrolling pattern, each hidden while it resets
                            float2 dir = q / max(d, 0.02); float ph = frac(t * 0.3);
                            half bA = NOISE(i.l.xz * 6.5 - dir * ph * 0.3).b, bB = NOISE(i.l.xz * 6.5 + 0.43 - dir * frac(ph + 0.5) * 0.3).b;
                            half bub = smoothstep(0.7, 0.84, lerp(bA, bB, abs(ph * 2 - 1))) * smoothstep(R * 0.9, R * 2.2, d) * exp(-d * 2.2);
                            float rr = length(i.l.xz);
                            half lace2 = NOISE(i.l.xz * 4.5 + float2(t * 0.05, -t * 0.04)).g;
                            half rim = smoothstep(_Churn.w * 0.8, _Churn.w * 0.97, rr) * smoothstep(0.3, 0.55, lace2);
                            foam = max(foam, saturate(boil * (0.6 + b1 * 0.6) + fr * 0.8 + bub * 0.55 + rim * 0.95) * _Churn.y * flat);
                            // sparkle: wavelets that face the light just so, twinkling as they pass
                            half tw = NOISE(i.l.xz * 11 + t * float2(0.9, -0.7)).r * NOISE(i.l.xz * 16 - t * float2(0.6, 1.1)).g;
                            glint = smoothstep(0.5, 0.6, tw) * _Churn.z; // sparse: a few points at a time
                        }
                    }
                #endif
                    // vertical faces (a spout, the lip of a bowl) get streaks running down
                    half st = NOISE(float2((i.w.x + i.w.z) * 1.1, i.w.y * 0.12 + t * 0.9)).r;
                    if (_Churn.y > 0) st = NOISE(float2((i.l.x + i.l.z) * 14, i.l.y * 2.6 + t * 2.4)).r; // a spout: quick ripples down the jet
                    n = normalize(lerp(n, m, flat));
                    half nv = saturate(dot(n, v));
                    half f = 0.03 + 0.97 * pow(1 - nv, 5);
                    // depth: clear over the bed and tinted where it's deep, with a foam lip where it meets the bank
                    half deep = 1 - exp(-behind / max(_Clear, 0.05));
                    half3 body = lerp(base, _Deep.rgb * _Tint.rgb, deep);
                    half lipN = NOISE(i.w.xz * 0.8 + t * 0.04).g;
                #if !defined(_BEETS_LOW)
                    foam += smoothstep(0.16, 0.03, behind + (lipN - 0.5) * 0.12) * max(_Foam * 0.9, 0.35) * flat;
                #endif
                    foam = saturate(foam + (1 - flat) * smoothstep(0.45, 0.75, st) * 0.7 + aer * 0.6);
                    c = body * lit;
                    c = lerp(c, EnvSky(reflect(-v, n)) * (0.75 + 0.25 * sh), f * 0.85 + 0.06);
                    c += ringc * lit * flat;
                    c = lerp(c, lit * half3(0.72, 0.77, 0.80), foam);
                    half3 hv = normalize(L.direction + v); half nh = saturate(dot(n, hv));
                    c += L.color * (pow(nh, 300) * 5 + pow(nh, 60) * 0.25 + pow(nh, 16) * glint * 4) * sh * (1 - _BeetCave) * (1 - foam);
                    a = lerp(0.42 + deep * 0.5, 0.75 + st * 0.2, 1 - flat) + f * 0.35 + foam;
                    a = saturate(a) * _Tint.a;
                    // a fountain bowl (lane S, then lane W): clean, shallow water over a pale stone floor. The floor shows bright
                    // through blue-cyan water (red soaked up first, a hint of the buff's colour), with the sun's caustics on it;
                    // the surface mirrors the sky, and round the far side the bowl's own wall, mostly at grazing angles; the
                    // bowl itself and its coins still show through near the rim, where it is shallowest
                    UNITY_BRANCH if (_Churn.y > 0 && flat > 0.5)
                    {
                        half3 tone = _Tint.rgb / max(max(_Tint.r, _Tint.g), max(_Tint.b, 1e-3));
                        float dep = behind;
                    #if defined(_BEETS_LOW)
                        dep = 0.17 * saturate(1 - dot(i.l.xz, i.l.xz) / (_Churn.w * _Churn.w)) + 0.02; // the bowl's own shape
                    #endif
                        dep = min(dep, 0.5);
                        half T = exp(-dep * 5.0) * 0.55;                                  // how much of the real bowl shows through
                        // the floor seen through the water: pale stone in the bowl's soft shade, sun caustics dancing on it
                        float2 cq = i.l.xz * 3.2 + n.xz * 0.12;
                        half ca = NOISE(cq * 0.9 + t * float2(0.11, 0.07)).r, cb = NOISE(cq * 1.13 + 0.37 - t * float2(0.09, 0.12)).g;
                        half web = pow(saturate(1 - abs(ca - cb) * 4.5), 5);
                        half3 floorL = half3(0.60, 0.60, 0.55) * (amb * 1.05 + L.color * 0.62 * sh) + L.color * web * sh * 0.42 * (1 - _BeetCave);
                        half3 ab = lerp(half3(2.4, 0.95, 0.38), (1.08 - tone) * 2.4 + 0.25, 0.25);     // per metre: red first, so cyan
                        half3 body = floorL * exp(-ab * (dep * 2.3 + 0.09)) + half3(0.02, 0.06, 0.07) * tone * lit; // and the water's own glow
                        // the reflection: trace the mirrored ray to the bowl's wall (a cylinder at the rim radius)
                        float3 ctr = float3(unity_ObjectToWorld._m03, unity_ObjectToWorld._m13, unity_ObjectToWorld._m23);
                        float Rw = _Churn.w * length(float3(unity_ObjectToWorld._m00, unity_ObjectToWorld._m10, unity_ObjectToWorld._m20));
                        half3 rr = reflect(-v, normalize(lerp(half3(0, 1, 0), n, 0.35)));
                        float2 o2 = i.w.xz - ctr.xz; float ra = max(dot(rr.xz, rr.xz), 1e-4), rb = dot(o2, rr.xz), rc = dot(o2, o2) - Rw * Rw;
                        float hitH = (-rb + sqrt(max(rb * rb - ra * rc, 0))) / ra * rr.y;
                        half rimH = 0.075 + 0.145 * (1 - _Fill);
                        half3 wall = half3(0.52, 0.49, 0.44) * (amb * 0.8 + L.color * 0.3 * sh);
                        // above the rim: the fountain's stele (a stone slab 0.7 m behind the bowl's centre, with its beet), or sky
                        float3 fw = normalize(float3(unity_ObjectToWorld._m02, unity_ObjectToWorld._m12, unity_ObjectToWorld._m22));
                        float3 rt = normalize(float3(unity_ObjectToWorld._m00, unity_ObjectToWorld._m10, unity_ObjectToWorld._m20));
                        float dn = dot(rr, fw), ts = dot(ctr - fw * 0.7 - i.w, fw) / (abs(dn) > 1e-3 ? dn : -1e-3);
                        float3 hs = i.w + rr * ts - ctr; float sx = dot(hs, rt), sy = hs.y;
                        half stele = step(0, ts) * step(dn, 0) * step(abs(sx), 0.56) * step(sy, 0.46 + sqrt(saturate(0.3136 - sx * sx)));
                        half3 slab = half3(0.30, 0.28, 0.25) * (amb * 0.85 + L.color * 0.3 * sh);
                        slab = lerp(slab, half3(0.22, 0.03, 0.10) * (amb + L.color * 0.4 * sh), step(length(float2(sx, (sy - 0.52) * 0.8)), 0.17)); // the beet
                        half3 refl = lerp(wall, lerp(EnvSky(rr) * (0.75 + 0.25 * sh), slab, stele), smoothstep(rimH - 0.012, rimH + 0.025, hitH));
                        half F = 0.05 + 0.95 * pow(1 - nv, 5);
                        half3 spk = L.color * (pow(nh, 300) * 5 + pow(nh, 60) * 0.25 + pow(nh, 16) * glint * 4) * sh * (1 - _BeetCave);
                        half aw = 1 - T * (1 - F);
                        half3 cw = (body * (1 - T) * (1 - F) + refl * F) / max(aw, 1e-3) + ringc * lit * 0.5 + spk;
                        c = lerp(cw, lit * half3(0.78, 0.82, 0.84), foam);
                        a = saturate(aw + foam) * _Tint.a;
                    }
                }
            #endif
                return half4(BeetFog(c, i.w), saturate(a));
            }
            ENDHLSL
        }
    }
}
