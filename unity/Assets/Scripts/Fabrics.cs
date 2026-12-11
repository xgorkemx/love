using System;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The worked cloth of the costumes: woven and embroidered designs made in
    /// this client (nothing is read from the models' own textures). A design
    /// is a kind of cloth (CharMat), a motif in a second colour, metal thread,
    /// sequins, a colour that runs down the garment and a band along its
    /// lowest edge; the motifs and the bands are painted here once, as small
    /// tiles, and laid by the Jade/Fabric shader in the garment's own space
    /// at rest. Looks names a design for a surface of a costume ("hex~name").
    /// </summary>
    public static class Fabrics
    {
        public class Design
        {
            public string Kind = "silk", Pattern = "", Colour2 = "ffffff", Thread = "f0cf70";
            public float Scale = 4f, Motif = 1f, Shine = 0.6f, Emboss = 0.5f, Sparkle, Twinkle;
            public string OmbreHex = "";
            public float OmbreAmount, OmbreFrom, OmbreTo = 0.5f;
            public string HemPattern = "", HemGround = "", HemThread = "f0cf70";
            public float HemLow, HemHigh;

            public Design Ombre(string hex, float amount, float from, float to)
            {
                OmbreHex = hex; OmbreAmount = amount; OmbreFrom = from; OmbreTo = to;
                return this;
            }

            public Design Hem(string pattern, string ground, string thread, float low, float high)
            {
                HemPattern = pattern; HemGround = ground; HemThread = thread; HemLow = low; HemHigh = high;
                return this;
            }
        }

        static Design D(string kind, string pattern, float scale, string colour2, string thread, float motif = 1f, float shine = 0.6f, float emboss = 0.5f, float sparkle = 0f, float twinkle = 0f)
        {
            return new Design { Kind = kind, Pattern = pattern, Scale = scale, Colour2 = colour2, Thread = thread, Motif = motif, Shine = shine, Emboss = emboss, Sparkle = sparkle, Twinkle = twinkle };
        }

        /// <summary>The designs, by name. The ground colour is the costume's own (Looks).</summary>
        public static readonly Dictionary<string, Design> Designs = new Dictionary<string, Design>
        {
            // Moonshadow: a shadow weave of wave scales, a satin sash, a band of waves at the ankle
            {"moon_suit", D("cloth", "scales", 7f, "222e55", "58c8d0", 0.85f, 0.25f, 0.7f).Hem("wave", "0d1226", "2ec4c0", 0f, 0.055f)},
            {"moon_panel", D("cloth", "twill", 9f, "33406c", "8e96a8", 0.8f, 0.1f, 0.8f)},
            {"moon_panel_f", D("silk", "scales", 8f, "3f86d0", "c8e8ff", 0.8f, 0.45f, 0.6f)},
            {"moon_sash", D("satin", "twill", 14f, "2cc8c2", "e4f4f8", 0.7f, 0.5f, 0.5f)},
            // Jade Ceremony: jade damask with gold thread; a pearl brocade gown that runs to pale jade, sewn with sequins
            {"jade_coat", D("brocade", "damask", 3.4f, "17705a", "d9b65a", 0.9f, 0.85f, 0.6f)},
            {"jade_gown", D("satin", "trellis", 4.2f, "e2f3e6", "e6cf86", 0.9f, 1f, 0.5f, 1f, 1.6f).Ombre("9fdcbc", 0.8f, 0.02f, 0.4f).Hem("vine", "bfead2", "d9b65a", 0f, 0.11f)},
            {"pearl_lace", D("silk", "trellis", 9f, "ffffff", "d9b65a", 0.6f, 0.5f, 0.4f)},
            {"weave", D("linen", "weave", 6f, "000000", "ffffff", 0.12f, 0f, 0.9f)},
            // Dune Wind: a striped robe edged with a key band; silks sewn with coins that run to wine at the foot
            {"dune_robe", D("linen", "stripes", 5f, "c7852a", "24327a", 0.9f, 0.2f, 0.5f).Hem("key", "24327a", "f0c048", 0f, 0.085f)},
            {"dune_sash", D("satin", "coins", 9f, "3345a0", "f0c048", 0.8f, 1f, 0.5f, 0.8f, 2f)},
            {"dune_silks", D("satin", "coins", 7.5f, "e8682c", "f6cf5a", 0.8f, 1.1f, 0.5f, 1.3f, 2.2f).Ombre("8a1f4a", 0.85f, 0.02f, 0.46f).Hem("dagger", "7a1a40", "f0c048", 0f, 0.07f)},
            {"dune_flame", D("silk", "stripes", 10f, "f8b45a", "f0c048", 0.8f, 0.6f, 0.4f)},
            // Harvest Fair: motley of teal and coral lozenges; a dress of plumes and ruffles turning to gold
            {"fair_motley", D("satin", "harlequin", 1.7f, "e8643c", "f0c64a", 1f, 0.9f, 0.35f, 0.5f, 1.5f)},
            {"fair_dark", D("velvet", "twill", 11f, "3a3054", "f0c64a", 0.7f, 0.1f, 0.7f)},
            {"fair_plume", D("satin", "plume", 5f, "f2c040", "f6e6b0", 1f, 0.8f, 0.6f, 0.7f, 1.8f).Ombre("1b6f9a", 0.65f, 0.02f, 0.42f)},
            {"fair_ruffle", D("silk", "pleat", 3.2f, "c4472a", "f6e6b0", 0.8f, 0.2f, 0.9f).Ombre("f2c040", 0.75f, 0.02f, 0.5f)},
            // Midnight Court: plum velvet damask with silver thread; the gown runs to black and is edged with scallops
            {"court_velvet", D("velvet", "damask", 3.6f, "41235a", "b8c4e0", 0.85f, 0.75f, 0.6f).Hem("vine", "170b22", "c8d0e0", 0f, 0.09f)},
            {"court_weave", D("cloth", "stripes", 14f, "2b1b44", "6fb8e8", 0.8f, 0.3f, 0.5f)},
            {"court_bodice", D("brocade", "trellis", 8f, "44245e", "cfd6e4", 0.9f, 1f, 0.6f)},
            {"court_gown", D("velvet", "damask", 3.2f, "41235a", "b8c4e0", 0.85f, 0.75f, 0.6f, 0.8f, 1.2f).Ombre("07050c", 0.9f, 0.02f, 0.5f).Hem("scallop", "110919", "c8d0e0", 0f, 0.1f)},
            // Stargazer: a night sky that deepens towards the hem, the stars in gold thread and sequins
            {"star_robe", D("silk", "stars", 2.3f, "2f97a2", "f2d89a", 0.9f, 1.2f, 0.4f, 1.7f, 2.6f).Ombre("071a34", 0.88f, 0.02f, 0.55f).Hem("key", "08283a", "d0824a", 0f, 0.08f)},
            {"star_gown", D("silk", "stars", 2.3f, "2f97a2", "f6d2b4", 0.9f, 1.2f, 0.4f, 1.7f, 2.6f).Ombre("071a34", 0.88f, 0.02f, 0.55f).Hem("scallop", "08283a", "e0b090", 0f, 0.09f)},
            // River Corsair: heavy navy twill with a brass wave band; striped breeches and sash
            {"corsair_coat", D("brocade", "twill", 10f, "20427a", "c89a4a", 0.8f, 0.2f, 0.85f).Hem("wave", "0e2242", "c89a4a", 0f, 0.08f)},
            {"corsair_stripe", D("cloth", "stripes", 9f, "30424f", "8a9aa8", 0.85f, 0.15f, 0.5f)},
            {"corsair_sash", D("satin", "stripes", 8f, "f2ead8", "c89a4a", 0.95f, 0.7f, 0.4f)},
            // Imperial Dawn: vermilion and purple brocade of lotus roundels in gold, ermine, a key band and a vine band
            {"dawn_regalia", D("brocade", "roundel", 3f, "de5226", "f4cc50", 0.9f, 1.3f, 0.7f, 0.6f, 1.4f).Hem("key", "5a2a8a", "f4cc50", 0f, 0.1f)},
            {"dawn_gown", D("brocade", "roundel", 3.2f, "7440ae", "f4cc50", 0.9f, 1.3f, 0.7f, 0.7f, 1.4f).Ombre("2a0f4a", 0.65f, 0.02f, 0.4f).Hem("vine", "c8321e", "f4cc50", 0f, 0.11f)},
            {"dawn_gold", D("satin", "trellis", 7f, "f8dc7a", "fff2b8", 0.8f, 1.2f, 0.5f, 0.5f, 1.5f)},
            {"ermine", D("fur", "ermine", 6f, "1a1614", "ffffff", 1f, 0f, 0.3f)},
            // Snowpass: glacier knit with snow crystals and a mountain band; a lilac coat frosted white at the hem
            {"snow_knit", D("knit", "snow", 4.5f, "f4f8fb", "e0f0ff", 0.95f, 0.4f, 0.5f, 0.5f, 1.5f).Hem("nordic", "1c5f78", "f4f8fb", 0f, 0.1f)},
            {"snow_coat", D("velvet", "snow", 4f, "ece2fa", "ffffff", 0.9f, 0.6f, 0.5f, 1.3f, 2.2f).Ombre("f6f2fc", 0.75f, 0.02f, 0.36f).Hem("nordic", "8a62b8", "f6f2fc", 0f, 0.1f)},
            // Sun Oracle: pleated linen edged in turquoise and gold; banded wraps
            {"oracle_linen", D("linen", "pleat", 3f, "d2c4a4", "f0c048", 0.75f, 0.2f, 1f).Hem("dagger", "1fa89a", "f0c048", 0f, 0.07f)},
            {"oracle_bands", D("silk", "bands", 5f, "e86a4a", "f0c048", 1f, 1f, 0.4f)},
        };

        public static Design Get(string name) => name != null && Designs.TryGetValue(name, out var d) ? d : null;

        // ------------------------------------------------------------ the rest position of a garment

        class Rest
        {
            public Mesh Mesh;
            public Vector2[] Spans;          // for each surface: its lowest edge (m) and 1 / its height
        }

        static readonly Dictionary<int, Rest> rests = new Dictionary<int, Rest>();
        public static int Garments => rests.Count;
        public static string LastSpan = "";

        /// <summary>
        /// Give a garment's mesh its rest position and normal in two spare
        /// channels (the shader lays the pattern there), and learn how high each
        /// of its surfaces reaches. The copy is shared by everyone who wears
        /// the garment. False when the mesh cannot be read.
        /// </summary>
        public static bool Prepare(Renderer r)
        {
            Mesh src = r is SkinnedMeshRenderer s ? s.sharedMesh : r.GetComponent<MeshFilter>() != null ? r.GetComponent<MeshFilter>().sharedMesh : null;
            if (src == null) return false;
            if (!rests.TryGetValue(src.GetInstanceID(), out var rest))
            {
                rest = new Rest();
                rests[src.GetInstanceID()] = rest;
                if (src.isReadable)
                {
                    var m = UnityEngine.Object.Instantiate(src);
                    m.name = src.name + " (rest)";
                    var v = new List<Vector3>();
                    var n = new List<Vector3>();
                    m.GetVertices(v);
                    m.GetNormals(n);
                    if (n.Count != v.Count)
                    {
                        m.RecalculateNormals();
                        m.GetNormals(n);
                    }
                    m.SetUVs(1, v);
                    m.SetUVs(2, n);
                    m.UploadMeshData(false);
                    rest.Mesh = m;
                    rest.Spans = new Vector2[m.subMeshCount];
                    for (int i = 0; i < m.subMeshCount; i++)
                    {
                        float lo = float.MaxValue, hi = float.MinValue;
                        foreach (int k in m.GetIndices(i))
                        {
                            float y = v[k].y;
                            if (y < lo) lo = y;
                            if (y > hi) hi = y;
                        }
                        if (lo > hi) lo = hi = 0f;
                        rest.Spans[i] = new Vector2(lo, 1f / Mathf.Max(0.05f, hi - lo));
                    }
                    rests[m.GetInstanceID()] = rest;      // asked again with the copy already on
                    LastSpan = src.name + " " + m.vertexCount + " vertices, surface 0 from " + rest.Spans[0].x.ToString("0.00") + " m, " + (1f / rest.Spans[0].y).ToString("0.00") + " m high";
                }
                else Debug.LogWarning("[Jade] the mesh of " + r.name + " cannot be read: its cloth stays plain");
            }
            if (rest.Mesh == null) return false;
            if (r is SkinnedMeshRenderer smr) { if (smr.sharedMesh != rest.Mesh) smr.sharedMesh = rest.Mesh; }
            else r.GetComponent<MeshFilter>().sharedMesh = rest.Mesh;
            return true;
        }

        /// <summary>The lowest edge and 1 / height of surface `i` of a prepared garment.</summary>
        public static Vector2 Span(Renderer r, int i)
        {
            Mesh m = r is SkinnedMeshRenderer s ? s.sharedMesh : r.GetComponent<MeshFilter>() != null ? r.GetComponent<MeshFilter>().sharedMesh : null;
            if (m == null || !rests.TryGetValue(m.GetInstanceID(), out var rest) || rest.Spans == null || i < 0 || i >= rest.Spans.Length) return new Vector2(0f, 1f);
            return rest.Spans[i];
        }

        // ------------------------------------------------------------ materials

        static readonly Dictionary<string, Material> cache = new Dictionary<string, Material>();
        public static int Count => cache.Count;

        /// <summary>
        /// The material of surface `slot` of a garment in a design and a ground
        /// colour; null when the garment cannot carry a pattern (the caller then
        /// makes the plain material of the kind).
        /// </summary>
        public static Material Make(string design, Color c, Renderer r, int slot)
        {
            var d = Get(design);
            if (d == null || !Prepare(r)) return null;
            Vector2 span = Span(r, slot);
            string key = design + "|" + ColorUtility.ToHtmlStringRGB(c) + "|" + span.x.ToString("0.000") + "," + span.y.ToString("0.000");
            if (cache.TryGetValue(key, out var m) && m != null) return m;
            var shader = G.Shader("JadeFabric");
            if (shader == null) return null;
            m = new Material(shader) { name = "fabric " + design };
            CharMat.Numbers(m, d.Kind, c);
            m.SetColor("_Color2", CharMat.Hex(d.Colour2));
            m.SetColor("_ThreadColor", CharMat.Hex(d.Thread));
            m.SetTexture("_PatTex", Pattern(d.Pattern));
            m.SetFloat("_PatScale", d.Scale);
            m.SetFloat("_Motif", d.Pattern == "" ? 0f : d.Motif);
            m.SetFloat("_Thread", d.Shine);
            m.SetFloat("_Emboss", d.Emboss);
            m.SetFloat("_Sparkle", d.Sparkle);
            m.SetFloat("_Twinkle", d.Twinkle);
            Color ombre = d.OmbreHex != "" ? CharMat.Hex(d.OmbreHex) : Color.black;
            ombre.a = d.OmbreHex != "" ? d.OmbreAmount : 0f;
            m.SetColor("_Ombre", ombre);
            m.SetVector("_OmbreRange", new Vector4(d.OmbreFrom, Mathf.Max(d.OmbreFrom + 0.01f, d.OmbreTo), 0f, 0f));
            bool hem = d.HemPattern != "" && d.HemHigh > d.HemLow;
            Color ground = hem ? CharMat.Hex(d.HemGround) : Color.black;
            ground.a = hem ? 1f : 0f;
            m.SetColor("_HemColor", ground);
            m.SetColor("_HemThread", CharMat.Hex(d.HemThread));
            if (hem)
            {
                m.SetTexture("_HemTex", Pattern(d.HemPattern));
                // a band's tile is as wide as `aspect` times the band is high
                float wide = (d.HemHigh - d.HemLow) * Aspect(d.HemPattern);
                m.SetVector("_Hem", new Vector4(d.HemLow, d.HemHigh, 1f / Mathf.Max(0.01f, wide), 0.005f));
            }
            m.SetVector("_Span", new Vector4(span.x, span.y, 0f, 0f));
            cache[key] = m;
            return m;
        }

        // ------------------------------------------------------------ the painted tiles

        const int Size = 256;
        const float AA = 1.3f / Size;
        static readonly Dictionary<string, Texture2D> tiles = new Dictionary<string, Texture2D>();
        public static int Tiles => tiles.Count;
        public static readonly string[] Motifs = { "scales", "plume", "damask", "trellis", "stripes", "coins", "harlequin", "stars", "twill", "roundel", "ermine", "snow", "pleat", "bands", "weave" };
        public static readonly string[] Bands = { "key", "vine", "scallop", "nordic", "wave", "dagger" };

        /// <summary>How many times wider than high a band's tile is.</summary>
        static float Aspect(string band) => band == "key" ? 4.6f : band == "vine" ? 4f : 2f;

        struct Px
        {
            public float M, T, S, H;         // motif, thread, sequin (0: none, else its own moment), height
        }

        static float Sm(float a, float b, float x)
        {
            float t = Mathf.Clamp01((x - a) / (b - a));
            return t * t * (3f - 2f * t);
        }
        static float Fr(float x) => x - Mathf.Floor(x);
        static float Near(float x) => x - Mathf.Round(x);                       // the signed way to the nearest whole number
        static float Fill(float d, float r, float aa = AA) => 1f - Sm(r - aa, r + aa, d);    // 1 inside a radius
        static float Line(float d, float half, float aa = AA) => 1f - Sm(half - aa, half + aa, Mathf.Abs(d));
        static float Rnd(int i, int j)
        {
            uint h = (uint)(i * 374761393 + j * 668265263 + 1274126177);
            h = (h ^ (h >> 13)) * 1274126177u;
            return ((h ^ (h >> 16)) & 0xffff) / 65535f;
        }
        static float Len(float x, float y) => Mathf.Sqrt(x * x + y * y);

        /// <summary>The tile of a motif or a band, painted when first asked for.</summary>
        public static Texture2D Pattern(string name)
        {
            if (string.IsNullOrEmpty(name)) return Texture2D.blackTexture;
            if (tiles.TryGetValue(name, out var t) && t != null) return t;
            Func<float, float, Px> f = Painter(name);
            bool band = Array.IndexOf(Bands, name) >= 0;
            var px = new Px[Size * Size];
            for (int y = 0; y < Size; y++)
                for (int x = 0; x < Size; x++)
                    px[y * Size + x] = f((x + 0.5f) / Size, (y + 0.5f) / Size);
            var cols = new Color32[Size * Size];
            for (int y = 0; y < Size; y++)
                for (int x = 0; x < Size; x++)
                {
                    Px p = px[y * Size + x];
                    // the relief: lit from the upper left
                    int xl = (x + Size - 1) % Size, xr = (x + 1) % Size;
                    int yu = band ? Mathf.Min(Size - 1, y + 1) : (y + 1) % Size, yd = band ? Mathf.Max(0, y - 1) : (y + Size - 1) % Size;
                    float slope = (px[yu * Size + xl].H - px[yd * Size + xr].H) * 1.6f;
                    cols[y * Size + x] = new Color(Mathf.Clamp01(p.M), Mathf.Clamp01(p.T), Mathf.Clamp01(p.S), Mathf.Clamp01(0.5f + slope * 0.5f));
                }
            t = new Texture2D(Size, Size, TextureFormat.RGBA32, true, true) { name = "fabric_" + name, anisoLevel = 4, filterMode = FilterMode.Trilinear };
            t.wrapModeU = TextureWrapMode.Repeat;
            t.wrapModeV = band ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            t.SetPixels32(cols);
            t.Apply(true, false);
            tiles[name] = t;
            return t;
        }

        /// <summary>How much of a tile its motif and its thread cover, 0-1 each (for the test walk).</summary>
        public static Vector2 Cover(string name)
        {
            var t = Pattern(name);
            if (t == null || !t.isReadable) return Vector2.zero;
            var c = t.GetPixels32();
            float m = 0f, th = 0f;
            for (int i = 0; i < c.Length; i++) { m += c[i].r; th += c[i].g; }
            return new Vector2(m / (c.Length * 255f), th / (c.Length * 255f));
        }

        static Func<float, float, Px> Painter(string name)
        {
            switch (name)
            {
                case "scales": return (u, v) => Scales(u, v, false);
                case "plume": return (u, v) => Scales(u, 1f - v, true);
                case "damask": return Damask;
                case "trellis": return Trellis;
                case "stripes": return Stripes;
                case "coins": return Coins;
                case "harlequin": return Harlequin;
                case "stars": return Stars();
                case "twill": return Twill;
                case "roundel": return Roundel;
                case "ermine": return Ermine;
                case "snow": return Snow;
                case "pleat": return Pleat;
                case "bands": return BandsOf;
                case "weave": return Weave;
                case "key": return Key;
                case "vine": return Vine;
                case "scallop": return Scallop;
                case "nordic": return Nordic;
                case "wave": return Wave;
                case "dagger": return Dagger;
            }
            return (u, v) => new Px();
        }

        // rows of overlapping rounds, the upper row over the lower: waves when they point up, plumes with an eye when they hang
        static Px Scales(float u, float v, bool eye)
        {
            const int N = 4, R = 8;
            float rh = 1f / R, rad = 0.5f / N * 1.1f;
            int kc = Mathf.FloorToInt(v / rh);
            for (int k = kc + 2; k >= kc - 1; k--)
            {
                float off = (k & 1) * 0.5f;
                int ic = Mathf.RoundToInt(u * N - off);
                for (int i = ic - 1; i <= ic + 1; i++)
                {
                    float dx = u - (i + off) / N, dy = v - k * rh;
                    float d = Len(dx, dy) / rad;
                    if (d >= 1f) continue;
                    var p = new Px { H = 1f - d };
                    float aa = AA / rad;
                    p.T = Line(d - 0.95f, 0.05f, aa);
                    if (eye)
                    {
                        float e = Len(dx, dy + rad * 0.52f) / rad;
                        p.M = Fill(e, 0.26f, aa);
                        p.T = Mathf.Max(p.T, Mathf.Max(Line(e - 0.34f, 0.035f, aa), Line(dx / rad, 0.03f, aa) * Sm(0.05f, 0.2f, -dy / rad + 0.2f) * 0.8f));
                        if (e < 0.14f) p.S = 0.2f + 0.8f * Rnd(i + 31, k);
                    }
                    else
                    {
                        p.M = (Sm(0.56f, 0.62f, d) - Sm(0.84f, 0.9f, d)) * 0.9f + Fill(d, 0.26f, aa) * 0.5f;
                        p.T = Mathf.Max(p.T, Line(d - 0.56f, 0.03f, aa) * 0.7f);
                    }
                    return p;
                }
            }
            return new Px();
        }

        // pointed ovals standing in a lattice, a flower and two leaves in each
        static Px Damask(float u, float v)
        {
            int row = Mathf.FloorToInt(v * 2f);
            float uo = u * 2f - (row & 1) * 0.5f;
            float x = (Fr(uo) - 0.5f) * 2f, y = (Fr(v * 2f) - 0.5f) * 2f;
            float half = 0.5f * (1f + Mathf.Cos(Mathf.PI * y));
            if (Mathf.Abs(x) > half)
            {
                // the oval of the row above or below, half a step along
                x -= Mathf.Sign(x);
                y -= 2f * Mathf.Sign(y == 0f ? 1f : y);
                half = 0.5f * (1f + Mathf.Cos(Mathf.PI * y));
            }
            float r = Mathf.Abs(x) / (half + 0.001f);
            var p = new Px();
            p.T = Sm(0.84f, 0.93f, r) * (1f - Sm(0.86f, 1f, Mathf.Abs(y)));
            float rho = Len(x * 1.35f, y), th = Mathf.Atan2(x * 1.35f, y);
            float petals = 0.3f + 0.15f * Mathf.Cos(6f * th);
            p.M = Fill(rho, petals, 0.02f);
            p.T = Mathf.Max(p.T, Mathf.Max(Line(rho - petals - 0.06f, 0.016f, 0.012f), Fill(rho, 0.085f, 0.015f)));
            float ly = Mathf.Abs(y) - 0.7f;
            float leaf = Len(x / 0.085f, ly / 0.15f);
            p.M = Mathf.Max(p.M, Fill(leaf, 1f, 0.12f));
            p.T = Mathf.Max(p.T, Line(leaf - 1.15f, 0.1f, 0.1f) * 0.8f);
            p.H = Mathf.Max(p.M * (1f - rho * 0.8f), p.T * 0.7f);
            return p;
        }

        // a lattice of slanting thread with a four-petalled flower in each lozenge
        static Px Trellis(float u, float v)
        {
            const float N = 4f;
            float s = (u + v) * N, t = (u - v) * N;
            float ds = Near(s), dt = Near(t);
            var p = new Px();
            p.T = Mathf.Max(Line(ds, 0.045f, 0.03f), Line(dt, 0.045f, 0.03f));
            if (Len(ds, dt) < 0.11f) p.S = 0.2f + 0.8f * Rnd(Mathf.RoundToInt(s) & 7, Mathf.RoundToInt(t) & 7);
            p.T = Mathf.Max(p.T, Fill(Len(ds, dt), 0.1f, 0.03f));
            float cs = Fr(s) - 0.5f, ct = Fr(t) - 0.5f;
            float px = cs + ct, py = cs - ct;
            float a = 0.17f, b = 0.13f;
            float petal = Mathf.Min(Mathf.Min(Len(px - a, py), Len(px + a, py)), Mathf.Min(Len(px, py - a), Len(px, py + a)));
            p.M = Fill(petal, b, 0.03f);
            p.T = Mathf.Max(p.T, Fill(Len(px, py), 0.055f, 0.025f));
            p.H = Mathf.Max(p.T, p.M * 0.6f);
            return p;
        }

        static Px Stripes(float u, float v)
        {
            float f = Fr(u * 4f);
            var p = new Px();
            p.M = Sm(0.14f, 0.16f, f) - Sm(0.54f, 0.56f, f);
            p.T = Mathf.Max(Mathf.Max(Line(f - 0.11f, 0.012f, 0.008f), Line(f - 0.59f, 0.012f, 0.008f)), Line(f - 0.8f, 0.01f, 0.008f) * 0.7f);
            p.H = p.M * 0.5f + p.T * 0.5f;
            return p;
        }

        // round coins sewn in offset rows
        static Px Coins(float u, float v)
        {
            int row = Mathf.FloorToInt(v * 4f);
            float uo = u * 4f - (row & 1) * 0.5f;
            int col = Mathf.FloorToInt(uo);
            float x = Fr(uo) - 0.5f, y = Fr(v * 4f) - 0.5f, d = Len(x, y);
            var p = new Px();
            p.T = Line(d - 0.235f, 0.035f, 0.02f);
            p.M = Fill(d, 0.2f, 0.02f);
            if (d < 0.17f) p.S = 0.2f + 0.8f * Rnd(col & 3, row);
            p.T = Mathf.Max(p.T, Fill(d, 0.05f, 0.02f));
            p.H = Mathf.Max(0f, 1f - d / 0.27f);
            return p;
        }

        // tall lozenges, every other one in the second colour, ruled in thread with a stud where they meet
        static Px Harlequin(float u, float v)
        {
            float x = u * 4f, y = v * 2f;
            float s = x + y, t = x - y;
            var p = new Px();
            p.M = ((Mathf.FloorToInt(s) + Mathf.FloorToInt(t)) & 1) == 1 ? 1f : 0f;
            float ds = Near(s), dt = Near(t);
            p.T = Mathf.Max(Line(ds, 0.03f, 0.02f), Line(dt, 0.03f, 0.02f));
            float stud = Len(ds, dt);
            p.T = Mathf.Max(p.T, Fill(stud, 0.1f, 0.02f));
            if (stud < 0.08f) p.S = 0.2f + 0.8f * Rnd(Mathf.RoundToInt(s) & 7, Mathf.RoundToInt(t) & 7);
            p.H = Mathf.Max(p.T, 0.25f * (1f - 2f * Mathf.Max(Mathf.Abs(Fr(s) - 0.5f), Mathf.Abs(Fr(t) - 0.5f))));
            return p;
        }

        // a night sky: four-pointed stars of several sizes and a dust of small ones
        static Func<float, float, Px> Stars()
        {
            var rnd = new System.Random(11);
            var big = new List<Vector4>();          // x, y, size, turn
            for (int i = 0; i < 12; i++)
                big.Add(new Vector4((float)rnd.NextDouble(), (float)rnd.NextDouble(), 0.03f + 0.045f * (float)rnd.NextDouble() * (float)rnd.NextDouble(), (float)rnd.NextDouble() * 0.5f));
            var dust = new List<Vector3>();
            for (int i = 0; i < 44; i++) dust.Add(new Vector3((float)rnd.NextDouble(), (float)rnd.NextDouble(), 0.005f + 0.007f * (float)rnd.NextDouble()));
            return (u, v) =>
            {
                var p = new Px();
                for (int i = 0; i < big.Count; i++)
                {
                    float dx = Near(u - big[i].x), dy = Near(v - big[i].y), size = big[i].z;
                    if (Mathf.Abs(dx) > size * 2.6f || Mathf.Abs(dy) > size * 2.6f) continue;
                    float c = Mathf.Cos(big[i].w), s = Mathf.Sin(big[i].w);
                    float x = Mathf.Abs(dx * c - dy * s), y = Mathf.Abs(dx * s + dy * c);
                    float star = Mathf.Sqrt(x) + Mathf.Sqrt(y);
                    star = star * star / size;                  // 1 on the star's edge
                    p.T = Mathf.Max(p.T, 1f - Sm(0.85f, 1.1f, star));
                    p.M = Mathf.Max(p.M, 0.55f * (1f - Sm(0f, 2.4f, Len(dx, dy) / size)));
                    if (star < 0.5f) p.S = 0.2f + 0.8f * Rnd(i, 7);
                }
                for (int i = 0; i < dust.Count; i++)
                {
                    float dx = Near(u - dust[i].x), dy = Near(v - dust[i].y);
                    if (Mathf.Abs(dx) > 0.02f || Mathf.Abs(dy) > 0.02f) continue;
                    float d = Len(dx, dy);
                    float dot = Fill(d, dust[i].z, 0.004f);
                    p.T = Mathf.Max(p.T, dot);
                    if (d < dust[i].z) p.S = 0.2f + 0.8f * Rnd(i, 19);
                }
                p.H = p.T;
                return p;
            };
        }

        // ribs that slant one way and then the other
        static Px Twill(float u, float v)
        {
            float t = Mathf.Abs(Fr(u * 8f) - 0.5f) * 2f;
            float rib = Fr(v * 24f + t * 1.5f);
            var p = new Px();
            p.M = Sm(0.3f, 0.45f, rib) - Sm(0.8f, 0.95f, rib);
            p.H = 0.5f + 0.5f * Mathf.Sin(rib * Mathf.PI * 2f);
            return p;
        }

        // round medallions in offset rows: a ring of pearls, a lotus of eight petals, a small lozenge between
        static Px Roundel(float u, float v)
        {
            int row = Mathf.FloorToInt(v * 2f);
            float uo = u * 2f - (row & 1) * 0.5f;
            int col = Mathf.FloorToInt(uo);
            float x = (Fr(uo) - 0.5f) * 2f, y = (Fr(v * 2f) - 0.5f) * 2f;
            float rho = Len(x, y), th = Mathf.Atan2(y, x);
            var p = new Px();
            p.T = Mathf.Max(Line(rho - 0.8f, 0.035f, 0.02f), Line(rho - 0.6f, 0.022f, 0.02f));
            float k = Near(th / (Mathf.PI * 2f) * 16f);
            float pearl = Len(rho - 0.7f, k * Mathf.PI * 2f * 0.7f / 16f);
            p.T = Mathf.Max(p.T, Fill(pearl, 0.04f, 0.02f));
            if (pearl < 0.035f) p.S = 0.2f + 0.8f * Rnd(Mathf.RoundToInt(th / (Mathf.PI * 2f) * 16f) + 16, col + row * 5);
            float petals = 0.27f + 0.22f * Mathf.Pow(Mathf.Abs(Mathf.Cos(4f * th)), 0.7f);
            p.M = Fill(rho, petals, 0.02f);
            p.T = Mathf.Max(p.T, Mathf.Max(Line(rho - 0.15f, 0.022f, 0.02f), Line(rho - petals - 0.045f, 0.014f, 0.015f) * 0.8f));
            float ax = 1f - Mathf.Abs(x), ay = 1f - Mathf.Abs(y);
            float loz = Mathf.Min(ax + ay, Mathf.Abs(x) + ay);
            p.M = Mathf.Max(p.M, Fill(loz, 0.13f, 0.02f));
            p.T = Mathf.Max(p.T, Line(loz - 0.17f, 0.018f, 0.015f));
            p.H = Mathf.Max(p.T, p.M * (0.75f - rho * 0.4f));
            return p;
        }

        // the black tails of ermine on white fur
        static Px Ermine(float u, float v)
        {
            int row = Mathf.FloorToInt(v * 4f);
            float uo = u * 3f - (row & 1) * 0.5f;
            float x = (Fr(uo) - 0.5f) / 3f * 4f, y = Fr(v * 4f) - 0.5f;      // in rows' heights
            var p = new Px();
            float tail = Len(x / (0.075f * (1.25f - (y + 0.05f) * 1.6f)), (y + 0.05f) / 0.24f);
            p.M = Fill(tail, 1f, 0.12f);
            p.M = Mathf.Max(p.M, Mathf.Max(Fill(Len(x, y - 0.27f), 0.04f, 0.015f), Fill(Len(Mathf.Abs(x) - 0.1f, y - 0.22f), 0.035f, 0.015f)));
            p.H = p.M * 0.4f;
            return p;
        }

        // six-armed snow crystals in offset rows, small ones between
        static Px Snow(float u, float v)
        {
            int row = Mathf.FloorToInt(v * 2f);
            float uo = u * 2f - (row & 1) * 0.5f;
            int col = Mathf.FloorToInt(uo);
            float x = (Fr(uo) - 0.5f) * 2f, y = (Fr(v * 2f) - 0.5f) * 2f;
            float rho = Len(x, y), a = Mathf.Atan2(x, y);
            float a6 = Mathf.Abs(Near(a / (Mathf.PI / 3f))) * (Mathf.PI / 3f);
            float along = rho * Mathf.Cos(a6), across = rho * Mathf.Sin(a6);
            var p = new Px();
            p.M = Line(across, 0.035f, 0.02f) * (1f - Sm(0.62f, 0.66f, along));
            foreach (var barb in new[] { new Vector2(0.26f, 0.17f), new Vector2(0.44f, 0.11f) })
            {
                float b = Line(across - (along - barb.x) * 1.3f, 0.03f, 0.02f) * Sm(barb.x - 0.01f, barb.x + 0.02f, along) * (1f - Sm(barb.y, barb.y + 0.03f, across));
                p.M = Mathf.Max(p.M, b);
            }
            p.T = Fill(rho, 0.085f, 0.02f);
            float tip = Len(along - 0.7f, across);
            p.T = Mathf.Max(p.T, Fill(tip, 0.05f, 0.02f));
            if (tip < 0.045f || rho < 0.06f) p.S = 0.2f + 0.8f * Rnd(col + row * 3, Mathf.RoundToInt(a / (Mathf.PI / 3f)) + 9);
            // the small crystals where four big ones leave room
            float ax = 1f - Mathf.Abs(x), ay = 1f - Mathf.Abs(y);
            float small = Mathf.Min(Len(ax, ay), Len(x, ay));
            float cross = Mathf.Min(Mathf.Min(Mathf.Abs(ax), Mathf.Abs(ay)), Mathf.Min(Mathf.Abs(x), Mathf.Abs(ay)));
            p.M = Mathf.Max(p.M, Line(cross, 0.025f, 0.02f) * Fill(small, 0.13f, 0.02f));
            if (small < 0.04f) p.S = 0.2f + 0.8f * Rnd(col + 40, row);
            p.H = Mathf.Max(p.M, p.T) * 0.6f;
            return p;
        }

        // fine pressed folds
        static Px Pleat(float u, float v)
        {
            float f = Fr(u * 16f);
            return new Px { H = f, M = Mathf.Max(Sm(0.7f, 1f, f) * 0.9f, (1f - Sm(0f, 0.1f, f)) * 0.5f) };
        }

        // level bands of colour between lines of thread, a row of small squares in the broad one
        static Px BandsOf(float u, float v)
        {
            float f = Fr(v * 2f);
            var p = new Px();
            p.M = (Sm(0.38f, 0.39f, f) - Sm(0.61f, 0.62f, f)) + Sm(0.84f, 0.85f, f) * 0.5f;
            p.T = Mathf.Max(Mathf.Max(Line(f - 0.36f, 0.02f, 0.008f), Line(f - 0.64f, 0.02f, 0.008f)), Line(f - 0.82f, 0.015f, 0.008f) * 0.8f);
            float sq = Mathf.Max(Mathf.Abs(Fr(u * 16f) - 0.5f) * 0.0625f * 2f, Mathf.Abs(f - 0.5f) * 0.5f);
            p.T = Mathf.Max(p.T, Fill(sq * 16f, 0.42f, 0.06f));
            p.H = Mathf.Max(p.T, p.M * 0.3f);
            return p;
        }

        // threads over and under: a relief, and the faintest check
        static Px Weave(float u, float v)
        {
            float fu = u * 32f, fv = v * 32f;
            bool over = ((Mathf.FloorToInt(fu) + Mathf.FloorToInt(fv)) & 1) == 0;
            float h = over ? Mathf.Sin(Mathf.PI * Fr(fu)) : Mathf.Sin(Mathf.PI * Fr(fv)) * 0.7f;
            return new Px { H = h, M = over ? 0f : 1f };
        }

        // ---- the bands (u runs along the edge, v from its foot to its head)

        static readonly string[] fret =
        {
            "1111111.",
            "1.....1.",
            "1.111.1.",
            "1.1.1.1.",
            "1.1...1.",
            "1.11111.",
            "1.......",
        };

        // a running key
        static Px Key(float u, float v)
        {
            float fx = Fr(u * 2f) * 8f, fy = (1f - v) * 9f - 1f;
            int cx = Mathf.Clamp(Mathf.FloorToInt(fx), 0, 7), cy = Mathf.FloorToInt(fy);
            var p = new Px();
            if (cy >= 0 && cy < 7 && fret[cy][cx] == '1') p.T = 1f;
            p.H = p.T;
            return p;
        }

        // a winding stem with a flower in every bend
        static Px Vine(float u, float v)
        {
            const float A = 4f;
            float w = Mathf.PI * 4f;
            float sv = 0.5f + 0.2f * Mathf.Sin(w * u), slope = 0.2f * w * Mathf.Cos(w * u) / A;
            var p = new Px();
            p.T = Line((v - sv) / Mathf.Sqrt(1f + slope * slope), 0.04f, 0.02f);
            for (int k = 0; k < 4; k++)
            {
                float uk = (k + 0.5f) / 4f, side = (k & 1) == 0 ? -1f : 1f;
                float dx = Near(u - uk) * A, dy = v - (0.5f + side * 0.22f);
                float d = Len(dx, dy), th = Mathf.Atan2(dy, dx);
                float petals = 0.15f + 0.05f * Mathf.Cos(5f * th);
                p.M = Mathf.Max(p.M, Fill(d, petals, 0.02f));
                p.T = Mathf.Max(p.T, Mathf.Max(Line(d - petals - 0.035f, 0.016f, 0.015f), Fill(d, 0.05f, 0.02f)));
                // a leaf either side, along the stem
                for (int s = -1; s <= 1; s += 2)
                {
                    float lx = dx - s * 0.36f, ly = v - (0.5f + side * -0.02f);
                    float leaf = Len(lx / 0.14f, (ly - s * side * lx * 0.5f) / 0.07f);
                    p.T = Mathf.Max(p.T, Fill(leaf, 1f, 0.15f) * 0.9f);
                }
            }
            p.H = Mathf.Max(p.T, p.M * 0.6f);
            return p;
        }

        // hanging rounds with a bead under each
        static Px Scallop(float u, float v)
        {
            float x = (Fr(u * 2f) - 0.5f), y = v - 1f;                // one round is as wide as the band is high
            float d = Len(x, y);
            var p = new Px();
            p.M = Fill(d, 0.5f, 0.02f) * 0.8f;
            p.T = Mathf.Max(Line(d - 0.5f, 0.03f, 0.015f), Line(d - 0.36f, 0.018f, 0.015f));
            p.T = Mathf.Max(p.T, Mathf.Max(Fill(Len(x, v - 0.36f), 0.05f, 0.015f), Fill(Len(Mathf.Abs(x) - 0.5f, v - 0.62f), 0.04f, 0.015f)));
            p.T = Mathf.Max(p.T, Fill(Len(x, y), 0.14f, 0.02f) * 0.8f);
            p.H = Mathf.Max(p.T, p.M * 0.4f);
            return p;
        }

        // mountain lines above and below a row of lozenges
        static Px Nordic(float u, float v)
        {
            float f = Fr(u * 4f), tri = Mathf.Abs(f - 0.5f) * 2f;     // 0 in the middle of a step, 1 at its ends
            var p = new Px();
            p.T = Mathf.Max(Line(v - (0.86f - 0.12f * tri), 0.035f, 0.015f), Line(v - (0.14f + 0.12f * tri), 0.035f, 0.015f));
            float loz = Mathf.Abs(f - 0.5f) + Mathf.Abs(v - 0.5f) * 0.5f;
            p.T = Mathf.Max(p.T, Line(loz - 0.12f, 0.022f, 0.012f));
            p.M = Fill(loz, 0.06f, 0.012f);
            p.T = Mathf.Max(p.T, Fill(Len((tri - 1f) * 0.5f, v - 0.5f), 0.045f, 0.015f));
            p.H = Mathf.Max(p.T, p.M);
            return p;
        }

        // two running waves, the lower part filled
        static Px Wave(float u, float v)
        {
            float w = Mathf.PI * 2f * 4f;
            float crest = 0.56f + 0.17f * Mathf.Sin(w * u) + 0.05f * Mathf.Sin(w * u * 2f + 1f);
            var p = new Px();
            p.T = Mathf.Max(Line(v - crest, 0.045f, 0.02f), Line(v - (crest - 0.27f), 0.028f, 0.02f) * 0.85f);
            p.M = (1f - Sm(crest - 0.02f, crest + 0.02f, v)) * 0.55f;
            p.H = Mathf.Max(p.T, p.M * 0.4f);
            return p;
        }

        // a row of pointed leaves standing on the edge
        static Px Dagger(float u, float v)
        {
            float f = Fr(u * 4f), tri = 1f - Mathf.Abs(f - 0.5f) * 2f;   // 1 at the point
            float edge = 0.08f + tri * 0.8f;
            var p = new Px();
            p.M = (1f - Sm(edge - 0.02f, edge + 0.02f, v)) * 0.9f;
            p.T = Line((v - edge) * 0.55f, 0.022f, 0.012f);
            p.T = Mathf.Max(p.T, Fill(Len((f < 0.5f ? f : f - 1f) * 0.5f, v - 0.72f), 0.045f, 0.015f));
            p.T = Mathf.Max(p.T, Line(f - 0.5f, 0.02f, 0.012f) * (1f - Sm(0.5f, 0.6f, v)) * 0.7f);
            p.H = Mathf.Max(p.T, p.M * 0.4f);
            return p;
        }
    }
}
