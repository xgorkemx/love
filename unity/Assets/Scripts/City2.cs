using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// A city rebuilt for this client from a kit of buildings modelled in
    /// Blender, no two houses alike, with texture coordinates in metres,
    /// tangents and baked occlusion. Two exist: Dunhuang (City1, kit in
    /// tools/unity/dunhuang, models in Resources/G/city1, placements in
    /// StreamingAssets/world/city1.json) and Constantinople (City2,
    /// tools/unity/city, G/city2, city2.json). Each placement takes the spot
    /// of a model of the old city, which world.json still lists (the Godot
    /// client builds from the same file) and this client then leaves out.
    /// A plan names the old city's ground either as everything east of a line
    /// ("east_of", Godot x) or as a box ("box": x0, x1, z0, z1 in Godot's axes),
    /// and may list pools of still water ("water") that mirror the city.
    /// </summary>
    public class CityKit
    {
        public readonly string Folder;
        object manifest;      // model name -> size, colliders, lights
        object surfaces;      // surface name -> [texture set, tint, metres per repeat, roughness, metal, emission, pattern]
        object plan;          // east_of or box, replaces, models, water
        HashSet<string> replaced;
        float eastOf = float.MaxValue;
        float[] box;
        readonly Dictionary<string, Material> cache = new Dictionary<string, Material>();

        public CityKit(string folder) { Folder = folder; }

        /// <summary>True when the kit and its plan are both in this build.</summary>
        public bool Ready
        {
            get
            {
                if (plan != null) return replaced != null;
                plan = new object();
                var man = Resources.Load<TextAsset>("G/" + Folder + "/" + Folder);
                var mats = Resources.Load<TextAsset>("G/" + Folder + "/materials");
                string file = Path.Combine(Application.streamingAssetsPath, "world", Folder + ".json");
                if (man == null || mats == null || !File.Exists(file)) return false;
                manifest = MiniJson.Parse(man.text);
                surfaces = MiniJson.Parse(mats.text);
                plan = MiniJson.Parse(File.ReadAllText(file));
                if (J.Get(plan, "east_of") != null) eastOf = J.F(plan, "east_of");
                var b = J.L(J.Get(plan, "box"));
                if (b.Count == 4) box = new[] { J.F(b[0]), J.F(b[1]), J.F(b[2]), J.F(b[3]) };
                replaced = new HashSet<string>();
                foreach (object p in J.L(J.Get(plan, "replaces"))) replaced.Add(J.S(p));
                return true;
            }
        }

        /// <summary>Is a point of the old world (Godot axes) on this city's ground?</summary>
        public bool Covers(float godotX, float godotZ)
        {
            if (box != null) return godotX > box[0] && godotX < box[1] && godotZ > box[2] && godotZ < box[3];
            return godotX > eastOf;
        }

        /// <summary>Is this model of the old city (path, Godot x and z) one the kit replaces?</summary>
        public bool Replaces(string path, float godotX, float godotZ) => Ready && replaced.Contains(path) && Covers(godotX, godotZ);

        public List<object> Models => Ready ? J.L(J.Get(plan, "models")) : new List<object>();

        /// <summary>The pools of still water: centre (Godot x, z), size (w, d), surface height, yaw in degrees.</summary>
        public List<object> Water => Ready ? J.L(J.Get(plan, "water")) : new List<object>();

        public object Entry(string name) => Ready ? J.Get(manifest, name) : null;

        static Texture2D Map(string set, string file)
        {
            var t = G.Tex("materials/" + set + "/" + file);
            if (t != null) t.wrapMode = TextureWrapMode.Repeat;
            return t;
        }

        Material Make(string surface, string model, Texture ao)
        {
            string key = surface + "|" + model;
            if (cache.TryGetValue(key, out var m)) return m;
            var e = J.L(J.Get(surfaces, surface));
            if (e.Count < 6)
            {
                cache[key] = null;
                return null;
            }
            string set = J.S(e[0]);
            var tint = J.L(e[1]);
            m = new Material(G.Shader("JadeBuilding")) { name = key };
            if (set != "")
            {
                m.mainTexture = Map(set, "diff.jpg");
                float per = Mathf.Max(0.1f, J.F(e[2], 1f));
                m.mainTextureScale = new Vector2(1f / per, 1f / per);
                var nor = Map(set, "nor.jpg");
                if (nor != null) m.SetTexture("_BumpTex", nor);
                var arm = Map(set, "arm.jpg");
                if (arm != null) m.SetTexture("_ArmTex", arm);
                m.SetFloat("_Vary", 0.55f);
            }
            m.SetColor("_Color", new Color(J.F(tint[0], 1f), J.F(tint[1], 1f), J.F(tint[2], 1f), 1f));
            // a texture set brings its own roughness map; the table's figure then only trims it
            m.SetFloat("_Rough", set != "" ? Mathf.Lerp(1f, J.F(e[3], 1f), 0.5f) : J.F(e[3], 1f));
            m.SetFloat("_Metal", J.F(e[4]));
            m.SetFloat("_Glow", J.F(e[5]));
            if (e.Count > 6) m.SetFloat("_Pattern", J.F(e[6]));
            m.SetFloat("_Grime", J.F(e[5]) > 0f ? 0f : 0.6f);
            if (ao != null) m.SetTexture("_AoTex", ao);
            m.enableInstancing = true;       // the same model placed many times draws in one call
            cache[key] = m;
            return m;
        }

        /// <summary>Give a placed kit model its surfaces (shared between all copies of that model).</summary>
        public void Fix(GameObject go, string model)
        {
            Texture ao = null;
            if (J.B(Entry(model), "ao"))
            {
                ao = G.Tex(Folder + "/" + model + "_ao.jpg");
                if (ao != null) ao.wrapMode = TextureWrapMode.Clamp;
            }
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var shared = r.sharedMaterials;
                for (int i = 0; i < shared.Length; i++)
                {
                    if (shared[i] == null) continue;
                    string n = shared[i].name;
                    int sp = n.IndexOf(' ');
                    if (sp > 0) n = n.Substring(0, sp);
                    int dot = n.IndexOf('.');
                    if (dot > 0) n = n.Substring(0, dot);
                    var m = Make(n, model, ao);
                    if (m != null) shared[i] = m;
                }
                r.sharedMaterials = shared;
            }
        }
    }

    /// <summary>Dunhuang, rebuilt from the Blender kit in tools/unity/dunhuang.</summary>
    public static class City1
    {
        public static readonly CityKit Kit = new CityKit("city1");
        public static bool Ready => Kit.Ready;
        public static List<object> Models => Kit.Models;
    }

    /// <summary>Constantinople, rebuilt from the Blender kit in tools/unity/city.</summary>
    public static class City2
    {
        public static readonly CityKit Kit = new CityKit("city2");
        public static bool Ready => Kit.Ready;
        public static List<object> Models => Kit.Models;
        public static object Entry(string name) => Kit.Entry(name);
        public static void Fix(GameObject go, string model) => Kit.Fix(go, model);
    }

    public static class Cities
    {
        public static readonly CityKit[] All = { City1.Kit, City2.Kit };

        /// <summary>Is this model of the old world (path, Godot position) rebuilt by one of the kits?</summary>
        public static bool Replaces(string path, float godotX, float godotZ)
        {
            foreach (var k in All) if (k.Replaces(path, godotX, godotZ)) return true;
            return false;
        }
    }
}
