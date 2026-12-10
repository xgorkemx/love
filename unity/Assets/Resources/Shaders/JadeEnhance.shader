// The enhancement glow of a weapon or shield (+1 .. +10): an additive shell,
// grown a little along the normals so it reads as a halo. A rim, a band of
// light running up the piece, streaks of energy, a slow pulse and, at +10, a
// hue that travels along it. Everything comes from the model-space position,
// so the mesh needs no texture coordinates.
Shader "Jade/Enhance"
{
    Properties
    {
        [HDR] _Color ("Glow", Color) = (0.4, 0.7, 1, 1)
        _Energy ("Energy", Float) = 1
        _Rim ("Rim", Float) = 0
        _Sweep ("Sweep", Float) = 0
        _Flow ("Flow", Float) = 0
        _Pulse ("Pulse", Float) = 0
        _Rainbow ("Rainbow", Range(0, 1)) = 0
        _Grow ("Halo thickness (m)", Float) = 0.003
        _Speed ("Speed", Float) = 1
    }
    SubShader
    {
        Tags { "Queue" = "Transparent+5" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Blend One One
        ZWrite Off
        Cull Back
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            fixed4 _Color;
            float _Energy, _Rim, _Sweep, _Flow, _Pulse, _Rainbow, _Grow, _Speed;
            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 mpos : TEXCOORD0;
                float3 normal : TEXCOORD1;
                float3 view : TEXCOORD2;
            };
            float3 hue (float h)
            {
                return saturate(abs(frac(h + float3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0);
            }
            v2f vert (appdata v)
            {
                v2f o;
                float3 n = UnityObjectToWorldNormal(v.normal);
                float3 wp = mul(unity_ObjectToWorld, v.vertex).xyz + n * _Grow;
                o.pos = UnityWorldToClipPos(wp);
                o.mpos = v.vertex.xyz;
                o.normal = n;
                o.view = _WorldSpaceCameraPos - wp;
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                float t = _Time.y * _Speed;
                float fres = pow(1.0 - saturate(abs(dot(normalize(i.normal), normalize(i.view)))), 2.0);
                float h = i.mpos.y;
                float band = exp(-pow((frac(h * 0.55 - t * 0.35) - 0.5) * 9.0, 2.0));
                float f = 0.5 + 0.5 * sin(h * 26.0 - t * 5.0 + sin(i.mpos.x * 45.0 + i.mpos.z * 31.0 + t * 1.7) * 2.2);
                f = pow(f, 4.0);
                float pulse = 1.0 - _Pulse * (0.5 + 0.5 * sin(t * 3.2));
                float3 col = lerp(_Color.rgb, hue(h * 0.9 - t * 0.25), _Rainbow);
                float e = (fres * _Rim + band * _Sweep + f * _Flow * (0.35 + fres)) * pulse;
                // without bloom a bright glow would clip to white: let it close on its colour instead,
                // with only a little white at the very brightest
                float a = e * _Energy;
                float3 c = col * (1.0 - exp(-a * 1.1)) + pow(saturate(a * 0.12), 2.0) * 0.22;
                return fixed4(c, 1.0);
            }
            ENDCG
        }
    }
}
