using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Jade
{
    /// <summary>
    /// What the shiny surfaces of the cities mirror.
    ///   Level 0: the sky only (Boot's sky cube): glazed tiles, lacquer and
    ///            gilding catch the sky but never the street.
    ///   Level 1: and each city is drawn once into a grid of reflection probes
    ///            (box-projected), so a lacquered column, a polished paving
    ///            stone or a window shows the walls and roofs round it.
    ///   Level 2: and still water is a true mirror: the canals, the lake and
    ///            the pools of the squares draw the world upside down in them
    ///            (a second camera, reflected in the water's plane, every frame
    ///            the water is in sight).
    /// The sun stands still in this client, so the probes are drawn once.
    /// </summary>
    public static class Reflections
    {
        public static int Level = 2;
        static readonly List<ReflectionProbe> probes = new List<ReflectionProbe>();
        static Host host;
        public static int Probes => probes.Count;
        public static int ProbesDrawn;
        public static int MirrorsDrawn;          // mirror pictures drawn so far (the test reads it)
        public static readonly List<MirrorWater> Mirrors = new List<MirrorWater>();

        class Host : MonoBehaviour { }

        static Host H
        {
            get
            {
                if (host == null)
                {
                    var go = new GameObject("Reflections");
                    Object.DontDestroyOnLoad(go);
                    host = go.AddComponent<Host>();
                }
                return host;
            }
        }

        /// <summary>Put the level in force (Options calls it).</summary>
        public static void Apply(int level)
        {
            Level = Mathf.Clamp(level, 0, 2);
            QualitySettings.realtimeReflectionProbes = Level >= 1;
            probes.RemoveAll(p => p == null);
            foreach (var p in probes) p.enabled = Level >= 1;
            if (Level >= 1 && probes.Count > 0 && ProbesDrawn == 0) H.StartCoroutine(Draw());
        }

        /// <summary>A grid of probes over every rebuilt city, drawn a few frames after the city stands.</summary>
        public static void CityProbes()
        {
            foreach (var p in probes) if (p != null) Object.Destroy(p.gameObject);
            probes.Clear();
            ProbesDrawn = 0;
            var root = new GameObject("CityProbes").transform;
            foreach (var kit in Cities.All)
            {
                var models = kit.Models;
                if (models.Count == 0) continue;
                // the city's ground: the bounds of what was placed
                float x0 = float.MaxValue, x1 = float.MinValue, z0 = float.MaxValue, z1 = float.MinValue;
                foreach (object d in models)
                {
                    Vector3 p = G.P(J.Get(d, "p"));
                    x0 = Mathf.Min(x0, p.x); x1 = Mathf.Max(x1, p.x);
                    z0 = Mathf.Min(z0, p.z); z1 = Mathf.Max(z1, p.z);
                }
                const float cell = 60f;
                int nx = Mathf.Max(1, Mathf.CeilToInt((x1 - x0) / cell)), nz = Mathf.Max(1, Mathf.CeilToInt((z1 - z0) / cell));
                float sx = (x1 - x0) / nx, sz = (z1 - z0) / nz;
                for (int i = 0; i < nx; i++)
                    for (int k = 0; k < nz; k++)
                    {
                        float cx = x0 + (i + 0.5f) * sx, cz = z0 + (k + 0.5f) * sz;
                        float ground = G.HeightAt(cx, cz);
                        var go = new GameObject("Probe " + kit.Folder + " " + i + "," + k);
                        go.transform.SetParent(root, false);
                        // the eye of the probe at a man's height above the street, its box the cell's block
                        go.transform.position = new Vector3(cx, ground + 2.2f, cz);
                        var pr = go.AddComponent<ReflectionProbe>();
                        pr.mode = ReflectionProbeMode.Realtime;
                        pr.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
                        pr.timeSlicingMode = ReflectionProbeTimeSlicingMode.AllFacesAtOnce;
                        pr.boxProjection = true;
                        pr.size = new Vector3(sx + 4f, 70f, sz + 4f);
                        pr.center = new Vector3(0f, 33f, 0f);
                        pr.blendDistance = 6f;
                        pr.resolution = 128;
                        pr.hdr = true;
                        pr.shadowDistance = 80f;
                        pr.farClipPlane = 600f;
                        pr.nearClipPlane = 0.3f;
                        pr.clearFlags = ReflectionProbeClearFlags.Skybox;
                        pr.cullingMask = ~((1 << G.ActorLayer) | (1 << 5));      // no people, no interface
                        pr.importance = 1;
                        pr.enabled = Level >= 1;
                        probes.Add(pr);
                    }
            }
            if (Level >= 1 && probes.Count > 0) H.StartCoroutine(Draw());
        }

        /// <summary>The probes, one a frame (each draws six pictures of its block).</summary>
        static IEnumerator Draw()
        {
            yield return null;
            yield return null;
            foreach (var p in new List<ReflectionProbe>(probes))
            {
                if (p == null || Level < 1) continue;
                p.RenderProbe();
                ProbesDrawn++;
                yield return null;
            }
        }

        /// <summary>A pool of still water in a city (from its kit's plan).</summary>
        public static void Pool(object w, Transform parent)
        {
            var c = J.L(J.Get(w, "c"));
            var size = J.L(J.Get(w, "size"));
            if (c.Count < 2 || size.Count < 2) return;
            float y = J.F(w, "y");
            Vector3 at = G.P(new List<object> { c[0], (double)y, c[1] });
            float hw = J.F(size[0]) * 0.5f, hd = J.F(size[1]) * 0.5f;
            var mesh = new Mesh { name = "pool" };
            mesh.vertices = new[] { new Vector3(-hw, 0f, -hd), new Vector3(-hw, 0f, hd), new Vector3(hw, 0f, hd), new Vector3(hw, 0f, -hd) };
            mesh.uv = new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) };
            mesh.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            var go = new GameObject("Pool");
            go.transform.SetParent(parent, false);
            go.transform.position = at;
            go.transform.rotation = G.Yaw(J.F(w, "yaw") * Mathf.Deg2Rad);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            var shader = G.Shader("JadeWater");
            if (shader == null || !shader.isSupported) return;
            var mat = new Material(shader) { name = "pool" };
            mat.SetTexture("_Waves", TerrainBuilder.Waves);
            // a still, clear pool over a stone bed: small slow ripples, the bed seen deep down
            mat.SetColor("_Shallow", new Color(0.22f, 0.40f, 0.36f, 1f));
            mat.SetColor("_Deep", new Color(0.05f, 0.14f, 0.15f, 1f));
            mat.SetFloat("_Clear", 1.6f);
            mat.SetFloat("_Scale", 0.35f);
            mat.SetFloat("_Speed", 0.02f);
            mat.SetFloat("_Strength", 0.18f);
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = ShadowCastingMode.Off;
            go.AddComponent<MirrorWater>();
        }

        /// <summary>Is open water near enough to be seen from here (the big water plane lies under all the land)?</summary>
        public static bool WaterNear(Vector3 eye, Vector3 look)
        {
            look.y = 0f;
            if (look.sqrMagnitude < 0.01f) look = Vector3.forward;
            look.Normalize();
            Vector3 side = new Vector3(look.z, 0f, -look.x);
            for (int a = 0; a < 7; a++)
                for (int b = -3; b <= 3; b++)
                {
                    Vector3 p = eye + look * (a * 26f) + side * (b * 24f);
                    if (G.TerrainAt(p.x, p.z) < G.WaterY - 0.05f) return true;
                }
            return false;
        }
    }

    /// <summary>
    /// A flat sheet of water that mirrors the world: before the water is
    /// drawn, a second camera, reflected in the water's plane and clipped at
    /// it, draws what stands above the water into a picture at half the
    /// screen's size; the water shader then reads it where the eye would see
    /// the reflection, rippled by the waves.
    /// </summary>
    public class MirrorWater : MonoBehaviour
    {
        public bool Everywhere;                 // the big water plane under all the land
        Camera mirror;
        RenderTexture picture;
        Material mat;
        static bool drawing;
        int lastFrame = -1;
        bool near;
        float nextLook;

        void OnEnable() { Reflections.Mirrors.Add(this); }
        void OnDisable() { Reflections.Mirrors.Remove(this); }

        void OnWillRenderObject()
        {
            var cam = Camera.current;
            if (mat == null)
            {
                var r = GetComponent<Renderer>();
                if (r == null) return;
                mat = r.sharedMaterial;
            }
            if (mat == null || drawing || cam == null) return;
            if (cam != Camera.main)
                return;
            float y = transform.position.y;
            bool on = Reflections.Level >= 2 && cam.transform.position.y > y + 0.2f;
            if (on && Everywhere)
            {
                if (Time.unscaledTime >= nextLook)
                {
                    nextLook = Time.unscaledTime + 0.4f;
                    near = Reflections.WaterNear(cam.transform.position, cam.transform.forward);
                }
                on = near;
            }
            mat.SetFloat("_ReflOn", on ? 1f : 0f);
            if (!on || lastFrame == Time.frameCount) return;
            lastFrame = Time.frameCount;
            Draw(cam, y);
        }

        void Draw(Camera cam, float y)
        {
            int w = Mathf.Max(64, cam.pixelWidth / 2), h = Mathf.Max(64, cam.pixelHeight / 2);
            if (picture == null || picture.width != w || picture.height != h)
            {
                if (picture != null) Destroy(picture);
                picture = new RenderTexture(w, h, 24, cam.allowHDR ? RenderTextureFormat.ARGBHalf : RenderTextureFormat.ARGB32) { name = "Mirror", hideFlags = HideFlags.DontSave };
                picture.Create();
            }
            if (mirror == null)
            {
                var go = new GameObject("MirrorCamera") { hideFlags = HideFlags.HideAndDontSave };
                mirror = go.AddComponent<Camera>();
                mirror.enabled = false;
            }
            mirror.CopyFrom(cam);
            mirror.enabled = false;
            mirror.targetTexture = picture;
            mirror.depthTextureMode = DepthTextureMode.None;
            mirror.allowMSAA = false;
            mirror.useOcclusionCulling = false;
            mirror.clearFlags = CameraClearFlags.Skybox;
            // the grass and small things far off are not worth drawing twice
            var cull = cam.layerCullDistances;
            for (int i = 0; i < cull.Length; i++) cull[i] *= 0.6f;
            mirror.layerCullDistances = cull;
            mirror.farClipPlane = cam.farClipPlane * 0.7f;

            Vector3 normal = Vector3.up, pos = new Vector3(0f, y, 0f);
            float d = -Vector3.Dot(normal, pos) - 0.03f;
            var plane = new Vector4(normal.x, normal.y, normal.z, d);
            Matrix4x4 R = Reflect(plane);
            mirror.worldToCameraMatrix = cam.worldToCameraMatrix * R;
            mirror.transform.position = R.MultiplyPoint(cam.transform.position);
            Vector4 clip = CameraSpacePlane(mirror, pos, normal);
            mirror.projectionMatrix = cam.CalculateObliqueMatrix(clip);
            mirror.cullingMatrix = cam.projectionMatrix * mirror.worldToCameraMatrix;

            float shadows = QualitySettings.shadowDistance;
            int lights = QualitySettings.pixelLightCount;
            QualitySettings.shadowDistance = Mathf.Min(shadows, 40f);
            QualitySettings.pixelLightCount = 0;
            drawing = true;
            GL.invertCulling = true;
            try { mirror.Render(); }
            finally
            {
                GL.invertCulling = false;
                drawing = false;
                QualitySettings.shadowDistance = shadows;
                QualitySettings.pixelLightCount = lights;
            }
            mat.SetTexture("_ReflTex", picture);
            Reflections.MirrorsDrawn++;
        }

        static Vector4 CameraSpacePlane(Camera c, Vector3 pos, Vector3 normal)
        {
            Matrix4x4 m = c.worldToCameraMatrix;
            Vector3 cp = m.MultiplyPoint(pos + normal * 0.03f);
            Vector3 cn = m.MultiplyVector(normal).normalized;
            return new Vector4(cn.x, cn.y, cn.z, -Vector3.Dot(cp, cn));
        }

        static Matrix4x4 Reflect(Vector4 p)
        {
            var m = Matrix4x4.identity;
            m.m00 = 1f - 2f * p.x * p.x; m.m01 = -2f * p.x * p.y; m.m02 = -2f * p.x * p.z; m.m03 = -2f * p.w * p.x;
            m.m10 = -2f * p.y * p.x; m.m11 = 1f - 2f * p.y * p.y; m.m12 = -2f * p.y * p.z; m.m13 = -2f * p.w * p.y;
            m.m20 = -2f * p.z * p.x; m.m21 = -2f * p.z * p.y; m.m22 = 1f - 2f * p.z * p.z; m.m23 = -2f * p.w * p.z;
            m.m30 = 0f; m.m31 = 0f; m.m32 = 0f; m.m33 = 1f;
            return m;
        }

        void OnDestroy()
        {
            if (picture != null) Destroy(picture);
            if (mirror != null) Destroy(mirror.gameObject);
        }
    }
}
