Shader "Beets/Terrain"
{
    Properties { _Splat ("Splat", 2D) = "black" {} _Splat2 ("Splat 2: snow, red rock, bog mud, wet", 2D) = "black" {} _Splat3 ("Splat 3: furrow direction, beets, field tone", 2D) = "black" {} _Ground ("Ground detail", 2D) = "gray" {} _Rock ("Rock", 2D) = "gray" {} _GroundN ("Ground micro normals", 2D) = "gray" {} _RockN ("Rock micro normals", 2D) = "gray" {} _Rect ("World rect", Vector) = (-150,-300,480.5,450.5) _CaveMode ("Cave", Float) = 0 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "BeetsCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Rect; float _CaveMode;
        CBUFFER_END
        TEXTURE2D(_BeetCrop); SAMPLER(sampler_BeetCrop); float4 _BeetCropRect; float _BeetFar;
        TEXTURE2D(_Splat); SAMPLER(sampler_Splat); TEXTURE2D(_Splat2); TEXTURE2D(_Splat3); TEXTURE2D(_Ground); SAMPLER(sampler_Ground); TEXTURE2D(_Rock); SAMPLER(sampler_Rock); TEXTURE2D(_GroundN); TEXTURE2D(_RockN);
        struct A { float4 p:POSITION; float3 n:NORMAL; };
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _BEETS_LOW
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; };
            V vert(A i) { V o; o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n); o.p = TransformWorldToHClip(o.w); return o; }
            half4 frag(V i):SV_Target
            {
                half3 n = normalize(i.n);
                float2 uv = (i.w.xz - _Rect.xy) / _Rect.zw;
                half4 nz = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.011);
                half4 nf = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.13);
                float2 suv = uv + (nf.rg - 0.5) * 0.0032;
                half4 s = SAMPLE_TEXTURE2D(_Splat, sampler_Splat, suv);
                half4 s2 = SAMPLE_TEXTURE2D(_Splat2, sampler_Splat, suv);
                half4 g = SAMPLE_TEXTURE2D(_Ground, sampler_Ground, i.w.xz * 0.14);
                half4 g2 = SAMPLE_TEXTURE2D(_Ground, sampler_Ground, i.w.xz * 0.031 + 0.3);
                half e = (g.r - 0.5) * 0.5;
                half3 grass = lerp(half3(0.115, 0.36, 0.035), half3(0.29, 0.53, 0.075), saturate(nz.r * 0.7 + nf.g * 0.35 + (g2.r - 0.5)));
                grass *= 0.62 + g.r * 0.75;
                // carry the grass blades' meadow patches into the ground, so blades fade into ground of their own colour
                grass *= lerp(1, MeadowA(nz).rgb, 0.6) * half3(0.94, 0.96, 1.04);
                // broad swathes a few hundred metres across, lush and blue-green in the hollows, sun-bleached on the rises,
                // and darker on slopes: from the air the land never reads as one even green. Up close the blades cover it.
                float gd0 = distance(i.w, _WorldSpaceCameraPos);
                half4 nm = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.0031 + 0.37);
                half mk = lerp(0.55, 1, saturate(gd0 * (1.0 / 90)));
                grass *= lerp(1, lerp(lerp(half3(0.72, 0.90, 1.08), half3(0.80, 0.94, 0.86), _BeetAir), half3(1.18, 1.04, 0.72), smoothstep(0.3, 0.72, nm.r)) * (0.82 + nm.g * 0.36), mk);
                // and seen from afar the grass is a deeper, cooler green than the sunlit lime of the blades at your feet
                // (lane S: gentler than before, the air's own blue comes from BeetFog; this stacked on it read teal from the air)
                // (lane W: not from the air, where the island should read as the first game's sunny yellow-green, warmer
                // than the lime underfoot, not emerald; _BeetAir is 0 on the ground, so the walking views keep their look)
                grass *= lerp(1, half3(0.86, 0.97, 1.05), saturate(gd0 * (1.0 / 160)) * 0.8 * (1 - _BeetAir));
                grass *= lerp(1, half3(1.10, 1.02, 0.66), _BeetAir * saturate(gd0 * (1.0 / 60)));
                grass *= lerp(1, half3(0.80, 0.84, 0.80), saturate((0.97 - n.y) * 5) * 0.8);
                half3 soil = lerp(half3(0.155, 0.062, 0.028), half3(0.30, 0.135, 0.06), saturate(g.g * 1.3 - 0.25 + (g2.g - 0.5)));
                // ploughed fields: ridges and damp troughs at each field's own angle (splat3), each field a tone of its own,
                // fresh-turned and dark, or dry and pale. The rows fade to their average before they get small enough to shimmer.
                half4 s3 = SAMPLE_TEXTURE2D(_Splat3, sampler_Splat, suv);
                half2 fd = s3.rg * 2 - 1;
                half infield = saturate(dot(fd, fd) * 16); // the direction fades to nothing between fields: yards and camps stay unploughed
                fd *= rsqrt(max(dot(fd, fd), 1e-4));
                half fc = sqrt(saturate(0.5 + fd.x * 0.5)), fs = sqrt(saturate(0.5 - fd.x * 0.5)) * (fd.y < 0 ? -1 : 1);
                float fph = dot(i.w.xz, float2(-fs, fc)) * (1.0 / 0.95) + (nz.g - 0.5) * 1.5;
                half rows = saturate(1.5 - fwidth(fph) * 3.5) * infield;
                float fsn, fcs; sincos(fph * 6.2831853, fsn, fcs);
                half ridge = 0.5 + 0.5 * fcs;
                half ft2 = frac(s3.a * 7.31);
                half3 soilT = soil * lerp(half3(0.64, 0.60, 0.56), half3(1.5, 1.36, 1.12), s3.a) * lerp(half3(1.12, 0.96, 0.88), half3(0.96, 1.0, 1.0), ft2) * lerp(1, 0.86, s3.b);
                soil = soilT * lerp(0.86, lerp(0.56, 1.16, ridge * ridge * (3 - 2 * ridge)), rows) + half3(0.02, 0.015, 0.008) * ridge * rows * s3.a;
                // tramlines every 7 m, where the tractor runs: they still read from the air long after the rows have gone
                float tph = fph * (0.95 / 7.0) + s3.a * 3;
                half tram = smoothstep(0.035, 0.0, abs(frac(tph) - 0.5) - 0.02) * saturate(1.3 - fwidth(tph) * 6) * infield * (1 - s3.b * 0.5);
                soil = lerp(soil, soilT * half3(1.28, 1.2, 1.08) + half3(0.03, 0.025, 0.015), tram * 0.7);
                // lane AA: the headland round a field, where the tractor turns: trodden dry and pale. From the air it is the light
                // rim that cuts each field out of the grass (a farm's field edges), where it used to be a dark damp ring.
                half far0 = saturate(max(_BeetAir, saturate(gd0 * (1.0 / 160) - 0.35)) * (1 + _AAf1));
                half headl = (1 - smoothstep(0.25, 0.6, s3.b)) * infield * far0;
                soil = lerp(soil, half3(0.40, 0.29, 0.17) * (0.8 + g.r * 0.4) * lerp(1, 0.85, ridge * rows), headl * 0.8);
                half3 path = lerp(half3(0.30, 0.20, 0.12), half3(0.60, 0.47, 0.33), saturate((g.b - 0.36) * 3.2));
                half3 sand = half3(0.83, 0.62, 0.29) * (0.6 + g.a * 0.8);
                // cliffs get their rock from the side, or it would smear down the slope; skip the 4 texture fetches on flat ground
                float3 wdx = ddx(i.w), wdy = ddy(i.w);
                half2 sw = 0; half rt = 0.5h, rl = 0.5h, strata = 0.5h;
                half3 rock = half3(0.32h, 0.315h, 0.33h);
                UNITY_BRANCH if (n.y < 0.975h || s2.g > 0.04h || s2.r > 0.04h || i.w.y < -15.0)
                {
                    sw = pow(abs(n.xz), 3); sw /= (sw.x + sw.y + 1e-3);
                    rt = SAMPLE_TEXTURE2D_GRAD(_Rock, sampler_Rock, i.w.zy * 0.17, wdx.zy * 0.17, wdy.zy * 0.17).r * sw.x
                       + SAMPLE_TEXTURE2D_GRAD(_Rock, sampler_Rock, i.w.xy * 0.17, wdx.xy * 0.17, wdy.xy * 0.17).r * sw.y;
                    rl = SAMPLE_TEXTURE2D_GRAD(_Rock, sampler_Rock, i.w.zy * 0.045 + 0.4, wdx.zy * 0.045, wdy.zy * 0.045).r * sw.x
                       + SAMPLE_TEXTURE2D_GRAD(_Rock, sampler_Rock, i.w.xy * 0.045 + 0.4, wdx.xy * 0.045, wdy.xy * 0.045).r * sw.y;
                    strata = 0.5 + 0.5 * sin(i.w.y * 5.2 + rl * 9 + nz.g * 6);
                    rock = lerp(half3(0.135, 0.14, 0.165), half3(0.50, 0.49, 0.50), saturate(rt * 0.95 + (rl - 0.5) * 0.9 + (strata - 0.5) * 0.16));
                }
                half3 alb = grass;
                alb = lerp(alb, sand, smoothstep(0.35, 0.6, s.b + e));
                // height-based blends: the path's stones poke out into the grass, clods break the edge of a field
                half sp = s.g + e * 0.6 + (g.b - 0.47) * 0.9;
                half ss = s.r + e * 0.7 + (g.g - 0.45) * 0.6;
                half wp = smoothstep(0.36, 0.52, sp), ws = smoothstep(0.32, 0.50, ss);
                // trodden, sun-dried grass along a path, and a band of dark damp soil round each field
                half nearP = smoothstep(0.12, 0.34, sp) * (1 - wp);
                alb = lerp(alb, alb * half3(1.25, 1.05, 0.6) + half3(0.05, 0.03, 0), nearP * 0.55 * (1 - ws));
                half edge = smoothstep(0.14, 0.36, ss) * (1 - smoothstep(0.42, 0.62, ss));
                alb = lerp(alb, path, wp);
                // gaps between path stones sit lower and darker
                half gaps = lerp(1, smoothstep(0.36, 0.5, g.b), wp * 0.6);
                alb *= gaps;
                alb = lerp(alb, soil, ws);
                // past the distance the beets stop being drawn, paint their leaves in rows where the crop map says beets
                // still stand, so a far field reads as a crop from the air (and a harvested one as soil)
                if (_BeetFar > 1)
                {
                    half crop = SAMPLE_TEXTURE2D(_BeetCrop, sampler_BeetCrop, (i.w.xz - _BeetCropRect.xy) * _BeetCropRect.zw).r;
                    // (lane AA: by 3D distance, as BeetWorld culls the beets: from high up, where no beet is drawn, the old flat
                    // distance left the near fields as bare soil: the dark ovals of the fly-over)
                    half farK = smoothstep(_BeetFar * 0.78, _BeetFar * 0.95, gd0) * smoothstep(0.05, 0.6, crop);
                    // lane AD: only where a far crop shows (town, yards, near ground and harvested fields skip the canopy maths:
                    // lane AA's FieldLook cost town High ~0.4 ms); the derivative is taken outside the branch
                    float acr = dot(i.w.xz, float2(-fs, fc));
                    float acrW = fwidth(acr);
                    UNITY_BRANCH if (farK * ws > 0.001)
                    {
                    // lane S: the same canopy the far beets are pre-filtered to (Plants.shader BeetCanopy), with each field's
                    // own growth: lusher and bluer in one, yellowing in another, patchy within, so fields read as crops
                    // (lane W: the same rows as the far beets in Plants.shader: lit leaf on the ridges, red stems and shade between)
                    // too fine to draw, the rows fade to their average (the ridges a little favoured: from above they hide the troughs)
                    half rk = lerp(0.62, ridge * ridge * (3 - 2 * ridge), rows / max(infield, 1e-3));
                    half3 leaf = BeetCanopy(i.w.xz) * lerp(half3(0.92, 0.98, 1.06), half3(1.12, 1.04, 0.82), ft2);
                    // lane AA: each field its own crop, drilled in lands and passes, growing in patches (FieldLook)
                    half thinF; leaf *= FieldLook(s3, acr, nz, acrW, true, thinF);
                    leaf = lerp(leaf, lerp(half3(0.16, 0.05, 0.04), leaf * 0.55, rk), (1 - rk) * infield * 0.62) * lerp(1, 1.12, rk * infield);
                    leaf = lerp(leaf, half3(0.17, 0.055, 0.05), 0.045);   // red stems show through everywhere
                    leaf = lerp(leaf, soilT * 0.9, max(tram * 0.6, thinF * infield));        // tramlines stay bare, thin patches show soil
                    // the canopy edge: the outer row stands in its own shadow against the bare headland
                    leaf *= lerp(lerp(0.72, 0.9, far0), 1, smoothstep(0.35, 0.85, crop));   // (lane AA: less of a dark rim from the air)
                    alb = lerp(alb, leaf, farK * ws);
                    }
                }
                alb *= 1 - edge * (0.12 + 0.3 * nf.b) * (1 - far0 * 0.7);
                // and outside it a verge of long, sun-dried grass, uncut round the field: a straw-pale outline from the air
                alb = lerp(alb, alb * half3(1.28, 1.12, 0.62) + half3(0.04, 0.03, 0.0), smoothstep(0.02, 0.2, ss) * (1 - ws) * far0 * 0.7);
                alb = lerp(alb, rock, smoothstep(0.80, 0.70, n.y + (nf.r - 0.5) * 0.16 + (g.r - 0.5) * 0.18));
                if (i.w.y < -15)
                {
                    half3 floorc = lerp(half3(0.16, 0.10, 0.10), half3(0.40, 0.27, 0.22), saturate(g.b * 1.4 - 0.2 + (nz.r - 0.5) * 0.6));
                    alb = lerp(floorc, soil * 1.15, smoothstep(0.28, 0.58, s.r + e));
                    alb = lerp(alb, rock * half3(0.92, 0.80, 1.08), smoothstep(0.86, 0.70, n.y + (nf.r - 0.5) * 0.2));
                    // lane AA: pale mineral silt in drifts, so the floor isn't one murky brown
                    half silt = smoothstep(0.55, 0.75, nz.b + (g.g - 0.5) * 0.4) * (1 - smoothstep(0.3, 0.6, s.r + e));
                    alb = lerp(alb, half3(0.44, 0.40, 0.52) * (0.8 + g.r * 0.4), silt * 0.7 * (1 + min(_AAf2, 0)));
                }
                // second splat (from world.py when present): red canyon rock, bog mud, snow, wet ground
                half3 red = lerp(half3(0.42, 0.13, 0.06), half3(0.78, 0.36, 0.18), saturate(rt * 0.9 + (strata - 0.5) * 0.5 + (rl - 0.5) * 0.6));
                alb = lerp(alb, red, smoothstep(0.3, 0.6, s2.g + e));
                half3 mud = lerp(half3(0.10, 0.09, 0.035), half3(0.22, 0.20, 0.08), saturate(g.g * 1.2 - 0.2 + (g2.g - 0.5)));
                alb = lerp(alb, mud, smoothstep(0.3, 0.6, s2.b + e));
                // only on ground flat enough to hold it: the shelf walls in the Peaks stay rock, with snow lying along their ledges
                half settle = smoothstep(0.74, 0.88, n.y + (nf.r - 0.5) * 0.2 + (g.r - 0.5) * 0.1);
                half snow = max(smoothstep(0.3, 0.6, s2.r + e), SnowAt(i.w, n.y)) * settle;
                // cold rock in the Peaks is bluer and darker, so the white ledges read against it
                alb = lerp(alb, rock * half3(0.78, 0.86, 1.05), smoothstep(0.3, 0.6, s2.r + e) * (1 - settle));
                // snow: wind-blown drifts and ripples, blue in the hollows, so a snowfield never reads as flat white
                half rip = 0.5 + 0.5 * sin(dot(i.w.xz, float2(0.83, 0.55)) * 1.6 + nf.g * 5 + g2.r * 3);
                half3 snowc = lerp(half3(0.36, 0.43, 0.60), half3(0.62, 0.67, 0.77), saturate(nz.r * 1.5 - 0.2 + (g2.r - 0.5) * 0.8));
                alb = lerp(alb, snowc * (0.74 + g.r * 0.2 + rip * 0.2) * lerp(1, 0.86, nf.b), snow);
                alb *= lerp(1, 0.55, saturate((0.5 - i.w.y) * 1.2) * step(-10, i.w.y));
                // wet: puddle-dark and glossy, from the splat or from rain
                half wet = saturate(max(s2.a, _BeetAtmo.y * 0.8 * saturate(n.y * 2 - 1)) * (1 - snow) * (0.6 + nz.b * 0.6));
                alb *= 1 - wet * 0.35;
                wet = max(wet, edge * 0.45 * (1 - snow));
                half3 v = normalize(GetWorldSpaceViewDir(i.w));
                half rockW = smoothstep(0.80, 0.70, n.y + (nf.r - 0.5) * 0.16 + (g.r - 0.5) * 0.18);
                // the furrows catch the sun on one side, so a ploughed field reads from the air
                n = normalize(n + half3(-fs, 0, fc) * fsn * 0.55 * rows * ws * (1 - rockW) * (1 - snow));
            #if !defined(_BEETS_LOW)
                // micro normals up close: clods and pebbles in soil, stones in paths, grain in rock faces
                half near = saturate(2.2 - gd0 * (1.0 / 25)) * (1 - _BeetPlain);
                float2 gu = i.w.xz * 0.14; float3 ru = i.w * 0.34;
                float2 gux = ddx(gu), guy = ddy(gu); float3 rux = ddx(ru), ruy = ddy(ru);
                UNITY_BRANCH if (near > 0.001)
                {
                    half4 gn = SAMPLE_TEXTURE2D_GRAD(_GroundN, sampler_Ground, gu, gux, guy);
                    half2 tg = lerp((gn.rg * 2 - 1) * lerp(0.45, 1.1, ws), (gn.ba * 2 - 1) * 1.3, wp * (1 - ws));
                    half rk = rockW * (1 - snow);
                    if (rk > 0.01)
                    {
                        half4 rx = SAMPLE_TEXTURE2D_GRAD(_RockN, sampler_Rock, ru.zy, rux.zy, ruy.zy), rz = SAMPLE_TEXTURE2D_GRAD(_RockN, sampler_Rock, ru.xy, rux.xy, ruy.xy);
                        n = BeetBumpTri(n, half3(sw.x, 0, sw.y), (rx.rg * 2 - 1), 0, (rz.rg * 2 - 1), rk * 1.2 * near);
                        alb *= lerp(1, rx.b * sw.x + rz.b * sw.y, rk * 0.8 * saturate(near));
                    }
                    n = normalize(n + half3(tg.x, 0, tg.y) * (1 - rockW) * (1 - snow * 0.8) * near);
                }
            #endif
                half3 c = BeetLight(i.w, i.p, n, alb, 1, 0, wet * 0.6 + snow * 0.12 + wp * 0.05, v, 0);
                c += EnvSky(reflect(-v, n)) * pow(1 - saturate(dot(n, v)), 5) * wet * 0.6;
                // lane AA: the Underroot's floor: the roots run across it glowing, and moss glows teal in the damp hollows
                // (lane AD: roots in from the walls, branching and tapering, CaveRoots; the derivative outside the branch)
                float cpx = max(length(abs(wdx) + abs(wdy)), 1e-3);
                UNITY_BRANCH if (i.w.y < -15 && _BeetCave > 0.01)
                {
                    half vn, vb;
                    half3 vg = CaveRoots(i.w, 66, 1, 9.2, 0.32 * saturate(1 + _AAf2), cpx, vn, vb);
                    half moss = smoothstep(0.62, 0.8, nz.a + (nf.g - 0.5) * 0.35) * saturate(n.y * 3 - 2) * (1 - smoothstep(0.3, 0.6, s.r + e)) * (1 + min(_AAf2, 0));
                    c = lerp(c, c * lerp(half3(0.30, 0.10, 0.16), half3(0.75, 0.30, 0.45), vb), vn * 0.85) + (vg * 0.6 + half3(0.10, 0.55, 0.50) * moss * (0.55 + 0.45 * nf.b)) * _BeetCave;
                    c += alb * moss * half3(0.2, 0.9, 0.8) * 0.5 * _BeetCave;
                }
                // snow glitter: tiny crystals that catch the sun and twinkle as you move
                if (snow > 0.3 && gd0 < 45)
                {
                    float2 gc = floor(i.w.xz * 7);
                    half gh = frac(sin(dot(gc, float2(12.9898, 78.233))) * 43758.5453);
                    half tw = step(0.993, frac(gh * 13.7 + dot(v, half3(2.3, 1.7, 3.1))));
                    half gsh = MainLightRealtimeShadow(TransformWorldToShadowCoord(i.w));
                    c += _MainLightColor.rgb * tw * gsh * snow * saturate(1 - gd0 / 45) * 2.5 * (1 - _BeetAtmo.x * 0.6);
                }
                return half4(BeetFog(c, i.w), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" } ColorMask 0 Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert(A i):SV_POSITION { return ShadowPos(TransformObjectToWorld(i.p.xyz), TransformObjectToWorldNormal(i.n)); }
            half4 frag():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert(A i):SV_POSITION { return TransformObjectToHClip(i.p.xyz); }
            half frag(float4 p:SV_POSITION):SV_Target { return p.z; }
            ENDHLSL
        }
    }
}
