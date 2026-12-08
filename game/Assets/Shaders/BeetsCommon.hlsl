#ifndef BEETS_COMMON
#define BEETS_COMMON
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

// Globals, set every frame by Env, DayNight and Weather.
TEXTURE2D(_BeetNoise); SAMPLER(sampler_BeetNoise);
float4 _BeetWind;      // xy dir, z strength, w gustiness
float _BeetCave;       // 0 outside, 1 in the cave
half4 _BeetSkyTop;     // sky overhead, for reflections; a = cloud cover
half4 _BeetSkyHor;     // sky at the horizon; a = sun above the horizon (0..1)
half4 _BeetAtmo;       // x night, y storm, z lightning flash, w night glow of plants
float4 _BeetHFog;      // height fog: x density, y falloff per metre, z base height, w far haze tint from the sun
float4 _BeetSnow;      // x snow line, y amount, z/w sector start/end in degrees round the town square
float _BeetSnowR;      // and no nearer the town square than this
float4 _BeetBogZone;   // the bog's sector: degrees from, to, radius from, to (its ponds are the sea plane)
half _BeetQ;           // graphics quality 0..3, for the few extras that are not worth it on a phone
float4 _BeetCloud;     // x cover 0..1, y drift x, z drift z, w high cloud amount
float4 _BeetMoon;      // xyz direction to the moon, w phase 0..1 (0.5 full)
half4 _BeetBounce;     // rgb sunlight bounced up off the ground (sun x the area's ground colour), a cloud shadow strength
half _BeetPlain;       // 1 turns off the sequel's lighting extras (micro detail, caustics), to measure what they cost
half _BeetAir;         // 0..1 how high the camera is over the land, by day (Post.cs): the aerial look

float3 Srgb(float3 c) { return SRGBToLinear(c); }

// Wind gusts are big noise blobs blown downwind across the island, so a field ripples in waves.
float GustAt(float3 p)
{
    float2 u = p.xz * 0.011 - _BeetWind.xy * _Time.y * 0.075;
    float g = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u, 0).r;
    return saturate((g - 0.38) * 2.6) * (0.55 + _BeetWind.w);
}
float WindAt(float3 p)
{
    float g = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, p.xz * 0.018 - _Time.y * 0.035, 0).r;
    float s = (g - 0.35) * 1.1 + sin(_Time.y * 2.1 + p.x * 0.9 + p.z * 0.7) * 0.18;
    return (s + GustAt(p) * 1.25) * max(_BeetWind.z, 0.2);
}

// Snow settles on things that face up, above the snow line, in the mountains only.
half SnowAt(float3 p, half ny)
{
    half res = 0;
    UNITY_BRANCH if (_BeetSnow.y > 0 && p.y >= _BeetSnow.x - 6.0 && dot(p.xz, p.xz) > _BeetSnowR * _BeetSnowR)
    {
        float a = degrees(atan2(p.z, p.x)); a += a < 0 ? 360 : 0;
        float r = length(p.xz);
        half zone = smoothstep(_BeetSnow.z - 6, _BeetSnow.z + 4, a) * smoothstep(_BeetSnow.w + 6, _BeetSnow.w - 4, a) * smoothstep(_BeetSnowR, _BeetSnowR + 25, r);
        UNITY_BRANCH if (zone > 0.001h)
        {
            half nz = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, p.xz * 0.07, 0).g;
            half h = smoothstep(_BeetSnow.x - 3, _BeetSnow.x + 5, p.y + (nz - 0.5) * 6);
            res = saturate(zone * h * smoothstep(0.35, 0.75, ny + (nz - 0.5) * 0.4) * _BeetSnow.y);
        }
    }
    return res;
}

