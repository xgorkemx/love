using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>Every number of the character at one moment (what the Character window shows and combat uses).</summary>
    public class StatSheet
    {
        public int Level, Str, Int, Dex, Vit, StrBase, IntBase, StrAlloc, IntAlloc;
        public int Atk, MAtk, MaxHp, MaxMp, Hit, Parry, Def, MDef;
        public float Crit, CritDmg, PhysDmg, MagDmg, AtkSpeed, CastSpeed, Speed, Range;
        public float Block, Evade, PhysPen, MagPen, HpRegen, MpRegen;
        /// <summary>The weapon in the hand: seconds between plain blows, and what a plain blow is worth (times the attack).</summary>
        public float Every = CharStats.BaseAttackEvery, BlowMult = 1f;
        /// <summary>Whether the weapon's blows are counted from magical attack (a jian, a spear).</summary>
        public bool Magical;
        public readonly Dictionary<string, float> ElemDmg = new Dictionary<string, float>();
        public readonly Dictionary<string, float> Res = new Dictionary<string, float>();
        public int AtkMin => CharStats.R(Atk * (1f - CharStats.Spread));
        public int AtkMax => CharStats.R(Atk * (1f + CharStats.Spread));
        public int MAtkMin => CharStats.R(MAtk * (1f - CharStats.Spread));
        public int MAtkMax => CharStats.R(MAtk * (1f + CharStats.Spread));
        public float Elem(string el) => el != null && ElemDmg.TryGetValue(el, out float v) ? v : 0f;
        public float Resist(string el) => el != null && Res.TryGetValue(el, out float v) ? v : 0f;
    }

    /// <summary>
    /// THE character statistics (pc/scripts/logic/character_stats.gd, the same
    /// constants and formulas): the Character window, combat, the skills and
    /// the bars all read the sheet computed here, from the class's base
    /// attributes (+1 STR and +1 INT a level), the STR and INT points the
    /// player has placed, what is worn, the passive skills and what is cast
    /// on the character.
    ///
    /// STR feeds life, physical attack, physical damage %, critical damage and
    /// physical defence. INT feeds mana, magical attack, magical damage %,
    /// elemental damage % and magical defence.
    /// </summary>
    public static class CharStats
    {
        public const int PointsPerLevel = 3;
        public const float StrHp = 5f, StrAtk = 2.2f, StrAtkArcher = 0.9f, StrPhysDmg = 0.08f, StrCritDmg = 0.0015f, StrDef = 0.5f;
        public const float IntMp = 10f, IntMAtk = 2.3f, IntMagDmg = 0.08f, IntElemDmg = 0.05f, IntMDef = 1.2f;
        public const float CritMult = 1.75f, CritMultMax = 2.5f, Spread = 0.1f;
        public const float BaseAttackEvery = 1.25f, BaseRange = 2.4f, ResCap = 75f;

        /// <summary>The points the player has placed (saved with the character).</summary>
        public static int Str, Int;
        /// <summary>Raised whenever something the sheet is made of changes outside the equipment (points, skills, buffs).</summary>
        public static int Version;

        static readonly Dictionary<string, int[]> Base = new Dictionary<string, int[]>
        {
            // STR, INT, DEX, VIT (Game.ARCHETYPES)
            { "eastern", new[] { 16, 9, 12, 15 } }, { "western", new[] { 17, 8, 9, 18 } }, { "archer", new[] { 10, 11, 19, 11 } },
        };

        /// <summary>Rounding as the Godot client rounds (a half goes up), so the sheet equals its level table.</summary>
        public static int R(float x) => Mathf.FloorToInt(x + 0.5f);

        public static int Earned(int level) => (Mathf.Max(1, level) - 1) * PointsPerLevel;
        public static int Spent => Str + Int;
        public static int Free(int level) => Mathf.Max(0, Earned(level) - Spent);

        /// <summary>Place points. Returns "" or why it cannot be done.</summary>
        public static string Allocate(Player p, int str, int intel)
        {
            if (str < 0 || intel < 0 || str + intel <= 0) return "Nothing to add.";
            if (str + intel > Free(p.Level)) return "Not enough stat points.";
            float hp = p.Hp / (float)Mathf.Max(1, p.Stat("maxHP")), mp = p.Mp / (float)Mathf.Max(1, p.Stat("maxMP"));
            Str += str;
            Int += intel;
            Version++;
            // life and mana keep their share of the new tops, so placing points is not a free potion
            p.Hp = Mathf.Max(1, Mathf.RoundToInt(p.Stat("maxHP") * hp));
            p.Mp = Mathf.RoundToInt(p.Stat("maxMP") * mp);
            return "";
        }

        public static int ResetPrice(int level) => 150 * level;

        /// <summary>Take every placed point back, for gold (the game's economy decides the price).</summary>
        public static string Reset(Player p)
        {
            if (Spent == 0) return "No points are placed.";
            if (p.Busy) return "Not now.";
            int price = ResetPrice(p.Level);
            if (p.Gold < price) return "Not enough gold (need " + Economy.Fmt(price) + ").";
            p.Gold -= price;
            Str = Int = 0;
            Version++;
            p.EquipmentChanged();
            return "";
        }

        /// <summary>After reading a file: no more points than the level has earned.</summary>
        public static void Clamp(int level)
        {
            Str = Mathf.Max(0, Str);
            Int = Mathf.Max(0, Int);
            if (Spent > Earned(level)) Str = Int = 0;
            Version++;
        }

        // ------------------------------------------------------------ the sheet

        static StatSheet cached;
        static int keyLevel = -1, keyItems = -1, keyVersion = -1, keyBuffs = -1;
        static bool keyFree = true;
        static string keyArch = "";
        static readonly Dictionary<string, float> mods = new Dictionary<string, float>();

        /// <summary>The sheet as it is now (cached until something changes).</summary>
        public static StatSheet Of(Player p)
        {
            if (cached != null && keyLevel == p.Level && keyItems == Items.Version && keyVersion == Version && keyBuffs == p.BuffVersion && keyArch == Items.Arch && keyFree == Arms.Free) return cached;
            keyFree = Arms.Free;
            keyLevel = p.Level;
            keyItems = Items.Version;
            keyVersion = Version;
            keyBuffs = p.BuffVersion;
            keyArch = Items.Arch;
            cached = Compute(p, 0, 0);
            return cached;
        }

        /// <summary>Percent modifiers of the passive skills, the build and what is cast on the character, merged once.</summary>
        public static Dictionary<string, float> Mods(Player p)
        {
            mods.Clear();
            Skills.PassiveMods(mods);
            Items.SetMods(mods);          // two, four and six pieces of one Constantinople set
            foreach (var b in p.Buffs)
                if (b.Mods != null)
                    foreach (var kv in b.Mods) mods[kv.Key] = (mods.TryGetValue(kv.Key, out float v) ? v : 0f) + kv.Value;
            return mods;
        }

        /// <summary>The sheet with `addStr` and `addInt` more points placed (the preview of the + buttons).</summary>
        public static StatSheet Compute(Player p, int addStr, int addInt)
        {
            var m = Mods(p);
            float Pm(string k) => m.TryGetValue(k, out float v) ? v / 100f : 0f;
            float Mv(string k) => m.TryGetValue(k, out float v) ? v : 0f;
            float BuffSum(System.Func<Player.Buff, float> f)
            {
                float n = 0f;
                for (int i = 0; i < p.Buffs.Count; i++) n += f(p.Buffs[i]);
                return n;
            }
            int[] a = Base.TryGetValue(Items.Arch, out var found) ? found : Base["eastern"];
            int L = Mathf.Clamp(p.Level, 1, p.MaxLevel), grow = L - 1;
            var s = new StatSheet { Level = L };
            s.StrBase = a[0] + grow;
            s.IntBase = a[1] + grow;
            s.StrAlloc = Str + addStr;
            s.IntAlloc = Int + addInt;
            s.Str = s.StrBase + s.StrAlloc + R(Items.Bonus("str"));
            s.Int = s.IntBase + s.IntAlloc + R(Items.Bonus("int"));
            s.Dex = a[2] + Mathf.FloorToInt(grow * 0.5f);
            s.Vit = a[3] + Mathf.FloorToInt(grow * 0.5f);
            bool archer = Items.Arch == "archer";
            float eqAtk = Items.Bonus("atk");
            // the weapon in the hand: a jian and a spear are guided by inner force, so their own attack
            // goes whole into magical attack; the others' goes whole into physical attack
            var arm = Arms.Held;
            bool inner = arm != null && arm.Magic;
            float toAtk = inner ? 0.6f : 1f, toMAtk = inner ? 1f : 0.6f;
            s.Magical = inner;

            float atkBase = archer ? s.Dex * 1.4f + s.Str * StrAtkArcher : s.Str * StrAtk;
            s.Atk = R((atkBase + L * 3 + eqAtk * toAtk) * (1f + BuffSum(b => b.Atk) + Pm("atk")));
            s.MAtk = R((s.Int * IntMAtk + L * 3 + eqAtk * toMAtk + Items.Bonus("matk")) * (1f + (inner ? BuffSum(b => b.Atk) : 0f) + Pm("matk")));
            s.MaxHp = R((80 + s.Vit * 12 + L * 22 + s.Str * StrHp + Items.Bonus("hp")) * (1f + Pm("hp")));
            s.MaxMp = R((40 + s.Int * IntMp + L * 12 + Items.Bonus("mp")) * (1f + Pm("mp")));
            s.Hit = R((s.Dex * 2 + L + Items.Bonus("hit")) * (1f + Pm("hit")));
            s.Parry = R((s.Dex * 1.5f + L + Items.Bonus("parry")) * (1f + Pm("parry")));
            s.Crit = Mathf.Min(0.6f, Mathf.Min(0.5f, 0.05f + s.Dex * 0.002f + Items.Bonus("crit") + BuffSum(b => b.Crit)) + Pm("crit"));
            s.CritDmg = Mathf.Min(CritMultMax, CritMult + s.Str * StrCritDmg);
            // Earth / Darkness stones on armour: % more physical / magical defence
            s.Def = R((s.Vit * 1.6f + s.Str * StrDef + L * 2 + Items.Bonus("def")) * (1f + BuffSum(b => b.Def) + Pm("def") + Items.Bonus("eres") / 100f));
            s.MDef = R((s.Int * IntMDef + L * 1.5f + Items.Bonus("mdef")) * (1f + Pm("mdef") + Items.Bonus("mres") / 100f));
            s.PhysDmg = Mv("phys_dmg") + s.Str * StrPhysDmg;
            s.MagDmg = Mv("mag_dmg") + s.Int * IntMagDmg;
            foreach (string el in Skills.Elements) s.ElemDmg[el] = Mv(el + "_dmg") + s.Int * IntElemDmg;
            // resistances: the armour's attribute stones (fire, ice, light), passives and wards
            s.Res["fire"] = Mathf.Min(ResCap, Items.Bonus("res_fire") + Mv("res_fire") + Mv("res_all"));
            s.Res["cold"] = Mathf.Min(ResCap, Items.Bonus("res_ice") + Mv("res_cold") + Mv("res_all"));
            s.Res["lightning"] = Mathf.Min(ResCap, Items.Bonus("res_light") + Mv("res_lightning") + Mv("res_all"));
            s.Res["poison"] = Mathf.Min(ResCap, Mv("res_poison") + Mv("res_all"));
            s.AtkSpeed = Mv("aspd");
            s.CastSpeed = Mv("cspd") + (arm != null ? arm.Cast : 0f);
            s.Speed = Items.Bonus("speed") + Pm("speed");
            s.Range = (arm != null ? arm.Range : BaseRange) * (1f + Pm("range"));
            s.Every = BaseAttackEvery * (arm != null ? arm.Every : 1f) / (1f + s.AtkSpeed / 100f);
            s.BlowMult = arm != null ? arm.Dmg : 1f;
            // a shield on the arm blocks; nothing blocks without one (and only a dao leaves an arm for it)
            bool shield = Items.Worn.ContainsKey("shield") && (arm == null || arm.Shield || !Arms.Free);
            s.Block = shield ? Mathf.Min(60f, 10f + Mv("block")) : 0f;
            s.Evade = Mathf.Min(40f, Mv("evade"));
            s.PhysPen = Mathf.Min(60f, Mv("ppen"));
            s.MagPen = Mathf.Min(60f, Mv("mpen"));
            s.HpRegen = Mv("hpregen");
            s.MpRegen = Mv("mpregen");
            return s;
        }

        /// <summary>Life a second: at rest (no blow for six seconds) and in a fight.</summary>
        public static float HpPerSecond(StatSheet s, bool resting) =>
            (resting ? Mathf.Max(1, s.MaxHp / 40) : 0f) * (1f + s.HpRegen / 100f) + (resting ? 0f : s.MaxHp * s.HpRegen / 100f * 0.004f);

        /// <summary>Mana a second: the trickle that never stops, and what rest adds.</summary>
        public static float MpPerSecond(StatSheet s, bool resting) =>
            (s.MaxMp * 0.008f + (resting ? Mathf.Max(1, s.MaxMp / 30) : 0f)) * (1f + s.MpRegen / 100f);

        /// <summary>
        /// What one more point of STR or INT would change: label, now, then
        /// (only the numbers that move).
        /// </summary>
        public static List<string[]> Preview(Player p, int addStr, int addInt)
        {
            var now = Of(p);
            var then = Compute(p, addStr, addInt);
            var o = new List<string[]>();
            void Row(string label, float x, float y, string fmt = "0")
            {
                if (Mathf.Abs(x - y) > 0.0001f) o.Add(new[] { label, x.ToString(fmt), y.ToString(fmt) });
            }
            Row("STR", now.Str, then.Str);
            Row("INT", now.Int, then.Int);
            Row("Max HP", now.MaxHp, then.MaxHp);
            Row("Max MP", now.MaxMp, then.MaxMp);
            Row("Physical Attack", now.Atk, then.Atk);
            Row("Physical damage %", now.PhysDmg, then.PhysDmg, "0.0");
            Row("Critical damage x", now.CritDmg, then.CritDmg, "0.000");
            Row("Physical Defense", now.Def, then.Def);
            Row("Magical Attack", now.MAtk, then.MAtk);
            Row("Magical damage %", now.MagDmg, then.MagDmg, "0.0");
            Row("Elemental damage %", now.Elem("fire"), then.Elem("fire"), "0.00");
            Row("Magical Defense", now.MDef, then.MDef);
            return o;
        }
    }
}
