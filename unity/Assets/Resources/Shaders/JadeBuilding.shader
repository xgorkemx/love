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
        _Pattern ("Pattern (0 none, 1 glazed tiles, 2 striped cloth)", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        LOD 300
        Cull [_Cull]
        CGPROGRAM
        #pragma surface surf Stone fullforwardshadows addshadow exclude_path:deferred exclude_path:prepass
        #pragma target 3.0
        #include "UnityPBSLighting.cginc"
        sampler2D _MainTex, _BumpTex, _ArmTex, _AoTex;
        fixed4 _Color;
        half _Rough, _Metal, _Bump, _Glow, _Vary, _Grime, _Pattern;

        // Standard shading whose highlights roll off instead of burning out: a
        // polished stone way or lacquer at the mirror angle to the sun (or the
        // sky in a probe) would reach ten or twenty times white and bloom into
        // a white sheet.  The diffuse light is left as it is; the specular part
        // (what is left over) is eased towards a ceiling above a knee, low for
        // stone, tiles and lacquer, high for metal so gilding still sparkles,
        // the hue kept.  Then the whole is kept a little under the bloom's
        // reach.  Emission (lamps, lit paper) is added after this.
        inline half4 LightingStone (SurfaceOutputStandard s, half3 viewDir, UnityGI gi)
        {
            half4 c = LightingStandard(s, viewDir, gi);
            half3 specColor;
            half oneMinusReflectivity;
            half3 dif = DiffuseAndSpecularFromMetallic(s.Albedo, s.Metallic, specColor, oneMinusReflectivity);
            half3 diffuse = dif * (gi.indirect.diffuse + gi.light.color * saturate(dot(s.Normal, gi.light.dir)));
            half3 spec = max(c.rgb - diffuse, 0.0);
            half m = max(spec.r, max(spec.g, spec.b));
            half knee = lerp(0.3, 0.9, s.Metallic), top = lerp(0.55, 2.2, s.Metallic);
            if (m > knee)
            {
                half over = m - knee;
                spec *= (knee + over / (1.0 + over / (top - knee))) / m;
                c.rgb = min(c.rgb, diffuse + spec);
            }
            m = max(c.r, max(c.g, c.b));
            const half k2 = 1.45;
            half top2 = lerp(1.65, 2.6, s.Metallic);
            if (m > k2)
            {
                half over = m - k2;
                c.rgb *= (k2 + over / (1.0 + over / (top2 - k2))) / m;
            }
            return c;
        }

        inline void LightingStone_GI (SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi)
        {
            LightingStandard_GI(s, data, gi);
        }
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
            half sheen = 1.0;
            float2 fw = fwidth(uv);       // taken outside the branches
            if (_Pattern > 0.5 && _Pattern < 1.5)
            {
                // glazed wall tiles, 24 cm: a lozenge, a boss and quarter rounds in the
                // other glaze, grout between; drawn here so no texture has to be shipped
                float2 t = uv / 0.24;
                float2 f = abs(frac(t) - 0.5);
                half keep = saturate(1.3 - 2.2 * max(fw.x, fw.y) / 0.24);   // too small to see: plain
                half lozenge = 1.0 - smoothstep(0.0, 0.035, abs(f.x + f.y - 0.31));
                half boss = 1.0 - smoothstep(0.07, 0.10, length(f));
                half rounds = 1.0 - smoothstep(0.13, 0.16, length(f - 0.5));
                half motif = saturate(lozenge + boss + rounds) * keep;
                half light = step(0.35, dot(c, half3(0.3, 0.6, 0.1)));
                c = lerp(c, lerp(half3(0.80, 0.80, 0.74), half3(0.03, 0.10, 0.36), light), motif * 0.9);
                half grout = smoothstep(0.455, 0.485, max(f.x, f.y)) * keep;
                c = lerp(c, half3(0.42, 0.40, 0.36), grout);
                sheen = 1.0 - grout * 0.8;
            }
            else if (_Pattern > 1.5)
            {
                // awning cloth: broad stripes, a paler or darker band every 60 cm
                float u = uv.x / 0.6;
                half w = max(fw.x / 0.6 * 2.0, 0.002);
                half band = smoothstep(0.5 - w, 0.5 + w, abs(frac(u) - 0.5) * 2.0) * saturate(1.5 - 2.0 * w);
                half light = step(0.25, dot(c, half3(0.3, 0.6, 0.1)));
                c = lerp(c, lerp(half3(0.72, 0.66, 0.52), c * 0.42, light), band * 0.9);
            }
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
            o.Smoothness = (1.0 - saturate(arm.g * _Rough)) * sheen;
            o.Occlusion = ao * arm.r;
            o.Emission = c * _Glow;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
