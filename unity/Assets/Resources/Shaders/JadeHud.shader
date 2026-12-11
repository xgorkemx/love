// The painted parts of the status frame (StatusUi.cs), drawn into small
// textures the HUD then shows: 0 a resource bar (groove, a trail of what was
// just lost, a two-tone fill with a glass highlight, notches, a moving sheen,
// a pulse when low), 1 the forged ring round the portrait (bevel, gold inlay,
// rivets, a flash on a new level), 2 the iron plate behind the bars, 3 the
// clock hand over a strengthening's sign (the part that has run out is dark).
// The Godot client's shaders/ui/*.gdshader, written again for this renderer.
// Colours are worked out as they should look and turned to linear at the end
// (the textures are sRGB).
Shader "Jade/Hud"
{
    Properties
    {
        _Mode ("Mode", Float) = 0
        _Value ("Value", Range(0, 1)) = 1
        _Trail ("Trail", Range(0, 1)) = 1
        _Top ("Top", Color) = (0.95, 0.3, 0.22, 1)
        _Bottom ("Bottom", Color) = (0.45, 0.05, 0.04, 1)
        _TrailCol ("Trail colour", Color) = (0.95, 0.85, 0.55, 1)
        _Segments ("Segments", Float) = 10
        _Low ("Low pulse", Float) = 0
        _Px ("Size", Vector) = (190, 16, 0, 0)
        _Glow ("Glow", Float) = 0
        _Inner ("Inner radius", Float) = 0.39
        _Corner ("Corner", Float) = 10
        _T ("Time", Float) = 0
    }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always Blend Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"

            float _Mode, _Value, _Trail, _Segments, _Low, _Glow, _Inner, _Corner, _T;
            fixed4 _Top, _Bottom, _TrailCol;
            float4 _Px;

            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };

            v2f vert(appdata_img v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord;
                return o;
            }

            float hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            float noise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(hash(i), hash(i + float2(1, 0)), f.x), lerp(hash(i + float2(0, 1)), hash(i + float2(1, 1)), f.x), f.y);
            }

            float4 Bar(float2 uv)
            {
                float2 px = _Px.xy;
                float2 p = uv * px;
                float edge = min(min(p.x, px.x - p.x), min(p.y, px.y - p.y));
                float3 col = lerp(float3(0.02, 0.02, 0.025), float3(0.08, 0.075, 0.07), uv.y);
                col *= 0.6 + 0.4 * smoothstep(0.0, 3.0, edge);
                if (uv.x < _Trail && uv.x >= _Value) col = _TrailCol.rgb * lerp(0.95, 0.6, uv.y);
                if (uv.x < _Value)
                {
                    float3 f = lerp(_Top.rgb, _Bottom.rgb, smoothstep(0.0, 1.0, uv.y));
                    f += 0.35 * (1.0 - smoothstep(0.08, 0.5, uv.y)) * smoothstep(0.0, 0.08, uv.y);
                    float s = frac(_T * 0.18) * 1.6 - 0.3;
                    f += 0.25 * (1.0 - smoothstep(0.0, 0.06, abs(uv.x - s - (uv.y - 0.5) * 0.08)));
                    f += 0.5 * (1.0 - smoothstep(0.0, 2.0, abs(p.x - _Value * px.x)));
                    f *= 1.0 + _Low * (0.35 + 0.35 * sin(_T * 8.0));
                    col = f;
                }
                float seg = abs(frac(uv.x * _Segments + 0.5) - 0.5) * px.x / max(_Segments, 1.0);
                col *= 1.0 - (1.0 - smoothstep(0.0, 0.8, seg)) * 0.35;
                col *= 0.55 + 0.45 * smoothstep(0.0, 2.5, edge);
                float frame = 1.0 - smoothstep(0.0, 1.0, edge);
                col = lerp(col, float3(0.55, 0.45, 0.28), frame * 0.85);
                return float4(col, 1.0);
            }

            float4 Ring(float2 uv, float aa)
            {
                float3 metal = float3(0.46, 0.44, 0.42), gold = float3(0.86, 0.66, 0.3);
                float2 d = uv - 0.5;
                float r = length(d);
                float a = atan2(d.y, d.x);
                float outerMask = 1.0 - smoothstep(0.5 - aa, 0.5, r);
                float innerMask = smoothstep(_Inner - aa, _Inner, r);
                float ring = outerMask * innerMask;
                float t = saturate((r - _Inner) / (0.5 - _Inner));
                float2 n2 = normalize(d + 1e-5);
                float profile = sin(t * 3.14159);
                float facing = dot(n2, normalize(float2(-0.7, -0.7)));
                float lit = 0.55 + 0.45 * facing * (1.0 - 2.0 * t) + 0.25 * profile;
                float grain = hash(floor(float2(a * 60.0, t * 8.0))) * 0.12 + hash(uv * 400.0) * 0.05;
                float3 col = metal * (lit + grain);
                col += pow(max(0.0, facing), 18.0) * profile * 0.55;
                float inlay = 1.0 - smoothstep(0.0, 0.07, abs(t - 0.52));
                col = lerp(col, gold * (0.75 + 0.5 * max(0.0, facing)), inlay * 0.9);
                for (int i = 0; i < 4; i++)
                {
                    float ang = 0.785 + i * 1.5708;
                    float2 c = float2(cos(ang), sin(ang)) * lerp(_Inner, 0.5, 0.52);
                    float rd = length(d - c);
                    float rv = 1.0 - smoothstep(0.022, 0.03, rd);
                    float rl = dot(normalize(d - c + 1e-5), float2(-0.7, -0.7));
                    col = lerp(col, gold * (0.6 + 0.6 * rl) + 0.25 * pow(max(rl, 0.0), 6.0), rv);
                }
                col *= 0.55 + 0.45 * smoothstep(0.0, 0.12, t) * smoothstep(1.0, 0.86, t);
                col += gold * _Glow * 0.8;
                // the lip's shadow on the picture inside
                float shadow = (1.0 - innerMask) * smoothstep(_Inner - 0.06, _Inner, r) * 0.65;
                float alpha = max(ring, shadow);
                col = lerp(float3(0, 0, 0), col, ring / max(alpha, 1e-4));
                return float4(max(col, 0.0), alpha);
            }

            float sdPlate(float2 p, float2 h, float c)
            {
                float2 q = abs(p) - h;
                float box = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
                float clipd = (abs(p.x) + abs(p.y) - (h.x + h.y - c)) * 0.7071;
                return max(box, clipd);
            }

            float4 Plate(float2 uv)
            {
                float3 iron = float3(0.13, 0.12, 0.115), trim = float3(0.78, 0.6, 0.28);
                float2 px = _Px.xy;
                float2 p = (uv - 0.5) * px;
                float inside = -sdPlate(p, px * 0.5 - 1.0, _Corner);
                float g = noise(float2(p.x * 0.05, p.y * 1.6)) * 0.5 + noise(p * 0.3) * 0.15;
                float3 col = iron * (0.85 + g * 0.5);
                col *= lerp(1.15, 0.8, uv.y);
                float bevel = 1.0 - smoothstep(0.0, 5.0, inside);
                float2 dir = normalize(p + 1e-4);
                float l = dot(dir, normalize(float2(-0.4, -1.0)));
                col += float3(0.28, 0.25, 0.2) * bevel * max(l, 0.0);
                col *= 1.0 - bevel * max(-l, 0.0) * 0.5;
                float tl = 1.0 - smoothstep(0.0, 1.0, abs(inside - 6.0));
                col = lerp(col, trim * (0.8 + 0.4 * max(l, 0.0)), tl * 0.85);
                col *= smoothstep(0.0, 1.5, inside) * 0.6 + 0.4;
                return float4(col, 0.94 * smoothstep(-0.5, 0.5, inside));
            }

            // the clock hand: what has run out of the time is dark, from the top, clockwise
            float4 Clock(float2 uv)
            {
                float2 d = uv - 0.5;
                float turn = frac(atan2(d.x, -d.y) / 6.28318 + 1.0);     // 0 at the top, clockwise
                float gone = 1.0 - _Value;
                float dark = step(turn, gone) * step(0.001, gone);
                // a bright line at the hand, and a soft edge all round when little is left
                float hand = (1.0 - smoothstep(0.0, 0.012, abs(turn - gone))) * step(0.001, gone) * step(gone, 0.999);
                float3 col = lerp(float3(0, 0, 0), _Top.rgb, hand);
                float alpha = max(dark * 0.62, hand * 0.9);
                float2 e = abs(d) * 2.0;
                float rim = smoothstep(0.78, 1.0, max(e.x, e.y)) * _Low * (0.5 + 0.5 * sin(_T * 7.0));
                col = lerp(col, _Top.rgb, rim);
                alpha = max(alpha, rim * 0.8);
                return float4(col, alpha);
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 uv = float2(i.uv.x, 1.0 - i.uv.y);        // downwards, as the frame is drawn
                float aa = fwidth(length(uv - 0.5)) * 1.2;          // outside the branches: a derivative
                float4 c;
                if (_Mode < 0.5) c = Bar(uv);
                else if (_Mode < 1.5) c = Ring(uv, aa);
                else if (_Mode < 2.5) c = Plate(uv);
                else c = Clock(uv);
                c.rgb = GammaToLinearSpace(saturate(c.rgb));
                return c;
            }
            ENDCG
        }
    }
}
