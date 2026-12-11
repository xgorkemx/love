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
