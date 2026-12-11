using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The skill bar (keys 1 to 8), the skill window (K) with its three paths,
    /// the signs of what strengthens the player, and the skill tooltip. Drawn
    /// by the Hud on its 900-pixel-high canvas.
    /// </summary>
    public static class SkillUi
    {
        public static bool Open;
        static string drag = "";            // the skill being carried by the pointer
        static int dragFrom = -1;           // the bar slot it was lifted from, or -1 (from the window)
        static Vector2 pressAt;
        static string tipId = "", tipHint = "", tipBuff = "";
        static string note = "";
        static bool noteGood;

        const float Slot = 48f, Step = 54f;
        static readonly Color Panel = new Color(0.07f, 0.08f, 0.1f, 0.95f);
        static readonly Color Bar = new Color(0.16f, 0.13f, 0.08f, 0.96f);
        static readonly Color SlotBg = new Color(0.02f, 0.02f, 0.03f, 0.8f);
        static readonly Color Gold = new Color(1f, 0.85f, 0.35f);
        static readonly Color Dim = new Color(0.72f, 0.74f, 0.78f);

        public static Rect BarRect(float w, int i) => new Rect(w * 0.5f - 216f + i * Step, Hud.RefH - 92f, Slot, Slot);
        public static Rect WinRect(float w) => new Rect(Mathf.Max(20f, w * 0.5f - 470f), 96f, 800f, 644f);

        /// <summary>Whether a point of the canvas is over the bar or the window (or a skill is being carried).</summary>
        public static bool Contains(Vector2 m, float w)
        {
            if (drag != "") return true;
            if (Open && WinRect(w).Contains(m)) return true;
            return new Rect(w * 0.5f - 220f, Hud.RefH - 96f, Step * Skills.BarSize + 2f, Slot + 8f).Contains(m);
        }

        public static void Tick(Player p)
        {
            if (Input.GetKeyDown(KeyCode.K))
            {
                Open = !Open;
                note = "";
                Sfx.Play("ui_click", 0.5f);
            }
        }

        static GUIStyle centre, centreSmall;
        static GUIStyle Centre(Hud h) => centre ?? (centre = new GUIStyle(h.Label) { alignment = TextAnchor.MiddleCenter, fontSize = 16 });
        static GUIStyle CentreSmall(Hud h) => centreSmall ?? (centreSmall = new GUIStyle(h.Label) { alignment = TextAnchor.MiddleCenter, fontSize = 13 });

        static void Say(string msg, bool good)
        {
            note = msg;
            noteGood = good;
            Sfx.Play("ui_click", good ? 0.7f : 0.5f);
        }

        // ------------------------------------------------------------ drawing

        public static void Draw(Hud h, Player p)
        {
            tipId = "";
            tipBuff = "";
            Buffs(h, p);
            BarSlots(h, p);
            if (Open) Window(h, p);
        }

        /// <summary>Drawn after every window: what the pointer carries, and the tooltip.</summary>
        public static void Last(Hud h, Player p)
        {
            var e = Event.current;
            if (drag != "" && e.type == EventType.Repaint && (e.mousePosition - pressAt).magnitude > 6f)
            {
                var d = Skills.Get(drag);
                if (d != null)
                    GUI.DrawTexture(new Rect(e.mousePosition.x - 22f, e.mousePosition.y - 22f, 44f, 44f), Icons.Skill(drag), ScaleMode.ScaleToFit, true, 0f, Skills.PathColour(d.Path), 0f, 0f);
            }
            if (e.rawType == EventType.MouseUp && e.button == 0)
            {
                drag = "";
                dragFrom = -1;
            }
            if (e.type != EventType.Repaint || drag != "") return;
            if (tipId != "") Tooltip(h, p);
            else if (tipBuff != "")
                h.TipBox(new List<KeyValuePair<string, Color>> { new KeyValuePair<string, Color>(tipBuff, Color.white) }, Gold);
        }

        static void Icon(Hud h, Rect r, SkillDef d, float alpha)
        {
            Color c = Skills.PathColour(d.Path);
            GUI.DrawTexture(new Rect(r.x + 4f, r.y + 4f, r.width - 8f, r.height - 8f), Icons.Skill(d.Id), ScaleMode.ScaleToFit, true, 0f, new Color(c.r, c.g, c.b, alpha), 0f, 0f);
        }

        // ------------------------------------------------------------ the bar

        static void Put(int slot, string id)
        {
            int old = System.Array.IndexOf(Skills.Bar, id);
            string was = Skills.Bar[slot];
            Skills.Bar[slot] = id;
            if (old >= 0 && old != slot) Skills.Bar[old] = was;     // it changes places with what lay there
            Sfx.Play("ui_click", 0.6f);
        }

        static void BarSlots(Hud h, Player p)
        {
            var e = Event.current;
            bool paint = e.type == EventType.Repaint;
            if (paint) h.Box(new Rect(h.W * 0.5f - 222f, Hud.RefH - 98f, Step * Skills.BarSize + 6f, Slot + 12f), new Color(0.05f, 0.06f, 0.08f, 0.6f), 8f);
            int free = Skills.Free(p.Level);
            if (paint && free > 0 && !Open && !Online.Active)
            {
                // points wait to be spent: say so above the bar
                float glow = 0.75f + 0.25f * Mathf.Sin(Time.unscaledTime * 4f);
                var r0 = new Rect(h.W * 0.5f - 150f, Hud.RefH - 126f, 300f, 24f);
                h.Box(r0, new Color(0.05f, 0.06f, 0.08f, 0.7f), 8f);
                h.Text(r0, "K: " + free + (free == 1 ? " skill point" : " skill points") + " to spend", CentreSmall(h), new Color(Gold.r, Gold.g, Gold.b, glow));
            }
            for (int i = 0; i < Skills.BarSize; i++)
            {
                Rect r = BarRect(h.W, i);
                string id = Skills.Bar[i];
                var d = Skills.Get(id);
                int rank = Skills.RankOf(id);
                if (d != null && rank <= 0) d = null;
                bool over = r.Contains(e.mousePosition);
                if (paint)
                {
                    h.Box(r, SlotBg, 6f);
                    if (d != null && !(drag == id && dragFrom == i && (e.mousePosition - pressAt).magnitude > 6f))
                    {
                        Color pc = Skills.PathColour(d.Path);
                        float left = Skills.WaitLeft(id);
                        bool poor = p.Mp < Skills.Cost(d, rank, p.Level);
                        Icon(h, r, d, left > 0f ? 0.45f : 1f);
                        if (poor && left <= 0f) h.Box(r, new Color(0.1f, 0.2f, 0.75f, 0.42f), 6f);
                        if (left > 0f)
                        {
                            float part = Mathf.Clamp01(left / Mathf.Max(0.1f, d.Cd));
                            h.Box(new Rect(r.x, r.y + r.height * (1f - part), r.width, r.height * part), new Color(0f, 0f, 0f, 0.62f), 4f);
                            h.Text(new Rect(r.x, r.y + 13f, r.width, 22f), left >= 9.5f ? Mathf.CeilToInt(left).ToString() : left.ToString("0.0"), h.Head, Color.white);
                        }
                        else if (Time.time < Skills.GlobalReady)
                        {
                            float part = Mathf.Clamp01((Skills.GlobalReady - Time.time) / Skills.GlobalWait);
                            h.Box(new Rect(r.x, r.y + r.height * (1f - part), r.width, r.height * part), new Color(0f, 0f, 0f, 0.4f), 4f);
                        }
                        GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(pc.r, pc.g, pc.b, over ? 1f : 0.7f), 1.5f, 6f);
                    }
                    else
                    {
                        GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(1f, 1f, 1f, drag != "" && over ? 0.6f : 0.14f), 1f, 6f);
                    }
                    h.Text(new Rect(r.x + 4f, r.y + 1f, 20f, 18f), (i + 1).ToString(), h.Small2, new Color(1f, 1f, 1f, 0.8f));
                }
                if (!over) continue;
                if (d != null) Tip(id, "Click or key " + (i + 1) + ": use.   Right-click: take off the bar.");
                if (e.type == EventType.MouseDown)
                {
                    if (e.button == 1 && d != null)
                    {
                        Skills.Bar[i] = null;
                        Sfx.Play("ui_click", 0.5f);
                    }
                    else if (e.button == 0 && d != null)
                    {
                        drag = id;
                        dragFrom = i;
                        pressAt = e.mousePosition;
                    }
                    e.Use();
                }
                else if (e.type == EventType.MouseUp && e.button == 0 && drag != "")
                {
                    if (dragFrom == i && (e.mousePosition - pressAt).magnitude <= 6f) p.TryCast(drag);     // a plain click
                    else if (dragFrom != i) Put(i, drag);
                    e.Use();
                }
            }
        }

        // ------------------------------------------------------------ what strengthens the player

        static void Buffs(Hud h, Player p)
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
                    Color c = d != null ? Skills.PathColour(d.Path) : Gold;
                    if (d != null) GUI.DrawTexture(new Rect(r.x + 3f, r.y + 3f, 30f, 30f), Icons.Skill(d.Id), ScaleMode.ScaleToFit, true, 0f, c, 0f, 0f);
                    float part = b.Span > 0f ? Mathf.Clamp01(b.Left / b.Span) : 0f;
                    h.Box(new Rect(r.x + 2f, r.yMax - 5f, (r.width - 4f) * part, 3f), c, 1f);
                    GUI.DrawTexture(r, h.White, ScaleMode.StretchToFill, true, 0f, new Color(c.r, c.g, c.b, 0.7f), 1.2f, 5f);
                    h.Text(new Rect(r.x - 4f, r.yMax + 1f, r.width + 8f, 16f), Mathf.CeilToInt(b.Left) + " s", h.Small2, Color.white);
                }
                if (r.Contains(e.mousePosition)) tipBuff = b.Name + (b.Absorb > 0 ? "   (ward " + b.Absorb + ")" : "");
            }
        }

        // ------------------------------------------------------------ the window

        static void Window(Hud h, Player p)
        {
            var e = Event.current;
            Rect win = WinRect(h.W);
            h.Box(win, Panel, 10f);
            h.Box(new Rect(win.x, win.y, win.width, 36f), Bar, 10f);
            h.Text(new Rect(win.x, win.y + 4f, win.width, 28f), "Skills", h.Head, new Color(1f, 0.86f, 0.5f));
            if (GUI.Button(new Rect(win.xMax - 34f, win.y + 5f, 28f, 26f), "×", h.Button))
            {
                Sfx.Play("ui_click", 0.6f);
                Open = false;
                return;
            }
            int free = Skills.Free(p.Level);
            h.Text(new Rect(win.x + 16f, win.y + 42f, 400f, 24f), "Points to spend: <b>" + free + "</b>    (level " + p.Level + ", " + Skills.Spent + " spent)", h.Label,
                free > 0 ? Gold : Dim);
            h.Text(new Rect(win.xMax - 420f, win.y + 42f, 404f, 24f), "One point at level 1, two for every level after.", h.Right, Dim);

            for (int pi = 0; pi < Skills.Paths.Length; pi++)
            {
                string path = Skills.Paths[pi];
                Color pc = Skills.PathColour(path);
                float cx = win.x + 13f + pi * 261f;
                var headRect = new Rect(cx, win.y + 72f, 252f, 52f);
                if (e.type == EventType.Repaint)
                {
                    h.Box(headRect, new Color(pc.r * 0.22f, pc.g * 0.22f, pc.b * 0.22f, 0.95f), 7f);
                    h.Text(new Rect(cx, headRect.y + 3f, 252f, 24f), "<b>" + Skills.PathName(path) + "</b>", Centre(h), pc);
                    h.Text(new Rect(cx, headRect.y + 27f, 252f, 20f), Skills.PathPoints(path) + " points  ·  " + Skills.PathGift(path), CentreSmall(h), Dim);
                }
                int row = 0;
                foreach (var d in Skills.All)
                {
                    if (d.Path != path) continue;
                    Row(h, p, d, new Rect(cx, win.y + 130f + row * 74f, 252f, 68f), pc);
                    row++;
                }
            }

            float fy = win.yMax - 62f;
            h.Text(new Rect(win.x + 16f, fy, 520f, 20f), "Drag a learned skill onto the bar, or right-click it. Keys 1 to 8 use the bar.", h.Small2, Dim);
            if (note != "") h.Text(new Rect(win.x + 16f, fy + 24f, 520f, 22f), note, h.Label, noteGood ? new Color(0.6f, 1f, 0.6f) : new Color(1f, 0.5f, 0.45f));
            GUI.enabled = Skills.Spent > 0;
            if (GUI.Button(new Rect(win.xMax - 236f, fy + 6f, 220f, 38f), "Unlearn all  (" + Economy.Fmt(Skills.ResetPrice(p.Level)) + " gold)", h.Button))
            {
                string why = Skills.Reset(p);
                Say(why == "" ? "All points are yours to spend again." : why, why == "");
                if (why == "") Sfx.Play("coin", 0.5f);
            }
            GUI.enabled = true;
        }

        static void Row(Hud h, Player p, SkillDef d, Rect r, Color pc)
        {
            var e = Event.current;
            int rank = Skills.RankOf(d.Id);
            string why = Skills.CanLearn(d, p.Level);
            bool over = r.Contains(e.mousePosition);
            var icon = new Rect(r.x + 8f, r.y + 10f, Slot, Slot);
            if (e.type == EventType.Repaint)
            {
                h.Box(r, new Color(1f, 1f, 1f, over ? 0.09f : 0.04f), 6f);
                h.Box(icon, SlotBg, 6f);
                Icon(h, icon, d, rank > 0 ? 1f : 0.32f);
                GUI.DrawTexture(icon, h.White, ScaleMode.StretchToFill, true, 0f, new Color(pc.r, pc.g, pc.b, rank > 0 ? 0.8f : 0.25f), 1.5f, 6f);
                h.Text(new Rect(r.x + 64f, r.y + 7f, 150f, 22f), d.Name, h.Label, rank > 0 ? Color.white : Dim);
                for (int i = 0; i < Skills.MaxRank; i++)
                    h.Box(new Rect(r.x + 64f + i * 15f, r.y + 36f, 12f, 12f), i < rank ? pc : new Color(1f, 1f, 1f, 0.14f), 2f);
                string need = rank >= Skills.MaxRank ? "highest" : "Lv " + (d.Req + rank);
                h.Text(new Rect(r.x + 144f, r.y + 31f, 70f, 22f), need, h.Small2,
                    rank >= Skills.MaxRank ? Gold : (p.Level < d.Req + rank ? new Color(1f, 0.5f, 0.45f) : Dim));
            }
            GUI.enabled = why == "";
            if (GUI.Button(new Rect(r.xMax - 40f, r.y + 17f, 34f, 34f), "+", h.Button))
            {
                bool first = rank == 0;
                if (Skills.Learn(d, p))
                {
                    Say(first ? d.Name + " learned." : d.Name + " is now rank " + Skills.RankOf(d.Id) + ".", true);
                    if (first && System.Array.IndexOf(Skills.Bar, d.Id) < 0) note += "  The bar is full: drag it onto a slot.";
                }
            }
            GUI.enabled = true;
            if (!over) return;
            Tip(d.Id, rank <= 0 ? why : (System.Array.IndexOf(Skills.Bar, d.Id) >= 0 ? "On the bar. Drag it to another slot to move it." : "Right-click or drag: put it on the bar."));
            if (rank <= 0) return;
            if (e.type == EventType.MouseDown && e.button == 0)
            {
                drag = d.Id;
                dragFrom = -1;
                pressAt = e.mousePosition;
                e.Use();
            }
            else if (e.type == EventType.MouseDown && e.button == 1)
            {
                if (System.Array.IndexOf(Skills.Bar, d.Id) >= 0) Say(d.Name + " is already on the bar.", false);
                else
                {
                    int slot = System.Array.IndexOf(Skills.Bar, null);
                    if (slot < 0) Say("The bar is full. Right-click a slot of the bar to empty it.", false);
                    else Put(slot, d.Id);
                }
                e.Use();
            }
        }

        // ------------------------------------------------------------ the tooltip

        static void Tip(string id, string hint)
        {
            tipId = id;
            tipHint = hint;
        }

        static void Wrap(List<KeyValuePair<string, Color>> lines, string text, Color c, int width = 60)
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

        static void Tooltip(Hud h, Player p)
        {
            var d = Skills.Get(tipId);
            if (d == null) return;
            int rank = Skills.RankOf(d.Id);
            Color pc = Skills.PathColour(d.Path);
            var lines = new List<KeyValuePair<string, Color>>();
            lines.Add(new KeyValuePair<string, Color>("<b>" + d.Name + "</b>   rank " + rank + " / " + Skills.MaxRank, pc));
            lines.Add(new KeyValuePair<string, Color>(Skills.PathName(d.Path), Dim));
            if (rank > 0) Wrap(lines, d.Text(rank), Color.white);
            if (rank < Skills.MaxRank)
            {
                lines.Add(new KeyValuePair<string, Color>(rank > 0 ? "Next rank (level " + (d.Req + rank) + "):" : "At rank 1 (level " + d.Req + "):", Gold));
                Wrap(lines, d.Text(rank + 1), new Color(0.85f, 0.95f, 0.8f));
            }
            int shown = Mathf.Max(1, rank);
            string facts = "Mana " + Skills.Cost(d, shown, p.Level) + "     Wait " + d.Cd.ToString("0.#") + " s";
            if (d.NeedsTarget) facts += "     Reach " + d.Range.ToString("0.#") + " m";
            if (d.Radius > 0f) facts += "     Around " + d.Radius.ToString("0.#") + " m";
            lines.Add(new KeyValuePair<string, Color>(facts, new Color(0.6f, 0.8f, 1f)));
            if (tipHint != "") Wrap(lines, tipHint, new Color(0.65f, 0.8f, 1f));
            h.TipBox(lines, pc);
        }
    }
}
