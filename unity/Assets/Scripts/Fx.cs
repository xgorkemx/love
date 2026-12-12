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
        public static GameObject Sparkles(Transform parent, Vector3 centre, Vector3 size, Color c, float rate = 36f, float grain = 1f)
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
            main.startSize = new ParticleSystem.MinMaxCurve(0.03f * grain, 0.07f * grain);
            main.maxParticles = 120;
            var em = ps.emission;
            em.rateOverTime = rate;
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

        // ------------------------------------------------------------ the burning hand

        static Texture2D flame, glint;

        static void InitGrasp()
        {
            Init();
            if (flame != null) return;
            // a tongue of flame: wide low down, drawn out to a point, its sides licking
            flame = Paint("fx_flame", (u, v) =>
            {
                float x = (u - 0.5f) * 2f;
                float lick = 1f + 0.16f * Mathf.Sin(v * 11f + x * 5f) + 0.1f * Mathf.Sin(v * 23f - x * 9f);
                float wide = 1.75f * Mathf.Sqrt(Mathf.Clamp01(v)) * Mathf.Pow(Mathf.Clamp01(1f - v), 0.8f) * lick;
                if (wide <= 0.001f) return 0f;
                float a = Mathf.Clamp01(1f - Mathf.Abs(x) / wide);
                return Mathf.Pow(a, 1.4f) * Mathf.Clamp01(v * 7f);
            });
            // a point of light with four rays (a crystal of ice catching the light)
            glint = Paint("fx_glint", (u, v) =>
            {
                float x = Mathf.Abs(u - 0.5f) * 2f, y = Mathf.Abs(v - 0.5f) * 2f;
                float rays = Mathf.Clamp01(1f - (Mathf.Sqrt(x) + Mathf.Sqrt(y)));
                float core = Mathf.Clamp01(1f - Mathf.Sqrt(x * x + y * y) * 3.2f);
                return Mathf.Clamp01(rays * rays * 3f + core);
            });
        }

        static ParticleSystem Loop(Transform root, string name, Texture2D tex, bool additive, float rate, float lifeMin, float lifeMax, float sizeMin, float sizeMax, float radius = 0.05f)
        {
            var ps = System(name, root.position, tex, Color.white, additive, out var go);
            go.transform.SetParent(root, false);
            go.transform.localPosition = Vector3.zero;
            var main = ps.main;
            main.loop = true;
            main.duration = 1f;
            main.stopAction = ParticleSystemStopAction.None;
            main.startLifetime = new ParticleSystem.MinMaxCurve(lifeMin, lifeMax);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(sizeMin, sizeMax);
            main.maxParticles = 160;
            var em = ps.emission;
            em.rateOverTime = rate;
            var sh = ps.shape;
            sh.shapeType = ParticleSystemShapeType.Sphere;
            sh.radius = radius;
            return ps;
        }

        static void Colours(ParticleSystem ps, Color[] cols, float[] alphas)
        {
            var ck = new GradientColorKey[cols.Length];
            for (int i = 0; i < cols.Length; i++) ck[i] = new GradientColorKey(cols[i], cols.Length == 1 ? 0f : i / (float)(cols.Length - 1));
            var ak = new GradientAlphaKey[alphas.Length];
            for (int i = 0; i < alphas.Length; i++) ak[i] = new GradientAlphaKey(alphas[i], alphas.Length == 1 ? 0f : i / (float)(alphas.Length - 1));
            var g = new Gradient();
            g.SetKeys(ck, ak);
            var col = ps.colorOverLifetime;
            col.enabled = true;
            col.color = g;
        }

        static void Drift(ParticleSystem ps, float across, float yMin, float yMax)
        {
            var vel = ps.velocityOverLifetime;
            vel.enabled = true;
            vel.space = ParticleSystemSimulationSpace.World;
            vel.x = new ParticleSystem.MinMaxCurve(-across, across);
            vel.y = new ParticleSystem.MinMaxCurve(yMin, yMax);
            vel.z = new ParticleSystem.MinMaxCurve(-across, across);
        }

        static void Wander(ParticleSystem ps, float strength, float frequency)
        {
            var n = ps.noise;
            n.enabled = true;
            n.strength = strength;
            n.frequency = frequency;
            n.scrollSpeed = 0.9f;
        }

        static void Swell(ParticleSystem ps, float from, float mid, float to)
        {
            var size = ps.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, from), new Keyframe(0.3f, mid), new Keyframe(1f, to)));
        }

        /// <summary>
        /// The weapon hand alight with an element for `seconds`: fire (tongues
        /// of flame, embers, a little smoke, a light that flickers), cold (mist
        /// that sinks, crystals that glint) or lightning (arcs that jump about
        /// the fist and along the weapon, sparks). It sits on the fist and runs
        /// a little way along what the fist holds; what it sheds is left behind
        /// in the air as the hand moves.
        /// </summary>
        public static GameObject Grasp(Transform hand, Vector3 offset, string element, Color c, float seconds)
        {
            InitGrasp();
            var root = new GameObject("FxGrasp");
            root.transform.position = hand.position + offset;
            var g = root.AddComponent<GraspFx>();
            g.Hand = hand;
            g.Offset = offset;
            g.Element = element;
            g.Span = seconds;
            var along = new GameObject("Along");
            along.transform.SetParent(root.transform, false);
            g.Along = along.transform;
            var hot = Color.Lerp(c, Color.white, 0.75f);
            if (element == "cold")
            {
                // breath of frost sinking from the fist
                var mist = Loop(root.transform, "Mist", dot, false, 26f, 1f, 1.7f, 0.2f, 0.38f, 0.08f);
                Colours(mist, new[] { new Color(0.9f, 0.97f, 1f), new Color(0.72f, 0.88f, 1f) }, new[] { 0f, 0.5f, 0.3f, 0f });
                Drift(mist, 0.1f, -0.42f, -0.12f);
                Wander(mist, 0.12f, 1.2f);
                Swell(mist, 0.5f, 1f, 1.8f);
                var ice = Loop(root.transform, "Ice", glint, true, 20f, 0.35f, 0.7f, 0.09f, 0.2f, 0.14f);
                Colours(ice, new[] { Color.white, hot }, new[] { 0f, 1f, 0f });
                var im = ice.main;
                im.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 0.5f);
                var core = Loop(root.transform, "Core", dot, true, 10f, 0.35f, 0.6f, 0.3f, 0.42f, 0.02f);
                Colours(core, new[] { hot, c }, new[] { 0f, 0.5f, 0f });
                // rime on what the hand holds, and its cold breath falling from it
                var shed = Loop(along.transform, "Rime", glint, true, 24f, 0.35f, 0.8f, 0.06f, 0.13f);
                Colours(shed, new[] { Color.white, hot }, new[] { 0f, 0.95f, 0f });
                Drift(shed, 0.04f, -0.3f, -0.05f);
                var breath = Loop(along.transform, "Breath", dot, false, 12f, 0.8f, 1.3f, 0.12f, 0.2f);
                Colours(breath, new[] { new Color(0.9f, 0.97f, 1f), new Color(0.72f, 0.88f, 1f) }, new[] { 0f, 0.34f, 0.2f, 0f });
                Drift(breath, 0.06f, -0.36f, -0.1f);
                Swell(breath, 0.5f, 1f, 1.7f);
                g.Sheds = new[] { shed, breath };
            }
            else if (element == "lightning")
            {
                // a charge that stays on the fist, and its flashes
                var halo = Loop(root.transform, "Halo", dot, true, 8f, 0.35f, 0.55f, 0.3f, 0.42f, 0.02f);
                Colours(halo, new[] { hot, c }, new[] { 0f, 0.34f, 0f });
                var core = Loop(root.transform, "Core", dot, true, 16f, 0.1f, 0.22f, 0.22f, 0.4f, 0.02f);
                Colours(core, new[] { Color.white, hot }, new[] { 0.75f, 0f });
                var sparks = Loop(root.transform, "Sparks", dot, true, 26f, 0.2f, 0.45f, 0.03f, 0.06f, 0.05f);
                Colours(sparks, new[] { Color.white, hot, c }, new[] { 1f, 0.8f, 0f });
                var sm = sparks.main;
                sm.startSpeed = new ParticleSystem.MinMaxCurve(0.8f, 2.6f);
                sm.gravityModifier = 0.9f;
                var shed = Loop(along.transform, "Crawl", glint, true, 22f, 0.1f, 0.24f, 0.07f, 0.16f);
                Colours(shed, new[] { Color.white, hot }, new[] { 0.95f, 0f });
                var cm = shed.main;
                cm.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 0.5f);
                g.Sheds = new[] { shed };
                // the arcs themselves
                g.ArcMat = Mat(dot, Color.Lerp(c, Color.white, 0.6f) * 3f);
                g.Arcs = new LineRenderer[7];
                for (int i = 0; i < g.Arcs.Length; i++)
                {
                    var a = new GameObject("Arc" + i);
                    a.transform.SetParent(root.transform, false);
                    var lr = a.AddComponent<LineRenderer>();
                    lr.sharedMaterial = g.ArcMat;
                    lr.textureMode = LineTextureMode.Stretch;
                    lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    lr.receiveShadows = false;
                    lr.useWorldSpace = true;
                    lr.positionCount = 9;
                    lr.numCapVertices = 1;
                    lr.widthCurve = new AnimationCurve(new Keyframe(0f, 1f), new Keyframe(1f, 0.25f));
                    g.Arcs[i] = lr;
                }
            }
            else
            {
                // tongues of flame: white-yellow at the root, orange, then a dull red that thins out
                var fire = Loop(root.transform, "Flame", flame, true, 42f, 0.35f, 0.7f, 0.2f, 0.4f, 0.055f);
                Colours(fire, new[] { new Color(1f, 0.97f, 0.78f), new Color(1f, 0.74f, 0.22f), new Color(1f, 0.4f, 0.07f), new Color(0.55f, 0.09f, 0.02f) }, new[] { 0f, 0.95f, 0.6f, 0f });
                Drift(fire, 0.08f, 0.6f, 1.3f);
                Wander(fire, 0.16f, 2.2f);
                Swell(fire, 0.55f, 1f, 0.22f);
                var fm = fire.main;
                fm.startRotation = new ParticleSystem.MinMaxCurve(-0.35f, 0.35f);
                var core = Loop(root.transform, "Core", dot, true, 12f, 0.25f, 0.4f, 0.26f, 0.38f, 0.02f);
                Colours(core, new[] { new Color(1f, 0.9f, 0.6f), new Color(1f, 0.5f, 0.1f) }, new[] { 0f, 0.6f, 0f });
                var embers = Loop(root.transform, "Embers", dot, true, 16f, 0.7f, 1.4f, 0.022f, 0.05f, 0.08f);
                Colours(embers, new[] { new Color(1f, 0.85f, 0.4f), new Color(1f, 0.4f, 0.08f), new Color(0.6f, 0.1f, 0.02f) }, new[] { 1f, 0.9f, 0f });
                Drift(embers, 0.15f, 0.7f, 1.7f);
                Wander(embers, 0.55f, 1.6f);
                var smoke = Loop(root.transform, "Smoke", dot, false, 5f, 0.9f, 1.5f, 0.16f, 0.28f, 0.04f);
                Colours(smoke, new[] { new Color(0.16f, 0.12f, 0.1f), new Color(0.08f, 0.07f, 0.07f) }, new[] { 0f, 0.16f, 0.1f, 0f });
                Drift(smoke, 0.08f, 0.8f, 1.3f);
                Wander(smoke, 0.2f, 1f);
                Swell(smoke, 0.5f, 1f, 2f);
                var shed = Loop(along.transform, "Lick", flame, true, 40f, 0.28f, 0.52f, 0.13f, 0.26f);
                Colours(shed, new[] { new Color(1f, 0.9f, 0.6f), new Color(1f, 0.55f, 0.12f), new Color(0.6f, 0.1f, 0.02f) }, new[] { 0f, 0.8f, 0.45f, 0f });
                Drift(shed, 0.05f, 0.45f, 1f);
                Wander(shed, 0.14f, 2.4f);
                var lm = shed.main;
                lm.startRotation = new ParticleSystem.MinMaxCurve(-0.35f, 0.35f);
                var trail = Loop(along.transform, "Trail", dot, true, 12f, 0.6f, 1.1f, 0.02f, 0.045f);
                Colours(trail, new[] { new Color(1f, 0.85f, 0.4f), new Color(1f, 0.4f, 0.08f), new Color(0.6f, 0.1f, 0.02f) }, new[] { 1f, 0.9f, 0f });
                Drift(trail, 0.12f, 0.5f, 1.4f);
                Wander(trail, 0.5f, 1.6f);
                g.Sheds = new[] { shed, trail };
            }
            // the element running over the weapon itself
            g.Shell = new Material(G.Shader("JadeEnhance")) { name = "imbue " + element };
            g.Shell.SetColor("_Color", element == "fire" ? new Color(1f, 0.5f, 0.12f) : Color.Lerp(c, Color.white, element == "cold" ? 0.12f : 0.2f));
            g.Shell.SetFloat("_Rim", element == "cold" ? 1.25f : 0.9f);
            g.Shell.SetFloat("_Sweep", element == "lightning" ? 0.9f : 0.35f);
            g.Shell.SetFloat("_Flow", element == "cold" ? 0.55f : 1.15f);
            g.Shell.SetFloat("_Pulse", element == "cold" ? 0.15f : 0.3f);
            g.Shell.SetFloat("_Rainbow", 0f);
            g.Shell.SetFloat("_Grow", 0.006f);
            g.Shell.SetFloat("_Speed", element == "lightning" ? 3.4f : element == "cold" ? 0.7f : 1.9f);
            g.Shell.SetFloat("_Energy", 0f);
            // its light on the arm and the ground
            var lg = new GameObject("Glow");
            lg.transform.SetParent(root.transform, false);
            lg.transform.localPosition = Vector3.up * 0.12f;
            var l = lg.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = Color.Lerp(c, Color.white, 0.25f);
            l.range = 3.4f;
            l.intensity = 1.5f;
            l.shadows = LightShadows.None;
            g.Glow = l;
            foreach (var ps in root.GetComponentsInChildren<ParticleSystem>(true)) ps.gameObject.SetActive(true);
            // it takes: a puff and a flash as the hand lights
            Burst(root.transform.position, hot, 22, 3f, 0.16f, 0.4f, 0f);
            Flash(root.transform.position, c, 5f, 2.5f, 0.35f);
            return root;
        }

        /// <summary>Keeps a burning hand on the fist and along the weapon, flickers its light, redraws its arcs.</summary>
        public class GraspFx : MonoBehaviour
        {
            public Transform Hand, Along;
            public Vector3 Offset;
            public string Element = "";
            public float Span = 10f;
            public Light Glow;
            public ParticleSystem[] Sheds;
            public Material Shell;
            readonly List<GameObject> shells = new List<GameObject>();
            GameObject shellOn;
            Transform blade;
            Vector3 bladeMid;
            Quaternion bladeTurn = Quaternion.identity;
            float bladeLen;
            public LineRenderer[] Arcs;
            public Material ArcMat;
            /// <summary>How many of them burn now (the test walk).</summary>
            public static int Alive;
            float age, redraw, seed;
            bool dying;

            void OnEnable()
            {
                Alive++;
                seed = UnityEngine.Random.value * 50f;
            }

            void OnDisable() => Alive--;

            void LateUpdate()
            {
                if (Hand == null)
                {
                    Destroy(gameObject);
                    return;
                }
                age += Time.deltaTime;
                // on the fist: where the weapon is gripped, when there is one
                GameObject held = Wardrobe.Me != null ? Wardrobe.Me.Main : null;
                Vector3 fist = held != null ? held.transform.position : Hand.position + Offset;
                transform.position = fist;
                if (held != shellOn) Sheathe(held);
                Vector3 axis = Vector3.up, mid = fist;
                float len = 0.5f;
                if (blade != null && Along != null)
                {
                    // the weapon's own long line, from its largest mesh
                    mid = blade.TransformPoint(bladeMid);
                    Quaternion turn = blade.rotation * bladeTurn;
                    axis = turn * Vector3.up;
                    len = Mathf.Clamp(bladeLen * blade.lossyScale.y, 0.3f, 2.6f);
                    Along.SetPositionAndRotation(mid, turn);
                    if (Sheds != null)
                        foreach (var shed in Sheds)
                        {
                            var sh = shed.shape;
                            sh.shapeType = ParticleSystemShapeType.Box;
                            sh.scale = new Vector3(0.04f, len * 0.9f, 0.04f);
                            if (!dying && !shed.isEmitting) shed.Play(true);
                        }
                }
                else if (Sheds != null)
                    foreach (var shed in Sheds)
                        if (shed.isEmitting) shed.Stop(true, ParticleSystemStopBehavior.StopEmitting);
                // the last half second: nothing new is shed, and what there is dies away
                float left = Span - age;
                if (left < 0.5f && !dying)
                {
                    dying = true;
                    foreach (var ps in GetComponentsInChildren<ParticleSystem>()) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
                }
                float fade = Mathf.Clamp01(left / 0.5f) * Mathf.Clamp01(age / 0.25f);
                if (Glow != null)
                {
                    float f = Element == "lightning" ? (UnityEngine.Random.value < 0.25f ? 3.2f : UnityEngine.Random.Range(0.7f, 1.6f))
                        : Element == "cold" ? 1.25f + 0.2f * Mathf.Sin(age * 2.2f)
                        : 1.3f + 1.1f * Mathf.PerlinNoise(seed, age * 9f);
                    Glow.intensity = f * fade;
                }
                if (Shell != null)
                    Shell.SetFloat("_Energy", fade * (Element == "lightning" ? (UnityEngine.Random.value < 0.2f ? 2.2f : 0.95f) : Element == "cold" ? 1.05f + 0.12f * Mathf.Sin(age * 2.2f) : 1.5f + 0.7f * Mathf.PerlinNoise(seed + 9f, age * 7f)));
                if (Arcs == null) return;
                redraw -= Time.deltaTime;
                if (redraw > 0f) return;
                redraw = UnityEngine.Random.Range(0.045f, 0.085f);
                for (int i = 0; i < Arcs.Length; i++)
                {
                    var lr = Arcs[i];
                    bool on = !dying && UnityEngine.Random.value < (i < 2 ? 0.85f : 0.6f);
                    lr.enabled = on;
                    if (!on) continue;
                    // two run along the weapon; the others leap out of the fist and curl back
                    Vector3 from = fist + UnityEngine.Random.insideUnitSphere * 0.03f;
                    Vector3 to = i < 2 && blade != null ? mid + axis * len * UnityEngine.Random.Range(-0.46f, 0.46f) + UnityEngine.Random.insideUnitSphere * 0.04f
                        : fist + UnityEngine.Random.onUnitSphere * UnityEngine.Random.Range(0.2f, 0.45f);
                    if (i == 1 && blade != null) from = mid + axis * len * UnityEngine.Random.Range(-0.46f, 0.46f);
                    float jag = Mathf.Max(0.03f, (to - from).magnitude * 0.17f);
                    int n = lr.positionCount;
                    for (int k = 0; k < n; k++)
                    {
                        float t = k / (float)(n - 1);
                        lr.SetPosition(k, Vector3.Lerp(from, to, t) + UnityEngine.Random.insideUnitSphere * jag * Mathf.Sin(t * Mathf.PI));
                    }
                    lr.widthMultiplier = UnityEngine.Random.Range(0.02f, 0.045f);
                }
            }

            /// <summary>Lays the element's shell over the weapon in the hand (and takes it off the one before).</summary>
            void Sheathe(GameObject held)
            {
                foreach (var old in shells)
                    if (old != null) Destroy(old);
                shells.Clear();
                shellOn = held;
                blade = null;
                if (held == null || Shell == null) return;
                float longest = 0f;
                foreach (var mf in held.GetComponentsInChildren<MeshFilter>(true))
                {
                    Mesh mesh = mf.sharedMesh;
                    if (mesh == null || mf.GetComponent<MeshRenderer>() == null || mf.name == "Glow" || mf.name == "Imbue") continue;
                    var shell = new GameObject("Imbue");
                    shell.layer = mf.gameObject.layer;
                    shell.transform.SetParent(mf.transform, false);
                    shell.AddComponent<MeshFilter>().sharedMesh = mesh;
                    var r = shell.AddComponent<MeshRenderer>();
                    var mats = new Material[Mathf.Max(1, mesh.subMeshCount)];
                    for (int i = 0; i < mats.Length; i++) mats[i] = Shell;
                    r.sharedMaterials = mats;
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    r.receiveShadows = false;
                    shells.Add(shell);
                    Vector3 size = Vector3.Scale(mesh.bounds.size, mf.transform.lossyScale);
                    float l = Mathf.Max(size.x, Mathf.Max(size.y, size.z));
                    if (l <= longest) continue;
                    longest = l;
                    blade = mf.transform;
                    bladeMid = mesh.bounds.center;
                    Vector3 way = size.x >= size.y && size.x >= size.z ? Vector3.right : size.y >= size.z ? Vector3.up : Vector3.forward;
                    bladeTurn = Quaternion.FromToRotation(Vector3.up, way);
                    bladeLen = l / Mathf.Max(0.0001f, mf.transform.lossyScale.y);
                }
            }

            void OnDestroy()
            {
                foreach (var old in shells)
                    if (old != null) Destroy(old);
                if (ArcMat != null) Destroy(ArcMat);
                if (Shell != null) Destroy(Shell);
            }
        }

        public static void Shake(float metres, float seconds)
        {
            if (CameraRig.I != null) CameraRig.I.Shake(metres, seconds);
        }
    }
}
