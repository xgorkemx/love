// Rivers, the lake and the canals: two layers of small waves drifting across
// each other, the sky mirrored more the flatter the eye looks along the water,
// the sun's glitter, the bed showing through the shallows and a line of foam
// where the water meets the bank (from the depth of what lies behind it).
// With a mirror picture (Reflections, level 2) the world above the water is
// seen upside down in it instead of the sky alone.
Shader "Jade/Water"
{
    Properties
    {
        _Waves ("Wave normals", 2D) = "bump" {}
        _Shallow ("Shallow colour", Color) = (0.20, 0.42, 0.40, 1)
        _Deep ("Deep colour", Color) = (0.03, 0.12, 0.17, 1)
        _Clear ("Depth at which the bed is lost (m)", Float) = 1.0
        _Scale ("Wave size (repeats per metre)", Float) = 0.11
        _Speed ("Wave speed", Float) = 0.035
        _Strength ("Wave height", Float) = 0.55
        _UseDepth ("Depth texture present", Float) = 1
        _ReflTex ("Mirror picture", 2D) = "black" {}
        _ReflOn ("Mirror picture present", Float) = 0
        _ReflRipple ("How far the waves bend the mirror", Float) = 0.035
    }
    SubShader
    {
        Tags { "Queue" = "Transparent-10" "RenderType" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Tags { "LightMode" = "ForwardBase" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma target 3.0
            #include "UnityCG.cginc"
            #include "Lighting.cginc"

            sampler2D _Waves;
            sampler2D_float _CameraDepthTexture;
            sampler2D _ReflTex;
            float _ReflOn, _ReflRipple;
            fixed4 _Shallow, _Deep;
            float _Clear, _Scale, _Speed, _Strength, _UseDepth;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 world : TEXCOORD0;
                float4 screen : TEXCOORD1;
                UNITY_FOG_COORDS(2)
            };

            v2f vert (appdata_base v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.screen = ComputeScreenPos(o.pos);
                COMPUTE_EYEDEPTH(o.screen.z);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            float3 Wave (float2 uv)
            {
                float3 n = tex2D(_Waves, uv).xyz * 2.0 - 1.0;
                return n;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                float3 V = normalize(_WorldSpaceCameraPos - i.world);
                float dist = distance(_WorldSpaceCameraPos, i.world);
                float t = _Time.y * _Speed;
                float2 p = i.world.xz * _Scale;
                float3 n1 = Wave(p + float2(t, t * 0.6));
                float3 n2 = Wave(p * 1.9 + float2(-t * 1.3, t * 0.9) + 0.31);
                float3 n3 = Wave(p * 0.27 + float2(t * 0.4, -t * 0.3));
                // small waves flatten out far away, where they would only glitter
                float calm = lerp(1.0, 0.25, saturate(dist / 260.0));
                float2 slope = (n1.xy + n2.xy * 0.6 + n3.xy * 0.8) * _Strength * calm;
                float3 N = normalize(float3(slope.x, 1.0, slope.y));

                // how much water lies between the eye and the bed
                float depth = _Clear;
                if (_UseDepth > 0.5)
                {
                    float2 suv = i.screen.xy / i.screen.w;
                    float scene = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE(_CameraDepthTexture, suv));
                    depth = max(0.0, scene - i.screen.z);
                    depth *= saturate(V.y + 0.25);          // along the eye's line, not straight down
                }
                float thick = 1.0 - exp(-depth / max(_Clear, 0.05) * 2.2);

                float3 L = normalize(_WorldSpaceLightPos0.xyz);
                float day = saturate(L.y * 2.0 + 0.2);
                float3 body = lerp(_Shallow.rgb, _Deep.rgb, thick) * (0.35 + 0.65 * day) * (_LightColor0.rgb * 0.6 + unity_AmbientSky.rgb * 0.7);

                float fres = 0.02 + 0.98 * pow(1.0 - saturate(dot(N, V)), 5.0);
                float3 R = reflect(-V, N);
                R.y = abs(R.y) + 0.02;
                float4 env = UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0, normalize(R), 0.0);
                float3 sky = DecodeHDR(env, unity_SpecCube0_HDR);
                if (_ReflOn > 0.5)
                {
                    // the mirror picture is drawn with this eye's projection: read it where this
                    // pixel lies on the screen, moved a little by the slope of the waves
                    float2 muv = i.screen.xy / i.screen.w + N.xz * _ReflRipple * calm;
                    float3 mirror = tex2D(_ReflTex, muv).rgb;
                    sky = mirror;
                }

                float3 H = normalize(L + V);
                // the sun's glitter: sharp points, not a sheet (near the eye the waves are
                // big on the screen and a broad, strong lobe burnt a white patch)
                float glint = pow(saturate(dot(N, H)), 520.0) * 2.4 * day;

                float3 c = lerp(body, sky, fres) + _LightColor0.rgb * glint;
                // and nothing brighter than a little above a sunlit wall: the rest rolls off, the hue kept
                float m = max(c.r, max(c.g, c.b));
                if (m > 1.15)
                {
                    float over = m - 1.15;
                    c *= (1.15 + over / (1.0 + over / 0.55)) / m;
                }
                float a = lerp(0.50, 0.97, thick);
                a = max(a, fres);

                // foam along the bank
                if (_UseDepth > 0.5)
                {
                    float edge = 1.0 - saturate(depth / 0.11);
                    float foam = edge * saturate(n1.x * 1.5 + n2.y * 1.5 + 0.25 + edge * 0.5);
                    c = lerp(c, float3(0.86, 0.90, 0.90) * (0.4 + 0.6 * day), foam * 0.6);
                    a = lerp(a, 0.85, foam) * saturate(depth / 0.04);
                }
                fixed4 o = fixed4(c, a);
                UNITY_APPLY_FOG(i.fogCoord, o);
                return o;
            }
            ENDCG
        }
    }
    FallBack Off
}
