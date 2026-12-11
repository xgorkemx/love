using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// Placing stat points in the Character window. The + buttons only mark
    /// points to be placed and show what they would change; nothing is spent
    /// until Confirm, which writes them to CharStats (and so to life, mana,
    /// attack and defence at once). Reset takes every placed point back for
    /// gold, a price that grows with the level.
    /// </summary>
    public static class StatAllocationController
    {
        public static int PendStr, PendInt;         // marked with +, not yet confirmed
        public static string Note = "";
        public static bool NoteGood;

        public static int Left(Player p) => CharStats.Free(p.Level) - PendStr - PendInt;

        public static void Clear()
        {
            PendStr = PendInt = 0;
        }

        /// <summary>The + (or −) button of STR or INT. False when there was no point to mark (or unmark).</summary>
        public static bool Add(Player p, string stat, int n)
        {
            if (n > 0) n = Mathf.Min(n, Left(p));
            if (stat == "str") n = Mathf.Max(n, -PendStr);
            else n = Mathf.Max(n, -PendInt);
            if (n == 0) return false;
            if (stat == "str") PendStr += n;
            else PendInt += n;
            Note = "";
            return true;
        }

        /// <summary>Confirm: the marked points are placed. "" or why not.</summary>
        public static string Confirm(Player p)
        {
            string why = CharStats.Allocate(p, PendStr, PendInt);
            if (why == "")
            {
                Say("Placed: " + (PendStr > 0 ? "STR +" + PendStr : "") + (PendStr > 0 && PendInt > 0 ? ", " : "") + (PendInt > 0 ? "INT +" + PendInt : "") + ".", true);
                Clear();
                p.EquipmentChanged();
                Sfx.Play("levelup", 0.3f);
            }
            else Say(why, false);
            return why;
        }

        /// <summary>Reset: every placed point comes back, for gold. "" or why not.</summary>
        public static string Reset(Player p)
        {
            string why = CharStats.Reset(p);
            if (why == "")
            {
                Clear();
                Say("Every stat point is yours to place again.", true);
                Sfx.Play("coin", 0.5f);
            }
            else Say(why, false);
            return why;
        }

        static void Say(string msg, bool good)
        {
            Note = msg;
            NoteGood = good;
        }

        static void StatRow(Player p, Rect r, string stat, string name, int value, int pend, Color c, string about)
        {
            bool over = UiKit.Over(r);
            UiKit.Box(r, new Color(c.r * 0.14f, c.g * 0.14f, c.b * 0.14f, 0.85f), 6f);
            UiKit.Frame(r, new Color(c.r, c.g, c.b, 0.45f), 1f, 6f);
            UiKit.Text(new Rect(r.x + 10f, r.y, 50f, r.height), "<b>" + name + "</b>", UiKit.Label, c);
            UiKit.Text(new Rect(r.x + 54f, r.y, 60f, r.height), (value + pend).ToString(), UiKit.Label, Color.white);
            if (pend > 0) UiKit.Text(new Rect(r.x + 92f, r.y, 50f, r.height), "+" + pend, UiKit.Small, UiKit.Good);
            int step = Event.current.shift ? 5 : 1;
            if (UiKit.Button(new Rect(r.xMax - 70f, r.y + 4f, 30f, r.height - 8f), "−", "alloc." + stat + ".m", pend > 0, c)) Add(p, stat, -step);
            if (UiKit.Button(new Rect(r.xMax - 36f, r.y + 4f, 30f, r.height - 8f), "+", "alloc." + stat + ".p", Left(p) > 0, c)) Add(p, stat, step);
            if (over && !UiKit.Over(new Rect(r.xMax - 72f, r.y, 72f, r.height))) SkillTooltipController.AskText(about);
        }

        /// <summary>The panel with STR and INT, their + buttons, Confirm and Reset.</summary>
        public static void Draw(Player p, Rect r)
        {
            var s = CharStats.Of(p);
            // points confirmed elsewhere, or a level lost: never more marked than there are
            if (Left(p) < 0) Clear();
            UiKit.Inset(r);
            float x = r.x + 8f, wide = r.width - 16f;
            UiKit.Section(new Rect(x, r.y + 4f, wide, 24f), "Attributes", UiKit.Orange);
            int left = Left(p);
            UiKit.Text(new Rect(x, r.y + 4f, wide, 24f), "points  <b>" + left + "</b>", UiKit.RightSmall, left > 0 ? UiKit.Orange : UiKit.Dim);
            StatRow(p, new Rect(x, r.y + 32f, wide, 36f), "str", "STR", s.Str, PendStr, new Color(1f, 0.55f, 0.35f),
                "STR (strength)\nEach point: physical attack +" + CharStats.StrAtk + ", max HP +" + CharStats.StrHp + ", physical defence +" + CharStats.StrDef + ", physical damage +" + CharStats.StrPhysDmg + "%.");
            StatRow(p, new Rect(x, r.y + 72f, wide, 36f), "int", "INT", s.Int, PendInt, UiKit.Blue,
                "INT (intellect)\nEach point: magical attack +" + CharStats.IntMAtk + ", max MP +" + CharStats.IntMp + ", magical defence +" + CharStats.IntMDef + ", magical damage +" + CharStats.IntMagDmg + "%, every element +" + CharStats.IntElemDmg + "%.");
            float y = r.y + 114f;
            bool any = PendStr + PendInt > 0;
            float bw = (wide - 6f) * 0.5f;
            if (UiKit.Button(new Rect(x, y, bw, 32f), "Confirm", "alloc.ok", any, UiKit.Orange)) Confirm(p);
            if (UiKit.Button(new Rect(x + bw + 6f, y, bw, 32f), "Cancel", "alloc.no", any))
            {
                Clear();
                Note = "";
            }
            y += 38f;
            if (UiKit.Button(new Rect(x, y, wide, 28f), "Reset points  (" + Economy.Fmt(CharStats.ResetPrice(p.Level)) + " gold)", "alloc.reset", CharStats.Spent > 0, null, UiKit.CentreSmall)) Reset(p);
            y += 32f;
            if (Note != "")
            {
                float nh = UiKit.WrapSmall.CalcHeight(new GUIContent(Note), wide);
                UiKit.Text(new Rect(x, y, wide, nh), Note, UiKit.WrapSmall, NoteGood ? UiKit.Good : UiKit.Bad);
            }
            else if (CharStats.Earned(p.Level) == 0)
                UiKit.Text(new Rect(x, y, wide, 34f), "Three points come with every level.", UiKit.WrapSmall, UiKit.Dim);
            else if (left > 0 && !any)
                UiKit.Text(new Rect(x, y, wide, 34f), "Press + to mark points, then Confirm.  Shift: five at once.", UiKit.WrapSmall, UiKit.Dim);
        }

        /// <summary>What the marked points would change, row by row (or what STR and INT are for).</summary>
        public static void DrawPreview(Player p, Rect r)
        {
            UiKit.Inset(r);
            float x = r.x + 8f, wide = r.width - 16f;
            bool any = PendStr + PendInt > 0;
            UiKit.Section(new Rect(x, r.y + 4f, wide, 24f), any ? "After Confirm" : "What they raise", UiKit.Blue);
            float y = r.y + 30f;
            if (!any)
            {
                string text = "<color=#ff9060><b>STR</b></color>  physical attack, max HP, physical defence.\n<color=#62b8ff><b>INT</b></color>  magical attack, max MP, elemental damage, magical defence.";
                UiKit.Text(new Rect(x + 2f, y, wide - 4f, r.yMax - y - 4f), text, UiKit.WrapSmall, UiKit.Paper);
                return;
            }
            var rows = CharStats.Preview(p, PendStr, PendInt);
            foreach (var row in rows)
            {
                if (row[0] == "STR" || row[0] == "INT") continue;
                if (y + 18f > r.yMax - 2f) break;
                UiKit.Text(new Rect(x + 2f, y, wide * 0.52f, 18f), row[0], UiKit.Small, UiKit.Dim);
                UiKit.Text(new Rect(x + wide * 0.5f, y, wide * 0.5f - 2f, 18f), row[1] + "  →  <color=#8cf29e>" + row[2] + "</color>", UiKit.RightSmall, Color.white);
                y += 18f;
            }
        }
    }
}
