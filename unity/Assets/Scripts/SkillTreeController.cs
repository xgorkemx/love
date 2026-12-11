using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// A mastery's skills drawn as a tree: each skill at its row and column,
    /// joined to the skills that must be known first. A skill that cannot be
    /// learned yet is dark; one that can be learned or raised now has an
    /// orange rim that breathes; one that is known shows its level.
    /// </summary>
    public static class SkillTreeController
    {
        public const float Node = 56f;
        /// <summary>What the last drawing showed (read by the test walk).</summary>
        public static string LastDrawn = "";
        public static int LastNodes, LastLinks, LastDark, LastReady, LastKnown;

        public static void Size(string mastery, out int rows, out int cols)
        {
            rows = cols = 1;
            foreach (var d in Skills.Of(mastery))
            {
                rows = Mathf.Max(rows, d.Row + 1);
                cols = Mathf.Max(cols, d.Col + 1);
            }
        }

        public static Rect NodeRect(SkillDef d, Rect area, int rows, int cols)
        {
            float cw = area.width / cols, rh = area.height / rows;
            float cx = area.x + cw * (d.Col + 0.5f), top = area.y + rh * d.Row + Mathf.Max(6f, (rh - Node - 22f) * 0.5f);
            return new Rect(cx - Node * 0.5f, top, Node, Node);
        }

        /// <summary>How many joins the tree of a mastery has.</summary>
        public static int Links(string mastery)
        {
            int n = 0;
            foreach (var d in Skills.Of(mastery)) n += d.Pre.Length;
            return n;
        }

        static void Join(Rect from, Rect to, Color c, float wide, float gap)
        {
            if (Mathf.Abs(to.y - from.y) < 4f)
            {
                // the same row: straight across
                float ya = from.center.y, xa = Mathf.Min(from.xMax, to.xMax) + 2f, xb = Mathf.Max(from.x, to.x) - 2f;
                UiKit.Box(new Rect(xa, ya - wide * 0.5f, Mathf.Max(0f, xb - xa), wide), c);
                return;
            }
            // down from the first (below its name), across, and down to the second
            float x0 = from.center.x, y0 = from.yMax + gap, x1 = to.center.x, y1 = to.y - 2f;
            float mid = Mathf.Max(y0, y1 - 8f);
            UiKit.Box(new Rect(x0 - wide * 0.5f, y0, wide, Mathf.Max(0f, mid - y0)), c);
            UiKit.Box(new Rect(Mathf.Min(x0, x1) - wide * 0.5f, mid - wide * 0.5f, Mathf.Abs(x1 - x0) + wide, wide), c);
            UiKit.Box(new Rect(x1 - wide * 0.5f, mid, wide, Mathf.Max(0f, y1 - mid)), c);
        }

        static Texture2D glow;

        /// <summary>
        /// A skill's picture as a tile: a light of the skill's colour behind
        /// the sign, a dark rim, the sign itself bright.
        /// </summary>
        public static void Tile(Rect r, SkillDef d, float alpha, float radius = 7f)
        {
            if (Event.current.type != EventType.Repaint) return;
            if (glow == null)
            {
                const int n = 64;
                glow = new Texture2D(n, n, TextureFormat.RGBA32, false) { name = "ui_tile_glow", wrapMode = TextureWrapMode.Clamp };
                var px = new Color32[n * n];
                for (int y = 0; y < n; y++)
                    for (int x = 0; x < n; x++)
                    {
                        // the light sits a little below the middle and dies towards the corners
                        float u = (x + 0.5f) / n - 0.5f, v = (y + 0.5f) / n - 0.42f;
                        float a = Mathf.Pow(Mathf.Clamp01(1f - Mathf.Sqrt(u * u + v * v) * 1.75f), 1.5f);
                        px[y * n + x] = new Color32(255, 255, 255, (byte)(255f * a));
                    }
                glow.SetPixels32(px);
                glow.Apply(false);
            }
            Color c = Skills.Colour(d);
            float al = alpha * UIAnimationController.Alpha;
            UiKit.Box(r, new Color(c.r * 0.1f + 0.015f, c.g * 0.1f + 0.015f, c.b * 0.1f + 0.02f, 0.97f), radius);
            GUI.DrawTexture(new Rect(r.x + 1f, r.y + 1f, r.width - 2f, r.height - 2f), glow, ScaleMode.StretchToFill, true, 0f, new Color(c.r, c.g, c.b, 0.62f * al), 0f, radius);
            var pic = new Rect(r.x + 5f, r.y + 5f, r.width - 10f, r.height - 10f);
            var tex = Icons.Skill(d.Id);
            GUI.DrawTexture(new Rect(pic.x + 1.5f, pic.y + 1.5f, pic.width, pic.height), tex, ScaleMode.ScaleToFit, true, 0f, new Color(0f, 0f, 0f, 0.55f * al), 0f, 0f);
            Color sign = Color.Lerp(c, Color.white, 0.62f);
            GUI.DrawTexture(pic, tex, ScaleMode.ScaleToFit, true, 0f, new Color(sign.r, sign.g, sign.b, al), 0f, 0f);
            // a sheen across the top, as on lacquer
            UiKit.Box(new Rect(r.x + 3f, r.y + 2f, r.width - 6f, r.height * 0.36f), new Color(1f, 1f, 1f, 0.05f * alpha), radius - 2f);
        }

        /// <summary>The lines of a mastery: its skills by column of the tree, each line in the order it is learned.</summary>
        public static List<List<SkillDef>> Lines(string mastery)
        {
            var lines = new List<List<SkillDef>>();
            Size(mastery, out int rows, out int cols);
            for (int c = 0; c < cols; c++)
            {
                var line = Skills.Of(mastery).FindAll(d => d.Col == c);
                line.Sort((a, b) => a.Row != b.Row ? a.Row.CompareTo(b.Row) : a.Req.CompareTo(b.Req));
                if (line.Count > 0) lines.Add(line);
            }
            return lines;
        }

        static readonly string[] Roman = { "I", "II", "III", "IV", "V" };

        /// <summary>
        /// A mastery's skills in lines: each line a row of tiles from the first
        /// skill learned to the last, the level in the corner of each, and
        /// under each a button: ADD (a level can be bought now), MAX (it is at
        /// its highest), or the mastery level it waits for. The id of the
        /// skill pressed this event, or "".
        /// </summary>
        public static string Rows(Hud h, Player p, MasteryDef m, Rect area, string selected)
        {
            var e = Event.current;
            var lines = Lines(m.Id);
            string hit = "";
            if (lines.Count == 0) return hit;
            int most = 1;
            foreach (var l in lines) most = Mathf.Max(most, l.Count);
            float rh = Mathf.Min(168f, (area.height - (lines.Count - 1) * 8f) / lines.Count);
            float lead = 70f, cw = Mathf.Min(128f, (area.width - lead - 8f) / Mathf.Max(5, most));
            bool paint = e.type == EventType.Repaint;
            if (paint)
            {
                LastDrawn = m.Id;
                LastNodes = Skills.Of(m.Id).Count;
                LastLinks = Links(m.Id);
                LastDark = LastReady = LastKnown = 0;
            }
            for (int li = 0; li < lines.Count; li++)
            {
                var line = lines[li];
                var row = new Rect(area.x, area.y + li * (rh + 8f), area.width, rh);
                float top = row.y + Mathf.Max(8f, (rh - Node - 62f) * 0.5f);
                if (paint)
                {
                    UiKit.Box(row, new Color(1f, 1f, 1f, 0.025f), 8f);
                    UiKit.Frame(row, new Color(m.Colour.r, m.Colour.g, m.Colour.b, 0.14f), 1f, 8f);
                    // the line's own tile: the sign of its first skill, and its number
                    var tag = new Rect(row.x + 10f, top + 4f, 48f, 48f);
                    UiKit.Box(tag, new Color(0.02f, 0.025f, 0.03f, 0.95f), 6f);
                    UiKit.Frame(tag, new Color(m.Colour.r, m.Colour.g, m.Colour.b, 0.55f), 1.2f, 6f);
                    UiKit.Pic(new Rect(tag.x + 9f, tag.y + 7f, 30f, 30f), Icons.Skill(line[0].Id), new Color(m.Colour.r, m.Colour.g, m.Colour.b, 0.5f));
                    UiKit.Box(new Rect(tag.x + 8f, tag.yMax - 6f, tag.width - 16f, 2f), m.Colour, 1f);
                    UiKit.Text(new Rect(tag.x, tag.yMax + 2f, tag.width, 16f), li < Roman.Length ? Roman[li] : (li + 1).ToString(), UiKit.CentreSmall, UiKit.Dim);
                }
                for (int i = 0; i < line.Count; i++)
                {
                    var d = line[i];
                    float cx = row.x + lead + cw * (i + 0.5f);
                    var r = new Rect(cx - Node * 0.5f, top, Node, Node);
                    int rank = Skills.RankOf(d.Id), max = Skills.TopRank(d);
                    string why = Skills.CanLearn(d, p.Level);
                    bool can = why == "";
                    int state = rank > 0 ? 2 : (can ? 1 : 0);
                    Color c = Skills.Colour(d);
                    bool over = UiKit.Over(r);
                    float hov = UIAnimationController.Hover("row." + d.Id, over);
                    var btn = new Rect(r.x, r.yMax + 5f, r.width, 19f);
                    if (paint)
                    {
                        if (state == 0) LastDark++;
                        else if (state == 1) LastReady++;
                        else LastKnown++;
                        // what must be known first, when it stands just before in the line
                        if (i > 0 && System.Array.IndexOf(d.Pre, line[i - 1].Id) >= 0)
                        {
                            bool lit = Skills.RankOf(line[i - 1].Id) > 0;
                            float x0 = cx - cw + Node * 0.5f + 5f, x1 = r.x - 5f;
                            UiKit.Box(new Rect(x0, r.center.y - 1f, Mathf.Max(0f, x1 - x0), 2f), lit ? new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.8f) : new Color(1f, 1f, 1f, 0.14f), 1f);
                        }
                        float grow = 2.5f * hov;
                        var rr = new Rect(r.x - grow, r.y - grow, r.width + grow * 2f, r.height + grow * 2f);
                        float radius = d.Kind == "passive" ? 14f : 7f;
                        if (selected == d.Id) UiKit.Box(new Rect(rr.x - 5f, rr.y - 5f, rr.width + 10f, rr.height + 10f), new Color(UiKit.Blue.r, UiKit.Blue.g, UiKit.Blue.b, 0.3f), radius + 4f);
                        Tile(rr, d, state == 0 ? 0.3f : (state == 1 ? 0.8f : 1f), radius);
                        if (state == 0) UiKit.Box(rr, new Color(0f, 0f, 0f, 0.45f), radius);
                        Color rim = state == 2 ? Color.Lerp(c, UiKit.Gold, 0.35f) : state == 1 ? new Color(UiKit.Orange.r, UiKit.Orange.g, UiKit.Orange.b, UIAnimationController.Pulse()) : new Color(1f, 1f, 1f, 0.18f);
                        UiKit.Frame(rr, selected == d.Id ? Color.Lerp(rim, Color.white, 0.5f) : rim, state == 0 ? 1f : 1.8f, radius);
                        if (rank > 0)
                        {
                            // the level in the corner
                            var badge = new Rect(rr.xMax - 20f, rr.yMax - 16f, 22f, 18f);
                            UiKit.Box(badge, new Color(0.02f, 0.02f, 0.03f, 0.95f), 4f);
                            UiKit.Frame(badge, new Color(1f, 1f, 1f, 0.3f), 1f, 4f);
                            UiKit.Text(badge, rank.ToString(), UiKit.CentreSmall, rank >= max ? UiKit.GoldHi : Color.white);
                        }
                        UiKit.Text(new Rect(cx - cw * 0.5f - 6f, btn.yMax + 3f, cw + 12f, 18f), d.Name, UiKit.CentreSmall,
                            state == 2 ? Color.white : state == 1 ? UiKit.GoldHi : new Color(0.55f, 0.57f, 0.6f));
                    }
                    // the button under the tile
                    if (rank >= max)
                    {
                        if (paint)
                        {
                            UiKit.Box(btn, new Color(0.16f, 0.12f, 0.04f, 0.95f), 4f);
                            UiKit.Frame(btn, UiKit.Gold, 1.2f, 4f);
                            UiKit.Text(btn, "MAX", UiKit.CentreSmall, UiKit.GoldHi);
                        }
                    }
                    else if (can)
                    {
                        if (UiKit.Button(btn, "ADD", "row.add." + d.Id, true, UiKit.Blue, UiKit.CentreSmall))
                        {
                            SkillWindowController.Selected = d.Id;
                            SkillWindowController.PressUpgrade(p);
                            hit = d.Id;
                        }
                        if (UiKit.Over(btn)) SkillTooltipController.AskText((rank == 0 ? "Learn " : "Level " + (rank + 1) + " of ") + d.Name + ": " + Skills.SpCost(d, rank + 1) + " skill points.");
                    }
                    else
                    {
                        if (paint)
                        {
                            UiKit.Box(btn, new Color(0.05f, 0.055f, 0.065f, 0.9f), 4f);
                            UiKit.Frame(btn, new Color(1f, 1f, 1f, 0.12f), 1f, 4f);
                            int need = Skills.ReqMastery(d, rank + 1);
                            bool level = Skills.MasteryLevel(m.Id) < need;
                            UiKit.Text(btn, level ? "Lv " + need : "ADD", UiKit.CentreSmall, level ? new Color(0.62f, 0.5f, 0.42f) : new Color(0.45f, 0.47f, 0.5f));
                        }
                        if (UiKit.Over(btn)) SkillTooltipController.AskText(why);
                    }
                    if (!over) continue;
                    if (!SkillBarController.Dragging)
                        SkillTooltipController.Ask(d.Id, rank <= 0 ? "Click: see it. ADD: learn it." :
                            d.Kind == "passive" ? "Always at work once learned." : (System.Array.IndexOf(Skills.Bar, d.Id) >= 0 ? "On the bar. Drag it to another slot to move it." : "Drag it onto the bar, or right-click."));
                    if (e.type == EventType.MouseDown && e.button == 0)
                    {
                        hit = d.Id;
                        if (rank > 0 && d.Kind != "passive") SkillBarController.BeginDrag(d.Id, -1, e.mousePosition);
                        Sfx.Play("ui_click", 0.4f);
                        e.Use();
                    }
                    else if (e.type == EventType.MouseDown && e.button == 1)
                    {
                        hit = d.Id;
                        string no = SkillBarController.PutFirstFree(d.Id);
                        SkillWindowController.Say(no == "" ? d.Name + " is on the bar." : no, no == "");
                        e.Use();
                    }
                }
            }
            return hit;
        }

        /// <summary>Draw the tree. The id of the skill pressed this event, or "".</summary>
        public static string Draw(Hud h, Player p, MasteryDef m, Rect area, string selected, bool small = false)
        {
            var e = Event.current;
            var list = Skills.Of(m.Id);
            Size(m.Id, out int rows, out int cols);
            string hit = "";
            float node = small ? 34f : Node;
            System.Func<SkillDef, Rect> where = d =>
            {
                if (!small) return NodeRect(d, area, rows, cols);
                float cw = area.width / cols, rh = area.height / rows;
                return new Rect(area.x + cw * (d.Col + 0.5f) - node * 0.5f, area.y + rh * d.Row + (rh - node) * 0.5f, node, node);
            };
            if (e.type == EventType.Repaint)
            {
                int links = 0;
                foreach (var d in list)
                    foreach (string pre in d.Pre)
                    {
                        var from = Skills.Get(pre);
                        if (from == null || from.Path != m.Id) continue;
                        bool lit = Skills.RankOf(pre) > 0;
                        Join(where(from), where(d), lit ? new Color(UiKit.Gold.r, UiKit.Gold.g, UiKit.Gold.b, 0.85f) : new Color(1f, 1f, 1f, 0.16f), lit ? 2f : 1.5f, small ? 1f : 22f);
                        links++;
                    }
                if (!small)
                {
                    LastDrawn = m.Id;
                    LastNodes = list.Count;
                    LastLinks = links;
                    LastDark = LastReady = LastKnown = 0;
                }
            }
            foreach (var d in list)
            {
                Rect r = where(d);
                int rank = Skills.RankOf(d.Id), top = Skills.TopRank(d);
                bool can = Skills.CanLearn(d, p.Level) == "";
                int state = rank > 0 ? 2 : (can ? 1 : 0);
                Color c = Skills.Colour(d);
                bool over = UiKit.Over(r);
                float hov = UIAnimationController.Hover("node." + d.Id + (small ? ".s" : ""), over);
                if (e.type == EventType.Repaint)
                {
                    if (!small)
                    {
                        if (state == 0) LastDark++;
                        else if (state == 1) LastReady++;
                        else LastKnown++;
                    }
                    float grow = 3f * hov;
                    var rr = new Rect(r.x - grow, r.y - grow, r.width + grow * 2f, r.height + grow * 2f);
                    if (selected == d.Id) UiKit.Box(new Rect(rr.x - 5f, rr.y - 5f, rr.width + 10f, rr.height + 10f), new Color(UiKit.Blue.r, UiKit.Blue.g, UiKit.Blue.b, 0.28f), 11f);
                    UiKit.Box(rr, d.Kind == "passive" ? new Color(0.06f, 0.07f, 0.1f, 0.95f) : UiKit.Ink, d.Kind == "passive" ? rr.width * 0.5f : 8f);
                    float radius = d.Kind == "passive" ? rr.width * 0.5f : 8f;     // what is always at work is round
                    SkillBarController.DrawIcon(rr, d, state == 0 ? 0.22f : (state == 1 ? 0.7f : 1f));
                    if (state == 0) UiKit.Box(rr, new Color(0f, 0f, 0f, 0.35f), radius);
                    Color rim = state == 2 ? c : state == 1 ? new Color(UiKit.Orange.r, UiKit.Orange.g, UiKit.Orange.b, UIAnimationController.Pulse()) : new Color(1f, 1f, 1f, 0.16f);
                    UiKit.Frame(rr, selected == d.Id ? Color.Lerp(rim, Color.white, 0.5f) : rim, state == 0 ? 1f : 2f, radius);
                    if (!small)
                    {
                        // the level, and a mark when the next one can be bought
                        if (rank > 0)
                        {
                            var badge = new Rect(rr.xMax - 24f, rr.yMax - 15f, 28f, 18f);
                            UiKit.Box(badge, new Color(0.02f, 0.02f, 0.03f, 0.95f), 5f);
                            UiKit.Frame(badge, c, 1f, 5f);
                            UiKit.Text(badge, rank + "/" + top, UiKit.CentreSmall, rank >= top ? UiKit.GoldHi : Color.white);
                        }
                        if (can)
                        {
                            var plus = new Rect(rr.xMax - 12f, rr.y - 8f, 20f, 20f);
                            UiKit.Box(plus, new Color(UiKit.Orange.r, UiKit.Orange.g, UiKit.Orange.b, UIAnimationController.Pulse()), 10f);
                            UiKit.Text(new Rect(plus.x, plus.y - 1f, plus.width, plus.height), "<b>+</b>", UiKit.Centre, Color.black);
                        }
                        UiKit.Text(new Rect(r.center.x - 100f, r.yMax + 2f, 200f, 20f), d.Name, UiKit.CentreSmall,
                            state == 2 ? Color.white : state == 1 ? UiKit.GoldHi : new Color(0.55f, 0.57f, 0.6f));
                        if (state == 0)
                            UiKit.Text(new Rect(r.center.x - 100f, r.yMax + 18f, 200f, 16f), "mastery " + Skills.ReqMastery(d, 1), UiKit.CentreSmall, new Color(0.5f, 0.45f, 0.42f));
                    }
                }
                if (!over) continue;
                if (!SkillBarController.Dragging)
                    SkillTooltipController.Ask(d.Id, small ? "Click: open its tree." : rank <= 0 ? "Click: see it and learn it." :
                        d.Kind == "passive" ? "Always at work once learned." : (System.Array.IndexOf(Skills.Bar, d.Id) >= 0 ? "On the bar. Drag it to another slot to move it." : "Drag it onto the bar, or right-click."));
                if (e.type == EventType.MouseDown && e.button == 0)
                {
                    hit = d.Id;
                    if (!small && rank > 0 && d.Kind != "passive") SkillBarController.BeginDrag(d.Id, -1, e.mousePosition);
                    Sfx.Play("ui_click", 0.4f);
                    e.Use();
                }
                else if (e.type == EventType.MouseDown && e.button == 1 && !small)
                {
                    hit = d.Id;
                    string why = SkillBarController.PutFirstFree(d.Id);
                    SkillWindowController.Say(why == "" ? d.Name + " is on the bar." : why, why == "");
                    e.Use();
                }
            }
            return hit;
        }
    }
}
