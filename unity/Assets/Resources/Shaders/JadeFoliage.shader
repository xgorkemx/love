// Leaves, fronds and petals scanned from nature (tools/unity/nature): cards
// cut to the leaf's shape by the colour map's alpha, seen from both sides.
// They sway with the tree (the rule of Jade/Scan) and flutter on top of it,
// and the sun shines through them when it stands behind.
Shader "Jade/Foliage"
{
    Properties
    {
        _MainTex ("Albedo, shape in alpha", 2D) = "white" {}
        [NoScaleOffset] _BumpTex ("Normal (linear RGB, OpenGL)", 2D) = "bump" {}
        [NoScaleOffset] _ArmTex ("Occlusion, roughness, metal", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Cutoff ("Shape cut", Range(0, 1)) = 0.4
        _Bump ("Normal strength", Range(0, 2)) = 1
        _Flip ("Turn the normal on the far side (0 for a rounded crown)", Range(0, 1)) = 1
        _Back ("Light through the leaf", Range(0, 2)) = 0.6
        _Sway ("Sway: metres at the top, flutter, height, speed", Vector) = (0, 0, 1, 1)
    }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" }
        LOD 300
        Cull Off
        CGPROGRAM
        #pragma surface surf Leaf fullforwardshadows addshadow alphatest:_Cutoff vertex:vert dithercrossfade nolightmap nometa exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #include "UnityPBSLighting.cginc"
        sampler2D _MainTex, _BumpTex, _ArmTex;
        fixed4 _Color;
        half _Bump, _Flip, _Back;
        float4 _Sway;

        struct Input
        {
            float2 uv_MainTex;
            fixed facing : VFACE;
        };

        void vert (inout appdata_full v)
        {
            // a card with bent normals (a far tree) can come without a tangent, and none would poison the light
            if (dot(v.tangent.xyz, v.tangent.xyz) < 0.25)
                v.tangent = float4(normalize(cross(abs(v.normal.y) < 0.9 ? float3(0.0, 1.0, 0.0) : float3(1.0, 0.0, 0.0), v.normal)), 1.0);
            float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
            float3 foot = mul(unity_ObjectToWorld, float4(0.0, 0.0, 0.0, 1.0)).xyz;
            float tall = length(float3(unity_ObjectToWorld[0].y, unity_ObjectToWorld[1].y, unity_ObjectToWorld[2].y));
            float t = saturate((world.y - foot.y) / max(_Sway.z * tall, 0.01));
            float phase = foot.x * 0.37 + foot.z * 0.51;
            float swell = sin(_Time.y * _Sway.w + phase) * 0.7 + sin(_Time.y * _Sway.w * 2.3 + phase * 1.7) * 0.3;
            // each spray of leaves shivers by itself, the more the higher it hangs
            float shiver = sin(_Time.y * _Sway.w * 4.1 + dot(world, float3(1.3, 2.1, 1.7))) * _Sway.y * tall * (0.35 + 0.65 * t);
            world.xz += float2(0.8, 0.6) * ((swell * 0.75 + 0.25) * _Sway.x * tall * t * t);
            world += float3(-0.6, 0.45, 0.8) * shiver;
            v.vertex = mul(unity_WorldToObject, float4(world, 1.0));
        }

        inline half4 LightingLeaf (SurfaceOutputStandard s, half3 viewDir, UnityGI gi)
        {
            half3 sun = gi.light.color;
            half3 toSun = gi.light.dir;
            half3 leaf = s.Albedo;
            half3 n = s.Normal;
            half4 c = LightingStandard(s, viewDir, gi);
            // light through the leaf: a little wherever it is lit from behind, much when looking towards the sun
            half through = saturate(dot(-n, toSun)) * 0.25 + pow(saturate(dot(viewDir, -toSun)), 4.0) * 0.75;
            c.rgb += leaf * sun * half3(1.1, 1.2, 0.55) * (through * _Back);
            return c;
        }

        inline void LightingLeaf_GI (SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
        {
            LightingStandard_GI(s, data, gi);
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float2 uv = IN.uv_MainTex;
            fixed4 c = tex2D(_MainTex, uv);
            o.Albedo = c.rgb * _Color.rgb;
            o.Alpha = c.a;
            fixed3 arm = tex2D(_ArmTex, uv).rgb;
            fixed3 n = tex2D(_BumpTex, uv).rgb * 2.0 - 1.0;
            n.xy *= _Bump;
            n.z *= lerp(1.0, IN.facing > 0.0 ? 1.0 : -1.0, _Flip);
            o.Normal = normalize(n);
            o.Metallic = 0.0;
            o.Smoothness = (1.0 - arm.g) * 0.8;
            o.Occlusion = arm.r;
        }
        ENDCG
    }
    FallBack "Transparent/Cutout/Diffuse"
}
