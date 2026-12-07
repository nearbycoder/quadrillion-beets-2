#ifndef BEETS_INTERIOR
#define BEETS_INTERIOR
// Indoor light (Interior.cs). The room nearest the camera (the Shed) hands its shape and its light to the shaders:
// anything inside its walls is lit by the room instead of the open sky (warm wood bounce, lamps at night) and shiny
// things reflect the room, not the sky. Include after BeetsCommon.hlsl. Characters and props: call BeetRoomLight()
// after the lighting and ShineRoom() instead of Shine().
float4x4 _BeetRoomW2L;  // world -> room space: metres, origin on the floor at the room's centre, y up
float4x4 _BeetRoomL2W;
float4 _BeetRoomSize;   // xyz half width, height to the ridge, half depth (to the middle of the walls); w roof fall per metre from the ridge
float4 _BeetRoomOn;     // x 1 while a room is near, y 1 when the room's reflection cube is live, z its last mip, w lamps lit 0..1
float4 _BeetRoomProbe;  // xyz where the cube was taken, room space
half4 _BeetRoomUp, _BeetRoomSide, _BeetRoomDown; // light inside the room, linear: from above, sideways, from the floor
half4 _BeetRoomRefl;    // the room's average colour, for reflections without a cube
TEXTURECUBE(_BeetRoomCube); SAMPLER(sampler_BeetRoomCube);

float3 BeetRoomPos(float3 posWS) { return mul(_BeetRoomW2L, float4(posWS, 1)).xyz; }
// Metres inside the room (negative outside): walls, floor and the roof's slope.
float BeetRoomDepth(float3 q)
{
    float roof = _BeetRoomSize.y - abs(q.x) * _BeetRoomSize.w - q.y;
    return min(min(_BeetRoomSize.x - abs(q.x), _BeetRoomSize.z - abs(q.z)), min(q.y + 0.3, roof));
}
// 0 outside, 1 inside. Tested a little way along the surface's normal, so the two faces of a thin wall or a
// double-sided roof sheet fall on their own sides: the inner face looks into the room, the outer one out of it.
half BeetRoomIn(float3 posWS, half3 n)
{
    if (_BeetRoomOn.x < 0.5) return 0;
    return saturate(BeetRoomDepth(BeetRoomPos(posWS + n * 0.3)) * 4 + 0.5);
}
half3 BeetRoomAmb(half3 n)
{
    return lerp(_BeetRoomSide.rgb, n.y > 0 ? _BeetRoomUp.rgb : _BeetRoomDown.rgb, abs(n.y));
}
// Swap the sky's light for the room's: c is the lit colour, alb/ao the surface's.
half3 BeetRoomLight(half3 c, half3 alb, half ao, half3 n, half room)
{
    UNITY_BRANCH if (room > 0.001)
    {
        half down = saturate(0.55h - n.y * 0.6h);
        half3 sky = SampleSH(n) + _BeetBounce.rgb * down * down; // what BeetLightM gave it from outdoors
        c = max(c + alb * ao * room * (BeetRoomAmb(n) - sky), c * 0.3h);
    }
    return c;
}
// The room seen in a mirror direction: the live cube, box-projected onto the walls, or the room's colour.
half3 BeetRoomRefl(float3 posWS, half3 r, half rough)
{
    // one exit (lane V): FXC (D3D, and the GL/Vulkan/Metal cross-compiles) warned "potentially uninitialized" on the early return
    half3 o = _BeetRoomRefl.rgb * (0.75h + 0.25h * r.y);
    UNITY_BRANCH if (_BeetRoomOn.y > 0.5)
    {
        float3 p = BeetRoomPos(posWS);
        float3 d = mul((float3x3)_BeetRoomW2L, (float3)r);
        float3 c = float3(0, _BeetRoomSize.y * 0.5, 0), h = float3(_BeetRoomSize.x, _BeetRoomSize.y * 0.5, _BeetRoomSize.z);
        float3 dd = abs(d) < 1e-4 ? 1e-4 : d;
        float3 t = ((d > 0 ? h : -h) + c - p) / dd;
        float tm = max(min(min(t.x, t.y), t.z), 0);
        float3 dw = mul((float3x3)_BeetRoomL2W, p + d * tm - _BeetRoomProbe.xyz);
        o = SAMPLE_TEXTURECUBE_LOD(_BeetRoomCube, sampler_BeetRoomCube, dw, rough * _BeetRoomOn.z).rgb;
    }
    return o;
}
// Shine() from BeetsCommon with the room in the reflection where room > 0. Keep in step with Shine.
half3 ShineRoom(half3 c, half3 n, half3 V, half3 alb, half spec, half metal, half ao, float3 posWS, half room)
{
    half3 r = reflect(-V, n);
    half3 e = EnvSky(r);
    UNITY_BRANCH if (room > 0.001) e = lerp(e, BeetRoomRefl(posWS, r, 1 - spec), room);
    half f = pow(1 - saturate(dot(n, V)), 4);
    half3 m = c * 0.55h + e * alb * (1.15h + f) * ao;
    half3 d = c + e * (spec * spec * 0.16h + f * spec * 0.5h) * ao;
    return lerp(d, m, metal);
}
#endif
