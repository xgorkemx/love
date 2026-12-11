using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Item pictures, drawn in code as the Godot client does (ItemIcon): one
    /// white-and-grey pictogram per kind of thing, coloured when shown.
    /// </summary>
    public static class Icons
    {
        const int Size = 64, Over = 3, Big = Size * Over;
        static readonly Dictionary<string, Texture2D> cache = new Dictionary<string, Texture2D>();
        static float[] cover, grey;

        /// <summary>Which pictogram an item uses.</summary>
        public static string ShapeFor(string k)
        {
            object it = Items.Item(k);
            if (J.Has(it, "look") && Items.Has(J.S(it, "look")) && J.S(it, "look") != k) return ShapeFor(J.S(it, "look"));
            switch (J.S(it, "kind"))
            {
                case "equip":
                    string s = J.S(it, "slot");
                    var jewel = Jewels.Of(k);
                    if (jewel != null) return s + "_" + jewel.Form;      // every set has its own drawing
                    if (s != "weapon") return s;
                    return Arms.Of(k)?.Shape ?? "jian";      // a dao, a jian, a spear, a bow or a longsword
                case "consumable":
                    object heal = J.Get(it, "heal");
                    return J.Has(heal, "mp") && !J.Has(heal, "hp") ? "potion_mp" : "potion_hp";
                case "trophy":
                    return "trophy";
                case "alchemy":
                    return k.EndsWith("_elixir") ? "potion_hp" : "gem";
            }
            string n = k.ToLowerInvariant();
            if (n.Contains("tusk") || n.Contains("fang") || n.Contains("claw") || n.Contains("horn")) return "tusk";
            if (n.Contains("hide") || n.Contains("pelt") || n.Contains("fur") || n.Contains("leather") || n.Contains("silk")) return "hide";
            return "ore";
        }

        static readonly Color[] Metals =
        {
            new Color(0.62f, 0.6f, 0.56f), new Color(0.72f, 0.74f, 0.78f), new Color(0.55f, 0.7f, 0.9f),
            new Color(0.75f, 0.55f, 0.9f), new Color(0.95f, 0.75f, 0.35f), new Color(1f, 0.5f, 0.3f),
        };

        public static Color TintFor(string k)
        {
            if (ItemPics.Of(k) != null) return Color.white;      // its own picture is in its own colours
            if (Items.Kind(k) == "pet" && Pets.ItemPicture(k) != null) return Color.white;
            object it = Items.Item(k);
            if (J.Has(it, "look") && Items.Has(J.S(it, "look")) && J.S(it, "look") != k) return TintFor(J.S(it, "look"));
            string tint = J.S(it, "tint");
            if (tint != "" && ColorUtility.TryParseHtmlString(tint.StartsWith("#") ? tint : "#" + tint, out Color c)) return c;
            var jewel = Jewels.Of(k);
            if (jewel != null) return Color.Lerp(jewel.MetalColour, Color.white, 0.15f);
            switch (J.S(it, "kind"))
            {
                case "equip":
                    int cut = k.LastIndexOf('_');
                    int tier = 1;
                    if (cut >= 0) int.TryParse(k.Substring(cut + 1), out tier);
                    return Metals[Mathf.Clamp(tier - 1, 0, 5)];
                case "consumable":
                    return ShapeFor(k) == "potion_mp" ? new Color(0.4f, 0.6f, 1f) : new Color(0.95f, 0.35f, 0.32f);
                case "trophy":
                    return new Color(1f, 0.82f, 0.35f);
            }
            string shape = ShapeFor(k);
            if (shape == "tusk") return new Color(0.93f, 0.89f, 0.78f);
            if (shape == "ore") return new Color(0.66f, 0.7f, 0.76f);
            return new Color(0.72f, 0.58f, 0.42f);
        }

        /// <summary>
        /// The picture of an item: its own (ItemPics: a photograph of its model,
        /// or its drawing), and until that is made the pictogram of its kind.
        /// </summary>
        public static Texture2D For(string k)
        {
            var own = ItemPics.Of(k);
            if (own == null && Items.Kind(k) == "pet") own = Pets.ItemPicture(k);
            return own != null ? own : Shape(ShapeFor(k));
        }

        static readonly HashSet<string> OwnPictures = new HashSet<string>
        {
            "twin", "crescent", "lunge", "petals", "sunder", "thousand", "spark", "frost", "chain", "pillar", "thunder", "tempest",
            "bash", "stance", "breath", "charge", "thorns", "cry",
        };

        /// <summary>
        /// The picture of a skill (coloured by its element when shown). The
        /// first eighteen have drawings of their own; the others are the sign
        /// of what they do (a bolt, a wave, a ward...) with the emblem of their
        /// mastery in the corner.
        /// </summary>
        public static Texture2D Skill(string id)
        {
            if (OwnPictures.Contains(id)) return Shape("sk_" + id);
            var d = Skills.Get(id);
            if (d == null) return Shape("sk_" + id);
            string act = d.Act;
            if (act == "blast" && d.Row >= 4) act = "cap";
            return Shape("sk2_" + act + "_" + d.Path);
        }

        /// <summary>The emblem of a mastery (an element, the weapon, the guard).</summary>
        public static Texture2D Mastery(string id) => Shape("el_" + id);

        public static Texture2D Shape(string shape)
        {
            if (cache.TryGetValue(shape, out var t)) return t;
            if (cover == null)
            {
                cover = new float[Big * Big];
                grey = new float[Big * Big];
            }
            System.Array.Clear(cover, 0, cover.Length);
            ox = oy = 0f;
            sc = 1f;
            if (shape.StartsWith("sk2_"))
            {
                // the sign of the act, a little smaller, and the mastery's emblem in the lower right corner
                string rest = shape.Substring(4);
                int cut = rest.IndexOf('_');
                string act = rest.Substring(0, cut), mastery = rest.Substring(cut + 1);
                sc = 0.86f;
                Draw("act_" + act);
                sc = 1f;
                Disc(-1f, 0.79f, 0.79f, 0.25f);
                ox = 0.6f;
                oy = 0.6f;
                sc = 0.38f;
                Draw("el_" + mastery);
                ox = oy = 0f;
                sc = 1f;
            }
            else Draw(shape);
            var px = new Color32[Size * Size];
            for (int y = 0; y < Size; y++)
                for (int x = 0; x < Size; x++)
                {
                    float a = 0f, g = 0f;
                    for (int j = 0; j < Over; j++)
                        for (int i = 0; i < Over; i++)
                        {
                            int o = (y * Over + j) * Big + x * Over + i;
                            a += cover[o];
                            g += cover[o] * grey[o];
                        }
                    byte v = (byte)Mathf.Clamp(a > 0f ? 255f * g / a : 255f, 0f, 255f);
                    // textures start at the bottom row; the pictures are drawn top down
                    px[(Size - 1 - y) * Size + x] = new Color32(v, v, v, (byte)(255f * a / (Over * Over)));
                }
            t = new Texture2D(Size, Size, TextureFormat.RGBA32, false) { name = "icon_" + shape, wrapMode = TextureWrapMode.Clamp };
            t.SetPixels32(px);
            t.Apply();
            cache[shape] = t;
            return t;
        }

        // ------------------------------------------------------------ drawing, in a 0..1 square with y down

        static void Put(int x, int y, float g)
        {
            int o = y * Big + x;
            if (g < 0f)
            {
                cover[o] = 0f;
                return;
            }
            cover[o] = 1f;
            grey[o] = g;
        }

        // a drawing can be put down smaller and moved: (x, y) of the drawing lands at (ox + x * sc, oy + y * sc)
        static float ox, oy, sc = 1f;

        static void Each(float x0, float y0, float x1, float y1, float g, System.Func<float, float, bool> inside)
        {
            int ax = Mathf.Clamp(Mathf.FloorToInt((ox + x0 * sc) * Big), 0, Big - 1), bx = Mathf.Clamp(Mathf.CeilToInt((ox + x1 * sc) * Big), 0, Big - 1);
            int ay = Mathf.Clamp(Mathf.FloorToInt((oy + y0 * sc) * Big), 0, Big - 1), by = Mathf.Clamp(Mathf.CeilToInt((oy + y1 * sc) * Big), 0, Big - 1);
            for (int y = ay; y <= by; y++)
                for (int x = ax; x <= bx; x++)
                    if (inside(((x + 0.5f) / Big - ox) / sc, ((y + 0.5f) / Big - oy) / sc)) Put(x, y, g);
        }

        /// <summary>A filled outline; `g` is its brightness, below zero rubs out.</summary>
        static void Poly(float g, params float[] p)
        {
            float x0 = 1f, y0 = 1f, x1 = 0f, y1 = 0f;
            for (int i = 0; i < p.Length; i += 2)
            {
                x0 = Mathf.Min(x0, p[i]); x1 = Mathf.Max(x1, p[i]);
                y0 = Mathf.Min(y0, p[i + 1]); y1 = Mathf.Max(y1, p[i + 1]);
            }
            int n = p.Length / 2;
            Each(x0, y0, x1, y1, g, (x, y) =>
            {
                bool c = false;
                for (int i = 0, j = n - 1; i < n; j = i++)
                {
                    float xi = p[i * 2], yi = p[i * 2 + 1], xj = p[j * 2], yj = p[j * 2 + 1];
                    if ((yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c;
                }
                return c;
            });
        }

        static void Box(float g, float x0, float y0, float x1, float y1) => Poly(g, x0, y0, x1, y0, x1, y1, x0, y1);

        static void Disc(float g, float cx, float cy, float r) =>
            Each(cx - r, cy - r, cx + r, cy + r, g, (x, y) => (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r);

        /// <summary>Part of a circle's rim, between two angles in degrees (0 = right, 90 = down).</summary>
        static void Arc(float g, float cx, float cy, float r, float w, float a0 = 0f, float a1 = 360f)
        {
            float lo = r - w * 0.5f, hi = r + w * 0.5f;
            Each(cx - hi, cy - hi, cx + hi, cy + hi, g, (x, y) =>
            {
                float d = Mathf.Sqrt((x - cx) * (x - cx) + (y - cy) * (y - cy));
                if (d < lo || d > hi) return false;
                if (a1 - a0 >= 360f) return true;
                float a = Mathf.Atan2(y - cy, x - cx) * Mathf.Rad2Deg;
                a = Mathf.Repeat(a - a0, 360f);
                return a <= a1 - a0;
            });
        }

        static void Line(float g, float ax, float ay, float bx, float by, float w)
        {
            float r = w * 0.5f, dx = bx - ax, dy = by - ay, len = dx * dx + dy * dy;
            Each(Mathf.Min(ax, bx) - r, Mathf.Min(ay, by) - r, Mathf.Max(ax, bx) + r, Mathf.Max(ay, by) + r, g, (x, y) =>
            {
                float t = len > 0f ? Mathf.Clamp01(((x - ax) * dx + (y - ay) * dy) / len) : 0f;
                float px = ax + dx * t - x, py = ay + dy * t - y;
                return px * px + py * py <= r * r;
            });
        }

        /// <summary>A broken line through points (x, y, x, y, ...).</summary>
        static void Zig(float g, float w, params float[] p)
        {
            for (int i = 0; i + 3 < p.Length; i += 2) Line(g, p[i], p[i + 1], p[i + 2], p[i + 3], w);
        }

        static void Draw(string shape)
        {
            switch (shape)
            {
                // ---- skills: the Blade
                case "sk_twin":
                    Poly(1f, 0.14f, 0.2f, 0.24f, 0.14f, 0.86f, 0.74f, 0.8f, 0.84f);
                    Poly(0.78f, 0.86f, 0.2f, 0.76f, 0.14f, 0.14f, 0.74f, 0.2f, 0.84f);
                    break;
                case "sk_crescent":
                    Arc(1f, 0.5f, 0.78f, 0.56f, 0.13f, 205f, 335f);
                    Arc(0.7f, 0.5f, 0.78f, 0.36f, 0.06f, 215f, 325f);
                    break;
                case "sk_lunge":
                    Poly(1f, 0.92f, 0.5f, 0.56f, 0.36f, 0.56f, 0.64f);
                    Box(1f, 0.3f, 0.45f, 0.6f, 0.55f);
                    Line(0.7f, 0.06f, 0.3f, 0.36f, 0.3f, 0.045f);
                    Line(0.7f, 0.1f, 0.7f, 0.4f, 0.7f, 0.045f);
                    Line(0.7f, 0.04f, 0.5f, 0.2f, 0.5f, 0.045f);
                    break;
                case "sk_petals":
                    for (int i = 0; i < 5; i++)
                    {
                        float a = i * Mathf.PI * 2f / 5f - Mathf.PI * 0.5f;
                        Disc(i % 2 == 0 ? 1f : 0.82f, 0.5f + Mathf.Cos(a) * 0.26f, 0.5f + Mathf.Sin(a) * 0.26f, 0.17f);
                    }
                    Disc(0.55f, 0.5f, 0.5f, 0.1f);
                    break;
                case "sk_sunder":
                    Poly(1f, 0.5f, 0.04f, 0.6f, 0.14f, 0.57f, 0.56f, 0.43f, 0.56f, 0.4f, 0.14f);
                    Box(0.7f, 0.3f, 0.56f, 0.7f, 0.63f);
                    Zig(0.85f, 0.05f, 0.5f, 0.66f, 0.42f, 0.76f, 0.54f, 0.84f, 0.46f, 0.96f);
                    Zig(0.7f, 0.04f, 0.42f, 0.76f, 0.24f, 0.84f);
                    Zig(0.7f, 0.04f, 0.54f, 0.84f, 0.74f, 0.9f);
                    break;
                case "sk_thousand":
                    for (int i = 0; i < 6; i++)
                        Line(i % 2 == 0 ? 1f : 0.75f, 0.12f + i * 0.045f, 0.9f - i * 0.1f, 0.62f + i * 0.055f, 0.56f - i * 0.09f, 0.045f);
                    break;
                // ---- the Storm
                case "sk_spark":
                    Disc(0.75f, 0.3f, 0.7f, 0.17f);
                    Disc(1f, 0.3f, 0.7f, 0.09f);
                    Zig(1f, 0.07f, 0.4f, 0.6f, 0.62f, 0.46f, 0.52f, 0.36f, 0.9f, 0.1f);
                    break;
                case "sk_frost":
                    Arc(0.7f, 0.5f, 0.5f, 0.4f, 0.05f);
                    for (int i = 0; i < 3; i++)
                    {
                        float a = i * Mathf.PI / 3f;
                        Line(1f, 0.5f - Mathf.Cos(a) * 0.32f, 0.5f - Mathf.Sin(a) * 0.32f, 0.5f + Mathf.Cos(a) * 0.32f, 0.5f + Mathf.Sin(a) * 0.32f, 0.06f);
                    }
                    Disc(1f, 0.5f, 0.5f, 0.08f);
                    break;
                case "sk_chain":
                    Zig(1f, 0.06f, 0.14f, 0.24f, 0.4f, 0.4f, 0.3f, 0.52f, 0.62f, 0.56f, 0.54f, 0.7f, 0.86f, 0.8f);
                    Disc(0.8f, 0.14f, 0.24f, 0.1f);
                    Disc(0.8f, 0.5f, 0.53f, 0.09f);
                    Disc(0.8f, 0.86f, 0.8f, 0.1f);
                    break;
                case "sk_pillar":
                    Poly(0.8f, 0.5f, 0.06f, 0.66f, 0.34f, 0.76f, 0.3f, 0.78f, 0.62f, 0.66f, 0.84f, 0.34f, 0.84f, 0.22f, 0.62f, 0.3f, 0.4f, 0.4f, 0.46f);
                    Poly(1f, 0.5f, 0.38f, 0.6f, 0.56f, 0.62f, 0.72f, 0.5f, 0.84f, 0.38f, 0.72f, 0.42f, 0.56f);
                    Box(0.6f, 0.18f, 0.86f, 0.82f, 0.93f);
                    break;
                case "sk_thunder":
                    Disc(0.75f, 0.34f, 0.26f, 0.17f);
                    Disc(0.75f, 0.56f, 0.2f, 0.19f);
                    Disc(0.75f, 0.72f, 0.3f, 0.14f);
                    Box(0.75f, 0.3f, 0.26f, 0.74f, 0.42f);
                    Poly(1f, 0.56f, 0.44f, 0.36f, 0.7f, 0.5f, 0.7f, 0.42f, 0.96f, 0.68f, 0.62f, 0.54f, 0.62f, 0.64f, 0.44f);
                    break;
                case "sk_tempest":
                    Arc(1f, 0.5f, 0.5f, 0.38f, 0.07f, 200f, 420f);
                    Arc(0.85f, 0.5f, 0.5f, 0.24f, 0.07f, 20f, 250f);
                    Arc(1f, 0.5f, 0.5f, 0.1f, 0.07f, 180f, 400f);
                    break;
                // ---- the Guard
                case "sk_bash":
                    Poly(0.9f, 0.34f, 0.2f, 0.62f, 0.3f, 0.6f, 0.6f, 0.34f, 0.9f, 0.08f, 0.6f, 0.06f, 0.3f);
                    Line(1f, 0.7f, 0.2f, 0.92f, 0.08f, 0.05f);
                    Line(1f, 0.74f, 0.44f, 0.96f, 0.44f, 0.05f);
                    Line(1f, 0.7f, 0.68f, 0.92f, 0.8f, 0.05f);
                    break;
                case "sk_stance":
                    Poly(0.7f, 0.5f, 0.06f, 0.86f, 0.2f, 0.84f, 0.56f, 0.5f, 0.94f, 0.16f, 0.56f, 0.14f, 0.2f);
                    Poly(1f, 0.5f, 0.2f, 0.72f, 0.29f, 0.7f, 0.52f, 0.5f, 0.76f, 0.3f, 0.52f, 0.28f, 0.29f);
                    Box(0.6f, 0.46f, 0.3f, 0.54f, 0.62f);
                    Box(0.6f, 0.36f, 0.4f, 0.64f, 0.48f);
                    break;
                case "sk_breath":
                    Arc(0.7f, 0.5f, 0.5f, 0.4f, 0.05f);
                    Box(1f, 0.42f, 0.22f, 0.58f, 0.78f);
                    Box(1f, 0.22f, 0.42f, 0.78f, 0.58f);
                    break;
                case "sk_charge":
                    Poly(0.9f, 0.66f, 0.16f, 0.92f, 0.28f, 0.9f, 0.58f, 0.66f, 0.86f, 0.42f, 0.58f, 0.4f, 0.28f);
                    Line(1f, 0.06f, 0.3f, 0.32f, 0.3f, 0.05f);
                    Line(1f, 0.02f, 0.5f, 0.3f, 0.5f, 0.05f);
                    Line(1f, 0.08f, 0.7f, 0.34f, 0.7f, 0.05f);
                    break;
                case "sk_thorns":
                    Arc(0.8f, 0.5f, 0.5f, 0.24f, 0.07f);
                    for (int i = 0; i < 8; i++)
                    {
                        float a = i * Mathf.PI / 4f, c = Mathf.Cos(a), n = Mathf.Sin(a);
                        Poly(1f, 0.5f + c * 0.46f, 0.5f + n * 0.46f, 0.5f + c * 0.27f - n * 0.07f, 0.5f + n * 0.27f + c * 0.07f, 0.5f + c * 0.27f + n * 0.07f, 0.5f + n * 0.27f - c * 0.07f);
                    }
                    break;
                case "sk_cry":
                    Poly(1f, 0.1f, 0.4f, 0.26f, 0.4f, 0.48f, 0.22f, 0.48f, 0.78f, 0.26f, 0.6f, 0.1f, 0.6f);
                    Arc(0.85f, 0.46f, 0.5f, 0.2f, 0.05f, -50f, 50f);
                    Arc(0.85f, 0.46f, 0.5f, 0.33f, 0.05f, -50f, 50f);
                    Arc(0.85f, 0.46f, 0.5f, 0.46f, 0.05f, -50f, 50f);
                    break;
                // ---- what a skill does, for those without a drawing of their own
                case "act_imbue":       // an edge on the weapon: a blade with a glow along it
                    Poly(1f, 0.2f, 0.86f, 0.12f, 0.78f, 0.7f, 0.12f, 0.9f, 0.08f, 0.86f, 0.28f);
                    Line(0.7f, 0.1f, 0.62f, 0.36f, 0.88f, 0.06f);
                    Arc(0.75f, 0.52f, 0.46f, 0.4f, 0.05f, 200f, 300f);
                    Arc(0.75f, 0.52f, 0.46f, 0.4f, 0.05f, 20f, 100f);
                    break;
                // ---- the weapons' ways
                case "act_wstrike":     // a cut: a blade and the stroke it leaves
                    Poly(1f, 0.9f, 0.08f, 0.92f, 0.2f, 0.36f, 0.72f, 0.26f, 0.62f);
                    Line(0.7f, 0.2f, 0.58f, 0.4f, 0.8f, 0.06f);
                    Line(0.6f, 0.26f, 0.74f, 0.12f, 0.9f, 0.06f);
                    Arc(0.75f, 0.3f, 0.3f, 0.56f, 0.05f, 20f, 80f);
                    break;
                case "act_wline":       // run through: a point passing three in a row
                    Line(1f, 0.06f, 0.5f, 0.74f, 0.5f, 0.07f);
                    Poly(1f, 0.96f, 0.5f, 0.7f, 0.36f, 0.7f, 0.64f);
                    for (int i = 0; i < 3; i++) Arc(0.7f, 0.24f + i * 0.2f, 0.5f, 0.2f, 0.045f, -70f, 70f);
                    break;
                case "act_wcone":       // a wide stroke: a fan
                    Arc(1f, 0.5f, 0.86f, 0.7f, 0.1f, 215f, 325f);
                    Arc(0.75f, 0.5f, 0.86f, 0.48f, 0.07f, 220f, 320f);
                    Arc(0.6f, 0.5f, 0.86f, 0.28f, 0.06f, 225f, 315f);
                    Disc(1f, 0.5f, 0.86f, 0.07f);
                    break;
                case "act_wspin":       // a full turn: two strokes chasing each other
                    Arc(1f, 0.5f, 0.5f, 0.36f, 0.09f, 10f, 150f);
                    Arc(1f, 0.5f, 0.5f, 0.36f, 0.09f, 190f, 330f);
                    Poly(1f, 0.1f, 0.5f, 0.3f, 0.52f, 0.2f, 0.74f);
                    Poly(1f, 0.9f, 0.5f, 0.7f, 0.48f, 0.8f, 0.26f);
                    Disc(0.7f, 0.5f, 0.5f, 0.09f);
                    break;
                case "act_wleap":       // a leap that ends in a blow
                    Arc(0.8f, 0.42f, 0.7f, 0.42f, 0.06f, 185f, 320f);
                    Poly(1f, 0.82f, 0.74f, 0.62f, 0.5f, 0.94f, 0.46f);
                    Box(0.75f, 0.06f, 0.84f, 0.94f, 0.9f);
                    Disc(0.6f, 0.08f, 0.7f, 0.06f);
                    break;
                case "act_wslam":       // from above into the ground
                    Poly(1f, 0.5f, 0.72f, 0.3f, 0.44f, 0.44f, 0.44f, 0.44f, 0.06f, 0.56f, 0.06f, 0.56f, 0.44f, 0.7f, 0.44f);
                    Box(0.8f, 0.06f, 0.74f, 0.94f, 0.8f);
                    Zig(0.7f, 0.04f, 0.3f, 0.8f, 0.22f, 0.88f, 0.28f, 0.95f);
                    Zig(0.7f, 0.04f, 0.7f, 0.8f, 0.78f, 0.88f, 0.72f, 0.95f);
                    Zig(0.7f, 0.04f, 0.5f, 0.8f, 0.54f, 0.9f, 0.48f, 0.96f);
                    break;
                case "act_shot":        // an arrow on its way
                    Line(1f, 0.12f, 0.88f, 0.76f, 0.24f, 0.06f);
                    Poly(1f, 0.94f, 0.06f, 0.62f, 0.2f, 0.8f, 0.38f);
                    Line(0.7f, 0.12f, 0.88f, 0.08f, 0.7f, 0.05f);
                    Line(0.7f, 0.12f, 0.88f, 0.3f, 0.92f, 0.05f);
                    break;
                case "act_volley":      // arrows fanned out
                    for (int i = 0; i < 3; i++)
                    {
                        float a = (-90f + (i - 1) * 32f) * Mathf.Deg2Rad, c = Mathf.Cos(a), n = Mathf.Sin(a), bx = 0.5f, by = 0.94f, len = i == 1 ? 0.72f : 0.66f;
                        float tx = bx + c * len, ty = by + n * len;
                        Line(i == 1 ? 1f : 0.8f, bx, by, tx, ty, 0.05f);
                        Poly(i == 1 ? 1f : 0.8f, tx + c * 0.14f, ty + n * 0.14f, tx - n * 0.09f, ty + c * 0.09f, tx + n * 0.09f, ty - c * 0.09f);
                    }
                    break;
                case "act_arain":       // arrows coming down on a patch of ground
                    for (int i = 0; i < 3; i++)
                    {
                        float x = 0.26f + i * 0.24f, y = i == 1 ? 0.06f : 0.18f;
                        Line(i == 1 ? 1f : 0.8f, x, y, x, y + 0.46f, 0.05f);
                        Poly(i == 1 ? 1f : 0.8f, x, y + 0.62f, x - 0.09f, y + 0.44f, x + 0.09f, y + 0.44f);
                    }
                    Arc(0.6f, 0.5f, 0.9f, 0.4f, 0.045f, 180f, 360f);
                    break;
                case "act_bline":       // one great arrow through all of them
                    Line(1f, 0.04f, 0.5f, 0.74f, 0.5f, 0.09f);
                    Poly(1f, 0.98f, 0.5f, 0.68f, 0.3f, 0.68f, 0.7f);
                    Line(0.7f, 0.04f, 0.5f, 0.14f, 0.3f, 0.05f);
                    Line(0.7f, 0.04f, 0.5f, 0.14f, 0.7f, 0.05f);
                    Disc(0.6f, 0.36f, 0.2f, 0.08f);
                    Disc(0.6f, 0.56f, 0.82f, 0.08f);
                    break;
                case "act_bolt":        // a dart flying up to the right
                    Poly(1f, 0.92f, 0.08f, 0.54f, 0.2f, 0.8f, 0.46f);
                    Line(1f, 0.66f, 0.34f, 0.3f, 0.7f, 0.1f);
                    Line(0.7f, 0.36f, 0.84f, 0.12f, 0.9f, 0.05f);
                    Line(0.7f, 0.2f, 0.62f, 0.08f, 0.74f, 0.05f);
                    break;
                case "act_strike":      // a blow coming down
                    Poly(1f, 0.5f, 0.94f, 0.3f, 0.56f, 0.44f, 0.56f, 0.44f, 0.08f, 0.56f, 0.08f, 0.56f, 0.56f, 0.7f, 0.56f);
                    Line(0.7f, 0.16f, 0.86f, 0.3f, 0.8f, 0.05f);
                    Line(0.7f, 0.84f, 0.86f, 0.7f, 0.8f, 0.05f);
                    break;
                case "act_nova":        // a wave going out all round
                    Disc(1f, 0.5f, 0.5f, 0.13f);
                    Arc(0.9f, 0.5f, 0.5f, 0.27f, 0.06f);
                    for (int i = 0; i < 4; i++) Arc(0.75f, 0.5f, 0.5f, 0.42f, 0.06f, i * 90f + 12f, i * 90f + 78f);
                    break;
                case "act_blast":       // a burst where it lands
                    for (int i = 0; i < 8; i++)
                    {
                        float a = i * Mathf.PI / 4f, c = Mathf.Cos(a), n = Mathf.Sin(a), far = i % 2 == 0 ? 0.46f : 0.34f;
                        Poly(i % 2 == 0 ? 1f : 0.8f, 0.5f + c * far, 0.5f + n * far, 0.5f - n * 0.1f, 0.5f + c * 0.1f, 0.5f + n * 0.1f, 0.5f - c * 0.1f);
                    }
                    Disc(1f, 0.5f, 0.5f, 0.15f);
                    break;
                case "act_cap":         // the master skill: a crown over a burst
                    Poly(1f, 0.16f, 0.5f, 0.16f, 0.14f, 0.33f, 0.32f, 0.5f, 0.08f, 0.67f, 0.32f, 0.84f, 0.14f, 0.84f, 0.5f);
                    Box(0.75f, 0.16f, 0.54f, 0.84f, 0.62f);
                    for (int i = 0; i < 5; i++) Line(0.85f, 0.5f, 0.72f, 0.5f + (i - 2) * 0.17f, 0.94f, 0.05f);
                    break;
                case "act_rain":        // falling from the sky
                    for (int i = 0; i < 4; i++)
                    {
                        float x = 0.2f + i * 0.2f, y = i % 2 == 0 ? 0.1f : 0.26f;
                        Line(i % 2 == 0 ? 1f : 0.8f, x + 0.08f, y, x - 0.06f, y + 0.46f, 0.07f);
                        Disc(i % 2 == 0 ? 1f : 0.8f, x - 0.07f, y + 0.5f, 0.06f);
                    }
                    Box(0.6f, 0.08f, 0.88f, 0.92f, 0.94f);
                    break;
                case "act_chain":       // leaping from one to the next
                    Zig(1f, 0.06f, 0.14f, 0.24f, 0.4f, 0.4f, 0.3f, 0.52f, 0.62f, 0.56f, 0.54f, 0.7f, 0.86f, 0.8f);
                    Disc(0.8f, 0.14f, 0.24f, 0.1f);
                    Disc(0.8f, 0.5f, 0.53f, 0.09f);
                    Disc(0.8f, 0.86f, 0.8f, 0.1f);
                    break;
                case "act_ward":        // a shield of the element
                    Poly(0.75f, 0.5f, 0.06f, 0.86f, 0.2f, 0.84f, 0.56f, 0.5f, 0.94f, 0.16f, 0.56f, 0.14f, 0.2f);
                    Poly(-1f, 0.5f, 0.2f, 0.72f, 0.29f, 0.7f, 0.52f, 0.5f, 0.76f, 0.3f, 0.52f, 0.28f, 0.29f);
                    Disc(1f, 0.5f, 0.45f, 0.11f);
                    break;
                case "act_body":        // strength gathered in the body
                    Disc(1f, 0.5f, 0.22f, 0.12f);
                    Poly(1f, 0.3f, 0.4f, 0.7f, 0.4f, 0.64f, 0.72f, 0.56f, 0.72f, 0.56f, 0.94f, 0.44f, 0.94f, 0.44f, 0.72f, 0.36f, 0.72f);
                    Arc(0.75f, 0.5f, 0.52f, 0.44f, 0.05f, 150f, 210f);
                    Arc(0.75f, 0.5f, 0.52f, 0.44f, 0.05f, -30f, 30f);
                    break;
                case "act_heal":        // mending
                    Arc(0.7f, 0.5f, 0.5f, 0.42f, 0.05f);
                    Box(1f, 0.42f, 0.22f, 0.58f, 0.78f);
                    Box(1f, 0.22f, 0.42f, 0.78f, 0.58f);
                    break;
                case "act_curse":       // a mark laid on an enemy: an eye
                    Poly(0.8f, 0.06f, 0.5f, 0.3f, 0.26f, 0.7f, 0.26f, 0.94f, 0.5f, 0.7f, 0.74f, 0.3f, 0.74f);
                    Disc(-1f, 0.5f, 0.5f, 0.2f);
                    Disc(1f, 0.5f, 0.5f, 0.12f);
                    break;
                case "act_step":        // gone from here to there
                    Poly(1f, 0.94f, 0.5f, 0.6f, 0.26f, 0.6f, 0.42f, 0.4f, 0.42f, 0.4f, 0.58f, 0.6f, 0.58f, 0.6f, 0.74f);
                    Box(0.75f, 0.24f, 0.42f, 0.34f, 0.58f);
                    Box(0.55f, 0.08f, 0.42f, 0.18f, 0.58f);
                    break;
                case "act_passive":     // always at work: a ring with a star in it
                    Arc(0.8f, 0.5f, 0.5f, 0.42f, 0.06f);
                    for (int i = 0; i < 4; i++)
                    {
                        float a = i * Mathf.PI / 2f - Mathf.PI / 2f, c = Mathf.Cos(a), n = Mathf.Sin(a);
                        Poly(1f, 0.5f + c * 0.3f, 0.5f + n * 0.3f, 0.5f - n * 0.09f, 0.5f + c * 0.09f, 0.5f + n * 0.09f, 0.5f - c * 0.09f);
                    }
                    break;
                // ---- the emblems of the masteries
                case "el_fire":
                    Poly(0.8f, 0.5f, 0.04f, 0.68f, 0.3f, 0.8f, 0.24f, 0.84f, 0.6f, 0.7f, 0.9f, 0.3f, 0.9f, 0.16f, 0.6f, 0.26f, 0.36f, 0.38f, 0.44f);
                    Poly(1f, 0.5f, 0.42f, 0.62f, 0.6f, 0.62f, 0.78f, 0.5f, 0.9f, 0.38f, 0.78f, 0.4f, 0.6f);
                    break;
                case "el_cold":
                    for (int i = 0; i < 3; i++)
                    {
                        float a = i * Mathf.PI / 3f + Mathf.PI / 2f, c = Mathf.Cos(a), n = Mathf.Sin(a);
                        Line(1f, 0.5f - c * 0.44f, 0.5f - n * 0.44f, 0.5f + c * 0.44f, 0.5f + n * 0.44f, 0.07f);
                        for (int side = -1; side <= 1; side += 2)
                        {
                            float bx = 0.5f + c * 0.3f * side, by = 0.5f + n * 0.3f * side;
                            Line(0.85f, bx, by, bx + (c * 0.12f - n * 0.12f) * side, by + (n * 0.12f + c * 0.12f) * side, 0.05f);
                            Line(0.85f, bx, by, bx + (c * 0.12f + n * 0.12f) * side, by + (n * 0.12f - c * 0.12f) * side, 0.05f);
                        }
                    }
                    break;
                case "el_lightning":
                    Poly(1f, 0.62f, 0.04f, 0.2f, 0.56f, 0.46f, 0.56f, 0.36f, 0.96f, 0.82f, 0.4f, 0.56f, 0.4f, 0.74f, 0.04f);
                    break;
                case "el_force":        // a fist of stone: a block breaking the ground
                    Poly(1f, 0.26f, 0.16f, 0.74f, 0.16f, 0.82f, 0.5f, 0.66f, 0.66f, 0.34f, 0.66f, 0.18f, 0.5f);
                    Zig(0.8f, 0.05f, 0.06f, 0.8f, 0.3f, 0.86f, 0.44f, 0.76f, 0.58f, 0.9f, 0.76f, 0.8f, 0.94f, 0.86f);
                    break;
                case "el_poison":       // a drop, with a bubble
                    Poly(1f, 0.5f, 0.06f, 0.72f, 0.48f, 0.74f, 0.66f, 0.64f, 0.84f, 0.5f, 0.9f, 0.36f, 0.84f, 0.26f, 0.66f, 0.28f, 0.48f);
                    Disc(-1f, 0.42f, 0.66f, 0.07f);
                    Disc(0.8f, 0.84f, 0.26f, 0.08f);
                    break;
                case "el_shadow":       // a waning moon
                    Disc(1f, 0.46f, 0.5f, 0.42f);
                    Disc(-1f, 0.64f, 0.42f, 0.36f);
                    Disc(0.8f, 0.78f, 0.8f, 0.06f);
                    break;
                case "el_blood":        // three drops
                    Poly(1f, 0.5f, 0.06f, 0.66f, 0.36f, 0.62f, 0.52f, 0.5f, 0.58f, 0.38f, 0.52f, 0.34f, 0.36f);
                    Poly(0.85f, 0.26f, 0.46f, 0.4f, 0.72f, 0.36f, 0.86f, 0.26f, 0.92f, 0.16f, 0.86f, 0.12f, 0.72f);
                    Poly(0.85f, 0.74f, 0.46f, 0.88f, 0.72f, 0.84f, 0.86f, 0.74f, 0.92f, 0.64f, 0.86f, 0.6f, 0.72f);
                    break;
                case "el_spirit":       // a light with rays
                    Disc(1f, 0.5f, 0.5f, 0.17f);
                    for (int i = 0; i < 8; i++)
                    {
                        float a = i * Mathf.PI / 4f, c = Mathf.Cos(a), n = Mathf.Sin(a);
                        Line(i % 2 == 0 ? 1f : 0.75f, 0.5f + c * 0.26f, 0.5f + n * 0.26f, 0.5f + c * (i % 2 == 0 ? 0.46f : 0.38f), 0.5f + n * (i % 2 == 0 ? 0.46f : 0.38f), 0.06f);
                    }
                    break;
                case "el_dragon":       // a coiled serpent with a horned head
                    Arc(1f, 0.5f, 0.54f, 0.34f, 0.1f, 40f, 330f);
                    Arc(0.8f, 0.5f, 0.54f, 0.14f, 0.08f, 180f, 420f);
                    Poly(1f, 0.74f, 0.2f, 0.96f, 0.3f, 0.8f, 0.44f, 0.66f, 0.36f);
                    Line(0.85f, 0.76f, 0.2f, 0.7f, 0.04f, 0.05f);
                    Line(0.85f, 0.86f, 0.24f, 0.94f, 0.08f, 0.05f);
                    break;
                case "el_weapon":       // the single jian: a straight blade, point up, with its tassel
                    Poly(1f, 0.5f, 0.03f, 0.57f, 0.14f, 0.56f, 0.64f, 0.44f, 0.64f, 0.43f, 0.14f);
                    Box(0.75f, 0.32f, 0.64f, 0.68f, 0.71f);
                    Box(0.85f, 0.46f, 0.71f, 0.54f, 0.88f);
                    Disc(0.8f, 0.5f, 0.9f, 0.06f);
                    Line(0.6f, 0.5f, 0.92f, 0.66f, 0.98f, 0.035f);
                    break;
                case "el_spear":        // a spear, point up, with its tassel
                    Line(0.85f, 0.26f, 0.94f, 0.66f, 0.3f, 0.055f);
                    Poly(1f, 0.82f, 0.04f, 0.76f, 0.32f, 0.66f, 0.3f, 0.6f, 0.2f);
                    Poly(0.65f, 0.56f, 0.34f, 0.7f, 0.42f, 0.6f, 0.56f, 0.5f, 0.46f);
                    break;
                case "el_bow":          // a strung bow with an arrow on it
                    Arc(1f, 0.16f, 0.5f, 0.52f, 0.085f, -58f, 58f);
                    Line(0.6f, 0.435f, 0.06f, 0.435f, 0.94f, 0.03f);
                    Line(0.85f, 0.3f, 0.5f, 0.88f, 0.5f, 0.045f);
                    Poly(0.85f, 0.97f, 0.5f, 0.82f, 0.4f, 0.82f, 0.6f);
                    break;
                case "el_long":         // a great sword, point down
                    Poly(1f, 0.5f, 0.97f, 0.4f, 0.84f, 0.4f, 0.3f, 0.6f, 0.3f, 0.6f, 0.84f);
                    Box(0.75f, 0.22f, 0.23f, 0.78f, 0.31f);
                    Box(0.85f, 0.45f, 0.06f, 0.55f, 0.23f);
                    Disc(0.8f, 0.5f, 0.06f, 0.07f);
                    break;
                case "dao":             // a curved single-edged blade with a round guard
                    Poly(1f, 0.9f, 0.06f, 0.94f, 0.3f, 0.8f, 0.5f, 0.5f, 0.68f, 0.4f, 0.58f, 0.62f, 0.44f, 0.78f, 0.26f);
                    Disc(0.7f, 0.4f, 0.66f, 0.1f);
                    Line(0.5f, 0.36f, 0.7f, 0.2f, 0.86f, 0.075f);
                    Disc(0.75f, 0.17f, 0.89f, 0.06f);
                    break;
                case "spear":           // a long shaft, a leaf point and a tassel
                    Line(0.6f, 0.1f, 0.92f, 0.72f, 0.28f, 0.05f);
                    Poly(1f, 0.94f, 0.05f, 0.84f, 0.3f, 0.74f, 0.3f, 0.7f, 0.18f);
                    Poly(0.8f, 0.62f, 0.3f, 0.74f, 0.38f, 0.66f, 0.5f, 0.56f, 0.42f);
                    break;
                case "el_special":      // the guard: a shield with a boss
                    Poly(0.8f, 0.5f, 0.06f, 0.86f, 0.2f, 0.84f, 0.56f, 0.5f, 0.94f, 0.16f, 0.56f, 0.14f, 0.2f);
                    Poly(1f, 0.5f, 0.2f, 0.72f, 0.29f, 0.7f, 0.52f, 0.5f, 0.76f, 0.3f, 0.52f, 0.28f, 0.29f);
                    Disc(0.6f, 0.5f, 0.45f, 0.09f);
                    break;
                case "sword":
                    Poly(1f, 0.86f, 0.08f, 0.9f, 0.2f, 0.46f, 0.64f, 0.36f, 0.54f);
                    Line(0.62f, 0.27f, 0.47f, 0.53f, 0.73f, 0.075f);
                    Line(0.45f, 0.37f, 0.63f, 0.23f, 0.77f, 0.075f);
                    Disc(0.75f, 0.19f, 0.81f, 0.065f);
                    break;
                case "jian":
                    Poly(1f, 0.88f, 0.08f, 0.87f, 0.17f, 0.42f, 0.62f, 0.36f, 0.56f);
                    Line(0.7f, 0.31f, 0.53f, 0.45f, 0.67f, 0.06f);
                    Line(0.45f, 0.36f, 0.62f, 0.26f, 0.72f, 0.055f);
                    Disc(0.8f, 0.23f, 0.75f, 0.05f);
                    Line(0.6f, 0.21f, 0.78f, 0.14f, 0.92f, 0.035f);
                    Line(0.6f, 0.21f, 0.78f, 0.25f, 0.93f, 0.035f);
                    break;
                case "bow":
                    Arc(1f, 0.16f, 0.5f, 0.52f, 0.075f, -58f, 58f);
                    Line(0.6f, 0.435f, 0.06f, 0.435f, 0.94f, 0.025f);
                    Line(0.8f, 0.3f, 0.5f, 0.9f, 0.5f, 0.035f);
                    Poly(0.8f, 0.95f, 0.5f, 0.82f, 0.42f, 0.82f, 0.58f);
                    break;
                case "shield":
                    Poly(0.72f, 0.5f, 0.08f, 0.84f, 0.2f, 0.82f, 0.56f, 0.5f, 0.93f, 0.18f, 0.56f, 0.16f, 0.2f);
                    Poly(1f, 0.5f, 0.17f, 0.75f, 0.26f, 0.73f, 0.53f, 0.5f, 0.82f, 0.27f, 0.53f, 0.25f, 0.26f);
                    Disc(0.6f, 0.5f, 0.44f, 0.09f);
                    break;
                case "head":
                    Disc(0.95f, 0.5f, 0.47f, 0.33f);
                    Box(-1f, 0f, 0.56f, 1f, 1f);
                    Box(0.8f, 0.17f, 0.5f, 0.34f, 0.8f);
                    Box(0.8f, 0.66f, 0.5f, 0.83f, 0.8f);
                    Box(0.65f, 0.15f, 0.46f, 0.85f, 0.56f);
                    Line(0.7f, 0.5f, 0.06f, 0.5f, 0.2f, 0.07f);
                    break;
                case "shoulders":
                    Disc(0.95f, 0.29f, 0.52f, 0.23f);
                    Disc(0.95f, 0.71f, 0.52f, 0.23f);
                    Box(-1f, 0f, 0.6f, 1f, 1f);
                    Box(0.7f, 0.06f, 0.56f, 0.52f, 0.68f);
                    Box(0.7f, 0.48f, 0.56f, 0.94f, 0.68f);
                    Line(0.6f, 0.3f, 0.3f, 0.7f, 0.3f, 0.06f);
                    break;
                case "chest":
                    Poly(0.92f, 0.3f, 0.12f, 0.42f, 0.2f, 0.58f, 0.2f, 0.7f, 0.12f, 0.88f, 0.3f, 0.76f, 0.44f, 0.73f, 0.88f, 0.27f, 0.88f, 0.24f, 0.44f, 0.12f, 0.3f);
                    Line(0.62f, 0.5f, 0.22f, 0.5f, 0.86f, 0.035f);
                    Line(0.7f, 0.29f, 0.62f, 0.71f, 0.62f, 0.035f);
                    break;
                case "hands":
                    Poly(0.9f, 0.32f, 0.42f, 0.7f, 0.42f, 0.68f, 0.78f, 0.34f, 0.78f);
                    Line(0.9f, 0.37f, 0.44f, 0.37f, 0.2f, 0.085f);
                    Line(1f, 0.47f, 0.44f, 0.47f, 0.13f, 0.085f);
                    Line(0.9f, 0.57f, 0.44f, 0.57f, 0.15f, 0.085f);
                    Line(1f, 0.66f, 0.44f, 0.66f, 0.22f, 0.08f);
                    Line(0.85f, 0.7f, 0.6f, 0.84f, 0.44f, 0.09f);
                    Box(0.62f, 0.32f, 0.78f, 0.7f, 0.9f);
                    break;
                case "legs":
                    Poly(0.92f, 0.27f, 0.12f, 0.73f, 0.12f, 0.8f, 0.9f, 0.56f, 0.9f, 0.5f, 0.42f, 0.44f, 0.9f, 0.2f, 0.9f);
                    Box(0.62f, 0.26f, 0.12f, 0.74f, 0.21f);
                    break;
                case "feet":
                    Poly(0.92f, 0.33f, 0.1f, 0.58f, 0.1f, 0.6f, 0.58f, 0.86f, 0.7f, 0.88f, 0.84f, 0.33f, 0.84f);
                    Box(0.6f, 0.3f, 0.82f, 0.9f, 0.9f);
                    Box(0.7f, 0.33f, 0.1f, 0.58f, 0.18f);
                    break;
                case "earring":
                    Arc(0.8f, 0.5f, 0.22f, 0.1f, 0.04f);
                    Line(0.8f, 0.5f, 0.32f, 0.5f, 0.5f, 0.035f);
                    Poly(1f, 0.5f, 0.46f, 0.64f, 0.68f, 0.5f, 0.9f, 0.36f, 0.68f);
                    break;
                case "necklace":
                    Arc(0.8f, 0.5f, 0.22f, 0.36f, 0.04f, 10f, 170f);
                    Poly(1f, 0.5f, 0.56f, 0.61f, 0.72f, 0.5f, 0.9f, 0.39f, 0.72f);
                    break;
                case "ring":
                    Arc(0.85f, 0.5f, 0.6f, 0.24f, 0.08f);
                    Poly(1f, 0.5f, 0.12f, 0.63f, 0.25f, 0.5f, 0.4f, 0.37f, 0.25f);
                    break;
                case "earring_hoop":
                    Arc(0.7f, 0.5f, 0.16f, 0.07f, 0.035f);
                    Arc(0.9f, 0.5f, 0.5f, 0.24f, 0.06f);
                    Disc(1f, 0.5f, 0.82f, 0.08f);
                    break;
                case "earring_lotus":
                    Disc(0.85f, 0.5f, 0.14f, 0.07f);
                    Line(0.7f, 0.5f, 0.2f, 0.5f, 0.42f, 0.03f);
                    Poly(0.75f, 0.5f, 0.4f, 0.3f, 0.58f, 0.36f, 0.8f, 0.5f, 0.66f);
                    Poly(0.75f, 0.5f, 0.4f, 0.7f, 0.58f, 0.64f, 0.8f, 0.5f, 0.66f);
                    Poly(1f, 0.5f, 0.44f, 0.6f, 0.68f, 0.5f, 0.92f, 0.4f, 0.68f);
                    break;
                case "earring_phoenix":
                    Poly(1f, 0.5f, 0.06f, 0.6f, 0.15f, 0.5f, 0.24f, 0.4f, 0.15f);
                    Line(0.7f, 0.5f, 0.24f, 0.5f, 0.36f, 0.03f);
                    Poly(0.8f, 0.5f, 0.34f, 0.3f, 0.62f, 0.24f, 0.84f, 0.42f, 0.62f);
                    Poly(0.8f, 0.5f, 0.34f, 0.7f, 0.62f, 0.76f, 0.84f, 0.58f, 0.62f);
                    Poly(0.95f, 0.5f, 0.34f, 0.58f, 0.66f, 0.5f, 0.94f, 0.42f, 0.66f);
                    break;
                case "necklace_hoop":
                    Arc(0.75f, 0.5f, 0.2f, 0.36f, 0.035f, 10f, 170f);
                    Arc(0.95f, 0.5f, 0.7f, 0.15f, 0.09f);
                    Disc(1f, 0.5f, 0.7f, 0.05f);
                    break;
                case "necklace_lotus":
                    Arc(0.75f, 0.5f, 0.2f, 0.36f, 0.03f, 10f, 170f);
                    for (int i = 0; i < 5; i++)
                    {
                        float a = (-90f + i * 72f) * Mathf.Deg2Rad;
                        Disc(0.8f, 0.5f + Mathf.Cos(a) * 0.12f, 0.7f + Mathf.Sin(a) * 0.12f, 0.085f);
                    }
                    Disc(1f, 0.5f, 0.7f, 0.07f);
                    break;
                case "necklace_phoenix":
                    Arc(0.75f, 0.5f, 0.18f, 0.36f, 0.045f, 10f, 170f);
                    Poly(0.85f, 0.46f, 0.7f, 0.1f, 0.5f, 0.2f, 0.7f, 0.34f, 0.8f);
                    Poly(0.85f, 0.54f, 0.7f, 0.9f, 0.5f, 0.8f, 0.7f, 0.66f, 0.8f);
                    Poly(1f, 0.5f, 0.58f, 0.6f, 0.7f, 0.5f, 0.94f, 0.4f, 0.7f);
                    break;
                case "ring_band":
                    Arc(0.9f, 0.5f, 0.55f, 0.27f, 0.11f);
                    break;
                case "ring_hoop":
                case "ring_stone":
                    Arc(0.85f, 0.5f, 0.6f, 0.24f, 0.08f);
                    Disc(1f, 0.5f, 0.27f, 0.11f);
                    break;
                case "ring_lotus":
                    Arc(0.85f, 0.5f, 0.62f, 0.23f, 0.07f);
                    Disc(0.8f, 0.38f, 0.3f, 0.08f);
                    Disc(0.8f, 0.62f, 0.3f, 0.08f);
                    Disc(1f, 0.5f, 0.24f, 0.1f);
                    break;
                case "ring_phoenix":
                    Arc(0.85f, 0.5f, 0.62f, 0.23f, 0.08f);
                    Poly(0.8f, 0.5f, 0.34f, 0.2f, 0.22f, 0.34f, 0.4f);
                    Poly(0.8f, 0.5f, 0.34f, 0.8f, 0.22f, 0.66f, 0.4f);
                    Poly(1f, 0.5f, 0.1f, 0.62f, 0.24f, 0.5f, 0.4f, 0.38f, 0.24f);
                    break;
                case "ring_signet":
                    Arc(0.85f, 0.5f, 0.62f, 0.23f, 0.09f);
                    Box(1f, 0.34f, 0.18f, 0.66f, 0.4f);
                    break;
                case "potion_hp":
                case "potion_mp":
                    Disc(0.85f, 0.5f, 0.63f, 0.27f);
                    Box(0.85f, 0.42f, 0.2f, 0.58f, 0.44f);
                    Box(0.55f, 0.38f, 0.1f, 0.62f, 0.21f);
                    Disc(1f, 0.4f, 0.55f, 0.065f);
                    break;
                case "trophy":
                    Arc(0.8f, 0.26f, 0.3f, 0.12f, 0.045f);
                    Arc(0.8f, 0.74f, 0.3f, 0.12f, 0.045f);
                    Poly(1f, 0.27f, 0.12f, 0.73f, 0.12f, 0.67f, 0.48f, 0.55f, 0.58f, 0.55f, 0.74f, 0.7f, 0.86f, 0.3f, 0.86f, 0.45f, 0.74f, 0.45f, 0.58f, 0.33f, 0.48f);
                    break;
                case "tusk":
                    Arc(1f, 0.74f, 0.22f, 0.5f, 0.14f, 92f, 150f);
                    Arc(1f, 0.74f, 0.22f, 0.5f, 0.09f, 150f, 172f);
                    Arc(0.7f, 0.74f, 0.22f, 0.5f, 0.17f, 84f, 96f);
                    break;
                case "hide":
                    Poly(0.9f, 0.3f, 0.1f, 0.5f, 0.18f, 0.7f, 0.1f, 0.72f, 0.34f, 0.9f, 0.4f, 0.75f, 0.55f, 0.82f, 0.88f, 0.61f, 0.76f, 0.5f, 0.9f, 0.39f, 0.76f, 0.18f, 0.88f, 0.25f, 0.55f, 0.1f, 0.4f, 0.28f, 0.34f);
                    Line(0.68f, 0.5f, 0.26f, 0.5f, 0.78f, 0.03f);
                    break;
                case "gem":
                    Poly(0.8f, 0.5f, 0.1f, 0.84f, 0.4f, 0.5f, 0.92f, 0.16f, 0.4f);
                    Poly(1f, 0.5f, 0.1f, 0.67f, 0.4f, 0.5f, 0.92f, 0.33f, 0.4f);
                    break;
                case "coins":
                    Disc(0.75f, 0.36f, 0.62f, 0.22f);
                    Disc(0.9f, 0.62f, 0.66f, 0.22f);
                    Disc(1f, 0.5f, 0.4f, 0.22f);
                    break;
                default:    // ore, and anything unnamed: a rough stone
                    Poly(0.72f, 0.16f, 0.7f, 0.28f, 0.4f, 0.5f, 0.2f, 0.74f, 0.33f, 0.88f, 0.62f, 0.72f, 0.84f, 0.34f, 0.86f);
                    Poly(1f, 0.5f, 0.2f, 0.74f, 0.33f, 0.56f, 0.52f, 0.28f, 0.4f);
                    Poly(0.86f, 0.56f, 0.52f, 0.74f, 0.33f, 0.88f, 0.62f, 0.72f, 0.84f);
                    break;
            }
        }
    }
}
