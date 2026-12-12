using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Grass that grows where the ground is grass: blades in tufts, built in
    /// 8 m patches around the player as they walk and taken away behind them.
    /// What grows depends on the ground's layer (meadow, steppe, forest floor,
    /// a few dry tufts on bare earth; nothing on sand, rock, roads or paving),
    /// not on slopes, not in the water, and not where something is built.
    /// Near patches are dense, far ones have fewer and broader blades; the
    /// shader (Jade/Grass) bends them in the wind and away from the feet.
    /// </summary>
    public class GrassField : MonoBehaviour
    {
        public static GrassField I;
        /// <summary>0 none, 1 sparse and near, 2 medium, 3 dense and far (the Options' Grass row).</summary>
        public static int Level = 3;

        const float Size = 8f;
        static readonly float[] Reach = { 0f, 26f, 40f, 56f };
        static readonly float[] Step = { 1f, 0.60f, 0.48f, 0.40f };

        sealed class Kind
        {
            public float Density, Low, High;
            public Color TipA, TipB, Dry;
        }

        sealed class Patch
        {
            public GameObject Go;
            public Mesh Mesh;
            public int Tier;            // 0 close and thick, 1 thinner, 2 far: few broad blades
            public int Cx, Cz;
        }

        readonly Dictionary<long, Patch> patches = new Dictionary<long, Patch>();
        readonly Stack<Patch> spare = new Stack<Patch>();
        readonly List<long> gone = new List<long>();
        Kind[] kinds;
        Material mat;
        int level = -1;
        Vector3 last = new Vector3(1e9f, 0f, 0f);
        static readonly Collider[] hits = new Collider[8];

        // one patch's data, reused
        static readonly List<Vector3> v = new List<Vector3>(24000), n = new List<Vector3>(24000);
        static readonly List<Vector2> uv = new List<Vector2>(24000), uv2 = new List<Vector2>(24000);
        static readonly List<Color> col = new List<Color>(24000);
        static readonly List<int> tri = new List<int>(52000);

        public int PatchCount => patches.Count;
        public int Blades { get; private set; }

        public static GrassField Create(Transform parent)
        {
            var shader = G.Shader("JadeGrass");
            if (shader == null || !shader.isSupported) return null;
            var go = new GameObject("Grass");
            go.transform.SetParent(parent, false);
            I = go.AddComponent<GrassField>();
            I.mat = new Material(shader) { enableInstancing = false };
            I.Kinds();
            return I;
        }

        static Color C(float r, float g, float b) => new Color(r, g, b).linear;

        void Kinds()
        {
            var names = J.L(J.Get(G.World, "layers"));
            kinds = new Kind[Mathf.Max(8, names.Count)];
            for (int i = 0; i < names.Count; i++)
            {
                switch (J.S(names[i]))
                {
                    case "grass":
                        kinds[i] = new Kind { Density = 1f, Low = 0.24f, High = 0.50f, TipA = C(0.35f, 0.44f, 0.17f), TipB = C(0.26f, 0.37f, 0.13f), Dry = C(0.60f, 0.54f, 0.29f) };
                        break;
                    case "steppe":
                        kinds[i] = new Kind { Density = 0.6f, Low = 0.20f, High = 0.44f, TipA = C(0.60f, 0.60f, 0.28f), TipB = C(0.48f, 0.54f, 0.22f), Dry = C(0.74f, 0.64f, 0.36f) };
                        break;
                    case "forest":
                        kinds[i] = new Kind { Density = 0.8f, Low = 0.26f, High = 0.60f, TipA = C(0.29f, 0.41f, 0.15f), TipB = C(0.22f, 0.34f, 0.12f), Dry = C(0.52f, 0.50f, 0.25f) };
                        break;
                    case "dryground":
                        kinds[i] = new Kind { Density = 0.10f, Low = 0.16f, High = 0.34f, TipA = C(0.68f, 0.60f, 0.34f), TipB = C(0.58f, 0.56f, 0.30f), Dry = C(0.74f, 0.62f, 0.38f) };
                        break;
                }
            }
        }

        void LateUpdate()
        {
            var p = Player.Me;
            if (p == null || mat == null) return;
            Vector3 c = p.transform.position;
            Shader.SetGlobalVector("_JadeGrassPush", new Vector4(c.x, c.y, c.z, 0.95f));
            if (Level != level)
            {
                level = Mathf.Clamp(Level, 0, 3);
                Clear();
                float r = Reach[level];
                mat.SetVector("_Fade", new Vector4(r * 0.70f, r - 1.5f, 0f, 0f));
                last = new Vector3(1e9f, 0f, 0f);
            }
            if (level == 0) return;
            float reach = Reach[level];
            // a jump (the start, a teleport): the whole field at once; a walk: a few patches a frame
            bool jump = (c - last).sqrMagnitude > 16f * 16f;
            last = c;
            int budget = jump ? int.MaxValue : 2;

            gone.Clear();
            foreach (var kv in patches)
            {
                var q = kv.Value;
                float dx = (q.Cx + 0.5f) * Size - c.x, dz = (q.Cz + 0.5f) * Size - c.z;
                if (dx * dx + dz * dz > (reach + Size * 1.5f) * (reach + Size * 1.5f)) gone.Add(kv.Key);
            }
            foreach (long k in gone)
            {
                var q = patches[k];
                q.Go.SetActive(false);
                spare.Push(q);
                patches.Remove(k);
            }

            int c0x = Mathf.FloorToInt((c.x - reach) / Size), c1x = Mathf.FloorToInt((c.x + reach) / Size);
            int c0z = Mathf.FloorToInt((c.z - reach) / Size), c1z = Mathf.FloorToInt((c.z + reach) / Size);
            // nearest first: the rings round the player's own patch
            int pcx = Mathf.FloorToInt(c.x / Size), pcz = Mathf.FloorToInt(c.z / Size);
            int rings = Mathf.CeilToInt(reach / Size) + 1;
            for (int ring = 0; ring <= rings && budget > 0; ring++)
            {
                for (int cz = pcz - ring; cz <= pcz + ring && budget > 0; cz++)
                {
                    for (int cx = pcx - ring; cx <= pcx + ring && budget > 0; cx++)
                    {
                        if (Mathf.Max(Mathf.Abs(cx - pcx), Mathf.Abs(cz - pcz)) != ring) continue;
                        if (cx < c0x || cx > c1x || cz < c0z || cz > c1z) continue;
                        float dx = (cx + 0.5f) * Size - c.x, dz = (cz + 0.5f) * Size - c.z;
                        float d = Mathf.Sqrt(dx * dx + dz * dz);
                        if (d > reach + Size * 0.75f) continue;
                        long key = ((long)cx << 32) ^ (uint)cz;
                        bool have = patches.TryGetValue(key, out var q);
                        // thick close by, thinner further out; a patch keeps its kind a few metres past the line
                        int old = have ? q.Tier : -1;
                        int tier = d < (old == 0 ? 20f : 16f) ? 0 : d < (old >= 0 && old <= 1 ? 34f : 30f) ? 1 : 2;
                        if (have && old == tier) continue;
                        if (!have)
                        {
                            q = spare.Count > 0 ? spare.Pop() : NewPatch();
                            patches[key] = q;
                        }
                        q.Cx = cx;
                        q.Cz = cz;
                        q.Tier = tier;
                        Build(q);
                        budget--;
                    }
                }
            }
        }

        void Clear()
        {
            foreach (var q in patches.Values)
            {
                q.Go.SetActive(false);
                spare.Push(q);
            }
            patches.Clear();
            Blades = 0;
        }

        Patch NewPatch()
        {
            var go = new GameObject("grass");
            go.transform.SetParent(transform, false);
            var q = new Patch { Go = go, Mesh = new Mesh { name = "grass", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 } };
            q.Mesh.MarkDynamic();
            go.AddComponent<MeshFilter>().sharedMesh = q.Mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = true;
            mr.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            mr.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            return q;
        }

        static float Rnd(ref uint s)
        {
            s ^= s << 13;
            s ^= s >> 17;
            s ^= s << 5;
            return (s & 0xFFFFFF) / (float)0x1000000;
        }

        /// <summary>How thick the grass stands at a point: the layers of the four grid corners round it, weighed.</summary>
        float Density(float ux, float uz, out Kind kind)
        {
            float fx = Mathf.Clamp((-ux - G.XMin) / G.Cell, 0f, G.NX - 1.001f);
            float fz = Mathf.Clamp((uz - G.ZMin) / G.Cell, 0f, G.NZ - 1.001f);
            int i = (int)fx, j = (int)fz;
            float tx = fx - i, tz = fz - j;
            Kind a = kinds[G.Layers[j * G.NX + i]], b = kinds[G.Layers[j * G.NX + i + 1]];
            Kind c = kinds[G.Layers[(j + 1) * G.NX + i]], d = kinds[G.Layers[(j + 1) * G.NX + i + 1]];
            float da = a != null ? a.Density : 0f, db = b != null ? b.Density : 0f, dc = c != null ? c.Density : 0f, dd = d != null ? d.Density : 0f;
            kind = tx < 0.5f ? (tz < 0.5f ? a : c) : (tz < 0.5f ? b : d);
            if (kind == null) kind = a ?? b ?? c ?? d;
            return Mathf.Lerp(Mathf.Lerp(da, db, tx), Mathf.Lerp(dc, dd, tx), tz);
        }

        void Build(Patch q)
        {
            v.Clear(); n.Clear(); uv.Clear(); uv2.Clear(); col.Clear(); tri.Clear();
            float x0 = q.Cx * Size, z0 = q.Cz * Size;
            uint seed = (uint)(q.Cx * 73856093 ^ q.Cz * 19349663) | 1u;
            float step = Step[level] * TierStep[q.Tier];
            float wide = TierWide[q.Tier];
            int rows = 3 - q.Tier;
            int per = Mathf.CeilToInt(Size / step);

            // where something is built (a house, a stall, a trunk), a metre at a time
            int cells = Mathf.RoundToInt(Size);
            var blocked = new bool[cells * cells];
            int mask = ~((1 << G.ActorLayer) | (1 << 2));
            for (int bj = 0; bj < cells; bj++)
                for (int bi = 0; bi < cells; bi++)
                {
                    float bx = x0 + bi + 0.5f, bz = z0 + bj + 0.5f;
                    int found = Physics.OverlapSphereNonAlloc(new Vector3(bx, G.TerrainAt(bx, bz) + 0.45f, bz), 0.55f, hits, mask, QueryTriggerInteraction.Ignore);
                    for (int h = 0; h < found; h++)
                        if (!(hits[h] is CharacterController)) { blocked[bj * cells + bi] = true; break; }
                }

            int blades = 0;
            for (int j = 0; j < per; j++)
            {
                for (int i = 0; i < per; i++)
                {
                    float x = x0 + (i + Rnd(ref seed)) * step, z = z0 + (j + Rnd(ref seed)) * step;
                    float chance = Rnd(ref seed), pick = Rnd(ref seed), size = Rnd(ref seed);
                    float density = Density(x, z, out Kind kind);
                    if (kind == null || chance > density) continue;
                    int bi = Mathf.Clamp((int)(x - x0), 0, cells - 1), bj = Mathf.Clamp((int)(z - z0), 0, cells - 1);
                    if (blocked[bj * cells + bi]) continue;
                    float y = G.TerrainAt(x, z);
                    if (y < G.WaterY + 0.06f) continue;
                    float e = 0.6f;
                    var slope = new Vector3(G.TerrainAt(x - e, z) - G.TerrainAt(x + e, z), 2f * e, G.TerrainAt(x, z - e) - G.TerrainAt(x, z + e)).normalized;
                    if (slope.y < 0.83f) continue;
                    if (G.DeckAt(x, z, out float deck) && deck > y + 0.2f) continue;          // under a bridge

                    // thin out towards the edge of a layer: shorter too
                    float lush = Mathf.Clamp01(density / Mathf.Max(kind.Density, 0.01f));
                    int count = q.Tier == 0 ? 12 + (int)(size * 6f) : q.Tier == 1 ? 6 + (int)(size * 3f) : 3 + (int)(size * 2f);
                    Color tuft = Color.Lerp(kind.TipA, kind.TipB, pick);
                    float bright = 0.82f + 0.36f * Rnd(ref seed);
                    for (int b = 0; b < count; b++)
                    {
                        float ang = Rnd(ref seed) * Mathf.PI * 2f, rad = Mathf.Sqrt(Rnd(ref seed)) * step * 0.8f;
                        float bx = x + Mathf.Cos(ang) * rad, bz = z + Mathf.Sin(ang) * rad;
                        float len = Mathf.Lerp(kind.Low, kind.High, Rnd(ref seed)) * (0.7f + 0.3f * lush) * (0.8f + 0.4f * size);
                        float half = (0.010f + 0.010f * Rnd(ref seed)) * wide;
                        float face = Rnd(ref seed) * Mathf.PI * 2f, lean = 0.10f + 0.42f * Rnd(ref seed);
                        Color c = Rnd(ref seed) < 0.13f ? kind.Dry : tuft;
                        c *= bright * (0.9f + 0.2f * Rnd(ref seed));
                        c.a = Rnd(ref seed);
                        Blade(new Vector3(bx, G.TerrainAt(bx, bz) - 0.02f, bz), slope, len, half, face, lean, c, rows);
                        blades++;
                    }
                }
            }
            q.Mesh.Clear();
            if (v.Count > 0)
            {
                q.Mesh.SetVertices(v);
                q.Mesh.SetNormals(n);
                q.Mesh.SetUVs(0, uv);
                q.Mesh.SetUVs(1, uv2);
                q.Mesh.SetColors(col);
                q.Mesh.SetTriangles(tri, 0, false);
                q.Mesh.RecalculateBounds();
                var bounds = q.Mesh.bounds;
                bounds.Expand(new Vector3(1f, 0.6f, 1f));      // the wind moves the tips
                q.Mesh.bounds = bounds;
            }
            q.Go.SetActive(v.Count > 0);
            Blades += blades;
        }

        static readonly float[] TierStep = { 0.72f, 1f, 1.6f }, TierWide = { 1f, 1.7f, 2.8f };
        static readonly float[][] RowAt = { new[] { 0f }, new[] { 0f, 0.5f }, new[] { 0f, 0.38f, 0.72f } };
        static readonly float[][] RowWide = { new[] { 1f }, new[] { 1f, 0.7f }, new[] { 1f, 0.82f, 0.52f } };

        /// <summary>One blade: up to three pairs of points and a tip, curving over to one side (far ones are one triangle).</summary>
        static void Blade(Vector3 root, Vector3 ground, float len, float half, float face, float lean, Color c, int rows)
        {
            if (v.Count > 190000) return;
            var side = new Vector3(Mathf.Cos(face), 0f, Mathf.Sin(face));
            var over = new Vector3(-side.z, 0f, side.x);           // the way it leans
            Vector3 normal = (ground * 0.8f + over * 0.35f).normalized;
            int at = v.Count;
            var data = new Vector2(len, 0f);
            float[] rowAt = RowAt[rows - 1], rowWide = RowWide[rows - 1];
            for (int k = 0; k < rows; k++)
            {
                float t = rowAt[k];
                Vector3 mid = root + Vector3.up * (len * t * (1f - 0.35f * lean * t)) + over * (len * lean * t * t);
                v.Add(mid - side * (half * rowWide[k]));
                v.Add(mid + side * (half * rowWide[k]));
                n.Add(normal); n.Add(normal);
                uv.Add(new Vector2(0f, t)); uv.Add(new Vector2(1f, t));
                uv2.Add(data); uv2.Add(data);
                col.Add(c); col.Add(c);
            }
            v.Add(root + Vector3.up * (len * (1f - 0.35f * lean)) + over * (len * lean));
            n.Add(normal);
            uv.Add(new Vector2(0.5f, 1f));
            uv2.Add(data);
            col.Add(c);
            for (int k = 0; k + 1 < rows; k++)
            {
                int b = at + k * 2;
                tri.Add(b); tri.Add(b + 2); tri.Add(b + 1);
                tri.Add(b + 1); tri.Add(b + 2); tri.Add(b + 3);
            }
            int top = at + (rows - 1) * 2;
            tri.Add(top); tri.Add(top + 2); tri.Add(top + 1);
        }
    }
}
