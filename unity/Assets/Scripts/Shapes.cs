using UnityEngine;

namespace Jade
{
    /// <summary>Small meshes made in code: flat discs and quads lying on the ground.</summary>
    public static class Shapes
    {
        /// <summary>A disc in the ground plane with a rim of `height` below it; uv runs 0..1 across the top.</summary>
        public static Mesh Disc(float radius, float height, int seg = 40)
        {
            var v = new Vector3[1 + seg * 3];
            var n = new Vector3[v.Length];
            var uv = new Vector2[v.Length];
            var tri = new int[seg * 3 + seg * 6];
            v[0] = Vector3.zero;
            n[0] = Vector3.up;
            uv[0] = new Vector2(0.5f, 0.5f);
            for (int i = 0; i < seg; i++)
            {
                float a = i * Mathf.PI * 2f / seg;
                var d = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                v[1 + i] = d * radius;
                n[1 + i] = Vector3.up;
                uv[1 + i] = new Vector2(0.5f + d.x * 0.5f, 0.5f + d.z * 0.5f);
                v[1 + seg + i] = d * radius;
                n[1 + seg + i] = d;
                v[1 + seg * 2 + i] = d * radius - Vector3.up * height;
                n[1 + seg * 2 + i] = d;
                int j = (i + 1) % seg;
                tri[i * 3] = 0;
                tri[i * 3 + 1] = 1 + j;
                tri[i * 3 + 2] = 1 + i;
                int o = seg * 3 + i * 6;
                int a0 = 1 + seg + i, a1 = 1 + seg + j, b0 = 1 + seg * 2 + i, b1 = 1 + seg * 2 + j;
                tri[o] = a0; tri[o + 1] = a1; tri[o + 2] = b0;
                tri[o + 3] = a1; tri[o + 4] = b1; tri[o + 5] = b0;
            }
            var m = new Mesh { name = "disc" };
            m.vertices = v;
            m.normals = n;
            m.uv = uv;
            m.triangles = tri;
            m.RecalculateBounds();
            return m;
        }

        /// <summary>A square of side `size` lying flat, uv 0..1 (for ground rings and markers).</summary>
        public static Mesh Quad(float size)
        {
            float h = size * 0.5f;
            var m = new Mesh { name = "quad" };
            m.vertices = new[] { new Vector3(-h, 0, -h), new Vector3(-h, 0, h), new Vector3(h, 0, h), new Vector3(h, 0, -h) };
            m.normals = new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up };
            m.uv = new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) };
            m.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            m.RecalculateBounds();
            return m;
        }

        /// <summary>A shape turned about the up axis from a profile of (radius, height) points, bottom to top.</summary>
        public static Mesh Lathe(Vector2[] profile, int seg = 14)
        {
            int rows = profile.Length;
            var v = new Vector3[rows * (seg + 1)];
            var tri = new int[(rows - 1) * seg * 6];
            for (int r = 0; r < rows; r++)
                for (int i = 0; i <= seg; i++)
                {
                    float a = i * Mathf.PI * 2f / seg;
                    v[r * (seg + 1) + i] = new Vector3(Mathf.Cos(a) * profile[r].x, profile[r].y, Mathf.Sin(a) * profile[r].x);
                }
            int o = 0;
            for (int r = 0; r < rows - 1; r++)
                for (int i = 0; i < seg; i++)
                {
                    int a0 = r * (seg + 1) + i, a1 = a0 + 1, b0 = a0 + seg + 1, b1 = b0 + 1;
                    tri[o++] = a0; tri[o++] = b0; tri[o++] = a1;
                    tri[o++] = a1; tri[o++] = b0; tri[o++] = b1;
                }
            var m = new Mesh { name = "lathe" };
            m.vertices = v;
            m.triangles = tri;
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        public static Material Glow(Color c, bool additive, bool ring = false)
        {
            var m = new Material(G.Shader("JadeGlow"));
            m.SetColor("_Color", c);
            m.SetFloat("_Dst", additive ? 1f : 10f);
            m.SetFloat("_Ring", ring ? 1f : 0f);
            return m;
        }

        public static GameObject Object(string name, Mesh mesh, Material mat, Transform parent, Vector3 pos)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return go;
        }
    }
}
