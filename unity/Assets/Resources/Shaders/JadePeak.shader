// The rock towers, cliffs and crags (Peaks.cs; models from tools/pc/build_peaks.py):
// the terrain's own rock photograph laid on from three sides in world space
// (the models have no texture coordinates), at 7 m and 23 m so no tile shows,
// broken up by a 160 m sample of itself. On limestone the sides are turned a
// quarter, so the photograph's beds run down the walls as rain streaks.
// Tinted by the vertex colour:
//   rgb  multiplied in at twice its value (0.5 keeps the photograph)
//   a    0 = the warm rock as photographed, 0.5 = made grey (limestone),
//        1 = no rock at all, the colour itself (the pines and shrubs)
// The same rule as the Godot client's pc/shaders/peak.gdshader.
Shader "Jade/Peak"
{
    Properties
    {
        _MainTex ("Rock albedo", 2D) = "white" {}
        _Bright ("Brightness", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:vert nolightmap nometa exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        sampler2D _MainTex;
        half _Bright;

        struct Input
        {
            float3 worldPos;
            float3 wn;
            float4 vc;
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.wn = UnityObjectToWorldNormal(v.normal);
            o.vc = v.color;
        }

        float3 Tri (float3 p, float3 w, float sc, float2 off, bool turn)
        {
            float2 ux = (turn ? p.yz : p.zy) * sc + off;
            float2 uz = (turn ? p.yx : p.xy) * sc + off;
            return tex2D(_MainTex, ux).rgb * w.x + tex2D(_MainTex, p.xz * sc + off).rgb * w.y + tex2D(_MainTex, uz).rgb * w.z;
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float3 n = normalize(IN.wn);
            float3 w = pow(abs(n), 4.0);
            w /= (w.x + w.y + w.z);
            float k = saturate(IN.vc.a * 2.0);
            bool turn = k > 0.5;
            float3 p = IN.worldPos;
            float3 a = lerp(Tri(p, w, 1.0 / 7.0, float2(0, 0), turn), Tri(p, w, 1.0 / 23.0, float2(0.31, 0.22), false), 0.4);
            float macro = 0.55 + 1.3 * dot(Tri(p, w, 1.0 / 160.0, float2(0.17, 0.12), turn), float3(0.3, 0.59, 0.11));
            float grey = dot(a, float3(0.3, 0.59, 0.11));
            float leaf = step(0.75, IN.vc.a);
            float3 rock = lerp(a, grey.xxx * 1.08, k) * IN.vc.rgb * 2.0 * macro;
            o.Albedo = lerp(rock, IN.vc.rgb, leaf) * _Bright;
            o.Metallic = 0.0;
            o.Smoothness = lerp(0.1, 0.2, leaf);
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
