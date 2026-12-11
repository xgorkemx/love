using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The status frame in the top left corner (the Godot client's
    /// pc/scripts/ui/character_status.gd): a round, live picture of the
    /// character's face in a forged ring, the name and the level on an iron
    /// plate, the life and the spirit as glossy bars that move smoothly and
    /// leave a pale trail of what was just lost (the life pulses when low, the
    /// ring flashes on a new level), and beside it the signs of what
    /// strengthens the character, each with a clock hand running round it.
    /// The metal and the bars are painted by Jade/Hud into small textures the
    /// HUD shows; the face is the character itself, seen by its own camera.
    /// </summary>
    public static class StatusUi
    {
        public const float X0 = 12f, Y0 = 8f, Wide = 338f, High = 100f;
        const float PortraitD = 96f, BarX = 108f, BarW = 214f;
        const int Scale = 2;                    // the textures are painted at twice the frame's size
        public const float BuffSize = 40f, BuffStep = 46f;

        /// <summary>A shown value that eases to the real one; the trail waits a moment, then follows.</summary>
        public class Track
        {
            public float Cur = 1f, Max = 1f, Shown = 1f, Trail = 1f;
            float hold;

            public float Frac => Mathf.Clamp01(Cur / Mathf.Max(Max, 1f));

            public void Set(float cur, float max)
            {
                float before = Frac;
                Cur = cur;
                Max = Mathf.Max(max, 1f);
                if (Frac < before - 0.0001f) hold = 0.55f;      // what was lost stays in sight for a moment
                else Trail = Mathf.Max(Trail, Frac);
            }

            public void Step(float dt)
            {
                float t = Frac;
                Shown = Mathf.MoveTowards(Shown, t, dt * Mathf.Max(0.8f, Mathf.Abs(Shown - t) * 6f));
                hold -= dt;
                if (hold <= 0f) Trail = Mathf.MoveTowards(Trail, Shown, dt * 0.9f);
                Trail = Mathf.Max(Trail, Shown);
            }

            public void Snap()
            {
                Shown = Trail = Frac;
                hold = 0f;
            }
        }

        public static readonly Track Hp = new Track(), Mp = new Track(), Foe = new Track();
        static Monster foe;
        static Material mat;
        static RenderTexture plateTex, ringTex, hpTex, mpTex, foeTex, face;
        static readonly List<RenderTexture> clocks = new List<RenderTexture>();
        static Camera cam;
        static Light key, rim;
        static float glow, pop;                 // the ring's flash and the level's leap on a new level
        static int level = -1;
        static Player seen;
        static int frame;
        static float lastGlow = -1f;
        static readonly Dictionary<string, float> born = new Dictionary<string, float>();
        static readonly List<string> gone = new List<string>();

        public static Rect FrameRect => new Rect(X0, Y0, Wide, High);
        public static Rect PortraitRect => new Rect(X0 + 4f, Y0 + 4f, PortraitD, PortraitD);
        public static Rect HpRect => new Rect(X0 + BarX, Y0 + 37f, BarW, 18f);
        public static Rect MpRect => new Rect(X0 + BarX, Y0 + 59f, BarW, 15f);
        public static RenderTexture Face => face;
        public static bool Painted => plateTex != null && plateTex.IsCreated() && ringTex != null && hpTex != null && mpTex != null;
        public static float Glow => glow;

        /// <summary>The bars jump to where they belong (the HUD's first frame, another character).</summary>
        public static void Snap()
        {
            Hp.Snap();
            Mp.Snap();
            Foe.Snap();
        }

        /// <summary>Where the sign of the i-th strengthening stands: in a row beside the frame, below it on a narrow screen.</summary>
        public static Rect BuffRect(float w, int i)
        {
            float left = X0 + Wide + 12f, room = w * 0.5f - 170f - 10f - left;
            int perRow = Mathf.FloorToInt((room + (BuffStep - BuffSize)) / BuffStep);
            if (perRow < 3) return new Rect(20f + i * BuffStep, Y0 + High + 34f, BuffSize, BuffSize);
            return new Rect(left + (i % perRow) * BuffStep, Y0 + 14f + (i / perRow) * (BuffSize + 22f), BuffSize, BuffSize);
        }

        // ------------------------------------------------------------ once a frame

        static RenderTexture Canvas(ref RenderTexture rt, float w, float h, string name)
        {
            if (rt != null && rt.IsCreated()) return rt;
            if (rt == null) rt = new RenderTexture(Mathf.RoundToInt(w * Scale), Mathf.RoundToInt(h * Scale), 0, RenderTextureFormat.ARGB32) { name = name, filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            rt.Create();
            lastGlow = -1f;                     // the still parts are painted again
            return rt;
        }

        static void PaintBar(RenderTexture rt, Track t, Vector2 size, Color top, Color bottom, Color trail, float segments, bool low)
        {
            mat.SetFloat("_Mode", 0f);
            mat.SetFloat("_Value", t.Shown);
            mat.SetFloat("_Trail", t.Trail);
            mat.SetColor("_Top", top);
            mat.SetColor("_Bottom", bottom);
            mat.SetColor("_TrailCol", trail);
            mat.SetFloat("_Segments", segments);
            mat.SetFloat("_Low", low ? 1f : 0f);
            mat.SetVector("_Px", new Vector4(size.x, size.y, 0f, 0f));
            Graphics.Blit(null, rt, mat);
        }

        /// <summary>The bars ease, the metal and the bars are painted, the face is looked at.</summary>
        public static void Tick(Player p)
        {
            if (p == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.1f);
            if (p != seen)
            {
                seen = p;
                level = -1;
            }
            Hp.Set(p.Hp, p.Stat("maxHP"));
            Mp.Set(p.Mp, p.Stat("maxMP"));
            if (level < 0)
            {
                level = p.Level;
                Snap();
            }
            else if (p.Level != level)
            {
                if (p.Level > level)
                {
                    glow = 1f;
                    pop = 1f;
                }
                level = p.Level;
            }
            Hp.Step(dt);
            Mp.Step(dt);
            glow = Mathf.MoveTowards(glow, 0f, dt / 1.6f);
            pop = Mathf.MoveTowards(pop, 0f, dt / 0.6f);
            var t = p.Target;
            if (t != foe)
            {
                foe = t;
                if (t != null)
                {
                    Foe.Set(t.Hp, t.MaxHp);
                    Foe.Snap();
                }
            }
            else if (t != null)
            {
                Foe.Set(t.Hp, t.MaxHp);
                Foe.Step(dt);
            }

            if (Hud.I == null || Hud.I.Hidden) return;
            if (mat == null)
            {
                var sh = G.Shader("JadeHud");
                if (sh == null) return;
                mat = new Material(sh) { name = "StatusFrame" };
            }
            var active = RenderTexture.active;
            mat.SetFloat("_T", Time.unscaledTime);
            Canvas(ref plateTex, Wide - 46f, 78f, "StatusPlate");
            Canvas(ref ringTex, PortraitD, PortraitD, "StatusRing");
            if (!Mathf.Approximately(lastGlow, glow))
            {
                mat.SetFloat("_Mode", 2f);
                mat.SetVector("_Px", new Vector4(Wide - 46f, 78f, 0f, 0f));
                mat.SetFloat("_Corner", 10f);
                Graphics.Blit(null, plateTex, mat);
                mat.SetFloat("_Mode", 1f);
                mat.SetFloat("_Inner", 0.39f);
                mat.SetFloat("_Glow", glow);
                Graphics.Blit(null, ringTex, mat);
                lastGlow = glow;
            }
            PaintBar(Canvas(ref hpTex, BarW, 18f, "StatusLife"), Hp, new Vector2(BarW, 18f), new Color(0.98f, 0.32f, 0.22f), new Color(0.42f, 0.04f, 0.03f), new Color(0.95f, 0.85f, 0.55f), 8f, Hp.Frac < 0.25f && Hp.Cur > 0f);
            PaintBar(Canvas(ref mpTex, BarW, 15f, "StatusSpirit"), Mp, new Vector2(BarW, 15f), new Color(0.35f, 0.62f, 1f), new Color(0.04f, 0.14f, 0.45f), new Color(0.8f, 0.9f, 1f), 8f, false);
            if (foe != null) PaintBar(Canvas(ref foeTex, 316f, 22f, "StatusFoe"), Foe, new Vector2(316f, 22f), new Color(0.98f, 0.32f, 0.22f), new Color(0.42f, 0.04f, 0.03f), new Color(0.95f, 0.85f, 0.55f), 10f, false);

            // the clock hands of what strengthens the character
            for (int i = 0; i < p.Buffs.Count; i++)
            {
                var b = p.Buffs[i];
                while (clocks.Count <= i) clocks.Add(null);
                var rt = clocks[i];
                if (rt == null || !rt.IsCreated())
                {
                    if (rt == null) clocks[i] = rt = new RenderTexture(Mathf.RoundToInt(BuffSize * Scale), Mathf.RoundToInt(BuffSize * Scale), 0, RenderTextureFormat.ARGB32) { name = "StatusClock" + i, filterMode = FilterMode.Bilinear };
                    rt.Create();
                }
                var d = Skills.Get(b.Id);
                mat.SetFloat("_Mode", 3f);
                mat.SetFloat("_Value", b.Span > 0f ? Mathf.Clamp01(b.Left / b.Span) : 1f);
                mat.SetColor("_Top", d != null ? Skills.Colour(d) : UiKit.Gold);
                mat.SetFloat("_Low", b.Span > 0f && b.Left < 3f ? 1f : 0f);
                Graphics.Blit(null, rt, mat);
            }
            RenderTexture.active = active;

            // the signs that have gone are forgotten (one that comes again leaps in again)
            gone.Clear();
            foreach (var kv in born)
            {
                bool still = false;
                for (int i = 0; i < p.Buffs.Count; i++) if (p.Buffs[i].Id == kv.Key) still = true;
                if (!still) gone.Add(kv.Key);
            }
            foreach (string id in gone) born.Remove(id);
            for (int i = 0; i < p.Buffs.Count; i++)
                if (!born.ContainsKey(p.Buffs[i].Id)) born[p.Buffs[i].Id] = Time.unscaledTime;

            if ((frame++ & 1) == 0 || face == null) Look(p);
        }

        /// <summary>The face: the character's own body, seen from before it by a camera of its own, in a light of its own.</summary>
        static void Look(Player p)
        {
            var wd = Wardrobe.Me;
            Transform head = wd != null ? wd.Bone("Head") : null;
            if (head == null) return;
            if (cam == null)
            {
                var go = new GameObject("StatusPortraitCamera");
                cam = go.AddComponent<Camera>();
                cam.enabled = false;                                   // rendered by hand, so its lights shine for it alone
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = new Color(0.1f, 0.16f, 0.17f, 1f);
                cam.cullingMask = 1 << Wardrobe.Layer;
                cam.nearClipPlane = 0.1f;
                cam.farClipPlane = 6f;
                cam.fieldOfView = 24f;
                cam.allowHDR = false;
                key = Lamp(go.transform, "StatusPortraitKey", new Vector3(20f, 25f, 0f), new Color(1f, 0.88f, 0.74f), 0.5f);
                rim = Lamp(go.transform, "StatusPortraitRim", new Vector3(15f, 205f, 0f), new Color(0.55f, 0.75f, 1f), 0.45f);
            }
            if (face == null) face = new RenderTexture(192, 192, 24) { name = "StatusFace", antiAliasing = 4 };
            Quaternion turn = Quaternion.Euler(0f, p.transform.eulerAngles.y, 0f);
            Vector3 at = head.position + Vector3.up * 0.07f;
            cam.transform.position = at + turn * new Vector3(0.3f, 0.09f, 1.12f);
            cam.transform.rotation = Quaternion.LookRotation(at - cam.transform.position);
            cam.targetTexture = face;
            key.enabled = rim.enabled = true;
            bool fog = RenderSettings.fog;
            RenderSettings.fog = false;
            cam.Render();
            RenderSettings.fog = fog;
            key.enabled = rim.enabled = false;
        }

        static Light Lamp(Transform parent, string name, Vector3 euler, Color c, float power)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localRotation = Quaternion.Euler(euler);
            var l = go.AddComponent<Light>();
            l.type = LightType.Directional;
            l.color = c;
            l.intensity = power;
            l.shadows = LightShadows.None;
            l.cullingMask = 1 << Wardrobe.Layer;
            l.enabled = false;
            return l;
        }

        // ------------------------------------------------------------ drawing

        static void Shadowed(Rect r, string s, GUIStyle st, Color c)
        {
            var old = GUI.color;
            GUI.color = new Color(0f, 0f, 0f, 0.9f);
            GUI.Label(new Rect(r.x + 1f, r.y + 1f, r.width, r.height), s, st);
            GUI.color = c;
            GUI.Label(r, s, st);
            GUI.color = old;
        }

        static void Pic(Rect r, Texture t, float radius = 0f)
        {
            if (t != null && Event.current.type == EventType.Repaint) GUI.DrawTexture(r, t, ScaleMode.StretchToFill, true, 0f, Color.white, 0f, radius);
        }

        /// <summary>The frame: plate, face, ring, name and level, life and spirit.</summary>
        public static void Draw(Hud h, Player p)
        {
            UiKit.Ready(h);
            if (!Painted)
            {
                // before the first painting (or without the shader): the plain bars
                h.Box(new Rect(14f, 14f, 300f, 92f), new Color(0.06f, 0.07f, 0.09f, 0.72f), 8f);
                Shadowed(new Rect(26f, 18f, 280f, 24f), p.Title + "   Lv " + p.Level, UiKit.Label, new Color(1f, 0.9f, 0.65f));
                h.Box(new Rect(24f, 44f, 280f * Hp.Frac, 22f), new Color(0.78f, 0.16f, 0.14f), 3f);
                h.Box(new Rect(24f, 70f, 280f * Mp.Frac, 20f), new Color(0.18f, 0.38f, 0.85f), 3f);
                return;
            }
            Pic(new Rect(X0 + 46f, Y0 + 12f, Wide - 46f, 78f), plateTex);
            float inset = PortraitD * 0.11f;
            var pr = PortraitRect;
            var inner = new Rect(pr.x + inset, pr.y + inset, PortraitD - inset * 2f, PortraitD - inset * 2f);
            if (face != null) Pic(inner, face, inner.width * 0.5f);
            else h.Box(inner, new Color(0.1f, 0.16f, 0.17f, 1f), inner.width * 0.5f);
            Pic(pr, ringTex);

            Shadowed(new Rect(X0 + BarX, Y0 + 14f, 150f, 20f), "<b>" + p.Title + "</b>", UiKit.Label, new Color(1f, 0.9f, 0.65f));
            var lr = new Rect(X0 + Wide - 92f, Y0 + 14f, 80f, 20f);
            if (pop > 0f)
            {
                // the level leaps on a new level and settles
                var m = GUI.matrix;
                float s = 1f + 0.6f * pop * pop;
                GUIUtility.ScaleAroundPivot(new Vector2(s, s), new Vector2(lr.xMax, lr.center.y) * (Screen.height / Hud.RefH));
                Shadowed(lr, "<b>Lv. " + p.Level + "</b>", UiKit.Right, Color.Lerp(new Color(1f, 0.96f, 0.85f), UiKit.GoldHi, pop));
                GUI.matrix = m;
            }
            else Shadowed(lr, "<b>Lv. " + p.Level + "</b>", UiKit.Right, new Color(1f, 0.96f, 0.85f));

            Pic(HpRect, hpTex);
            Pic(MpRect, mpTex);
            Shadowed(HpRect, p.Hp + " / " + p.Stat("maxHP"), UiKit.CentreSmall, new Color(1f, 0.97f, 0.9f));
            Shadowed(MpRect, p.Mp + " / " + p.Stat("maxMP"), UiKit.CentreSmall, new Color(1f, 0.97f, 0.9f));
        }

        /// <summary>The target's life in the same glossy bar, with its trail.</summary>
        public static void FoeBar(Hud h, Rect r, Monster t)
        {
            if (t == foe && foeTex != null && foeTex.IsCreated()) Pic(r, foeTex);
            else
            {
                h.Box(r, new Color(0f, 0f, 0f, 0.6f), 4f);
                h.Box(new Rect(r.x + 2f, r.y + 2f, (r.width - 4f) * Mathf.Clamp01(t.Hp / (float)Mathf.Max(1, t.MaxHp)), r.height - 4f), new Color(0.78f, 0.16f, 0.14f), 3f);
            }
            Shadowed(r, t.Hp + " / " + t.MaxHp, UiKit.CentreSmall, Color.white);
        }

        /// <summary>
        /// What strengthens the character, beside the frame: the skill's sign in
        /// its colour, the clock hand over it, the seconds left under it. A new
        /// one leaps in; one about to end pulses.
        /// </summary>
        public static void Buffs(Hud h, Player p)
        {
            var e = Event.current;
            for (int i = 0; i < p.Buffs.Count; i++)
            {
                var b = p.Buffs[i];
                var r = BuffRect(h.W, i);
                var d = Skills.Get(b.Id);
                if (e.type == EventType.Repaint)
                {
                    float age = born.TryGetValue(b.Id, out float t0) ? Time.unscaledTime - t0 : 1f;
                    float a = Mathf.Clamp01(age / 0.28f);
                    float s = 1f + 0.55f * (1f - a) * (1f - a);                // leaps in large, settles
                    var q = new Rect(r.center.x - r.width * s * 0.5f, r.center.y - r.height * s * 0.5f, r.width * s, r.height * s);
                    Color c = d != null ? Skills.Colour(d) : UiKit.Gold;
                    h.Box(new Rect(q.x - 2f, q.y - 2f, q.width + 4f, q.height + 4f), new Color(0f, 0f, 0f, 0.55f * a), 8f);
                    h.Box(q, new Color(0.035f, 0.04f, 0.055f, 0.95f * a), 6f);
                    h.Box(new Rect(q.x + 2f, q.y + 2f, q.width - 4f, q.height * 0.45f), new Color(c.r, c.g, c.b, 0.12f * a), 5f);
                    if (d != null) GUI.DrawTexture(new Rect(q.x + 4f, q.y + 4f, q.width - 8f, q.height - 8f), Icons.Skill(d.Id), ScaleMode.ScaleToFit, true, 0f, new Color(c.r, c.g, c.b, a), 0f, 0f);
                    if (i < clocks.Count && clocks[i] != null && clocks[i].IsCreated()) GUI.DrawTexture(q, clocks[i], ScaleMode.StretchToFill, true, 0f, new Color(1f, 1f, 1f, a), 0f, 6f);
                    GUI.DrawTexture(q, h.White, ScaleMode.StretchToFill, true, 0f, new Color(c.r, c.g, c.b, 0.85f * a), 1.4f, 6f);
                    if (age < 0.5f) GUI.DrawTexture(new Rect(q.x - 3f, q.y - 3f, q.width + 6f, q.height + 6f), h.White, ScaleMode.StretchToFill, true, 0f, new Color(1f, 1f, 1f, 0.7f * (1f - age / 0.5f)), 2f, 8f);
                    string left = b.Left >= 60f ? Mathf.CeilToInt(b.Left / 60f) + " m" : Mathf.CeilToInt(b.Left) + " s";
                    Shadowed(new Rect(r.x - 6f, r.yMax + 1f, r.width + 12f, 16f), left, UiKit.CentreSmall, b.Span > 0f && b.Left < 3f ? UiKit.Bad : Color.white);
                }
                if (r.Contains(e.mousePosition)) SkillTooltipController.AskText(b.Name + "   " + Mathf.CeilToInt(b.Left) + " s left" + (b.Absorb > 0 ? "   (ward " + b.Absorb + ")" : ""));
            }
        }
    }
}
