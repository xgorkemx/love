// Valley mist: soft bands of white standing in the hollows of the mountains,
// like the mist of an ink painting. Every card turns about the vertical to
// face the camera in the vertex shader (its centre rides in the vertex, its
// corner in uv, its size in uv2), drifts slowly, fades where it meets the
// ground (depth texture), near the camera and into the fog. No texture: the
// band is drawn from its uv, as in the Godot client (wilds.gd).
Shader "Jade/Mist"
{
    Properties
    {
        _Color ("Tint", Color) = (0.86, 0.89, 0.92, 1)
        _Fade ("Near fade from, to; ground fade (m)", Vector) = (35, 110, 10, 0)
    }
    SubShader
    {
        Tags { "Queue" = "Transparent-5" "RenderType" = "Transparent" "IgnoreProjector" = "True" "DisableBatching" = "True" "PreviewType" = "Plane" }
        Blend SrcAlpha OneMinusSrcAlpha
        ZWrite Off
        Cull Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            fixed4 _Color;
            float4 _Fade;
            UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
            struct appdata
            {
                float4 vertex : POSITION;      // the card's centre (world, the object sits at the origin)
                float4 color : COLOR;          // r: drift phase, a: opacity
                float2 uv : TEXCOORD0;         // the corner
                float2 size : TEXCOORD1;       // width, height (m)
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float a : TEXCOORD1;
                float4 scr : TEXCOORD2;
                float dist : TEXCOORD3;
                UNITY_FOG_COORDS(4)
            };
            v2f vert (appdata v)
            {
                v2f o;
                float3 c = mul(unity_ObjectToWorld, v.vertex).xyz;
                float ph = v.color.r * 6.2831853;
                float t = _Time.y;
                c += float3(sin(t * 0.021 + ph) * 7.0, sin(t * 0.05 + ph * 2.0) * 0.8, cos(t * 0.017 + ph) * 5.0);
                float3 view = c - _WorldSpaceCameraPos;
                view.y = 0.0;
                float3 right = normalize(cross(float3(0, 1, 0), view) + float3(1e-4, 0, 0));
                float3 w = c + right * (v.uv.x - 0.5) * v.size.x + float3(0, 1, 0) * (v.uv.y - 0.5) * v.size.y;
                o.pos = mul(UNITY_MATRIX_VP, float4(w, 1.0));
                o.uv = v.uv;
                o.a = v.color.a;
                o.scr = ComputeScreenPos(o.pos);
                o.scr.z = -mul(UNITY_MATRIX_V, float4(w, 1.0)).z;
                o.dist = distance(w, _WorldSpaceCameraPos);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                float u = i.uv.x;
                float v = 1.0 - i.uv.y;                       // 0 at the top, as the Godot texture
                float dy = (v - 0.6) / (v < 0.6 ? 0.26 : 0.2);
                float dx = (u - 0.5) / 0.3;
                float band = exp(-dy * dy) * exp(-(dx * dx) * (dx * dx));
                band *= 0.85 + 0.15 * sin(u * 23.0 + v * 7.0) * sin(u * 9.0 - v * 13.0);
                float scene = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_PROJ(_CameraDepthTexture, UNITY_PROJ_COORD(i.scr)));
                float ground = saturate((scene - i.scr.z) / _Fade.z);
                float nearf = saturate((i.dist - _Fade.x) / (_Fade.y - _Fade.x));
                fixed4 col = fixed4(_Color.rgb, saturate(band * i.a * ground * nearf * _Color.a));
                UNITY_APPLY_FOG(i.fogCoord, col);
                return col;
            }
            ENDCG
        }
    }
}
