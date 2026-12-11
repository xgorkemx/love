using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The skill bar: ten slots along the foot of the screen (keys 1 to 9 and
    /// 0). A skill is dragged onto it from the Skill window, moved between
    /// slots, used with its key or a click, and taken off with a right-click.
    /// Each slot shows the skill's level, its cooldown running down, a blue
    /// wash when there is not the mana for it, and a flash as it is used.
    /// What the bar holds is Skills.Bar: the keys use exactly that.
    /// </summary>
    public static class SkillBarController
    {
        public const float Slot = 48f, Step = 54f;
        static string drag = "";            // the skill being carried by the pointer
        static int dragFrom = -1;           // the bar slot it was lifted from, or -1 (from the window)
        static Vector2 pressAt;
        static readonly Color SlotBg = new Color(0.02f, 0.025f, 0.035f, 0.85f);

        public static bool Dragging => drag != "";
        public static Rect SlotRect(float w, int i) => new Rect(w * 0.5f - 232f + i * Step, Hud.RefH - 92f, Slot, Slot);
        public static Rect BarArea(float w) => new Rect(w * 0.5f - 240f, Hud.RefH - 100f, Step * Skills.BarSize + 10f, Slot + 16f);
        public static bool Contains(Vector2 m, float w) => drag != "" || BarArea(w).Contains(m);

        /// <summary>Put a skill into a slot; where it lay before changes places with what was there.</summary>
        public static bool Put(int slot, string id)
        {
            var d = Skills.Get(id);
            if (d == null || slot < 0 || slot >= Skills.BarSize || Skills.RankOf(id) <= 0 || d.Kind == "passive") return false;
            int old = System.Array.IndexOf(Skills.Bar, id);
            string was = Skills.Bar[slot];
            Skills.Bar[slot] = id;
            if (old >= 0 && old != slot) Skills.Bar[old] = was;
            Sfx.Play("ui_click", 0.6f);
            return true;
        }

        /// <summary>Put a skill into the first empty slot; the reason when it cannot be.</summary>
        public static string PutFirstFree(string id)
        {
            var d = Skills.Get(id);
            if (d == null || Skills.RankOf(id) <= 0) return "Learn the skill first.";
            if (d.Kind == "passive") return d.Name + " is always at work: it needs no place on the bar.";
            if (System.Array.IndexOf(Skills.Bar, id) >= 0) return d.Name + " is already on the bar.";
            int slot = System.Array.IndexOf(Skills.Bar, null);
            if (slot < 0) return "The bar is full. Right-click a slot of the bar to empty it.";
            Put(slot, id);
            return "";
        }

        public static void Clear(int slot)
        {
            if (slot < 0 || slot >= Skills.BarSize) return;
            Skills.Bar[slot] = null;
            Sfx.Play("ui_click", 0.5f);
        }

        /// <summary>Lift a skill with the pointer (from the window when `from` is -1).</summary>
        public static void BeginDrag(string id, int from, Vector2 at)
        {
            drag = id;
            dragFrom = from;
            pressAt = at;
        }

        static GUIStyle key, big;

        static void Styles(Hud h)
        {
            if (key != null) return;
            key = new GUIStyle(h.Small2) { fontSize = 12, fontStyle = FontStyle.Bold };
            big = new GUIStyle(h.Head) { fontSize = 18 };
        }

        public static void DrawIcon(Rect r, SkillDef d, float alpha)
        {
            if (Event.current.type != EventType.Repaint) return;
            Color c = Skills.Colour(d);
            GUI.DrawTexture(new Rect(r.x + 4f, r.y + 4f, r.width - 8f, r.height - 8f), Icons.Skill(d.Id), ScaleMode.ScaleToFit, true, 0f,
                new Color(c.r, c.g, c.b, alpha * UIAnimationController.Alpha), 0f, 0f);
        }

        public static void Draw(Hud h, Player p)
        {
            Styles(h);
            var e = Event.current;
            bool paint = e.type == EventType.Repaint;
            Rect area = BarArea(h.W);
            if (paint)
            {
                h.Box(area, new Color(0.04f, 0.045f, 0.06f, 0.72f), 9f);
                GUI.DrawTexture(area, h.White, ScaleMode.StretchToFill, true, 0f, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.4f), 1f, 9f);
            }
            if (paint && !SkillWindowController.Open && !Online.Active)
            {
                // something can be bought: say so above the bar
                string can = Affordable(p);
                if (can != "")
                {
                    var r0 = new Rect(h.W * 0.5f - 190f, Hud.RefH - 130f, 380f, 24f);
                    h.Box(r0, new Color(0.04f, 0.045f, 0.06f, 0.72f), 8f);
                    h.Text(r0, KeyboardInputManager.Hint("skills") + ": " + can, UiKit.CentreSmall ?? h.Small2, new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, UIAnimationController.Pulse()));
                }
            }
            // the spell being readied
            if (paint && p.CastName != "" && p.CastSpan > 0f)
            {
                var cr = new Rect(h.W * 0.5f - 150f, Hud.RefH - 164f, 300f, 20f);
                h.Box(cr, new Color(0f, 0f, 0f, 0.65f), 6f);
                h.Box(new Rect(cr.x + 2f, cr.y + 2f, (cr.width - 4f) * Mathf.Clamp01(1f - p.CastLeft / p.CastSpan), cr.height - 4f), new Color(0.35f, 0.65f, 1f, 0.95f), 5f);
                h.Text(cr, p.CastName, UiKit.CentreSmall ?? h.Small2, Color.white);
            }
            for (int i = 0; i < Skills.BarSize; i++)
            {
                Rect r = SlotRect(h.W, i);
                string id = Skills.Bar[i];
                var d = Skills.Get(id);
                int rank = Skills.RankOf(id);
                if (d != null && rank <= 0) d = null;
                bool over = r.Contains(e.mousePosition);
                bool lifted = d != null && drag == id && dragFrom == i && (e.mousePosition - pressAt).magnitude > 6f;
                if (paint)
                {
                    h.Box(r, SlotBg, 6f);
                    if (d != null && !lifted)
                    {
                        Color pc = Skills.Colour(d);
                        float left = Skills.WaitLeft(id);
                        bool poor = p.Mp < Skills.Cost(d, rank, p.Level);
                        DrawIcon(r, d, left > 0f ? 0.45f : 1f);
                        if (poor && left <= 0f) h.Box(r, new Color(0.1f, 0.2f, 0.75f, 0.42f), 6f);
                        if (left > 0f)
                        {
                            float part = Mathf.Clamp01(left / Mathf.Max(0.1f, d.Cd));
                            h.Box(new Rect(r.x, r.y + r.height * (1f - part), r.width, r.height * part), new Color(0f, 0f, 0f, 0.62f), 4f);
                            h.Text(new Rect(r.x, r.y + 13f, r.width, 22f), left >= 9.5f ? Mathf.CeilToInt(left).ToString() : left.ToString("0.0"), big, Color.white);
                        }
                        else if (Time.time < Skills.GlobalReady)
                        {
                            float part = Mathf.Clamp01((Skills.GlobalReady - Time.time) / Skills.GlobalWait);
                            h.Box(new Rect(r.x, r.y + r.height * (1f - part), r.width, r.height * part), new Color(0f, 0f, 0f, 0.4f), 4f);
                        }
                        bool casting = p.CastName == d.Name && p.CastName != "";
                        float rim = casting ? UIAnimationController.Pulse(14f, 0.4f) : (over ? 1f : 0.7f);
                        GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(pc.r, pc.g, pc.b, rim), casting ? 2.5f : 1.5f, 6f);
                        // the flash of a skill just used: a bright rim that grows and fades
                        float since = Skills.SinceUsed(id);
                        if (since < 0.4f)
                        {
                            float t = since / 0.4f, grow = 10f * t;
                            GUI.DrawTexture(new Rect(r.x - grow, r.y - grow, r.width + grow * 2f, r.height + grow * 2f), h.White, ScaleMode.StretchToFill, true, 0f,
                                new Color(1f, 0.95f, 0.75f, 1f - t), 2.5f, 6f + grow);
                            h.Box(r, new Color(1f, 1f, 1f, 0.35f * (1f - t)), 6f);
                        }
                        h.Text(new Rect(r.x, r.yMax - 17f, r.width - 4f, 16f), rank.ToString(), UiKit.RightSmall ?? h.Right, new Color(1f, 0.92f, 0.6f));
                    }
                    else
                    {
                        GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(1f, 1f, 1f, drag != "" && over ? 0.7f : 0.14f), drag != "" && over ? 2f : 1f, 6f);
                    }
                    h.Text(new Rect(r.x + 4f, r.y + 1f, 20f, 16f), KeyboardInputManager.BarLabel(i), key, new Color(1f, 1f, 1f, 0.85f));
                }
                if (!over) continue;
                if (d != null && drag == "") SkillTooltipController.Ask(id, "Click or key " + KeyboardInputManager.BarLabel(i) + ": use.   Drag: move.   Right-click: take off the bar.");
                if (e.type == EventType.MouseDown)
                {
                    if (e.button == 1 && d != null) Clear(i);
                    else if (e.button == 0 && d != null) BeginDrag(id, i, e.mousePosition);
                    e.Use();
                }
                else if (e.type == EventType.MouseUp && e.button == 0 && drag != "")
                {
                    if (dragFrom == i && (e.mousePosition - pressAt).magnitude <= 6f) p.PressBar(i);       // a plain click uses it
                    else if (dragFrom != i) Put(i, drag);
                    e.Use();
                }
            }
        }

        /// <summary>What the points in hand could buy now, in a few words ("" when nothing).</summary>
        public static string Affordable(Player p)
        {
            int skills = 0;
            foreach (var d in Skills.All)
                if (Skills.CanLearn(d, p.Level) == "") skills++;
            if (skills > 0) return skills + (skills == 1 ? " skill" : " skills") + " can be learned or raised  (" + Skills.Sp + " SP)";
            foreach (var m in Skills.Masteries)
                if (Skills.CanRaise(m, p.Level) == "") return "a mastery can be raised  (" + Skills.Sp + " SP)";
            return "";
        }

        /// <summary>Drawn after every window: what the pointer carries. Letting go anywhere ends the carrying.</summary>
        public static void Last(Hud h)
        {
            var e = Event.current;
            if (drag != "" && e.type == EventType.Repaint && (e.mousePosition - pressAt).magnitude > 6f)
            {
                var d = Skills.Get(drag);
                if (d != null)
                    GUI.DrawTexture(new Rect(e.mousePosition.x - 22f, e.mousePosition.y - 22f, 44f, 44f), Icons.Skill(drag), ScaleMode.ScaleToFit, true, 0f, Skills.Colour(d), 0f, 0f);
            }
            if (e.rawType == EventType.MouseUp && e.button == 0)
            {
                drag = "";
                dragFrom = -1;
            }
        }

        // ------------------------------------------------------------ what strengthens the player

        public static void Buffs(Hud h, Player p)
        {
            var e = Event.current;
            for (int i = 0; i < p.Buffs.Count; i++)
            {
                var b = p.Buffs[i];
                var r = new Rect(20f + i * 42f, 138f, 36f, 36f);
                var d = Skills.Get(b.Id);
                if (e.type == EventType.Repaint)
                {
                    h.Box(r, SlotBg, 5f);
                    Color c = d != null ? Skills.Colour(d) : UiKit.Gold;
                    if (d != null) GUI.DrawTexture(new Rect(r.x + 3f, r.y + 3f, 30f, 30f), Icons.Skill(d.Id), ScaleMode.ScaleToFit, true, 0f, c, 0f, 0f);
                    float part = b.Span > 0f ? Mathf.Clamp01(b.Left / b.Span) : 0f;
                    h.Box(new Rect(r.x + 2f, r.yMax - 5f, (r.width - 4f) * part, 3f), c, 1f);
                    GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(c.r, c.g, c.b, 0.7f), 1.2f, 5f);
                    h.Text(new Rect(r.x - 4f, r.yMax + 1f, r.width + 8f, 16f), Mathf.CeilToInt(b.Left) + " s", h.Small2, Color.white);
                }
                if (r.Contains(e.mousePosition)) SkillTooltipController.AskText(b.Name + (b.Absorb > 0 ? "   (ward " + b.Absorb + ")" : ""));
            }
        }
    }
}
