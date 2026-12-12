using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Jade
{
    /// <summary>
    /// Trees, bushes, rocks and plants scanned from nature (Poly Haven, CC0;
    /// prepared by tools/unity/nature): each model comes in three levels of
    /// detail with colour, normal and occlusion/roughness maps, the leaves cut
    /// to shape.  They take the places of the drawn models that world.json's
    /// scatter lists (the Godot client still builds from those).
    /// </summary>
    public static class Nature
    {
        /// <summary>What stands in for one of the old models.</summary>
        public class Swap
        {
            public string Kind;         // for the tests: "tree", "fir", "bush", "rock", "fern", "weed", "flower", "log"
            public string[] Models;
            public float Size;          // metres at scatter scale 1; 0: as large as the old model
            public bool ByWidth;        // measured across (rocks, logs) instead of upwards
            public int Cluster = 1;     // plants this small stand in groups
            public float Spread;        // the group's radius (m)
        }

        static readonly Swap Broadleaf = new Swap { Kind = "tree", Models = new[] { "island_tree_01", "island_tree_02", "tree_small_02", "jacaranda_tree", "island_tree_01", "tree_small_02" } };
        static readonly Swap Firs = new Swap { Kind = "fir", Models = new[] { "fir_tree_01_a", "fir_tree_01_b", "fir_tree_01_c" } };
        static readonly Swap Bushes = new Swap { Kind = "bush", Models = new[] { "searsia_lucida_a", "searsia_lucida_b", "searsia_lucida_c", "searsia_lucida_d", "shrub_02_a", "shrub_02_c", "wild_rooibos_bush_a", "wild_rooibos_bush_b" } };
        static readonly Swap Rocks = new Swap { Kind = "rock", ByWidth = true, Models = new[] { "rock_07", "rock_09", "boulder_01", "namaqualand_boulder_04" } };
        static readonly Swap Ferns = new Swap { Kind = "fern", Size = 0.6f, Cluster = 2, Spread = 0.7f, Models = new[] { "fern_02_a", "fern_02_b", "fern_02_c", "fern_02_d" } };
        static readonly Swap Weeds = new Swap { Kind = "weed", Size = 0.42f, Cluster = 3, Spread = 0.8f, Models = new[] { "weed_plant_02_a", "weed_plant_02_b", "nettle_plant_tall_a", "nettle_plant_tall_b", "nettle_plant_medium_a", "shrub_03_a", "shrub_03_b", "wild_rooibos_bush_c" } };
        static readonly Swap Flowers = new Swap { Kind = "flower", Size = 0.26f, Cluster = 5, Spread = 0.9f, Models = new[] { "flower_gazania_e", "flower_gazania_f", "flower_gazania_g", "flower_gazania_h", "flower_ursinia_a", "flower_ursinia_b", "flower_ursinia_c", "dandelion_01_a", "dandelion_01_c" } };
        static readonly Swap Logs = new Swap { Kind = "log", ByWidth = true, Size = 3.4f, Models = new[] { "dead_tree_trunk_02" } };

        static readonly float[] TreeShare = { 0.55f, 0.18f, 0.004f };   // of the view's height, at a detail bias of 1
        static object table;         // model -> kind, size, maps, cut (nature.json)
        static bool tried;
        static Transform shelf;      // the templates wait here, out of sight
        static readonly Dictionary<string, GameObject> templates = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, Material> surfaces = new Dictionary<string, Material>();
        static readonly Dictionary<GameObject, Vector2> measured = new Dictionary<GameObject, Vector2>();

        /// <summary>How many scanned models stand in the world, and where the first of each group is (for the tests).</summary>
        public static int Placed;
        public static readonly List<KeyValuePair<string, Vector3>> Stands = new List<KeyValuePair<string, Vector3>>();

        /// <summary>True when the scans and their two shaders are in this build and the card can draw them.</summary>
        public static bool Ready
        {
            get
            {
                if (tried) return table != null;
                tried = true;
                var text = Resources.Load<TextAsset>("G/nature2/nature");
                var a = G.Shader("JadeScan");
                var b = G.Shader("JadeFoliage");
                if (text == null || a == null || b == null || !a.isSupported || !b.isSupported) return false;
                table = MiniJson.Parse(text.text);
                return table != null;
            }
        }

        /// <summary>The scans that stand in for an old scatter model ("nature/Pine_2.gltf"), or null to keep it.</summary>
        public static Swap For(string path)
        {
            string n = Path.GetFileNameWithoutExtension(path);
            if (n.StartsWith("CommonTree_") || n == "willow") return Broadleaf;
            if (n.StartsWith("Pine_")) return Firs;
            if (n == "tamarisk" || n.StartsWith("Bush_Common")) return Bushes;
            if (n.StartsWith("Rock_Medium_")) return Rocks;
            if (n == "Fern_1") return Ferns;
            if (n == "Plant_1") return Weeds;
            if (n.StartsWith("Flower_")) return Flowers;
            if (n.StartsWith("DeadTree_")) return Logs;
            return null;
        }

        /// <summary>
        /// Put scans where one old model stood.  False when none could be made
        /// (the caller then places the old model).
        /// </summary>
        public static bool Place(Swap swap, GameObject old, Vector3 pos, Quaternion rot, Vector3 scale, int seed, Transform root)
        {
            Vector2 was = Measure(old);
            float grown = (scale.x + scale.y + scale.z) / 3f;
            uint h = Hash(seed);
            bool any = false;
            for (int k = 0; k < swap.Cluster; k++)
            {
                string model = swap.Models[(int)(Next(ref h) * swap.Models.Length) % swap.Models.Length];
                float vary = 0.8f + 0.4f * Next(ref h), turn = Next(ref h) * 360f, ang = Next(ref h) * Mathf.PI * 2f, dist = Mathf.Sqrt(Next(ref h));
                var made = Template(model);
                if (made == null) continue;
                var e = J.Get(table, model);
                var size = J.L(J.Get(e, "size"));
                float tall = Mathf.Max(0.01f, J.F(size[2])), wide = Mathf.Max(0.01f, Mathf.Max(J.F(size[0]), J.F(size[1])));
                float target = swap.Size > 0f ? swap.Size * vary * grown : (swap.ByWidth ? was.y : was.x) * grown;
                if (target <= 0f) target = (swap.ByWidth ? wide : tall) * grown;
                float s = target / (swap.ByWidth ? wide : tall);
                Vector3 p = pos;
                Quaternion q = rot * Quaternion.Euler(0f, turn, 0f);
                if (k > 0)
                {
                    // the others of the group stand around the first, each on the ground under it
                    p.x += Mathf.Cos(ang) * dist * swap.Spread;
                    p.z += Mathf.Sin(ang) * dist * swap.Spread;
                    p.y = G.TerrainAt(p.x, p.z);
                    if (p.y < G.WaterY + 0.05f) continue;
                    q = Quaternion.Euler(0f, turn, 0f);
                }
                var go = Object.Instantiate(made, p, q, root);
                go.transform.localScale = made.transform.localScale * s;
                Placed++;
                if (!any) Stands.Add(new KeyValuePair<string, Vector3>(swap.Kind, p));
                any = true;
            }
            return any;
        }

        /// <summary>A scanned model ready to be copied into the world: its three levels under one LOD group, its surfaces set.</summary>
        static GameObject Template(string model)
        {
            if (templates.TryGetValue(model, out var t)) return t;
            templates[model] = null;
            var e = J.Get(table, model);
            var prefab = e != null ? G.Prefab("nature2/" + model + ".glb") : null;
            if (prefab == null) return null;
            if (shelf == null)
            {
                var s = new GameObject("NatureShelf");
                s.SetActive(false);
                Object.DontDestroyOnLoad(s);
                shelf = s.transform;
            }
            var go = Object.Instantiate(prefab, shelf);
            go.name = model;
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            string kind = J.S(e, "kind");
            var size = J.L(J.Get(e, "size"));
            float tall = J.F(size[2]), wide = Mathf.Max(J.F(size[0]), J.F(size[1]), tall);
            object maps = J.Get(e, "maps");
            var cut = new HashSet<string>();
            foreach (object c in J.L(J.Get(e, "cut"))) cut.Add(J.S(c));
            bool small = kind == "plant" && wide < 0.8f;

            var levels = new[] { new List<Renderer>(), new List<Renderer>(), new List<Renderer>() };
            foreach (var tr in go.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = G.ScatterLayer;
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                int level = LevelOf(r.transform, go.transform);
                if (level < 0)
                {
                    r.enabled = false;
                    continue;
                }
                levels[level].Add(r);
                var shared = r.sharedMaterials;
                for (int i = 0; i < shared.Length; i++)
                {
                    if (shared[i] == null) continue;
                    string n = shared[i].name;
                    int sp = n.IndexOf(' ');
                    if (sp > 0) n = n.Substring(0, sp);
                    int dot = n.IndexOf('.');
                    if (dot > 0) n = n.Substring(0, dot);
                    string stem = J.S(maps, n);
                    if (stem != "") shared[i] = Surface(stem, cut.Contains(stem), model, kind, tall);
                }
                r.sharedMaterials = shared;
                // small plants throw a shadow only from close by; everything else always
                r.shadowCastingMode = small && level > 0 ? ShadowCastingMode.Off : kind == "plant" || kind == "tree" ? ShadowCastingMode.TwoSided : ShadowCastingMode.On;
                r.receiveShadows = true;
                r.lightProbeUsage = LightProbeUsage.Off;
            }

            // from how far each level shows (metres at a detail bias of 1, for the model at its own size)
            float[] far = small ? new[] { 5f, 12f, 38f } : kind == "plant" ? new[] { 10f, 26f, 110f } : new[] { 10f, 28f, 160f };
            var group = go.AddComponent<LODGroup>();
            var first = new List<LOD>();
            for (int i = 0; i < 3; i++)
                if (levels[i].Count > 0) first.Add(new LOD(0.5f / (i + 1), levels[i].ToArray()));
            if (first.Count == 0)
            {
                Object.Destroy(go);
                return null;
            }
            group.SetLODs(first.ToArray());
            group.RecalculateBounds();
            float across = Mathf.Max(group.size, 0.01f);
            float view = 2f * Mathf.Tan(55f * 0.5f * Mathf.Deg2Rad);
            var lods = new List<LOD>();
            float last = 0.95f;
            for (int i = 0, k = 0; i < 3; i++)
            {
                if (levels[i].Count == 0) continue;
                // a tree by how much of the view it fills, whatever its size; the rest by distance
                float share = kind == "tree" ? TreeShare[i] : far[i] > 0f ? across / (far[i] * view) : 0.004f;
                share = Mathf.Min(share, last * 0.8f);
                last = share;
                lods.Add(new LOD(share, first[k++].renderers) { fadeTransitionWidth = 0.25f });
            }
            group.SetLODs(lods.ToArray());
            group.fadeMode = LODFadeMode.CrossFade;
            group.animateCrossFading = true;
            templates[model] = go;
            return go;
        }

        /// <summary>Which level of detail a part belongs to: the "_lod1" in its name or in a parent's.</summary>
        static int LevelOf(Transform t, Transform root)
        {
            for (; t != null && t != root; t = t.parent)
            {
                int at = t.name.LastIndexOf("_lod");
                if (at >= 0 && at + 4 < t.name.Length && t.name[at + 4] >= '0' && t.name[at + 4] <= '2') return t.name[at + 4] - '0';
            }
            return -1;
        }

        /// <summary>The surface of one scan's material: leaf cards (cut to shape) or solid wood and stone.</summary>
        static Material Surface(string stem, bool leaf, string model, string kind, float tall)
        {
            bool sways = kind == "tree" || kind == "plant";
            string key = sways ? stem + "|" + model : stem;
            if (surfaces.TryGetValue(key, out var m)) return m;
            m = new Material(G.Shader(leaf ? "JadeFoliage" : "JadeScan")) { name = key };
            m.mainTexture = G.Tex("nature2/" + stem + (leaf ? "_diff.png" : "_diff.jpg"));
            var nor = G.Tex("nature2/" + stem + "_nor.jpg");
            if (nor != null) m.SetTexture("_BumpTex", nor);
            var arm = G.Tex("nature2/" + stem + "_arm.jpg");
            if (arm != null) m.SetTexture("_ArmTex", arm);
            if (kind == "tree") m.SetVector("_Sway", new Vector4(0.03f * tall, 0.004f * tall, tall, 1.0f));
            else if (kind == "plant") m.SetVector("_Sway", new Vector4(0.05f * tall, 0.012f * tall, tall, 1.6f));
            if (leaf)
            {
                // a tree's cards are lit as one rounded crown (their normals are made so); a plant's each by its own side
                m.SetFloat("_Flip", kind == "tree" ? 0f : 1f);
                m.SetFloat("_Back", 0.6f);
            }
            m.enableInstancing = true;
            surfaces[key] = m;
            return m;
        }

        /// <summary>How tall and how wide an old model stands (metres, with its own scale).</summary>
        static Vector2 Measure(GameObject prefab)
        {
            if (prefab == null) return Vector2.zero;
            if (measured.TryGetValue(prefab, out var v)) return v;
            var b = new Bounds();
            bool any = false;
            var inv = prefab.transform.worldToLocalMatrix;
            foreach (var mf in prefab.GetComponentsInChildren<MeshFilter>(true))
            {
                if (mf.sharedMesh == null) continue;
                var mat = inv * mf.transform.localToWorldMatrix;
                var mb = mf.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var c = mb.center + Vector3.Scale(mb.extents, new Vector3((i & 1) == 0 ? -1f : 1f, (i & 2) == 0 ? -1f : 1f, (i & 4) == 0 ? -1f : 1f));
                    c = mat.MultiplyPoint3x4(c);
                    if (!any) b = new Bounds(c, Vector3.zero);
                    else b.Encapsulate(c);
                    any = true;
                }
            }
            Vector3 s = prefab.transform.localScale;
            v = any ? new Vector2(b.max.y * s.y, Mathf.Max(b.size.x * s.x, b.size.z * s.z)) : Vector2.zero;
            measured[prefab] = v;
            return v;
        }

        static uint Hash(int seed)
        {
            uint h = (uint)seed * 2654435761u + 0x9E3779B9u;
            h ^= h >> 15;
            h *= 2246822519u;
            h ^= h >> 13;
            return h;
        }

        static float Next(ref uint h)
        {
            h = h * 1664525u + 1013904223u;
            return (h >> 8) / 16777216f;
        }
    }
}
