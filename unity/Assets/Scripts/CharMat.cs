using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The materials people are made of. Every surface of a body is one of a
    /// few kinds (skin, hair, cloth, silk, leather, metal, gem, ...); a kind is
    /// a set of numbers for the Jade/Character shader, and a material is a
    /// kind in a colour with a texture. One shared material per combination.
    /// </summary>
    public static class CharMat
    {
        class Kind
        {
            public float Wrap, Spec, Gloss, Aniso, Rim, RimPower = 3f, Env, Glow, Grain = 1f;
            public Color Scatter = Color.clear;
            public float RimTint = 0.5f;          // how much of the surface colour the rim light takes
            public bool TintSpec, Fade, Solid;
            public string Texture = "";           // the grain when a design gives none
        }

        const string Tex = "characters/textures/";
        static readonly Dictionary<string, Kind> kinds = new Dictionary<string, Kind>
        {
            {"skin", new Kind { Wrap = 0.45f, Spec = 0.14f, Gloss = 18f, Rim = 0.22f, RimPower = 3.2f, RimTint = 0.6f, Scatter = new Color(0.62f, 0.2f, 0.12f) }},
            {"hair", new Kind { Wrap = 0.4f, Aniso = 0.5f, Gloss = 36f, Rim = 0.18f, RimPower = 2.6f }},
            {"eyes", new Kind { Wrap = 0.7f, Spec = 1.1f, Gloss = 90f, Rim = 0f }},
            {"cloth", new Kind { Wrap = 0.38f, Spec = 0.03f, Gloss = 8f, Rim = 0.3f, RimPower = 2.2f, Texture = Tex + "T_Grain_Cloth.png" }},
            {"wraps", new Kind { Wrap = 0.38f, Spec = 0.02f, Gloss = 8f, Rim = 0.2f, RimPower = 2.2f, Texture = Tex + "T_Grain_Wraps.png" }},
            {"straw", new Kind { Wrap = 0.35f, Spec = 0.08f, Gloss = 14f, Rim = 0.15f }},
            {"silk", new Kind { Wrap = 0.28f, Spec = 0.5f, Gloss = 26f, Rim = 0.55f, RimPower = 2.4f, RimTint = 0.75f, Texture = Tex + "T_Grain_Silk.png" }},
            // the worked cloth of the costumes (Fabrics lays a design over these)
            {"satin", new Kind { Wrap = 0.25f, Spec = 0.6f, Gloss = 46f, Rim = 0.4f, RimPower = 2.2f, RimTint = 0.8f, Env = 0.05f, Texture = Tex + "T_Grain_Silk.png" }},
            {"brocade", new Kind { Wrap = 0.3f, Spec = 0.3f, Gloss = 22f, Rim = 0.45f, RimPower = 2.4f, RimTint = 0.7f, Texture = Tex + "T_Grain_Silk.png" }},
            {"velvet", new Kind { Wrap = 0.55f, Spec = 0.04f, Gloss = 10f, Rim = 0.75f, RimPower = 1.9f, RimTint = 0.9f, Grain = 0.6f, Texture = Tex + "T_Grain_Cloth.png" }},
            {"linen", new Kind { Wrap = 0.42f, Spec = 0.02f, Gloss = 8f, Rim = 0.25f, RimPower = 2.2f, Texture = Tex + "T_Grain_Cloth.png" }},
            {"knit", new Kind { Wrap = 0.5f, Spec = 0f, Gloss = 8f, Rim = 0.5f, RimPower = 1.8f, RimTint = 0.4f, Texture = Tex + "T_Grain_Cloth.png" }},
            {"pattern", new Kind { Wrap = 0.3f, Spec = 0.35f, Gloss = 26f, Rim = 0.4f, RimPower = 2.4f, RimTint = 0.75f }},
            {"leather", new Kind { Wrap = 0.22f, Spec = 0.22f, Gloss = 20f, Rim = 0.12f, Texture = Tex + "T_Grain_Leather.png" }},
            {"polished", new Kind { Wrap = 0.18f, Spec = 0.5f, Gloss = 44f, Rim = 0.18f, Env = 0.08f, Texture = Tex + "T_Grain_Leather.png" }},
            {"lacquer", new Kind { Wrap = 0.12f, Spec = 0.9f, Gloss = 80f, Rim = 0.2f, Env = 0.2f, Texture = Tex + "T_Grain_Lamellar.png" }},
            {"plates", new Kind { Wrap = 0.06f, Spec = 0.95f, Gloss = 56f, Rim = 0.2f, Env = 0.5f, TintSpec = true, Texture = Tex + "T_Grain_Lamellar.png" }},
            {"metal", new Kind { Wrap = 0.06f, Spec = 1.1f, Gloss = 64f, Rim = 0.2f, Env = 0.6f, TintSpec = true, Grain = 0.6f, Texture = Tex + "T_Grain_Metal.png" }},
            {"trim", new Kind { Wrap = 0.15f, Spec = 0.7f, Gloss = 40f, Rim = 0.25f, Env = 0.3f, TintSpec = true, Texture = Tex + "T_Grain_Trim.png" }},
            {"gem", new Kind { Wrap = 0.3f, Spec = 1.4f, Gloss = 120f, Rim = 0.9f, RimPower = 2f, RimTint = 0.4f, Env = 0.4f, Glow = 0.35f }},
            {"jade", new Kind { Wrap = 0.5f, Spec = 0.7f, Gloss = 60f, Rim = 0.5f, RimPower = 2.4f, RimTint = 0.8f, Glow = 0.12f, Scatter = new Color(0.1f, 0.4f, 0.25f) }},
            {"fur", new Kind { Wrap = 0.6f, Spec = 0f, Gloss = 8f, Rim = 0.6f, RimPower = 1.6f, RimTint = 0.3f, Texture = Tex + "T_Grain_Cloth.png" }},
            {"glow", new Kind { Wrap = 0.5f, Spec = 0.4f, Gloss = 40f, Rim = 1.2f, RimPower = 1.8f, RimTint = 0.6f, Glow = 1.5f }},
            {"ice", new Kind { Wrap = 0.5f, Spec = 1.2f, Gloss = 90f, Rim = 1.1f, RimPower = 1.8f, RimTint = 0.4f, Glow = 0.5f, Fade = true }},
            {"veil", new Kind { Wrap = 0.6f, Spec = 0.2f, Gloss = 30f, Rim = 0.5f, RimPower = 2f, Fade = true }},
            // made in code, with no texture and no back faces to light
            {"jewel", new Kind { Wrap = 0.1f, Spec = 1.3f, Gloss = 70f, Rim = 0.35f, RimPower = 2.4f, Env = 0.65f, TintSpec = true, Solid = true }},
            {"stone", new Kind { Wrap = 0.3f, Spec = 1.5f, Gloss = 110f, Rim = 1f, RimPower = 1.8f, RimTint = 0.4f, Env = 0.35f, Glow = 0.45f, Solid = true }},
            {"cord", new Kind { Wrap = 0.3f, Spec = 0.15f, Gloss = 18f, Rim = 0.15f, Solid = true }},
            {"ink", new Kind { Wrap = 0.45f, Spec = 0f, Gloss = 8f, Rim = 0f, Fade = true }},
        };
        static readonly Dictionary<string, string> bySource = new Dictionary<string, string>
        {
            {"MI_Superhero_Male", "skin"}, {"MI_Superhero_Female", "skin"}, {"MI_Hair_1", "hair"}, {"MI_Hair_2", "hair"}, {"MI_Eyes", "eyes"},
            {"M_Straw", "straw"}, {"M_Wraps", "wraps"}, {"M_Leather", "leather"}, {"M_Leather2", "polished"}, {"M_Metal", "metal"},
            {"M_Silk", "silk"}, {"M_Silk2", "silk"}, {"M_Trim", "trim"}, {"M_Cloth", "cloth"}, {"M_Cloth2", "cloth"}, {"M_Tattoo", "ink"},
            {"M_Gem", "gem"}, {"M_Fur", "fur"}, {"M_Jade", "jade"}, {"M_Glow", "glow"}, {"M_Diamond", "pattern"}, {"M_Stars", "pattern"},
            {"M_Veil", "veil"}, {"M_Ice", "ice"}, {"AM_main", "plates"}, {"AM_trim", "trim"}, {"AM_accent", "leather"},
            {"M_HairSculpt", "hair"}, {"M_Orn_Gold", "metal"}, {"M_Orn_Jade", "jade"}, {"M_Orn_Ribbon", "silk"},
        };
        static readonly Dictionary<string, Material> cache = new Dictionary<string, Material>();

        public static int Count => cache.Count;
        public static bool Has(string kind) => kinds.ContainsKey(kind);

        /// <summary>A model's material name without the importer's " (Instance)" or ".001".</summary>
        public static string Clean(string materialName)
        {
            string n = materialName ?? "";
            int sp = n.IndexOf(' ');
            if (sp > 0) n = n.Substring(0, sp);
            int dot = n.IndexOf('.');
            if (dot > 0) n = n.Substring(0, dot);
            return n;
        }

        /// <summary>The kind of a body model's own material ("M_Silk" is silk); a grain texture decides for armour.</summary>
        public static string KindOf(string materialName, string texture = "")
        {
            string n = Clean(materialName);
            if (n.StartsWith("AM_") && texture != "")
            {
                if (texture.Contains("Lamellar") || texture.Contains("Metal")) return "plates";
                if (texture.Contains("Trim")) return "trim";
                if (texture.Contains("Leather")) return "leather";
                if (texture.Contains("Silk")) return "silk";
                if (texture.Contains("Cloth")) return "cloth";
            }
            return bySource.TryGetValue(n, out string k) ? k : "cloth";
        }

        /// <summary>The texture a model's material came with.</summary>
        public static Texture SourceTexture(Material m)
        {
            if (m == null) return null;
            foreach (string p in new[] { "baseColorTexture", "_BaseMap", "_MainTex" })
                if (m.HasProperty(p) && m.GetTexture(p) != null) return m.GetTexture(p);
            return null;
        }

        /// <summary>The colour a model's own material has (white when it names none).</summary>
        public static Color SourceColour(Material m)
        {
            if (m == null) return Color.white;
            foreach (string p in new[] { "baseColorFactor", "_BaseColor", "_Color" })
                if (m.HasProperty(p)) return m.GetColor(p);
            return Color.white;
        }

        /// <summary>
        /// The shared material of `kind` in colour `c` (its alpha counts for
        /// see-through kinds). `tex` is the grain; null takes the kind's own.
        /// </summary>
        public static Material Make(string kind, Color c, Texture tex = null, bool iris = false, Color irisColour = default(Color))
        {
            if (!kinds.TryGetValue(kind, out var k)) k = kinds[kind = "cloth"];
            if (tex == null && k.Texture != "") tex = G.Tex(k.Texture);
            // a colour may be over 1 (a tone over a dark texture), so the key keeps its numbers
            string key = kind + "|" + c.r.ToString("0.###") + "," + c.g.ToString("0.###") + "," + c.b.ToString("0.###") + "," + c.a.ToString("0.##") + "|" + (tex != null ? tex.GetInstanceID() : 0) +
                (iris ? "|" + ColorUtility.ToHtmlStringRGB(irisColour) : "");
            if (cache.TryGetValue(key, out var m) && m != null) return m;
            var shader = G.Shader(k.Fade ? "JadeCharacterFade" : "JadeCharacter");
            if (shader == null) return null;
            m = new Material(shader) { name = kind + " " + ColorUtility.ToHtmlStringRGB(c) };
            if (tex != null) m.SetTexture("_MainTex", tex);
            m.SetFloat("_Grain", tex != null ? k.Grain : 0f);
            Numbers(m, k, kind, c);
            m.SetFloat("_Aniso", k.Aniso);
            m.SetColor("_Scatter", k.Scatter);
            m.SetFloat("_Iris", iris ? 1f : 0f);
            if (iris) m.SetColor("_IrisColor", irisColour);
            cache[key] = m;
            return m;
        }

        /// <summary>A kind's numbers and grain on a material of another shader of the family (Jade/Fabric).</summary>
        public static void Numbers(Material m, string kind, Color c)
        {
            if (!kinds.TryGetValue(kind, out var k)) k = kinds[kind = "cloth"];
            Texture tex = k.Texture != "" ? G.Tex(k.Texture) : null;
            if (tex != null) m.SetTexture("_MainTex", tex);
            m.SetFloat("_Grain", tex != null ? k.Grain : 0f);
            Numbers(m, k, kind, c);
        }

        static void Numbers(Material m, Kind k, string kind, Color c)
        {
            m.SetColor("_Color", c);
            m.SetFloat("_Wrap", k.Wrap);
            m.SetFloat("_Spec", k.Spec);
            m.SetFloat("_Gloss", k.Gloss);
            m.SetFloat("_Rim", k.Rim);
            m.SetFloat("_RimPower", k.RimPower);
            m.SetFloat("_Env", k.Env);
            m.SetFloat("_Glow", k.Glow);
            var soft = new Color(Mathf.Min(1f, c.r), Mathf.Min(1f, c.g), Mathf.Min(1f, c.b));
            m.SetColor("_RimColor", Color.Lerp(Color.white, soft, k.RimTint));
            m.SetColor("_SpecTint", k.TintSpec ? Color.Lerp(Color.white, soft, 0.7f) : (kind == "hair" ? Color.Lerp(Color.white, soft, 0.5f) * 1.2f : Color.white));
            m.SetFloat("_Cull", 0f);              // the models' surfaces are two-sided
            m.SetFloat("_Flip", k.Solid ? 0f : 1f);
        }

        public static Color Hex(string hex)
        {
            return ColorUtility.TryParseHtmlString("#" + hex, out Color c) ? c : Color.white;
        }
    }
}
