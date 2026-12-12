// The plain ground (Low textures, or a card without texture arrays): colour maps only.
// The ground: eight texture layers blended by per-vertex weights (COLOR holds
// layers 0-3, TEXCOORD1 layers 4-7), textures laid over the world's x / z.
Shader "Jade/TerrainLite"
{
    Properties
    {
        _T0 ("Layer 0", 2D) = "white" {}
        _T1 ("Layer 1", 2D) = "white" {}
        _T2 ("Layer 2", 2D) = "white" {}
        _T3 ("Layer 3", 2D) = "white" {}
        _T4 ("Layer 4", 2D) = "white" {}
        _T5 ("Layer 5", 2D) = "white" {}
        _T6 ("Layer 6", 2D) = "white" {}
        _T7 ("Layer 7", 2D) = "white" {}
        _Tile ("Repeats per metre", Float) = 0.25
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Lambert fullforwardshadows vertex:vert
        #pragma target 3.5
        sampler2D _T0, _T1, _T2, _T3, _T4, _T5, _T6, _T7;
        float _Tile;
        struct Input
        {
            float3 worldPos;
            float3 worldNormal;
            float4 wa;
            float4 wb;
        };
        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.wa = v.color;
            o.wb = v.texcoord1;
        }
        void surf (Input IN, inout SurfaceOutput o)
        {
            float2 uv = IN.worldPos.xz * _Tile;
            fixed3 c = tex2D(_T0, uv).rgb * IN.wa.x + tex2D(_T1, uv).rgb * IN.wa.y
                     + tex2D(_T2, uv).rgb * IN.wa.z + tex2D(_T3, uv).rgb * IN.wa.w
                     + tex2D(_T4, uv).rgb * IN.wb.x + tex2D(_T5, uv).rgb * IN.wb.y
                     + tex2D(_T6, uv).rgb * IN.wb.z + tex2D(_T7, uv).rgb * IN.wb.w;
            // cliffs: a map laid flat from above smears into stripes, so steep
            // ground takes its colour from the side it faces instead
            float steep = saturate((0.78 - IN.worldNormal.y) / 0.22);
            if (steep > 0.0)
            {
                float2 su = (abs(IN.worldNormal.x) > abs(IN.worldNormal.z) ? IN.worldPos.zy : IN.worldPos.xy) * _Tile;
                fixed3 side = tex2D(_T0, su).rgb * IN.wa.x + tex2D(_T1, su).rgb * IN.wa.y
                            + tex2D(_T2, su).rgb * IN.wa.z + tex2D(_T3, su).rgb * IN.wa.w
                            + tex2D(_T4, su).rgb * IN.wb.x + tex2D(_T5, su).rgb * IN.wb.y
                            + tex2D(_T6, su).rgb * IN.wb.z + tex2D(_T7, su).rgb * IN.wb.w;
                c = lerp(c, side, steep);
            }
            // a second, larger sample breaks up the tiling far away
            fixed3 wide = tex2D(_T0, uv * 0.13).rgb * IN.wa.x + tex2D(_T1, uv * 0.13).rgb * IN.wa.y;
            float wsum = IN.wa.x + IN.wa.y;
            c = lerp(c, c * (0.6 + wide * 1.1), 0.35 * wsum);
            o.Albedo = c;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
