Shader "Beets/Prop"
{
    Properties
    {
        _Detail ("Detail (0.5 neutral)", 2D) = "gray" {}
        _DetailAmt ("Detail amount", Range(0,2)) = 1
        _DetailScale ("Detail scale", Float) = 0.5
        _Tint ("Tint", Color) = (1,1,1,1)
        _Spec ("Specular", Range(0,1)) = 0
        _Metal ("Metal", Range(0,1)) = 0
        _Emit ("Emission", Float) = 0
        _Micro ("Micro detail (RG normal, B cavity, A gloss)", 2D) = "gray" {}
        _MicroAmt ("Micro normal strength", Range(0,2)) = 0
        _MicroScale ("Micro scale", Float) = 1
        _Sheen ("Cloth sheen", Range(0,1)) = 0
        _Aniso ("Brushed (anisotropic) highlight", Range(0,1)) = 0
        _Moss ("Moss on top", Range(0,1)) = 0
        [Toggle(_TRIPLANAR)] _Tri ("Triplanar", Float) = 0
        _Flash ("Flash", Color) = (0,0,0,0)
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        _Corr ("Corrugated (uv.y in waves)", Float) = 0
        _Cave ("Underroot rock", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_Cull]
        HLSLINCLUDE
        #include "BeetsCommon.hlsl"
        #include "Interior.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _Tint, _Flash; half _DetailAmt, _DetailScale, _Spec, _Metal, _Emit, _Moss, _Tri, _Cull, _MicroAmt, _MicroScale, _Sheen, _Aniso, _Corr, _Cave;
        CBUFFER_END
        TEXTURE2D(_Detail); SAMPLER(sampler_Detail); TEXTURE2D(_Micro); SAMPLER(sampler_Micro);
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
        // small props and walls (rendering layer bits 8 and 9, set by the scene builder) dissolve in a dither over the
        // last stretch before the camera's layer cull drops them, instead of popping (Settings sets _BeetPropFade)
        float4 _BeetPropFade; // x,y: small props fade start/end (m); z,w: walls
        // lane W: below Ultra (no dissolve there) they shrink into their own footing over the same stretch instead, so they
        // don't pop in at 75 m as you walk: vertex-only, so it costs the GPU's hidden-surface removal nothing. A mesh with
        // no transform of its own (static-batched, on platforms that batch) keeps the old cut.
        float3 PropWorld(float3 p)
        {
            float3 w = TransformObjectToWorld(p);
            uint rl = GetMeshRenderingLayer();
            float2 f = (rl & 256u) ? _BeetPropFade.xy : (rl & 512u) ? _BeetPropFade.zw : float2(0, 0);
            float3 o = float3(UNITY_MATRIX_M._m03, UNITY_MATRIX_M._m13, UNITY_MATRIX_M._m23);
            UNITY_BRANCH if (f.y > 0 && _BeetQ < 2.5 && dot(o, o) > 1e-4)
                w = lerp(w, o, smoothstep(f.x, f.y, distance(o, _WorldSpaceCameraPos)));
            return w;
        }
        // lane AA: fences, wires and bunting (rendering layer bit 10, set by the scene builder) never get thinner than about a
        // pixel: where a rail or a wire would break into crawling dashes as the camera turns, each vertex moves out along its
        // normal by what is missing, so the line stays whole and still. Forward and depth only (the shadow map has its own scale).
        float3 PropThin(float3 w, float3 nw)
        {
            UNITY_BRANCH if ((GetMeshRenderingLayer() & 1024u) && _AAf3 > -0.5)
            {
                float mpp = distance(w, _WorldSpaceCameraPos) * 2 / (abs(UNITY_MATRIX_P._m11) * _ScreenParams.y);
                w += nw * max(0, mpp * 0.5 * (1 + _AAf3) - 0.012);
            }
            return w;
        }
        void PropDissolve(float4 sp, float3 w)
        {
        #if defined(_BEETS_PROPFADE) // desktop Ultra only (Settings): discard costs tile GPUs their hidden-surface removal
            uint rl = GetMeshRenderingLayer();
            float2 f = (rl & 256u) ? _BeetPropFade.xy : (rl & 512u) ? _BeetPropFade.zw : float2(0, 0);
            UNITY_BRANCH if (f.y > 0)
            {
                half k = smoothstep(f.x, f.y, distance(w, _WorldSpaceCameraPos));
                half dz = frac(52.9829189 * frac(dot(sp.xy, float2(0.06711056, 0.00583715))));
                clip(dz - k * 1.02);
            }
        #endif
        }
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma shader_feature_local _TRIPLANAR
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _BEETS_LOW
            #pragma multi_compile_fragment _ _BEETS_PROPFADE
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; float2 uv:TEXCOORD2; };
            V vert(A i)
            {
                V o; UNITY_SETUP_INSTANCE_ID(i);
                o.n = TransformObjectToWorldNormal(i.n); o.w = PropThin(PropWorld(i.p.xyz), o.n);
                o.p = TransformWorldToHClip(o.w); o.c = half4(Srgb(i.c.rgb), i.c.a); o.uv = i.uv;
                return o;
            }
            half4 frag(V i, half face:VFACE):SV_Target
            {
                PropDissolve(i.p, i.w);
                half3 n = normalize(i.n) * (face > 0 ? 1 : -1);
                half d;
                half3 V_ = normalize(GetWorldSpaceViewDir(i.w));
                BeetMat mt = BeetMatOf(_Spec);
                mt.sheen = _Sheen; mt.aniso = _Aniso;
                // lane AA: corrugated tin (the Shed's roof). The sheets carry their flat normal; the ripple is drawn here, from
                // uv.y counted in waves, and fades out before a wave gets narrower than about two pixels, where the old
                // modelled ripple beat against the pixels in moire bands as you turned. Up close it looks as it did.
                UNITY_BRANCH if (_Corr > 0)
                {
                    half3 cT, cB; BeetFrame(i.w, i.uv, n, cT, cB);
                    float ph = i.uv.y;
                    half keep = saturate((0.42 - fwidth(ph)) * (1.0 / 0.22)) * saturate(1 + _AAf4);
                    n = normalize(n - cB * (0.71 * cos(ph * 6.2831853) * keep));
                }
            #if defined(_TRIPLANAR)
                half3 b = pow(abs(n), 4); b /= (b.x + b.y + b.z);
                float3 q = i.w * _DetailScale;
                d = SAMPLE_TEXTURE2D(_Detail, sampler_Detail, q.zy).r * b.x + SAMPLE_TEXTURE2D(_Detail, sampler_Detail, q.xz).r * b.y + SAMPLE_TEXTURE2D(_Detail, sampler_Detail, q.xy).r * b.z;
            #else
                d = SAMPLE_TEXTURE2D(_Detail, sampler_Detail, i.uv * _DetailScale).r;
            #endif
            #if !defined(_BEETS_LOW)
                // micro-detail up close: wood grain, stone pores, brushed metal, cloth weave; gone by 40 m
                half near = _MicroAmt * saturate(2 - distance(i.w, _WorldSpaceCameraPos) * (1.0 / 20)) * (1 - _BeetPlain);
                #if defined(_TRIPLANAR)
                    float3 mq = q * _MicroScale, gx = ddx(mq), gy = ddy(mq);
                    half4 mm = half4(0.5, 0.5, 1, 1);
                    UNITY_BRANCH if (near > 0.001)
                    {
                        half4 mx = SAMPLE_TEXTURE2D_GRAD(_Micro, sampler_Micro, mq.zy, gx.zy, gy.zy);
                        half4 my = SAMPLE_TEXTURE2D_GRAD(_Micro, sampler_Micro, mq.xz, gx.xz, gy.xz);
                        half4 mz = SAMPLE_TEXTURE2D_GRAD(_Micro, sampler_Micro, mq.xy, gx.xy, gy.xy);
                        mm = mx * b.x + my * b.y + mz * b.z;
                        n = BeetBumpTri(n, b, mx.rg * 2 - 1, my.rg * 2 - 1, mz.rg * 2 - 1, near);
                    }
                    mt.tang = half3(1, 0, 0);
                #else
                    float2 muv = i.uv * _MicroScale;
                    float2 gx = ddx(muv), gy = ddy(muv);
                    half3 T, B; BeetFrame(i.w, muv, n, T, B);
                    half4 mm = half4(0.5, 0.5, 1, 1);
                    UNITY_BRANCH if (near > 0.001)
                    {
                        mm = SAMPLE_TEXTURE2D_GRAD(_Micro, sampler_Micro, muv, gx, gy);
                        n = BeetBump(n, T, B, (mm.rg * 2 - 1), near);
                    }
                    mt.tang = normalize(T - n * dot(T, n) + 1e-4);
                #endif
                half mk = saturate(near * 1.5);
                mt.cav = lerp(1, mm.b, mk);
                mt.gloss = lerp(1, mm.a, mk);
            #endif
                half3 alb = i.c.rgb * _Tint.rgb * lerp(1, d * 2, _DetailAmt);
                // lane AA: the Underroot's rock: layered, with teal seams, threaded with glowing roots. Lane AD: brighter and more
                // colourful, the original's vivid lilac cave a generation on: pale lilac and rose strata that the cave's own glow
                // lights from below (warm over the glowing fields, cool violet up in the crown), so the dome is the bright ground
                // the dark stalactites hang against; the roots are CaveRoots (branching, tapering) with a dark rind and a lit core
                half3 caveGlow = 0;
                UNITY_BRANCH if (_Cave > 0 && _AAf2 > -0.5)
                {
                    float cpx = max(length(fwidth(i.w)), 1e-3);
                    half rcov, rbody; caveGlow = CaveRoots(i.w, 80, 0, 3.7, 0.75, cpx, rcov, rbody);
                    half4 nk = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.013 + i.w.y * 0.021);
                    half band = 0.5 + 0.5 * sin(i.w.y * 0.85 + nk.r * 5.0);
                    half hgt = saturate((i.w.y + 47) * (1.0 / 22));
                    half3 rc = lerp(half3(0.46, 0.38, 0.66), half3(0.84, 0.74, 0.94), band * band * (0.6 + nk.b * 0.6));
                    rc = lerp(rc, rc * half3(1.10, 0.84, 0.92), smoothstep(0.3, 0.7, nk.a) * (1 - hgt) * 0.6);   // rose strata low down
                    rc = lerp(rc, half3(0.30, 0.62, 0.70), smoothstep(0.60, 0.80, nk.g) * 0.6);                  // teal mineral seams
                    // and broad patches of colour across the dome: blue-violet in places, rose in others, not one even purple
                    half4 nh = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.0045 + 0.61);
                    rc *= lerp(lerp(half3(0.80, 0.94, 1.16), half3(1.0, 1.0, 1.0), smoothstep(0.30, 0.50, nh.r)), half3(1.16, 0.88, 0.94), smoothstep(0.55, 0.75, nh.r));
                    rc *= lerp(1, d * 2, 0.3);
                    // the roots: dark plum bark, round (lit along the middle), over the rock
                    half3 bark = lerp(half3(0.07, 0.025, 0.05), half3(0.30, 0.10, 0.17), rbody * rbody);
                    alb = lerp(rc, bark, rcov);
                    // lit from below by the cave's own glow (crops, crystals, shrooms): not the ground ambient's dark plum
                    half dk = 0.6 * saturate(1 + _ADf0);
                    caveGlow += alb * lerp(half3(0.62, 0.36, 0.56), half3(0.34, 0.36, 0.66), hgt) * dk * (1 - rcov * 0.7);
                }
                half ao = i.c.a, tr = 0;
                if (_Moss > 0)
                {
                    half nz = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, i.w.xz * 0.11).g;
                    half m = smoothstep(0.62, 0.74, n.y + (nz - 0.5) * 0.55) * _Moss;
                    half3 g = lerp(half3(0.13, 0.36, 0.03), half3(0.36, 0.62, 0.05), nz);
                    alb = lerp(alb, g * (0.75 + d * 0.5), m); tr = m * 0.15;
                    alb *= lerp(0.72, 1, saturate(i.c.a * 1.2));
                    mt.gloss *= 1 - m;
                }
                half sn = SnowAt(i.w, n.y) * (1 - _Metal);
                alb = lerp(alb, half3(0.62, 0.68, 0.79) * (0.85 + d * 0.3), sn);
                // rain makes everything outdoors a little glossy
                half wet = _BeetAtmo.y * saturate(n.y + 0.3) * (1 - _BeetCave) * 0.35;
                mt.spec = max(max(_Spec, sn * 0.15), wet);
                half3 c = BeetLightM(i.w, i.p, n, alb * (1 - wet * 0.4), ao, tr, V_, 0.7, mt);
            #if !defined(_BEETS_LOW)
                // indoors (Interior.cs): the room's light and the room in reflections instead of the sky
                half room = BeetRoomIn(i.w, n);
                c = BeetRoomLight(c, alb, ao, n, room);
                if (mt.spec > 0.01) c = ShineRoom(c, n, V_, alb, mt.spec * lerp(0.6, 1, mt.gloss), _Metal, ao * mt.cav, i.w, room);
            #else
                if (mt.spec > 0.01) c = Shine(c, n, V_, alb, mt.spec * lerp(0.6, 1, mt.gloss), _Metal, ao * mt.cav);
            #endif
                c += i.c.rgb * _Emit * _Tint.rgb * (1 + _BeetAtmo.x * 1.6) + _Flash.rgb * _Flash.a * (0.4 + pow(1 - saturate(dot(n, V_)), 2)) + caveGlow;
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
            float4 vert(A i):SV_POSITION { UNITY_SETUP_INSTANCE_ID(i); return ShadowPos(PropWorld(i.p.xyz), TransformObjectToWorldNormal(i.n)); }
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
            #pragma multi_compile_fragment _ _BEETS_PROPFADE
            struct D { float4 p:SV_POSITION; float3 w:TEXCOORD0; };
            D vert(A i) { D o; UNITY_SETUP_INSTANCE_ID(i); o.w = PropThin(PropWorld(i.p.xyz), TransformObjectToWorldNormal(i.n)); o.p = TransformWorldToHClip(o.w); return o; }
            half frag(D i):SV_Target { PropDissolve(i.p, i.w); return i.p.z; }
            ENDHLSL
        }
        Pass
        {
            // lane N: things that move (NPCs, robots, flying beets) carry their own motion, so TAA doesn't trail them;
            // URP draws this only for renderers that moved this frame, the camera's motion covers the rest
            Name "MotionVectors" Tags { "LightMode"="MotionVectors" } ColorMask RG
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct MVOut { float4 p:SV_POSITION; float4 now:TEXCOORD0; float4 was:TEXCOORD1; };
            MVOut vert(A i)
            {
                MVOut o; UNITY_SETUP_INSTANCE_ID(i);
                float3 w = TransformObjectToWorld(i.p.xyz);
                o.p = TransformWorldToHClip(w);
                o.now = mul(_NonJitteredViewProjMatrix, float4(w, 1));
                o.was = mul(_PrevViewProjMatrix, mul(UNITY_PREV_MATRIX_M, float4(i.p.xyz, 1)));
                return o;
            }
            float4 frag(MVOut i):SV_Target
            {
                if (unity_MotionVectorsParams.y == 0) return 0; // forced no motion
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
