using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Builds the ground from the baked height field: 64 m chunks (so the
    /// camera culls what it cannot see), each vertex carrying the weights of
    /// the eight ground layers, and the water plane at river level.  The
    /// layers' maps go to the card as texture arrays (Jade/Terrain); where
    /// that cannot be done, or the Options ask for plain textures, the ground
    /// is drawn from the colour maps alone (Jade/TerrainLite).
    /// </summary>
    public static class TerrainBuilder
    {
        const int Chunk = 32;      // cells per chunk side

        static Material full, lite;
        static readonly List<MeshRenderer> ground = new List<MeshRenderer>();
        public static bool Full { get; private set; }
        /// <summary>True when the card and the texture sets allow the full ground (Jade/Terrain).</summary>
        public static bool FullPossible => full != null;
        public static Texture2D Noise { get; private set; }

        public static void Build(Transform parent)
        {
            var layers = J.L(J.Get(G.World, "layers"));
            lite = new Material(G.Shader("JadeTerrainLite"));
            var names = new List<string>();
            for (int i = 0; i < 8 && i < layers.Count; i++)
            {
                names.Add(J.S(layers[i]));
                var t = G.Tex("materials/" + J.S(layers[i]) + "/diff.jpg");
                if (t != null)
                {
                    t.wrapMode = TextureWrapMode.Repeat;
                    t.anisoLevel = 4;
                    lite.SetTexture("_T" + i, t);
                }
            }
            lite.SetFloat("_Tile", 0.22f);
            Noise = MakeNoise(256, 7);
            try { full = FullMaterial(names); }
            catch (System.Exception e) { Debug.LogWarning("[Jade] the plain ground is used: " + e.Message); full = null; }
            Full = full != null;
            var mat = Full ? full : lite;
            ground.Clear();
            var root = new GameObject("Terrain").transform;
            root.SetParent(parent, false);
            for (int cj = 0; cj * Chunk < G.NZ - 1; cj++)
                for (int ci = 0; ci * Chunk < G.NX - 1; ci++)
                    BuildChunk(root, mat, ci, cj);
            BuildWater(parent);
            try { BuildHorizon(parent); }
            catch (System.Exception e) { Debug.LogWarning("[Jade] no distant ranges: " + e.Message); }
        }

        /// <summary>
        /// The distant ranges round the land, baked from Godot's Horizon
        /// (horizon.bin: the rows near, middle and far, each its vertices in
        /// Godot's coordinates, their normals, sRGB colours with the row in
        /// alpha, and triangles outer to inner). Drawn after the sky and the
        /// ground, only where the sky shows, far row first (Jade/Horizon).
        /// </summary>
        static void BuildHorizon(Transform parent)
        {
            string path = System.IO.Path.Combine(Application.streamingAssetsPath, "world", "horizon.bin");
            if (!System.IO.File.Exists(path)) { Debug.LogWarning("[Jade] horizon.bin missing"); return; }
            var shader = G.Shader("JadeHorizon");
            if (shader == null || !shader.isSupported) return;
            var root = new GameObject("Horizon").transform;
            root.SetParent(parent, false);
            using (var r = new System.IO.BinaryReader(System.IO.File.OpenRead(path)))
            {
                int rows = r.ReadInt32();
                for (int row = 0; row < rows; row++)
                {
                    int nv = r.ReadInt32(), ni = r.ReadInt32();
                    var v = new Vector3[nv];
                    var n = new Vector3[nv];
                    var c = new Color[nv];
                    for (int k = 0; k < nv; k++) v[k] = new Vector3(-r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                    for (int k = 0; k < nv; k++) n[k] = new Vector3(-r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                    for (int k = 0; k < nv; k++) c[k] = new Color(r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                    var idx = new int[ni];
                    for (int k = 0; k < ni; k++) idx[k] = r.ReadInt32();
                    var mesh = new Mesh { name = "horizon_" + row, indexFormat = nv > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
                    mesh.vertices = v;
                    mesh.normals = n;
                    mesh.colors = c;
                    mesh.triangles = idx;
                    // always in view: the camera's own far plane would cull it
                    mesh.bounds = new Bounds(Vector3.zero, new Vector3(20000f, 4000f, 20000f));
                    var go = new GameObject(mesh.name);
                    go.transform.SetParent(root, false);
                    go.AddComponent<MeshFilter>().sharedMesh = mesh;
                    var mr = go.AddComponent<MeshRenderer>();
                    var m = new Material(shader) { renderQueue = 2503 - row };     // after the sky, the far row first
                    mr.sharedMaterial = m;
                    mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    mr.receiveShadows = false;
                }
            }
        }

        /// <summary>The full ground (texture arrays, bumps, rock on the slopes) or the plain one (colour maps only).</summary>
        public static void Detail(bool on)
        {
            on &= full != null;
            if (on == Full) return;
            Full = on;
            foreach (var r in ground)
                if (r != null) r.sharedMaterial = on ? full : lite;
        }

        /// <summary>
        /// The eight layers' colour, normal and occlusion/roughness maps as three
        /// texture arrays, copied on the graphics card from the imported textures.
        /// Null when the card cannot do that or a map is missing or of another size.
        /// </summary>
        static Material FullMaterial(List<string> names)
        {
            var shader = G.Shader("JadeTerrain");
            if (shader == null || !shader.isSupported || names.Count == 0) return null;
            if (!SystemInfo.supports2DArrayTextures || (SystemInfo.copyTextureSupport & UnityEngine.Rendering.CopyTextureSupport.DifferentTypes) == 0) return null;
            var alb = Stack(names, "diff.jpg");
            var nor = Stack(names, "nor.jpg");
            var arm = Stack(names, "arm.jpg");
            if (alb == null || nor == null || arm == null) return null;
            var m = new Material(shader);
            m.SetTexture("_Alb", alb);
            m.SetTexture("_Nor", nor);
            m.SetTexture("_Arm", arm);
            m.SetTexture("_Noise", Noise);
            m.SetFloat("_Tile", 0.22f);
            m.SetFloat("_Rock", Mathf.Max(0, names.IndexOf("rock")));
            // the scanned "grass" is dry turf: under the blades it is turned to the green of a meadow, the wood's floor darker
            var tint = new Vector4[8];
            for (int i = 0; i < 8; i++) tint[i] = Vector4.one;
            int grass = names.IndexOf("grass"), forest = names.IndexOf("forest"), steppe = names.IndexOf("steppe");
            if (grass >= 0 && grass < 8) tint[grass] = new Vector4(0.44f, 0.66f, 0.36f, 1f);
            if (forest >= 0 && forest < 8) tint[forest] = new Vector4(0.50f, 0.66f, 0.44f, 1f);
            if (steppe >= 0 && steppe < 8) tint[steppe] = new Vector4(0.95f, 1.0f, 0.80f, 1f);
            m.SetVectorArray("_Tint", tint);
            return m;
        }

        static Texture2DArray Stack(List<string> names, string file)
        {
            var list = new Texture2D[names.Count];
            for (int i = 0; i < names.Count; i++)
            {
                list[i] = G.Tex("materials/" + names[i] + "/" + file);
                if (list[i] == null) { Debug.LogWarning("[Jade] ground map missing: " + names[i] + "/" + file); return null; }
                var a = list[0];
                if (list[i].width != a.width || list[i].height != a.height || list[i].graphicsFormat != a.graphicsFormat || list[i].mipmapCount != a.mipmapCount)
                {
                    Debug.LogWarning("[Jade] ground map of another kind: " + names[i] + "/" + file + " " + list[i].width + " " + list[i].graphicsFormat + " against " + a.width + " " + a.graphicsFormat);
                    return null;
                }
            }
            var first = list[0];
            var arr = new Texture2DArray(first.width, first.height, list.Length, first.graphicsFormat, UnityEngine.Experimental.Rendering.TextureCreationFlags.MipChain)
            {
                name = "Ground_" + file, wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 8,
            };
            if (arr.mipmapCount != first.mipmapCount) { Object.Destroy(arr); return null; }
            arr.Apply(false, true);          // onto the card, empty; the copies below fill it there
            for (int i = 0; i < list.Length; i++) Graphics.CopyTexture(list[i], 0, arr, i);
            return arr;
        }

        /// <summary>Three channels of smooth noise that repeat at the edges (for patches of colour and the like).</summary>
        public static Texture2D MakeNoise(int size, int seed)
        {
            var t = new Texture2D(size, size, TextureFormat.RGBA32, true, true) { name = "Noise", wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 2 };
            var px = new Color32[size * size];
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                    px[y * size + x] = new Color32(
                        (byte)(255f * Fbm(x, y, size, seed)), (byte)(255f * Fbm(x, y, size, seed + 31)), (byte)(255f * Fbm(x, y, size, seed + 77)), 255);
            t.SetPixels32(px);
            t.Apply(true, true);
            return t;
        }

        static float Hash(int x, int y, int seed)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + y * 668265263 + seed * 362437);
                h = (h ^ (h >> 13)) * 1274126177u;
                h ^= h >> 16;
                return (h & 0xFFFFFF) / (float)0x1000000;
            }
        }

        /// <summary>Value noise of `cells` cells across a square of `size`, wrapping round.</summary>
        static float Value(float x, float y, int size, int cells, int seed)
        {
            float fx = x / size * cells, fy = y / size * cells;
            int i = Mathf.FloorToInt(fx), j = Mathf.FloorToInt(fy);
            float tx = fx - i, ty = fy - j;
            tx = tx * tx * (3f - 2f * tx);
            ty = ty * ty * (3f - 2f * ty);
            int i1 = (i + 1) % cells, j1 = (j + 1) % cells;
            i %= cells; j %= cells;
            return Mathf.Lerp(Mathf.Lerp(Hash(i, j, seed), Hash(i1, j, seed), tx), Mathf.Lerp(Hash(i, j1, seed), Hash(i1, j1, seed), tx), ty);
        }

        static float Fbm(float x, float y, int size, int seed)
        {
            float v = 0f, amp = 0.5f, sum = 0f;
            for (int o = 0, cells = 4; o < 5; o++, cells *= 2)
            {
                v += Value(x, y, size, cells, seed + o * 13) * amp;
                sum += amp;
                amp *= 0.5f;
            }
            // spread towards the ends: a plain sum of octaves crowds round the middle
            return Mathf.Clamp01((v / sum - 0.5f) * 1.9f + 0.5f);
        }

        /// <summary>Small waves as a normal map (rgb = normal * 0.5 + 0.5, y up in b), repeating at the edges.</summary>
        static Texture2D waves;
        /// <summary>The wave normals every water surface shares.</summary>
        public static Texture2D Waves => waves != null ? waves : (waves = MakeWaves(256));

        static Texture2D MakeWaves(int size)
        {
            var hgt = new float[size * size];
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float v = 0f, amp = 0.5f;
                    for (int o = 0, cells = 6; o < 4; o++, cells *= 2)
                    {
                        float n = Value(x, y, size, cells, 101 + o * 17);
                        v += (1f - Mathf.Abs(n * 2f - 1f)) * amp;      // ridged: crests, not blobs
                        amp *= 0.5f;
                    }
                    hgt[y * size + x] = v;
                }
            var t = new Texture2D(size, size, TextureFormat.RGBA32, true, true) { name = "Waves", wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 4 };
            var px = new Color32[size * size];
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float l = hgt[y * size + (x + size - 1) % size], r = hgt[y * size + (x + 1) % size];
                    float d = hgt[((y + size - 1) % size) * size + x], u = hgt[((y + 1) % size) * size + x];
                    var n = new Vector3((l - r) * 3.5f, (d - u) * 3.5f, 1f).normalized;
                    px[y * size + x] = new Color32((byte)(255f * (n.x * 0.5f + 0.5f)), (byte)(255f * (n.y * 0.5f + 0.5f)), (byte)(255f * (n.z * 0.5f + 0.5f)), 255);
                }
            t.SetPixels32(px);
            t.Apply(true, true);
            return t;
        }

        static void BuildChunk(Transform root, Material mat, int ci, int cj)
        {
            int i0 = ci * Chunk, j0 = cj * Chunk;
            int w = Mathf.Min(Chunk, G.NX - 1 - i0), h = Mathf.Min(Chunk, G.NZ - 1 - j0);
            int vw = w + 1, vh = h + 1;
            var verts = new Vector3[vw * vh];
            var norms = new Vector3[vw * vh];
            var tans = new Vector4[vw * vh];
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
                    // the maps lie along x and z: a tangent along x, square to the normal (w -1: the bitangent is +z)
                    Vector3 nn = norms[j * vw + i], tx = (Vector3.right - nn * nn.x).normalized;
                    tans[j * vw + i] = new Vector4(tx.x, tx.y, tx.z, -1f);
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
            mesh.tangents = tans;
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
            ground.Add(mr);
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
            Material mat;
            var water = G.Shader("JadeWater");
            if (water != null && water.isSupported)
            {
                mat = new Material(water);
                mat.SetTexture("_Waves", Waves);
            }
            else
            {
                mat = new Material(G.Shader("JadeGlow"));
                mat.SetColor("_Color", new Color(0.16f, 0.36f, 0.44f, 0.78f));
                mat.SetFloat("_Dst", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            }
            var go = new GameObject("Water");
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            if (water != null && water.isSupported) go.AddComponent<MirrorWater>().Everywhere = true;
        }
    }
}
