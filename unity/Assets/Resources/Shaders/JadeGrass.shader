// Blades of grass (GrassField.cs builds them in tufts around the player): the
// colour runs from the root to the tip, the wind bends them in travelling
// waves, they lean away from the player's feet, and they shrink into the
// ground towards the edge of the field so that it has no rim.  The sun
// shines through them when it stands behind.
Shader "Jade/Grass"
{
    Properties
    {
        _Root ("Root tint", Color) = (0.55, 0.60, 0.42, 1)
        _Fade ("Fade start, end (m)", Vector) = (38, 54, 0, 0)
        _Wind ("Wind: direction x z, strength, speed", Vector) = (0.8, 0.6, 0.16, 1.5)
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+10" }
        Cull Off
        CGPROGRAM
        #pragma surface surf Blade vertex:vert noforwardadd nolightmap nometa
        #pragma target 3.0
        fixed4 _Root;
        float4 _Fade, _Wind;
        float4 _JadeGrassPush;      // the player's feet (world), radius in w

        struct Input
        {
            float2 blade;
            fixed4 tint;
            float back;
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
            float h = v.texcoord.y;                 // 0 at the root, 1 at the tip
            float len = v.texcoord1.x;              // the blade's length (m)
            // shrink into the ground towards the rim of the field
            float d = distance(world.xz, _WorldSpaceCameraPos.xz);
            float keep = 1.0 - smoothstep(_Fade.x, _Fade.y, d);
            world.y -= h * len * (1.0 - keep);
            // wind: a slow swell with a quicker shiver on it
            float phase = v.color.a * 6.2832;
            float swell = sin(_Time.y * _Wind.w + dot(world.xz, _Wind.xy) * 0.23 + phase * 0.3);
            float shiver = sin(_Time.y * _Wind.w * 3.7 + phase + world.x * 1.3) * 0.25;
            float bend = (swell * 0.7 + 0.35 + shiver) * _Wind.z * h * h * len * 2.2;
            world.xz += _Wind.xy * bend;
            // away from the feet
            float2 off = world.xz - _JadeGrassPush.xz;
            float near = saturate(1.0 - length(off) / max(_JadeGrassPush.w, 0.01)) * saturate(1.0 - abs(world.y - _JadeGrassPush.y) / 1.5);
            world.xz += normalize(off + 1e-4) * near * h * len * 0.9;
            world.y -= near * h * len * 0.45 + abs(bend) * 0.25;
            v.vertex = mul(unity_WorldToObject, float4(world, 1.0));
            o.tint = v.color;
            o.blade = v.texcoord.xy;
            float3 L = normalize(_WorldSpaceLightPos0.xyz);
            float3 V = normalize(_WorldSpaceCameraPos - world);
            o.back = pow(saturate(dot(-L, V)), 3.0);
        }

        struct SurfaceOutputBlade
        {
            fixed3 Albedo;
            fixed3 Normal;
            fixed3 Emission;
            fixed Alpha;
            half Back;
            half Height;
        };

        half4 LightingBlade (SurfaceOutputBlade s, half3 lightDir, half3 viewDir, half atten)
        {
            half ndl = saturate(dot(s.Normal, lightDir)) * 0.65 + 0.35;
            half3 c = s.Albedo * _LightColor0.rgb * (ndl * atten);
            // light through the blade, strongest at the thin tip
            c += s.Albedo * _LightColor0.rgb * half3(1.15, 1.2, 0.55) * (s.Back * s.Height * 0.7 * atten);
            return half4(c, 1);
        }

        void surf (Input IN, inout SurfaceOutputBlade o)
        {
            float h = IN.blade.y;
            fixed3 c = IN.tint.rgb;
            // the root sits in shade and takes the ground's tone; a paler midrib
            c *= lerp(_Root.rgb * 0.55, fixed3(1, 1, 1), smoothstep(0.0, 0.55, h));
            c *= 1.0 + 0.12 * (1.0 - abs(IN.blade.x * 2.0 - 1.0)) * h;
            o.Albedo = c;
            o.Back = IN.back;
            o.Height = h;
            o.Alpha = 1;
            o.Emission = 0;
        }
        ENDCG
    }
    FallBack Off
}
