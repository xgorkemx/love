// The rebuilt Constantinople (tools/unity/city): the models carry texture
// coordinates in metres, tangents, and a second set for the occlusion baked
// in Blender.  Albedo, normal and AO/roughness/metal maps tile over the
// walls; the baked occlusion grounds every building and darkens its recesses.
Shader "Jade/Building"
{
    Properties
    {
        _MainTex ("Albedo", 2D) = "white" {}
        [NoScaleOffset] _BumpTex ("Normal (linear RGB, OpenGL)", 2D) = "bump" {}
        [NoScaleOffset] _ArmTex ("Occlusion, roughness, metal", 2D) = "white" {}
        [NoScaleOffset] _AoTex ("Baked occlusion (second UV set)", 2D) = "white" {}
        [HDR] _Color ("Tint", Color) = (1, 1, 1, 1)
        _Rough ("Roughness", Range(0, 1)) = 1
        _Metal ("Metallic", Range(0, 1)) = 0
        _Bump ("Normal strength", Range(0, 2)) = 1
        _Glow ("Emission", Float) = 0
        _Vary ("Large-scale variation", Range(0, 1)) = 0
        _Grime ("Grime in the recesses", Range(0, 1)) = 0.6
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 300
        Cull [_Cull]
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows addshadow
        #pragma target 3.0
        sampler2D _MainTex, _BumpTex, _ArmTex, _AoTex;
        fixed4 _Color;
        half _Rough, _Metal, _Bump, _Glow, _Vary, _Grime;
        struct Input
        {
            float2 uv_MainTex;
            float2 uv2_AoTex;
        };
        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float2 uv = IN.uv_MainTex;
            fixed3 c = tex2D(_MainTex, uv).rgb;
            // the same map laid far larger breaks up the repeat on long walls
            fixed big = tex2D(_MainTex, uv * 0.131 + 0.37).g;
            c *= 1.0 + _Vary * (big - 0.45) * 0.9;
            c *= _Color.rgb;
            fixed3 arm = tex2D(_ArmTex, uv).rgb;
            fixed ao = tex2D(_AoTex, IN.uv2_AoTex).r;
            // dirt gathers where the walls meet the ground, under eaves, in corners
            fixed clean = smoothstep(0.08, 0.88, ao);
            c *= lerp(lerp(fixed3(1, 1, 1), fixed3(0.50, 0.45, 0.40), _Grime), fixed3(1, 1, 1), clean);
            o.Albedo = c;
            fixed3 n = tex2D(_BumpTex, uv).rgb * 2.0 - 1.0;
            n.xy *= _Bump;
            o.Normal = normalize(n);
            o.Metallic = _Metal;
            o.Smoothness = 1.0 - saturate(arm.g * _Rough);
            o.Occlusion = ao * arm.r;
            o.Emission = c * _Glow;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
