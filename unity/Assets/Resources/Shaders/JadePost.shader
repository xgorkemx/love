// The camera's finishing passes (JadePost.cs): ambient occlusion from the depth
// buffer, bloom, a soft-shouldered tone curve, a light grade and a vignette.
Shader "Hidden/Jade/Post"
{
    Properties
    {
        _MainTex ("Source", 2D) = "white" {}
    }
    CGINCLUDE
    #include "UnityCG.cginc"
    sampler2D _MainTex, _AoMap, _BloomMap;
    sampler2D_float _CameraDepthTexture;
    float4 _MainTex_TexelSize;
    float4 _Proj;        // 1 / projection[0][0], 1 / projection[1][1], projection[1][1], -
    float4 _Ao;          // radius (m), strength, fade start (m), fade end (m)
    float4 _Dir;         // blur step in texture coordinates
    float4 _Texel;       // one pixel of the screen in texture coordinates
    float4 _Bloom;       // threshold, knee, strength, -
    float4 _Grade;       // exposure, contrast, saturation, vignette
    float4 _Tone;        // shoulder start, white point, -, -
    float4x4 _CamToWorld;
    float4 _CamPos;
    float4 _Haze;        // density at the floor (1/m), falloff with height (1/m), floor height, the most it hides
    float4 _HazeCol;     // the air's colour; a: 1 shows the heights it works from (a check)
    float4 _SunCol;      // the air towards the sun; a: how high the sun stands
    float4 _SunDir;

    struct v2f
    {
        float4 pos : SV_POSITION;
        float2 uv : TEXCOORD0;
        float2 uv2 : TEXCOORD1;     // for the textures this effect made itself
    };

    v2f vert (appdata_img v)
    {
        v2f o;
        o.pos = UnityObjectToClipPos(v.vertex);
        o.uv = v.texcoord;
        o.uv2 = v.texcoord;
        #if UNITY_UV_STARTS_AT_TOP
        if (_MainTex_TexelSize.y < 0.0) o.uv2.y = 1.0 - o.uv2.y;
        #endif
        return o;
    }

    float EyeDepth (float2 uv)
    {
        return LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(uv, 0, 0)));
    }

    float3 ViewPos (float2 uv, float z)
    {
        return float3((uv * 2.0 - 1.0) * _Proj.xy * z, z);
    }

    float Noise (float2 p)
    {
        return frac(52.9829189 * frac(dot(p, float2(0.06711056, 0.00583715))));
    }

    // ---- 0: occlusion, at half size
    fixed4 fragAo (v2f i) : SV_Target
    {
        float2 uv = i.uv;      // the depth texture and this pass's target are laid out alike
        float z = EyeDepth(uv);
        if (z > _Ao.w || z > _ProjectionParams.z * 0.98) return fixed4(1, 1, 1, 1);
        float3 p = ViewPos(uv, z);
        // the surface's normal from its neighbours, taking the nearer side at an edge
        float2 t = _Texel.xy;
        float zl = EyeDepth(uv - float2(t.x, 0)), zr = EyeDepth(uv + float2(t.x, 0));
        float zd = EyeDepth(uv - float2(0, t.y)), zu = EyeDepth(uv + float2(0, t.y));
        float3 dx = abs(zl - z) < abs(zr - z) ? p - ViewPos(uv - float2(t.x, 0), zl) : ViewPos(uv + float2(t.x, 0), zr) - p;
        float3 dy = abs(zd - z) < abs(zu - z) ? p - ViewPos(uv - float2(0, t.y), zd) : ViewPos(uv + float2(0, t.y), zu) - p;
        float3 n = normalize(cross(dx, dy));
        if (n.z > 0.0) n = -n;
        float radius = _Ao.x;
        // the radius on screen, in texture coordinates (height), kept within reason
        float rs = clamp(radius * _Proj.z * 0.5 / z, 2.0 * t.y, 0.14);
        float aspect = t.x / t.y;
        float turn = Noise(uv / t) * 6.2831853;
        float sum = 0.0;
        const int N = 10;
        for (int k = 0; k < N; k++)
        {
            float f = (k + 0.5) / N;
            float a = turn + k * 2.3999632;
            float2 o = float2(cos(a) * aspect, sin(a)) * rs * sqrt(f);
            float2 su = uv + o;
            float3 q = ViewPos(su, EyeDepth(su));
            float3 v = q - p;
            float d2 = dot(v, v);
            float reach = saturate(1.0 - d2 / (radius * radius));
            sum += max(0.0, dot(v, n) - 0.012 * z - 0.02) / (d2 + 0.0025) * reach;
        }
        float ao = saturate(1.0 - sum * (2.0 * 0.11 / N) * 8.0 * _Ao.y);
        float fade = smoothstep(_Ao.z, _Ao.w, z);
        return lerp(ao, 1.0, fade).xxxx;
    }

    // ---- 1: blur the occlusion without bleeding over depth edges
    fixed4 fragBlur (v2f i) : SV_Target
    {
        float z = EyeDepth(i.uv);
        float sum = tex2D(_MainTex, i.uv).r * 0.3, w = 0.3;
        static const float W[3] = { 0.22, 0.12, 0.05 };
        for (int k = 1; k <= 3; k++)
        {
            for (int s = -1; s <= 1; s += 2)
            {
                float2 o = _Dir.xy * (k * s * 1.4);
                float zs = EyeDepth(i.uv + o);
                float keep = W[k - 1] * saturate(1.0 - abs(zs - z) / (0.06 * z + 0.05));
                sum += tex2D(_MainTex, i.uv + o).r * keep;
                w += keep;
            }
        }
        return (sum / w).xxxx;
    }

    // ---- 2: the picture with its occlusion
    half4 fragApply (v2f i) : SV_Target
    {
        half4 c = tex2D(_MainTex, i.uv);
        half ao = tex2D(_AoMap, i.uv2).r;
        // darken towards a cool shade, not to black: the sky still lights a corner
        c.rgb *= lerp(half3(0.09, 0.10, 0.13), half3(1, 1, 1), ao);
        // haze: the air thins with height, so the sum along the eye's line has a closed form
        float z = EyeDepth(i.uv);
        if (_Haze.x > 0.0 && z < _ProjectionParams.z * 0.98)
        {
            float3 vp = float3((i.uv * 2.0 - 1.0) * _Proj.xy * z, -z);
            float3 wp = mul(_CamToWorld, float4(vp, 1.0)).xyz;
            float3 rd = wp - _CamPos.xyz;
            float t = length(rd);
            rd /= max(t, 1e-4);
            float ry = abs(rd.y) < 1e-4 ? 1e-4 : rd.y;
            float k = _Haze.x * exp(-_Haze.y * (_CamPos.y - _Haze.z));
            float amount = k * (1.0 - exp(-_Haze.y * ry * t)) / (_Haze.y * ry);
            amount = min(1.0 - exp(-max(amount, 0.0)), _Haze.w);
            float toSun = pow(saturate(dot(rd, _SunDir.xyz)), 6.0);
            half3 air = lerp(_HazeCol.rgb, _SunCol.rgb, toSun * 0.55 * _SunCol.a) * (0.35 + 0.65 * _SunCol.a);
            c.rgb = lerp(c.rgb, air, amount);
            if (_HazeCol.a > 0.5) c.rgb = frac(wp.y * 0.1) > 0.5 ? half3(1, 0.2, 0.2) : half3(0.1, 0.1, 0.1);
        }
        return c;
    }

    // ---- 3: what glows (above the threshold), at half size
    half4 fragBright (v2f i) : SV_Target
    {
        float2 t = _MainTex_TexelSize.xy;
        half3 c = tex2D(_MainTex, i.uv + t * float2(-1, -1)).rgb + tex2D(_MainTex, i.uv + t * float2(1, -1)).rgb
                + tex2D(_MainTex, i.uv + t * float2(-1, 1)).rgb + tex2D(_MainTex, i.uv + t * float2(1, 1)).rgb;
        c = min(c * 0.25, 12.0);
        half br = max(c.r, max(c.g, c.b));
        half soft = clamp(br - _Bloom.x + _Bloom.y, 0.0, 2.0 * _Bloom.y);
        soft = soft * soft / (4.0 * _Bloom.y + 1e-4);
        c *= max(soft, br - _Bloom.x) / max(br, 1e-4);
        return half4(c, 1);
    }

    // ---- 4: halve
    half4 fragDown (v2f i) : SV_Target
    {
        float2 t = _MainTex_TexelSize.xy;
        half3 c = tex2D(_MainTex, i.uv + t * float2(-1, -1)).rgb + tex2D(_MainTex, i.uv + t * float2(1, -1)).rgb
                + tex2D(_MainTex, i.uv + t * float2(-1, 1)).rgb + tex2D(_MainTex, i.uv + t * float2(1, 1)).rgb;
        return half4(c * 0.25, 1);
    }

    // ---- 5: double, adding the sharper level (_BloomMap)
    half4 fragUp (v2f i) : SV_Target
    {
        float2 t = _MainTex_TexelSize.xy * 0.5;
        half3 c = tex2D(_MainTex, i.uv + t * float2(-1, -1)).rgb + tex2D(_MainTex, i.uv + t * float2(1, -1)).rgb
                + tex2D(_MainTex, i.uv + t * float2(-1, 1)).rgb + tex2D(_MainTex, i.uv + t * float2(1, 1)).rgb;
        return half4(c * 0.25 + tex2D(_BloomMap, i.uv).rgb, 1);
    }

    half3 Tone (half3 x)
    {
        // as it is up to the knee, then a shoulder that reaches white at _Tone.y
        half a = _Tone.x, w = _Tone.y;
        half3 t = max(x - a, 0.0) / (1.0 - a);
        half3 s = t * (1.0 + t / (w * w)) / (1.0 + t);
        return min(x, a) + (1.0 - a) * s;
    }

    // ---- 6: bloom, tone curve, grade, vignette
    half4 fragFinal (v2f i) : SV_Target
    {
        half4 src = tex2D(_MainTex, i.uv);
        half3 c = src.rgb + tex2D(_BloomMap, i.uv2).rgb * _Bloom.z;
        c = Tone(max(c, 0.0) * _Grade.x);
        half lum = dot(c, half3(0.2126, 0.7152, 0.0722));
        c = lerp(lum.xxx, c, _Grade.z);
        c = pow(max(c, 1e-4) / 0.18, _Grade.y) * 0.18;
        // cool shade, warm light
        c *= lerp(half3(0.965, 0.99, 1.045), half3(1.035, 1.0, 0.96), smoothstep(0.02, 0.55, lum));
        float2 d = (i.uv - 0.5) * float2(1.15, 1.0);
        c *= 1.0 - _Grade.w * smoothstep(0.38, 0.95, length(d) * 1.35);
        c += (Noise(i.uv / _Texel.xy) - 0.5) / 400.0 * (0.2 + lum);
        return half4(saturate(c), src.a);
    }

    // Pass 7: the jagged edges left after the grade, smoothed along the edge
    // (the short form of FXAA: four diagonal taps find the edge's direction).
    half Luma (half3 c) { return sqrt(dot(saturate(c), half3(0.299, 0.587, 0.114))); }
    half4 fragSmooth (v2f i) : SV_Target
    {
        float2 t = _MainTex_TexelSize.xy;
        half4 mid = tex2D(_MainTex, i.uv);
        half nw = Luma(tex2D(_MainTex, i.uv + float2(-1, -1) * t).rgb);
        half ne = Luma(tex2D(_MainTex, i.uv + float2(1, -1) * t).rgb);
        half sw = Luma(tex2D(_MainTex, i.uv + float2(-1, 1) * t).rgb);
        half se = Luma(tex2D(_MainTex, i.uv + float2(1, 1) * t).rgb);
        half m = Luma(mid.rgb);
        half lo = min(m, min(min(nw, ne), min(sw, se)));
        half hi = max(m, max(max(nw, ne), max(sw, se)));
        if (hi - lo < max(0.04, hi * 0.11)) return mid;
        float2 dir = float2(-((nw + ne) - (sw + se)), (nw + sw) - (ne + se));
        half reduce = max((nw + ne + sw + se) * 0.03125, 0.0078125);
        dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + reduce), -8.0, 8.0) * t;
        half3 a = 0.5 * (tex2D(_MainTex, i.uv - dir * 0.16667).rgb + tex2D(_MainTex, i.uv + dir * 0.16667).rgb);
        half3 b = a * 0.5 + 0.25 * (tex2D(_MainTex, i.uv - dir * 0.5).rgb + tex2D(_MainTex, i.uv + dir * 0.5).rgb);
        half lb = Luma(b);
        return half4((lb < lo || lb > hi) ? a : b, mid.a);
    }
    ENDCG

    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragAo
            #pragma target 3.0
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragBlur
            #pragma target 3.0
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragApply
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragBright
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragDown
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragUp
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragFinal
            #pragma target 3.0
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment fragSmooth
            #pragma target 3.0
            ENDCG }
    }
    FallBack Off
}
