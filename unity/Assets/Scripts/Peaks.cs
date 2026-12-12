using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Jade
{
    /// <summary>
    /// The great rock forms round the region (Godot's pc/scripts/world/peaks.gd,
    /// models from tools/pc/build_peaks.py): karst towers with pines on their
    /// heads, cliff walls, Danxia buttresses, an arch, crags, boulders and scree.
    /// world.json "peaks" says where each stands; peaks.json (G/peaks) gives each
    /// model's height and the upright cylinders that stand for it on the ground.
    /// Each model comes in two levels under one LOD group, all of them in one
    /// instanced material (Jade/Peak), so the same tower placed again costs
    /// little; the haze pales the far ones.  Pieces inside the walk limit
    /// ("solid") get their cylinders as colliders, the same ones the Godot
    /// client and the game server stand there.
    /// </summary>
    public static class Peaks
    {
        public static int Placed, Solid, Templates;
        /// <summary>Where each piece stands (Unity space) with its model name, for the tests.</summary>
        public static readonly List<KeyValuePair<string, Vector3>> Stands = new List<KeyValuePair<string, Vector3>>();

        static Transform shelf;
        static Material mat;
        static object kit;
        static readonly Dictionary<string, GameObject> templates = new Dictionary<string, GameObject>();

        public static void Build(Transform parent)
        {
            var list = J.L(J.Get(G.World, "peaks"));
            if (list.Count == 0) return;
            var text = Resources.Load<TextAsset>("G/peaks/peaks");
            var shader = G.Shader("JadePeak");
            if (text == null || shader == null)
            {
                Debug.LogWarning("[Jade] peaks: " + (text == null ? "peaks.json" : "the Jade/Peak shader") + " is not in this build");
                return;
            }
            kit = MiniJson.Parse(text.text);
            mat = new Material(shader) { name = "peak", enableInstancing = true };
            mat.mainTexture = G.Tex("materials/rock/diff.jpg");
            var root = new GameObject("Peaks").transform;
            root.SetParent(parent, false);
            foreach (object d in list)
            {
                string path = J.S(d, "m");
                var t = Template(path);
                if (t == null) continue;
                var go = Object.Instantiate(t, G.P(J.Get(d, "p")), G.Q(J.Get(d, "q")), root);
                go.name = Path.GetFileNameWithoutExtension(path);
                go.transform.localScale = Vector3.Scale(t.transform.localScale, G.Scale(J.Get(d, "s")));
                if (J.B(d, "solid")) Colliders(go.transform, J.Get(kit, go.name));
                Placed++;
                Stands.Add(new KeyValuePair<string, Vector3>(go.name, go.transform.position));
            }
            Debug.Log("[Jade] peaks: " + Placed + " placed (" + Solid + " solid) from " + Templates + " models");
        }

        /// <summary>The piece's upright cylinders (Godot local x, z, radius, height) as capsules reaching well into the ground.</summary>
        static void Colliders(Transform piece, object entry)
        {
            float s = Mathf.Max(0.01f, piece.localScale.x);
            foreach (object c in J.L(J.Get(entry, "colliders")))
            {
                var l = J.L(c);
                if (l.Count < 4) continue;
                float r = J.F(l[2]), h = Mathf.Min(J.F(l[3]), 60f / s) + 30f / s;
                var go = new GameObject("col");
                go.transform.SetParent(piece, false);
                go.transform.localPosition = new Vector3(-J.F(l[0]), h * 0.5f - 30f / s, J.F(l[1]));
                var cap = go.AddComponent<CapsuleCollider>();
                cap.radius = r;
                cap.height = Mathf.Max(h, r * 2f);
            }
            Solid++;
        }

        /// <summary>A model ready to copy: its two levels under one LOD group, the peak material on both.</summary>
        static GameObject Template(string path)
        {
            if (templates.TryGetValue(path, out var t)) return t;
            templates[path] = null;
            var prefab = G.Prefab(path);
            if (prefab == null) return null;
            if (shelf == null)
            {
                var s = new GameObject("PeaksShelf");
                s.SetActive(false);
                Object.DontDestroyOnLoad(s);
                shelf = s.transform;
            }
            var go = Object.Instantiate(prefab, shelf);
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            string name = Path.GetFileNameWithoutExtension(path);
            float tall = J.F(J.Get(kit, name), "height", 60f);
            var levels = new[] { new List<Renderer>(), new List<Renderer>() };
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                int lod = r.name.EndsWith("_lod1") || (r.transform.parent != null && r.transform.parent.name.EndsWith("_lod1")) ? 1 : 0;
                levels[lod].Add(r);
                var shared = r.sharedMaterials;
                for (int i = 0; i < shared.Length; i++) shared[i] = mat;
                r.sharedMaterials = shared;
                r.shadowCastingMode = lod == 0 ? ShadowCastingMode.On : ShadowCastingMode.Off;
                r.receiveShadows = true;
                r.lightProbeUsage = LightProbeUsage.Off;
                r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            }
            if (levels[0].Count == 0 && levels[1].Count == 0)
            {
                Object.Destroy(go);
                return null;
            }
            var group = go.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(0.5f, levels[0].ToArray()), new LOD(0.01f, levels[1].ToArray()) });
            group.RecalculateBounds();
            // the far level from about 5 heights away (as in Godot), small pieces gone past 480 m, the rest never
            float across = Mathf.Max(group.size, 0.01f);
            float view = 2f * Mathf.Tan(55f * 0.5f * Mathf.Deg2Rad);
            float near = Mathf.Clamp(5.2f * tall, 160f, 900f);
            float first = Mathf.Min(0.9f, across / (near * view));
            float last = tall < 30f ? across / (480f * view) : 0.0004f;
            group.SetLODs(new[]
            {
                new LOD(first, levels[0].ToArray()),
                new LOD(Mathf.Min(last, first * 0.5f), levels[1].ToArray()),
            });
            group.fadeMode = LODFadeMode.None;
            templates[path] = go;
            Templates++;
            return go;
        }
    }
}
