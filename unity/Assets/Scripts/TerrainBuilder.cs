using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Builds the ground from the baked height field: 64 m chunks (so the
    /// camera culls what it cannot see), each vertex carrying the weights of
    /// the eight ground layers, and the water plane at river level.
    /// </summary>
    public static class TerrainBuilder
    {
        const int Chunk = 32;      // cells per chunk side

        public static void Build(Transform parent)
        {
            var mat = new Material(G.Shader("JadeTerrain"));
            var layers = J.L(J.Get(G.World, "layers"));
            for (int i = 0; i < 8 && i < layers.Count; i++)
            {
                var t = G.Tex("materials/" + J.S(layers[i]) + "/diff.jpg");
                if (t != null)
                {
                    t.wrapMode = TextureWrapMode.Repeat;
                    t.anisoLevel = 4;
                    mat.SetTexture("_T" + i, t);
                }
            }
            mat.SetFloat("_Tile", 0.22f);
            var root = new GameObject("Terrain").transform;
            root.SetParent(parent, false);
            for (int cj = 0; cj * Chunk < G.NZ - 1; cj++)
                for (int ci = 0; ci * Chunk < G.NX - 1; ci++)
                    BuildChunk(root, mat, ci, cj);
            BuildWater(parent);
        }

        static void BuildChunk(Transform root, Material mat, int ci, int cj)
        {
            int i0 = ci * Chunk, j0 = cj * Chunk;
            int w = Mathf.Min(Chunk, G.NX - 1 - i0), h = Mathf.Min(Chunk, G.NZ - 1 - j0);
            int vw = w + 1, vh = h + 1;
            var verts = new Vector3[vw * vh];
            var norms = new Vector3[vw * vh];
            var wa = new Color[vw * vh];
            var wb = new List<Vector4>(vw * vh);
            for (int j = 0; j < vh; j++)
            {
                for (int i = 0; i < vw; i++)
                {
                    int gi = i0 + i, gj = j0 + j;
                    float y = G.Heights[gj * G.NX + gi];
                    verts[j * vw + i] = new Vector3(-(G.XMin + gi * G.Cell), y, G.ZMin + gj * G.Cell);
                    float hl = G.Heights[gj * G.NX + Mathf.Max(gi - 1, 0)], hr = G.Heights[gj * G.NX + Mathf.Min(gi + 1, G.NX - 1)];
                    float hd = G.Heights[Mathf.Max(gj - 1, 0) * G.NX + gi], hu = G.Heights[Mathf.Min(gj + 1, G.NZ - 1) * G.NX + gi];
                    // Unity x runs against the grid's i
                    norms[j * vw + i] = new Vector3((hr - hl) / (2f * G.Cell), 1f, -(hu - hd) / (2f * G.Cell)).normalized;
                    int layer = G.Layers[gj * G.NX + gi];
                    var a = new Color(0, 0, 0, 0);
                    var b = Vector4.zero;
                    if (layer < 4) a[layer] = 1f; else b[Mathf.Min(layer - 4, 3)] = 1f;
                    wa[j * vw + i] = a;
                    wb.Add(b);
                }
            }
            var tris = new int[w * h * 6];
            int k = 0;
            for (int j = 0; j < h; j++)
            {
                for (int i = 0; i < w; i++)
                {
                    int a = j * vw + i, b = a + 1, c = a + vw, d = c + 1;
                    tris[k++] = b; tris[k++] = d; tris[k++] = c;
                    tris[k++] = b; tris[k++] = c; tris[k++] = a;
                }
            }
            var mesh = new Mesh { name = "ground_" + ci + "_" + cj };
            mesh.vertices = verts;
            mesh.normals = norms;
            mesh.colors = wa;
            mesh.SetUVs(1, wb);
            mesh.triangles = tris;
            mesh.RecalculateBounds();
            var go = new GameObject(mesh.name);
            go.transform.SetParent(root, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        static void BuildWater(Transform parent)
        {
            float x0 = -(G.XMin + (G.NX - 1) * G.Cell), x1 = -G.XMin;
            float z0 = G.ZMin, z1 = G.ZMin + (G.NZ - 1) * G.Cell;
            var mesh = new Mesh { name = "water" };
            mesh.vertices = new[] { new Vector3(x0, G.WaterY, z0), new Vector3(x0, G.WaterY, z1), new Vector3(x1, G.WaterY, z1), new Vector3(x1, G.WaterY, z0) };
            mesh.uv = new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) };
            mesh.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            var mat = new Material(G.Shader("JadeGlow"));
            mat.SetColor("_Color", new Color(0.16f, 0.36f, 0.44f, 0.78f));
            mat.SetFloat("_Dst", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            var go = new GameObject("Water");
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
