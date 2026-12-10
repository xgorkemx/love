using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The buildings' materials: the models name their surfaces ("wallstone",
    /// "rooftiles", "plaster_ochre", ...) and each name gets its texture set,
    /// tint and tile size here, the same table as the Godot client's Props.
    /// Plain coloured surfaces (gold, lead, glass, ...) keep the model's own.
    /// </summary>
    public static class Mats
    {
        static readonly Dictionary<string, float> Tile = new Dictionary<string, float>
        {
            {"wallstone", 3f}, {"rammed", 6f}, {"plaster", 3f}, {"paving", 3f}, {"rooftiles", 2.2f}, {"roofgrey", 2.2f},
            {"lacquer", 1.5f}, {"darkwood", 2f}, {"planks", 2f}, {"granite", 2f}, {"sandstone", 3f}, {"castle", 3f},
            {"rock", 4f}, {"dryground", 3f}, {"marble", 2.5f}, {"brick", 2f}, {"darkrock", 4f},
        };
        static readonly Dictionary<string, (string, Color)> Alias = new Dictionary<string, (string, Color)>
        {
            {"plaster_ochre", ("plaster", new Color(1f, 0.8f, 0.52f))}, {"plaster_rose", ("plaster", new Color(1f, 0.72f, 0.68f))},
            {"plaster_blue", ("plaster", new Color(0.74f, 0.86f, 1f))}, {"roofclay", ("rooftiles", new Color(1.3f, 0.8f, 0.6f))},
            {"limestone", ("sandstone", new Color(1.12f, 1.08f, 1f))},
            {"wood_ochre", ("planks", new Color(1.5f, 1.05f, 0.5f))}, {"wood_oxblood", ("planks", new Color(1.05f, 0.42f, 0.32f))},
            {"wood_cream", ("planks", new Color(1.75f, 1.6f, 1.3f))}, {"wood_slate", ("planks", new Color(0.8f, 0.95f, 1.05f))},
        };
        static readonly Dictionary<string, Color> TintOf = new Dictionary<string, Color>
        {
            {"rammed", new Color(1f, 0.9f, 0.78f)}, {"lacquer", new Color(1f, 0.55f, 0.5f)},
            {"rooftiles", new Color(0.62f, 0.72f, 0.6f)}, {"roofgrey", new Color(0.78f, 0.78f, 0.8f)},
        };
        static readonly Dictionary<string, Color> Roof = new Dictionary<string, Color>
        {
            {"gold", new Color(2.2f, 1.6f, 0.5f)}, {"jade", new Color(0.5f, 1.4f, 1.05f)},
            {"red", new Color(1.75f, 0.5f, 0.38f)}, {"blue", new Color(0.6f, 0.82f, 1.45f)},
        };
        static readonly Dictionary<string, string> RoofMat = new Dictionary<string, string>
        {
            {"roofgold", "gold"}, {"roofjade", "jade"}, {"roofred", "red"},
        };
        static readonly Dictionary<string, Material> cache = new Dictionary<string, Material>();

        static Material Make(string set, Color tint, bool twoSided)
        {
            string key = set + "|" + tint + "|" + twoSided;
            if (cache.TryGetValue(key, out var m)) return m;
            m = new Material(G.Shader("JadeTriplanar")) { name = key };
            var t = G.Tex("materials/" + set + "/diff.jpg");
            if (t != null)
            {
                t.wrapMode = TextureWrapMode.Repeat;
                m.mainTexture = t;
            }
            m.SetColor("_Color", tint);
            m.SetFloat("_Tile", 1f / Tile[set]);
            m.SetFloat("_Cull", twoSided ? 0f : 2f);
            m.enableInstancing = true;
            cache[key] = m;
            return m;
        }

        static string Clean(string materialName)
        {
            // importers may add " (Instance)" or a ".001" copy suffix
            string n = materialName;
            int sp = n.IndexOf(' ');
            if (sp > 0) n = n.Substring(0, sp);
            int dot = n.IndexOf('.');
            if (dot > 0) n = n.Substring(0, dot);
            return n;
        }

        /// <summary>The project's material for a surface called `name`, or null to keep the model's.</summary>
        static Material For(string name, string roofColour)
        {
            bool roofSurface = name == "rooftiles" || name == "roofgrey" || RoofMat.ContainsKey(name);
            if (roofSurface && roofColour != "" && Roof.ContainsKey(roofColour)) return Make("roofgrey", Roof[roofColour], true);
            if (RoofMat.TryGetValue(name, out var rc)) return Make("roofgrey", Roof[rc], true);
            if (Alias.TryGetValue(name, out var al)) return Make(al.Item1, al.Item2, al.Item1 == "rooftiles");
            if (Tile.ContainsKey(name))
                return Make(name, TintOf.TryGetValue(name, out var tc) ? tc : Color.white, name == "rooftiles" || name == "roofgrey" || name == "darkwood");
            return null;
        }

        /// <summary>A project material by name ("paving", "granite", ...).</summary>
        public static Material Named(string name) => For(name, "");

        /// <summary>Give every surface of a placed model its material (shared; nothing is copied per instance).</summary>
        public static void Fix(GameObject model, string roofColour = "")
        {
            foreach (var r in model.GetComponentsInChildren<Renderer>(true))
            {
                var shared = r.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < shared.Length; i++)
                {
                    if (shared[i] == null) continue;
                    var m = For(Clean(shared[i].name), roofColour);
                    if (m != null)
                    {
                        shared[i] = m;
                        changed = true;
                    }
                    else if (!shared[i].enableInstancing)
                    {
                        shared[i].enableInstancing = true;
                    }
                }
                if (changed) r.sharedMaterials = shared;
            }
        }
    }
}
