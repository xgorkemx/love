using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The look window (C): the body (build, skin, hair, eyes, headwear), the
    /// outfit and its dye, and the costumes, bought with gold and worn over
    /// the armour. A picture of the character, lit and turned by hand, shows
    /// every change as it is made.
    /// </summary>
    public static class LookUi
    {
        public static bool Open;
        public static int Tab;                    // 0 body, 1 outfit, 2 costumes
        public static float Turn = 200f;          // the picture's camera, degrees round the character
        public static bool Close;                 // the picture shows the head and shoulders
        public static string Note = "";
        public static float FocusDist = 0.42f;   // how far from it
        public static Transform Focus;            // the picture looks at this from close by (for the test's pictures of a hand)

        static readonly string[] tabs = { "Body", "Outfit", "Costumes" };
        static readonly Color Panel = new Color(0.07f, 0.08f, 0.1f, 0.94f), Bar = new Color(0.1f, 0.13f, 0.16f, 0.96f);
        static readonly Color Dim = new Color(0.75f, 0.75f, 0.72f), Gold = new Color(1f, 0.85f, 0.4f), Accent = new Color(0.6f, 0.95f, 0.9f);
        static Camera cam;
        static Light key;
        static RenderTexture picture;
        static GUIStyle wrap, mid;

        public static RenderTexture Picture => picture;
        public static Rect WinRect(float w) => new Rect(Mathf.Max(20f, w * 0.5f - 480f), 92f, 700f, 706f);
        public static bool Contains(Vector2 m, float w) => Open && WinRect(w).Contains(m);

        public static void Show(bool open)
        {
            if (open == Open) return;
            if (open)
            {
                AlchemyUi.Show(false);
                SkillUi.Open = false;
                BagUi.CloseShop();
            }
            Open = open;
            Note = "";
            if (!open && Looks.Trying != "")
            {
                Looks.Trying = "";
                Looks.Touch();
            }
            Sfx.Play("ui_click", 0.5f);
        }

        public static void Tick(Player p)
        {
            if (Input.GetKeyDown(KeyCode.C)) Show(!Open);
            if (Open && (!p.Alive || p.Travelling || AlchemyUi.Open || BagUi.ShopOpen || SkillUi.Open)) Show(false);
            Aim(p);
        }

        /// <summary>The picture's camera and light: made when first needed, drawing only the player's body.</summary>
        static void Aim(Player p)
        {
            if (!Open)
            {
                if (cam != null) cam.enabled = false;
                if (key != null) key.enabled = false;
                return;
            }
            if (cam == null)
            {
                var go = new GameObject("LookCamera");
                cam = go.AddComponent<Camera>();
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = new Color(0.1f, 0.12f, 0.15f, 1f);
                cam.cullingMask = 1 << Wardrobe.Layer;
                cam.nearClipPlane = 0.1f;
                cam.farClipPlane = 12f;
                cam.depth = -5f;
                cam.allowHDR = false;
                cam.allowMSAA = false;
                picture = new RenderTexture(520, 840, 24) { name = "Look" };
                cam.targetTexture = picture;
                var lg = new GameObject("LookLight");
                lg.transform.SetParent(go.transform, false);
                lg.transform.localRotation = Quaternion.Euler(18f, -24f, 0f);
                key = lg.AddComponent<Light>();
                key.type = LightType.Directional;
                key.color = new Color(0.92f, 0.96f, 1f);
                key.intensity = 0.28f;
                key.shadows = LightShadows.None;
                key.cullingMask = 1 << Wardrobe.Layer;
            }
            cam.enabled = key.enabled = true;
            float height = Close ? 1.56f : 0.98f, dist = Close ? 1.05f : 3.0f;
            cam.fieldOfView = Close ? 24f : 36f;
            Vector3 at = p.transform.position + Vector3.up * height;
            if (Focus != null)
            {
                at = Focus.position;
                dist = FocusDist;
                cam.fieldOfView = FocusDist > 0.6f ? 28f : 22f;
            }
            Vector3 dir = Quaternion.Euler(0f, p.transform.eulerAngles.y + Turn, 0f) * Vector3.forward;
            cam.transform.position = at - dir * dist + Vector3.up * (Close ? 0.04f : 0.12f);
            cam.transform.rotation = Quaternion.LookRotation(at - cam.transform.position);
        }

        static void Styles(Hud h)
        {
            if (wrap != null) return;
            wrap = new GUIStyle(h.Small2) { wordWrap = true, alignment = TextAnchor.UpperLeft };
            mid = new GUIStyle(h.Small2) { alignment = TextAnchor.MiddleCenter };
        }

        static bool Pick(Hud h, Rect r, string text, bool on, bool enabled = true)
        {
            GUI.enabled = enabled;
            GUI.color = on ? new Color(0.65f, 1f, 0.92f) : Color.white;
            bool hit = GUI.Button(r, text, h.Button);
            GUI.color = Color.white;
            GUI.enabled = true;
            if (hit) Sfx.Play("ui_click", 0.5f);
            return hit;
        }

        /// <summary>A row of colour squares; returns the one clicked, or -1.</summary>
        static int Swatches(Hud h, float x, float y, Looks.Named[] list, int chosen, float size = 30f)
        {
            int hit = -1;
            for (int i = 0; i < list.Length; i++)
            {
                var r = new Rect(x + i * (size + 6f), y, size, size);
                Color c = list[i].Hex == "" ? new Color(0.3f, 0.3f, 0.3f) : list[i].Colour;
                h.Box(r, c, 6f);
                if (list[i].Hex == "") h.Text(r, "×", mid, Dim);
                GUI.DrawTexture(new Rect(r.x - 2f, r.y - 2f, r.width + 4f, r.height + 4f), h.White, ScaleMode.StretchToFill, true, 0f,
                    i == chosen ? Color.white : new Color(1f, 1f, 1f, 0.18f), i == chosen ? 2f : 1f, 7f);
                if (Event.current.type == EventType.MouseDown && r.Contains(Event.current.mousePosition))
                {
                    hit = i;
                    Event.current.Use();
                    Sfx.Play("ui_click", 0.5f);
                }
            }
            return hit;
        }

        public static void Draw(Hud h, Player p)
        {
            if (!Open) return;
            Styles(h);
            Rect win = WinRect(h.W);
            h.Box(win, Panel, 10f);
            h.Box(new Rect(win.x, win.y, win.width, 36f), Bar, 10f);
            h.Text(new Rect(win.x, win.y + 4f, win.width, 28f), "Character", h.Head, Accent);
            if (GUI.Button(new Rect(win.xMax - 34f, win.y + 5f, 28f, 26f), "×", h.Button))
            {
                Show(false);
                return;
            }

            // the picture
            var pic = new Rect(win.x + 12f, win.y + 46f, 260f, 420f);
            h.Box(pic, new Color(0f, 0f, 0f, 0.6f), 8f);
            if (picture != null && Event.current.type == EventType.Repaint) GUI.DrawTexture(new Rect(pic.x + 2f, pic.y + 2f, pic.width - 4f, pic.height - 4f), picture, ScaleMode.ScaleAndCrop, false);
            if (Looks.Trying != "") h.Text(new Rect(pic.x, pic.y + 6f, pic.width, 20f), "Trying on: " + Looks.ThemeOf(Looks.Trying).Name, mid, Gold);
            float by = pic.yMax + 8f;
            if (GUI.RepeatButton(new Rect(pic.x, by, 52f, 30f), "◄", h.Button)) Turn -= 140f * Time.unscaledDeltaTime;
            if (GUI.RepeatButton(new Rect(pic.xMax - 52f, by, 52f, 30f), "►", h.Button)) Turn += 140f * Time.unscaledDeltaTime;
            if (Pick(h, new Rect(pic.x + 60f, by, 66f, 30f), "Body", !Close)) Close = false;
            if (Pick(h, new Rect(pic.x + 134f, by, 66f, 30f), "Face", Close)) Close = true;
            float ly = by + 42f;
            h.Text(new Rect(pic.x, ly, pic.width, 20f), Looks.Worn.Name + (Looks.Dye > 0 ? ", " + Looks.Dyes[Looks.Dye].Name.ToLowerInvariant() : ""), h.Label, Color.white);
            GUI.Label(new Rect(pic.x, ly + 22f, pic.width, 60f), "<color=#bfbfb8>" + Looks.Worn.Blurb + "</color>", wrap);
            var jw = Wardrobe.Me != null ? Wardrobe.Me.Jewels.Info : "none";
            GUI.Label(new Rect(pic.x, ly + 84f, pic.width, 60f), "<color=#9a9a96>Jewellery: " + jw + "</color>", wrap);
            h.Text(new Rect(pic.x, win.yMax - 30f, pic.width, 20f), Economy.Fmt(p.Gold) + " gold", h.Label, Gold);

            // the tabs
            float x0 = pic.xMax + 16f, cw = win.xMax - 12f - x0, tw = cw / 3f;
            for (int i = 0; i < tabs.Length; i++)
                if (Pick(h, new Rect(x0 + i * tw, win.y + 46f, tw - 4f, 30f), tabs[i], Tab == i))
                {
                    Tab = i;
                    Note = "";
                    if (Looks.Trying != "") { Looks.Trying = ""; Looks.Touch(); }
                }
            float y = win.y + 90f;
            if (Tab == 0) Body(h, x0, y, cw);
            else if (Tab == 1) Outfit(h, x0, y, cw);
            else Costumes(h, p, x0, y, cw);
            if (Note != "") GUI.Label(new Rect(x0, win.yMax - 34f, cw, 30f), "<color=#ffc766>" + Note + "</color>", wrap);
        }

        static void Body(Hud h, float x, float y, float cw)
        {
            h.Text(new Rect(x, y, cw, 20f), "Build", h.Label, Dim);
            if (Pick(h, new Rect(x, y + 22f, 110f, 30f), "Man", Looks.Male)) Looks.SetGender(0);
            if (Pick(h, new Rect(x + 116f, y + 22f, 110f, 30f), "Woman", !Looks.Male)) Looks.SetGender(1);
            y += 66f;
            h.Text(new Rect(x, y, cw, 20f), "Skin:  " + Looks.Skins[Looks.Skin].Name, h.Label, Dim);
            int pick = Swatches(h, x, y + 24f, Looks.Skins, Looks.Skin);
            if (pick >= 0) { Looks.Skin = pick; Looks.Touch(); }
            y += 68f;
            h.Text(new Rect(x, y, cw, 20f), "Hair", h.Label, Dim);
            var hairs = Looks.Hairs;
            float bw = (cw - 6f * (hairs.Length - 1)) / hairs.Length;
            for (int i = 0; i < hairs.Length; i++)
                if (Pick(h, new Rect(x + i * (bw + 6f), y + 22f, bw, 30f), hairs[i].Name, Looks.Hair == i)) { Looks.Hair = i; Looks.Touch(); }
            y += 64f;
            h.Text(new Rect(x, y, cw, 20f), "Hair colour:  " + Looks.HairColours[Looks.HairColour].Name, h.Label, Dim);
            pick = Swatches(h, x, y + 24f, Looks.HairColours, Looks.HairColour);
            if (pick >= 0) { Looks.HairColour = pick; Looks.Touch(); }
            y += 68f;
            h.Text(new Rect(x, y, cw, 20f), "Eyes:  " + Looks.EyeColours[Looks.Eyes].Name, h.Label, Dim);
            pick = Swatches(h, x, y + 24f, Looks.EyeColours, Looks.Eyes);
            if (pick >= 0) { Looks.Eyes = pick; Looks.Touch(); }
            y += 68f;
            h.Text(new Rect(x, y, cw, 20f), "Headwear", h.Label, Dim);
            var heads = Looks.Headwears;
            bw = (cw - 6f * (heads.Length - 1)) / heads.Length;
            for (int i = 0; i < heads.Length; i++)
                if (Pick(h, new Rect(x + i * (bw + 6f), y + 22f, bw, 30f), heads[i][0], Looks.Headwear == i)) { Looks.Headwear = i; Looks.Touch(); }
            y += 64f;
            if (Looks.Male)
            {
                h.Text(new Rect(x, y, cw, 20f), "Marks", h.Label, Dim);
                if (Pick(h, new Rect(x, y + 22f, 130f, 30f), Looks.Beard ? "Beard: on" : "Beard: off", Looks.Beard)) { Looks.Beard = !Looks.Beard; Looks.Touch(); }
                if (Pick(h, new Rect(x + 136f, y + 22f, 130f, 30f), Looks.Tattoo ? "Tattoo: on" : "Tattoo: off", Looks.Tattoo)) { Looks.Tattoo = !Looks.Tattoo; Looks.Touch(); }
                y += 60f;
                GUI.Label(new Rect(x, y, cw, 40f), "<color=#9a9a96>The tattoo is on the chest: it shows with an outfit that leaves the chest bare.</color>", wrap);
            }
            else GUI.Label(new Rect(x, y, cw, 40f), "<color=#9a9a96>A helmet or a hood covers the hair and the headwear.</color>", wrap);
        }

        static void Outfit(Hud h, float x, float y, float cw)
        {
            var list = Looks.Outfits;
            for (int i = 0; i < list.Length; i++)
            {
                var r = new Rect(x, y, cw, 74f);
                bool on = Looks.Outfit0 == i;
                h.Box(r, on ? new Color(0.16f, 0.26f, 0.25f, 0.9f) : new Color(0f, 0f, 0f, 0.35f), 7f);
                if (on) GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(0.6f, 0.95f, 0.9f, 0.7f), 1.2f, 7f);
                h.Text(new Rect(r.x + 10f, r.y + 6f, r.width - 20f, 22f), list[i].Name, h.Label, on ? Accent : Color.white);
                GUI.Label(new Rect(r.x + 10f, r.y + 28f, r.width - 20f, 44f), "<color=#bfbfb8>" + list[i].Blurb + "</color>", wrap);
                if (Event.current.type == EventType.MouseDown && r.Contains(Event.current.mousePosition))
                {
                    Looks.Outfit0 = i;
                    Looks.Touch();
                    Event.current.Use();
                    Sfx.Play("ui_click", 0.5f);
                }
                y += 80f;
            }
            y += 6f;
            h.Text(new Rect(x, y, cw, 20f), "Dye:  " + Looks.Dyes[Looks.Dye].Name, h.Label, Dim);
            int pick = Swatches(h, x, y + 24f, Looks.Dyes, Looks.Dye);
            if (pick >= 0) { Looks.Dye = pick; Looks.Touch(); }
            y += 66f;
            GUI.Label(new Rect(x, y, cw, 60f), "<color=#9a9a96>Armour replaces the outfit where it is worn: a cuirass takes the place of the shirt, greaves of the trousers. A costume goes over everything.</color>", wrap);
        }

        static void Costumes(Hud h, Player p, float x, float y, float cw)
        {
            float nameW = 138f, bw = (cw - nameW - 12f) / 3f;
            for (int s = 0; s < 3; s++) h.Text(new Rect(x + nameW + 6f + s * (bw + 3f), y - 4f, bw, 18f), Looks.SlotNames[s], mid, Dim);
            y += 18f;
            foreach (var t in Looks.Themes)
            {
                var r = new Rect(x, y, cw, 50f);
                bool trying = Looks.Trying == t.Key;
                h.Box(r, trying ? new Color(0.3f, 0.24f, 0.1f, 0.9f) : new Color(0f, 0f, 0f, 0.35f), 7f);
                var nr = new Rect(r.x, r.y, nameW, r.height);
                h.Text(new Rect(r.x + 8f, r.y + 4f, nameW, 20f), t.Name, h.Label, trying ? Gold : Color.white);
                h.Text(new Rect(r.x + 8f, r.y + 26f, nameW, 18f), trying ? "trying on" : "click to try on", h.Small2, Dim);
                if (Event.current.type == EventType.MouseDown && nr.Contains(Event.current.mousePosition))
                {
                    Looks.Trying = trying ? "" : t.Key;
                    Looks.Touch();
                    Event.current.Use();
                    Sfx.Play("ui_click", 0.5f);
                }
                for (int s = 0; s < 3; s++)
                {
                    var br = new Rect(x + nameW + 6f + s * (bw + 3f), y + 8f, bw, 34f);
                    string slot = Looks.Slots[s];
                    if (!Looks.CostumeExists(Looks.Part(t.Key, slot))) continue;
                    bool owned = Looks.Has(t.Key, slot), worn = Looks.WornIn(s) == t.Key;
                    int price = Looks.PriceOf(t, s);
                    string label = worn ? "Take off" : owned ? "Wear" : Economy.Fmt(price) + " g";
                    if (Pick(h, br, label, worn, owned || p.Gold >= price)) Act(p, t, s);
                    if (br.Contains(Event.current.mousePosition)) Note = Looks.PieceName(t, s) + (owned ? "" : ": " + t.Blurb);
                }
                y += 54f;
            }
        }

        /// <summary>Buy a costume piece that is not owned, else wear it or take it off. Returns what happened.</summary>
        public static string Act(Player p, Looks.Theme t, int s)
        {
            string slot = Looks.Slots[s];
            if (!Looks.CostumeExists(Looks.Part(t.Key, slot))) return "none";
            if (Looks.WornIn(s) == t.Key)
            {
                Looks.Wear(s, "");
                return "off";
            }
            string result = "worn";
            if (!Looks.Has(t.Key, slot))
            {
                int price = Looks.PriceOf(t, s);
                if (p.Gold < price)
                {
                    Note = "That costs " + Economy.Fmt(price) + " gold.";
                    return "poor";
                }
                p.Gold -= price;
                Looks.Owned.Add(t.Key + "/" + slot);
                Sfx.Play("coin", 0.6f);
                Hud.Log("Bought: " + Looks.PieceName(t, s) + " for " + Economy.Fmt(price) + " gold.");
                result = "bought";
            }
            if (Looks.Trying != "") Looks.Trying = "";
            Looks.Wear(s, t.Key);
            return result;
        }
    }
}
