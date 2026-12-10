using System;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// What the skills look like: particle bursts, rings on the ground, sword
    /// arcs, lightning and flying bolts, all made in code from four small
    /// textures painted at start-up.
    /// </summary>
    public static class Fx
    {
        static Texture2D dot, ring, streak, petal;
        static Mesh flat, arcMesh;
        static readonly List<Light> lights = new List<Light>();

        static Texture2D Paint(string name, Func<float, float, float> alpha)
        {
            const int n = 64;
            var px = new Color32[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                    px[y * n + x] = new Color32(255, 255, 255, (byte)(255f * Mathf.Clamp01(alpha((x + 0.5f) / n, (y + 0.5f) / n))));
            var t = new Texture2D(n, n, TextureFormat.RGBA32, true) { name = name, wrapMode = TextureWrapMode.Clamp };
            t.SetPixels32(px);
            t.Apply(true);
            return t;
        }

        static void Init()
        {
            if (dot != null) return;
            dot = Paint("fx_dot", (u, v) =>
            {
                float r = Mathf.Sqrt((u - 0.5f) * (u - 0.5f) + (v - 0.5f) * (v - 0.5f)) * 2f;
                return Mathf.Pow(Mathf.Clamp01(1f - r), 1.8f);
            });
            ring = Paint("fx_ring", (u, v) =>
            {
                float r = Mathf.Sqrt((u - 0.5f) * (u - 0.5f) + (v - 0.5f) * (v - 0.5f)) * 2f;
                float rim = Mathf.Clamp01(1f - Mathf.Abs(r - 0.84f) / 0.1f);
                float inner = Mathf.Clamp01(1f - Mathf.Abs(r - 0.55f) / 0.03f) * 0.5f;
                return r > 0.97f ? 0f : rim * rim + inner + Mathf.Clamp01(r) * 0.12f * Mathf.Clamp01((0.9f - r) * 8f);
            });
            // along u: a blade of light that swells and dies; across v: sharp at the outer edge
            streak = Paint("fx_streak", (u, v) => Mathf.Pow(Mathf.Sin(u * Mathf.PI), 0.7f) * Mathf.Pow(v, 2.2f) * Mathf.Clamp01((1f - v) * 14f));
            petal = Paint("fx_petal", (u, v) =>
            {
                float x = (u - 0.5f) * 2f, y = (v - 0.5f) * 2f;
                return Mathf.Clamp01((1f - (x * x * 3.2f + y * y)) * 3f);
            });
            flat = Shapes.Quad(1f);
        }

        public static Material Mat(Texture2D tex, Color c, bool additive = true)
        {
            Init();
            var m = new Material(G.Shader("JadeParticle")) { name = "fx" };
            m.mainTexture = tex ?? dot;
            m.SetColor("_Color", c);
            m.SetFloat("_Dst", additive ? 1f : 10f);
            return m;
        }

        /// <summary>Grows, fades and removes a simple effect, with its material.</summary>
        class Life : MonoBehaviour
        {
            public float Span = 0.4f, Grow = 1f, Spin, Rise;
            public Material Mat;
            public Transform Follow;
            public Vector3 Offset;
            Color start;
            Vector3 scale0;
            float age;

            void Start()
            {
                if (Mat != null) start = Mat.GetColor("_Color");
                scale0 = transform.localScale;
            }

            void Update()
            {
                age += Time.deltaTime;
                float t = Mathf.Clamp01(age / Span);
                if (Follow != null) transform.position = Follow.position + Offset;
                transform.localScale = scale0 * Mathf.Lerp(1f, Grow, 1f - (1f - t) * (1f - t));
                if (Spin != 0f) transform.Rotate(0f, Spin * Time.deltaTime, 0f, Space.World);
                if (Rise != 0f) transform.position += Vector3.up * Rise * Time.deltaTime;
                if (Mat != null)
                {
                    var c = start;
                    c.a *= 1f - t * t;
                    Mat.SetColor("_Color", c);
                }
                if (age >= Span) Destroy(gameObject);
            }

            void OnDestroy()
            {
                if (Mat != null) Destroy(Mat);
            }
        }

        /// <summary>A ring on the ground that spreads to `radius` and fades.</summary>
        public static void Ring(Vector3 pos, float radius, Color c, float life = 0.5f, float from = 0.25f, Transform follow = null, float spin = 0f)
        {
            Init();
            var m = Mat(ring, c);
            var go = Shapes.Object("FxRing", flat, m, null, G.OnGround(pos, 0.12f));
            go.transform.localScale = Vector3.one * radius * 2f * from;
            var l = go.AddComponent<Life>();
            l.Span = life;
            l.Grow = 1f / from;
            l.Mat = m;
            l.Spin = spin;
            if (follow != null)
            {
                l.Follow = follow;
                l.Offset = Vector3.up * 0.12f;
            }
        }

        /// <summary>A flat arc of light in front of `forward`, as a sword leaves it; `tilt` leans it.</summary>
        public static void Slash(Vector3 centre, Vector3 forward, float radius, float arcDegrees, Color c, float tilt = 0f, float life = 0.28f)
        {
            Init();
            if (arcMesh == null) arcMesh = Arc(1f, 0.45f, 24);
            var m = Mat(streak, c);
            var go = Shapes.Object("FxSlash", arcMesh, m, null, centre);
            forward.y = 0f;
            if (forward.sqrMagnitude < 0.001f) forward = Vector3.forward;
            go.transform.rotation = Quaternion.LookRotation(forward) * Quaternion.Euler(0f, 0f, tilt);
            go.transform.localScale = new Vector3(radius * arcDegrees / 180f, radius, radius);
            var l = go.AddComponent<Life>();
            l.Span = life;
            l.Grow = 1.25f;
            l.Mat = m;
        }

        /// <summary>A half ring from the left to the right through the front; uv.x runs along it, uv.y from the inside out.</summary>
        static Mesh Arc(float outer, float inner, int seg)
        {
            var v = new Vector3[(seg + 1) * 2];
            var uv = new Vector2[v.Length];
            var tri = new int[seg * 6];
            for (int i = 0; i <= seg; i++)
            {
                float a = Mathf.PI * i / seg;
                var d = new Vector3(-Mathf.Cos(a), 0f, Mathf.Sin(a));
                v[i * 2] = d * inner;
                v[i * 2 + 1] = d * outer;
                uv[i * 2] = new Vector2(i / (float)seg, 0f);
                uv[i * 2 + 1] = new Vector2(i / (float)seg, 1f);
                if (i == seg) break;
                int o = i * 6, a0 = i * 2;
                tri[o] = a0; tri[o + 1] = a0 + 1; tri[o + 2] = a0 + 2;
                tri[o + 3] = a0 + 1; tri[o + 4] = a0 + 3; tri[o + 5] = a0 + 2;
            }
            var m = new Mesh { name = "arc" };
            m.vertices = v;
            m.uv = uv;
            m.triangles = tri;
            m.RecalculateBounds();
            return m;
        }

        static ParticleSystem System(string name, Vector3 pos, Texture2D tex, Color c, bool additive, out GameObject go)
        {
            Init();
            go = new GameObject(name);
            go.SetActive(false);
            go.transform.position = pos;
            var ps = go.AddComponent<ParticleSystem>();
            var r = go.GetComponent<ParticleSystemRenderer>();
            var m = Mat(tex, Color.white, additive);
            r.sharedMaterial = m;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            go.AddComponent<Owned>().Mat = m;
            var main = ps.main;
            main.playOnAwake = true;
            main.loop = false;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.startColor = c;
            main.stopAction = ParticleSystemStopAction.Destroy;
            main.maxParticles = 400;
            var col = ps.colorOverLifetime;
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(0.8f, 0.5f), new GradientAlphaKey(0f, 1f) });
            col.color = g;
            var size = ps.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 1f, 1f, 0.25f));
            return ps;
        }

        class Owned : MonoBehaviour
        {
            public Material Mat;
            void OnDestroy()
            {
                if (Mat != null) Destroy(Mat);
            }
        }

        /// <summary>Sparks thrown out from a point.</summary>
        public static void Burst(Vector3 pos, Color c, int count = 18, float speed = 5f, float size = 0.22f, float life = 0.45f, float gravity = 0.6f, bool petals = false)
        {
            var ps = System("FxBurst", pos, petals ? petal : dot, c, !petals, out var go);
            var main = ps.main;
            main.duration = 0.2f;
            main.startLifetime = new ParticleSystem.MinMaxCurve(life * 0.6f, life);
            main.startSpeed = new ParticleSystem.MinMaxCurve(speed * 0.4f, speed);
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.6f, size * 1.2f);
            main.gravityModifier = gravity;
            main.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            var em = ps.emission;
            em.rateOverTime = 0f;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)count) });
            var sh = ps.shape;
            sh.shapeType = ParticleSystemShapeType.Sphere;
            sh.radius = 0.15f;
            go.SetActive(true);
        }

        /// <summary>Slow sparks rising out of a box under `parent`, for as long as the parent lives (a +10 weapon).</summary>
        public static GameObject Sparkles(Transform parent, Vector3 centre, Vector3 size, Color c)
        {
            var ps = System("FxSparkles", parent.position, dot, c, true, out var go);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = centre;
            go.transform.localRotation = Quaternion.identity;
            var main = ps.main;
            main.loop = true;
            main.duration = 1f;
            main.stopAction = ParticleSystemStopAction.None;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.7f, 1.1f);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.03f, 0.07f);
            main.maxParticles = 80;
            var em = ps.emission;
            em.rateOverTime = 36f;
            var sh = ps.shape;
            sh.shapeType = ParticleSystemShapeType.Box;
            sh.scale = size;
            var vel = ps.velocityOverLifetime;
            vel.enabled = true;
            vel.space = ParticleSystemSimulationSpace.World;
            vel.x = new ParticleSystem.MinMaxCurve(-0.06f, 0.06f);
            vel.y = new ParticleSystem.MinMaxCurve(0.08f, 0.3f);
            vel.z = new ParticleSystem.MinMaxCurve(-0.06f, 0.06f);
            go.SetActive(true);
            return go;
        }

        /// <summary>A column of rising light over a circle of ground for a time (fire, healing, an aura).</summary>
        public static GameObject Column(Vector3 pos, float radius, float height, Color c, float seconds, Transform follow = null, float rate = 60f, float size = 0.35f)
        {
            var ps = System("FxColumn", pos, dot, c, true, out var go);
            if (follow != null)
            {
                go.transform.SetParent(follow, false);
                go.transform.localPosition = Vector3.up * 0.1f;
            }
            go.transform.rotation = Quaternion.Euler(-90f, 0f, 0f);
            var main = ps.main;
            main.duration = seconds;
            float life = Mathf.Clamp(height / 4f, 0.4f, 1.2f);
            main.startLifetime = new ParticleSystem.MinMaxCurve(life * 0.6f, life);
            main.startSpeed = new ParticleSystem.MinMaxCurve(height / life * 0.5f, height / life);
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.5f, size * 1.3f);
            var em = ps.emission;
            em.rateOverTime = rate;
            var sh = ps.shape;
            sh.shapeType = ParticleSystemShapeType.Circle;
            sh.radius = radius;
            go.SetActive(true);
            return go;
        }

        /// <summary>A jagged line of lightning between two points, with a flash where it lands.</summary>
        public static void Bolt(Vector3 a, Vector3 b, Color c, float width = 0.22f, float life = 0.2f)
        {
            Init();
            var go = new GameObject("FxBolt");
            var lr = go.AddComponent<LineRenderer>();
            var m = Mat(dot, c * 1.6f);
            lr.sharedMaterial = m;
            lr.textureMode = LineTextureMode.Stretch;
            lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            lr.useWorldSpace = true;
            lr.numCapVertices = 2;
            var z = go.AddComponent<Zap>();
            z.A = a;
            z.B = b;
            z.Line = lr;
            z.Width = width;
            z.Span = life;
            z.Mat = m;
            Flash(b + Vector3.up * 0.5f, c, 7f, 3f, life + 0.15f);
            Burst(b, c, 10, 4f, 0.18f, 0.3f);
        }

        /// <summary>Lightning from the sky onto a point.</summary>
        public static void SkyBolt(Vector3 pos, Color c, float width = 0.4f)
        {
            Vector3 top = pos + new Vector3(UnityEngine.Random.Range(-2f, 2f), 16f, UnityEngine.Random.Range(-2f, 2f));
            Bolt(top, pos, c, width, 0.28f);
        }

        class Zap : MonoBehaviour
        {
            public Vector3 A, B;
            public LineRenderer Line;
            public float Width, Span;
            public Material Mat;
            float age, redraw;

            void Update()
            {
                age += Time.deltaTime;
                redraw -= Time.deltaTime;
                if (redraw <= 0f)
                {
                    redraw = 0.05f;
                    int n = Mathf.Clamp((int)((B - A).magnitude / 1.1f) + 2, 4, 16);
                    Line.positionCount = n;
                    Vector3 side = Vector3.Cross((B - A).normalized, Vector3.up);
                    if (side.sqrMagnitude < 0.01f) side = Vector3.right;
                    Vector3 up = Vector3.Cross(side, (B - A).normalized);
                    for (int i = 0; i < n; i++)
                    {
                        float t = i / (float)(n - 1);
                        float w = Mathf.Sin(t * Mathf.PI) * 0.7f;
                        Line.SetPosition(i, Vector3.Lerp(A, B, t) + side * UnityEngine.Random.Range(-w, w) + up * UnityEngine.Random.Range(-w, w));
                    }
                }
                float k = 1f - Mathf.Clamp01(age / Span);
                Line.startWidth = Line.endWidth = Width * (0.4f + 0.6f * k);
                if (age >= Span) Destroy(gameObject);
            }

            void OnDestroy()
            {
                if (Mat != null) Destroy(Mat);
            }
        }

        /// <summary>A short light. No more than four burn at once; a fifth takes the oldest one's place.</summary>
        public static void Flash(Vector3 pos, Color c, float range, float intensity, float life)
        {
            lights.RemoveAll(x => x == null);
            if (lights.Count >= 4)
            {
                UnityEngine.Object.Destroy(lights[0].gameObject);
                lights.RemoveAt(0);
            }
            var go = new GameObject("FxLight");
            go.transform.position = pos;
            var l = go.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = c;
            l.range = range;
            l.intensity = intensity;
            l.shadows = LightShadows.None;
            var f = go.AddComponent<Fade>();
            f.Light = l;
            f.Span = life;
            lights.Add(l);
        }

        class Fade : MonoBehaviour
        {
            public Light Light;
            public float Span;
            float age, start;
            void Start() => start = Light.intensity;
            void Update()
            {
                age += Time.deltaTime;
                Light.intensity = start * (1f - Mathf.Clamp01(age / Span));
                if (age >= Span) Destroy(gameObject);
            }
        }

        /// <summary>A ball of light that flies to a monster (or to where it stood) and then calls `arrive`.</summary>
        public static void Missile(Vector3 from, Monster target, float speed, Color c, float size, Action<Vector3> arrive)
        {
            var ps = System("FxMissile", from, dot, c, true, out var go);
            var main = ps.main;
            main.duration = 30f;
            main.loop = true;
            main.stopAction = ParticleSystemStopAction.None;
            main.startLifetime = 0.3f;
            main.startSpeed = 0.2f;
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.5f, size);
            var em = ps.emission;
            em.rateOverTime = 90f;
            var sh = ps.shape;
            sh.shapeType = ParticleSystemShapeType.Sphere;
            sh.radius = size * 0.2f;
            var m = go.AddComponent<Fly>();
            m.Target = target;
            m.To = target != null ? target.transform.position + Vector3.up * target.Height * 0.6f : from;
            m.Speed = speed;
            m.Arrive = arrive;
            m.Colour = c;
            go.SetActive(true);
        }

        class Fly : MonoBehaviour
        {
            public Monster Target;
            public Vector3 To;
            public float Speed;
            public Action<Vector3> Arrive;
            public Color Colour;
            float age;

            void Update()
            {
                age += Time.deltaTime;
                if (Target != null && Target.Alive) To = Target.transform.position + Vector3.up * Target.Height * 0.6f;
                Vector3 d = To - transform.position;
                float step = Speed * Time.deltaTime;
                if (d.magnitude <= step || age > 4f)
                {
                    transform.position = To;
                    Burst(To, Colour, 14, 5f, 0.2f, 0.35f);
                    Flash(To, Colour, 6f, 2.5f, 0.25f);
                    var call = Arrive;
                    Arrive = null;
                    call?.Invoke(To);
                    Destroy(gameObject);
                    return;
                }
                transform.position += d.normalized * step;
            }
        }

        /// <summary>A straight streak left behind by a dash.</summary>
        public static void Streak(Vector3 a, Vector3 b, Color c, float width = 0.5f, float life = 0.3f)
        {
            Init();
            var go = new GameObject("FxStreak");
            var lr = go.AddComponent<LineRenderer>();
            var m = Mat(dot, c);
            lr.sharedMaterial = m;
            lr.textureMode = LineTextureMode.Stretch;
            lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            lr.positionCount = 2;
            lr.SetPosition(0, a + Vector3.up);
            lr.SetPosition(1, b + Vector3.up);
            lr.startWidth = width * 0.3f;
            lr.endWidth = width;
            var l = go.AddComponent<Life>();
            l.Span = life;
            l.Mat = m;
        }

        public static void Shake(float metres, float seconds)
        {
            if (CameraRig.I != null) CameraRig.I.Shake(metres, seconds);
        }
    }
}