// 0..1, how far inside the bog a point is
half BogAt(float3 p)
{
    half res = 0;
    if (_BeetBogZone.w > 0)
    {
        float r2 = dot(p.xz, p.xz);
        float rLo = _BeetBogZone.z - 5, rHi = _BeetBogZone.w + 5;
        UNITY_BRANCH if (r2 > rLo * rLo && r2 < rHi * rHi)
        {
            float a = degrees(atan2(p.z, p.x)); a += a < 0 ? 360 : 0;
            float r = sqrt(r2);
            res = smoothstep(_BeetBogZone.x - 3, _BeetBogZone.x + 5, a) * smoothstep(_BeetBogZone.y + 3, _BeetBogZone.y - 5, a)
                * smoothstep(_BeetBogZone.z - 5, _BeetBogZone.z + 5, r) * smoothstep(_BeetBogZone.w + 5, _BeetBogZone.w - 8, r);
        }
    }
    return res;
}

// The sky as seen in a direction, for reflections and fog. Matches Sky.shader closely enough to read as the same sky.
half3 EnvSky(half3 r)
{
    half3 sky = lerp(_BeetSkyHor.rgb, _BeetSkyTop.rgb, saturate(r.y * 1.3h));
    half3 gnd = lerp(_BeetSkyHor.rgb * half3(0.42h, 0.40h, 0.30h), half3(0.12h, 0.10h, 0.08h) * (1 - _BeetAtmo.x * 0.7h), saturate(-r.y * 1.4h));
    half3 c = lerp(gnd, sky, smoothstep(-0.10h, 0.06h, r.y));
    half3 cave = lerp(half3(0.10h, 0.06h, 0.14h), half3(0.42h, 0.30h, 0.55h), smoothstep(-0.3h, 0.7h, r.y));
    return lerp(c, cave, _BeetCave);
}

// Distance haze plus low-lying mist, both taking the sky's colour, warmer towards the sun.
// The haze uses Unity's exp2 fog curve, so RenderSettings.fogDensity still drives it.
half3 BeetFog(half3 c, float3 posWS)
{
    float3 v = posWS - _WorldSpaceCameraPos;
    float d = length(v);
    float3 rd = v / max(d, 1e-3);
    // the air thins with height (scale height ~90 m): the view from a peak is clearer than the view across a field
    float t2 = rd.y * d / 90;
    float thin = exp(-max(_WorldSpaceCameraPos.y, 0) / 90) * (abs(t2) > 1e-3 ? (1 - exp(-t2)) / t2 : 1 - t2 * 0.5);
    // (lane S: up in the air the near and middle distance stay crisp; the haze still closes in before the far plane)
    float hz = d * unity_FogParams.x * lerp(1, clamp(thin, lerp(0.3, 0.2, _BeetAir), 1), 1 - _BeetCave);
    float haze = 1 - exp2(-hz * hz);
    haze = max(haze, smoothstep(_ProjectionParams.z * 0.8, _ProjectionParams.z * 0.99, d)); // never a hard edge at the far plane
    float fall = max(_BeetHFog.y, 1e-3);
    float t = fall * rd.y * d;
    float f = abs(t) > 1e-3 ? (1 - exp(-t)) / t : 1 - t * 0.5;
    float mist = 1 - exp(-_BeetHFog.x * exp(min(-fall * (_WorldSpaceCameraPos.y - _BeetHFog.z), 3)) * d * f);
    // (lane S: an area's ground mist belongs to that area; seen from high above, the whole island would be under it)
    float k = 1 - (1 - haze) * (1 - saturate(mist) * 0.85 * (1 - _BeetAir * 0.7));
    half day = _BeetHFog.w * (1 - _BeetCave);
    // aerial perspective: sunlight scattered forward glows warm round the sun; away from it the air is cooler and bluer
    half mu = dot(rd, _MainLightPosition.xyz);
    half sun = (pow(saturate(mu), 8) * 0.9h + pow(saturate(mu), 2) * 0.2h) * day;
    half3 col = unity_FogColor.rgb * lerp(1, half3(0.88h, 0.95h, 1.06h), saturate(-mu) * day * 0.7h) + _MainLightColor.rgb * sun * 0.2h * haze;
    // looking up, far things fade to the sky above the horizon instead
    col = lerp(col, _BeetSkyTop.rgb, saturate(rd.y * 1.6) * 0.35 * (1 - _BeetCave));
    // looking down from up high there is no bright horizon in the way: the air between reads sky-blue
    // (lane W: a little less blue than before, it cooled the island's greens to emerald)
    col = lerp(col, col * half3(0.86h, 0.95h, 1.08h), saturate(-rd.y * 2.5) * saturate(_WorldSpaceCameraPos.y * (1.0 / 70)) * 0.5h * day);
    // and the air takes the reds out first, so hills and woods turn blue before they vanish
    half3 k3 = saturate(k * (1 + half3(-0.30h, -0.09h, 0.12h) * day * (1 - k)));
    return lerp(c, col, k3);
}

