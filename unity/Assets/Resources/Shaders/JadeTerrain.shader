// The ground: eight texture sets (colour, normal, occlusion/roughness) held in
// three texture arrays and blended by per-vertex weights (COLOR holds layers
// 0-3, TEXCOORD1 layers 4-7).  Where two layers meet, the one that stands
// higher in its own picture wins, so grass ends among the stones instead of
// fading across them.  Steep ground turns to rock, laid on from the sides.
// Far away a larger copy of the maps takes over and two octaves of noise
// shift the colour, so the repeat never shows.
Shader "Jade/Terrain"
{
    Properties
    {
        _Alb ("Colour layers", 2DArray) = "" {}
        _Nor ("Normal layers", 2DArray) = "" {}
        _Arm ("Occlusion / roughness layers", 2DArray) = "" {}
        _Noise ("Noise", 2D) = "gray" {}
        _Tile ("Repeats per metre", Float) = 0.22
        _Rock ("Rock layer", Float) = 3
        _Bump ("Normal strength", Float) = 1.0
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 300
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:vert
        #pragma target 4.0
        #pragma require 2darray
        UNITY_DECLARE_TEX2DARRAY(_Alb);
        UNITY_DECLARE_TEX2DARRAY(_Nor);
        UNITY_DECLARE_TEX2DARRAY(_Arm);
        sampler2D _Noise;
        float _Tile, _Rock, _Bump;
        float4 _Tint[8];
        // the surface analyser's older parser knows no SampleGrad: it gets a plain lookup (see HLSLSupport.cginc)
        #if defined(SHADER_TARGET_SURFACE_ANALYSIS_MOJOSHADER)
        #define ARR_GRAD(tex, coord, dx, dy) tex2DArray(tex, coord)
        #else
        #define ARR_GRAD(tex, coord, dx, dy) tex.SampleGrad(sampler##tex, coord, dx, dy)
        #endif

        struct Input
        {
            float3 worldPos;
            float3 worldNormal;
            float4 wa;
            float4 wb;
            INTERNAL_DATA
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.wa = v.color;
            o.wb = v.texcoord1;
        }

        float3 Bump (float4 packed)
        {
            float3 n = UnpackNormal(packed);
            n.xy *= _Bump;
            return n;
        }

        // how warm the bare rock is (Terrain.rock_warmth, in Godot's x = -Unity x):
        // sandstone and loess in the west, ochre round the ravine, east and south,
        // cool blue-grey limestone in the northern range
        float Warmth (float3 P)
        {
            float gx = -P.x, gz = P.z;
            float w = max(smoothstep(-340.0, -460.0, gx), 0.62 * smoothstep(420.0, 620.0, gx));
            w = max(w, 0.45 * smoothstep(150.0, 450.0, gz));
            return w * (1.0 - 0.8 * smoothstep(-260.0, -420.0, gz) * (1.0 - smoothstep(-460.0, -560.0, gx)));
        }

        float3 RockTone (float3 c, float warm)
        {
            float3 grey = dot(c, float3(0.3, 0.59, 0.11)) * float3(0.88, 0.97, 1.1);
            return lerp(grey, c * float3(1.08, 0.95, 0.82), 0.25 + 0.75 * warm);
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float3 N = normalize(WorldNormalVector(IN, float3(0, 0, 1)));
            float3 P = IN.worldPos;
            float dist = distance(P, _WorldSpaceCameraPos);
            float far = saturate((dist - 25.0) / 90.0);

            float2 uv = P.xz * _Tile;
            float2 dx = ddx(uv), dy = ddy(uv);
            float2 uvF = uv * 0.19;
            float2 dxF = dx * 0.19, dyF = dy * 0.19;

            float w[8] = { IN.wa.x, IN.wa.y, IN.wa.z, IN.wa.w, IN.wb.x, IN.wb.y, IN.wb.z, IN.wb.w };
            float3 alb = 0, arm = 0, nt = 0, mean = 0;
            float total = 0, plain = 0;
            UNITY_LOOP
            for (int i = 0; i < 8; i++)
            {
                UNITY_BRANCH
                if (w[i] > 0.004)
                {
                    float3 a = ARR_GRAD(_Alb, float3(uv, i), dx, dy).rgb;
                    float3 aF = ARR_GRAD(_Alb, float3(uvF, i), dxF, dyF).rgb;
                    float3 m = UNITY_SAMPLE_TEX2DARRAY_LOD(_Alb, float3(0.5, 0.5, i), 12).rgb;
                    // near: the map itself; far: the larger copy, kept at the map's own average
                    float3 c = lerp(a, lerp(a, aF, 0.75), far) * _Tint[i].rgb;
                    if (abs(i - _Rock) < 0.5) c = RockTone(c, Warmth(P));
                    float h = dot(a, float3(0.3, 0.5, 0.2));
                    float ww = w[i] * (0.3 + 1.6 * h);
                    ww = ww * ww;
                    ww = ww * ww;
                    alb += c * ww;
                    mean += m * _Tint[i].rgb * w[i];
                    plain += w[i];
                    arm += ARR_GRAD(_Arm, float3(uv, i), dx, dy).rgb * ww;
                    nt += Bump(ARR_GRAD(_Nor, float3(uv, i), dx, dy)) * ww;
                    total += ww;
                }
            }
            total = max(total, 1e-5);
            alb /= total;
            arm /= total;
            nt /= total;
            mean /= max(plain, 1e-5);
            nt.xy *= lerp(1.0, 0.45, far);

            // the flat map's bumps onto the ground's own normal
            float3 ty = float3(nt.xy + N.xz, abs(nt.z) * N.y);
            float3 wn = normalize(ty.xzy);

            // noise: two sizes, one for light and dark patches, one for dry and green
            float n1 = tex2D(_Noise, P.xz / 97.0).r;
            float n2 = tex2D(_Noise, P.xz / 431.0 + 0.37).g;
            float n3 = tex2D(_Noise, P.xz / 13.0).b;

            // steep ground is rock: from the two sides, coloured after the land it stands in
            float steep = smoothstep(0.80, 0.62, N.y + (n3 - 0.5) * 0.10);
            // (what needs the picture's slopes is worked out before the branch: none may be taken inside one)
            float2 ux = P.zy * _Tile * 0.6, uz = P.xy * _Tile * 0.6;
            float2 dxx = ddx(ux), dyx = ddy(ux), dxz = ddx(uz), dyz = ddy(uz);
            // strata: bands along the height, their spacing and colour wandering over the land
            float bscale = lerp(11.0, 29.0, tex2D(_Noise, P.xz / 777.0).r);
            float band = tex2D(_Noise, float2(P.y / bscale, (P.x + P.z) / 310.0)).g;
            float btint = tex2D(_Noise, float2(P.y / 61.0, (P.x - P.z) / 530.0)).b;
            UNITY_BRANCH
            if (steep > 0.001)
            {
                float bx = abs(N.x), bz = abs(N.z);
                bx *= bx; bz *= bz;
                float bs = max(bx + bz, 1e-4);
                bx /= bs; bz /= bs;
                float3 ra = ARR_GRAD(_Alb, float3(ux, _Rock), dxx, dyx).rgb * bx
                          + ARR_GRAD(_Alb, float3(uz, _Rock), dxz, dyz).rgb * bz;
                float3 rr = ARR_GRAD(_Arm, float3(ux, _Rock), dxx, dyx).rgb * bx
                          + ARR_GRAD(_Arm, float3(uz, _Rock), dxz, dyz).rgb * bz;
                float3 tx = Bump(ARR_GRAD(_Nor, float3(ux, _Rock), dxx, dyx));
                float3 tz = Bump(ARR_GRAD(_Nor, float3(uz, _Rock), dxz, dyz));
                tx = float3(tx.xy + N.zy, abs(tx.z) * N.x);
                tz = float3(tz.xy + N.xy, abs(tz.z) * N.z);
                float3 rn = normalize(tx.zyx * bx + tz.xyz * bz);
                float3 rm = UNITY_SAMPLE_TEX2DARRAY_LOD(_Alb, float3(0.5, 0.5, _Rock), 12).rgb;
                // a larger copy of the rock far away, as on the flat
                float2 uxF = ux * 0.23, uzF = uz * 0.23;
                float3 raF = ARR_GRAD(_Alb, float3(uxF, _Rock), dxx * 0.23, dyx * 0.23).rgb * bx
                           + ARR_GRAD(_Alb, float3(uzF, _Rock), dxz * 0.23, dyz * 0.23).rgb * bz;
                ra = lerp(ra, lerp(ra, raF, 0.7), far);
                ra *= lerp(float3(1, 1, 1), mean / max(rm, 0.04), 0.55);
                // the region's stone: warm sandstone or cool limestone
                float warm = Warmth(P);
                ra = RockTone(ra, warm);
                // strata: bands along the height, strongest in the sandstone
                ra *= lerp(lerp(0.84, 0.66, warm), lerp(1.06, 1.14, warm), band);
                ra *= lerp(float3(1.0, 1.0, 1.0), lerp(float3(0.86, 0.9, 1.0), float3(1.12, 0.92, 0.78), btint), 0.35 + 0.4 * warm);
                // moss on the shelves of the cliffs
                ra = lerp(ra, float3(0.16, 0.22, 0.10), smoothstep(0.66, 0.79, N.y) * 0.5 * (1.0 - warm * 0.6));
                alb = lerp(alb, ra, steep);
                arm = lerp(arm, rr, steep);
                wn = normalize(lerp(wn, rn, steep));
            }

            alb *= lerp(0.80, 1.16, n1);
            alb = lerp(alb, alb * float3(1.10, 1.02, 0.84), (n2 - 0.5) * 0.9 * (1.0 - steep));

            // the world normal back into the mesh's own frame
            float3 t0 = WorldNormalVector(IN, float3(1, 0, 0));
            float3 t1 = WorldNormalVector(IN, float3(0, 1, 0));
            float3 t2 = WorldNormalVector(IN, float3(0, 0, 1));
            o.Normal = normalize(float3(dot(wn, t0), dot(wn, t1), dot(wn, t2)));
            o.Albedo = alb;
            o.Metallic = 0.0;
            o.Smoothness = saturate(1.0 - max(arm.g, 0.88));   // dry dirt and stone: never glossy (Godot: roughness >= 0.88)
            o.Occlusion = lerp(1.0, arm.r, 0.85);
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
