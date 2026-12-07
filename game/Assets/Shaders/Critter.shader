Shader "Beets/Critter"
{
    // Butterflies, moths, bees, birds, gulls and fish: two small meshes drawn instanced. Each creature's colour and wing
    // angle come per instance (_Col.a: flap angle in radians, +10 when the wings are folded; for fish, the tail phase).
    // Shapes and markings are drawn here rather than textured, so there is nothing to load.
    Properties { _Kind ("Kind: 0 butterfly 1 moth 2 bee 3 bird 4 gull 5 fish", Float) = 0 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="AlphaTest" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "BeetsCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Kind;
            CBUFFER_END
            UNITY_INSTANCING_BUFFER_START(Props)
                UNITY_DEFINE_INSTANCED_PROP(float4, _Col)
            UNITY_INSTANCING_BUFFER_END(Props)
            // uv: xy shape coordinates, z part (0 body, 1 wing, 2 fish), w wing side (-1 left, +1 right)
            struct A { float4 p:POSITION; float4 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 p:SV_POSITION; float4 uv:TEXCOORD0; float3 w:TEXCOORD1; half4 c:TEXCOORD2; half3 n:TEXCOORD3; half3 f:TEXCOORD4; };
            V vert(A i)
            {
                V o; UNITY_SETUP_INSTANCE_ID(i);
                float4 c = UNITY_ACCESS_INSTANCED_PROP(Props, _Col);
                float3 p = i.p.xyz;
                float3 nO = i.uv.z < 0.5 && i.uv.w > 1.5 || i.uv.z > 1.5 ? float3(1, 0, 0) : float3(0, 1, 0); // the side of a creature, or its back
                bool bee = _Kind > 1.5 && _Kind < 2.5;
                if (bee && i.uv.z < 0.5) p.xy *= 2.4; // a plump, striped body
                if (i.uv.z > 0.5 && i.uv.z < 1.5)
                {
                    float a = c.a, fold = step(5, a); a -= fold * 10;
                    float x = abs(p.x) * lerp(1, 0.3, fold) * (bee ? 0.5 : 1);
                    float bend = a * (0.8 + 0.45 * i.uv.x); // the tips lag behind the root
                    p.x = i.uv.w * x * cos(bend);
                    p.y += x * sin(bend) + fold * 0.04;
                    nO = float3(-i.uv.w * sin(bend), cos(bend), 0); // the top of the wing, as it beats
                }
                else if (i.uv.z > 1.5) // fish: the tail sweeps from side to side
                    p.x += sin(c.a + p.z * 5) * 0.09 * saturate(0.6 - p.z);
                o.w = TransformObjectToWorld(p);
                o.p = TransformWorldToHClip(o.w);
                o.uv = i.uv; o.c = c; o.n = TransformObjectToWorldNormal(nO); o.f = TransformObjectToWorldDir(float3(0, 0, 1));
                return o;
            }
            half4 frag(V i, half face:VFACE):SV_Target
            {
                float2 q = i.uv.xy;
                half3 base = i.c.rgb, c = base;
                int k = (int)(_Kind + 0.5);
                half glow = 0;
                bool fowl = k >= 3 && k <= 4;
                half3 nT = normalize(i.n), Vd = normalize(_WorldSpaceCameraPos - i.w);
                bool top = dot(nT, Vd) >= 0; // seeing its back (or the top of a wing), not its belly
                half3 fw = normalize(i.f), bend = 0; // bends the flat card into a rounded body or a cambered wing
                if (i.uv.z < 0.5 && fowl) // birds: a body seen from above and from the side, with a head, a beak and a tail
                {
                    bool side = i.uv.w > 1.5;
                    float y = q.y, x = (q.x - 0.5) * (side ? 0.14 : 0.18); // metres: y from the tail to the beak
                    float bd, hd, bk, tl;
                    if (side)
                    {
                        bd = (1 - length(float2((x + 0.006) / 0.058, (y - 0.55) / 0.27))) * 0.05;
                        hd = 0.046 - length(float2(x - 0.024, y - 0.83));
                        bk = y > 0.85 ? 0.013 * saturate((0.99 - y) / 0.14) - abs(x - 0.02) : -1;
                        tl = y < 0.42 ? 0.012 - abs(x - (0.012 + (0.42 - y) * 0.07)) : -1;
                    }
                    else
                    {
                        bd = (1 - length(float2(x / 0.085, (y - 0.56) / 0.27))) * 0.05;
                        hd = 0.066 - length(float2(x, y - 0.83));
                        bk = y > 0.87 ? 0.02 * saturate((0.99 - y) / 0.12) - abs(x) : -1;
                        tl = y < 0.42 ? (0.034 + saturate(0.36 - y) * 0.13) - abs(x) - (y < 0.05 && abs(x) < 0.028 ? 1 : 0) : -1;
                    }
                    clip(max(max(bd, hd), max(bk, tl)));
                    half3 ac = normalize(side ? cross(fw, nT) : cross(nT, fw)); // across the card: up the side, or out to the right
                    bend = ac * clamp(x / (side ? 0.06 : 0.085), -1, 1) * 1.3;
                    bool gull = k == 4, beak = bk > 0 && hd <= 0 && bd <= 0;
                    half3 back = gull ? half3(0.72, 0.75, 0.8) : base, belly = gull ? half3(0.96, 0.96, 0.94) : lerp(base, half3(0.62, 0.55, 0.45), 0.45);
                    c = side ? lerp(belly, back, smoothstep(-0.02, 0.015, x)) : back;
                    if (!gull) c = lerp(c, base * 0.55, step(0, hd) * (side ? step(0.0, x - 0.005) : 1)); // a darker cap
                    else c = lerp(c, half3(0.97, 0.97, 0.96), step(0, hd));
                    c = lerp(c, base * 0.7, step(0, tl) * step(bd, 0) * step(hd, 0));
                    if (beak) c = gull ? half3(0.98, 0.8, 0.15) : half3(0.95, 0.62, 0.12);
                    if (side) c = lerp(c, half3(0.02, 0.02, 0.03), step(length(float2(x - 0.03, y - 0.86)), 0.009));
                }
                else if (i.uv.z < 0.5) // body, an ellipse along v
                {
                    float2 d = (q - 0.5) * 2;
                    clip(1 - dot(d, d));
                    c = k == 2 ? (frac(q.y * 3.5) > 0.5 ? half3(0.95, 0.72, 0.08) : half3(0.06, 0.05, 0.04))
                      : k == 4 ? lerp(half3(0.95, 0.95, 0.93), half3(0.95, 0.75, 0.2), step(0.9, q.y))
                      : k >= 3 ? base * 0.8 : half3(0.08, 0.06, 0.05);
                }
                else if (i.uv.z < 1.5) // a wing: u from the root out to the tip, v from back to front
                {
                    if (k == 0)
                    {
                        float f = length((q - float2(0.5, 0.66)) / float2(0.52, 0.36)), h = length((q - float2(0.36, 0.28)) / float2(0.4, 0.3));
                        float d = min(f, h);
                        clip(1 - d);
                        c = lerp(base, base * 0.22, smoothstep(0.7, 0.9, d));
                        c = lerp(half3(1, 1, 0.95), c, step(1, length((q - float2(0.74, 0.78)) / 0.075)));
                        float e = length((q - float2(0.42, 0.24)) / 0.1);
                        c = lerp(c, half3(0.08, 0.06, 0.1), step(e, 1) * step(0.55, e));
                        c *= 0.55 + 0.45 * smoothstep(0, 0.22, q.x);
                    }
                    else if (k == 1)
                    {
                        clip(1 - length((q - float2(0.45, 0.52)) / float2(0.56, 0.42)));
                        c = base * (0.78 + 0.25 * q.y) * (0.85 + 0.15 * sin(q.x * 18));
                        glow = 0.3;
                    }
                    else if (k == 2)
                    {
                        clip(1 - length((q - float2(0.5, 0.6)) / float2(0.5, 0.3)));
                        c = half3(0.62, 0.68, 0.78) + 0.25 * q.x;
                    }
                    else // birds: an arm that is broad at the root, a wrist, then long primaries that split into fingers
                    {
                        float x = q.x, z = (q.y - 0.5) * 0.8, sw = smoothstep(0.38, 1.0, x);
                        float le = 0.13 + 0.05 * sin(x * 2.8) - 0.2 * sw * sqrt(sw);
                        float te = -0.15 + 0.02 * x + 0.08 * sw + (k == 3 ? smoothstep(0.55, 0.75, x) * (1 - abs(sin(x * 3.14159 * 7))) * 0.07 : 0);
                        if (k == 4) { float mid = (le + te) * 0.5, hw = (le - te) * 0.42; le = mid + hw; te = mid - hw; } // gulls: long and slim
                        clip(min(le - z, z - te));
                        float u = saturate((z - te) / max(le - te, 1e-3)); // 0 at the trailing edge, 1 at the leading edge
                        float fl = x * 46, fs = saturate(1.4 - fwidth(fl) * 1.2);
                        half feather = 1 - (0.5 + 0.5 * sin(fl * 6.2832)) * 0.14 * fs * (1 - u); // the separate flight feathers
                        if (k == 4)
                        {
                            c = top ? half3(0.68, 0.72, 0.78) : half3(0.97, 0.97, 0.95);
                            c = lerp(c, half3(0.98, 0.98, 0.97), step(u, 0.12) * step(x, 0.75));      // white trailing edge
                            c = lerp(c, half3(0.05, 0.05, 0.06), step(0.8, x) * (top ? 1 : 0.7));      // black tips
                        }
                        else
                        {
                            half3 cov = base * 1.3 + 0.03, prim = base * 0.5;
                            c = top ? base : lerp(base, half3(0.55, 0.52, 0.48), 0.35);
                            if (top) c = lerp(c, cov, step(0.58, u) * step(x, 0.62));                   // pale coverts along the arm
                            c = lerp(c, prim, smoothstep(0.55, 0.7, x));                                // dark primaries
                            c = lerp(c, c * 0.72, step(u, 0.15));                                       // dark trailing edge
                        }
                        c *= feather;
                        bend = fw * (u - 0.55) * 0.9; // cambered: the leading edge rolls over to meet the light
                    }
                }
                else // fish, side on: a body and a forked tail
                {
                    float2 d = (q - float2(0.58, 0.5)) / float2(0.42, 0.22);
                    float tail = step(q.x, 0.24) * step(abs(q.y - 0.5), 0.05 + (0.24 - q.x) * 1.5);
                    clip(max(1 - dot(d, d), tail - 0.5));
                    c = lerp(base, base * 1.6 + 0.12, saturate((0.5 - q.y) * 2.5)); // a pale belly
                    c = lerp(c, half3(0.02, 0.02, 0.03), step(length((q - float2(0.86, 0.58)) / 0.035), 1));
                }
                Light L = GetMainLight();
                half3 lit = SampleSH(half3(0, 1, 0)) + L.color * (saturate(L.direction.y) * 0.6 + 0.25);
                if (fowl)
                {
                    // lit by the side we see: a sunlit back, a belly in its own shadow against the sky, sun through the feathers
                    half3 ns = normalize((top ? nT : -nT) + bend);
                    half nl = dot(ns, L.direction);
                    lit = SampleSH(ns) * 1.1 + L.color * (smoothstep(-0.2, 0.8, nl) * 0.85 + 0.04);
                    if (i.uv.z > 0.5) lit += L.color * saturate(-nl) * 0.25 * half3(1, 0.82, 0.55);
                    lit += _BeetSkyHor.rgb * pow(saturate(1 - abs(dot(nT, Vd))), 3) * 0.35;
                }
                half3 col = c * lit + c * glow * _BeetAtmo.x;
                return half4(BeetFog(col, i.w), 1);
            }
            ENDHLSL
        }
    }
}
