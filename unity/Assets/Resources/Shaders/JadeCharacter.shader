// The people's surfaces: skin, hair, cloth, silk, leather, metal, gems.
// One lighting model, steered by numbers (Jade.CharMat holds the presets):
// wrapped diffuse, a warm shadow edge for skin, a strand highlight for hair,
// a sheen at grazing angles for cloth and silk, a reflected sky for metal.
Shader "Jade/Character"
{
    Properties
    {
        _Color ("Colour", Color) = (1, 1, 1, 1)
        _MainTex ("Texture", 2D) = "white" {}
        _Grain ("Texture strength", Range(0, 1)) = 1
        _Wrap ("Wrap", Range(0, 1)) = 0.3
        _Spec ("Highlight", Float) = 0.2
        _SpecTint ("Highlight colour", Color) = (1, 1, 1, 1)
        _Gloss ("Gloss", Float) = 24
        _Aniso ("Strand highlight", Float) = 0
        _Rim ("Rim", Float) = 0.2
        _RimColor ("Rim colour", Color) = (1, 1, 1, 1)
        _RimPower ("Rim power", Float) = 3
        _Env ("Reflection", Range(0, 1)) = 0
        _Scatter ("Shadow-edge colour", Color) = (0, 0, 0, 0)
        _Glow ("Glow", Float) = 0
        _Iris ("Iris recolour", Float) = 0
        _IrisColor ("Iris colour", Color) = (0.4, 0.25, 0.1, 1)
        _Flip ("Turn the normal on back faces", Float) = 1
        _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" }
        Cull [_Cull]

        CGPROGRAM
        #pragma surface surf Jade addshadow nolightmap nodynlightmap nometa
        #pragma target 3.0

        sampler2D _MainTex;
        fixed4 _Color;
        half _Grain, _Wrap, _Spec, _Gloss, _Rim, _RimPower, _Env, _Aniso, _Glow, _Iris, _Flip;
        fixed4 _SpecTint, _RimColor, _Scatter, _IrisColor;

        struct Input
        {
            float2 uv_MainTex;
            float3 viewDir;
            float3 worldNormal;
            float facing : VFACE;
        };

        struct SurfaceOutputJade
        {
            fixed3 Albedo;
            fixed3 Normal;
            fixed3 Emission;
            half Specular;
            fixed Gloss;
            fixed Alpha;
            half Side;
        };

        // Wrapped diffuse with a warm band at the shadow edge, a plain or a
        // strand highlight, and nothing else: the look of cloth, skin and
        // metal comes from the numbers the material is given.
        inline fixed4 LightingJade(SurfaceOutputJade s, half3 lightDir, half3 viewDir, half atten)
        {
            half3 n = normalize(s.Normal) * s.Side;
            half ndl = dot(n, lightDir);
            half diff = saturate((ndl + _Wrap) / (1.0 + _Wrap));
            half3 h = normalize(lightDir + viewDir);
            half spec;
            if (_Aniso > 0.01)
            {
                // strands run down the surface: the highlight is a band across them
                half3 t = normalize(cross(cross(n, half3(0, 1, 0)), n) + n * 0.12);
                half th = dot(t, h);
                spec = pow(saturate(sqrt(1.0 - th * th)), _Gloss) * _Aniso * saturate(ndl + 0.4);
            }
            else
            {
                spec = pow(saturate(dot(n, h)), _Gloss) * _Spec * saturate(ndl * 4.0);
            }
            half edge = saturate(1.0 - abs(ndl * 2.2 - 0.1));
            fixed4 c;
            c.rgb = (s.Albedo * (diff + _Scatter.rgb * edge * edge * 0.6) + _SpecTint.rgb * spec) * _LightColor0.rgb * atten;
            c.a = s.Alpha;
            return c;
        }

        void surf(Input IN, inout SurfaceOutputJade o)
        {
            fixed4 tex = tex2D(_MainTex, IN.uv_MainTex);
            fixed3 grain = lerp(fixed3(1, 1, 1), tex.rgb, _Grain);
            if (_Iris > 0.5)
            {
                // the iris is a disc in the middle of the eye texture
                half m = smoothstep(0.125, 0.085, distance(IN.uv_MainTex, half2(0.5, 0.48)));
                half lum = dot(tex.rgb, half3(0.4, 0.45, 0.15));
                grain = lerp(grain, _IrisColor.rgb * (lum * 3.2), m);
            }
            fixed3 albedo = grain * _Color.rgb;
            half side = (IN.facing > 0 || _Flip < 0.5) ? 1.0 : -1.0;
            half3 n = normalize(IN.worldNormal) * side;
            half3 v = normalize(IN.viewDir);
            half rim = pow(saturate(1.0 - dot(n, v)), _RimPower) * _Rim;
            // a reflected sky for polished surfaces: bright above, warm at the horizon, dark below
            half3 r = reflect(-v, n);
            half up = r.y;
            half3 sky = lerp(half3(1.0, 0.95, 0.86), half3(0.62, 0.78, 1.0), saturate(up * 1.4));
            sky = lerp(half3(0.2, 0.17, 0.15), sky, smoothstep(-0.25, 0.1, up));
            sky += pow(saturate(dot(r, normalize(half3(0.35, 0.8, 0.3)))), 24.0) * 1.6;
            o.Albedo = albedo * (1.0 - _Env * 0.75);
            o.Emission = albedo * sky * _Env + _RimColor.rgb * rim * (0.35 + albedo * 0.65) + albedo * _Glow;
            o.Specular = _Spec;
            o.Gloss = 1.0;
            o.Side = side;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
