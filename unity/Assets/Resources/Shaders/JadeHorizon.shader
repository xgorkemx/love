// The distant ranges round the land (TerrainBuilder.BuildHorizon, baked from
// Godot's Horizon): three rows of mountains, each paler and bluer than the one
// in front, mist at the foot of every row. They stand far past the camera's
// far plane, so every vertex is given a depth just short of it. They are drawn
// after the sky and the ground (queue 2501-2503, far row first, each row's
// triangles outer to inner): the depth test leaves them only where nothing
// but sky stands, and the sky cannot be drawn over them. The scene fog would turn them to one
// flat colour: the haze here is their own, towards the fog's colour.
Shader "Jade/Horizon"
{
    Properties
    {
        _HazeNear ("Haze at 500 m", Float) = 0.22
        _HazeFar ("Haze at 3.2 km", Float) = 0.66
    }
    SubShader
    {
        Tags { "Queue" = "Geometry+501" "RenderType" = "Opaque" "IgnoreProjector" = "True" }
        Cull Off
        // no depth of their own: all lie at one depth, so the order they are
        // drawn in (far row first, outer triangles first) decides what covers
        // what, and the test against the ground keeps them behind it
        ZWrite Off
        ZTest LEqual
        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "Lighting.cginc"
            float _HazeNear, _HazeFar;
            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 color : COLOR;
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 col : COLOR;
                float3 nrm : TEXCOORD0;
                float3 wp : TEXCOORD1;
            };
            v2f vert (appdata v)
            {
                v2f o;
                o.wp = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.wp);
                // just in front of the far plane (the same place on screen)
                #if defined(UNITY_REVERSED_Z)
                o.pos.z = o.pos.w * 1e-6;
                #else
                o.pos.z = o.pos.w * 0.999999;
                #endif
                o.col = v.color;
                o.nrm = UnityObjectToWorldNormal(v.normal);
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                float3 albedo = GammaToLinearSpace(i.col.rgb);
                float3 n = normalize(i.nrm);
                if (n.y < 0) n = -n;
                // snow on the tallest summits only, where the slope can hold it (Horizon.SNOW_H)
                float row0 = i.col.a;
                float snowH = row0 < 0.25 ? 430.0 : (row0 < 0.75 ? 470.0 : 560.0);
                float snow = smoothstep(snowH, snowH + 25.0, i.wp.y) * smoothstep(0.35, 0.7, n.y);
                albedo = lerp(albedo, float3(0.64, 0.69, 0.76), snow * 0.9);
                float lit = saturate(dot(n, _WorldSpaceLightPos0.xyz));
                float3 c = albedo * (_LightColor0.rgb * lit * 0.8 + ShadeSH9(float4(n, 1)) * 1.1);
                float row = i.col.a;
                float dist = length(i.wp.xz - _WorldSpaceCameraPos.xz);
                float haze = lerp(_HazeNear, _HazeFar, smoothstep(500.0, 3200.0, dist)) + row * 0.12;
                haze += (1.0 - smoothstep(10.0, 150.0 + row * 120.0, i.wp.y)) * 0.35;
                float3 air = lerp(unity_FogColor.rgb, float3(0.6, 0.7, 0.84), 0.3);
                c = lerp(c, air, saturate(min(haze, 0.92)));
                return fixed4(c, 1);
            }
            ENDCG
        }
    }
}
