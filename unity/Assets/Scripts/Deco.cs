using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The art and the styles of the start screens: the wordmark, the band
    /// ornament, the nine-slice panel, button and field frames, the slider
    /// bead and the title font. The pictures are drawn by
    /// tools/unity/bake_ui.py into StreamingAssets/ui and read as they are;
    /// the font is the project's Cinzel (SIL OFL).
    /// </summary>
    public static class Deco
    {
        public static Texture2D Logo, Medallion, Bead, Gem;
        public static Font Cinzel;
        public static GUIStyle Panel, Button, SmallButton, Field, Title, Caps, CapsLeft, Text, TextRight, TextCentre, Wrap, Big;
        public static readonly Color Gold = new Color(0.93f, 0.76f, 0.38f), GoldHi = new Color(1f, 0.92f, 0.66f), GoldLo = new Color(0.55f, 0.38f, 0.14f);
        public static readonly Color Jade = new Color(0.62f, 0.9f, 0.76f), Paper = new Color(0.93f, 0.91f, 0.84f), Dim = new Color(0.66f, 0.68f, 0.66f);
        public static readonly Color Bad = new Color(1f, 0.58f, 0.48f), Good = new Color(0.6f, 0.95f, 0.7f), Band = new Color(0.012f, 0.014f, 0.016f, 1f);
        public const float BandH = 112f;
        static bool ready;

        static Texture2D Load(string name, bool mips)
        {
            string path = Path.Combine(Application.streamingAssetsPath, "ui", name);
            if (!File.Exists(path))
            {
                Debug.LogWarning("[Jade] picture not found: " + path);
                return null;
            }
            var t = new Texture2D(2, 2, TextureFormat.RGBA32, mips) { name = name, wrapMode = TextureWrapMode.Clamp };
            t.LoadImage(File.ReadAllBytes(path), true);
            t.filterMode = mips ? FilterMode.Trilinear : FilterMode.Bilinear;
            return t;
        }

        static GUIStyle Framed(GUIStyle from, Texture2D tex, int border)
        {
            var s = new GUIStyle(from) { border = new RectOffset(border, border, border, border) };
            if (tex != null) s.normal.background = s.hover.background = s.active.background = s.focused.background = s.onNormal.background = tex;
            return s;
        }

        /// <summary>Call from OnGUI before drawing: loads the pictures and makes the styles once.</summary>
        public static void Ready()
        {
            if (ready) return;
            ready = true;
            Logo = Load("logo.png", true);
            Medallion = Load("medallion.png", true);
            Bead = Load("bead.png", false);
            Gem = Load("gem.png", false);
            Cinzel = Resources.Load<Font>("G/fonts/Cinzel");
            Texture2D panel = Load("panel.png", false), button = Load("button.png", false), hot = Load("button_hot.png", false), down = Load("button_down.png", false), field = Load("field.png", false);

            Panel = Framed(GUIStyle.none, panel, 16);
            Button = Framed(GUI.skin.button, button, 10);
            Button.font = Cinzel;
            Button.fontSize = 17;
            Button.fontStyle = FontStyle.Bold;
            Button.alignment = TextAnchor.MiddleCenter;
            Button.padding = new RectOffset(6, 6, 2, 0);
            if (hot != null) Button.hover.background = Button.focused.background = hot;
            if (down != null) Button.active.background = down;
            Button.normal.textColor = Button.focused.textColor = Paper;
            Button.hover.textColor = Color.white;
            Button.active.textColor = Gold;
            SmallButton = new GUIStyle(Button) { fontSize = 13 };
            Field = Framed(GUI.skin.textField, field, 6);
            Field.fontSize = 16;
            Field.alignment = TextAnchor.MiddleLeft;
            Field.padding = new RectOffset(8, 8, 2, 2);
            Field.normal.textColor = Field.focused.textColor = Field.hover.textColor = Color.white;

            Title = new GUIStyle(GUI.skin.label) { font = Cinzel, fontSize = 34, alignment = TextAnchor.MiddleLeft, wordWrap = false };
            Caps = new GUIStyle(Title) { fontSize = 18, alignment = TextAnchor.MiddleCenter };
            CapsLeft = new GUIStyle(Caps) { alignment = TextAnchor.MiddleLeft };
            Big = new GUIStyle(Caps) { fontSize = 24 };
            Text = new GUIStyle(GUI.skin.label) { fontSize = 15, alignment = TextAnchor.MiddleLeft, wordWrap = false, richText = true };
            TextRight = new GUIStyle(Text) { alignment = TextAnchor.MiddleRight };
            TextCentre = new GUIStyle(Text) { alignment = TextAnchor.MiddleCenter };
            Wrap = new GUIStyle(Text) { wordWrap = true, alignment = TextAnchor.UpperLeft, fontSize = 14 };
        }

        public static void Pic(Rect r, Texture2D t, Color c)
        {
            if (t == null) return;
            GUI.DrawTexture(r, t, ScaleMode.StretchToFill, true, 0f, c, 0f, 0f);
        }

        /// <summary>A label with a dark edge all round, for text over a picture.</summary>
        public static void Label(Rect r, string s, GUIStyle st, Color c, float edge = 1f)
        {
            var old = GUI.color;
            GUI.color = new Color(0f, 0f, 0f, c.a * 0.9f);
            for (int i = 0; i < 4; i++)
                GUI.Label(new Rect(r.x + (i == 0 ? -edge : i == 1 ? edge : 0f), r.y + (i == 2 ? -edge : i == 3 ? edge : 0f), r.width, r.height), s, st);
            GUI.Label(new Rect(r.x + edge, r.y + edge * 1.5f, r.width, r.height), s, st);
            GUI.color = c;
            GUI.Label(r, s, st);
            GUI.color = old;
        }

        public static void PanelBox(Rect r) => GUI.Box(r, GUIContent.none, Panel);

        /// <summary>
        /// The frame of a start screen: a black band above and below with the
        /// wheel ornament in a corner of each, gold rules along their edges, the
        /// stone at the middle of the upper rule and the screen's title.
        /// </summary>
        public static void Bands(Hud h, string title)
        {
            float w = h.W, bottom = Hud.RefH - BandH;
            for (int i = 0; i < 2; i++)
            {
                var band = new Rect(0f, i == 0 ? 0f : bottom, w, BandH);
                h.Box(band, Band);
                GUI.BeginGroup(band);
                if (i == 0) Pic(new Rect(-150f, -300f, 560f, 560f), Medallion, Color.white);
                else Pic(new Rect(w - 520f, -110f, 620f, 620f), Medallion, Color.white);
                GUI.EndGroup();
            }
            foreach (float y in new[] { BandH - 5f, bottom + 3f })
            {
                h.Box(new Rect(0f, y, w, 2f), Gold);
                h.Box(new Rect(0f, y + (y < 400f ? -4f : 4f), w, 1f), GoldLo);
            }
            if (Gem != null) Pic(new Rect(w * 0.5f - 60f, BandH - 4f - 24f, 120f, 48f), Gem, Color.white);
            Label(new Rect(70f, BandH - 62f, 800f, 46f), title, Title, new Color(0.86f, 0.84f, 0.74f), 1.5f);
        }

        public static bool Press(Rect r, string text, bool enabled = true, GUIStyle style = null)
        {
            bool was = GUI.enabled;
            GUI.enabled = was && enabled;
            bool hit = GUI.Button(r, text, style ?? Button);
            GUI.enabled = was;
            if (hit) Sfx.Play("ui_click", 0.6f);
            return hit;
        }

        static int dragging;

        /// <summary>
        /// A slider of `count` steps with an arrow at each end and a jade bead:
        /// click or drag on the track, or step with the arrows.
        /// </summary>
        public static int Slider(Hud h, Rect r, int value, int count)
        {
            if (count < 2) return 0;
            int id = GUIUtility.GetControlID(FocusType.Passive);
            float a = r.height;
            if (GUI.Button(new Rect(r.x, r.y, a, a), "<", SmallButton)) value = Mathf.Max(0, value - 1);
            if (GUI.Button(new Rect(r.xMax - a, r.y, a, a), ">", SmallButton)) value = Mathf.Min(count - 1, value + 1);
            var track = new Rect(r.x + a + 12f, r.y, r.width - a * 2f - 24f, r.height);
            h.Box(new Rect(track.x - 6f, track.center.y - 3f, track.width + 12f, 6f), new Color(0f, 0f, 0f, 0.8f), 3f);
            h.Box(new Rect(track.x - 5f, track.center.y - 2f, track.width + 10f, 1f), GoldLo);
            for (int i = 0; i < count; i++)
                h.Box(new Rect(track.x + track.width * i / (count - 1) - 1f, track.center.y - 5f, 2f, 10f), new Color(GoldLo.r, GoldLo.g, GoldLo.b, 0.8f));
            var e = Event.current;
            var grab = new Rect(track.x - 12f, track.y, track.width + 24f, track.height);
            if (e.type == EventType.MouseDown && e.button == 0 && grab.Contains(e.mousePosition))
            {
                dragging = id;
                GUIUtility.hotControl = id;
            }
            if (dragging == id && (e.type == EventType.MouseDown || e.type == EventType.MouseDrag))
            {
                value = Mathf.Clamp(Mathf.RoundToInt((e.mousePosition.x - track.x) / track.width * (count - 1)), 0, count - 1);
                e.Use();
            }
            if (dragging == id && e.rawType == EventType.MouseUp)
            {
                dragging = 0;
                if (GUIUtility.hotControl == id) GUIUtility.hotControl = 0;
            }
            float bx = track.x + track.width * value / (count - 1);
            if (Bead != null) Pic(new Rect(bx - 11f, track.center.y - 11f, 22f, 22f), Bead, Color.white);
            else h.Box(new Rect(bx - 6f, track.center.y - 9f, 12f, 18f), Jade, 4f);
            return value;
        }
    }
}
