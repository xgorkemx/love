using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Jade
{
    /// <summary>One skill: what it costs, when it can be learned, what it says and what it does.</summary>
    public class SkillDef
    {
        public string Id = "", Name = "", Path = "";
        public int Req = 1;                 // level for the first rank; each further rank asks one level more
        public float Mp, Cd, Range, Radius;
        public bool NeedsTarget;
        public Func<int, string> Text;      // what it does at a rank
        public Func<Player, Monster, int, IEnumerator> Run;
    }

    /// <summary>
    /// The skills of the Unity client, designed for it: three paths of six
    /// skills, five ranks each. The Blade cuts, the Storm strikes from afar and
    /// over ground, the Guard holds the line. Every point spent in a path also
    /// strengthens the character a little (attack, mana or life), so a path is
    /// a choice of what kind of fighter to be.
    /// </summary>
    public static class Skills
    {
        public const int MaxRank = 5, BarSize = 8;
        public const float GlobalWait = 0.5f;
        public static readonly List<SkillDef> All = new List<SkillDef>();
        public static readonly string[] Paths = { "blade", "storm", "guard" };
        public static readonly Dictionary<string, int> Rank = new Dictionary<string, int>();
        public static readonly string[] Bar = new string[BarSize];
        public static float GlobalReady;
        static readonly Dictionary<string, SkillDef> byId = new Dictionary<string, SkillDef>();
        static readonly Dictionary<string, float> readyAt = new Dictionary<string, float>();

        public static readonly Color Steel = new Color(1f, 0.93f, 0.8f), Blood = new Color(1f, 0.25f, 0.2f), Petal = new Color(1f, 0.6f, 0.75f);
        public static readonly Color Spark = new Color(0.55f, 0.75f, 1f), Frost = new Color(0.6f, 0.95f, 1f), Flame = new Color(1f, 0.55f, 0.18f);
        public static readonly Color Gold = new Color(1f, 0.85f, 0.4f), Leaf = new Color(0.5f, 1f, 0.6f), Thorn = new Color(0.75f, 1f, 0.45f);

        public static string PathName(string path) => path == "blade" ? "Way of the Blade" : path == "storm" ? "Way of the Storm" : "Way of the Guard";
        public static string PathGift(string path) => path == "blade" ? "+1% attack per point" : path == "storm" ? "+1.5% mana per point" : "+1% life per point";
        public static Color PathColour(string path) => path == "blade" ? new Color(1f, 0.62f, 0.5f) : path == "storm" ? new Color(0.6f, 0.78f, 1f) : new Color(1f, 0.86f, 0.45f);

        public static SkillDef Get(string id) => id != null && byId.TryGetValue(id, out var d) ? d : null;
        public static int RankOf(string id) => id != null && Rank.TryGetValue(id, out int r) ? r : 0;

        // ------------------------------------------------------------ points

        /// <summary>Points a character of a level has had in all: one to begin with, two for each level after.</summary>
        public static int Earned(int level) => 1 + 2 * (Mathf.Max(1, level) - 1);

        public static int Spent
        {
            get
            {
                int n = 0;
                foreach (var kv in Rank) n += kv.Value;
                return n;
            }
        }

        public static int Free(int level) => Mathf.Max(0, Earned(level) - Spent);

        public static int PathPoints(string path)
        {
            int n = 0;
            foreach (var d in All)
                if (d.Path == path) n += RankOf(d.Id);
            return n;
        }

        /// <summary>Why the next rank of a skill cannot be learned now, or "".</summary>
        public static string CanLearn(SkillDef d, int level)
        {
            int r = RankOf(d.Id);
            if (r >= MaxRank) return "Already at the highest rank.";
            if (level < d.Req + r) return "Requires level " + (d.Req + r) + ".";
            if (Free(level) <= 0) return "No skill points left.";
            return "";
        }

        public static bool Learn(SkillDef d, Player p)
        {
            if (CanLearn(d, p.Level) != "") return false;
            Rank[d.Id] = RankOf(d.Id) + 1;
            if (Rank[d.Id] == 1 && Array.IndexOf(Bar, d.Id) < 0)
            {
                int free = Array.IndexOf(Bar, null);
                if (free >= 0) Bar[free] = d.Id;
            }
            p.EquipmentChanged();
            return true;
        }

        public static int ResetPrice(int level) => 200 * level;

        /// <summary>Give every point back, for gold.</summary>
        public static string Reset(Player p)
        {
            if (Spent == 0) return "No points are spent.";
            if (p.Busy) return "Not now.";
            int price = ResetPrice(p.Level);
            if (p.Gold < price) return "Not enough gold (need " + Economy.Fmt(price) + ").";
            p.Gold -= price;
            Rank.Clear();
            for (int i = 0; i < BarSize; i++) Bar[i] = null;
            p.ClearBuffs();
            p.EquipmentChanged();
            return "";
        }

        // ------------------------------------------------------------ casting

        public static int Cost(SkillDef d, int rank, int level) =>
            Mathf.RoundToInt(d.Mp * (1f + 0.12f * (Mathf.Max(1, rank) - 1)) * (1f + 0.035f * (level - 1)));

        public static float WaitLeft(string id) => readyAt.TryGetValue(id, out float t) ? Mathf.Max(0f, t - Time.time) : 0f;
        public static void StartWait(SkillDef d) => readyAt[d.Id] = Time.time + d.Cd;
        public static void ClearWaits()
        {
            readyAt.Clear();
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

        static List<Monster> Cone(Player p, float radius, float degrees)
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

        static float V(float first, float perRank, int rank) => first + perRank * (rank - 1);
        static string Pct(float x) => Mathf.RoundToInt(x * 100f) + "%";
        static string Sec(float x) => x.ToString("0.#") + " s";
        static WaitForSeconds W(float s) => new WaitForSeconds(s);

        static void Add(string path, string id, string name, int req, float mp, float cd, float range, float radius, bool target,
            Func<int, string> text, Func<Player, Monster, int, IEnumerator> run)
        {
            var d = new SkillDef { Id = id, Name = name, Path = path, Req = req, Mp = mp, Cd = cd, Range = range, Radius = radius, NeedsTarget = target, Text = text, Run = run };
            All.Add(d);
            byId[id] = d;
        }

        static Skills()
        {
            const float Melee = 2.7f;
            // ---- the Blade
            Add("blade", "twin", "Twin Cut", 1, 12f, 4f, Melee, 0f, true,
                r => "Two quick cuts, each for " + Pct(V(0.8f, 0.08f, r)) + " of your attack.", Twin);
            Add("blade", "crescent", "Crescent Sweep", 3, 18f, 8f, 0f, 4.2f, false,
                r => "A wide sweep: " + Pct(V(1.25f, 0.12f, r)) + " to every enemy in front of you.", Crescent);
            Add("blade", "lunge", "Piercing Lunge", 6, 22f, 10f, 13f, 0f, true,
                r => "Leap to the enemy and run it through for " + Pct(V(1.7f, 0.15f, r)) + ". It bleeds for " + Pct(V(0.12f, 0.02f, r)) + " five times.", Lunge);
            Add("blade", "petals", "Whirling Petals", 10, 30f, 14f, 0f, 4.5f, false,
                r => "Spin three times; each turn cuts everything around you for " + Pct(V(0.6f, 0.06f, r)) + ".", Petals);
            Add("blade", "sunder", "Sunder", 14, 34f, 16f, Melee, 0f, true,
                r => "One heavy blow for " + Pct(V(2.5f, 0.25f, r)) + " that breaks armour: the enemy's defence falls by " + Pct(V(0.2f, 0.03f, r)) + " for 8 s.", Sunder);
            Add("blade", "thousand", "Thousand Cuts", 18, 50f, 28f, Melee, 0f, true,
                r => "Six cuts faster than the eye, " + Pct(V(0.6f, 0.06f, r)) + " each; the last, for " + Pct(V(1.2f, 0.1f, r)) + ", is always critical.", Thousand);
            // ---- the Storm
            Add("storm", "spark", "Spark Bolt", 1, 14f, 3f, 16f, 0f, true,
                r => "Throw a bolt of lightning for " + Pct(V(1.4f, 0.14f, r)) + ".", SparkBolt);
            Add("storm", "frost", "Frost Ring", 3, 22f, 12f, 0f, 6f, false,
                r => "A ring of cold bursts from you: " + Pct(V(0.9f, 0.08f, r)) + " to everything near, which then moves at half speed for " + Sec(V(4f, 0.5f, r)) + ".", FrostRing);
            Add("storm", "chain", "Chain Lightning", 6, 28f, 10f, 14f, 7f, true,
                r => "Lightning for " + Pct(V(1.3f, 0.12f, r)) + " that leaps on to " + Jumps(r) + " more enemies, a fifth weaker each time.", Chain);
            Add("storm", "pillar", "Flame Pillar", 10, 34f, 15f, 14f, 3.5f, true,
                r => "Fire rises under the enemy: " + Pct(V(0.9f, 0.1f, r)) + " to all who stand there, and they burn for " + Pct(V(0.15f, 0.02f, r)) + " four times.", Pillar);
            Add("storm", "thunder", "Thunderclap", 14, 40f, 20f, 14f, 4f, true,
                r => "Call a thunderbolt down: " + Pct(V(1.9f, 0.2f, r)) + " to all it reaches, stunned for " + Sec(V(1.5f, 0.15f, r)) + ".", Thunder);
            Add("storm", "tempest", "Tempest", 18, 60f, 45f, 0f, 9f, false,
                r => "For 8 s a storm follows you; ten times lightning strikes an enemy near you for " + Pct(V(1f, 0.1f, r)) + ".", Tempest);
            // ---- the Guard
            Add("guard", "bash", "Shield Bash", 1, 12f, 8f, Melee, 0f, true,
                r => "Strike with the shield for " + Pct(V(1.1f, 0.1f, r)) + " and stun for " + Sec(V(1.2f, 0.2f, r)) + ".", Bash);
            Add("guard", "stance", "Iron Stance", 3, 20f, 30f, 0f, 0f, false,
                r => "Set your feet: " + Pct(V(0.2f, 0.04f, r)) + " more defence for 20 s.", Stance);
            Add("guard", "breath", "Mending Breath", 6, 30f, 20f, 0f, 0f, false,
                r => "Heal " + Pct(V(0.1f, 0.02f, r)) + " of your life at once and 2% more each second for 5 s.", Breath);
            Add("guard", "charge", "Bulwark Charge", 10, 26f, 14f, 13f, 2.8f, true,
                r => "Rush shield first into the enemy: " + Pct(V(1.2f, 0.12f, r)) + " to all at the landing, thrown back and stunned for 1 s.", Charge);
            Add("guard", "thorns", "Thorn Guard", 14, 36f, 40f, 0f, 0f, false,
                r => "For 10 s a ward takes up to " + Pct(V(0.12f, 0.03f, r)) + " of your life in blows, and " + Pct(V(0.25f, 0.05f, r)) + " of every blow is returned.", Thorns);
            Add("guard", "cry", "War Cry", 18, 45f, 60f, 0f, 8f, false,
                r => "For 15 s: " + Pct(V(0.15f, 0.03f, r)) + " more attack and " + Pct(V(0.06f, 0.01f, r)) + " more critical chance. Enemies who hear it hit 15% weaker for 8 s.", Cry);
        }

        static int Jumps(int r) => 2 + (r >= 3 ? 1 : 0) + (r >= 5 ? 1 : 0);

        // ------------------------------------------------------------ the Blade

        static IEnumerator Twin(Player p, Monster t, int r)
        {
            p.Act("Sword_Regular_A", 1.5f);
            yield return W(0.2f);
            Sfx.At("swing", p.Chest, 0.7f);
            Fx.Slash(p.Chest, p.transform.forward, 2.6f, 130f, Steel, 28f);
            p.Blow(t, V(0.8f, 0.08f, r));
            p.Act("Sword_Regular_B", 1.5f);
            yield return W(0.28f);
            Sfx.At("swing", p.Chest, 0.7f);
            Fx.Slash(p.Chest, p.transform.forward, 2.6f, 130f, Steel, -28f);
            p.Blow(t, V(0.8f, 0.08f, r));
            yield return W(0.2f);
        }

        static IEnumerator Crescent(Player p, Monster t, int r)
        {
            p.Act("Sword_Regular_C", 1.3f);
            yield return W(0.3f);
            Sfx.At("swing", p.Chest, 0.9f);
            Fx.Slash(p.Chest, p.transform.forward, 4.4f, 170f, Steel, 0f, 0.35f);
            Fx.Slash(p.Chest + Vector3.up * 0.15f, p.transform.forward, 3.6f, 170f, PathColour("blade"), 0f, 0.3f);
            foreach (var m in Cone(p, 4.2f, 150f)) p.Blow(m, V(1.25f, 0.12f, r));
            Fx.Shake(0.05f, 0.15f);
            yield return W(0.3f);
        }

        static IEnumerator Lunge(Player p, Monster t, int r)
        {
            Vector3 from = p.transform.position;
            Vector3 dir = t.transform.position - from;
            dir.y = 0f;
            p.Act("Sword_Dash", 1.4f);
            yield return W(0.12f);
            Sfx.At("swing", p.Chest, 1f);
            yield return p.Dash(t.transform.position - dir.normalized * (1.6f + t.Radius), 0.2f);
            Fx.Streak(from, p.transform.position, Steel, 0.7f);
            Fx.Burst(t.transform.position + Vector3.up * t.Height * 0.6f, Blood, 16, 4f, 0.18f, 0.4f, 1.5f);
            if (p.Blow(t, V(1.7f, 0.15f, r)) && t.Alive)
                t.Burn("Bleeding", Mathf.RoundToInt(p.Stat("atk") * V(0.12f, 0.02f, r)), 5, 1f, Blood);
            yield return W(0.3f);
        }

        static IEnumerator Petals(Player p, Monster t, int r)
        {
            p.Act("Sword_Heavy_Combo", 1.6f);
            for (int i = 0; i < 3; i++)
            {
                yield return p.Turn(360f, 0.26f);
                Sfx.At("swing", p.Chest, 0.8f);
                Fx.Ring(p.transform.position, 4.5f, Petal, 0.4f, 0.3f);
                Fx.Slash(p.Chest, p.transform.forward, 4.5f, 180f, Petal, 0f, 0.3f);
                Fx.Slash(p.Chest, -p.transform.forward, 4.5f, 180f, Petal, 0f, 0.3f);
                Fx.Burst(p.Chest, Petal, 14, 6f, 0.3f, 0.7f, 0.5f, true);
                foreach (var m in Near(p.transform.position, 4.5f)) p.Blow(m, V(0.6f, 0.06f, r));
            }
            yield return W(0.15f);
        }

        static IEnumerator Sunder(Player p, Monster t, int r)
        {
            p.Act("Sword_Attack", 0.8f);
            yield return W(0.45f);
            Sfx.At("swing", p.Chest, 1f);
            Vector3 at = t.transform.position;
            Fx.Slash(p.Chest + Vector3.up * 0.5f, p.transform.forward, 3.2f, 110f, Gold, 82f, 0.35f);
            Fx.Ring(at, 2.6f, Gold, 0.5f);
            Fx.Burst(at + Vector3.up * 0.4f, Gold, 22, 6f, 0.2f, 0.5f, 1.4f);
            Fx.Shake(0.12f, 0.25f);
            if (p.Blow(t, V(2.5f, 0.25f, r)) && t.Alive) t.Sunder(V(0.2f, 0.03f, r), 8f);
            yield return W(0.35f);
        }

        static IEnumerator Thousand(Player p, Monster t, int r)
        {
            for (int i = 0; i < 6; i++)
            {
                if (!t.Alive) break;
                p.FaceTo(t.transform.position);
                p.Act(i % 2 == 0 ? "Sword_Regular_A" : "Sword_Regular_B", 2.4f);
                yield return W(0.15f);
                bool last = i == 5;
                Sfx.At("swing", p.Chest, 0.6f);
                Fx.Slash(t.transform.position + Vector3.up * t.Height * 0.55f, p.transform.forward, last ? 3f : 1.9f, 150f, last ? Gold : Steel, UnityEngine.Random.Range(-80f, 80f), 0.2f);
                p.Blow(t, last ? V(1.2f, 0.1f, r) : V(0.6f, 0.06f, r), last);
                if (last) Fx.Shake(0.1f, 0.2f);
            }
            yield return W(0.25f);
        }

        // ------------------------------------------------------------ the Storm

        static IEnumerator SparkBolt(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Shoot", 1.3f);
            yield return W(0.22f);
            Sfx.At("cast", p.Chest, 0.6f);
            Fx.Flash(p.Hand, Spark, 5f, 2f, 0.2f);
            Fx.Missile(p.Hand, t, 28f, Spark, 0.45f, at => p.Blow(t, V(1.4f, 0.14f, r)));
            yield return W(0.25f);
        }

        static IEnumerator FrostRing(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1.4f);
            yield return W(0.3f);
            Sfx.At("cast_2", p.Chest, 0.7f);
            Fx.Ring(p.transform.position, 6f, Frost, 0.6f, 0.1f);
            Fx.Ring(p.transform.position, 4.5f, Color.white, 0.45f, 0.1f);
            Fx.Burst(p.Chest, Frost, 40, 12f, 0.25f, 0.5f, 0f);
            Fx.Flash(p.Chest, Frost, 9f, 2.5f, 0.4f);
            foreach (var m in Near(p.transform.position, 6f))
                if (p.Blow(m, V(0.9f, 0.08f, r)) && m.Alive) m.Slow(0.5f, V(4f, 0.5f, r));
            yield return W(0.3f);
        }

        static IEnumerator Chain(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Shoot", 1.3f);
            yield return W(0.22f);
            Sfx.At("cast", p.Chest, 0.8f);
            var struck = new List<Monster>();
            Vector3 from = p.Hand;
            Monster now = t;
            float mult = V(1.3f, 0.12f, r);
            for (int i = 0; i <= Jumps(r) && now != null; i++)
            {
                Vector3 at = now.transform.position + Vector3.up * now.Height * 0.6f;
                Fx.Bolt(from, at, Spark);
                p.Blow(now, mult);
                struck.Add(now);
                mult *= 0.8f;
                from = at;
                Monster next = null;
                float best = 7f;
                foreach (var m in Near(now.transform.position, 7f))
                {
                    float d = (m.transform.position - now.transform.position).magnitude;
                    if (struck.Contains(m) || d >= best) continue;
                    best = d;
                    next = m;
                }
                now = next;
                yield return W(0.1f);
            }
            yield return W(0.15f);
        }

        static IEnumerator Pillar(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Shoot", 1.1f);
            yield return W(0.3f);
            Vector3 at = t.transform.position;
            Sfx.At("cast_3", at, 0.9f);
            Fx.Ring(at, 3.5f, Flame, 0.6f);
            Fx.Column(at, 3f, 6f, Flame, 2.6f, null, 110f, 0.55f);
            Fx.Column(at, 1.2f, 8f, new Color(1f, 0.85f, 0.4f), 1.2f, null, 60f, 0.4f);
            Fx.Flash(at + Vector3.up * 1.5f, Flame, 11f, 3.5f, 1.6f);
            foreach (var m in Near(at, 3.5f))
                if (p.Blow(m, V(0.9f, 0.1f, r)) && m.Alive)
                    m.Burn("Burning", Mathf.RoundToInt(p.Stat("atk") * V(0.15f, 0.02f, r)), 4, 0.8f, Flame);
            yield return W(0.3f);
        }

        static IEnumerator Thunder(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1.2f);
            Vector3 at = t.transform.position;
            Fx.Ring(at, 4f, Spark, 0.45f, 1f);
            yield return W(0.4f);
            if (t.Alive) at = t.transform.position;
            Sfx.At("hit", at, 1f);
            Sfx.At("cast_2", at, 1f);
            Fx.SkyBolt(at, Color.white, 0.7f);
            Fx.SkyBolt(at, Spark, 0.45f);
            Fx.Ring(at, 4f, Color.white, 0.5f);
            Fx.Burst(at + Vector3.up * 0.3f, Spark, 36, 9f, 0.22f, 0.5f, 1f);
            Fx.Shake(0.2f, 0.35f);
            foreach (var m in Near(at, 4f))
                if (p.Blow(m, V(1.9f, 0.2f, r)) && m.Alive) m.Stun(V(1.5f, 0.15f, r));
            yield return W(0.3f);
        }

        static IEnumerator Tempest(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1f);
            yield return W(0.35f);
            Sfx.At("cast_2", p.Chest, 0.9f);
            Fx.Ring(p.transform.position, 9f, Spark, 0.7f, 0.1f);
            float mult = V(1f, 0.1f, r);
            var b = new Player.Buff { Id = "tempest", Name = "Tempest", Left = 8f, TickEvery = 0.8f };
            b.Fx = Fx.Column(p.transform.position, 1.2f, 3f, Spark, 8f, p.transform, 24f, 0.22f);
            b.OnTick = () =>
            {
                var near = Near(p.transform.position, 9f);
                Fx.Ring(p.transform.position, 2.2f, Spark, 0.5f, 0.4f, p.transform, 90f);
                if (near.Count == 0) return;
                var m = near[UnityEngine.Random.Range(0, near.Count)];
                Fx.SkyBolt(m.transform.position, Spark, 0.4f);
                Sfx.At("hit", m.transform.position, 0.6f);
                p.Blow(m, mult);
            };
            p.AddBuff(b);
            yield return W(0.25f);
        }

        // ------------------------------------------------------------ the Guard

        static IEnumerator Bash(Player p, Monster t, int r)
        {
            p.Act("Shield_OneShot", 1.4f);
            yield return W(0.25f);
            Sfx.At("hit", p.Chest, 1f);
            Vector3 at = t.transform.position + Vector3.up * t.Height * 0.6f;
            Fx.Burst(at, Gold, 20, 6f, 0.22f, 0.35f, 0.8f);
            Fx.Ring(t.transform.position, 1.8f, Gold, 0.35f);
            Fx.Shake(0.08f, 0.18f);
            if (p.Blow(t, V(1.1f, 0.1f, r)) && t.Alive) t.Stun(V(1.2f, 0.2f, r));
            yield return W(0.3f);
        }

        static IEnumerator Stance(Player p, Monster t, int r)
        {
            p.Act("Sword_Block", 1f);
            yield return W(0.25f);
            Sfx.At("cast_3", p.Chest, 0.7f);
            Fx.Ring(p.transform.position, 2.4f, Gold, 0.6f, 1.6f);
            p.AddBuff(new Player.Buff
            {
                Id = "stance", Name = "Iron Stance", Left = 20f, Def = V(0.2f, 0.04f, r),
                Fx = Fx.Column(p.transform.position, 0.7f, 1.4f, Gold, 20f, p.transform, 9f, 0.16f),
            });
            yield return W(0.3f);
        }

        static IEnumerator Breath(Player p, Monster t, int r)
        {
            p.Act("Spell_Simple_Enter", 1.2f);
            yield return W(0.3f);
            Sfx.At("cast_3", p.Chest, 0.8f);
            Fx.Ring(p.transform.position, 2.2f, Leaf, 0.7f, 0.2f);
            Fx.Burst(p.Chest, Leaf, 20, 2.5f, 0.25f, 0.9f, -0.6f);
            p.Heal(Mathf.RoundToInt(p.Stat("maxHP") * V(0.1f, 0.02f, r)));
            p.AddBuff(new Player.Buff
            {
                Id = "breath", Name = "Mending Breath", Left = 5f, Regen = 0.02f,
                Fx = Fx.Column(p.transform.position, 0.8f, 2.2f, Leaf, 5f, p.transform, 16f, 0.2f),
            });
            yield return W(0.25f);
        }

        static IEnumerator Charge(Player p, Monster t, int r)
        {
            Vector3 from = p.transform.position;
            Vector3 dir = t.transform.position - from;
            dir.y = 0f;
            p.Act("Shield_Dash", 1.3f);
            yield return W(0.12f);
            yield return p.Dash(t.transform.position - dir.normalized * (1.3f + t.Radius), 0.25f);
            Sfx.At("hit", p.Chest, 1f);
            Fx.Streak(from, p.transform.position, Gold, 1f);
            Fx.Ring(p.transform.position, 2.8f, Gold, 0.45f);
            Fx.Burst(p.Chest + p.transform.forward, Gold, 26, 7f, 0.24f, 0.45f, 1f);
            Fx.Shake(0.15f, 0.25f);
            foreach (var m in Near(p.transform.position, 2.8f))
            {
                if (!p.Blow(m, V(1.2f, 0.12f, r)) || !m.Alive) continue;
                m.Stun(1f);
                m.Push(m.transform.position - p.transform.position, 2.5f);
            }
            yield return W(0.3f);
        }

        static IEnumerator Thorns(Player p, Monster t, int r)
        {
            p.Act("Sword_Block", 1f);
            yield return W(0.25f);
            Sfx.At("cast", p.Chest, 0.7f);
            Fx.Ring(p.transform.position, 2f, Thorn, 0.6f, 1.5f);
            Fx.Burst(p.Chest, Thorn, 24, 5f, 0.2f, 0.5f, 0f);
            p.AddBuff(new Player.Buff
            {
                Id = "thorns", Name = "Thorn Guard", Left = 10f, Reflect = V(0.25f, 0.05f, r), Absorb = Mathf.RoundToInt(p.Stat("maxHP") * V(0.12f, 0.03f, r)),
                Fx = Fx.Column(p.transform.position, 0.9f, 1.2f, Thorn, 10f, p.transform, 14f, 0.15f),
            });
            yield return W(0.3f);
        }

        static IEnumerator Cry(Player p, Monster t, int r)
        {
            p.Act("Idle_Rail_Call", 1.2f);
            yield return W(0.35f);
            Sfx.At("levelup", p.Chest, 0.6f);
            Fx.Ring(p.transform.position, 8f, Blood, 0.7f, 0.1f);
            Fx.Ring(p.transform.position, 6f, Gold, 0.55f, 0.1f);
            Fx.Shake(0.1f, 0.3f);
            p.AddBuff(new Player.Buff
            {
                Id = "cry", Name = "War Cry", Left = 15f, Atk = V(0.15f, 0.03f, r), Crit = V(0.06f, 0.01f, r),
                Fx = Fx.Column(p.transform.position, 0.7f, 1.8f, Blood, 15f, p.transform, 10f, 0.16f),
            });
            foreach (var m in Near(p.transform.position, 8f)) m.Weaken(0.15f, 8f);
            yield return W(0.3f);
        }
    }
}
