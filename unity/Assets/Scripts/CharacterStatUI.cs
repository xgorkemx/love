using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The numbers of the Character window. Every one is read from the sheet
    /// (CharStats.Of) and the player at the moment it is drawn: the same
    /// sheet combat reads, so what is written here is what happens in a fight.
    /// </summary>
    public static class CharacterStatUI
    {
        public struct Row
        {
            public string Label, Value, About;
        }

        static string Pc(float v) => v.ToString("0.#") + "%";

        public static List<Row> Attack(Player p)
        {
            var s = CharStats.Of(p);
            return new List<Row>
            {
                new Row { Label = "Physical Attack", Value = s.AtkMin + " - " + s.AtkMax, About = "The blows of the weapon and of physical skills. STR raises it." + (s.PhysDmg > 0f ? "\nPhysical damage +" + Pc(s.PhysDmg) + " on top." : "") },
                new Row { Label = "Magical Attack", Value = s.MAtkMin + " - " + s.MAtkMax, About = "The strength of element skills. INT raises it." + (s.MagDmg > 0f ? "\nMagical damage +" + Pc(s.MagDmg) + " on top." : "") },
                new Row { Label = "Critical Rate", Value = Pc(s.Crit * 100f), About = "The chance of a critical hit, which does x" + s.CritDmg.ToString("0.00") + " damage." },
                new Row { Label = "Attack Speed", Value = (1f / (CharStats.BaseAttackEvery / (1f + s.AtkSpeed / 100f))).ToString("0.00") + " /s", About = "Blows a second with the weapon" + (s.AtkSpeed != 0f ? " (" + (s.AtkSpeed > 0f ? "+" : "") + Pc(s.AtkSpeed) + ")." : ".") },
                new Row { Label = "Hit Rate", Value = s.Hit.ToString(), About = "Set against the enemy's parry: the higher, the fewer blows miss." },
                new Row { Label = "Physical Penetration", Value = Pc(s.PhysPen), About = "The share of the enemy's physical defence your blows ignore." },
                new Row { Label = "Magical Penetration", Value = Pc(s.MagPen), About = "The share of the enemy's magical defence your skills ignore." },
            };
        }

        public static List<Row> Defense(Player p)
        {
            var s = CharStats.Of(p);
            return new List<Row>
            {
                new Row { Label = "Physical Defense", Value = s.Def.ToString(), About = "Taken from physical blows. STR and armour raise it." },
                new Row { Label = "Magical Defense", Value = s.MDef.ToString(), About = "Taken from the elemental part of blows. INT and armour raise it." },
                new Row { Label = "Block Rate", Value = Pc(s.Block), About = Items.Worn.ContainsKey("shield") ? "The chance the shield halves a blow." : "Nothing blocks without a shield on the arm." },
                new Row { Label = "Parry Rate", Value = s.Parry.ToString(), About = "Set against the enemy's hit: the higher, the more blows are turned aside." },
                new Row { Label = "Evasion", Value = Pc(s.Evade), About = "The chance a blow misses you altogether." },
                new Row { Label = "Fire Resistance", Value = Pc(s.Resist("fire")), About = "Taken from fire damage (at most " + CharStats.ResCap + "%)." },
                new Row { Label = "Cold Resistance", Value = Pc(s.Resist("cold")), About = "Taken from cold damage (at most " + CharStats.ResCap + "%)." },
                new Row { Label = "Lightning Resistance", Value = Pc(s.Resist("lightning")), About = "Taken from lightning damage (at most " + CharStats.ResCap + "%)." },
                new Row { Label = "Poison Resistance", Value = Pc(s.Resist("poison")), About = "Taken from poison damage (at most " + CharStats.ResCap + "%)." },
            };
        }

        public static List<Row> Vitality(Player p)
        {
            var s = CharStats.Of(p);
            return new List<Row>
            {
                new Row { Label = "Max HP", Value = s.MaxHp.ToString(), About = "STR and armour raise it." },
                new Row { Label = "Current HP", Value = p.Hp.ToString(), About = "" },
                new Row { Label = "Max MP", Value = s.MaxMp.ToString(), About = "INT raises it." },
                new Row { Label = "Current MP", Value = p.Mp.ToString(), About = "" },
                new Row { Label = "HP Regeneration", Value = CharStats.HpPerSecond(s, true).ToString("0.#") + " /s", About = "At rest (no blow given or taken for six seconds). In a fight: " + CharStats.HpPerSecond(s, false).ToString("0.##") + " a second." },
                new Row { Label = "MP Regeneration", Value = CharStats.MpPerSecond(s, true).ToString("0.#") + " /s", About = "At rest. In a fight: " + CharStats.MpPerSecond(s, false).ToString("0.##") + " a second." },
            };
        }

        public static List<Row> Movement(Player p)
        {
            var s = CharStats.Of(p);
            return new List<Row>
            {
                new Row { Label = "Movement Speed", Value = p.MoveSpeed.ToString("0.0") + " m/s", About = "On foot or in the saddle, with what is worn." },
                new Row { Label = "Attack Range", Value = s.Range.ToString("0.0") + " m", About = "How far the weapon reaches." },
                new Row { Label = "Cast Speed", Value = (s.CastSpeed >= 0f ? "+" : "") + Pc(s.CastSpeed), About = "Shortens the time a skill is readied." },
            };
        }

        /// <summary>A heading and its rows; the height it took.</summary>
        public static float Group(Rect r, string title, Color accent, List<Row> rows, float rowH = 20f)
        {
            UiKit.Section(new Rect(r.x, r.y, r.width, 24f), title, accent);
            float y = r.y + 26f;
            for (int i = 0; i < rows.Count; i++)
            {
                var line = new Rect(r.x, y, r.width, rowH);
                bool over = UiKit.Over(line);
                if (i % 2 == 1 || over) UiKit.Box(line, new Color(1f, 1f, 1f, over ? 0.08f : 0.03f), 3f);
                UiKit.Text(new Rect(r.x + 8f, y, r.width - 16f, rowH), rows[i].Label, UiKit.Small, UiKit.Dim);
                UiKit.Text(new Rect(r.x + 8f, y, r.width - 16f, rowH), rows[i].Value, UiKit.RightSmall, Color.white);
                if (over && rows[i].About != "") SkillTooltipController.AskText(rows[i].Label + ": " + rows[i].Value + "\n" + rows[i].About);
                y += rowH;
            }
            return y - r.y;
        }

        /// <summary>Who the character is: name, level, experience, build, mastery and the points waiting.</summary>
        public static void Header(Player p, Rect r)
        {
            UiKit.Inset(r);
            float x = r.x + 12f, wide = r.width - 24f;
            UiKit.Text(new Rect(x, r.y + 6f, wide, 26f), p.Title, UiKit.Head, UiKit.GoldHi);
            UiKit.Text(new Rect(x, r.y + 6f, wide, 26f), "Level " + p.Level, UiKit.Right, Color.white);
            float need = Mathf.Max(1, p.Stat("expNext"));
            bool top = p.Level >= p.MaxLevel;
            UiKit.Meter(new Rect(x, r.y + 36f, wide, 14f), top ? 1f : p.Exp / need, new Color(0.8f, 0.62f, 0.16f));
            UiKit.Text(new Rect(x, r.y + 33f, wide, 20f), top ? "EXP  MAX" : "EXP  " + p.Exp.ToString("N0") + " / " + ((int)need).ToString("N0") + "   (" + (100f * p.Exp / need).ToString("0.0") + "%)", UiKit.CentreSmall, Color.white);
            var b = Skills.BuildOf(Skills.Build);
            var m = Skills.Main;
            float half = wide * 0.5f, y = r.y + 56f;
            void Pair(float px, float py, string label, string value, Color c)
            {
                UiKit.Text(new Rect(px, py, half - 8f, 20f), label, UiKit.Small, UiKit.Dim);
                UiKit.Text(new Rect(px, py, half - 8f, 20f), value, UiKit.RightSmall, c);
            }
            Pair(x, y, "Current Build", b != null ? b.Name + "  (" + b.Stat + ")" : "no weapon in hand", b != null ? Color.Lerp(b.Arm.Colour, Color.white, 0.25f) : UiKit.Dim);
            Pair(x + half + 8f, y, "Current Mastery", m != null ? m.Name + "  Lv " + Skills.MasteryLevel(m.Id) : "none yet", m != null ? m.Colour : UiKit.Dim);
            int sp = CharStats.Free(p.Level);
            Pair(x, y + 22f, "Available Stat Points", sp.ToString(), sp > 0 ? UiKit.Orange : Color.white);
            Pair(x + half + 8f, y + 22f, "Available Skill Points", Skills.Sp.ToString(), Skills.Sp > 0 ? UiKit.Orange : Color.white);
        }
    }
}
