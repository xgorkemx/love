using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Every item's own picture. A weapon, a shield and a piece of armour are
    /// photographed: the model the character would hold or wear is stood in a
    /// small studio far under the world, in the item's own colours, and a
    /// camera takes it against nothing (once on black and once on white, so
    /// the picture has no background). What has no model (jewellery,
    /// materials, stones, elixirs, potions, trophies) is drawn by ItemArt.
    /// Pictures are made when first asked for, a few a frame, and kept; a
    /// found piece ("Honed ...") shows the picture of the piece it is made as.
    /// </summary>
    public static class ItemPics
    {
        public const int Layer = 14;                 // the studio's own layer: nothing else is on it
        public const int Size = 96;
        const int Shot = Size * 2;                   // taken twice as large and brought down
        const int PerFrame = 2;

        static readonly Dictionary<string, Texture2D> pics = new Dictionary<string, Texture2D>();    // picture key -> picture
        static readonly Dictionary<string, string> keys = new Dictionary<string, string>();          // item -> picture key ("" none)
        static readonly List<string> queue = new List<string>();
        static readonly HashSet<string> queued = new HashSet<string>(), failed = new HashSet<string>();
        static string keysArch = "";

        static GameObject studio, body;
        static Camera cam;
        static readonly Dictionary<string, List<Renderer>> parts = new Dictionary<string, List<Renderer>>();
        static readonly Dictionary<Renderer, Material[]> plain = new Dictionary<Renderer, Material[]>();

        public static int Photographed { get; private set; }
        public static int Painted { get; private set; }
        public static int Waiting => queue.Count;
        public static string LastInfo { get; private set; } = "";

        // ------------------------------------------------------------ the pieces with no set of their own

        class Piece
        {
            public string Cat, Main, Trim, Accent;
            public Piece(string cat, string main, string trim, string accent) { Cat = cat; Main = main; Trim = trim; Accent = accent; }
        }

        // the class armour and the plain boots: the cut of a set, in the colours their names promise
        static readonly Dictionary<string, Piece> pieces = new Dictionary<string, Piece>
        {
            {"eastern_chest_1", new Piece("protector", "b8a078@linen", "6a4a2e@leather", "6a4a2e@leather")},
            {"eastern_chest_2", new Piece("armor", "7a5a3a@leather", "9a8a6a@metal", "3a2a1e@leather")},
            {"eastern_chest_3", new Piece("armor", "a8261e@lacquer", "d9b04a@trim", "2a1a16@leather")},
            {"eastern_chest_4", new Piece("armor", "e0b040@plates", "8a2a1e@lacquer", "5a1e16@silk")},
            {"eastern_chest_5", new Piece("armor", "4a6ab0@plates", "d8dde6@metal", "20284a@cloth")},
            {"eastern_chest_6", new Piece("armor", "e8f0e8@plates", "2fae7a@lacquer", "f4c542@silk")},
            {"archer_chest_1", new Piece("garment", "9ab8a0@cloth", "4a6a52@cloth", "4a6a52@cloth")},
            {"archer_chest_2", new Piece("protector", "7a5236@leather", "8a8e96@metal", "c8b890@cloth")},
            {"archer_chest_3", new Piece("garment", "3fae8a@silk", "f0ece0@trim", "f0ece0@silk")},
            {"archer_chest_4", new Piece("garment", "3a4ab8@silk", "f4cc50@trim", "c8d8ff@silk")},
            {"archer_chest_5", new Piece("garment", "cfe6ff@silk", "7fb0d8@trim", "5a8ac0@silk")},
            {"archer_chest_6", new Piece("garment", "fff4d8@silk", "f4c542@trim", "ff9a3a@silk")},
            {"western_chest_1", new Piece("protector", "c8b890@linen", "6a4a2e@leather", "8a6a4a@cloth")},
            {"western_chest_2", new Piece("armor", "8a8e96@metal", "5a5e66@metal", "4a3a2a@leather")},
            {"western_chest_3", new Piece("armor", "aab0bc@plates", "6a6e78@trim", "3a2a22@leather")},
            {"western_chest_4", new Piece("armor", "c8ccd4@plates", "d9b04a@trim", "a8261e@silk")},
            {"western_chest_5", new Piece("armor", "f0e6c8@plates", "f4cc50@trim", "2a3a8a@silk")},
            {"western_chest_6", new Piece("armor", "ffe9b0@plates", "ff9a3a@trim", "f0f0f0@silk")},
            {"boots_1", new Piece("garment", "8a8a7a@cloth", "5a5a4a@cloth", "5a5a4a@cloth")},
            {"boots_2", new Piece("protector", "7a5a3a@leather", "8a8e96@metal", "c8b890@cloth")},
            {"boots_3", new Piece("protector", "2a2622@polished", "c9a24a@trim", "2a2420@leather")},
            {"boots_4", new Piece("armor", "aab0bc@plates", "6a6e78@trim", "3a2a22@leather")},
            {"boots_5", new Piece("armor", "9ac8f0@plates", "e8f0ff@trim", "2a4a8a@cloth")},
            {"boots_6", new Piece("armor", "f0cc5a@plates", "c0281e@lacquer", "5a1e16@silk")},
        };

        // the class weapons, the recruits' arms and the plain shields share a model: each is made of its own
        // metal, wood and silk (the steel, the fittings, the wrap, the stone, the wood; "" leaves the model's own)
        static readonly Dictionary<string, string[]> metals = new Dictionary<string, string[]>
        {
            {"eastern_weapon_1", new[] { "b8bcc4", "5a5650", "6b4a2e", "5f8a6a", "" }},
            {"eastern_weapon_2", new[] { "c08a4a", "8a5a2a", "7a2a22", "3ab0a0", "" }},
            {"eastern_weapon_3", new[] { "d8dde6", "d9b04a", "2e9a6a", "3fd08a", "" }},
            {"eastern_weapon_4", new[] { "e8dcc0", "6a4a2a", "2a2622", "d03a2a", "" }},
            {"eastern_weapon_5", new[] { "9ac8f0", "d0d6e0", "2a4a9a", "c8e8ff", "" }},
            {"eastern_weapon_6", new[] { "f0cc5a", "f6e08a", "6a2a9a", "ff3a4a", "" }},
            {"western_weapon_1", new[] { "9a9ca0", "4a4744", "5a3e28", "", "" }},
            {"western_weapon_2", new[] { "c8ccd4", "6a6c72", "3a2a1e", "", "" }},
            {"western_weapon_3", new[] { "a8b4c0", "2e3238", "4a5a6a", "", "" }},
            {"western_weapon_4", new[] { "f0c060", "8a3a1a", "5a1e14", "", "" }},
            {"western_weapon_5", new[] { "e8e2d0", "d9b04a", "2a3a7a", "", "" }},
            {"western_weapon_6", new[] { "ffe9a8", "f4c542", "f0f0f0", "", "" }},
            {"archer_weapon_1", new[] { "", "c8b890", "4a3a2a", "8a8a80", "8a6a44" }},
            {"archer_weapon_2", new[] { "", "d8c8a0", "5a2e1e", "3ab0a0", "3e332b" }},
            {"archer_weapon_3", new[] { "", "e8e0b0", "2e5a3a", "7fdc6a", "7a9a48" }},
            {"archer_weapon_4", new[] { "", "f0b040", "3a1a12", "ff7a2a", "c0281e" }},
            {"archer_weapon_5", new[] { "", "c8d8f0", "20284a", "9ad0ff", "3a5ab0" }},
            {"archer_weapon_6", new[] { "", "f4c542", "5a3a9a", "ffe07a", "f0f0ff" }},
            {"recruit_dao", new[] { "8e9096", "3a3836", "4a3a2a", "", "5a4a3a" }},
            {"recruit_spear", new[] { "8e9096", "3a3836", "6a5a48", "", "9a8460" }},
            // the shields: the rim (the painted face is turned to the item's colours afterwards, see `grades`)
            {"shield_1", new[] { "", "7a6a4a", "", "", "" }},
            {"shield_2", new[] { "", "c08a4a", "", "", "" }},
            {"shield_3", new[] { "", "d0d6e0", "", "", "" }},
            {"shield_4", new[] { "", "8a3a1a", "", "", "" }},
            {"shield_5", new[] { "", "d9b04a", "", "", "" }},
            {"shield_6", new[] { "", "f4c542", "", "", "" }},
        };

        // a picture turned in colour once it is taken: degrees round the colour wheel, how strong, how bright
        static readonly Dictionary<string, float[]> grades = new Dictionary<string, float[]>
        {
            {"shield_1", new[] { 12f, 0.4f, 0.92f }},        // wicker: straw
            {"shield_3", new[] { -150f, 0.9f, 1f }},          // the cloud spiral: blue
            {"shield_4", new[] { 16f, 1.2f, 1.1f }},          // the lion: gold
            {"shield_5", new[] { 14f, 0.28f, 1.3f }},         // the tower shield: pale gold
            {"shield_6", new[] { -75f, 0.95f, 1.08f }},       // the aegis: the rose of dawn
        };

        // ------------------------------------------------------------ asking for a picture

        /// <summary>The item a found piece is made as (its own key for anything else).</summary>
        public static string BaseOf(string item)
        {
            object it = Items.Item(item);
            string look = J.S(it, "look");
            if (look != "" && look != item && Items.Has(look)) return look;
            // a found dao or spear names no piece, only its model: the smith's piece of that model
            string model = J.S(it, "model");
            if (model == "" || !(J.Has(it, "field") || item.StartsWith("drop_"))) return item;
            if (byModel.Count == 0)
            {
                var all = new List<string>(J.D(J.Get(Items.Data, "items")).Keys);
                all.Sort(System.StringComparer.Ordinal);
                foreach (string k in all)
                {
                    object o = Items.Item(k);
                    string m = J.S(o, "model");
                    if (m != "" && !J.Has(o, "field") && !k.StartsWith("drop_") && !metals.ContainsKey(k) && !byModel.ContainsKey(m)) byModel[m] = k;
                }
            }
            return byModel.TryGetValue(model, out string same) ? same : item;
        }

        static readonly Dictionary<string, string> byModel = new Dictionary<string, string>();

        /// <summary>How the picture of an item is made: "art", "model", or "" when it has none of its own.</summary>
        public static string KindOf(string item)
        {
            if (string.IsNullOrEmpty(item) || !Items.Has(item)) return "";
            string b = BaseOf(item);
            if (ItemArt.Has(b)) return "art";
            object it = Items.Item(b);
            if (J.S(it, "kind") != "equip") return "";
            string slot = J.S(it, "slot");
            if (slot == "weapon" || slot == "shield") return J.Has(J.Get(Wardrobe.Data, "models"), Folk.ArmOf(b, Items.Arch, slot == "shield")) ? "model" : "";
            if (Wardrobe.SetOf(b) != "" || pieces.ContainsKey(b)) return "model";
            return "";
        }

        /// <summary>The key a picture is kept under: the base item, and for a shield with no model of its own also the class that carries it.</summary>
        public static string KeyOf(string item)
        {
            if (keysArch != Items.Arch)
            {
                keys.Clear();
                keysArch = Items.Arch;
            }
            if (keys.TryGetValue(item, out string k)) return k;
            string kind = KindOf(item);
            if (kind == "") k = "";
            else
            {
                k = BaseOf(item);
                object it = Items.Item(k);
                if (kind == "model" && J.S(it, "slot") == "shield" && J.S(it, "model") == "") k += "@" + Items.Arch;
            }
            keys[item] = k;
            return k;
        }

        /// <summary>The item's own picture, or null while it has none yet (it is then made in the coming frames).</summary>
        public static Texture2D Of(string item)
        {
            if (string.IsNullOrEmpty(item) || !Items.Has(item)) return null;
            string k = KeyOf(item);
            if (k == "") return null;
            if (pics.TryGetValue(k, out var t) && t != null) return t;
            string b = Bare(k);
            if (ItemArt.Has(b))
            {
                t = Paint(b);
                if (t != null) pics[k] = t;
                return t;
            }
            if (!failed.Contains(k) && queued.Add(k)) queue.Add(k);
            return null;
        }

        static string Bare(string key)
        {
            int at = key.IndexOf('@');
            return at >= 0 ? key.Substring(0, at) : key;
        }

        /// <summary>Take the pictures that were asked for: a few each frame.</summary>
        public static void Tick()
        {
            if (queue.Count == 0)
            {
                if (studio != null && studio.activeSelf) studio.SetActive(false);
                return;
            }
            for (int n = 0; n < PerFrame && queue.Count > 0; n++)
            {
                string k = queue[0];
                queue.RemoveAt(0);
                queued.Remove(k);
                Make(k);
            }
        }

        /// <summary>The picture of an item now, whatever waits (the test walk makes them all).</summary>
        public static Texture2D Now(string item)
        {
            var t = Of(item);
            if (t != null) return t;
            string k = KeyOf(item);
            if (k == "" || failed.Contains(k)) return null;
            queue.Remove(k);
            queued.Remove(k);
            return Make(k);
        }

        static Texture2D Make(string key)
        {
            Texture2D t = null;
            try { t = Photograph(key); }
            catch (System.Exception e) { Debug.LogWarning("[Jade] no picture of " + key + ": " + e.Message); }
            if (t != null)
            {
                pics[key] = t;
                Photographed++;
            }
            else failed.Add(key);
            return t;
        }

        static Texture2D Paint(string key)
        {
            var px = ItemArt.Paint(key, J.S(Items.Item(key), "tint"));
            if (px == null) return null;
            int n = ItemArt.Size;
            var flipped = new Color32[px.Length];
            for (int y = 0; y < n; y++) System.Array.Copy(px, y * n, flipped, (n - 1 - y) * n, n);
            var t = new Texture2D(n, n, TextureFormat.RGBA32, false) { name = "Item_" + key, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            t.SetPixels32(flipped);
            t.Apply(false, false);
            Painted++;
            return t;
        }

        // ------------------------------------------------------------ the studio

        static void Studio()
        {
            if (studio != null)
            {
                if (!studio.activeSelf) studio.SetActive(true);
                return;
            }
            studio = new GameObject("ItemStudio");
            studio.transform.position = new Vector3(0f, -1100f, 0f);
            // the sun does not reach here: the studio has its own lamps, the same at any hour
            if (RenderSettings.sun != null) RenderSettings.sun.cullingMask &= ~(1 << Layer);
            var go = new GameObject("ItemStudioCamera");
            go.transform.SetParent(studio.transform, false);
            cam = go.AddComponent<Camera>();
            cam.enabled = false;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.cullingMask = 1 << Layer;
            cam.orthographic = true;
            cam.nearClipPlane = 0.05f;
            cam.farClipPlane = 40f;
            cam.allowHDR = false;
            cam.allowMSAA = true;
            cam.aspect = 1f;
            Lamp(go.transform, "Key", new Vector3(34f, 32f, 0f), new Color(1f, 0.97f, 0.9f), 1.2f);
            Lamp(go.transform, "Fill", new Vector3(-6f, -55f, 0f), new Color(0.72f, 0.82f, 1f), 0.42f);
            Lamp(go.transform, "Rim", new Vector3(40f, 165f, 0f), new Color(1f, 0.95f, 0.85f), 0.85f);

            // the body the armour is cut for: every part of it off until a piece is shown
            var prefab = G.Prefab("characters/body_male.gltf");
            if (prefab == null) return;
            body = new GameObject("ItemStudioBody");
            body.transform.SetParent(studio.transform, false);
            var armature = Object.Instantiate(prefab, body.transform, false);
            armature.name = "Armature";
            armature.transform.localPosition = Vector3.zero;
            armature.transform.localRotation = Quaternion.identity;
            foreach (var anim in body.GetComponentsInChildren<Animator>(true)) anim.enabled = false;
            foreach (var r in body.GetComponentsInChildren<Renderer>(true))
            {
                Transform t = r.transform;
                string part = t.parent != null && t.parent.GetComponent<Renderer>() != null ? t.parent.name : t.name;
                r.gameObject.layer = Layer;
                r.enabled = false;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                if (!parts.TryGetValue(part, out var list)) parts[part] = list = new List<Renderer>();
                list.Add(r);
                plain[r] = r.sharedMaterials;
            }
        }

        static void Lamp(Transform parent, string name, Vector3 euler, Color c, float intensity)
        {
            var go = new GameObject("ItemStudio" + name);
            go.transform.SetParent(parent, false);
            go.transform.localRotation = Quaternion.Euler(euler);
            var l = go.AddComponent<Light>();
            l.type = LightType.Directional;
            l.color = c;
            l.intensity = intensity;
            l.shadows = LightShadows.None;
            l.cullingMask = 1 << Layer;
            l.renderMode = LightRenderMode.ForcePixel;
        }

        static Texture2D Photograph(string key)
        {
            string item = Bare(key);
            object it = Items.Item(item);
            if (it == null) return null;
            Studio();
            string slot = J.S(it, "slot");
            return slot == "weapon" || slot == "shield" ? Arm(key, item, slot == "shield") : Armour(key, item, slot);
        }

        // ------------------------------------------------------------ armour: a part of the body, alone

        static Texture2D Armour(string key, string item, string slot)
        {
            if (body == null) return null;
            string set = Wardrobe.SetOf(item);
            string cat, main, trim, accent;
            if (set != "")
            {
                var a = Looks.Armours[set];
                cat = set.Split('/')[0];
                main = a.Main; trim = a.Trim; accent = a.Accent;
            }
            else if (pieces.TryGetValue(item, out var p))
            {
                cat = p.Cat;
                main = p.Main; trim = p.Trim; accent = p.Accent;
            }
            else return null;

            string prefix = (set != "" ? Wardrobe.Prefix(set) : "A_" + cat + "_") + slot;
            bool oneSide = parts.ContainsKey(prefix + "_L");          // a pair of pauldrons: the left one is shown
            bool any = false;
            var box = new Bounds();
            var shown = new List<Renderer>();
            foreach (var kv in parts)
            {
                bool show = kv.Key.StartsWith(prefix) && (!oneSide || kv.Key == prefix + "_L");
                foreach (var r in kv.Value)
                {
                    r.enabled = show;
                    if (!show) continue;
                    var src = plain[r];
                    var m = (Material[])src.Clone();
                    for (int i = 0; i < src.Length; i++)
                    {
                        if (src[i] == null) continue;
                        string name = CharMat.Clean(src[i].name), kind = CharMat.KindOf(name);
                        Color c = Looks.Design(name == "AM_trim" ? trim : name == "AM_accent" ? accent : main, out string over, 0, Color.black);
                        var made = CharMat.Make(over != "" ? over : kind, c);
                        if (made != null) m[i] = made;
                    }
                    r.sharedMaterials = m;
                    shown.Add(r);
                    if (any) box.Encapsulate(r.bounds); else box = r.bounds;
                    any = true;
                }
            }
            if (!any) return null;

            // where the camera stands for each kind of piece (the body looks along +z, its left is +x)
            Vector3 from;
            float roll = 0f;
            bool alone = false;
            switch (slot)
            {
                case "head": from = new Vector3(0.55f, 0.22f, 1f); break;
                case "shoulders":
                    if (!oneSide && cat == "protector")
                    {
                        // two spaulders in one part: the left one
                        Vector3 lo = box.min;
                        lo.x = box.center.x + box.extents.x * 0.12f;
                        box.SetMinMax(lo, box.max);
                        // seen from its own side, and nothing behind it in the picture
                        from = new Vector3(1f, 0.5f, 0.55f);
                        alone = true;
                        break;
                    }
                    from = oneSide ? new Vector3(0.7f, 0.55f, 1f) : new Vector3(0.3f, 0.35f, 1f);
                    break;
                case "hands":
                    {
                        // one glove of the pair: the left, from the wrist (or the elbow) out to the fingers
                        bool arm = false;
                        foreach (object c in J.L(J.Get(J.Get(J.Get(Wardrobe.Data, "covers"), "hands"), cat))) arm |= J.S(c) == "LowerArms";
                        float len = Mathf.Min(arm ? 0.5f : 0.4f, box.size.x * 0.5f);
                        Vector3 max = box.max, min = box.min;
                        min.x = max.x - len;
                        box.SetMinMax(min, max);
                        from = new Vector3(0.1f, 0.7f, 1f);
                        roll = -52f;
                        break;
                    }
                case "legs": from = new Vector3(0.35f, 0.08f, 1f); break;
                case "feet": from = new Vector3(0.85f, 0.42f, 1f); break;
                default: from = new Vector3(0.28f, 0.12f, 1f); break;         // the chest
            }
            Frame(box, from.normalized, Quaternion.AngleAxis(roll, from.normalized) * Vector3.up, 1.06f, alone);
            var tex = Take(key, item);
            foreach (var r in shown)
            {
                r.enabled = false;
                r.sharedMaterials = plain[r];
            }
            LastInfo = item + ": " + prefix + (oneSide ? "_L" : "*") + " " + shown.Count + " surfaces";
            return tex;
        }

        // ------------------------------------------------------------ arms: the model itself

        static Texture2D Arm(string key, string item, bool shield)
        {
            string model = Folk.ArmOf(item, Items.Arch, shield);
            var holder = new GameObject("ItemStudioPiece");
            holder.transform.SetParent(studio.transform, false);
            var piece = Wardrobe.Piece(model, 0, holder.transform, false);
            if (piece == null)
            {
                Object.Destroy(holder);
                return null;
            }
            bool any = false;
            var box = new Bounds();
            var made = new List<Material>();
            metals.TryGetValue(item, out string[] metal);
            foreach (var r in piece.GetComponentsInChildren<Renderer>(true))
            {
                r.gameObject.layer = Layer;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                if (any) box.Encapsulate(r.bounds); else box = r.bounds;
                any = true;
                if (metal == null) continue;
                var ms = r.materials;                // copies of its own, for this picture only
                foreach (var m in ms)
                {
                    if (m == null) continue;
                    made.Add(m);
                    Dye(m, metal, shield);
                }
            }
            Texture2D tex = null;
            if (any)
            {
                Vector3 size = box.size, origin = holder.transform.position;
                int thin = size.x <= size.y && size.x <= size.z ? 0 : size.y <= size.z ? 1 : 2;
                int longest = size.x >= size.y && size.x >= size.z ? 0 : size.y >= size.z ? 1 : 2;
                if (longest == thin) longest = (thin + 1) % 3;
                Vector3 view = Axis(thin), along = Axis(longest);
                // the tip is the end farther from where the hand holds it
                if (box.max[longest] - origin[longest] < origin[longest] - box.min[longest]) along = -along;
                if (shield)
                {
                    // the face is the side that stands out farther (the boss), and a shield's point hangs down
                    if (box.max[thin] - origin[thin] < origin[thin] - box.min[thin]) view = -view;
                    Vector3 up = thin == 1 ? Vector3.forward : Vector3.up;
                    Vector3 side = Vector3.Cross(up, view).normalized;
                    Vector3 from = (view + side * 0.36f + up * 0.16f).normalized;
                    Frame(box, from, up, 1.05f);
                }
                else
                {
                    float length = size[longest];
                    if (length > 1.8f)
                    {
                        // a spear is too long for a picture: its head and the half of the shaft under it
                        Vector3 min = box.min, max = box.max;
                        if (along[longest] > 0f) min[longest] = max[longest] - length * 0.5f; else max[longest] = min[longest] + length * 0.5f;
                        box.SetMinMax(min, max);
                    }
                    int third = 3 - thin - longest;
                    // a blade as long as it is would be a hair in the picture: it is drawn broader than it is,
                    // as the painters of such pictures do
                    float broad = Mathf.Clamp(box.size[longest] / (4.6f * Mathf.Max(0.02f, box.size[third])), 1f, 2.6f);
                    if (broad > 1.01f)
                    {
                        Vector3 scale = Vector3.one, min = box.min, max = box.max;
                        scale[third] = scale[thin] = broad;
                        holder.transform.localScale = scale;
                        foreach (int ax in new[] { third, thin })
                        {
                            min[ax] = origin[ax] + (min[ax] - origin[ax]) * broad;
                            max[ax] = origin[ax] + (max[ax] - origin[ax]) * broad;
                        }
                        box.SetMinMax(min, max);
                    }
                    Vector3 from = (view + Axis(third) * 0.3f + along * 0.12f).normalized;
                    // it lies across the picture from the lower left to the upper right
                    Vector3 up = Quaternion.AngleAxis(42f, from) * along;
                    Frame(box, from, up, 1.04f);
                }
                tex = Take(key, item);
            }
            LastInfo = item + ": " + model + (metal != null ? " in its own colours" : "");
            holder.SetActive(false);
            Object.Destroy(holder);
            foreach (var m in made) Object.Destroy(m);
            return tex;
        }

        static Vector3 Axis(int i) => i == 0 ? Vector3.right : i == 1 ? Vector3.up : Vector3.forward;

        /// <summary>Give one material of a shared model the item's own colour, by what the part is made of.</summary>
        static void Dye(Material m, string[] metal, bool shield)
        {
            string n = m.name.ToLowerInvariant();
            string prop = m.HasProperty("baseColorFactor") ? "baseColorFactor" : m.HasProperty("_BaseColor") ? "_BaseColor" : m.HasProperty("_Color") ? "_Color" : "";
            if (prop == "") return;
            string tex = m.HasProperty("baseColorTexture") ? "baseColorTexture" : m.HasProperty("_BaseMap") ? "_BaseMap" : m.HasProperty("_MainTex") ? "_MainTex" : "";
            bool painted = tex != "" && m.GetTexture(tex) != null;
            int role;
            if (shield) role = painted ? 0 : n.Contains("back") ? -1 : 1;
            else if (n.Contains("string")) role = -1;
            else if (Has(n, "jade", "gem", "turquoise", "ruby", "sapphire", "eye", "orb", "amber")) role = 3;
            else if (Has(n, "silk", "leather", "wrap", "grip", "cord", "linen", "sinew", "hair", "tassel", "cloth", "hide")) role = 2;
            else if (Has(n, "darkiron", "blackened", "bronze", "gilt", "gold", "brass", "horn", "guard", "sapwood")) role = 1;
            else if (Has(n, "wood", "yew", "bamboo", "lacquer", "ash")) role = 4;
            else if (Has(n, "steel", "iron", "edge")) role = 0;
            else role = -1;
            if (role < 0 || role >= metal.Length || metal[role] == "") return;
            Color c = CharMat.Hex(metal[role]);
            if (painted)
            {
                // over a painted face the colour is a wash, not a coat
                Color own = m.GetColor(prop);
                c = new Color(own.r * c.r, own.g * c.g, own.b * c.b, own.a);
            }
            else c.a = m.GetColor(prop).a;
            m.SetColor(prop, c);
        }

        static bool Has(string name, params string[] words)
        {
            foreach (string w in words) if (name.Contains(w)) return true;
            return false;
        }

        // ------------------------------------------------------------ the camera

        /// <summary>Stand the camera `from` the box's side so that the whole box is in the picture.</summary>
        static void Frame(Bounds box, Vector3 from, Vector3 up, float margin, bool alone = false)
        {
            Transform t = cam.transform;
            t.position = box.center + from * 12f;
            t.rotation = Quaternion.LookRotation(-from, up);
            float w = 0f, h = 0f, deep = 0f;
            for (int i = 0; i < 8; i++)
            {
                Vector3 corner = box.center + Vector3.Scale(box.extents, new Vector3((i & 1) == 0 ? -1f : 1f, (i & 2) == 0 ? -1f : 1f, (i & 4) == 0 ? -1f : 1f));
                Vector3 d = corner - box.center;
                w = Mathf.Max(w, Mathf.Abs(Vector3.Dot(d, t.right)));
                h = Mathf.Max(h, Mathf.Abs(Vector3.Dot(d, t.up)));
                deep = Mathf.Max(deep, Mathf.Abs(Vector3.Dot(d, t.forward)));
            }
            // `alone`: what stands behind the box is left out
            cam.farClipPlane = alone ? 12f + deep * 1.02f : 40f;
            cam.orthographicSize = Mathf.Max(0.02f, Mathf.Max(w, h) * margin);
        }

        static Color32[] Expose(RenderTexture rt, Texture2D into, Color background)
        {
            cam.backgroundColor = background;
            cam.targetTexture = rt;
            cam.Render();
            cam.targetTexture = null;
            var old = RenderTexture.active;
            RenderTexture.active = rt;
            into.ReadPixels(new Rect(0f, 0f, Shot, Shot), 0, 0);
            RenderTexture.active = old;
            return into.GetPixels32();
        }

        static readonly float[] toLinear = new float[256];

        /// <summary>The picture of what stands before the camera, with nothing behind it.</summary>
        static Texture2D Take(string key, string item)
        {
            if (toLinear[255] == 0f) for (int i = 0; i < 256; i++) toLinear[i] = Mathf.GammaToLinearSpace(i / 255f);
            var rt = RenderTexture.GetTemporary(Shot, Shot, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default, 4);
            var read = new Texture2D(Shot, Shot, TextureFormat.RGBA32, false);
            bool fog = RenderSettings.fog;
            RenderSettings.fog = false;
            var onBlack = Expose(rt, read, new Color(0f, 0f, 0f, 1f));
            var onWhite = Expose(rt, read, new Color(1f, 1f, 1f, 1f));
            RenderSettings.fog = fog;
            RenderTexture.ReleaseTemporary(rt);
            Object.Destroy(read);

            // what differs between the two is background: the rest is the thing itself
            int n = Shot * Shot;
            var r = new float[n];
            var g = new float[n];
            var b = new float[n];
            var a = new float[n];
            for (int i = 0; i < n; i++)
            {
                float br = toLinear[onBlack[i].r], bg = toLinear[onBlack[i].g], bb = toLinear[onBlack[i].b];
                float through = ((toLinear[onWhite[i].r] - br) + (toLinear[onWhite[i].g] - bg) + (toLinear[onWhite[i].b] - bb)) / 3f;
                float al = Mathf.Clamp01(1f - through);
                if (al < 0.004f) continue;
                a[i] = al;
                r[i] = br; g[i] = bg; b[i] = bb;      // already weighed by how much of the pixel it covers
            }
            // a dark line round it, as round the drawn pictures
            const int reach = 3;
            var line = new float[n];
            for (int y = 0; y < Shot; y++)
                for (int x = 0; x < Shot; x++)
                {
                    int i = y * Shot + x;
                    if (a[i] >= 0.99f) continue;
                    float best = 0f;
                    for (int dy = -reach; dy <= reach; dy++)
                    {
                        int yy = y + dy;
                        if (yy < 0 || yy >= Shot) continue;
                        for (int dx = -reach; dx <= reach; dx++)
                        {
                            int xx = x + dx;
                            if (xx < 0 || xx >= Shot || dx * dx + dy * dy > reach * reach + 1) continue;
                            float s = a[yy * Shot + xx];
                            if (s > best) best = s;
                        }
                    }
                    line[i] = best * 0.8f * (1f - a[i]);
                }
            var px = new Color32[Size * Size];
            int filled = 0;
            for (int y = 0; y < Size; y++)
                for (int x = 0; x < Size; x++)
                {
                    float sr = 0f, sg = 0f, sb = 0f, sa = 0f;
                    for (int k = 0; k < 4; k++)
                    {
                        int i = (y * 2 + (k >> 1)) * Shot + x * 2 + (k & 1);
                        sr += r[i] + 0.004f * line[i];
                        sg += g[i] + 0.004f * line[i];
                        sb += b[i] + 0.004f * line[i];
                        sa += a[i] + line[i];
                    }
                    sa *= 0.25f;
                    if (sa <= 0.003f) continue;
                    if (sa > 0.5f) filled++;
                    float inv = 0.25f / sa;
                    px[y * Size + x] = new Color(Mathf.LinearToGammaSpace(Mathf.Clamp01(sr * inv)), Mathf.LinearToGammaSpace(Mathf.Clamp01(sg * inv)), Mathf.LinearToGammaSpace(Mathf.Clamp01(sb * inv)), Mathf.Clamp01(sa));
                }
            if (filled < 40) return null;                 // nothing stood before the camera
            if (grades.TryGetValue(item, out float[] grade))
                for (int i = 0; i < px.Length; i++)
                {
                    if (px[i].a == 0) continue;
                    Color.RGBToHSV(px[i], out float hue, out float sat, out float val);
                    Color c = Color.HSVToRGB(Mathf.Repeat(hue + grade[0] / 360f, 1f), Mathf.Clamp01(sat * grade[1]), Mathf.Clamp01(val * grade[2]));
                    c.a = px[i].a / 255f;
                    px[i] = c;
                }
            var tex = new Texture2D(Size, Size, TextureFormat.RGBA32, false) { name = "Item_" + key, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            tex.SetPixels32(px);
            tex.Apply(false, false);
            return tex;
        }

        // ------------------------------------------------------------ for the test walk

        /// <summary>How much of a picture is covered (0..1), and its mean colour.</summary>
        public static float Cover(Texture2D t, out Color mean)
        {
            mean = Color.clear;
            if (t == null || !t.isReadable) return 0f;
            var px = t.GetPixels32();
            float r = 0f, g = 0f, b = 0f, n = 0f;
            foreach (var c in px)
            {
                if (c.a < 128) continue;
                r += c.r; g += c.g; b += c.b; n += 1f;
            }
            if (n > 0f) mean = new Color(r / n / 255f, g / n / 255f, b / n / 255f, 1f);
            return n / px.Length;
        }

        /// <summary>How far two pictures are apart: the mean difference of the pixels either of them covers (0 the same, 1 black against white).</summary>
        public static float Apart(Texture2D x, Texture2D y)
        {
            if (x == null || y == null || !x.isReadable || !y.isReadable || x.width != y.width || x.height != y.height) return 1f;
            var p = x.GetPixels32();
            var q = y.GetPixels32();
            float d = 0f, covered = 0f;
            for (int i = 0; i < p.Length; i++)
            {
                float pa = p[i].a / 255f, qa = q[i].a / 255f;
                if (pa < 0.1f && qa < 0.1f) continue;
                covered += 1f;
                d += (Mathf.Abs(p[i].r * pa - q[i].r * qa) + Mathf.Abs(p[i].g * pa - q[i].g * qa) + Mathf.Abs(p[i].b * pa - q[i].b * qa)) / 765f + Mathf.Abs(pa - qa) * 0.5f;
            }
            return covered > 0f ? d / covered : 0f;
        }
    }
}
