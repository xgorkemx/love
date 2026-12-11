using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Constantinople rebuilt for this client (tools/unity/city): a kit of
    /// buildings modelled in Blender, no two houses alike, with texture
    /// coordinates in metres, tangents and baked occlusion.  The placements
    /// are in StreamingAssets/world/city2.json; each takes the spot of one
    /// model of the old city, which world.json still lists (the Godot client
    /// builds from the same file) and this client then leaves out.
    /// </summary>
    public static class City2
    {
        static object manifest;      // model name -> size, colliders, lights
        static object surfaces;      // surface name -> [texture set, tint, metres per repeat, roughness, metal, emission, pattern]
        static object plan;          // east_of, replaces, models
        static HashSet<string> replaced;
        static float eastOf;
        static readonly Dictionary<string, Material> cache = new Dictionary<string, Material>();

        /// <summary>True when the kit and its plan are both in this build.</summary>
        public static bool Ready
        {
            get
            {
                if (plan != null) return replaced != null;
                plan = new object();
                var man = Resources.Load<TextAsset>("G/city2/city2");
                var mats = Resources.Load<TextAsset>("G/city2/materials");
                string file = Path.Combine(Application.streamingAssetsPath, "world", "city2.json");
                if (man == null || mats == null || !File.Exists(file)) return false;
                manifest = MiniJson.Parse(man.text);
                surfaces = MiniJson.Parse(mats.text);
                plan = MiniJson.Parse(File.ReadAllText(file));
                eastOf = J.F(plan, "east_of");
                replaced = new HashSet<string>();
                foreach (object p in J.L(J.Get(plan, "replaces"))) replaced.Add(J.S(p));
                return true;
            }
        }

        /// <summary>Is this model of the old city (path, Godot x) one the kit replaces?</summary>
        public static bool Replaces(string path, float godotX) => Ready && godotX > eastOf && replaced.Contains(path);

        public static List<object> Models => Ready ? J.L(J.Get(plan, "models")) : new List<object>();

        public static object Entry(string name) => Ready ? J.Get(manifest, name) : null;

        static Texture2D Map(string set, string file)
        {
            var t = G.Tex("materials/" + set + "/" + file);
            if (t != null) t.wrapMode = TextureWrapMode.Repeat;
            return t;
        }

        static Material Make(string surface, string model, Texture ao)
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
        public static void Fix(GameObject go, string model)
        {
            Texture ao = null;
            if (J.B(Entry(model), "ao"))
            {
                ao = G.Tex("city2/" + model + "_ao.jpg");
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
}