// Cloud shadows: the sky's cloud cover, projected down the sun onto the land, drifting with the wind.
half CloudShade(float3 p)
{
    if (_BeetBounce.a <= 0.001h) return 1;
    float2 u = (p.xz + _MainLightPosition.xz / max(_MainLightPosition.y, 0.25) * max(260 - p.y, 0)) * 0.0021 + _Time.y * _BeetCloud.yz * 4.5;
    half k = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u, 0).a;
    // a fair-weather sky always has a few clouds whose shadows sweep the land, big enough to read from the air
    half th = lerp(0.58h, 0.34h, saturate(_BeetCloud.x + _BeetAtmo.y));
    return 1 - smoothstep(th - 0.06h, th + 0.14h, k) * saturate(_BeetBounce.a * 1.25h);
}

// How a surface answers the light. BeetLight() is the old call (plants and foliage); props use BeetLightM().
struct BeetMat
{
    half spec;   // 0..1 strength and tightness of the highlight
    half gloss;  // 0..1 from the micro-detail map: dull spots, shiny scratches
    half sheen;  // cloth: a soft glow at grazing angles
    half aniso;  // brushed metal: the highlight stretched across the brushing
    half3 tang;  // brushing direction (world)
    half cav;    // cavity from the micro-detail map, darkens crevices
};
BeetMat BeetMatOf(half spec)
{
    BeetMat m;
    m.spec = spec; m.gloss = 1; m.sheen = 0; m.aniso = 0; m.tang = half3(1, 0, 0); m.cav = 1;
    return m;
}

