using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// What is said about a skill: the facts of a level as rows (for the
    /// detail panel of the Skill window) and the small box beside the pointer
    /// (over the tree and over the bar). Every number is worked out from the
    /// skill's data and the character's sheet as they are at that moment.
    /// </summary>
    public static class SkillTooltipController
    {
        public struct Fact
        {
            public string Label, Now, Next;
            public bool Short;          // the next level asks for more than the character has
        }

        static string tipId = "", tipHint = "", tipText = "";

        public static void NewFrame()
        {
            tipId = "";
            tipText = "";
        }

        /// <summary>Show a skill's box beside the pointer this frame.</summary>
        public static void Ask(string id, string hint)
        {
            tipId = id;
            tipHint = hint;
        }

        /// <summary>Show a line of plain words beside the pointer this frame.</summary>
        public static void AskText(string text) => tipText = text;

        static string Seconds(float s) => s.ToString("0.#") + " s";
        static string Metres(float m) => m.ToString("0.#") + " m";

        static string One(SkillDef d, int level, Player p, string what)
        {
            if (level <= 0) return "—";
            switch (what)
            {
                case "mp": return d.Kind == "passive" ? "—" : Skills.Cost(d, level, p.Level).ToString();
                case "cd": return d.Kind == "passive" || d.Cd <= 0f ? "—" : Seconds(d.Cd);
                case "cast": return d.Kind == "passive" ? "—" : (d.Cast > 0f ? Seconds(d.Cast / Mathf.Max(0.2f, 1f + CharStats.Of(p).CastSpeed / 100f)) : "Instant");
                case "range": return d.Kind == "passive" ? "—" : (d.NeedsTarget || d.Act == "step" ? Metres(d.Range) : "Self");
                case "damage":
                    string n = Skills.DamageNumbers(d, level, p);
                    return n == "" ? "—" : n;
                case "area":
                    if (d.Act == "wline" || d.Act == "bline") return "Line of " + Metres(d.Range);
                    if (d.Act == "wcone" || d.Act == "volley") return "Fan of " + d.Arc.ToString("0") + "°, " + Metres(d.Act == "volley" ? d.Range : d.Radius);
                    return d.Radius > 0f ? Metres(d.Radius) : (Skills.DoesDamage(d) && d.Act != "imbue" ? "One enemy" : "—");
                case "level": return Skills.ReqMastery(d, level).ToString();
                case "mastery": return Skills.ReqMastery(d, level).ToString();
                case "sp": return Skills.SpCost(d, level).ToString();
            }
            return "";
        }

        /// <summary>
        /// The rows of the detail panel: what the skill is at the level known
        /// and at the next one. A level of a skill asks for its mastery at a
        /// level, and a mastery cannot pass the character's level, so the same
        /// number is the character level it asks for.
        /// </summary>
        public static List<Fact> Facts(SkillDef d, Player p)
        {
            int r = Skills.RankOf(d.Id), top = Skills.TopRank(d);
            int next = r < top ? r + 1 : 0;
            var o = new List<Fact>();
            void Row(string label, string what, bool isShort = false) =>
                o.Add(new Fact { Label = label, Now = One(d, r, p, what), Next = next > 0 ? One(d, next, p, what) : "—", Short = isShort });
            Row("MP cost", "mp");
            Row("Cooldown", "cd");
            Row("Cast time", "cast");
            Row("Range", "range");
            Row("Damage", "damage");
            Row("Area", "area");
            Row("Character level", "level", next > 0 && p.Level < Skills.ReqMastery(d, next));
            Row((Skills.MasteryOf(d.Path)?.Name ?? "Mastery") + " level", "mastery", next > 0 && Skills.MasteryLevel(d.Path) < Skills.ReqMastery(d, next));
            Row("Skill points", "sp", next > 0 && Skills.Sp < Skills.SpCost(d, next));
            return o;
        }

        public static string KindLine(SkillDef d)
        {
            var m = Skills.MasteryOf(d.Path);
            string kind = d.Kind == "passive" ? "Passive" : d.Kind == "buff" ? "Strengthening" : "Active skill";
            string from = d.Kind == "passive" ? "" : (d.Magic ? "  ·  magical" : "  ·  physical");
            return (m != null ? m.Name : d.Path) + "  ·  " + kind + from;
        }

        /// <summary>The lines of the small box.</summary>
        public static List<KeyValuePair<string, Color>> Lines(SkillDef d, Player p, string hint)
        {
            int r = Skills.RankOf(d.Id), top = Skills.TopRank(d);
            Color c = Skills.Colour(d);
            var lines = new List<KeyValuePair<string, Color>>();
            lines.Add(new KeyValuePair<string, Color>("<b>" + d.Name + "</b>   level " + r + " / " + top, c));
            lines.Add(new KeyValuePair<string, Color>(KindLine(d), UiKit.Dim));
            foreach (string s in Skills.Lines(d, Mathf.Max(1, r))) UiKit.WrapInto(lines, s, Color.white);
            int shown = Mathf.Max(1, r);
            if (d.Kind != "passive")
            {
                string facts = "MP " + One(d, shown, p, "mp") + "    Cooldown " + One(d, shown, p, "cd") + "    Cast " + One(d, shown, p, "cast");
                if (d.NeedsTarget) facts += "    Range " + Metres(d.Range);
                lines.Add(new KeyValuePair<string, Color>(facts, UiKit.Blue));
            }
            string dmg = Skills.DamageNumbers(d, shown, p);
            if (dmg != "") lines.Add(new KeyValuePair<string, Color>("Damage with your attack now: " + dmg, UiKit.Orange));
            if (r < top)
            {
                string why = Skills.CanLearn(d, p.Level);
                lines.Add(new KeyValuePair<string, Color>((r > 0 ? "Next level: " : "To learn: ") + Skills.SpCost(d, r + 1) + " skill points, "
                    + (Skills.MasteryOf(d.Path)?.Name ?? "mastery") + " level " + Skills.ReqMastery(d, r + 1), why == "" ? UiKit.Good : UiKit.Gold));
                if (why != "") UiKit.WrapInto(lines, why, UiKit.Bad);
            }
            if (hint != "") UiKit.WrapInto(lines, hint, new Color(0.65f, 0.8f, 1f));
            return lines;
        }

        /// <summary>Drawn after every window, so that the box lies over them all.</summary>
        public static void Draw(Hud h, Player p)
        {
            if (Event.current.type != EventType.Repaint) return;
            if (tipId != "")
            {
                var d = Skills.Get(tipId);
                if (d != null) h.TipBox(Lines(d, p, tipHint), Skills.Colour(d));
            }
            else if (tipText != "")
            {
                var lines = new List<KeyValuePair<string, Color>>();
                foreach (string part in tipText.Split('\n')) UiKit.WrapInto(lines, part, Color.white);
                h.TipBox(lines, UiKit.Gold);
            }
        }
    }
}
