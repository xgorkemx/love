// The woven and embroidered cloth of the costumes (Jade.Fabrics holds the
// designs). The lighting is Jade/Character's; over it the cloth has a motif
// in a second colour, metal thread that catches the light, a relief under
// the stitching, sequins that twinkle as the wearer turns, a colour that
// runs down the garment, and a worked band along its lowest edge.
// The pattern is laid in the garment's own space at rest (the mesh keeps
// its rest position and normal in two spare channels), from the three
// sides, so it follows the body and needs nothing of the model's own UVs.
Shader "Jade/Fabric"
{
    Properties
    {
        _Color ("Ground colour", Color) = (1, 1, 1, 1)
        _Color2 ("Motif colour", Color) = (1, 1, 1, 1)
        _ThreadColor ("Thread colour", Color) = (1, 0.85, 0.4, 1)
        _MainTex ("Grain", 2D) = "white" {}
        _Grain ("Grain strength", Range(0, 1)) = 1
        _PatTex ("Pattern (R motif, G thread, B sequins, A relief)", 2D) = "black" {}
        _PatScale ("Pattern repeats per metre", Float) = 4
        _Motif ("Motif strength", Range(0, 1)) = 1
        _Thread ("Thread shine", Float) = 0.6
        _Emboss ("Relief", Float) = 0.5
        _Sparkle ("Sequins", Float) = 0
        _Twinkle ("Twinkle speed", Float) = 0
        _Ombre ("Colour at the foot (a: how much)", Color) = (0, 0, 0, 0)
        _OmbreRange ("Runs from, to (part of the height)", Vector) = (0, 0.5, 0, 0)
        _HemTex ("Hem pattern (R ground, G thread)", 2D) = "black" {}
        _HemColor ("Hem ground (a: 0 none)", Color) = (0, 0, 0, 0)
        _HemThread ("Hem thread", Color) = (1, 0.85, 0.4, 1)
        _Hem ("Hem: from, to (m above the lowest edge), repeats per metre, edge line (m)", Vector) = (0, 0, 8, 0.006)
        _Span ("Lowest edge (m), 1 / height", Vector) = (0, 1, 0, 0)
        _Wrap ("Wrap", Range(0, 1)) = 0.3
        _Spec ("Highlight", Float) = 0.2
        _SpecTint ("Highlight colour", Color) = (1, 1, 1, 1)
        _Gloss ("Gloss", Float) = 24
        _Rim ("Rim", Float) = 0.2
        _RimColor ("Rim colour", Color) = (1, 1, 1, 1)
        _RimPower ("Rim power", Float) = 3
        _Env ("Reflection", Range(0, 1)) = 0
        _Glow ("Glow", Float) = 0
        _Flip ("Turn the normal on back faces", Float) = 1
        _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" }
        Cull [_Cull]

        CGPROGRAM
        #pragma surface surf Fabric vertex:vert addshadow nolightmap nodynlightmap nometa
        #pragma target 3.0

        sampler2D _MainTex, _PatTex, _HemTex;
        fixed4 _Color, _Color2, _ThreadColor, _Ombre, _HemColor, _HemThread;
        fixed4 _SpecTint, _RimColor;
        float4 _OmbreRange, _Hem, _Span;
        half _Grain, _PatScale, _Motif, _Thread, _Emboss, _Sparkle, _Twinkle;
        half _Wrap, _Spec, _Gloss, _Rim, _RimPower, _Env, _Glow, _Flip;

        struct Input
        {
            float2 uv_MainTex;
            float3 viewDir;
            float3 worldNormal;
            float3 rest;
            float3 restN;
            float facing : VFACE;
        };

        struct SurfaceOutputFabric
        {
            fixed3 Albedo;
            fixed3 Normal;
            fixed3 Emission;
            half Specular;
            half Gloss;
            fixed Alpha;
            half Side;
            fixed3 Tint;
        };

        void vert(inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.rest = v.texcoord1.xyz;
            o.restN = v.texcoord2.xyz;
        }

        // Jade/Character's light, with the highlight's strength and colour
        // given for every point (thread shines where plain cloth does not).
        inline fixed4 LightingFabric(SurfaceOutputFabric s, half3 lightDir, half3 viewDir, half atten)
        {
            half3 n = normalize(s.Normal) * s.Side;
            half ndl = dot(n, lightDir);
            half diff = saturate((ndl + _Wrap) / (1.0 + _Wrap));
            half3 h = normalize(lightDir + viewDir);
            half spec = pow(saturate(dot(n, h)), _Gloss * s.Gloss) * s.Specular * saturate(ndl * 4.0);
            fixed4 c;
            c.rgb = (s.Albedo * diff + s.Tint * spec) * _LightColor0.rgb * atten;
            c.a = s.Alpha;
            return c;
        }

        void surf(Input IN, inout SurfaceOutputFabric o)
        {
            float3 rp = IN.rest;
            float3 rn = normalize(IN.restN + float3(0.0, 0.0, 0.0001));
            float3 w = abs(rn);
            w = w * w * w;
            w = w * w;
            w /= (w.x + w.y + w.z + 0.0001);

            // the pattern from the three sides of the garment at rest
            fixed4 pat = tex2D(_PatTex, rp.zy * _PatScale) * w.x + tex2D(_PatTex, rp.xz * _PatScale) * w.y + tex2D(_PatTex, rp.xy * _PatScale) * w.z;

            float y = rp.y - _Span.x;
            float hn = saturate(y * _Span.y);
            fixed3 ground = lerp(_Color.rgb, _Ombre.rgb, _Ombre.a * (1.0 - smoothstep(_OmbreRange.x, _OmbreRange.y, hn)));
            fixed3 col = lerp(ground, _Color2.rgb, pat.r * _Motif);
            half thread = pat.g;
            fixed3 threadCol = _ThreadColor.rgb;
            half relief = (pat.a - 0.5) * 2.0;
            half seq = pat.b;

            // the band worked along the lowest edge, with a line of thread above and below it
            half band = step(_Hem.x, y) * step(y, _Hem.y) * _HemColor.a;
            float hv = saturate((y - _Hem.x) / max(0.001, _Hem.y - _Hem.x));
            float sw = w.x + w.z + 0.0001;
            fixed4 hem = (tex2D(_HemTex, float2(rp.z * _Hem.z, hv)) * w.x + tex2D(_HemTex, float2(rp.x * _Hem.z, hv)) * w.z) / sw;
            float lw = max(_Hem.w, 0.0005);
            half edge = saturate(max(1.0 - abs(y - _Hem.x) / lw, 1.0 - abs(y - _Hem.y) / lw) * 2.0) * _HemColor.a * step(0.2, sw);
            half hemThread = saturate(hem.g * band + edge);
            col = lerp(col, lerp(_HemColor.rgb, _Color2.rgb, hem.r * 0.6), band);
            thread = lerp(thread, 0.0, band);
            relief = lerp(relief, (hem.a - 0.5) * 2.0, band);
            seq *= 1.0 - band;
            threadCol = lerp(threadCol, _HemThread.rgb, saturate(band + edge));
            thread = saturate(thread + hemThread);

            fixed3 grain = lerp(fixed3(1, 1, 1), tex2D(_MainTex, IN.uv_MainTex).rgb, _Grain);
            fixed3 albedo = lerp(col, threadCol, thread) * grain * (1.0 + relief * _Emboss);

            half side = (IN.facing > 0 || _Flip < 0.5) ? 1.0 : -1.0;
            half3 n = normalize(IN.worldNormal) * side;
            half3 v = normalize(IN.viewDir);
            half ndv = saturate(dot(n, v));
            half rim = pow(1.0 - ndv, _RimPower) * _Rim;
            half3 r = reflect(-v, n);
            half up = r.y;
            half3 sky = lerp(half3(1.0, 0.95, 0.86), half3(0.62, 0.78, 1.0), saturate(up * 1.4));
            sky = lerp(half3(0.2, 0.17, 0.15), sky, smoothstep(-0.25, 0.1, up));
            sky += pow(saturate(dot(r, normalize(half3(0.35, 0.8, 0.3)))), 24.0) * 1.6;

            // metal thread: a reflected sky and a sheen that moves over it as the wearer turns
            half shine = thread * _Thread;
            half sheen = pow(saturate(dot(n, normalize(v + half3(0.0, 0.7, 0.0)))), 5.0);
            // sequins: each has its own moment to flash
            half lit = step(0.1, seq);
            half flash = pow(saturate(sin(seq * 43.0 + dot(v, half3(9.0, 5.0, 7.0)) * 2.4 + _Time.y * _Twinkle)), 10.0);

            half env = saturate(_Env + shine * 0.3);
            o.Albedo = albedo * (1.0 - env * 0.75);
            o.Emission = albedo * sky * env + _RimColor.rgb * rim * (0.35 + albedo * 0.65) + albedo * _Glow
                + threadCol * shine * sheen * 0.3 + lerp(fixed3(1, 1, 1), threadCol, 0.4) * lit * flash * _Sparkle;
            o.Specular = _Spec + shine;
            o.Gloss = 1.0 + thread * 1.5;
            o.Tint = lerp(_SpecTint.rgb, threadCol, thread);
            o.Side = side;
            o.Alpha = 1.0;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