half3 BeetLightM(float3 posWS, float4 posCS, half3 n, half3 alb, half ao, half trans, half3 V, half rim, BeetMat m)
{
    float4 sc = TransformWorldToShadowCoord(posWS);
    Light L = GetMainLight(sc, posWS, half4(1, 1, 1, 1));
    half nl = dot(n, L.direction);
    half sh = L.shadowAttenuation * CloudShade(posWS);
    float2 suv = GetNormalizedScreenSpaceUV(posCS);
    half aoD = 1, aoI = 1;
#if defined(_SCREEN_SPACE_OCCLUSION)
    AmbientOcclusionFactor sso = GetScreenSpaceAmbientOcclusion(suv);
    aoD = sso.directAmbientOcclusion; aoI = sso.indirectAmbientOcclusion;
#endif
    half spec = m.spec;
    // wrapped diffuse with a warm terminator: the toy look, never a hard black edge
    half k = smoothstep(-0.12h, 0.62h, nl) * sh * aoD;
    half term = saturate(1 - abs(nl * 2.2h - 0.15h)) * sh * 0.22h;
    // sky and ground light, plus sunlight bounced up off the ground into the undersides of things
    half down = saturate(0.55h - n.y * 0.6h);
    half3 amb = (SampleSH(n) + _BeetBounce.rgb * down * down) * aoI * lerp(1, m.cav, 0.8h);
    half3 Lc = L.color * (1 + _BeetAtmo.z * 0.6h);
    // crevices lose some of the direct light too, but less than the ambient: contact shadow, not dirt
    half dao = lerp(0.72h, 1.0h, ao) * lerp(1, m.cav, 0.45h);
    half3 c = alb * (amb * ao + Lc * (k * dao + term * half3(0.35h, 0.12h, 0.02h)));
    // light glowing through leaves, yellow-green as if lit from behind
    half back = saturate(dot(-V, L.direction)) * 0.7h + 0.3h;
    c += alb * Lc * trans * back * sh * saturate(0.35h - nl * 0.5h + 0.25h) * half3(1.15h, 1.1h, 0.45h);
    // leaves are two-sided and keep their front normal. Saturated: in half precision the dot can land a hair over 1,
    // and pow(1 - nv, ...) of a negative is NaN on Metal, which bloom smears into a white glare (lane M)
    half nv = saturate(abs(dot(n, V)));
    half3 h = normalize(L.direction + V);
    // lane W: geometric specular anti-aliasing. Where the normal swings within a pixel (corrugated tin, bevels and bolts
    // from a distance, bumpy ground), a tight highlight can only flicker as the camera moves: widen it to what the pixel
    // averages and keep its energy (after Kaplanyan and Tokuyoshi). Outside the branch: derivatives need every pixel.
#if defined(_BEETS_LOW)
    half nvar = 0; // (not on the cheap path: it stays as it was)
#else
    half3 dnx = ddx(n), dny = ddy(n);
    half nvar = min(dot(dnx, dnx) + dot(dny, dny), 0.6h);
#endif
    if (spec > 0.01h)
    {
        half e0 = 8.0h + spec * 90.0h * (0.5h + 0.5h * m.gloss);
        half e = e0 / (1 + e0 * nvar * 0.5h);
        half nh = saturate(dot(n, h));
        half s = pow(nh, e) * ((e + 8.0h) / (e0 + 8.0h));
        // brushed metal: the highlight is a streak across the brushing (Kajiya-Kay)
        half th = dot(m.tang, h);
        half sa = pow(saturate(sqrt(saturate(1 - th * th))), e * 0.5h) * 0.55h;
        s = lerp(s, sa, m.aniso) * (0.35h + 0.65h * m.gloss);
        c += Lc * s * spec * sh * saturate(nl * 4) * 1.3h * lerp(half3(1, 1, 1), alb * 2, 0.5h);
        half f = pow(1 - nv, 4);
        c += f * spec * amb * 0.8h * ao * m.gloss;
    }
    // cloth: a soft fuzz that catches the light at grazing angles
    if (m.sheen > 0.01h)
    {
        half g = pow(1 - nv, 2.5h);
        c += m.sheen * g * (Lc * saturate(nl + 0.35h) * sh * 0.35h + amb * 0.25h) * (alb * 0.6h + 0.25h) * ao;
    }
    // rim: sky light on the silhouette, brighter against the sun
    if (rim > 0.01h)
    {
        half r = pow(1 - nv, 3.5h) * saturate(n.y * 0.5h + 0.6h);
        half3 rc = _BeetSkyHor.rgb * 0.30h + Lc * saturate(-dot(V, L.direction) + 0.25h) * 0.45h * sh;
        c += r * rc * rim * ao * (1 - _BeetCave * 0.7h);
    }
#if defined(_ADDITIONAL_LIGHTS)
    InputData inputData = (InputData)0;
    inputData.positionWS = posWS;
    inputData.normalizedScreenSpaceUV = suv;
    uint lc = GetAdditionalLightsCount();
    LIGHT_LOOP_BEGIN(lc)
        Light a = GetAdditionalLight(lightIndex, posWS, half4(1, 1, 1, 1));
        // a soft knee instead of a hard cap: a warm pool that is brightest under the lamp and fades out round it
        half at = a.distanceAttenuation;
        at = at * rsqrt(1 + at * at * 9) * 1.7h;
        half anl = dot(n, a.direction);
        c += alb * a.color * at * (saturate(anl) * 0.75h + 0.25h) * ao;
        // and glints off anything glossy or wet
        if (spec > 0.01h)
            c += a.color * at * pow(saturate(dot(n, normalize(a.direction + V))), 8.0h + spec * 70.0h) * spec * m.gloss * saturate(anl * 3) * 1.6h;
    LIGHT_LOOP_END
#endif
    return c;
}
// Soft wrapped key light + sky/ground ambient + SSAO + rim + light through leaves + clustered point lights.
// trans: how much light glows through (leaves). rim: the toy-like edge light.
half3 BeetLight(float3 posWS, float4 posCS, half3 n, half3 alb, half ao, half trans, half spec, half3 V, half rim)
{
    return BeetLightM(posWS, posCS, n, alb, ao, trans, V, rim, BeetMatOf(spec));
}
// Micro-detail normals. The N_* maps hold a tangent normal in RG, cavity in B and gloss in A.
// A surface frame from screen derivatives (no tangents needed on the mesh); call it outside any branch.
void BeetFrame(float3 posWS, float2 uv, half3 n, out half3 T, out half3 B)
{
    float3 dp1 = ddx(posWS), dp2 = ddy(posWS);
    float2 du1 = ddx(uv), du2 = ddy(uv);
    float3 p2 = cross(dp2, n), p1 = cross(n, dp1);
    float3 t = p2 * du1.x + p1 * du2.x, b = p2 * du1.y + p1 * du2.y;
    float k = rsqrt(max(max(dot(t, t), dot(b, b)), 1e-20));
    T = t * k; B = b * k;
}
half3 BeetBump(half3 n, half3 T, half3 B, half2 t, half amt)
{
    return normalize(n + (T * t.x + B * t.y) * amt);
}
// The same on a triplanar projection (world-aligned, for rock and ground), whiteout-style.
half3 BeetBumpTri(half3 n, half3 w, half2 tx, half2 ty, half2 tz, half amt)
{
    return normalize(n + (half3(0, tx.y, tx.x) * w.x + half3(ty.x, 0, ty.y) * w.y + half3(tz.x, tz.y, 0) * w.z) * amt);
}
half3 Shine(half3 c, half3 n, half3 V, half3 alb, half spec, half metal, half ao)
{
    half3 r = reflect(-V, n);
    half3 e = EnvSky(r);
    half f = pow(1 - saturate(dot(n, V)), 4);
    half3 m = c * 0.55h + e * alb * (1.15h + f) * ao;
    half3 d = c + e * (spec * spec * 0.16h + f * spec * 0.5h) * ao;
    return lerp(d, m, metal);
}
float3 _LightDirection;
float4 ShadowPos(float3 posWS, float3 n)
{
    return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(posWS, n, _LightDirection)));
}

