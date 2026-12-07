Shader "Beets/Plants"
{
    // Beets, grass, flowers and ground litter: drawn procedurally from a GPU buffer, tens of thousands at once.
    Properties
    {
        _IsGrass ("Grass", Float) = 0 _Sway ("Sway", Float) = 0.2 _FadeFar ("Fade distance", Float) = 60
        _Glow ("Night glow", Float) = 1 _Spec ("Shine", Float) = 1
    }
    SubShader
    {
        // the wind moves every vertex, so URP must draw the MotionVectors pass even though the draws never move (TAA)
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry+10" "AlwaysRenderMotionVectors"="true" }
        Cull Off
        HLSLINCLUDE
        #pragma target 3.5
        #pragma multi_compile_vertex _ _PLANT_TEX
        #pragma shader_feature_local _GRASS
        #pragma multi_compile_local _ _LODFADE // only the beets in a crossfade band: discard costs Apple GPUs their hidden-surface removal
        #include "BeetsCommon.hlsl"
        struct Plant { float3 pos; float scale; float4 rot; };
    #if defined(SHADER_API_GLES3) || defined(_PLANT_TEX)
        // The web and some consoles have no structured buffers, so instances come from a float texture, two texels each.
        #define PLANT_TEX 1
        TEXTURE2D_FLOAT(_PlantTex);
        Plant GetPlant(uint k)
        {
            Plant b; int2 t = int2((k & 511u) * 2u, k >> 9);
            float4 a = LOAD_TEXTURE2D_LOD(_PlantTex, t, 0);
            b.pos = a.xyz; b.scale = a.w; b.rot = LOAD_TEXTURE2D_LOD(_PlantTex, t + int2(1, 0), 0);
            return b;
        }
    #else
        StructuredBuffer<Plant> _Plants;
        StructuredBuffer<uint> _Visible;
        Plant GetPlant(uint k) { return _Plants[_Visible[k]]; }
    #endif
        CBUFFER_START(UnityPerMaterial)
            float _IsGrass, _Sway, _FadeFar, _Glow, _Spec;
            float4 _Rect; // beets: the splat's world rect (BeetsBuild), for each field's furrow direction from _Splat3
        CBUFFER_END
        TEXTURE2D(_Splat3); SAMPLER(sampler_Splat3);
        float _BeetVision; float4 _BeetHotPos; float3 _PlayerPos; int _Offset;
        // detail-level crossfade (BeetWorld): this draw's level shows between two switch distances; past each one the
        // next level takes over through the same screen dither, so the two always add up to one beet (no pop, no hole)
        float4 _LodFade; // x,y: the switch distances below and above this level (m); z,w: their half widths; 0 = off
        float4 _BeetTug;   // the beet tugged last: xy its x and z, z when, w how hard
        // Where things have pushed through the plants (GrassField.Trail): a world-anchored wrap-around bend map round the player
        TEXTURE2D(_BeetTrail); SAMPLER(sampler_BeetTrail);
        float4 _BeetTrailK; // x: 1 / its size in metres, y: 1 when it is live
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; uint id:SV_InstanceID; };
        struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; half3 x:TEXCOORD2; half2 lf:TEXCOORD3; };
        void LodClip(float4 p, half2 lf)
        {
        #if defined(_LODFADE)
            half dz = frac(52.9829189 * frac(dot(p.xy, float2(0.06711056, 0.00583715))));
            clip(min(lf.x - dz, dz - lf.y + 0.0001)); // show where dz < past-the-lower-switch and dz >= past-the-upper
        #endif
        }
        void LodClip(V i) { LodClip(i.p, i.lf); }
        float3 QRot(float4 q, float3 v) { float3 t = 2 * cross(q.xyz, v); return v + q.w * t + cross(q.xyz, t); }
        // t is the time the wind and wobbles are taken at: now, or last frame for the motion vectors
        V BaseAt(A i, float t)
        {
            V o;
            Plant b = GetPlant(i.id + (uint)_Offset);
        #if defined(_GRASS) // a compile-time switch, so the 256k beets never pay for the grass's extras
            const bool grass = true;
        #else
            const bool grass = false;
        #endif
            float s = b.scale;
            float upright = saturate(1 - 2 * (b.rot.x * b.rot.x + b.rot.z * b.rot.z));
            float rnd = frac(sin(dot(b.pos.xz, float2(12.9898, 78.233))) * 43758.5453);
            half4 mead = half4(1, 1, 1, 0.5); half sun = 0.5;
        #if defined(_GRASS)
            mead = Meadow(b.pos.xz, sun);
            s *= 0.68 + mead.a * 0.62; // swathes of long grass among short, so a meadow is never a mown carpet
        #endif
            // grass thins out towards its edge; beets and flowers shrink away at the far edge of the drawing range
            // (lane AA: beets by 3D distance, as BeetWorld culls them and the Terrain takes over: from high up they shrink away
            // before the cull instead of being cut at the cell edge, and the Terrain's canopy is there under them)
            s *= 1 - smoothstep(_FadeFar * (grass ? 0.62 : 0.85), _FadeFar, grass ? distance(b.pos.xz, _PlayerPos.xz) : distance(b.pos, _WorldSpaceCameraPos));
            float3 w = b.pos + QRot(b.rot, i.p.xyz * s);
            float gust, wa = i.c.a * _Sway * upright;
            float g = WindGustT(b.pos, t, gust) * wa;
            w.xz += _BeetWind.xy * g; w.y -= abs(g) * 0.25;
            // a gust also sets each clump trembling across the wind, so a field shivers instead of leaning as one sheet
            w.xz += float2(-_BeetWind.y, _BeetWind.x) * sin(t * 4.3 + rnd * 40) * gust * wa * 0.35;
            // plants part where the player and robots push through and spring back after they have gone
            float2 dp = b.pos.xz - _PlayerPos.xz; float d2 = dot(dp, dp);
            UNITY_BRANCH if (_BeetTrailK.y > 0 && d2 < 225)
            {
                float2 bend = SAMPLE_TEXTURE2D_LOD(_BeetTrail, sampler_BeetTrail, b.pos.xz * _BeetTrailK.x, 0).rg * smoothstep(225, 150, d2);
                float k = i.c.a * upright * min(s, 1.3);
                w.xz += bend * k * (grass ? 0.5 : 0.42); w.y -= dot(bend, bend) * k * (grass ? 0.3 : 0.2);
            }
            // the beet being tugged shakes its leaves, then settles
            bool hot = !grass && _BeetHotPos.w > 0.5 && distance(b.pos, _BeetHotPos.xyz) < 0.02;
            UNITY_BRANCH if (!grass && abs(b.pos.x - _BeetTug.x) + abs(b.pos.z - _BeetTug.y) < 0.01)
            {
                float k = max(t - _BeetTug.z, 0), e = exp(-k * 5.5) * _BeetTug.w * i.c.a;
                w.xz += float2(sin(k * 41), cos(k * 33)) * e * 0.08;
                w += (w - b.pos) * e * 0.22 * sin(k * 26);
            }
            o.w = w;
            half leaf = saturate(i.c.a * 3);
            float3 n = QRot(b.rot, i.n);
            o.n = normalize(lerp(n, float3(0, 1, 0) + n * 0.35, grass ? 0.9 : leaf * 0.35)); // keep the cupped beet leaves' shape
            o.p = TransformWorldToHClip(w);
            o.c = half4(Srgb(i.c.rgb) * (0.86 + rnd * 0.28), i.c.a);
            half h = frac(rnd * 7.3);
        #if defined(_GRASS)
            {
                // blades grow out of ground of the same green (Terrain's grass colour), and carry the meadow's patches
                // and a little hue drift from clump to clump up to their tips, deeper and greener than the model's lime;
                // seed heads and flowers keep their own colours
                half3 tip = o.c.rgb * mead.rgb * lerp(1, lerp(half3(0.78, 0.86, 0.6), half3(0.68, 0.84, 0.68), h), saturate((o.c.g - o.c.r) * 5));
                half3 root = lerp(half3(0.115, 0.36, 0.035), half3(0.34, 0.57, 0.06), saturate(sun * 0.7 + 0.17)) * 0.95;
                o.c.rgb = lerp(root, tip, smoothstep(0.0, 0.6, i.c.a));
                // pre-filtering: past ~10 m a blade is thinner than a pixel, so its dark root and bright tip can only crawl
                // as the camera moves; fade each blade towards what that pixel would average (mid-blade colour and shade).
                // Metres per pixel from the projection, so lower render scales fade sooner.
                float mpp = distance(w, _WorldSpaceCameraPos) * 2 / (abs(UNITY_MATRIX_P._m11) * _ScreenParams.y);
                half pf = smoothstep(0.010, 0.045, mpp) * 0.85; // (lane W: a little sooner and further: the far lawn crawled less)
                o.c.rgb = lerp(o.c.rgb, lerp(root, tip, 0.62), pf);
                o.c.a = lerp(i.c.a, 0.55, pf); // the fragment's thatch shade reads this
            }
        #else
            {
                // each beet's leaves lean a little blue-green, sun-yellow or bronze, like a real crop (roots untouched)
                half3 tint = h < 0.4 ? lerp(half3(0.92, 1.0, 1.06), half3(1.0, 1.0, 1.0), h / 0.4)
                           : h < 0.8 ? lerp(half3(1.0, 1.0, 1.0), half3(1.08, 1.03, 0.85), (h - 0.4) / 0.4) : half3(1.18, 0.86, 0.88);
                o.c.rgb *= lerp(1, tint, leaf);
                // lane AD: up close the leaves were a deep, muddy emerald next to the first game's lime and hot pink (the crop is
                // the hero of every view): lift the blade towards a sunny lime and the ribs and veins towards magenta-pink.
                // The far beets still fade to the canopy below, so the fields from the air are unchanged.
                half lk = max(1 + _ADf4, 0);
                half gr = saturate((o.c.g - o.c.r) * 6) * leaf, rb = saturate((o.c.r - o.c.g) * 4) * leaf;
                o.c.rgb *= (1 + half3(1.20h, 0.87h, -0.13h) * (lk * gr)) * (1 + half3(1.35h, 0.27h, 0.95h) * (lk * rb));
                // lane S: from the air a beet is a few pixels, and its red root and cupped leaves only crawl as noise: past
                // ~45 m fade it to what the canopy averages to (BeetCanopy, which the Terrain paints past the beets' range)
                // and shade it as one surface, so a field reads as a crop with its own growth patches
                float mppB = distance(w, _WorldSpaceCameraPos) * 2 / (abs(UNITY_MATRIX_P._m11) * _ScreenParams.y);
                half pfB = smoothstep(0.05, 0.16, mppB);
                UNITY_BRANCH if (pfB > 0)
                {
                    // lane W: and in rows. The beets stand anywhere in a field, but each field is drilled along its own furrows
                    // (splat3, as the Terrain paints them past the beets' range): a beet on a ridge is lit leaf, one in a trough
                    // is in shade with its red stems and the soil showing, so from the air a field is striped like a crop.
                    // The stripes fade out before they get too fine to hold still (as the Terrain's do).
                    // Past the rows, their average (as Terrain.shader paints the canopy past the beets), and each field's own tone
                    // at every distance (it must not change where the rows end). Low has neither the splat nor the rows: the
                    // average tone, and no row maths (it is per vertex).
                    half rowK = saturate(1.6 - mppB * 4.5), ft = 0.5, ridge = 0.62;
                    half4 s3 = half4(0.5, 0.5, 0, 0.5);
                    UNITY_BRANCH if (_BeetQ > 0.5)
                    {
                        s3 = SAMPLE_TEXTURE2D_LOD(_Splat3, sampler_Splat3, (b.pos.xz - _Rect.xy) / max(_Rect.zw, 1), 0);
                        ft = frac(s3.a * 7.31);
                    }
                    else rowK = 0;
                    half4 n11 = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, b.pos.xz * 0.011, 0); // one fetch for both
                    half3 fl = 1; half thinF = 0;
                    UNITY_BRANCH if (_BeetQ > 0.5)
                    {
                        half2 fd = s3.rg * 2 - 1;
                        half inF = saturate(dot(fd, fd) * 16);
                        rowK *= inF;
                        fd *= rsqrt(max(dot(fd, fd), 1e-4));
                        half fc = sqrt(saturate(0.5 + fd.x * 0.5)), fs = sqrt(saturate(0.5 - fd.x * 0.5)) * (fd.y < 0 ? -1 : 1);
                        float acr = dot(b.pos.xz, float2(-fs, fc));
                        UNITY_BRANCH if (rowK > 0)
                        {
                            float fph = acr * (1.0 / 0.95) + (n11.g - 0.5) * 1.5;
                            half r = 0.5 + 0.5 * cos(fph * 6.2831853);
                            ridge = lerp(0.62, r * r * (3 - 2 * r), rowK);
                        }
                        // lane AA: each field its own crop, drilled in lands and passes, growing in patches, as the Terrain paints
                        // it past the beets (FieldLook), so a field from the air is a patchwork, not an even dark oval
                        // (at 0.6: on the drawn beets the full look turned the fields olive-gold; verified in the round-6 player
                        // with gfloat _AAf0 -0.4, which is the same sum)
                        fl = lerp(1, FieldLook(s3, acr, n11, mppB, false, thinF), inF * 0.6); thinF *= inF * 0.6;
                    }
                    half3 can = BeetCanopyA(b.pos.xz, n11.r) * lerp(half3(0.92, 0.98, 1.06), half3(1.12, 1.04, 0.82), ft) * fl;
                    can = lerp(can, lerp(half3(0.16, 0.05, 0.04), can * 0.55, ridge), (1 - ridge) * 0.62) * lerp(1, 1.12, ridge);
                    can = lerp(can, half3(0.20, 0.10, 0.05), thinF * 0.6); // a thin patch: small plants, the soil between them
                    o.c.rgb = lerp(o.c.rgb, can * lerp(1, tint, 0.6) * (0.9 + rnd * 0.2), pfB * lerp(0.85, 0.6, leaf));
                    o.c.rgb *= lerp(1, fl, pfB * 0.4 * leaf); // (lane AA: the field's lands carry into the leaves' own colour too)
                    o.n = normalize(lerp(o.n, float3(0, 1, 0), pfB * 0.55));
                }
            }
        #endif
            o.x = half3(gust * i.c.a, leaf, hot ? 1 : 0);
            float bd = distance(b.pos, _WorldSpaceCameraPos);
            o.lf = half2(smoothstep(_LodFade.x - _LodFade.z, _LodFade.x + _LodFade.z, bd), smoothstep(_LodFade.y - _LodFade.w, _LodFade.y + _LodFade.w, bd));
            return o;
        }
        V Base(A i) { return BaseAt(i, _Time.y); }
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Base
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            half4 frag(V i, half face:VFACE):SV_Target
            {
            #if defined(_GRASS)
                const bool grass = true;
            #else
                const bool grass = false;
            #endif
                LodClip(i);
                half3 n = normalize(i.n); half3 v = normalize(GetWorldSpaceViewDir(i.w));
                half3 alb = i.c.rgb; half ao = lerp(1, saturate(0.42 + i.c.a * 0.85), i.x.y), tr = i.x.y * 0.5;
                if (grass) { ao = saturate(0.5 + i.c.a * 0.6); tr = 0.42; } // dark in the thatch, bright and sunlit at the tips
                half sn = SnowAt(i.w, n.y);
                alb = lerp(alb, half3(0.80, 0.86, 0.95), sn * (grass ? 0.8 : 0.3 * i.x.y));
                // a gust flattens the blades so they catch the sky: the bright wave running over a field
                half gl = i.x.x * (grass ? 0.30 : 0.12);
                // specular anti-aliasing: where the normal swings across a pixel (small or far roots and leaves) a highlight
                // or rim can only sparkle, so trade it for the average
                half sv = 0;
                if (!grass) { half3 dn = fwidth(i.n); sv = saturate(dot(dn, dn) * 4); }
                half spec = (grass ? 0 : (1 - i.x.y) * 0.3) * _Spec * (1 - sv * 0.85);
                half3 c = BeetLight(i.w, i.p, n, alb * (1 + gl), ao, tr, spec, v, grass ? 0.25 : 0.6 * lerp(1, 0.35, i.x.y) * (1 - sv * 0.6)); // no grey sheen on edge-on leaves
                if (!grass) { half f = pow(1 - saturate(dot(n, v)), 3); c += EnvSky(reflect(-v, n)) * (0.03 + f * 0.22 * (1 - sv * 0.7)) * (1 - i.x.y) * ao * _Spec; }
                // at night the crop glows faintly, roots pink and leaves green, so a field still reads in the dark
                half3 glow = lerp(half3(0.9, 0.15, 0.55), half3(0.25, 0.9, 0.45), i.x.y);
                c += alb * glow * _BeetAtmo.w * (grass ? 0.0 : 0.35 * _Glow) * (0.75 + 0.25 * sin(_Time.y * 1.7 + i.w.x * 0.3 + i.w.z * 0.2));
                // lane AA: in the Underroot the crop is what lights the cave: leaves lit from within, roots and stems hot pink,
                // so the field reads bright against the rock as the first game's Root Hollow field did, not a dark blanket
                if (!grass) c += alb * lerp(half3(1.6, 0.35, 0.9), half3(0.55, 1.0, 0.55), i.x.y) * _BeetCave * 0.36 * saturate(1 + _AAf2) * _Glow;
                c += i.x.z * (half3(0.5, 0.22, 0.1) * (0.35 + 0.25 * sin(_Time.y * 7)));
                if (!grass && _BeetVision > 0)
                {
                    half ring = saturate(1 - abs(distance(i.w, _PlayerPos) - frac(_Time.y * 0.5) * 34) * 0.5);
                    c += (half3(1.0, 0.16, 0.5) * (0.35 + ring)) * _BeetVision * _Glow;
                }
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
            V vert(A i) { V o = Base(i); o.p = ShadowPos(o.w, _LightDirection); return o; }
            half4 frag():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma vertex Base
            #pragma fragment frag
            half frag(V i):SV_Target { LodClip(i); return i.p.z; }
            ENDHLSL
        }
        Pass
        {
            // Per-plant motion vectors (drawn only when URP's TAA asks for them): where each vertex is now and where the wind
            // had it last frame, so swaying grass and leaves stop smearing under temporal smoothing
            Name "MotionVectors" Tags { "LightMode"="MotionVectors" } ColorMask RG
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_vertex _ _BEETS_MVSTILL // harness A/B: camera motion only, as if the plants had no pass
            struct MVOut { float4 p:SV_POSITION; float4 now:TEXCOORD0; float4 was:TEXCOORD1; half2 lf:TEXCOORD3; };
            MVOut vert(A i)
            {
                V v = Base(i); MVOut o; o.p = v.p; o.lf = v.lf;
                // past 40 m a plant's sway is under a pixel: drop the whole plant (one point, nothing drawn) and leave it to
                // the camera's motion, which costs nothing extra
                if (distance(GetPlant(i.id + (uint)_Offset).pos, _WorldSpaceCameraPos) > 40) o.p = float4(-9, -9, 0.5, 1);
            #if defined(_BEETS_MVSTILL)
                float3 w0 = v.w;
            #else
                float3 w0 = BaseAt(i, _Time.y - unity_DeltaTime.x).w; // only .w is used, the rest compiles away
            #endif
                o.now = mul(_NonJitteredViewProjMatrix, float4(v.w, 1));
                o.was = mul(_PrevViewProjMatrix, float4(w0, 1));
                return o;
            }
            float4 frag(MVOut i):SV_Target
            {
                LodClip(i.p, i.lf);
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
