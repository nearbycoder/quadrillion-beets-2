Shader "Beets/Window"
{
    // Window glass. By day: dark glass that mirrors the sky, with a dim room behind it. From dusk the rooms light up one
    // window at a time (Lamps.cs sets _BeetWin): a warm lamp-lit room seen through the glass with depth (interior
    // mapping), wallpaper, a cabinet and curtains that glow from behind. No shadow caster, so sunlight comes in.
    // The glass quads carry their own size in the UVs (town.py window(): integer part = size in 5 cm steps,
    // fraction = place across the pane). _Room 0 is plain glass that just glows (round and arched panes).
    Properties
    {
        _Room ("Room behind the glass", Float) = 1
        _Warm ("Lamp colour", Color) = (1, 0.68, 0.36, 1)
        _Lit ("Lights on at night", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull Off
        HLSLINCLUDE
        #include "BeetsCommon.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half _Room, _Lit; half4 _Warm;
        CBUFFER_END
        float4 _BeetWin; // x how lit the town's windows are (0 day .. 1 night), y 1 lights flicker (late night)
        struct A { float4 p:POSITION; float3 n:NORMAL; float4 c:COLOR; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
        ENDHLSL
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _BEETS_LOW
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; half3 n:TEXCOORD1; half4 c:COLOR; float2 uv:TEXCOORD2; };
            V vert(A i)
            {
                V o; UNITY_SETUP_INSTANCE_ID(i);
                o.w = TransformObjectToWorld(i.p.xyz); o.n = TransformObjectToWorldNormal(i.n);
                o.p = TransformWorldToHClip(o.w); o.c = half4(Srgb(i.c.rgb), i.c.a); o.uv = i.uv;
                return o;
            }
            float Hash(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
            half4 frag(V i, half face:VFACE):SV_Target
            {
                half3 n = normalize(i.n);
                half3 V_ = normalize(GetWorldSpaceViewDir(i.w));
                half night = _BeetAtmo.x;
                float2 cell = floor(i.uv), f = frac(i.uv);
                float2 size = max(cell * 0.05, 0.2);
                half3 T, B; BeetFrame(i.w, i.uv, n, T, B); // derivatives: before any branch
                // a clean frame in the pane (windows stand upright); the derivatives only say which way u and v run
                half3 T0 = normalize(cross(half3(0, 1, 0), n) + half3(1e-4, 0, 0)), B0 = cross(n, T0);
                T = dot(T, T0) < 0 ? -T0 : T0; B = dot(B, B0) < 0 ? -B0 : B0;
                // from inside looking out: bright daylight through the glass, a dark pane at night
                if (face <= 0)
                {
                    half3 out_ = min(EnvSky(-V_) * (0.52h - night * 0.28h), 1.0h) * half3(0.96h, 0.98h, 1.0h) + _Warm.rgb * _BeetWin.x * 0.04h;
                    // lane N: not a flat white card. Below the horizon the land shows, the frame's reveal shades the pane's
                    // edges and the glass carries a little grime, so a window reads as a window against the bright day
                    half3 land = (_BeetBounce.rgb * 1.6h + half3(0.16h, 0.2h, 0.1h)) * (0.9h - night * 0.7h);
                    out_ = lerp(out_, land, smoothstep(0.02h, -0.06h, -V_.y) * 0.85h);
                    half2 ed = min(f, 1 - f) * size / 0.06; // metres in from the frame, in reveal widths
                    out_ *= lerp(0.55h, 1, saturate(min(ed.x, ed.y))) * (0.9h + 0.1h * i.c.r);
                    return half4(BeetFog(out_, i.w), 1);
                }
                half plain = 1 - _Room;
            #if defined(_BEETS_LOW)
                plain = 1;
            #endif
                // one window, one household: its own moment to light up in the evening, its own wallpaper
                float3 ctr = floor((plain > 0.5 ? i.w : i.w - T * (f.x - 0.5) * size.x - B * (f.y - 0.5) * size.y) * 0.7 + 0.5); // steady per window
                float hsh = Hash(ctr * 1.7 + 3.1), hsh2 = Hash(ctr.zxy * 2.3 + 7.7);
                half on = smoothstep(hsh * 0.75, hsh * 0.75 + 0.12, _BeetWin.x) * step(hsh2, 0.86) * _Lit; // a few stay dark all night
                on *= 1 - _BeetWin.y * 0.06 * step(0.92, frac(_Time.y * (0.7 + hsh) + hsh2 * 7)); // a faint flutter, late on
                // lane S: each household's own light: most rooms a warm lamp, some a paler cream, a few the cool flicker of a
                // screen, and brighter or dimmer, so a row of windows at night isn't one flat orange
                float hsh3 = Hash(ctr.yzx * 3.7 + 1.9);
                half3 warm = _Warm.rgb * lerp(half3(1, 1, 1), half3(1.05, 0.86, 0.7), hsh2);
                warm = hsh3 < 0.62 ? warm : hsh3 < 0.88 ? half3(1.0, 0.84, 0.62) : half3(0.55, 0.68, 1.0) * (0.75h + 0.25h * sin(_Time.y * 9 + hsh * 20) * sin(_Time.y * 3.1));
                warm *= 0.7h + 0.6h * frac(hsh3 * 5.3);
                half3 day = EnvSky(half3(0, 0.2, 0)) * 0.10h * (1 - night);
                half3 room;
                UNITY_BRANCH if (plain > 0.5)
                {
                    room = warm * on * (1.2h + 0.6h * hsh) * (0.75h + 0.25h * f.y) + day;
                }
                else
                {
                    // the room behind the glass: a box a little wider than the window, ~2.4 m deep, the floor ~0.9 m below the sill
                    half3 rd = half3(dot(-V_, T), dot(-V_, B), dot(V_, n));
                    rd.z = max(rd.z, 0.05h);
                    float rw = max(size.x * 0.5 + 0.5, 1.0), fl = -(size.y * 0.5 + 0.9), cl = size.y * 0.5 + 0.55, dep = 2.4;
                    float3 ro = float3((f.x - 0.5) * size.x, (f.y - 0.5) * size.y, 0);
                    float tx = ((rd.x > 0 ? rw : -rw) - ro.x) / (abs(rd.x) > 1e-3 ? rd.x : 1e-3);
                    float ty = ((rd.y > 0 ? cl : fl) - ro.y) / (abs(rd.y) > 1e-3 ? rd.y : 1e-3);
                    float tz = dep / rd.z;
                    float t = min(min(abs(tx), abs(ty)), tz);
                    float3 hp = ro + rd * t;
                    // wallpaper colours: cream, sage, rose, duck-egg
                    half3 paper = hsh < 0.25 ? half3(0.80, 0.70, 0.52) : hsh < 0.5 ? half3(0.52, 0.62, 0.44) : hsh < 0.75 ? half3(0.78, 0.50, 0.46) : half3(0.48, 0.64, 0.68);
                    paper *= 0.9h + 0.1h * step(0.5, frac(hp.x * 4 + hp.z * 4));             // stripes
                    half3 alb = paper;
                    if (t == abs(ty)) alb = rd.y > 0 ? half3(0.82, 0.78, 0.70) : half3(0.36, 0.22, 0.13) * (0.85h + 0.15h * step(0.5, frac(hp.x * 3))); // ceiling, boards
                    else if (t == tz)
                    {
                        // a dresser against the back wall and a picture above it
                        float cx = (hsh2 - 0.5) * rw;
                        if (abs(hp.x - cx) < 0.45 && hp.y < fl + 0.9) alb = half3(0.50, 0.32, 0.18) * (0.8h + 0.2h * step(0.5, frac((hp.y - fl) * 3.3)));
                        else if (abs(hp.x - cx) < 0.25 && abs(hp.y - (fl + 1.55)) < 0.18) alb = half3(0.85, 0.62, 0.30);
                    }
                    // a lamp: hanging in the middle, or a table lamp off to one side (lane S: brighter close to it and falling off
                    // into dim corners, the side walls at a grazing angle darker still, so the room has depth from 9 m)
                    // (placed by the pane's size, so a small hut window still frames it)
                    float3 lp = hsh2 < 0.5 ? float3((hsh - 0.5) * size.x * 0.5, size.y * 0.28, dep * 0.5) : float3((hsh - 0.5) * size.x * 0.9, -size.y * 0.1, dep * 0.75);
                    float3 dl = lp - hp;
                    half lamp = 1.7h / (1 + dot(dl, dl) * 2.2h);
                    if (t == abs(tx)) lamp *= 0.6h;
                    room = alb * (warm * on * (lamp + 0.035h) + day * 3);
                    // depth haze: the far side of the room a touch darker
                    room *= 1 - saturate(hp.z / dep) * 0.25h;
                    // the lamp itself: a glowing shade, the brightest thing in the window
                    float tl = dot(lp - ro, rd);
                    float3 ql = ro + rd * max(tl, 0) - lp;
                    room += warm * on * (exp(-dot(ql, ql) * 90) * 1.3h + exp(-dot(ql, ql) * 12) * 0.2h) * step(tl, t + 0.2);
                    // furniture between the window and the lamp, dark against the lit wall, with the parallax of real depth:
                    // the back of an armchair or a sofa, and a plant on a stand
                    float zm = 0.55 + hsh * 0.7, tm = zm / rd.z;
                    float2 m2 = (ro + rd * tm).xy;
                    float ax = (frac(hsh * 13.1) - 0.5) * size.x;
                    float cy = -size.y * (0.12 + 0.2 * frac(hsh2 * 4.3));
                    half chair = step(abs(m2.x - ax), 0.35 + 0.3 * step(0.5, hsh3)) * step(m2.y, cy - pow(saturate(abs(m2.x - ax) * 2.2), 6) * 0.2);
                    float2 pp = m2 - float2(ax + (hsh2 < 0.5 ? 0.45 : -0.45) * max(size.x, 0.6), size.y * 0.05);
                    half leafy = Hash(float3(floor(m2 * 14), hsh));
                    half plant = step(length(pp * float2(1, 1.3)), 0.2 + leafy * 0.07) + step(abs(pp.x), 0.03) * step(pp.y, 0) * step(-0.75, pp.y);
                    half mid = saturate(chair * step(0.25, hsh2) + plant * step(frac(hsh * 7.7), 0.55)) * step(tm, t);
                    half3 midC = (chair > 0.5 ? half3(0.30, 0.16, 0.12) : half3(0.06, 0.12, 0.05)) * (warm * on * 0.22h + day * 2);
                    room = lerp(room, midC, mid);
                    // curtains drawn back to either side, lit from behind
                    half cu = smoothstep(0.24h, 0.18h, f.x) + smoothstep(0.76h, 0.82h, f.x);
                    half3 cloth = (hsh2 < 0.5 ? half3(0.75, 0.22, 0.24) : half3(0.86, 0.72, 0.42)) * (0.82h + 0.18h * sin(f.x * 70));
                    room = lerp(room, cloth * (warm * on * 0.8h + day * 2), saturate(cu));
                    // some households pull a blind half down: lit through from behind, with its slats and a pull cord
                    half blindY = 1 - frac(hsh2 * 9.1) * 0.6;
                    half bl = step(0.68, frac(hsh * 3.3)) * step(blindY, f.y);
                    room = lerp(room, half3(0.92, 0.82, 0.66) * (warm * on * 0.45h * (0.85h + 0.15h * step(0.5, frac(f.y * size.y * 12))) + day * 2), bl);
                }
                // the glass: a fresnel mirror of the sky, its streaky vertex colour, the sun's glint
                half nv = saturate(dot(n, V_));
                half fr = 0.06h + 0.94h * pow(1 - nv, 5);
                half3 sky = EnvSky(reflect(-V_, n)) * (0.7h + i.c.rgb * 1.6h);
                Light L = GetMainLight(TransformWorldToShadowCoord(i.w));
                half gl = pow(saturate(dot(n, normalize(L.direction + V_))), 220) * L.shadowAttenuation * 6;
                half3 c = room * (1 - fr) + (sky * lerp(0.55h, 0.3h, on) + L.color * gl) * max(fr, 0.12h);
                // brighter than paint at night, so the lit windows bloom like lamps do
                c += room * on * night * 0.35h;
                return half4(BeetFog(c, i.w), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R Cull Off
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