// ---- vegetation (appended by the plants pass) ----------------------------------------------------------------------
// WindAt and GustAt from one gust sample, for the bulk plants that ask for both on every vertex. Keep in step with WindAt.
// At any time t, so the motion-vector passes can ask where a plant was last frame (lane N).
float WindGustT(float3 p, float t, out float gust)
{
    float2 u = p.xz * 0.011 - _BeetWind.xy * t * 0.075; // GustAt at time t
    gust = saturate((SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, u, 0).r - 0.38) * 2.6) * (0.55 + _BeetWind.w);
    float g = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, p.xz * 0.018 - t * 0.035, 0).r;
    float s = (g - 0.35) * 1.1 + sin(t * 2.1 + p.x * 0.9 + p.z * 0.7) * 0.18;
    return (s + gust * 1.25) * max(_BeetWind.z, 0.2);
}
float WindGust(float3 p, out float gust) { return WindGustT(p, _Time.y, gust); }
// Meadow patches: lush deep-green hollows, sunny rises, drier golden drifts and cool blue-green swales. rgb multiplies a
// grass colour, a = 0..1 how long the grass grows there. The grass blades use it per clump; the ground under them can
// multiply its grass colour by lerp(1, rgb, 0.6) so the blades fade out into ground of their own colour.
half4 MeadowA(half4 a, out half sun)
{
    sun = saturate(a.r * 1.05h - 0.02h); // the broad blend the Terrain shader's grass uses
    half3 c = lerp(half3(0.62h, 0.82h, 0.62h), half3(1.04h, 1.02h, 0.86h), sun);
    half dry = smoothstep(0.58h, 0.74h, a.a + (a.g - 0.5h) * 0.3h);
    c = lerp(c, half3(1.14h, 0.96h, 0.6h), dry * 0.75h);
    half cool = smoothstep(0.6h, 0.78h, a.b) * (1 - dry);
    c = lerp(c, half3(0.7h, 0.88h, 0.86h), cool * 0.6h);
    return half4(c, saturate(a.g * 1.7h - 0.35h + dry * 0.2h));
}
half4 Meadow(float2 xz, out half sun)
{
    return MeadowA(SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, xz * 0.011, 0), sun);
}
half4 Meadow(float2 xz) { half sun; return Meadow(xz, sun); }
half4 MeadowA(half4 a) { half sun; return MeadowA(a, sun); }
// What a beet canopy averages to from far off (lane S): the far beets (Plants.shader) pre-filter towards it and the Terrain
// paints it past the beets' drawing range, so near and far fields match. Patchy at a field's scale, as real crops grow.
// (BeetCanopyA: with the broad noise, xz * 0.011 .r, already sampled)
half3 BeetCanopyA(float2 xz, half a)
{
    half b = SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, xz * 0.047 + 0.21, 0).g;
    // (lane W: lighter and warmer than lane S's, so a field reads as a sunny crop from the air, not a dark oval; the rows and
    // the red of the stems in the troughs come from the callers)
    return half3(0.175h, 0.33h, 0.058h) * lerp(0.80h, 1.2h, a) * lerp(half3(1.12h, 1.02h, 0.70h), half3(0.94h, 1.0h, 1.06h), b);
}
half3 BeetCanopy(float2 xz) { return BeetCanopyA(xz, SAMPLE_TEXTURE2D_LOD(_BeetNoise, sampler_BeetNoise, xz * 0.011, 0).r); }
// lane AA tuning knobs for the test builds (harness "gfloat"): 0 is the shipped look, -1 switches a part off for A/B
float _AAf0, _AAf1, _AAf2, _AAf3, _AAf4;
// Lane AA: farmland from the air. Each field is a crop of its own (lush blue-green, young yellow-green, dark and ripe, or a
// bronze red-leaf strain); it was drilled in lands, bands 20-34 m wide along its rows sown on different days, so one land
// is a shade ahead of the next and a late one is still thin; the drill's 6 m passes lie a little lighter and darker in
// turn; and it grows in patches: lusher in the wet hollows, thin and yellowing on the dry knolls with the soil showing.
// Multiplies the canopy colour; thin (0..1) is how much bare soil shows through. Fixed to the ground, so it holds still.
// s3: the field's splat3 texel (a: its tone), across: metres across the rows, nb: the broad noise (xz * 0.011),
// mpx: metres per pixel there. soft: the Terrain blends a land's edge over a pixel; a beet is in one land or the next.
half3 FieldLook(half4 s3, float across, half4 nb, float mpx, bool soft, out half thin)
{
    half k = saturate(1 + _AAf0);
    half h2 = frac(s3.a * 13.13h + 0.37h), h3 = frac(s3.a * 3.77h + 0.11h);
    // lush blue-green, fresh bright green, deep ripe green, yellowing, bronze red-leaf
    half3 m = h2 < 0.26h ? half3(0.78h, 1.0h, 1.08h) : h2 < 0.52h ? half3(1.10h, 1.26h, 0.80h) : h2 < 0.72h ? half3(0.72h, 0.80h, 0.78h)
            : h2 < 0.87h ? half3(1.14h, 1.16h, 0.72h) : half3(1.14h, 0.88h, 0.86h);
    // the lands: each its own shade, and now and then a late one, still thin
    float lw = lerp(20.0, 34.0, h3), lq = across / lw + s3.a * 7.0;
    float li = floor(lq), lt = frac(lq), aa = mpx / lw;
    half la = frac(sin(li * 12.9898 + s3.a * 78.233) * 43758.5453);
    if (soft) la = lerp(la, frac(sin((li + 1) * 12.9898 + s3.a * 78.233) * 43758.5453), saturate((lt - 1 + aa) / max(aa, 1e-4)));
    m *= lerp(0.78h, 1.20h, la) * lerp(half3(1, 1, 1), half3(1.08h, 1.06h, 0.84h), saturate(la * 3 - 2));
    thin = saturate(la * 5 - 4) * 0.55h;
    // the drill passes, lighter and darker in turn, while they are wide enough to hold still
    m *= 1 + 0.10h * saturate(2 - mpx * (1.0 / 0.75)) * sin(across * (3.14159265 / 6.0) + s3.a * 11.0);
    // growth patches
    half dry = smoothstep(0.60h, 0.80h, nb.b), wet = smoothstep(0.42h, 0.22h, nb.a) * (1 - dry);
    m = lerp(m, m * half3(1.14h, 1.06h, 0.72h), dry * 0.6h) * lerp(half3(1, 1, 1), half3(0.74h, 0.80h, 0.86h), wet);
    thin = max(thin, dry * 0.5h) * k;
    return lerp(half3(1, 1, 1), m, k);
}
// lane AD tuning knobs for the test builds (harness "gfloat"): 0 is the shipped look.
// _ADf0 Underroot dome light, _ADf1 root width (-1 off), _ADf2 cave ambient and haze (Env), _ADf3 cave exposure (Env),
// _ADf4 the crop's close-up lime and pink (Plants, -1 off)
float _ADf0, _ADf1, _ADf2, _ADf3, _ADf4;
static const float2 CaveC = float2(-320, -320); // meta.json "cave"
float RootH(float i, float k) { return frac(sin(i * 12.9898 + k * 78.233) * 43758.5453); }
// a root's sideways wander (metres) along its length u: irregular, mostly slow bends with small kinks, not a sine-wave worm
float RootWander(float u, float h, float R) { return R * (0.040 * sin(u * 4.3 + h * 40.0) + 0.013 * sin(u * 11.7 + h * 90.0) + 0.006 * sin(u * 29.3 + h * 13.0) + 0.0035 * sin(u * 71.0 + h * 57.0)); }
// one root, branch or twig: coverage of this pixel (antialiased by px, metres per pixel), keeping the strongest
void RootTake(float lat, float w, float px, float hh, float u, float R, inout half cov, inout half body, inout half thick, inout half halo, inout half ph, float W1, half a = 1)
{
    float d = abs(lat);
    half c = saturate((w + px * 0.5 - d) / px) * saturate(w * 2 / px) * a;
    half x = saturate(d / max(w, 1e-4));
    half tk = sqrt(saturate(w / W1));
    halo = max(halo, exp(-d / (w * 2.0 + 0.2)) * tk * step(1e-3, w));
    if (c > cov) { cov = c; body = 1 - x * x; thick = tk; ph = u * R * 0.33 + hh * 6.28; }
}
// Lane AD: the Underroot is the roots of the farm above, full of the Big Zap's electricity. Lane AA's veins were iso-lines
// of noise: closed, even-width, kinked lines that read as cracked glass or lightning. These are roots: each thick root comes
// out of the rock, bends its way along, forks four times into branches that leave at an angle and curve on beside it, each
// with a twig of its own, and every part tapers to a point. Dark bark with a thread of glowing sap down the middle.
// Polar about the cave's centre: u = distance out / R (flip 1: in from the wall, for the floor), the roots run along u.
// w world position, R metres, seed, W1 the thick roots' half-width (m), px metres per pixel.
// cover (0..1): a root here; body: its round profile (1 at the middle); returns the sap's glow plus a faint halo on the rock.
half3 CaveRoots(float3 w, float R, float flip, float seed, float W1, float px, out half cover, out half body)
{
    cover = 0; body = 0;
    half3 glow = 0;
    W1 *= 1 + _ADf1;
    if (W1 <= 0.001) return glow;
    float2 q = w.xz - CaveC;
    float rho = max(length(q), 1e-3), phi = atan2(q.y, q.x);
    float u = lerp(rho / R, 1 - rho / R, flip);
    const float N = 16;
    float s0 = floor(phi * (N / 6.2831853));
    half thick = 0, halo = 0, ph = 0;
    [unroll] for (int k = -1; k <= 1; k++)
    {
        float si = s0 + k, id = fmod(si + N * 4, N);
        float h1 = RootH(id, seed), h2 = RootH(id, seed + 1.7), h3 = RootH(id, seed + 3.1), h4 = RootH(id, seed + 4.9);
        float u0 = 0.02 + 0.30 * h1, u1 = min(u0 + 0.55 + 0.45 * h2, lerp(1.1, 0.8, flip)), L = u1 - u0;
        float t = (u - u0) / L;
        float lat = (phi - (si + 0.5 + 0.7 * (h3 - 0.5)) * (6.2831853 / N)) * rho - RootWander(u, h4, R);
        // it comes out of the rock (fading in, not a cut end) and tapers to its tip
        float wm = W1 * pow(saturate(1 - t), 0.75) * step(0, t);
        RootTake(lat, wm, px, h4, u, R, cover, body, thick, halo, ph, W1, smoothstep(0.0, 0.09, t));
        float side0 = h3 > 0.5 ? 1 : -1;
        // (the branches and twigs only where this root's family can reach: most of the rock is skipped cheaply)
        UNITY_BRANCH if (t > -0.05 && t < 1.25 && abs(lat) < R * L * 0.3 + W1 * 2 + px)
        [unroll] for (int b = 0; b < 4; b++)
        {
            float hb = RootH(id * 4 + b, seed + 7.7), hc = RootH(id * 4 + b, seed + 11.3);
            float tf = 0.10 + 0.19 * b + 0.08 * hb;               // where it forks off
            float uf = u0 + tf * L, len = L * (0.20 + 0.26 * hc) * (1 - tf * 0.5);  // and how far it runs
            float tb = (u - uf) / len;
            float side = (b & 1) ? -side0 : side0;
            // leaves the parent at 35-55 degrees and curves round to run on beside it
            float tq = saturate(tb);
            float off = side * R * len * (0.35 + 0.2 * hb) * (1 - (1 - tq) * (1 - tq)) + RootWander(u, hb, R) * 0.3 * tq;
            float wf = W1 * pow(saturate(1 - tf), 0.75);
            float wb = wf * 0.62 * pow(saturate(1 - tb), 0.85) * step(0, tb);
            float latb = lat - off;
            RootTake(latb, wb, px, hb, u, R, cover, body, thick, halo, ph, W1);
        #if !defined(_BEETS_LOW)
            // a twig off the branch, to the other side
            float tt = (tb - 0.3 - 0.3 * hc) / 0.5;
            float tq2 = saturate(tt);
            float off2 = -side * R * len * 0.5 * 0.4 * (1 - (1 - tq2) * (1 - tq2));
            float wt = wf * 0.62 * 0.6 * pow(saturate(0.7 - 0.3 * hc), 0.85) * pow(saturate(1 - tt), 0.85) * step(0, tt);
            RootTake(latb - off2, wt, px, hc, u, R, cover, body, thick, halo, ph, W1);
        #endif
        }
    }
    // a thread of sap down the middle, brighter in the thick roots, dimming to the tips; the charge runs out along them in
    // slow waves, magenta with warm amber pulses
    // (a thread: the middle third of the root; wider read as a cream tube)
    half pulse = 0.5h + 0.5h * sin(ph - _Time.y * 2.2);
    half core = smoothstep(0.88h, 0.985h, body) * cover * saturate(thick * 1.6h);
    half3 sap = lerp(half3(1.0h, 0.26h, 0.64h), half3(1.0h, 0.50h, 0.34h), pulse * pulse);
    glow = sap * core * (0.3h + 0.7h * pulse) * 1.05h + half3(0.85h, 0.30h, 0.65h) * halo * (1 - cover) * 0.10h;
    return glow;
}
#endif
