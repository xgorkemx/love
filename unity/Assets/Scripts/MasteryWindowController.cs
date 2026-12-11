using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The first tab of the Skill window: every mastery with its level and an
    /// Upgrade button, the one chosen shown large with a small picture of its
    /// tree, and the eighteen builds the character can follow.
    /// </summary>
    public static class MasteryWindowController
    {
        public static string Selected = "weapon";       // the mastery shown large
        public static string BuildSel = "";             // the build whose card is shown
        public static int LastRows, LastBuilds;         // how many masteries and builds the last drawing showed (for the test walk)

        /// <summary>Raise a mastery by a level; "" or the reason it cannot be.</summary>
        public static string PressRaise(Player p, string id)
        {
            var m = Skills.MasteryOf(id);
            if (m == null) return "No such mastery.";
            string why = Skills.CanRaise(m, p.Level);
            if (why != "")
            {
                SkillWindowController.Say(why, false);
                return why;
            }
            Skills.Raise(m, p);
            Selected = id;
            SkillWindowController.Say(m.Name + " is now level " + Skills.MasteryLevel(id) + ".", true);
            Sfx.Play("levelup", 0.35f);
            return "";
        }

        /// <summary>Choose a build; "" or the reason it cannot be.</summary>
        public static string PressBuild(Player p, string id)
        {
            var b = Skills.BuildOf(id);
            string why = Skills.SetBuild(p, id);
            SkillWindowController.Say(why == "" ? "You follow the way of the " + b.Name + "." : why, why == "");
            if (why == "") Sfx.Play("coin", 0.5f);
            return why;
        }

        static string KindName(MasteryDef m) => m.Kind == "weapon" ? "Weapon mastery" : m.Kind == "special" ? "Special mastery" : "Element mastery";

        public static void Draw(Hud h, Player p, Rect area)
        {
            var e = Event.current;
            float lw = Mathf.Min(470f, area.width * 0.4f), rw = Mathf.Min(372f, area.width * 0.32f), mw = area.width - lw - rw - 20f;
            var left = new Rect(area.x, area.y, lw, area.height);
            var mid = new Rect(left.xMax + 10f, area.y, mw, area.height);
            var right = new Rect(mid.xMax + 10f, area.y, rw, area.height);

            // ---- every mastery
            UiKit.Inset(left);
            UiKit.Section(new Rect(left.x + 10f, left.y + 6f, left.width - 20f, 26f), "Masteries", UiKit.Orange);
            UiKit.Text(new Rect(left.x + 10f, left.y + 6f, left.width - 22f, 26f), "all together " + Skills.MasteryTotal + " / " + p.Level * Skills.MasteryTotalPerLevel, UiKit.RightSmall, UiKit.Dim);
            float rowH = Mathf.Min(48f, (left.height - 100f) / Skills.Masteries.Count);
            int rowsDrawn = 0, buildsDrawn = 0;
            for (int i = 0; i < Skills.Masteries.Count; i++)
            {
                var m = Skills.Masteries[i];
                rowsDrawn++;
                var r = new Rect(left.x + 6f, left.y + 36f + i * rowH, left.width - 12f, rowH - 4f);
                int ml = Skills.MasteryLevel(m.Id);
                Skills.Counts(m.Id, out int known, out int open, out int all);
                bool over = UiKit.Over(r);
                float hov = UIAnimationController.Hover("mrow." + m.Id, over);
                bool on = Selected == m.Id;
                UiKit.Box(r, on ? new Color(m.Colour.r * 0.2f, m.Colour.g * 0.2f, m.Colour.b * 0.2f, 0.9f) : new Color(1f, 1f, 1f, 0.03f + 0.05f * hov), 6f);
                if (on) UiKit.Frame(r, new Color(m.Colour.r, m.Colour.g, m.Colour.b, 0.8f), 1.2f, 6f);
                var ic = new Rect(r.x + 5f, r.y + (r.height - 34f) * 0.5f, 34f, 34f);
                UiKit.Box(ic, UiKit.Ink, 6f);
                UiKit.Pic(new Rect(ic.x + 3f, ic.y + 3f, 28f, 28f), Icons.Mastery(m.Id), ml > 0 ? m.Colour : new Color(m.Colour.r, m.Colour.g, m.Colour.b, 0.5f));
                UiKit.Text(new Rect(r.x + 46f, r.y + 2f, 150f, 20f), m.Name, UiKit.Label, ml > 0 ? Color.white : UiKit.Dim);
                UiKit.Text(new Rect(r.x + 46f, r.y + r.height - 20f, 170f, 18f), known + " known  ·  " + open + " of " + all + " open", UiKit.Small, UiKit.Dim);
                UiKit.Meter(new Rect(r.x + 200f, r.y + 8f, r.width - 322f, 10f), ml / (float)Skills.MasteryCap, m.Colour);
                UiKit.Text(new Rect(r.x + 200f, r.y + r.height - 21f, r.width - 322f, 18f), "Lv " + ml + " / " + Skills.MasteryCap, UiKit.CentreSmall, ml > 0 ? UiKit.GoldHi : UiKit.Dim);
                string why = Skills.CanRaise(m, p.Level);
                var br = new Rect(r.xMax - 114f, r.y + (r.height - 30f) * 0.5f, 108f, 30f);
                if (ml >= Skills.MasteryCap) UiKit.Text(br, "highest", UiKit.CentreSmall, UiKit.GoldHi);
                else
                {
                    if (UiKit.Over(br) && why != "") SkillTooltipController.AskText(why);
                    if (UiKit.Button(br, "Upgrade  " + Skills.MasteryCost(ml), "mup." + m.Id, why == "", UiKit.Orange, UiKit.CentreSmall)) PressRaise(p, m.Id);
                }
                if (UiKit.Click(r))
                {
                    Selected = m.Id;
                    Sfx.Play("ui_click", 0.4f);
                }
            }
            float fy = left.yMax - 58f;
            UiKit.Text(new Rect(left.x + 12f, fy, left.width - 24f, 20f), "No mastery above your level; all together at most 3 x your level.", UiKit.Small, UiKit.Dim);
            if (UiKit.Button(new Rect(left.x + 10f, fy + 22f, 250f, 30f), "Unlearn all  (" + Economy.Fmt(Skills.ResetPrice(p.Level)) + " gold)", "mreset", Skills.Spent > 0, null, UiKit.CentreSmall))
            {
                string why = Skills.Reset(p);
                SkillWindowController.Say(why == "" ? "Every skill point is yours to spend again." : why, why == "");
                if (why == "") Sfx.Play("coin", 0.5f);
            }

            LastRows = rowsDrawn;

            // ---- the one chosen
            var sel = Skills.MasteryOf(Selected) ?? Skills.Masteries[0];
            UiKit.Inset(mid);
            {
                int ml = Skills.MasteryLevel(sel.Id);
                Skills.Counts(sel.Id, out int known, out int open, out int all);
                var ic = new Rect(mid.x + 12f, mid.y + 12f, 56f, 56f);
                UiKit.Box(ic, UiKit.Ink, 8f);
                UiKit.Frame(ic, sel.Colour, 1.5f, 8f);
                UiKit.Pic(new Rect(ic.x + 6f, ic.y + 6f, 44f, 44f), Icons.Mastery(sel.Id), sel.Colour);
                UiKit.Text(new Rect(mid.x + 78f, mid.y + 10f, mid.width - 88f, 26f), sel.Name, UiKit.Head, Color.Lerp(sel.Colour, Color.white, 0.3f));
                UiKit.Text(new Rect(mid.x + 78f, mid.y + 34f, mid.width - 88f, 18f), KindName(sel), UiKit.Small, UiKit.Dim);
                UiKit.Meter(new Rect(mid.x + 78f, mid.y + 56f, mid.width - 170f, 10f), ml / (float)Skills.MasteryCap, sel.Colour);
                UiKit.Text(new Rect(mid.xMax - 88f, mid.y + 50f, 78f, 20f), "Lv " + ml + " / " + Skills.MasteryCap, UiKit.RightSmall, UiKit.GoldHi);
                float y = mid.y + 78f;
                float th = UiKit.WrapSmall.CalcHeight(new GUIContent(sel.Text), mid.width - 24f);
                UiKit.Text(new Rect(mid.x + 12f, y, mid.width - 24f, th), sel.Text, UiKit.WrapSmall, UiKit.Paper);
                y += th + 8f;
                void Line(string a, string b, Color c)
                {
                    UiKit.Text(new Rect(mid.x + 12f, y, mid.width - 24f, 20f), a, UiKit.Small, UiKit.Dim);
                    UiKit.Text(new Rect(mid.x + 12f, y, mid.width - 24f, 20f), b, UiKit.RightSmall, c);
                    y += 20f;
                }
                Line("Skills learned", known + " of " + all, Color.white);
                Line("Skills its level opens", open + " of " + all, open > known ? UiKit.Good : Color.white);
                if (ml < Skills.MasteryCap)
                {
                    Line("Next level needs character level", (ml + 1).ToString(), p.Level >= ml + 1 ? Color.white : UiKit.Bad);
                    Line("Next level costs", Skills.MasteryCost(ml) + " skill points", Skills.Sp >= Skills.MasteryCost(ml) ? Color.white : UiKit.Bad);
                }
                string why = Skills.CanRaise(sel, p.Level);
                if (UiKit.Button(new Rect(mid.x + 12f, y + 6f, mid.width - 24f, 34f), ml >= Skills.MasteryCap ? "Highest level" : "Upgrade " + sel.Name, "mup.big", why == "", UiKit.Orange)) PressRaise(p, sel.Id);
                y += 46f;
                if (why != "" && ml < Skills.MasteryCap)
                {
                    float wh = UiKit.WrapSmall.CalcHeight(new GUIContent(why), mid.width - 24f);
                    UiKit.Text(new Rect(mid.x + 12f, y, mid.width - 24f, wh), why, UiKit.WrapSmall, UiKit.Bad);
                    y += wh + 4f;
                }
                // its tree, small: dark where locked, rimmed where it can be learned
                var tree = new Rect(mid.x + 12f, y + 4f, mid.width - 24f, mid.yMax - y - 50f);
                if (tree.height > 120f)
                {
                    UiKit.Box(tree, new Color(0f, 0f, 0f, 0.25f), 6f);
                    string hit = SkillTreeController.Draw(h, p, sel, new Rect(tree.x + 6f, tree.y + 6f, tree.width - 12f, tree.height - 12f), "", true);
                    if (hit != "")
                    {
                        SkillWindowController.SelectTab(Skills.Masteries.IndexOf(sel) + 1);
                        SkillWindowController.Select(hit);
                    }
                }
                if (UiKit.Button(new Rect(mid.x + 12f, mid.yMax - 40f, mid.width - 24f, 30f), "Open the " + sel.Tab + " tree", "mopen", true, UiKit.Blue, UiKit.CentreSmall))
                    SkillWindowController.SelectTab(Skills.Masteries.IndexOf(sel) + 1);
            }

            // ---- the builds
            UiKit.Inset(right);
            UiKit.Section(new Rect(right.x + 10f, right.y + 6f, right.width - 20f, 26f), "Builds  (" + Skills.Builds.Count + ")", UiKit.Blue);
            var mine = Skills.BuildOf(Skills.Build);
            if (BuildSel == "" || Skills.BuildOf(BuildSel) == null) BuildSel = mine != null ? mine.Id : Skills.Builds[0].Id;
            float cw = (right.width - 18f) * 0.5f, ch = 30f;
            for (int i = 0; i < Skills.Builds.Count; i++)
            {
                var b = Skills.Builds[i];
                var r = new Rect(right.x + 6f + (i % 2) * (cw + 6f), right.y + 36f + (i / 2) * (ch + 3f), cw, ch);
                buildsDrawn++;
                Color c = Skills.ElementColour(b.Element);
                bool over = UiKit.Over(r), isMine = Skills.Build == b.Id, on = BuildSel == b.Id;
                float hov = UIAnimationController.Hover("build." + b.Id, over);
                UiKit.Box(r, isMine ? new Color(0.3f, 0.24f, 0.08f, 0.9f) : new Color(1f, 1f, 1f, 0.03f + 0.06f * hov), 5f);
                UiKit.Frame(r, isMine ? UiKit.GoldHi : on ? UiKit.Blue : new Color(1f, 1f, 1f, 0.1f + 0.2f * hov), isMine || on ? 1.4f : 1f, 5f);
                UiKit.Pic(new Rect(r.x + 4f, r.y + 4f, 22f, 22f), Icons.Mastery(b.Element), c);
                UiKit.Pic(new Rect(r.x + 16f, r.y + 14f, 14f, 14f), Icons.Shape(b.Focus == "weapon" ? "jian" : "gem"), new Color(1f, 1f, 1f, 0.9f));
                UiKit.Text(new Rect(r.x + 34f, r.y, r.width - 36f, r.height), b.Name, UiKit.Small, isMine ? UiKit.GoldHi : Color.Lerp(UiKit.Paper, Color.white, hov));
                if (UiKit.Click(r))
                {
                    BuildSel = b.Id;
                    Sfx.Play("ui_click", 0.4f);
                }
            }
            LastBuilds = buildsDrawn;
            var card = Skills.BuildOf(BuildSel);
            float cy = right.y + 36f + ((Skills.Builds.Count + 1) / 2) * (ch + 3f) + 6f;
            if (card != null)
            {
                Color c = Skills.ElementColour(card.Element);
                UiKit.Box(new Rect(right.x + 6f, cy, right.width - 12f, right.yMax - cy - 6f), new Color(c.r * 0.12f, c.g * 0.12f, c.b * 0.12f, 0.85f), 6f);
                UiKit.Text(new Rect(right.x + 14f, cy + 4f, right.width - 28f, 24f), card.Name, UiKit.Head, Color.Lerp(c, Color.white, 0.3f));
                UiKit.Text(new Rect(right.x + 14f, cy + 4f, right.width - 28f, 24f), Skills.Build == card.Id ? "your build" : "", UiKit.RightSmall, UiKit.GoldHi);
                float y = cy + 30f;
                float th = UiKit.WrapSmall.CalcHeight(new GUIContent(card.Text), right.width - 28f);
                UiKit.Text(new Rect(right.x + 14f, y, right.width - 28f, th), card.Text, UiKit.WrapSmall, UiKit.Paper);
                y += th + 4f;
                string gift = Skills.BuildGift(card);
                float gh = UiKit.WrapSmall.CalcHeight(new GUIContent(gift), right.width - 28f);
                UiKit.Text(new Rect(right.x + 14f, y, right.width - 28f, gh), gift, UiKit.WrapSmall, UiKit.Orange);
                y += gh + 4f;
                var second = Skills.MasteryOf(card.Second);
                string plan = "Masteries: " + Skills.ElementName(card.Element) + (second != null ? " and " + second.Name : "") + ".  Points: about "
                    + Mathf.RoundToInt(card.StrShare * 100f) + "% STR, " + Mathf.RoundToInt((1f - card.StrShare) * 100f) + "% INT.";
                float ph = UiKit.WrapSmall.CalcHeight(new GUIContent(plan), right.width - 28f);
                UiKit.Text(new Rect(right.x + 14f, y, right.width - 28f, ph), plan, UiKit.WrapSmall, UiKit.Dim);
                bool isMine = Skills.Build == card.Id;
                int price = Skills.BuildPrice(p.Level);
                string label = isMine ? "Your build" : price == 0 ? "Choose this build  (free)" : "Change to this build  (" + Economy.Fmt(price) + " gold)";
                if (UiKit.Button(new Rect(right.x + 14f, right.yMax - 44f, right.width - 28f, 32f), label, "build.take", !isMine, UiKit.Blue, UiKit.CentreSmall)) PressBuild(p, card.Id);
            }
        }
    }
}
