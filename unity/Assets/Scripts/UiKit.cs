using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The one look the Skill and the Character windows share: dark brushed
    /// metal behind, a gold rim, blue and orange for what matters, and the
    /// small parts built from them (a window frame, an inset, a button, a
    /// tab, a meter). Everything is drawn through here so that a window's
    /// opening fade (UIAnimationController.Alpha) reaches every part of it.
    /// </summary>
    public static class UiKit
    {
        public static readonly Color Gold = new Color(0.95f, 0.78f, 0.38f), GoldHi = new Color(1f, 0.92f, 0.64f), GoldLo = new Color(0.5f, 0.36f, 0.14f);
        public static readonly Color Blue = new Color(0.38f, 0.72f, 1f), Orange = new Color(1f, 0.6f, 0.2f);
        public static readonly Color Ink = new Color(0.03f, 0.035f, 0.045f, 0.9f), Paper = new Color(0.93f, 0.92f, 0.88f), Dim = new Color(0.64f, 0.67f, 0.7f);
        public static readonly Color Bad = new Color(1f, 0.5f, 0.42f), Good = new Color(0.55f, 0.95f, 0.62f);

        public static GUIStyle Title, Head, Label, Small, Centre, CentreSmall, Right, RightSmall, Wrap, WrapSmall, Caps;
        /// <summary>Part of the canvas where the window being drawn does not answer the mouse (another window lies over it).</summary>
        public static Rect? Mask;

        static Texture2D metal, band, white;

        public static void Ready(Hud h)
        {
            if (Label != null) return;
            Deco.Ready();
            white = h.White;
            Label = new GUIStyle(GUI.skin.label) { fontSize = 15, richText = true, wordWrap = false, alignment = TextAnchor.MiddleLeft };
            Label.normal.textColor = Color.white;
            Small = new GUIStyle(Label) { fontSize = 13 };
            Centre = new GUIStyle(Label) { alignment = TextAnchor.MiddleCenter };
            CentreSmall = new GUIStyle(Small) { alignment = TextAnchor.MiddleCenter };
            Right = new GUIStyle(Label) { alignment = TextAnchor.MiddleRight };
            RightSmall = new GUIStyle(Small) { alignment = TextAnchor.MiddleRight };
            Wrap = new GUIStyle(Label) { wordWrap = true, alignment = TextAnchor.UpperLeft, fontSize = 14 };
            WrapSmall = new GUIStyle(Wrap) { fontSize = 13 };
            Title = new GUIStyle(Centre) { font = Deco.Cinzel, fontSize = 22, fontStyle = FontStyle.Bold };
            Head = new GUIStyle(Label) { font = Deco.Cinzel, fontSize = 16, fontStyle = FontStyle.Bold };
            Caps = new GUIStyle(Centre) { font = Deco.Cinzel, fontSize = 14, fontStyle = FontStyle.Bold };

            // brushed metal: darker towards the foot, with faint streaks along it
            var rnd = new System.Random(7);
            metal = new Texture2D(64, 64, TextureFormat.RGBA32, false) { name = "ui_metal", wrapMode = TextureWrapMode.Clamp };
            for (int y = 0; y < 64; y++)
            {
                float t = y / 63f;                          // 0 at the foot
                float streak = (float)(rnd.NextDouble() - 0.5) * 0.018f;
                for (int x = 0; x < 64; x++)
                {
                    float g = Mathf.Lerp(0.055f, 0.125f, t * t) + streak + (float)(rnd.NextDouble() - 0.5) * 0.008f;
                    metal.SetPixel(x, y, new Color(g * 0.92f, g, g * 1.16f, 1f));
                }
            }
            metal.Apply();
            band = new Texture2D(4, 32, TextureFormat.RGBA32, false) { name = "ui_band", wrapMode = TextureWrapMode.Clamp };
            for (int y = 0; y < 32; y++)
            {
                float t = y / 31f;
                float g = Mathf.Lerp(0.07f, 0.2f, t);
                for (int x = 0; x < 4; x++) band.SetPixel(x, y, new Color(g * 1.25f, g * 1.02f, g * 0.62f, 1f));
            }
            band.Apply();
        }

        /// <summary>A colour as it is drawn now: fainter while its window opens or closes.</summary>
        public static Color A(Color c) => new Color(c.r, c.g, c.b, c.a * UIAnimationController.Alpha);
        public static Color A(Color c, float alpha) => new Color(c.r, c.g, c.b, c.a * alpha * UIAnimationController.Alpha);

        public static void Box(Rect r, Color c, float radius = 0f)
        {
            if (Event.current.type == EventType.Repaint) GUI.DrawTexture(r, white, ScaleMode.StretchToFill, true, 0f, A(c), 0f, radius);
        }

        /// <summary>A rim only.</summary>
        public static void Frame(Rect r, Color c, float width = 1f, float radius = 0f)
        {
            if (Event.current.type == EventType.Repaint) GUI.DrawTexture(r, white, ScaleMode.StretchToFill, true, 0f, A(c), width, radius);
        }

        public static void Pic(Rect r, Texture t, Color c)
        {
            if (t != null && Event.current.type == EventType.Repaint) GUI.DrawTexture(r, t, ScaleMode.ScaleToFit, true, 0f, A(c), 0f, 0f);
        }

        public static void Text(Rect r, string s, GUIStyle st, Color c)
        {
            if (Event.current.type != EventType.Repaint) return;
            var old = GUI.color;
            Color cc = A(c);
            GUI.color = new Color(0f, 0f, 0f, cc.a * 0.85f);
            GUI.Label(new Rect(r.x + 1f, r.y + 1f, r.width, r.height), s, st);
            GUI.color = cc;
            GUI.Label(r, s, st);
            GUI.color = old;
        }

        /// <summary>The pointer is nowhere (a picture of a window without a tooltip in the way: the test walk's).</summary>
        public static bool Blind;

        /// <summary>Whether the pointer is over a rectangle of the window being drawn.</summary>
        public static bool Over(Rect r)
        {
            if (Blind) return false;
            Vector2 m = Event.current.mousePosition;
            return r.Contains(m) && !(Mask.HasValue && Mask.Value.Contains(m));
        }

        /// <summary>A press of a mouse button inside a rectangle (the event is then used up).</summary>
        public static bool Click(Rect r, int button = 0)
        {
            var e = Event.current;
            if (e.type != EventType.MouseDown || e.button != button || !Over(r)) return false;
            e.Use();
            return true;
        }

        /// <summary>The frame of a window: its shadow, the metal, the gold rim and the title band.</summary>
        public static void Window(Rect r, string title)
        {
            if (Event.current.type != EventType.Repaint) return;
            for (int i = 3; i >= 1; i--)
                Box(new Rect(r.x - i * 3f, r.y - i * 2f + 6f, r.width + i * 6f, r.height + i * 5f), new Color(0f, 0f, 0f, 0.14f), 14f + i * 2f);
            GUI.DrawTexture(r, metal, ScaleMode.StretchToFill, true, 0f, A(new Color(1f, 1f, 1f, 0.95f)), 0f, 10f);
            GUI.DrawTexture(new Rect(r.x + 3f, r.y + 3f, r.width - 6f, 38f), band, ScaleMode.StretchToFill, true, 0f, A(new Color(1f, 1f, 1f, 0.96f)), 0f, 8f);
            Box(new Rect(r.x + 10f, r.y + 41f, r.width - 20f, 1f), new Color(Gold.r, Gold.g, Gold.b, 0.55f));
            Frame(r, GoldLo, 3f, 10f);
            Frame(new Rect(r.x + 1f, r.y + 1f, r.width - 2f, r.height - 2f), new Color(Gold.r, Gold.g, Gold.b, 0.85f), 1.2f, 9f);
            // the corners: a small gold lozenge on each
            foreach (var c in new[] { new Vector2(r.x + 9f, r.y + 9f), new Vector2(r.xMax - 9f, r.y + 9f), new Vector2(r.x + 9f, r.yMax - 9f), new Vector2(r.xMax - 9f, r.yMax - 9f) })
            {
                var old = GUI.matrix;
                GUIUtility.RotateAroundPivot(45f, c);
                Box(new Rect(c.x - 3.5f, c.y - 3.5f, 7f, 7f), GoldHi);
                GUI.matrix = old;
            }
            Text(new Rect(r.x, r.y + 5f, r.width, 34f), title, Title, GoldHi);
        }

        /// <summary>The cross at a window's corner; true when it is pressed.</summary>
        public static bool CloseButton(Rect win, string id)
        {
            var r = new Rect(win.xMax - 40f, win.y + 8f, 28f, 28f);
            float hov = UIAnimationController.Hover(id + ".x", Over(r));
            Box(r, Color.Lerp(new Color(0.12f, 0.1f, 0.08f, 0.9f), new Color(0.55f, 0.18f, 0.12f, 0.95f), hov), 6f);
            Frame(r, Color.Lerp(GoldLo, GoldHi, hov), 1.2f, 6f);
            Text(new Rect(r.x, r.y - 1f, r.width, r.height), "×", Title, Color.Lerp(Gold, Color.white, hov));
            if (!Click(r)) return false;
            Sfx.Play("ui_click", 0.6f);
            return true;
        }

        /// <summary>A sunk panel inside a window.</summary>
        public static void Inset(Rect r)
        {
            Box(r, new Color(0.02f, 0.025f, 0.035f, 0.62f), 7f);
            Frame(r, new Color(Gold.r, Gold.g, Gold.b, 0.22f), 1f, 7f);
        }

        /// <summary>A heading inside a window: a bar of the accent colour, the words, and a fading rule.</summary>
        public static void Section(Rect r, string text, Color accent)
        {
            Box(new Rect(r.x, r.y + 3f, 4f, r.height - 6f), accent, 2f);
            Text(new Rect(r.x + 12f, r.y, r.width - 12f, r.height), text, Head, Color.Lerp(accent, Color.white, 0.25f));
            float tw = Head.CalcSize(new GUIContent(text)).x + 22f;
            if (tw < r.width - 8f) Box(new Rect(r.x + tw, r.y + r.height * 0.5f, r.width - tw, 1f), new Color(accent.r, accent.g, accent.b, 0.3f));
        }

        public static bool Button(Rect r, string text, string id, bool enabled = true, Color? accent = null, GUIStyle style = null)
        {
            Color ac = accent ?? Gold;
            bool over = enabled && Over(r);
            float hov = UIAnimationController.Hover(id, over);
            bool held = over && Input.GetMouseButton(0);
            float a = enabled ? 1f : 0.45f;
            Box(r, new Color(0.1f + 0.1f * hov, 0.09f + 0.085f * hov, 0.075f + 0.05f * hov, 0.96f * a), 6f);
            if (held) Box(r, new Color(0f, 0f, 0f, 0.3f), 6f);
            Box(new Rect(r.x + 3f, r.y + 2f, r.width - 6f, r.height * 0.42f), new Color(1f, 1f, 1f, (0.045f + 0.05f * hov) * a), 5f);
            Frame(r, new Color(ac.r, ac.g, ac.b, (0.55f + 0.45f * hov) * a), 1.4f, 6f);
            Text(new Rect(r.x, r.y + (held ? 1f : 0f), r.width, r.height), text, style ?? Caps, new Color(1f, 0.95f - 0.05f * hov, 0.82f, a));
            if (!enabled || !Click(r)) return false;
            Sfx.Play("ui_click", 0.6f);
            return true;
        }

        /// <summary>A tab of a window's row; true when it is pressed.</summary>
        public static bool Tab(Rect r, string text, bool on, string id, Color accent, Texture icon = null)
        {
            bool over = Over(r);
            float hov = UIAnimationController.Hover(id, over);
            Box(r, on ? new Color(accent.r * 0.3f, accent.g * 0.3f, accent.b * 0.3f, 0.96f) : new Color(0.07f + 0.06f * hov, 0.075f + 0.06f * hov, 0.09f + 0.06f * hov, 0.9f), 6f);
            Frame(r, on ? accent : new Color(Gold.r, Gold.g, Gold.b, 0.28f + 0.4f * hov), on ? 1.6f : 1f, 6f);
            if (on) Box(new Rect(r.x + 8f, r.yMax - 3f, r.width - 16f, 2f), accent, 1f);
            float tx = r.x;
            float tw = r.width;
            if (icon != null)
            {
                Pic(new Rect(r.x + 5f, r.y + (r.height - 20f) * 0.5f, 20f, 20f), icon, on ? Color.Lerp(accent, Color.white, 0.3f) : new Color(accent.r, accent.g, accent.b, 0.75f + 0.25f * hov));
                tx += 22f;
                tw -= 24f;
            }
            Text(new Rect(tx, r.y, tw, r.height), text, CentreSmall, on ? Color.white : Color.Lerp(Dim, Color.white, hov));
            if (on || !Click(r)) return false;
            Sfx.Play("ui_click", 0.5f);
            return true;
        }

        public static void Meter(Rect r, float part, Color fill)
        {
            Box(r, new Color(0f, 0f, 0f, 0.6f), r.height * 0.5f);
            float wide = (r.width - 2f) * Mathf.Clamp01(part);
            if (wide > 1f) Box(new Rect(r.x + 1f, r.y + 1f, wide, r.height - 2f), fill, (r.height - 2f) * 0.5f);
        }

        /// <summary>Break a sentence into lines no longer than `width` letters.</summary>
        public static void WrapInto(List<KeyValuePair<string, Color>> lines, string text, Color c, int width = 58)
        {
            string line = "";
            foreach (string word in text.Split(' '))
            {
                if (line.Length > 0 && line.Length + 1 + word.Length > width)
                {
                    lines.Add(new KeyValuePair<string, Color>(line, c));
                    line = "";
                }
                line += (line.Length > 0 ? " " : "") + word;
            }
            if (line.Length > 0) lines.Add(new KeyValuePair<string, Color>(line, c));
        }
    }
}
