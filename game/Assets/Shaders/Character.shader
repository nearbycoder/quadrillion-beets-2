Shader "Beets/Character"
{
    // Faces up close (lane K). One shader, four looks, picked per material by name in blender/chars.py:
    //   Skin   red light reaches further round the form than green and blue (a warm terminator, never a grey one), warm
    //          light glowing through thin edges and noses when backlit, a soft sky rim and a waxy vegetable sheen
    //   Eye    wet: a tight sun glint, the sky in the cornea and a catchlight from beside the camera, so eyes always hold
    //          a highlight in a conversation. Iris (_Iris 1, uv = place on the iris) sits deep: shaded under the lid,
    //          its near rim hidden, light focused onto the far side
    //   Catch  the modelled glints in the eyes: bright by day, never a glow in the dark
    //   Hair   strands: two shifted highlights along the hair (Kajiya-Kay) and fine combing, instead of a cloth weave
    //   Leaf   leaf hair and crowns (lane N): thin waxy cards that glow yellow-green with light shone through from behind
    //   Moss   Mother's cushions (lane N): a velvet that drinks light deep, a fuzz of light on its silhouette, never shiny
    // _Blush and _Shine come per character from Npc.cs (MaterialPropertyBlock): cheeks flush, eyes brighten.
    Properties
    {
        [KeywordEnum(Skin, Eye, Catch, Hair, Leaf, Moss)] _Look ("Look", Float) = 0
        _Tint ("Tint", Color) = (1,1,1,1)
        _Scatter ("Scatter colour (light under the skin)", Color) = (1, .42, .24, 1)
        _Wrap ("Wrap", Range(0,2)) = 1
        _Thin ("Light through thin edges", Range(0,2)) = 1
        _Spec ("Specular", Range(0,1)) = .25
        _Rim ("Rim", Range(0,2)) = .7
        _Iris ("Iris (uv = place on the iris)", Float) = 0
        _BlushMat ("Is a blush", Float) = 0
        _Blush ("Blush", Range(0,1)) = 0
        _Shine ("Eye shine", Range(0,3)) = 1
        _Micro ("Micro detail (RG normal, B cavity, A gloss)", 2D) = "gray" {}
        _MicroAmt ("Micro normal strength", Range(0,2)) = 0
        _MicroScale ("Micro scale", Float) = 1
        _Flash ("Flash", Color) = (0,0,0,0)
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_Cull]
        HLSLINCLUDE
        #include "BeetsCommon.hlsl"
        #include "Interior.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _Tint, _Scatter, _Flash; half _Look, _Wrap, _Thin, _Spec, _Rim, _Iris, _BlushMat, _Blush, _Shine, _MicroAmt, _MicroScale, _Cull;
        CBUFFER_END
        TEXTURE2D(_Micro); SAMPLER(sampler_Micro);
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma shader_feature_local _LOOK_SKIN _LOOK_EYE _LOOK_CATCH _LOOK_HAIR _LOOK_LEAF _LOOK_MOSS
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _BEETS_LOW
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; float2 uv:TEXCOORD2; };
            V vert(A i)
            {
                V o; UNITY_SETUP_INSTANCE_ID(i);
                o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n);
                o.p = TransformWorldToHClip(o.w); o.c = half4(Srgb(i.c.rgb), i.c.a); o.uv = i.uv;
                return o;
            }
            // street lamps and lanterns: wrapped, with a glint on anything wet or glossy
            half3 Lamps(float3 w, float2 suv, half3 n, half3 V_, half3 alb, half ao, half wrap, half spec, half e)
            {
                half3 c = 0;
            #if defined(_ADDITIONAL_LIGHTS)
                InputData inputData = (InputData)0;
                inputData.positionWS = w;
                inputData.normalizedScreenSpaceUV = suv;
                uint lc = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lc)
                    Light a = GetAdditionalLight(lightIndex, w, half4(1, 1, 1, 1));
                    half at = a.distanceAttenuation;
                    at = at * rsqrt(1 + at * at * 9) * 1.7h;
                    half anl = dot(n, a.direction);
                    c += alb * a.color * at * saturate((anl + wrap) / (1 + wrap)) * ao;
                    if (spec > 0.01h) c += a.color * at * pow(saturate(dot(n, normalize(a.direction + V_))), e) * spec * saturate(anl * 3) * 1.6h;
                LIGHT_LOOP_END
            #endif
                return c;
            }
            half4 frag(V i, half face:VFACE):SV_Target
            {
                half3 n = normalize(i.n) * (face > 0 ? 1 : -1);
                half3 V_ = normalize(GetWorldSpaceViewDir(i.w));
                half3 alb = i.c.rgb * _Tint.rgb;
                half ao = i.c.a;
                float4 sc = TransformWorldToShadowCoord(i.w);
                Light L = GetMainLight(sc, i.w, half4(1, 1, 1, 1));
                half sh = L.shadowAttenuation * CloudShade(i.w);
                float2 suv = GetNormalizedScreenSpaceUV(i.p);
                half aoD = 1, aoI = 1;
            #if defined(_SCREEN_SPACE_OCCLUSION)
                AmbientOcclusionFactor sso = GetScreenSpaceAmbientOcclusion(suv);
                aoD = sso.directAmbientOcclusion; aoI = sso.indirectAmbientOcclusion;
            #endif
                half3 Lc = L.color * (1 + _BeetAtmo.z * 0.6h);
                half dao = lerp(0.72h, 1.0h, ao);
                half rimK = 1 - _BeetCave * 0.7h;
                half3 c;
            #if defined(_LOOK_CATCH)
                // a reflection of the bright world, so it follows the light: white-hot by day, a faint gleam at night
                half3 env = SampleSH(V_) * 1.6h + Lc * 0.35h * sh + 0.06h;
                c = alb * env * _Shine;
            #elif defined(_LOOK_EYE)
                half nl = dot(n, L.direction), nv = saturate(dot(n, V_));
                half3 amb = SampleSH(n) * aoI;
                // eyes are soft and a little translucent: the light wraps well round them
                c = alb * (amb * ao * 1.3h + Lc * smoothstep(-0.45h, 0.7h, nl) * sh * aoD * dao);
                half3 T, B; BeetFrame(i.w, i.uv, n, T, B);
                if (_Iris > 0.5h)
                {
                    float2 q = i.uv; half r = length(q);
                    // the upper lid shades the top of the iris (q.y runs down the eye)
                    c *= 1 - 0.42h * smoothstep(0.15h, -0.95h, q.y);
                    // it sits deep behind the cornea: the rim on the viewer's side slips into shade
                    half2 vo = half2(dot(V_, T), dot(V_, B));
                    c *= 1 - saturate(dot(q, vo) * 1.6h) * smoothstep(0.4h, 1.0h, r) * 0.65h;
                    // and the cornea focuses the light onto the far side, a glowing crescent of iris colour
                    half2 lo = half2(dot(L.direction, T), dot(L.direction, B));
                    c += alb * Lc * saturate(dot(q, -lo) * 1.8h) * smoothstep(0.45h, 0.95h, r) * sh * saturate(nl + 0.7h) * 1.1h;
                }
                // wet: the sky in the cornea, a tight glint of sun and a catchlight from beside the camera
                half f = 0.04h + 0.96h * pow(1 - nv, 5);
                c += EnvSky(reflect(-V_, n)) * (f * 0.6h + 0.06h) * ao * rimK;
                half3 h = normalize(L.direction + V_);
                half nh = saturate(dot(n, h));
                c += Lc * sh * saturate(nl * 4) * (pow(nh, 700) * 7 + pow(nh, 70) * 0.12h);
                float3 cr = UNITY_MATRIX_V[0].xyz, cu = UNITY_MATRIX_V[1].xyz;
                half3 kd = normalize(V_ * 1.6h + cu * 0.75h - cr * 0.45h);
                half kh = dot(n, normalize(kd + V_));
                half sky = dot(SampleSH(half3(0, 1, 0)), half3(0.3h, 0.5h, 0.2h));
                c += (smoothstep(0.985h, 0.992h, kh) * 2.0h + smoothstep(0.95h, 0.99h, kh) * 0.1h) * (sky * 1.3h + 0.12h) * _Shine * ao * rimK;
                c += Lamps(i.w, suv, n, V_, alb, ao, 0.4h, 1, 300);
            #elif defined(_LOOK_HAIR)
                half nl = dot(n, L.direction), nv = saturate(dot(n, V_));
                half3 amb = SampleSH(n) * aoI;
                // strands run along each lock (beetlib's UVs follow a shape's longest extent); clumped, finely combed
                half3 t, bt; BeetFrame(i.w, i.uv, n, t, bt);
                t = normalize(t - n * dot(t, n) + 1e-4h);
                bt = cross(n, t);
                float ph = dot(i.w, bt) * 2000, ph2 = dot(i.w, bt) * 330 + sin(dot(i.w, t) * 60) * 1.5;
                half fade = saturate(1.6h - fwidth(ph) * 0.35h);
                half comb = (0.5h + 0.5h * sin(ph + sin(ph2) * 2.5)) * fade + 0.5h * (1 - fade);
                half clump = 0.5h + 0.5h * sin(ph2);
                alb *= 1 - (comb * 0.3h + clump * 0.18h);
                c = alb * (amb * ao + Lc * smoothstep(-0.3h, 0.8h, nl) * sh * aoD * dao);
                half3 h = normalize(L.direction + V_);
                half3 t1 = normalize(t + n * 0.15h), t2 = normalize(t - n * 0.2h);
                half d1 = dot(t1, h), d2 = dot(t2, h);
                half s1 = pow(saturate(sqrt(saturate(1 - d1 * d1))), 90), s2 = pow(saturate(sqrt(saturate(1 - d2 * d2))), 18);
                c += Lc * sh * saturate(nl + 0.3h) * (s1 * 0.35h + s2 * alb * 0.7h) * _Spec * (0.25h + 1.1h * comb * clump) * ao;
                // a soft sky sheen on the silhouette
                half r = pow(1 - nv, 3) * saturate(n.y * 0.5h + 0.6h);
                c += r * (_BeetSkyHor.rgb * 0.25h + Lc * saturate(-dot(V_, L.direction) + 0.25h) * 0.35h * sh) * _Rim * ao * rimK * (alb + 0.25h);
                c += Lamps(i.w, suv, n, V_, alb, ao, 0.3h, 0, 1);
            #elif defined(_LOOK_LEAF)
                half nl = dot(n, L.direction), nv = saturate(dot(n, V_));
                half3 amb = SampleSH(n) * aoI;
                c = alb * (amb * ao + Lc * saturate((nl + 0.3h) / 1.3h) * sh * aoD * dao);
                // light through the leaf: the sun on this card's far side (n faces the viewer), brightest looking into it;
                // the veins baked into the colours stay darker against the glow
                half thru = saturate(-nl * 1.4h + 0.1h) * (0.35h + 0.65h * pow(saturate(dot(-V_, L.direction)), 3));
                half3 glow = alb * saturate(alb * 2.4h + half3(0.06h, 0.09h, 0));
                c += Lc * glow * thru * sh * _Thin * 1.3h * ao;
                // a waxy cuticle: a tight glint, a broad sheen and the sky at grazing angles
                half3 h = normalize(L.direction + V_); half nh = saturate(dot(n, h));
                c += Lc * sh * saturate(nl * 4) * (pow(nh, 80) * 0.45h + pow(nh, 12) * 0.04h) * _Spec * ao;
                c += EnvSky(reflect(-V_, n)) * (0.03h + pow(1 - nv, 4) * 0.3h) * _Spec * ao * rimK;
                c += Lamps(i.w, suv, n, V_, alb, ao, 0.3h, _Spec * 0.5h, 40);
            #elif defined(_LOOK_MOSS)
                half nl = dot(n, L.direction), nv = saturate(dot(n, V_));
                half3 amb = SampleSH(n) * aoI;
            #if !defined(_BEETS_LOW)
                // tussocks: mottled clumps with paler tips up close, faded out before they could shimmer
                half near = saturate(2.2h - distance(i.w, _WorldSpaceCameraPos) * (1.0h / 6));
                float2 mq = (i.w.xz + i.w.y * float2(0.71, -0.53)) * 4.5;
                half4 nz = SAMPLE_TEXTURE2D(_BeetNoise, sampler_BeetNoise, mq);
                half tuss = lerp(0.5h, saturate(nz.r * 1.6h - 0.3h), near);
                alb *= lerp(0.72h, 1.12h, tuss);
                alb = lerp(alb, alb * half3(1.22h, 1.25h, 0.78h) + half3(0.02h, 0.025h, 0), smoothstep(0.55h, 0.8h, nz.g) * near * 0.6h);
                ao *= lerp(1, 0.75h + 0.25h * tuss, near);
            #endif
                // light sinks deep into the pile (a wide wrap) and the tips catch it at the silhouette
                half dif = saturate((nl + 0.5h) / 1.5h);
                c = alb * (amb * ao * 1.1h + Lc * dif * sh * aoD * dao);
                half fz = pow(1 - nv, 2.5h);
                c += fz * (Lc * saturate(nl + 0.5h) * sh * 0.45h + amb * 0.35h) * (alb * 1.4h + 0.03h) * _Rim * ao * rimK;
                half back = saturate(dot(-V_, L.direction)); back *= back;
                c += Lc * alb * saturate(alb * 2 + 0.05h) * back * fz * sh * _Thin * 0.6h * ao;
                c += Lamps(i.w, suv, n, V_, alb, ao, 0.5h, 0, 1);
            #else // skin
            #if !defined(_BEETS_LOW)
                // fine pores and dimples up close, gone by 20 m
                half near = _MicroAmt * saturate(2 - distance(i.w, _WorldSpaceCameraPos) * (1.0 / 10)) * (1 - _BeetPlain);
                float2 muv = i.uv * _MicroScale;
                float2 gx = ddx(muv), gy = ddy(muv);
                half3 T, B; BeetFrame(i.w, muv, n, T, B);
                half gloss = 1;
                UNITY_BRANCH if (near > 0.001)
                {
                    half4 mm = SAMPLE_TEXTURE2D_GRAD(_Micro, sampler_Micro, muv, gx, gy);
                    n = BeetBump(n, T, B, mm.rg * 2 - 1, near);
                    gloss = lerp(1, mm.a, saturate(near * 1.5));
                }
            #else
                half gloss = 1;
            #endif
                if (_BlushMat > 0.5h) alb = lerp(alb, alb * half3(1.18h, 0.78h, 0.84h) + half3(0.1h, 0, 0.03h), _Blush);
                half nl = dot(n, L.direction), nv = saturate(dot(n, V_));
                // light from under the skin, in the skin's own colour
                half3 sss = saturate(alb * _Scatter.rgb * 2.0h + _Scatter.rgb * 0.06h);
                half down = saturate(0.55h - n.y * 0.6h);
                half3 amb = (SampleSH(n) + _BeetBounce.rgb * down * down) * aoI * lerp(1, sss * 1.4h, 0.05h);
                // red wraps furthest, so the terminator glows warm; shadow edges soften to red the same way
                half3 w = _Wrap * half3(0.24h, 0.08h, 0.03h);
                half3 dif = smoothstep(-0.12h - w, 0.62h, nl.xxx);
                half3 shc = lerp(sh.xxx, sqrt(sh).xxx, half3(0.55h, 0.2h, 0.08h));
                half term = saturate(1 - abs(nl * 2.2h - 0.1h)) * sh * 0.12h;
                c = alb * (amb * ao + Lc * (dif * shc * aoD * dao)) + Lc * term * sss * alb * ao;
                // backlit: light glows through thin edges (ears, noses, root hairs), warm
                half back = saturate(dot(-V_, L.direction));
                back *= back;
                half edge = pow(1 - nv, 2);
                c += Lc * sss * back * (edge * 0.85h + 0.15h) * _Thin * (0.35h + 0.65h * sh) * 0.55h * ao;
                // waxy: a broad soft sheen and a tighter highlight, and the sky at grazing angles
                half3 h = normalize(L.direction + V_);
                half nh = saturate(dot(n, h));
                c += Lc * sh * saturate(nl * 4) * (pow(nh, 14) * 0.035h + pow(nh, 24 + _Spec * 140) * _Spec * 0.9h) * gloss * ao;
                c += EnvSky(reflect(-V_, n)) * pow(1 - nv, 4) * (0.06h + _Spec * 0.35h) * ao * rimK;
                // a soft rim of sky, warmer against the sun
                half r = pow(1 - nv, 3) * saturate(n.y * 0.5h + 0.6h);
                c += r * (_BeetSkyHor.rgb * 0.28h + Lc * saturate(-dot(V_, L.direction) + 0.25h) * 0.4h * sh) * _Rim * ao * rimK * (sss * 0.6h + 0.4h);
                c += Lamps(i.w, suv, n, V_, alb, ao, 0.45h, _Spec, 12 + _Spec * 60);
            #endif
            #if !defined(_BEETS_LOW)
                c = BeetRoomLight(c, alb, ao, n, BeetRoomIn(i.w, n)); // indoors: the room's light, not the sky's (Interior.hlsl)
            #endif
                c += _Flash.rgb * _Flash.a * (0.4h + pow(1 - saturate(dot(n, V_)), 2));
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
