// Unlit colour for water, magic and markers: transparent or additive
// (_Add = 1), with an optional soft ring pattern (_Ring = 1) drawn from the
// texture coordinates for the teleport circle.
Shader "Jade/Glow"
{
    Properties
    {
        [HDR] _Color ("Colour", Color) = (1, 1, 1, 1)
        [HDR] _Color2 ("Second colour", Color) = (1, 0.8, 0.3, 1)
        _Ring ("Ring pattern", Float) = 0
        _Spin ("Spin", Float) = 0
        _Power ("Power", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("Dst blend", Float) = 10
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Blend SrcAlpha [_Dst]
        ZWrite Off
        Cull Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            fixed4 _Color, _Color2;
            float _Ring, _Spin, _Power;
            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                UNITY_FOG_COORDS(1)
            };
            v2f vert (appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord.xy;
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }
            float ring (float r, float at, float w) { return smoothstep(w, 0.0, abs(r - at)); }
            fixed4 frag (v2f i) : SV_Target
            {
                fixed4 c = _Color;
                if (_Ring > 0.5)
                {
                    float2 p = i.uv * 2.0 - 1.0;
                    float r = length(p);
                    float a = atan2(p.y, p.x) + _Spin;
                    float gold = ring(r, 0.96, 0.02) + ring(r, 0.70, 0.014) + ring(r, 0.36, 0.014);
                    float blue = ring(r, 0.90, 0.012) + ring(r, 0.76, 0.01) + ring(r, 0.30, 0.02) * 0.6;
                    float cell = frac(a * 32.0 / 6.2831853);
                    float marks = step(0.785, r) * step(r, 0.875) * step(0.25, cell) * step(cell, 0.6);
                    float star = ring(r, 0.66 * cos(3.1415926 / 3.0) / cos(fmod(abs(a * 1.0 - _Spin * 2.6), 2.0943951) - 1.0471976), 0.012) * step(r, 0.68);
                    float core = smoothstep(0.55, 0.0, r) * 0.35;
                    c.rgb = _Color2.rgb * gold * 1.6 + lerp(_Color.rgb, fixed3(0.95, 0.95, 0.95), 0.35) * (blue + marks * 1.4 + star * 0.9) + _Color.rgb * core;
                    c.a = saturate(gold + blue + marks + star + core) * smoothstep(1.0, 0.94, r);
                }
                c.rgb *= _Power;
                c.a *= saturate(_Power);
                UNITY_APPLY_FOG(i.fogCoord, c);
                return c;
            }
            ENDCG
        }
    }
}
