using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>A percent modifier a passive skill or a buff gives: so much at level 1, so much more for each level after.</summary>
    public struct SkillMod
    {
        public string Stat;
        public float Amt, Up;
        public float At(int level) => Amt + Up * (Mathf.Max(1, level) - 1);
    }

    /// <summary>One skill: where it stands in its tree, what it costs, what it says and what it does.</summary>
    public class SkillDef
    {
        public string Id = "", Name = "", Path = "";    // Path: the mastery it belongs to
        public string Kind = "active";                  // active, buff, passive
        public string Act = "custom";                   // which of SkillActs' ways it works
        public string Element = "";                     // "" for a weapon's own skill
        public bool Magic;                              // damage from magical attack (else physical)
        public string Arm = "";                         // the weapon it needs in the hand ("sword", "jian", "spear", "bow", "long"); "" goes with any
        public string Style = "cut";                    // how the weapon is swung: cut, alt, sweep, over, thrust, spin
        public float Arc = 150f;                        // the width of a sweep or a volley, in degrees
        public int Req = 1;                             // mastery level for its first level; each further level asks one more
        public int Row, Col;                            // its place in the tree
        public string[] Pre = new string[0];            // skills that must be known first
        public float Mp, Cd, Cast, Range, Radius;
        public bool NeedsTarget;
        public float Power, PowerUp;                    // damage, times the attack, at level 1 and for each level after
        public int Hits = 1;
        public bool Grasp;                              // an imbue of the weapon hand: what it adds is a share of the blow itself
        public string Rider = "";                       // burn, poison, bleed, slow, stun, weaken, sunder, push, leech, mana
        public float Amt, AmtUp;                        // the rider's size (or the size of a hand-written skill's effect)
        public float Dur, DurUp;                        // how long what is cast on the character lasts
        public float RDur, RDurUp;                      // how long the rider lasts on an enemy
        public readonly List<SkillMod> Mods = new List<SkillMod>();
        public string Blurb = "";                       // what it is, in a sentence without numbers
        public Func<int, string> Text;                  // hand-written skills: the whole description at a level
        public Func<Player, Monster, int, IEnumerator> Run;

        public float PowerAt(int level) => Power + PowerUp * (Mathf.Max(1, level) - 1);
        public float AmtAt(int level) => Amt + AmtUp * (Mathf.Max(1, level) - 1);
        public float DurAt(int level) => Dur + DurUp * (Mathf.Max(1, level) - 1);
        public float RDurAt(int level) => RDur + RDurUp * (Mathf.Max(1, level) - 1);

        // ---- the builder's small words
        public SkillDef At(int row, int col, params string[] pre) { Row = row; Col = col; Pre = pre; return this; }
        public SkillDef Dmg(float power, float up, int hits = 1) { Power = power; PowerUp = up; Hits = hits; return this; }
        public SkillDef Rid(string rider, float amt, float up, float dur = 0f, float durUp = 0f) { Rider = rider; Amt = amt; AmtUp = up; RDur = dur; RDurUp = durUp; return this; }
        public SkillDef Lasts(float dur, float durUp = 0f) { Dur = dur; DurUp = durUp; return this; }
        public SkillDef Mod(string stat, float amt, float up) { Mods.Add(new SkillMod { Stat = stat, Amt = amt, Up = up }); return this; }
        public SkillDef Says(string blurb) { Blurb = blurb; return this; }
        public SkillDef Sw(string style, float arc = 150f) { Style = style; Arc = arc; return this; }
    }

    /// <summary>A mastery: a school of skills with its own level.</summary>
    public class MasteryDef
    {
        public string Id = "", Name = "", Tab = "", Kind = "element", Text = "";
        public string Arm = "";             // a weapon mastery: the weapon its skills need
        public Color Colour = Color.white;
    }

    /// <summary>A build: one of the five weapons a character may fight with (Arms holds what each does).</summary>
    public class BuildDef
    {
        public string Id = "", Name = "", Text = "";
        public ArmType Arm => Arms.Get(Id);
        public string Stat => Arm != null ? Arm.Stat : "STR";
    }

    /// <summary>
    /// Masteries and skills: fourteen masteries (one for each of the five
    /// weapons, and nine elements that go with any of them), each with a
    /// level and a tree of skills. Skill points come with levels and kills;
    /// they raise masteries and skills. A mastery cannot pass the character's
    /// level, and all masteries together cannot pass three times it, so a
    /// character chooses what to be. The build is the weapon in the hand: a
    /// weapon mastery's skills need that weapon, and its passives work only
    /// while it is held.
    /// </summary>
    public static class Skills
    {
        public const int MaxRank = 20, BarSize = 10, MasteryCap = 60, StartSp = 60, MasteryTotalPerLevel = 3;
        /// <summary>The first ten levels of a skill ask one mastery level each; every level after them asks three.</summary>
        public const int QuickRanks = 10, SlowStep = 3;
        public const float GlobalWait = 0.5f;
        public static readonly string[] Elements = { "fire", "cold", "lightning", "force", "poison", "shadow", "blood", "spirit", "dragon" };
        public static readonly List<SkillDef> All = new List<SkillDef>();
        public static readonly List<MasteryDef> Masteries = new List<MasteryDef>();
        public static readonly List<BuildDef> Builds = new List<BuildDef>();
        /// <summary>Skill levels and mastery levels (saved with the character).</summary>
        public static readonly Dictionary<string, int> Rank = new Dictionary<string, int>();
        public static readonly Dictionary<string, int> Mastery = new Dictionary<string, int>();
        public static readonly string[] Bar = new string[BarSize];
        public static int Sp = StartSp;
        /// <summary>The build is the weapon in the hand ("" with none).</summary>
        public static string Build => Arms.HeldId;
        public static float GlobalReady;
        static readonly Dictionary<string, SkillDef> byId = new Dictionary<string, SkillDef>();
        static readonly Dictionary<string, MasteryDef> masteryById = new Dictionary<string, MasteryDef>();
        static readonly Dictionary<string, float> readyAt = new Dictionary<string, float>();
        static readonly Dictionary<string, float> usedAt = new Dictionary<string, float>();

        public static readonly Color Steel = new Color(1f, 0.93f, 0.8f), Blood = new Color(1f, 0.25f, 0.2f), Petal = new Color(1f, 0.6f, 0.75f);
        public static readonly Color Spark = new Color(0.55f, 0.75f, 1f), Frost = new Color(0.6f, 0.95f, 1f), Flame = new Color(1f, 0.55f, 0.18f);
        public static readonly Color Gold = new Color(1f, 0.85f, 0.4f), Leaf = new Color(0.5f, 1f, 0.6f), Thorn = new Color(0.75f, 1f, 0.45f);
        public static readonly Color Venom = new Color(0.55f, 0.95f, 0.3f), Dusk = new Color(0.72f, 0.52f, 1f), Stone = new Color(0.95f, 0.9f, 0.72f);
        public static readonly Color Soul = new Color(0.7f, 1f, 0.95f), Wyrm = new Color(1f, 0.72f, 0.28f), Crimson = new Color(0.95f, 0.22f, 0.3f);

        public static SkillDef Get(string id) => id != null && byId.TryGetValue(id, out var d) ? d : null;
        public static MasteryDef MasteryOf(string id) => id != null && masteryById.TryGetValue(id, out var m) ? m : null;
        public static BuildDef BuildOf(string id) => Builds.Find(b => b.Id == id);
        public static int RankOf(string id) => id != null && Rank.TryGetValue(id, out int r) ? r : 0;
        public static int MasteryLevel(string id) => id != null && Mastery.TryGetValue(id, out int r) ? r : 0;
        public static Color Colour(SkillDef d) => d == null ? Gold : (d.Element != "" ? ElementColour(d.Element) : (MasteryOf(d.Path)?.Colour ?? Gold));

        public static Color ElementColour(string el)
        {
            switch (el)
            {
                case "fire": return Flame;
                case "cold": return Frost;
                case "lightning": return Spark;
                case "force": return Stone;
                case "poison": return Venom;
                case "shadow": return Dusk;
                case "blood": return Crimson;
                case "spirit": return Soul;
                case "dragon": return Wyrm;
            }
            return Steel;
        }

        public static string ElementName(string el) => el == "" ? "Physical" : char.ToUpperInvariant(el[0]) + el.Substring(1);

        public static List<SkillDef> Of(string mastery)
        {
            var o = new List<SkillDef>();
            foreach (var d in All)
                if (d.Path == mastery) o.Add(d);
            return o;
        }

        // ------------------------------------------------------------ skill points

        public static int SpForLevel(int level) => 30 + 15 * level;
        public static int SpForKill(int exp) => Mathf.Max(1, Mathf.RoundToInt(exp / 30f));

        /// <summary>The points a character has had from its levels alone (kills add to them).</summary>
        public static int SpFromLevels(int level)
        {
            int n = StartSp;
            for (int l = 2; l <= level; l++) n += SpForLevel(l);
            return n;
        }

        public static int MasteryCost(int from) => 20 + 8 * from;

        /// <summary>The price of a level of a skill (`level` is the one being bought).</summary>
        public static int SpCost(SkillDef d, int level) => Mathf.CeilToInt((5 + 2 * d.Req) * (1f + 0.35f * (level - 1)) - 0.0001f);

        /// <summary>Every point spent so far, on masteries and on skills.</summary>
        public static int Spent
        {
            get
            {
                int n = 0;
                foreach (var kv in Mastery)
                    for (int i = 0; i < kv.Value; i++) n += MasteryCost(i);
                foreach (var kv in Rank)
                {
                    var d = Get(kv.Key);
                    if (d == null) continue;
                    for (int i = 1; i <= kv.Value; i++) n += SpCost(d, i);
                }
                return n;
            }
        }

        public static void GainSp(int n)
        {
            if (n > 0) Sp += n;
        }

        // ------------------------------------------------------------ masteries

        public static int MasteryTotal
        {
            get
            {
                int n = 0;
                foreach (var kv in Mastery) n += kv.Value;
                return n;
            }
        }

        public static int MasteryRoom(int level) => Mathf.Max(0, level * MasteryTotalPerLevel - MasteryTotal);

        /// <summary>Why a mastery cannot be raised now, or "".</summary>
        public static string CanRaise(MasteryDef m, int level)
        {
            int ml = MasteryLevel(m.Id);
            if (ml >= MasteryCap) return "Already at the highest level.";
            if (ml >= level) return "A mastery cannot pass your level (" + level + ").";
            if (MasteryRoom(level) <= 0) return "All masteries together cannot pass " + level * MasteryTotalPerLevel + " at level " + level + ".";
            if (Sp < MasteryCost(ml)) return "Not enough skill points (need " + MasteryCost(ml) + ", have " + Sp + ").";
            return "";
        }

        public static bool Raise(MasteryDef m, Player p)
        {
            if (m == null || CanRaise(m, p.Level) != "") return false;
            int ml = MasteryLevel(m.Id);
            Sp -= MasteryCost(ml);
            Mastery[m.Id] = ml + 1;
            CharStats.Version++;
            return true;
        }

        /// <summary>The highest mastery (what the Character window calls the current one), or null.</summary>
        public static MasteryDef Main
        {
            get
            {
                MasteryDef best = null;
                int top = 0;
                foreach (var m in Masteries)
                    if (MasteryLevel(m.Id) > top)
                    {
                        top = MasteryLevel(m.Id);
                        best = m;
                    }
                return best;
            }
        }

        /// <summary>Skills of a mastery the character knows, and those its level would allow.</summary>
        public static void Counts(string mastery, out int known, out int open, out int all)
        {
            known = open = all = 0;
            int ml = MasteryLevel(mastery);
            foreach (var d in All)
            {
                if (d.Path != mastery) continue;
                all++;
                if (RankOf(d.Id) > 0) known++;
                if (ml >= d.Req) open++;
            }
        }

        // ------------------------------------------------------------ skills

        /// <summary>The mastery level a level of a skill asks for.</summary>
        public static int ReqMastery(SkillDef d, int level)
        {
            level = Mathf.Max(1, level);
            return level <= QuickRanks ? d.Req + level - 1 : d.Req + QuickRanks - 1 + (level - QuickRanks) * SlowStep;
        }

        /// <summary>
        /// The highest level a skill can ever reach: twenty, or as far as a
        /// mastery of sixty carries it. (The burning hand stops at ten, where
        /// its blow is three times a plain one.)
        /// </summary>
        public static int TopRank(SkillDef d)
        {
            int top = d.Grasp ? QuickRanks : MaxRank;
            while (top > 1 && ReqMastery(d, top) > MasteryCap) top--;
            return top;
        }

        /// <summary>Why the next level of a skill cannot be learned now, or "".</summary>
        public static string CanLearn(SkillDef d, int level)
        {
            int r = RankOf(d.Id);
            if (r >= TopRank(d)) return "Already at the highest level.";
            var m = MasteryOf(d.Path);
            int need = ReqMastery(d, r + 1);
            if (MasteryLevel(d.Path) < need) return "Requires " + (m != null ? m.Name : d.Path) + " level " + need + ".";
            foreach (string pre in d.Pre)
                if (RankOf(pre) <= 0) return "Requires " + (Get(pre)?.Name ?? pre) + " first.";
            int cost = SpCost(d, r + 1);
            if (Sp < cost) return "Not enough skill points (need " + cost + ", have " + Sp + ").";
            return "";
        }

        /// <summary>0: locked, 1: can be learned now, 2: known.</summary>
        public static int State(SkillDef d, int level) => RankOf(d.Id) > 0 ? 2 : (CanLearn(d, level) == "" ? 1 : 0);

        public static bool Learn(SkillDef d, Player p)
        {
            if (d == null || CanLearn(d, p.Level) != "") return false;
            int r = RankOf(d.Id) + 1;
            Sp -= SpCost(d, r);
            Rank[d.Id] = r;
            if (r == 1 && d.Kind != "passive" && Array.IndexOf(Bar, d.Id) < 0)
            {
                int free = Array.IndexOf(Bar, null);
                if (free >= 0) Bar[free] = d.Id;
            }
            CharStats.Version++;
            p.EquipmentChanged();
            return true;
        }

        public static int ResetPrice(int level) => 200 * level;

        /// <summary>Give every point back, masteries and skills, for gold.</summary>
        public static string Reset(Player p)
        {
            int spent = Spent;
            if (spent == 0) return "No points are spent.";
            if (p.Busy) return "Not now.";
            int price = ResetPrice(p.Level);
            if (p.Gold < price) return "Not enough gold (need " + Economy.Fmt(price) + ").";
            p.Gold -= price;
            Sp += spent;
            Rank.Clear();
            Mastery.Clear();
            for (int i = 0; i < BarSize; i++) Bar[i] = null;
            p.ClearBuffs();
            CharStats.Version++;
            p.EquipmentChanged();
            return "";
        }

        /// <summary>A character that has never spent anything: the starting points of its level.</summary>
        public static void Fresh(int level)
        {
            Rank.Clear();
            Mastery.Clear();
            for (int i = 0; i < BarSize; i++) Bar[i] = null;
            Sp = SpFromLevels(level);
            CharStats.Version++;
        }

        // ------------------------------------------------------------ builds

        /// <summary>Take up a build: its weapon comes out of the bag into the hand. Changing costs nothing but the weapon.</summary>
        public static string SetBuild(Player p, string id)
        {
            if (BuildOf(id) == null) return "No such build.";
            string why = Arms.TakeUp(p, id);
            if (why == "") CharStats.Version++;
            return why;
        }

        /// <summary>What a build's weapon does, in a line for its card.</summary>
        public static string BuildGift(BuildDef b)
        {
            var t = b.Arm;
            if (t == null) return "";
            string s = "A blow every " + (CharStats.BaseAttackEvery * t.Every).ToString("0.##") + " s for " + Mathf.RoundToInt(t.Dmg * 100f) + "% of " + t.StatName + ", reach " + t.Range.ToString("0.#") + " m";
            if (t.Cast > 0f) s += ", +" + t.Cast.ToString("0") + "% cast speed";
            if (t.Shield) s += ", the shield blocks";
            return s + ".";
        }

        /// <summary>What ten points of a stat do for a build (the answer to "STR or INT?").</summary>
        public static string BuildAdvice(BuildDef b)
        {
            var t = b.Arm;
            if (t == null) return "";
            return t.Magic
                ? "INT build. Each point of INT: +" + CharStats.IntMAtk.ToString("0.#") + " magical attack, +" + CharStats.IntMagDmg.ToString("0.##") + "% magical damage, +" + CharStats.IntMp.ToString("0") + " mana. STR adds life and defence only."
                : "STR build. Each point of STR: +" + CharStats.StrAtk.ToString("0.#") + " physical attack, +" + CharStats.StrPhysDmg.ToString("0.##") + "% physical damage, +" + CharStats.StrHp.ToString("0") + " life. INT adds mana and the elements only.";
        }

        /// <summary>The percent modifiers of every passive skill known, added into `into` (a weapon's passives only while it is held).</summary>
        public static void PassiveMods(Dictionary<string, float> into)
        {
            void Add(string k, float v) => into[k] = (into.TryGetValue(k, out float old) ? old : 0f) + v;
            foreach (var kv in Rank)
            {
                var d = Get(kv.Key);
                if (d == null || d.Kind != "passive" || kv.Value <= 0 || !Arms.Fits(d)) continue;
                foreach (var m in d.Mods) Add(m.Stat, m.At(kv.Value));
            }
        }

        // ------------------------------------------------------------ casting

        public static int Cost(SkillDef d, int rank, int level)
        {
            float c = d.Mp * (1f + 0.12f * (Mathf.Max(1, rank) - 1)) * (1f + 0.035f * (level - 1));
            return Mathf.RoundToInt(c);
        }

        public static float WaitLeft(string id) => readyAt.TryGetValue(id, out float t) ? Mathf.Max(0f, t - Time.time) : 0f;
        /// <summary>Seconds since a skill was last used (the bar lights its slot for a moment).</summary>
        public static float SinceUsed(string id) => id != null && usedAt.TryGetValue(id, out float t) ? Time.time - t : 999f;
        public static void StartWait(SkillDef d)
        {
            readyAt[d.Id] = Time.time + d.Cd;
            usedAt[d.Id] = Time.time;
        }

        public static void ClearWaits()
        {
            readyAt.Clear();
            usedAt.Clear();
            GlobalReady = 0f;
        }

        /// <summary>Living monsters whose bodies reach into a circle.</summary>
        public static List<Monster> Near(Vector3 pos, float radius)
        {
            var o = new List<Monster>();
            foreach (var m in Monster.All)
            {
                if (!m.Alive) continue;
                Vector3 d = m.transform.position - pos;
                d.y = 0f;
                if (d.magnitude <= radius + m.Radius) o.Add(m);
            }
            return o;
        }

        public static List<Monster> Cone(Player p, float radius, float degrees)
        {
            var o = new List<Monster>();
            foreach (var m in Near(p.transform.position, radius))
            {
                Vector3 d = m.transform.position - p.transform.position;
                d.y = 0f;
                if (d.magnitude < 1.2f || Vector3.Angle(p.transform.forward, d) <= degrees * 0.5f) o.Add(m);
            }
            return o;
        }

        // ------------------------------------------------------------ what a skill says

        static string Pct(float x) => Mathf.RoundToInt(x * 100f) + "%";
        static string Sec(float x) => x.ToString("0.#") + " s";

        static readonly Dictionary<string, string> ModLabel = new Dictionary<string, string>
        {
            { "atk", "physical attack" }, { "matk", "magical attack" }, { "def", "physical defence" }, { "mdef", "magical defence" },
            { "hp", "life" }, { "mp", "mana" }, { "crit", "critical rate" }, { "speed", "movement speed" }, { "aspd", "attack speed" },
            { "cspd", "cast speed" }, { "phys_dmg", "physical damage" }, { "mag_dmg", "magical damage" }, { "hit", "hit rate" }, { "parry", "parry" },
            { "evade", "evasion" }, { "block", "block rate" }, { "ppen", "physical penetration" }, { "mpen", "magical penetration" },
            { "hpregen", "life regeneration" }, { "mpregen", "mana regeneration" }, { "range", "attack range" },
            { "res_fire", "fire resistance" }, { "res_cold", "cold resistance" }, { "res_lightning", "lightning resistance" },
            { "res_poison", "poison resistance" }, { "res_all", "all resistances" },
        };

        public static string ModText(string stat)
        {
            if (ModLabel.TryGetValue(stat, out string s)) return s;
            return stat.EndsWith("_dmg") ? ElementName(stat.Substring(0, stat.Length - 4)).ToLowerInvariant() + " damage" : stat;
        }

        static string ModLine(SkillMod m, int level)
        {
            float v = m.At(level);
            return (v >= 0f ? "+" : "") + v.ToString("0.#") + "% " + ModText(m.Stat);
        }

        /// <summary>Whether a skill's power is damage (a ward's is what it takes, a healing's what it gives back).</summary>
        public static bool DoesDamage(SkillDef d) => d.Power > 0f && d.Act != "ward" && d.Act != "heal" && d.Kind != "passive";

        /// <summary>The weapon a skill needs, as a line for its card ("" for the elements' skills).</summary>
        public static string ArmLine(SkillDef d)
        {
            var t = Arms.Get(d.Arm);
            return t == null ? "" : "Weapon: " + t.Weapon + (t.Shield ? " and shield" : "") + (Arms.HeldId == t.Id ? "" : "  (not in hand)");
        }

        /// <summary>The damage of a skill at a level, as it is said: "150% of magical attack" (or "" for one that does none).</summary>
        public static string DamageText(SkillDef d, int level)
        {
            if (!DoesDamage(d)) return "";
            string of = d.Magic ? "magical attack" : "physical attack";
            if (d.Grasp) return "+" + Pct(d.PowerAt(level)) + " of every blow (50 becomes " + Mathf.RoundToInt(50f * (1f + d.PowerAt(level))) + ")";
            if (d.Act == "imbue") return "+" + Pct(d.PowerAt(level)) + " of the weapon's attack on every blow";
            return Pct(d.PowerAt(level)) + " of " + of + (d.Hits > 1 ? "  x" + d.Hits : "");
        }

        /// <summary>The same in numbers, with the character's attack and bonuses as they are now.</summary>
        public static string DamageNumbers(SkillDef d, int level, Player p)
        {
            if (!DoesDamage(d)) return "";
            var s = CharStats.Of(p);
            if (d.Act == "imbue")
            {
                float add = (d.Grasp ? Arms.BlowAttack(s) : Arms.BaseAttack(s)) * d.PowerAt(level) * (1f + s.Elem(d.Element) / 100f);
                return "+" + Mathf.RoundToInt(add * (1f - CharStats.Spread)) + " - " + Mathf.RoundToInt(add * (1f + CharStats.Spread));
            }
            float one = d.Arm != "" && d.Arm == Arms.HeldId ? Arms.BlowAttack(s)
                : d.Magic ? s.MAtk * (1f + (s.MagDmg + s.Elem(d.Element)) / 100f) : s.Atk * (1f + s.PhysDmg / 100f);
            one *= d.PowerAt(level);
            return Mathf.RoundToInt(one * (1f - CharStats.Spread)) + " - " + Mathf.RoundToInt(one * (1f + CharStats.Spread)) + (d.Hits > 1 ? "  x" + d.Hits : "");
        }

        static string RiderLine(SkillDef d, int level)
        {
            float a = d.AmtAt(level), t = d.RDurAt(level);
            string of = d.Magic ? "magical attack" : "physical attack";
            switch (d.Rider)
            {
                case "burn": return "Burns for " + Pct(a) + " of " + of + " four times.";
                case "poison": return "Poisons for " + Pct(a) + " of " + of + " six times.";
                case "bleed": return "Bleeds for " + Pct(a) + " of " + of + " five times.";
                case "slow": return "Slows by " + Pct(a) + " for " + Sec(t) + ".";
                case "stun": return "Stuns for " + Sec(t) + ".";
                case "weaken": return "The enemy hits " + Pct(a) + " weaker for " + Sec(t) + ".";
                case "sunder": return "The enemy's defence falls by " + Pct(a) + " for " + Sec(t) + ".";
                case "push": return "Throws the enemy back " + a.ToString("0.#") + " m.";
                case "leech": return "Returns " + Pct(a) + " of the damage as life.";
                case "mana": return "Returns " + Pct(a) + " of the damage as mana.";
                case "reflect": return "Returns " + Pct(a) + " of every blow to the one who struck.";
                case "sure": return "Always a critical hit.";
            }
            return "";
        }

        /// <summary>What a skill does at a level, line by line.</summary>
        public static List<string> Lines(SkillDef d, int level)
        {
            var o = new List<string>();
            level = Mathf.Max(1, level);
            if (d.Text != null)
            {
                o.Add(d.Text(level));
                return o;
            }
            if (d.Blurb != "") o.Add(d.Blurb);
            switch (d.Act)
            {
                case "imbue":
                    if (d.Grasp)
                    {
                        o.Add("For " + Sec(d.DurAt(level)) + " the hand that holds the weapon burns with " + ElementName(d.Element).ToLowerInvariant() + ": every blow and weapon skill does " + Pct(d.PowerAt(level)) +
                              " more as " + ElementName(d.Element).ToLowerInvariant() + " damage (a blow of 50 becomes " + Mathf.RoundToInt(50f * (1f + d.PowerAt(level))) + ").");
                        break;
                    }
                    o.Add("For " + Sec(d.DurAt(level)) + " every blow adds " + Pct(d.PowerAt(level)) + " of your attack as " + ElementName(d.Element).ToLowerInvariant() + " damage.");
                    break;
                case "ward":
                    o.Add("For " + Sec(d.DurAt(level)) + " a ward takes blows worth up to " + Pct(d.PowerAt(level)) + " of your life.");
                    break;
                case "heal":
                    if (d.Power > 0f) o.Add("Restores " + Pct(d.PowerAt(level)) + " of your life at once.");
                    if (d.Amt > 0f) o.Add((d.Rider == "mana" ? "Restores " + Pct(d.AmtAt(level)) + " of your mana." : "Then " + Pct(d.AmtAt(level)) + " more each second for " + Sec(d.RDurAt(level)) + "."));
                    break;
                case "wline":
                case "bline":
                    o.Add("Damage: " + DamageText(d, level) + " to every enemy in a line of " + d.Range.ToString("0.#") + " m.");
                    break;
                case "wcone":
                    o.Add("Damage: " + DamageText(d, level) + " to every enemy in front within " + d.Radius.ToString("0.#") + " m.");
                    break;
                case "volley":
                    o.Add("An arrow for every enemy in front within " + d.Range.ToString("0.#") + " m: " + DamageText(d, level) + " each.");
                    break;
                case "wspin":
                    o.Add(d.Hits + " turns, each " + Pct(d.PowerAt(level)) + " of " + (d.Magic ? "magical" : "physical") + " attack to all within " + d.Radius.ToString("0.#") + " m.");
                    break;
                case "wleap":
                case "wslam":
                    o.Add("Damage: " + DamageText(d, level) + (d.Radius > 0f ? " to all within " + d.Radius.ToString("0.#") + " m of the enemy." : "."));
                    break;
                case "arain":
                case "rain":
                    o.Add(d.Hits + " falls, each " + Pct(d.PowerAt(level)) + " of " + (d.Magic ? "magical" : "physical") + " attack to all within " + d.Radius.ToString("0.#") + " m.");
                    break;
                case "chain":
                    o.Add(Pct(d.PowerAt(level)) + " of " + (d.Magic ? "magical" : "physical") + " attack, leaping on to " + SkillActs.Jumps(level) + " more enemies, a fifth weaker each time.");
                    break;
                case "step":
                    if (d.Power > 0f) o.Add("Arrive with a blow for " + DamageText(d, level) + ".");
                    break;
                case "passive":
                case "body":
                    break;
                default:
                    if (d.Power > 0f) o.Add("Damage: " + DamageText(d, level) + (d.Radius > 0f && !d.NeedsTarget ? " to all within " + d.Radius.ToString("0.#") + " m." : "."));
                    break;
            }
            if (d.Act != "heal")
            {
                string r = RiderLine(d, level);
                if (r != "" && d.Act == "imbue" && d.Rider != "leech" && d.Rider != "mana") r = "One blow in three: " + char.ToLowerInvariant(r[0]) + r.Substring(1);
                if (r != "") o.Add(r);
            }
            if (d.Act == "curse")
            {
                // a curse's second marks are kept in its list of modifiers
                foreach (var m in d.Mods)
                {
                    float v = m.At(level);
                    if (m.Stat == "sunder") o.Add("Its defence falls by " + v.ToString("0.#") + "% for " + Sec(SkillActs.MarkSeconds) + ".");
                    else if (m.Stat == "slow") o.Add("It moves " + v.ToString("0.#") + "% slower for " + Sec(SkillActs.MarkSeconds) + ".");
                    else if (m.Stat == "weaken") o.Add("It hits " + v.ToString("0.#") + "% weaker for " + Sec(SkillActs.MarkSeconds) + ".");
                }
            }
            else if (d.Mods.Count > 0)
            {
                var parts = new List<string>();
                foreach (var m in d.Mods) parts.Add(ModLine(m, level));
                o.Add((d.Kind == "passive" ? "Always: " : "For " + Sec(d.DurAt(level)) + ": ") + string.Join(", ", parts.ToArray()) + ".");
            }
            return o;
        }

        // ------------------------------------------------------------ the book

        public static MasteryDef AddMastery(string id, string name, string tab, string kind, Color colour, string text)
        {
            var m = new MasteryDef { Id = id, Name = name, Tab = tab, Kind = kind, Colour = colour, Text = text };
            var arm = kind == "weapon" ? Arms.OfMastery(id) : null;
            if (arm != null) m.Arm = arm.Id;
            Masteries.Add(m);
            masteryById[id] = m;
            return m;
        }

        public static SkillDef Add(SkillDef d)
        {
            All.Add(d);
            byId[d.Id] = d;
            return d;
        }

        static Skills()
        {
            SkillBook.Fill();
        }

        /// <summary>
        /// A file from before masteries (three paths, five ranks, points by
        /// level): what was learned is kept at the same strength, its mastery is
        /// raised as far as it needs, and the rest of the points the level has
        /// earned are free to spend.
        /// </summary>
        public static void FromOldSave(Dictionary<string, int> oldRanks, int level)
        {
            Fresh(level);
            foreach (var kv in oldRanks)
            {
                var d = Get(kv.Key);
                if (d == null || kv.Value <= 0) continue;
                int r = Mathf.Clamp(kv.Value, 1, TopRank(d));
                while (r > 1 && ReqMastery(d, r) > Mathf.Min(level, MasteryCap)) r--;
                if (ReqMastery(d, r) > Mathf.Min(level, MasteryCap)) continue;
                Rank[d.Id] = r;
                Mastery[d.Path] = Mathf.Max(MasteryLevel(d.Path), ReqMastery(d, r));
            }
            // (masteries raised this way may stand above three times the level: nothing learned is taken away)
            Sp = Mathf.Max(0, SpFromLevels(level) - Spent);
            CharStats.Version++;
        }

        /// <summary>After reading a file: nothing the rules would not have allowed stays.</summary>
        public static void Clamp(int level)
        {
            foreach (var m in Masteries)
                if (MasteryLevel(m.Id) > Mathf.Min(level, MasteryCap)) Mastery[m.Id] = Mathf.Min(level, MasteryCap);
            foreach (var d in All)
            {
                int r = RankOf(d.Id);
                if (r <= 0) continue;
                r = Mathf.Min(r, TopRank(d));
                while (r > 0 && ReqMastery(d, r) > MasteryLevel(d.Path)) r--;
                if (r > 0) Rank[d.Id] = r;
                else Rank.Remove(d.Id);
            }
            Sp = Mathf.Max(0, Sp);
            CharStats.Version++;
        }
    }
}
