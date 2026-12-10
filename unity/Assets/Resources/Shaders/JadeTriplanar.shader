// Walls, roofs, paving, wood: one texture laid over the surface from three
// sides in world space (the buildings have no texture coordinates of their
// own), multiplied by a tint.
Shader "Jade/Triplanar"
{
    Properties
    {
        _MainTex ("Albedo", 2D) = "white" {}
        [HDR] _Color ("Tint", Color) = (1, 1, 1, 1)
        _Tile ("Repeats per metre", Float) = 0.33
        _Glossiness ("Smoothness", Range(0, 1)) = 0.12
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 200
        Cull [_Cull]
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows
        #pragma target 3.0
        sampler2D _MainTex;
        fixed4 _Color;
        float _Tile;
        half _Glossiness;
        struct Input
        {
            float3 worldPos;
            float3 worldNormal;
        };
        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float3 b = pow(abs(IN.worldNormal), 4.0);
            b /= (b.x + b.y + b.z + 1e-5);
            float3 p = IN.worldPos * _Tile;
            fixed3 c = tex2D(_MainTex, p.zy).rgb * b.x + tex2D(_MainTex, p.xz).rgb * b.y + tex2D(_MainTex, p.xy).rgb * b.z;
            o.Albedo = c * _Color.rgb;
            o.Metallic = 0.0;
            o.Smoothness = _Glossiness;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
