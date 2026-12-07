Shader "Beets/RoomAir"
{
    // Dusty air in a room (Interior.cs): beams of sun or moonlight through skylights, windows and doors. Drawn as the
    // room's box from inside (front faces culled, so it works with the camera in the room or looking in through a
    // door); each pixel walks its view ray through the room up to the first solid thing and asks the sun's shadow map
    // at each step whether that bit of air is in the light. The roof, walls and trusses make the beams.
    Properties { }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+2" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend One One ZWrite Off ZTest Always Cull Front
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "BeetsCommon.hlsl"
            #include "Interior.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            float4 _BeetRoomAir; // x density per metre, y steps, z forward scatter (0..0.9), w dust
            struct V { float4 p:SV_POSITION; float3 w:TEXCOORD0; };
            V vert(float4 p:POSITION) { V o; o.w = TransformObjectToWorld(p.xyz); o.p = TransformWorldToHClip(o.w); return o; }
            float Ign(float2 p) { return frac(52.9829189 * frac(dot(p, float2(0.06711056, 0.00583715)))); }
            half4 frag(V i):SV_Target
            {
                float3 ro = _WorldSpaceCameraPos, rd = normalize(i.w - ro);
                // the ray through the room's box, in room space (a rigid transform, so distances stay in metres)
                float3 o = BeetRoomPos(ro), d = mul((float3x3)_BeetRoomW2L, rd);
                float3 c = float3(0, _BeetRoomSize.y * 0.5, 0), h = float3(_BeetRoomSize.x, _BeetRoomSize.y * 0.5, _BeetRoomSize.z);
                float3 inv = 1 / (abs(d) < 1e-5 ? 1e-5 : d);
                float3 ta = (c - h - o) * inv, tb = (c + h - o) * inv;
                float3 tn = min(ta, tb), tf = max(ta, tb);
                float t0 = max(max(max(tn.x, tn.y), tn.z), 0), t1 = min(min(tf.x, tf.y), tf.z);
                // and no further than the first solid thing
                float2 suv = i.p.xy / _ScaledScreenParams.xy;
                float eye = LinearEyeDepth(SampleSceneDepth(suv), _ZBufferParams);
                float3 fwd = -UNITY_MATRIX_V[2].xyz;
                t1 = min(t1, eye / max(dot(rd, fwd), 1e-3));
                if (t1 <= t0) return 0;
                int n = (int)_BeetRoomAir.y;
                float dt = (t1 - t0) / n;
                float j = Ign(i.p.xy);
                half strength = GetMainLightShadowParams().x;
                half lit = 0;
                [loop] for (int k = 0; k < n; k++)
                {
                    float3 p = ro + rd * (t0 + (k + j) * dt);
                    float3 q = BeetRoomPos(p);
                    // only under the roof
                    half inside = saturate(BeetRoomDepth(q) * 3);
                    float4 sc = TransformWorldToShadowCoord(p);
                    sc.w = 1; // unused for the sun (no perspective divide); URP sets 0, and FXC warned on its dead divide (lane V)
                    half s = MainLightRealtimeShadow(sc);
                    s = saturate((s - (1 - strength)) / max(strength, 0.01h)); // the shadow map's own answer, not the softened one
                    // slow dust: two drifting noise layers make the air uneven
                    half a = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, p.xz * 0.21 + p.y * 0.13 + _Time.y * 0.011, 0).r;
                    half b = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, p.zy * 0.37 - p.x * 0.09 - _Time.y * 0.017, 0).g;
                    lit += s * inside * lerp(1, 0.35h + a * b * 2.6h, _BeetRoomAir.w);
                }
                Light L = GetMainLight();
                // light scatters mostly forward: brightest looking towards the sun (Henyey-Greenstein, a little isotropic)
                half g = _BeetRoomAir.z, mu = dot(rd, L.direction);
                half hg = (1 - g * g) / pow(abs(1 + g * g - 2 * g * mu), 1.5h);
                half phase = 0.4h + 0.6h * hg * 0.25h;
                half3 col = L.color * lit * dt * _BeetRoomAir.x * phase * CloudShade(ro + rd * (t0 + t1) * 0.5);
                return half4(col, 0);
            }
            ENDHLSL
        }
    }
}
