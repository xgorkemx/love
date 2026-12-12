// Rocks, logs and the wood of trees scanned from nature (tools/unity/nature):
// colour, normal and occlusion/roughness maps.  A tree's wood sways in the
// wind with its leaves (Jade/Foliage moves by the same rule).
Shader "Jade/Scan"
{
    Properties
    {
        _MainTex ("Albedo", 2D) = "white" {}
        [NoScaleOffset] _BumpTex ("Normal (linear RGB, OpenGL)", 2D) = "bump" {}
        [NoScaleOffset] _ArmTex ("Occlusion, roughness, metal", 2D) = "white" {}
        _Color ("Tint", Color) = (1, 1, 1, 1)
        _Bump ("Normal strength", Range(0, 2)) = 1
        _Sway ("Sway: metres at the top, flutter, height, speed", Vector) = (0, 0, 1, 1)
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 300
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows addshadow vertex:vert dithercrossfade nolightmap nometa exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        sampler2D _MainTex, _BumpTex, _ArmTex;
        fixed4 _Color;
        half _Bump;
        float4 _Sway;

        struct Input
        {
            float2 uv_MainTex;
        };

        void vert (inout appdata_full v)
        {
            // a card with bent normals (a far tree) can come without a tangent, and none would poison the light
            if (dot(v.tangent.xyz, v.tangent.xyz) < 0.25)
                v.tangent = float4(normalize(cross(abs(v.normal.y) < 0.9 ? float3(0.0, 1.0, 0.0) : float3(1.0, 0.0, 0.0), v.normal)), 1.0);
            // the whole tree leans with the wind, most at the top: a slow swell with a quicker one on it
            float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
            float3 foot = mul(unity_ObjectToWorld, float4(0.0, 0.0, 0.0, 1.0)).xyz;
            float tall = length(float3(unity_ObjectToWorld[0].y, unity_ObjectToWorld[1].y, unity_ObjectToWorld[2].y));
            float t = saturate((world.y - foot.y) / max(_Sway.z * tall, 0.01));
            float phase = foot.x * 0.37 + foot.z * 0.51;
            float swell = sin(_Time.y * _Sway.w + phase) * 0.7 + sin(_Time.y * _Sway.w * 2.3 + phase * 1.7) * 0.3;
            world.xz += float2(0.8, 0.6) * ((swell * 0.75 + 0.25) * _Sway.x * tall * t * t);
            v.vertex = mul(unity_WorldToObject, float4(world, 1.0));
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float2 uv = IN.uv_MainTex;
            o.Albedo = tex2D(_MainTex, uv).rgb * _Color.rgb;
            fixed3 arm = tex2D(_ArmTex, uv).rgb;
            fixed3 n = tex2D(_BumpTex, uv).rgb * 2.0 - 1.0;
            n.xy *= _Bump;
            o.Normal = normalize(n);
            o.Metallic = 0.0;
            o.Smoothness = (1.0 - arm.g) * 0.9;
            o.Occlusion = arm.r;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
