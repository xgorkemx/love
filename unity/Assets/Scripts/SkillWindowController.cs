using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The Skill and Mastery window (key S): three kinds of tab (the
    /// masteries, the weapons, the elements) and under them one tab for each
    /// mastery; a mastery's skills stand in lines of tiles, each with its
    /// level and an ADD or MAX button, and beside them everything about the
    /// skill chosen with its Upgrade button. Nothing here keeps numbers of its own: levels,
    /// points and effects are read from and written to Skills.
    /// </summary>
    public static class SkillWindowController
    {
        public static bool Open;
        public static int Tab;                      // 0: the masteries; 1..: Skills.Masteries[Tab - 1]
        public static string Selected = "";         // the skill whose details are shown
        public static string Note = "";
        public static bool NoteGood;
        static float noteAt;

        public static int TabCount => Skills.Masteries.Count + 1;
        public static string TabName(int i) => i == 0 ? "Mastery" : Skills.Masteries[i - 1].Tab;
        public static MasteryDef TabMastery => Tab >= 1 && Tab <= Skills.Masteries.Count ? Skills.Masteries[Tab - 1] : null;

        static readonly string[] GroupNames = { "Mastery", "Weapon", "Element" };
        static readonly int[] lastOf = { 0, 0, 0 };

        /// <summary>The kind a tab belongs to: 0 the masteries, 1 a weapon's skills, 2 an element's.</summary>
        public static int Group(int tab) => tab <= 0 || tab > Skills.Masteries.Count ? 0 : (Skills.Masteries[tab - 1].Kind == "weapon" ? 1 : 2);

        /// <summary>Go to a kind: the tab last looked at there, or the weapon in the hand, or its first.</summary>
        public static void SelectGroup(int g)
        {
            if (g <= 0)
            {
                SelectTab(0);
                return;
            }
            int to = lastOf[g];
            if (to <= 0 || Group(to) != g)
            {
                to = 0;
                var held = Arms.Held;
                for (int i = 1; i < TabCount && to == 0; i++)
                    if (Group(i) == g && (g != 1 || held == null || Skills.Masteries[i - 1].Id == held.Mastery)) to = i;
                for (int i = 1; i < TabCount && to == 0; i++)
                    if (Group(i) == g) to = i;
            }
            SelectTab(to);
        }

        public static Rect WinRect(float w)
        {
            float wide = Mathf.Min(1180f, w - 20f);
            return new Rect(Mathf.Max(10f, (w - wide) * 0.5f), 62f, wide, 728f);
        }

        public static bool Contains(Vector2 m, float w) => (Open || UIAnimationController.Shown("skills") > 0.01f) && WinRect(w).Contains(m);

        public static void Show(bool open)
        {
            if (open == Open) return;
            if (open) MMORPGWindowManager.Opening("skills");
            Open = open;
            Note = "";
            Sfx.Play("ui_click", 0.5f);
        }

        public static void Say(string msg, bool good)
        {
            Note = msg;
            NoteGood = good;
            noteAt = Time.unscaledTime;
            if (!good) Sfx.Play("ui_click", 0.5f);
        }

        /// <summary>Go to a tab (0 the masteries, then one for each mastery).</summary>
        public static void SelectTab(int i)
        {
            Tab = Mathf.Clamp(i, 0, TabCount - 1);
            lastOf[Group(Tab)] = Tab;
            var m = TabMastery;
            if (m == null) return;
            MasteryWindowController.Selected = m.Id;
            var sel = Skills.Get(Selected);
            if (sel == null || sel.Path != m.Id)
            {
                var list = Skills.Of(m.Id);
                Selected = list.Count > 0 ? list[0].Id : "";
            }
        }

        /// <summary>Choose a skill (its tab comes forward with it).</summary>
        public static void Select(string id)
        {
            var d = Skills.Get(id);
            if (d == null) return;
            Selected = id;
            int t = Skills.Masteries.FindIndex(m => m.Id == d.Path);
            if (t >= 0) Tab = t + 1;
            lastOf[Group(Tab)] = Tab;
        }

        /// <summary>
        /// The Upgrade button: the requirements are checked, the skill gains a
        /// level, and its new numbers are at work from that moment. "" or the
        /// reason it could not be.
        /// </summary>
        public static string PressUpgrade(Player p)
        {
            var d = Skills.Get(Selected);
            if (d == null) return "Choose a skill first.";
            string why = Skills.CanLearn(d, p.Level);
            if (why != "")
            {
                Say(why, false);
                return why;
            }
            bool first = Skills.RankOf(d.Id) == 0;
            Skills.Learn(d, p);
            string said = first ? d.Name + " learned." : d.Name + " is now level " + Skills.RankOf(d.Id) + ".";
            if (first && d.Kind != "passive" && System.Array.IndexOf(Skills.Bar, d.Id) < 0) said += "  The bar is full: drag it onto a slot.";
            Say(said, true);
            Sfx.Play("levelup", 0.3f);
            return "";
        }

        public static void Draw(Hud h, Player p)
        {
            Rect win = WinRect(h.W);
            if (!UIAnimationController.Begin("skills", Open, win)) return;
            UiKit.Ready(h);
            UiKit.Mask = Open ? (Rect?)null : new Rect(0f, 0f, h.W, Hud.RefH);       // a closing window answers nothing
            UiKit.Window(win, "Skills & Mastery");
            // the points in hand, always in sight
            var sp = new Rect(win.x + 16f, win.y + 8f, 250f, 28f);
            UiKit.Text(sp, "Skill Points  <b>" + Skills.Sp + "</b>", UiKit.Label, Skills.Sp > 0 ? UiKit.GoldHi : UiKit.Dim);
            UiKit.Text(new Rect(win.xMax - 330f, win.y + 8f, 280f, 28f), "Level " + p.Level + "   ·   key " + KeyboardInputManager.Hint("skills"), UiKit.RightSmall, UiKit.Dim);
            if (UiKit.CloseButton(win, "skills")) Show(false);

            // the tabs: three kinds above (the masteries, the weapons, the elements), and under them the masteries of the kind chosen
            var mastery = TabMastery;
            int group = Group(Tab);
            for (int gi = 0; gi < 3; gi++)
            {
                var r = new Rect(win.x + 12f + gi * 164f, win.y + 46f, 158f, 32f);
                Color gc = gi == 0 ? UiKit.Gold : gi == 1 ? new Color(0.78f, 0.84f, 0.92f) : new Color(0.62f, 0.78f, 1f);
                if (UiKit.Tab(r, GroupNames[gi], group == gi, "sgroup." + gi, gc, gi == 1 ? Icons.Shape("jian") : gi == 2 ? Icons.Mastery("fire") : null)) SelectGroup(gi);
            }
            float sub = 0f;
            if (group > 0)
            {
                sub = 36f;
                int count = 0;
                for (int i = 1; i < TabCount; i++) if (Group(i) == group) count++;
                float tw = Mathf.Min(150f, (win.width - 24f) / count);
                int at = 0;
                for (int i = 1; i < TabCount; i++)
                {
                    if (Group(i) != group) continue;
                    var m = Skills.Masteries[i - 1];
                    var r = new Rect(win.x + 12f + at * tw, win.y + 84f, tw - 4f, 30f);
                    at++;
                    if (UiKit.Tab(r, TabName(i), Tab == i, "stab." + i, m.Colour, Icons.Mastery(m.Id))) SelectTab(i);
                    if (Skills.MasteryLevel(m.Id) > 0)
                        UiKit.Text(new Rect(r.xMax - 24f, r.y - 4f, 22f, 14f), Skills.MasteryLevel(m.Id).ToString(), UiKit.RightSmall, UiKit.GoldHi);
                }
            }

            var area = new Rect(win.x + 12f, win.y + 88f + sub, win.width - 24f, win.height - 100f - sub);
            if (mastery == null) MasteryWindowController.Draw(h, p, new Rect(area.x, area.y, area.width, area.height - 28f));
            else TreeTab(h, p, mastery, area);

            // what was last said, along the foot
            if (Note != "")
            {
                float age = Time.unscaledTime - noteAt;
                float a = Mathf.Clamp01(8f - age);
                if (a > 0f) UiKit.Text(new Rect(area.x + 4f, win.yMax - 36f, mastery == null ? area.width : area.width - 480f, 24f), Note, UiKit.Label, UiKit.A(NoteGood ? UiKit.Good : UiKit.Bad, a));
            }
            UiKit.Mask = null;
            UIAnimationController.End();
        }

        static void TreeTab(Hud h, Player p, MasteryDef m, Rect area)
        {
            float dw = Mathf.Min(460f, area.width * 0.4f), tw = area.width - dw - 10f;
            int ml = Skills.MasteryLevel(m.Id);

            // the mastery along the head of the tree
            var head = new Rect(area.x, area.y, tw, 62f);
            UiKit.Inset(head);
            var ic = new Rect(head.x + 8f, head.y + 7f, 48f, 48f);
            UiKit.Box(ic, UiKit.Ink, 8f);
            UiKit.Frame(ic, m.Colour, 1.5f, 8f);
            UiKit.Pic(new Rect(ic.x + 5f, ic.y + 5f, 38f, 38f), Icons.Mastery(m.Id), m.Colour);
            UiKit.Text(new Rect(head.x + 66f, head.y + 6f, 300f, 24f), m.Name, UiKit.Head, Color.Lerp(m.Colour, Color.white, 0.3f));
            UiKit.Meter(new Rect(head.x + 66f, head.y + 36f, 200f, 10f), ml / (float)Skills.MasteryCap, m.Colour);
            // the mastery's level, in a box of its own
            var lvBox = new Rect(head.x + 280f, head.y + 14f, 96f, 34f);
            UiKit.Box(lvBox, new Color(0.01f, 0.012f, 0.02f, 0.95f), 5f);
            UiKit.Frame(lvBox, new Color(m.Colour.r, m.Colour.g, m.Colour.b, 0.6f), 1.2f, 5f);
            UiKit.Text(lvBox, "Lv  <b>" + ml + "</b>  <size=11>/ " + Skills.MasteryCap + "</size>", UiKit.Centre, UiKit.GoldHi);
            string whyM = Skills.CanRaise(m, p.Level);
            var up = new Rect(head.xMax - 236f, head.y + 13f, 226f, 36f);
            if (ml >= Skills.MasteryCap) UiKit.Text(up, "Highest level", UiKit.Centre, UiKit.GoldHi);
            else
            {
                if (UiKit.Over(up) && whyM != "") SkillTooltipController.AskText(whyM);
                if (UiKit.Button(up, "Upgrade mastery  ·  " + Skills.MasteryCost(ml) + " SP", "tree.mup", whyM == "", UiKit.Orange, UiKit.CentreSmall)) MasteryWindowController.PressRaise(p, m.Id);
            }

            // the tree
            var tree = new Rect(area.x, area.y + 70f, tw, area.height - 70f - 30f);
            UiKit.Inset(tree);
            string hit = SkillTreeController.Rows(h, p, m, new Rect(tree.x + 8f, tree.y + 8f, tree.width - 16f, tree.height - 16f), Selected);
            if (hit != "") Selected = hit;

            // the skill chosen
            var det = new Rect(area.x + tw + 10f, area.y, dw, area.height);
            UiKit.Inset(det);
            var d = Skills.Get(Selected);
            if (d == null || d.Path != m.Id)
            {
                UiKit.Text(det, "Click a skill of the tree.", UiKit.Centre, UiKit.Dim);
                return;
            }
            Detail(h, p, d, det);
        }

        static GUIStyle cell;

        /// <summary>Everything about one skill, and its Upgrade button.</summary>
        static void Detail(Hud h, Player p, SkillDef d, Rect det)
        {
            if (cell == null) cell = new GUIStyle(UiKit.Small) { alignment = TextAnchor.MiddleCenter };
            int rank = Skills.RankOf(d.Id), top = Skills.TopRank(d);
            Color c = Skills.Colour(d);
            float x = det.x + 14f, wide = det.width - 28f;
            var ic = new Rect(x, det.y + 12f, 60f, 60f);
            UiKit.Box(ic, UiKit.Ink, 8f);
            SkillTreeController.Tile(ic, d, rank > 0 ? 1f : 0.6f, 8f);
            UiKit.Frame(ic, c, 1.6f, 8f);
            UiKit.Text(new Rect(x + 72f, det.y + 10f, wide - 72f, 26f), d.Name, UiKit.Head, Color.Lerp(c, Color.white, 0.3f));
            UiKit.Text(new Rect(x + 72f, det.y + 34f, wide - 72f, 18f), SkillTooltipController.KindLine(d), UiKit.Small, UiKit.Dim);
            // the level, as pips
            for (int i = 0; i < top; i++)
                UiKit.Box(new Rect(x + 72f + i * 15f, det.y + 57f, 12f, 12f), i < rank ? c : new Color(1f, 1f, 1f, 0.14f), 2f);
            UiKit.Text(new Rect(x + 72f + top * 15f + 6f, det.y + 53f, 150f, 20f), "Level " + rank + " / " + top, UiKit.Small, rank >= top ? UiKit.GoldHi : Color.white);
            UiKit.Text(new Rect(x, det.y + 53f, wide, 20f), rank >= top ? "" : "next: level " + (rank + 1), UiKit.RightSmall, UiKit.Orange);

            float y = det.y + 84f;
            // what it does now, and at the next level
            string now = string.Join(" ", Skills.Lines(d, Mathf.Max(1, rank)).ToArray());
            float nh = UiKit.WrapSmall.CalcHeight(new GUIContent(now), wide);
            UiKit.Text(new Rect(x, y, wide, nh), now, UiKit.WrapSmall, rank > 0 ? Color.white : UiKit.Paper);
            y += nh + 6f;
            if (rank > 0 && rank < top)
            {
                string next = string.Join(" ", Skills.Lines(d, rank + 1).ToArray());
                if (next != now)
                {
                    UiKit.Text(new Rect(x, y, wide, 18f), "At level " + (rank + 1) + ":", UiKit.Small, UiKit.Orange);
                    y += 18f;
                    float xh = UiKit.WrapSmall.CalcHeight(new GUIContent(next), wide);
                    UiKit.Text(new Rect(x, y, wide, xh), next, UiKit.WrapSmall, new Color(0.85f, 0.95f, 0.8f));
                    y += xh + 6f;
                }
            }

            // the table: each fact now and at the next level
            var facts = SkillTooltipController.Facts(d, p);
            float tableH = 24f + facts.Count * 22f;
            y = Mathf.Min(y, det.yMax - tableH - 118f);
            float c1 = wide * 0.44f, c2 = wide * 0.28f;
            UiKit.Box(new Rect(x, y, wide, 22f), new Color(1f, 1f, 1f, 0.06f), 4f);
            UiKit.Text(new Rect(x + c1, y, c2, 22f), rank > 0 ? "Level " + rank : "—", cell, UiKit.Blue);
            UiKit.Text(new Rect(x + c1 + c2, y, c2, 22f), rank < top ? "Level " + (rank + 1) : "—", cell, UiKit.Orange);
            y += 24f;
            for (int i = 0; i < facts.Count; i++)
            {
                var f = facts[i];
                if (i % 2 == 1) UiKit.Box(new Rect(x, y, wide, 22f), new Color(1f, 1f, 1f, 0.03f), 3f);
                UiKit.Text(new Rect(x + 6f, y, c1 - 6f, 22f), f.Label, UiKit.Small, UiKit.Dim);
                UiKit.Text(new Rect(x + c1, y, c2, 22f), f.Now, cell, Color.white);
                UiKit.Text(new Rect(x + c1 + c2, y, c2, 22f), f.Next, cell, f.Short ? UiKit.Bad : (f.Next != f.Now ? UiKit.Good : UiKit.Paper));
                y += 22f;
            }

            // the Upgrade button, and why not when it cannot be pressed
            string why = Skills.CanLearn(d, p.Level);
            float by = det.yMax - 108f;
            string label = rank >= top ? "Highest level" : (rank == 0 ? "Learn" : "Upgrade to level " + (rank + 1)) + "  ·  " + Skills.SpCost(d, rank + 1) + " SP";
            if (UiKit.Button(new Rect(x, by, wide, 40f), label, "skill.up", why == "", UiKit.Orange)) PressUpgrade(p);
            if (why != "" && rank < top)
            {
                bool points = why.StartsWith("Not enough skill points");
                float wh = UiKit.WrapSmall.CalcHeight(new GUIContent(why), wide);
                if (points) UiKit.Box(new Rect(x, by + 44f, wide, wh + 6f), new Color(0.5f, 0.1f, 0.06f, 0.45f), 4f);
                UiKit.Text(new Rect(x + 6f, by + 47f, wide - 12f, wh), why, UiKit.WrapSmall, UiKit.Bad);
            }
            string hint = rank <= 0 ? "" : d.Kind == "passive" ? "Always at work: it needs no place on the bar."
                : System.Array.IndexOf(Skills.Bar, d.Id) >= 0 ? "On the bar: key " + KeyboardInputManager.BarLabel(System.Array.IndexOf(Skills.Bar, d.Id)) + "."
                : "Drag its picture onto the bar, or right-click it.";
            UiKit.Text(new Rect(x, det.yMax - 30f, wide, 20f), hint, UiKit.Small, UiKit.Dim);
        }
    }
}
