using System;
using System.Collections;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The book of masteries, skills and builds: all of it data, read by the
    /// skill window, the bar, the character sheet and combat alike. To change
    /// a number, a name or a tree, change it here.
    ///
    /// Five weapon masteries come first, one for each build (the jian, the
    /// dao and shield, the spear, the bow, the longsword); their skills need
    /// that weapon in the hand. Then the nine elements, which go with any
    /// weapon. Each element's tree has the same bones (an edge on the weapon,
    /// a bolt, a strengthening, a wave, a passive, a ward, a blast, a special
    /// art, a rain and a master skill) with its own marks: fire burns, cold
    /// slows and freezes, lightning is quick and stuns, force breaks armour
    /// and throws, poison lingers and weakens, shadow strikes critically and
    /// curses, blood returns life, spirit heals and wards, the dragon hits
    /// hardest.
    /// </summary>
    public static class SkillBook
    {
        static string cur = "";
        static MasteryDef curM;

        static void Open(string id, string name, string tab, string kind, Color colour, string text)
        {
            cur = id;
            curM = Skills.AddMastery(id, name, tab, kind, colour, text);
        }

        static SkillDef N(string id, string name, string act, int req, float mp, float cd, float cast, float range = 0f, float radius = 0f)
        {
            var d = new SkillDef { Id = id, Name = name, Path = cur, Act = act, Req = req, Mp = mp, Cd = cd, Cast = cast, Range = range, Radius = radius };
            d.Element = curM.Kind == "element" ? cur : "";
            d.Arm = curM.Arm;
            // an element's spell is magical; a weapon's skill is whatever its weapon is (a jian and a spear: magical)
            var arm = Arms.Get(d.Arm);
            d.Magic = d.Element != "" ? act != "imbue" && act != "ward" : arm != null && arm.Magic;
            d.NeedsTarget = act == "bolt" || act == "strike" || act == "blast" || act == "rain" || act == "chain" || act == "curse" ||
                act == "wstrike" || act == "wline" || act == "wleap" || act == "wslam" || act == "shot" || act == "volley" || act == "arain" || act == "bline";
            d.Kind = act == "passive" ? "passive" : (act == "imbue" || act == "ward" || act == "body" ? "buff" : "active");
            d.Run = (p, t, lv) => SkillActs.Run(d, p, t, lv);
            return Skills.Add(d);
        }

        /// <summary>One of the first eighteen: its own move and its own words.</summary>
        static SkillDef Old(string id, string name, int req, float mp, float cd, float range, float radius, bool target, Func<SkillDef, int, string> text, Func<Player, Monster, int, IEnumerator> run)
        {
            var d = N(id, name, "custom", req, mp, cd, 0f, range, radius);
            d.NeedsTarget = target;
            d.Text = lv => text(d, lv);
            d.Run = run;
            return d;
        }

        // the bones of an element's tree
        static SkillDef Edge(string id, string name) => N(id, name, "imbue", 1, 16f, 30f, 0f).Dmg(0.16f, 0.02f).Lasts(30f, 2f).At(0, 0);
        /// <summary>
        /// The imbue of fire, cold and lightning: the weapon hand burns for ten
        /// seconds, and every blow in that time does once to twice as much again
        /// in the element (level 1: +110%, level 10: +200%, so 50 becomes 150).
        /// </summary>
        static SkillDef Grasp(string id, string name)
        {
            var d = N(id, name, "imbue", 1, 18f, 20f, 0f).Dmg(1.1f, 0.1f).Lasts(10f).At(0, 0);
            d.Grasp = true;
            return d;
        }
        static SkillDef Bolt(string id, string name) => N(id, name, "bolt", 1, 14f, 3f, 0.3f, 16f).Dmg(1.4f, 0.14f).At(0, 1);
        static SkillDef Pass(string id, string name) => N(id, name, "passive", 2, 0f, 0f, 0f).At(0, 2);
        static SkillDef Body(string id, string name, string pre) => N(id, name, "body", 4, 22f, 45f, 0f).Lasts(30f, 2f).At(1, 0, pre);
        static SkillDef Wave(string id, string name, string pre) => N(id, name, "nova", 4, 22f, 9f, 0.2f, 0f, 5.5f).Dmg(1f, 0.09f).At(1, 1, pre);
        static SkillDef Ward(string id, string name, string pre) => N(id, name, "ward", 8, 30f, 40f, 0f).Dmg(0.14f, 0.02f).Lasts(15f, 1f).At(2, 0, pre);
        static SkillDef Blast(string id, string name, string pre) => N(id, name, "blast", 8, 32f, 12f, 0.5f, 14f, 3.5f).Dmg(1.7f, 0.16f).At(2, 1, pre);
        static SkillDef Rain(string id, string name, string pre) => N(id, name, "rain", 13, 42f, 22f, 0.7f, 14f, 5f).Dmg(0.6f, 0.06f, 5).At(3, 1, pre);
        static SkillDef Cap(string id, string name, string pre) => N(id, name, "blast", 18, 60f, 40f, 1f, 14f, 5.5f).Dmg(3.6f, 0.3f).At(4, 1, pre);

        /// <summary>The last tile of a line of the open mastery (a column of its tree).</summary>
        static SkillDef Last(int col)
        {
            SkillDef best = null;
            foreach (var d in Skills.Of(cur))
                if (d.Col == col && (best == null || d.Row > best.Row || (d.Row == best.Row && d.Req > best.Req))) best = d;
            return best;
        }

        /// <summary>
        /// The two arts past the old summit of a mastery: an art at mastery 30
        /// at the end of its second line, and a master's passive at 40 at the
        /// end of its third.
        /// </summary>
        static void High(string mastery, string name, string act, float range, float radius, float power, float up, int hits,
            string rider, float amt, float amtUp, float rdur, string style, string says, string passive, string stat, string passiveSays)
        {
            cur = mastery;
            curM = Skills.MasteryOf(mastery);
            SkillDef a = Last(1), b = Last(2);
            var art = N(mastery + "_high", name, act, 30, 68f, 40f, act == "rain" || act == "arain" ? 0.8f : 0f, range, radius).Dmg(power, up, hits);
            if (rider != "") art.Rid(rider, amt, amtUp, rdur, rdur > 0f ? 0.05f : 0f);
            if (style != "") art.Sw(style, style == "sweep" ? 200f : 150f);
            art.At(a != null ? a.Row + 1 : 0, 1, a != null ? new[] { a.Id } : new string[0]).Says(says);
            N(mastery + "_master", passive, "passive", 40, 0f, 0f, 0f).Mod(stat, 5f, 1.5f).Mod("crit", 1f, 0.3f).Mod("hp", 2f, 0.6f)
                .At(b != null ? b.Row + 1 : 0, 2, b != null ? new[] { b.Id } : new string[0]).Says(passiveSays);
        }

        static string Of(SkillDef d) => d.Magic ? "magical attack" : "physical attack";
        static string Pct(float x) => Mathf.RoundToInt(x * 100f) + "%";
        static string Sec(float x) => x.ToString("0.#") + " s";

        public static void Fill()
        {
            const float Melee = 2.7f;

            // ============================================================ the five weapons
            // ---- Single Sword: a jian and an empty hand (INT)
            Open("weapon", "Jian Arts", "Jian", "weapon", new Color(0.62f, 0.85f, 1f),
                "The single sword: a straight jian guided by inner force. Quick cuts, sweeps and lunges, counted from magical attack, so INT makes them stronger. Needs a jian in hand.");
            Old("twin", "Twin Cut", 1, 12f, 4f, Melee, 0f, true,
                (d, r) => "Two quick cuts, each for " + Pct(d.PowerAt(r)) + " of your " + Of(d) + ".", SkillActs.Twin).Dmg(0.8f, 0.08f, 2).At(0, 0);
            Old("crescent", "Crescent Sweep", 3, 18f, 8f, 0f, 4.2f, false,
                (d, r) => "A wide sweep: " + Pct(d.PowerAt(r)) + " of your " + Of(d) + " to every enemy in front of you.", SkillActs.Crescent).Dmg(1.25f, 0.12f).At(1, 0, "twin");
            Old("lunge", "Piercing Lunge", 6, 22f, 10f, 13f, 0f, true,
                (d, r) => "Leap to the enemy and run it through for " + Pct(d.PowerAt(r)) + ". It bleeds for " + Pct(d.AmtAt(r)) + " five times.", SkillActs.Lunge)
                .Dmg(1.7f, 0.15f).Rid("", 0.12f, 0.02f).At(1, 1, "twin");
            Old("petals", "Whirling Petals", 10, 30f, 14f, 0f, 4.5f, false,
                (d, r) => "Spin three times; each turn cuts everything around you for " + Pct(d.PowerAt(r)) + ".", SkillActs.Petals).Dmg(0.6f, 0.06f, 3).At(2, 0, "crescent");
            Old("sunder", "Sunder", 14, 34f, 16f, Melee, 0f, true,
                (d, r) => "One heavy blow for " + Pct(d.PowerAt(r)) + " that breaks armour: the enemy's defence falls by " + Pct(d.AmtAt(r)) + " for 8 s.", SkillActs.Sunder)
                .Dmg(2.5f, 0.25f).Rid("", 0.2f, 0.03f).At(2, 1, "lunge");
            Old("thousand", "Thousand Cuts", 18, 50f, 28f, Melee, 0f, true,
                (d, r) => "Six cuts faster than the eye, " + Pct(d.PowerAt(r)) + " each; the last, for " + Pct(d.PowerAt(r) * 2f) + ", is always critical.", SkillActs.Thousand)
                .Dmg(0.6f, 0.06f, 6).At(3, 1, "sunder");
            N("w_honed", "Honed Edge", "passive", 2, 0f, 0f, 0f).Mod("matk", 2f, 1f).At(0, 2).Says("An edge kept keen, a mind kept clear.");
            N("w_footing", "Sure Footing", "passive", 5, 0f, 0f, 0f).Mod("hit", 3f, 2f).Mod("parry", 3f, 2f).At(1, 2, "w_honed").Says("Feet that find their place.");
            N("w_dance", "Sword Dance", "body", 9, 24f, 40f, 0f).Mod("aspd", 12f, 2f).Mod("speed", 5f, 1f).Lasts(20f, 1f).At(2, 2, "w_footing").Says("The blade and the feet move as one.");
            N("w_tempo", "Killing Tempo", "passive", 15, 0f, 0f, 0f).Mod("crit", 1f, 0.5f).Mod("mpen", 3f, 1f).At(3, 2, "w_dance").Says("Every opening is taken.");

            // ---- Sword and Shield: a dao and a shield (STR)
            Open("special", "Sword and Shield", "Dao", "weapon", new Color(1f, 0.86f, 0.45f),
                "The dao and the shield: the cut, the bash, the set stance, the healing breath and the war cry. Its blows are physical, so STR makes them stronger. Needs a dao in hand.");
            Old("bash", "Shield Bash", 1, 12f, 8f, Melee, 0f, true,
                (d, r) => "Strike with the shield for " + Pct(d.PowerAt(r)) + " of your physical attack and stun for " + Sec(d.RDurAt(r)) + ".", SkillActs.Bash)
                .Dmg(1.1f, 0.1f).Rid("", 0f, 0f, 1.2f, 0.2f).At(0, 0);
            N("ss_cut", "Tiger Cut", "wstrike", 1, 12f, 4f, 0f, Melee).Dmg(0.85f, 0.08f, 2).Rid("bleed", 0.06f, 0.01f).Sw("cut").At(0, 1).Says("Two cuts of the dao, down and across; the wound bleeds.");
            var stance = Old("stance", "Iron Stance", 3, 20f, 30f, 0f, 0f, false,
                (d, r) => "Set your feet: " + Pct(d.AmtAt(r)) + " more defence for 20 s.", SkillActs.Stance).Rid("", 0.2f, 0.04f).At(1, 0, "bash");
            stance.Kind = "buff";
            Old("breath", "Mending Breath", 6, 30f, 20f, 0f, 0f, false,
                (d, r) => "Heal " + Pct(d.AmtAt(r)) + " of your life at once and 2% more each second for 5 s.", SkillActs.Breath).Rid("", 0.1f, 0.02f).At(1, 1, "ss_cut");
            Old("charge", "Bulwark Charge", 10, 26f, 14f, 13f, 2.8f, true,
                (d, r) => "Rush shield first into the enemy: " + Pct(d.PowerAt(r)) + " to all at the landing, thrown back and stunned for 1 s.", SkillActs.Charge)
                .Dmg(1.2f, 0.12f).At(2, 0, "stance");
            var thorns = Old("thorns", "Thorn Guard", 14, 36f, 40f, 0f, 0f, false,
                (d, r) => "For 10 s a ward takes up to " + Pct(d.PowerAt(r)) + " of your life in blows, and " + Pct(d.AmtAt(r)) + " of every blow is returned.", SkillActs.Thorns)
                .Dmg(0.12f, 0.03f).Rid("", 0.25f, 0.05f).At(2, 1, "breath");
            thorns.Kind = "buff";
            thorns.Act = "ward";
            N("ss_ring", "Nine-Ring Whirl", "wspin", 16, 38f, 18f, 0f, 0f, 4.4f).Dmg(1.05f, 0.1f, 2).Rid("sunder", 0.12f, 0.015f, 6f).At(3, 1, "thorns").Says("Turn twice behind the shield; the ringing dao opens every armour round you.");
            var cry = Old("cry", "War Cry", 18, 45f, 60f, 0f, 8f, false,
                (d, r) => "For 15 s: " + Pct(d.AmtAt(r)) + " more attack and " + Pct(0.06f + 0.01f * (r - 1)) + " more critical chance. Enemies who hear it hit 15% weaker for 8 s.", SkillActs.Cry)
                .Rid("", 0.15f, 0.03f).At(3, 0, "charge");
            cry.Kind = "buff";
            N("g_bulwark", "Bulwark", "passive", 2, 0f, 0f, 0f).Mod("def", 2f, 1f).Mod("block", 2f, 1f).At(0, 2).Says("The shield is part of the arm.");
            N("g_vigour", "Vigour", "passive", 5, 0f, 0f, 0f).Mod("hp", 2f, 1f).Mod("hpregen", 10f, 5f).At(1, 2, "g_bulwark").Says("A body that does not tire.");
            N("g_resolve", "Resolve", "passive", 9, 0f, 0f, 0f).Mod("res_all", 3f, 1.5f).Mod("mdef", 3f, 1.5f).At(2, 2, "g_vigour").Says("Neither fire nor frost turns you.");
            N("g_stand", "Last Stand", "heal", 15, 40f, 90f, 0f).Dmg(0.25f, 0.03f).At(3, 2, "g_resolve").Says("On the edge of falling, rise.");

            // ---- Spear: both hands on the shaft (INT)
            const float Pole = 3.7f;
            Open("spear", "Spear Arts", "Spear", "weapon", new Color(0.55f, 1f, 0.8f),
                "The spear in both hands: thrusts that pierce a whole line, sweeps that keep a crowd off, and a leap out of the sky. Counted from magical attack, so INT makes them stronger. Needs a spear in hand.");
            N("sp_thrust", "Serpent Thrust", "wline", 1, 12f, 4f, 0f, 5f).Dmg(1.45f, 0.14f).Sw("thrust").At(0, 0).Says("A thrust that goes through the enemy and whatever stands behind it.");
            N("sp_reach", "Long Reach", "passive", 2, 0f, 0f, 0f).Mod("range", 4f, 1.5f).Mod("matk", 2f, 1f).At(0, 2).Says("An arm's length more than anyone expects.");
            N("sp_sweep", "Crane Sweep", "wcone", 3, 18f, 8f, 0f, 0f, 4.8f).Dmg(1.15f, 0.11f).Rid("slow", 0.3f, 0.02f, 3f, 0.2f).Sw("sweep", 170f).At(1, 0, "sp_thrust").Says("The shaft swings wide at the knees; legs give way.");
            N("sp_vault", "Dragon Vault", "wleap", 6, 22f, 10f, 0f, 13f, 3f).Dmg(1.5f, 0.14f).Rid("stun", 0f, 0f, 0.8f, 0.1f).Sw("over").At(1, 1, "sp_thrust").Says("Vault on the spear and come down point first; all at the landing are stunned.");
            N("sp_flow", "Flowing Guard", "passive", 5, 0f, 0f, 0f).Mod("parry", 4f, 2f).Mod("def", 2f, 1f).Mod("mdef", 2f, 1f).At(1, 2, "sp_reach").Says("The turning shaft is a wall.");
            N("sp_whirl", "Whirlwind Shaft", "wspin", 10, 30f, 14f, 0f, 0f, 5f).Dmg(0.62f, 0.06f, 3).Rid("push", 1.2f, 0.1f).At(2, 0, "sp_sweep").Says("Three turns of the whole spear; everything near is cut and thrown back.");
            N("sp_coil", "Coiled Dragon", "body", 9, 24f, 40f, 0f).Mod("matk", 8f, 1.5f).Mod("mpen", 6f, 1f).Lasts(25f, 1f).At(2, 2, "sp_flow").Says("Breath gathered low: every thrust strikes harder and deeper.");
            N("sp_fangs", "Hundred Fangs", "wstrike", 14, 36f, 16f, 0f, Pole).Dmg(0.5f, 0.05f, 7).Rid("sunder", 0.03f, 0.004f, 6f).Sw("thrust").At(2, 1, "sp_vault").Says("Seven thrusts faster than the eye; each one loosens the armour a little more.");
            N("sp_saint", "Spear Saint", "passive", 15, 0f, 0f, 0f).Mod("crit", 1f, 0.5f).Mod("mag_dmg", 3f, 1f).At(3, 2, "sp_coil").Says("The point goes where the eye goes.");
            N("sp_pierce", "Heaven Piercer", "wline", 18, 56f, 30f, 0.6f, 9f).Dmg(3.4f, 0.3f).Rid("bleed", 0.2f, 0.02f).Sw("thrust").At(3, 1, "sp_fangs").Says("All the body's force down one line: nine metres of everything, run through.");

            // ---- Bow: both hands on the bow (STR)
            const float Shot = 18f;
            Open("bow", "Bow Arts", "Bow", "weapon", new Color(0.7f, 1f, 0.45f),
                "The bow: aimed shots, volleys and arrows from the sky, all from far away. The draw is the arm's strength: its arrows are physical, so STR makes them stronger. Needs a bow in hand.");
            N("bw_shot", "Aimed Shot", "shot", 1, 12f, 4f, 0.3f, Shot).Dmg(1.6f, 0.15f).At(0, 0).Says("One arrow, held a breath longer.");
            N("bw_eye", "Hawk Eye", "passive", 2, 0f, 0f, 0f).Mod("hit", 4f, 2f).Mod("range", 3f, 1f).At(0, 2).Says("Nothing far is small.");
            N("bw_twin", "Twin Arrows", "shot", 3, 16f, 6f, 0f, Shot).Dmg(0.88f, 0.085f, 2).At(1, 0, "bw_shot").Says("Two arrows from one draw.");
            N("bw_fan", "Fan Volley", "volley", 6, 24f, 10f, 0.2f, 14f).Dmg(1.1f, 0.1f).Sw("draw", 70f).At(1, 1, "bw_shot").Says("A fan of arrows: one for every enemy in front of you.");
            N("bw_step", "Skirmisher", "passive", 5, 0f, 0f, 0f).Mod("speed", 3f, 1f).Mod("evade", 2f, 1f).At(1, 2, "bw_eye").Says("Never where the blow lands.");
            N("bw_pin", "Pinning Arrow", "shot", 10, 26f, 14f, 0.2f, Shot).Dmg(1.4f, 0.13f).Rid("stun", 0f, 0f, 1.5f, 0.15f).At(2, 0, "bw_twin").Says("An arrow through the foot nails the enemy where it stands.");
            N("bw_breath", "Steady Breath", "body", 9, 22f, 40f, 0f).Mod("aspd", 10f, 2f).Mod("crit", 4f, 0.6f).Lasts(20f, 1f).At(2, 2, "bw_step").Says("Breathe out, and loose: faster draws, truer arrows.");
            N("bw_rain", "Arrow Rain", "arain", 14, 40f, 22f, 0.5f, 16f, 5f).Dmg(0.55f, 0.055f, 5).Sw("over").At(2, 1, "bw_fan").Says("Arrows loosed at the sky come down on a patch of ground.");
            N("bw_dead", "Deadeye", "passive", 15, 0f, 0f, 0f).Mod("crit", 1f, 0.5f).Mod("ppen", 3f, 1f).At(3, 2, "bw_breath").Says("The gap in the armour is the whole target.");
            N("bw_phoenix", "Phoenix Arrow", "bline", 18, 56f, 30f, 0.7f, 20f).Dmg(3.2f, 0.28f).Rid("burn", 0.15f, 0.02f).At(3, 1, "bw_rain").Says("An arrow of fire that passes through everything on its way and leaves it burning.");

            // ---- Longsword: both hands on the hilt, no shield (STR)
            const float Blade = 3.1f;
            Open("long", "Longsword Arts", "Long", "weapon", new Color(1f, 0.55f, 0.42f),
                "The longsword in both hands: the slowest blows and the heaviest, wide arcs and one stroke that ends a fight. Its blows are physical, so STR makes them stronger. Needs a longsword in hand.");
            N("ls_cleave", "Cleave", "wstrike", 1, 12f, 5f, 0f, Blade).Dmg(1.7f, 0.16f).Sw("over").At(0, 0).Says("The whole blade from above.");
            N("ls_might", "Two-Handed Might", "passive", 2, 0f, 0f, 0f).Mod("atk", 3f, 1f).Mod("phys_dmg", 2f, 1f).At(0, 2).Says("Both hands, all the back.");
            N("ls_arc", "Reaping Arc", "wcone", 3, 18f, 8f, 0f, 0f, 4.6f).Dmg(1.35f, 0.13f).Rid("bleed", 0.08f, 0.012f).Sw("sweep", 170f).At(1, 0, "ls_cleave").Says("A stroke as wide as a scythe's; what it touches bleeds.");
            N("ls_rush", "Bull Rush", "wleap", 6, 22f, 10f, 0f, 13f).Dmg(1.8f, 0.17f).Rid("push", 2.5f, 0.15f).Sw("thrust").At(1, 1, "ls_cleave").Says("Run the enemy down point first and throw it back.");
            N("ls_grit", "Grit", "passive", 5, 0f, 0f, 0f).Mod("hp", 2f, 1f).Mod("def", 2f, 1f).At(1, 2, "ls_might").Says("No shield; no need.");
            N("ls_split", "Earthsplitter", "wslam", 10, 30f, 14f, 0f, Blade, 3.5f).Dmg(1.9f, 0.18f).Rid("stun", 0f, 0f, 1f, 0.1f).Sw("over").At(2, 0, "ls_arc").Says("The blade comes down on the ground itself; all near the enemy are stunned.");
            N("ls_rage", "Blood Rage", "body", 9, 24f, 40f, 0f).Mod("atk", 10f, 1.5f).Mod("aspd", 8f, 1.5f).Lasts(20f, 1f).At(2, 2, "ls_grit").Says("The slow sword stops being slow.");
            N("ls_storm", "Iron Tempest", "wspin", 14, 38f, 16f, 0f, 0f, 5f).Dmg(0.78f, 0.075f, 3).At(2, 1, "ls_rush").Says("Three full turns with the blade held out.");
            N("ls_break", "Armour Breaker", "passive", 15, 0f, 0f, 0f).Mod("ppen", 4f, 1f).Mod("crit", 1f, 0.4f).At(3, 2, "ls_rage").Says("Plate is only slower leather.");
            N("ls_exec", "Executioner", "wstrike", 18, 58f, 30f, 0.5f, Blade).Dmg(4.2f, 0.36f).Rid("sure", 0f, 0f).Sw("over").At(3, 1, "ls_storm").Says("One stroke with nothing held back. Always a critical hit.");

            // ============================================================ fire
            Open("fire", "Fire", "Fire", "element", Skills.Flame, "Burning. Fire skills leave enemies alight and make the caster's blows and spells land harder.");
            Grasp("fire_edge", "Ember Grasp").Rid("burn", 0.06f, 0.01f).Says("The weapon hand takes fire, and the fire goes into every blow.");
            Bolt("fire_bolt", "Cinder Lance").Rid("burn", 0.1f, 0.015f).Says("A lance of fire thrown at one enemy.");
            Pass("fire_pass", "Kindled Spirit").Mod("fire_dmg", 4f, 2f).Mod("res_fire", 4f, 2f).Says("The fire within does not go out.");
            Body("fire_body", "Furnace Heart", "fire_edge").Mod("atk", 6f, 1f).Mod("matk", 6f, 1f).Says("Heat in the blood: every strike and spell lands harder.");
            Wave("fire_wave", "Searing Tide", "fire_bolt").Rid("burn", 0.08f, 0.01f).Says("A tide of flame rolls out from you.");
            Ward("fire_ward", "Ashen Ward", "fire_body").Mod("res_fire", 15f, 2f).Mod("res_cold", 15f, 2f).Says("A shell of ash and ember.");
            var pillar = Old("pillar", "Flame Pillar", 10, 34f, 15f, 14f, 3.5f, true,
                (d, r) => "Fire rises under the enemy: " + Pct(d.PowerAt(r)) + " of your magical attack to all who stand there, and they burn for " + Pct(d.AmtAt(r)) + " four times.",
                SkillActs.Pillar).Dmg(0.9f, 0.1f).Rid("burn", 0.15f, 0.02f).At(2, 1, "fire_wave");
            N("fire_wild", "Wildfire", "curse", 11, 30f, 18f, 0.4f, 14f, 4.5f).Rid("burn", 0.2f, 0.025f).At(2, 2, "fire_pass").Says("Set an enemy and all beside it alight.");
            Rain("fire_rain", "Falling Stars", "pillar").Rid("burn", 0.06f, 0.01f).Says("Burning stones fall on a patch of ground.");
            Cap("fire_cap", "Vermilion Phoenix", "fire_rain").Rid("burn", 0.2f, 0.02f).Says("A bird of fire stoops on the enemy; all around it burn.");

            // ============================================================ cold
            Open("cold", "Cold", "Cold", "element", Skills.Frost, "Slowing and freezing. Cold holds enemies where they stand and hardens the body against blows.");
            Grasp("cold_edge", "Rime Grasp").Rid("slow", 0.25f, 0.02f, 3f).Says("Frost closes over the weapon hand, and its cold goes into every blow.");
            Bolt("cold_bolt", "Glacier Spike").Rid("slow", 0.3f, 0.02f, 3f, 0.2f).Says("A spike of old ice thrown at one enemy.");
            Pass("cold_pass", "Still Water").Mod("cold_dmg", 4f, 2f).Mod("def", 2f, 1f).Says("Calm as a frozen lake.");
            Body("cold_body", "Winter Skin", "cold_edge").Mod("def", 10f, 2f).Mod("mdef", 10f, 2f).Says("Skin like river ice.");
            Old("frost", "Frost Ring", 3, 22f, 12f, 0f, 6f, false,
                (d, r) => "A ring of cold bursts from you: " + Pct(d.PowerAt(r)) + " of your magical attack to everything near, which then moves at half speed for " + Sec(d.RDurAt(r)) + ".",
                SkillActs.FrostRing).Dmg(0.9f, 0.08f).Rid("", 0f, 0f, 4f, 0.5f).At(1, 1, "cold_bolt");
            Ward("cold_ward", "Mirror Ice", "cold_body").Rid("reflect", 0.15f, 0.02f).Mod("res_cold", 15f, 2f).Mod("res_fire", 15f, 2f).Says("A wall of clear ice that gives blows back.");
            Blast("cold_blast", "Shatter", "frost").Rid("stun", 0f, 0f, 1f, 0.1f).Says("Ice bursts under the enemy and holds all it touches.");
            N("cold_deep", "Deep Freeze", "curse", 11, 30f, 24f, 0.5f, 14f).Rid("stun", 0f, 0f, 2.5f, 0.2f).Mod("sunder", 15f, 1.5f).At(2, 2, "cold_pass").Says("One enemy is frozen through; frozen armour is brittle.");
            Rain("cold_rain", "Whiteout", "cold_blast").Rid("slow", 0.4f, 0.02f, 2f).Says("A blizzard over a patch of ground.");
            N("cold_cap", "Heart of Winter", "nova", 18, 60f, 40f, 1f, 0f, 8f).Dmg(3f, 0.25f).Rid("stun", 0f, 0f, 2f, 0.15f).At(4, 1, "cold_rain").Says("Winter itself breaks out of you.");

            // ============================================================ lightning
            Open("lightning", "Lightning", "Lightning", "element", Skills.Spark, "Speed. Fast bolts that leap between enemies, quick feet, and thunder that stuns.");
            Grasp("light_edge", "Storm Grasp").Rid("stun", 0f, 0f, 0.6f, 0.05f).Says("Lightning gathers in the weapon hand and leaps out with every blow.");
            Old("spark", "Spark Bolt", 1, 14f, 3f, 16f, 0f, true,
                (d, r) => "Throw a bolt of lightning for " + Pct(d.PowerAt(r)) + " of your magical attack.", SkillActs.SparkBolt).Dmg(1.4f, 0.14f).At(0, 1);
            Pass("light_pass", "Static Mind").Mod("lightning_dmg", 4f, 2f).Mod("crit", 0.5f, 0.4f).Says("Thought as quick as the flash.");
            Body("light_body", "Quickened Pulse", "light_edge").Mod("aspd", 10f, 2f).Mod("cspd", 10f, 2f).Says("The heart beats like rain: faster blows, faster spells.");
            var chain = N("chain", "Chain Lightning", "chain", 6, 28f, 10f, 0f, 14f, 7f).Dmg(1.3f, 0.12f).At(1, 1, "spark").Says("Lightning that leaps from enemy to enemy.");
            N("light_step", "Fleet Step", "body", 5, 18f, 30f, 0f).Mod("speed", 18f, 2f).Lasts(20f, 1f).At(1, 2, "light_pass").Says("Run as the wind runs.");
            N("light_blink", "Flash Step", "step", 9, 20f, 12f, 0f, 10f).At(2, 2, "light_step").Says("Cross ten paces in a blink.");
            Old("thunder", "Thunderclap", 14, 40f, 20f, 14f, 4f, true,
                (d, r) => "Call a thunderbolt down: " + Pct(d.PowerAt(r)) + " of your magical attack to all it reaches, stunned for " + Sec(d.RDurAt(r)) + ".",
                SkillActs.Thunder).Dmg(1.9f, 0.2f).Rid("stun", 0f, 0f, 1.5f, 0.15f).At(2, 1, "chain");
            var tempest = Old("tempest", "Tempest", 18, 60f, 45f, 0f, 9f, false,
                (d, r) => "For 8 s a storm follows you; ten times lightning strikes an enemy near you for " + Pct(d.PowerAt(r)) + " of your magical attack.",
                SkillActs.Tempest).Dmg(1f, 0.1f, 10).At(3, 1, "thunder");
            tempest.Kind = "buff";
            N("light_cap", "Heaven's Spear", "blast", 20, 64f, 45f, 1f, 16f, 3f).Dmg(4.4f, 0.35f).Rid("stun", 0f, 0f, 2f, 0.2f).At(4, 1, "tempest").Says("One bolt from the top of the sky.");

            // ============================================================ force
            Open("force", "Force", "Force", "element", Skills.Stone, "The weight of the earth: blows that break armour, throw enemies back and stun them.");
            Edge("force_edge", "Weighted Edge").Rid("sunder", 0.08f, 0.01f, 5f).Says("The weapon falls like a stone.");
            Bolt("force_bolt", "Palm Wave").Rid("push", 2f, 0.15f).Says("A wave of force from the open hand.");
            Pass("force_pass", "Unbending").Mod("phys_dmg", 2f, 1.5f).Mod("hp", 2f, 1f).Says("Rooted like a mountain.");
            Body("force_body", "Iron Breath", "force_edge").Mod("ppen", 6f, 1.5f).Mod("mpen", 6f, 1.5f).Says("Breath held and let go: blows and spells pass through armour.");
            Wave("force_wave", "Ground Slam", "force_bolt").Rid("stun", 0f, 0f, 0.8f, 0.08f).Says("Strike the earth; all near you stagger.");
            Ward("force_ward", "Stone Skin", "force_body").Mod("def", 8f, 2f).Says("A skin of living stone.");
            Blast("force_blast", "Quake", "force_wave").Rid("slow", 0.4f, 0.02f, 4f).Says("The ground breaks under the enemy.");
            N("force_break", "Breaking Point", "curse", 11, 28f, 20f, 0.4f, 14f, 4f).Rid("sunder", 0.2f, 0.02f, 8f).At(2, 2, "force_pass").Says("Find the flaw in every armour near the enemy.");
            N("force_rain", "Hundred Palms", "rain", 13, 42f, 22f, 0.7f, 14f, 5f).Dmg(0.55f, 0.055f, 6).At(3, 1, "force_blast").Says("Blow after blow out of the empty air.");
            Cap("force_cap", "Mountain Falls", "force_rain").Rid("stun", 0f, 0f, 2f, 0.15f).Says("The sky comes down on the enemy.");

            // ============================================================ poison
            Open("poison", "Poison", "Poison", "element", Skills.Venom, "Damage that stays: venom that eats life over time and weakens what it touches.");
            Edge("poison_edge", "Venom Edge").Rid("poison", 0.05f, 0.008f).Says("Venom on the blade.");
            Bolt("poison_bolt", "Viper Dart").Dmg(1f, 0.1f).Rid("poison", 0.12f, 0.015f).Says("A dart that keeps on wounding.");
            Pass("poison_pass", "Slow Death").Mod("poison_dmg", 5f, 2.5f).Mod("res_poison", 5f, 2f).Says("Patience is a poison too.");
            Body("poison_body", "Bitter Blood", "poison_edge").Mod("poison_dmg", 10f, 2f).Mod("res_poison", 15f, 2f).Says("Blood no venom can spoil, and venom of your own.");
            Wave("poison_wave", "Miasma", "poison_bolt").Dmg(0.7f, 0.07f).Rid("poison", 0.1f, 0.012f).Says("A foul cloud rolls out from you.");
            Ward("poison_ward", "Antivenom", "poison_body").Mod("res_poison", 25f, 3f).Mod("hpregen", 20f, 5f).Says("The body mends as fast as it is hurt.");
            Blast("poison_blast", "Rot Bloom", "poison_wave").Rid("weaken", 0.15f, 0.01f, 8f).Says("A flower of rot opens under the enemy.");
            N("poison_wither", "Withering Touch", "curse", 11, 28f, 20f, 0.4f, 14f).Rid("weaken", 0.25f, 0.015f, 10f).Mod("slow", 30f, 2f).At(2, 2, "poison_pass").Says("One enemy grows weak and slow.");
            Rain("poison_rain", "Acid Rain", "poison_blast").Rid("poison", 0.06f, 0.008f).Says("A rain that eats what it falls on.");
            Cap("poison_cap", "Plague King", "poison_rain").Dmg(2.4f, 0.2f).Rid("poison", 0.3f, 0.03f).Says("A plague takes the enemy and all around it.");

            // ============================================================ shadow
            Open("shadow", "Shadow", "Shadow", "element", Skills.Dusk, "Critical strikes from the dark, evasion, and curses that leave an enemy helpless.");
            Edge("shadow_edge", "Dusk Edge").Rid("weaken", 0.1f, 0.01f, 5f).Says("The blade drinks the light.");
            Bolt("shadow_bolt", "Night Fang").Dmg(1.5f, 0.15f).Says("A tooth of darkness thrown at one enemy.");
            Pass("shadow_pass", "Keen Dark").Mod("crit", 1f, 0.5f).Mod("shadow_dmg", 3f, 1.5f).Says("Eyes that see where to strike.");
            Body("shadow_body", "Veil", "shadow_edge").Mod("evade", 6f, 1f).Mod("crit", 3f, 0.5f).Says("Half seen: blows miss you, and yours find their mark.");
            Wave("shadow_wave", "Umbral Sweep", "shadow_bolt").Rid("weaken", 0.1f, 0.01f, 6f).Says("Darkness sweeps round you.");
            var step = N("shadow_step", "Shade Walk", "step", 8, 24f, 14f, 0f, 14f).Dmg(1.6f, 0.16f).Rid("sure", 0f, 0f).At(2, 0, "shadow_body").Says("Step through the dark and strike from behind.");
            step.NeedsTarget = true;
            step.Magic = false;
            Blast("shadow_blast", "Eclipse", "shadow_wave").Rid("weaken", 0.2f, 0.01f, 8f).Says("The light goes out over the enemy.");
            N("shadow_mark", "Marked for Night", "curse", 11, 26f, 20f, 0.3f, 16f).Rid("sunder", 0.18f, 0.02f, 10f).Mod("slow", 25f, 2f).At(2, 2, "shadow_pass").Says("One enemy is marked: its guard falls and its feet drag.");
            Rain("shadow_rain", "Thousand Shadows", "shadow_blast").Says("Shadows fall like knives.");
            Cap("shadow_cap", "Moonless Hour", "shadow_rain").Rid("weaken", 0.35f, 0.015f, 10f).Says("The darkest hour falls on the enemy and all around it.");

            // ============================================================ blood
            Open("blood", "Blood", "Blood", "element", Skills.Crimson, "Life for life: skills that return damage as health and make the body stronger.");
            Edge("blood_edge", "Crimson Edge").Rid("leech", 0.5f, 0.03f).Says("The blade drinks.");
            Bolt("blood_bolt", "Blood Lance").Dmg(1.3f, 0.13f).Rid("leech", 0.3f, 0.02f).Says("A lance that brings life back to you.");
            Pass("blood_pass", "Thick Blood").Mod("hp", 3f, 1.5f).Mod("hpregen", 10f, 5f).Says("Hard to kill.");
            Body("blood_body", "Battle Fever", "blood_edge").Mod("atk", 8f, 1.5f).Mod("aspd", 8f, 1.5f).Says("The pulse quickens: harder and faster blows.");
            Wave("blood_wave", "Red Tide", "blood_bolt").Rid("bleed", 0.08f, 0.01f).Says("A red wave opens every wound near you.");
            Ward("blood_ward", "Blood Pact", "blood_body").Dmg(0.2f, 0.025f).Mod("hpregen", 30f, 5f).Says("Your own blood stands guard.");
            Blast("blood_blast", "Hemorrhage", "blood_wave").Rid("bleed", 0.18f, 0.02f).Says("Wounds that will not close.");
            N("blood_trans", "Transfusion", "heal", 11, 34f, 30f, 0.4f).Dmg(0.15f, 0.02f).Rid("regen", 0.02f, 0.002f, 6f).At(2, 2, "blood_pass").Says("Life drawn back into the body.");
            Rain("blood_rain", "Crimson Storm", "blood_blast").Rid("leech", 0.15f, 0.01f).Says("A red rain that feeds you.");
            Cap("blood_cap", "Sanguine Lord", "blood_rain").Rid("leech", 0.4f, 0.02f).Says("Take the life of all around the enemy for your own.");

            // ============================================================ spirit
            Open("spirit", "Spirit", "Spirit", "element", Skills.Soul, "Healing, mana and wards; the calm that makes magic strike harder.");
            Edge("spirit_edge", "Soul Edge").Rid("mana", 0.5f, 0.03f).Says("Every blow gives mana back.");
            Bolt("spirit_bolt", "Spirit Arrow").Says("An arrow of clear light.");
            Pass("spirit_pass", "Deep Well").Mod("mp", 3f, 1.5f).Mod("mpregen", 10f, 5f).Mod("cspd", 2f, 1f).Says("A well that does not run dry.");
            Body("spirit_body", "Clear Mind", "spirit_edge").Mod("matk", 8f, 1.5f).Mod("mpregen", 30f, 5f).Says("A still mind casts true.");
            N("spirit_heal", "Mending Light", "heal", 4, 26f, 14f, 0.5f).Dmg(0.12f, 0.02f).Rid("regen", 0.015f, 0.002f, 5f).At(1, 1, "spirit_bolt").Says("Light that closes wounds.");
            Ward("spirit_ward", "Guardian Spirit", "spirit_body").Mod("res_all", 10f, 1.5f).Says("An ancestor stands beside you.");
            Blast("spirit_blast", "Judgement", "spirit_heal").Rid("stun", 0f, 0f, 0.6f, 0.06f).Says("Light falls on the enemy.");
            N("spirit_wind", "Second Wind", "heal", 11, 10f, 45f, 0.3f).Rid("mana", 0.25f, 0.025f).At(2, 2, "spirit_pass").Says("Breathe, and the mana returns.");
            Rain("spirit_rain", "Hymn of Stars", "spirit_blast").Says("Stars fall where you sing them down.");
            N("spirit_cap", "Ancestors' Blessing", "body", 18, 70f, 90f, 1f).Mod("atk", 10f, 1.5f).Mod("matk", 10f, 1.5f).Mod("def", 10f, 1.5f).Mod("mdef", 10f, 1.5f).Lasts(30f, 2f)
                .At(4, 1, "spirit_rain").Says("All who came before lend you their strength.");

            // ============================================================ dragon
            Open("dragon", "Dragon", "Dragon", "element", Skills.Wyrm, "The dragon's might: the heaviest blows of arm and spell, scales against harm, and a roar that stuns.");
            Edge("dragon_edge", "Dragon Fang").Dmg(0.2f, 0.025f).Rid("burn", 0.06f, 0.01f).Says("The weapon bites like a dragon.");
            Bolt("dragon_bolt", "Dragon's Breath").Dmg(1.6f, 0.16f).Rid("burn", 0.08f, 0.01f).Says("A breath of jade fire.");
            Pass("dragon_pass", "Dragon Blood").Mod("atk", 2f, 1f).Mod("matk", 2f, 1f).Says("Old blood wakes.");
            Body("dragon_body", "Dragon Scales", "dragon_edge").Mod("def", 8f, 1.5f).Mod("mdef", 8f, 1.5f).Mod("res_all", 6f, 1f).Says("Scales no blade likes.");
            Wave("dragon_wave", "Tail Sweep", "dragon_bolt").Rid("push", 2.5f, 0.1f).Says("A sweep that throws back all near you.");
            Ward("dragon_ward", "Dragon Pearl", "dragon_body").Dmg(0.18f, 0.02f).Says("The pearl a dragon guards now guards you.");
            Blast("dragon_blast", "Dragon's Roar", "dragon_wave").Rid("stun", 0f, 0f, 1f, 0.1f).Says("A roar that stops the heart.");
            N("dragon_eye", "Dragon's Eye", "body", 11, 30f, 60f, 0f).Mod("crit", 5f, 0.6f).Mod("ppen", 6f, 1f).Mod("mpen", 6f, 1f).Lasts(25f, 1f).At(2, 2, "dragon_pass").Says("See as a dragon sees: nothing is hidden, nothing is safe.");
            Rain("dragon_rain", "Sky Serpent", "dragon_blast").Says("A serpent of cloud strikes again and again.");
            Cap("dragon_cap", "Jade Dragon", "dragon_rain").Dmg(4f, 0.32f).Rid("burn", 0.2f, 0.02f).Says("The Jade Dragon itself comes down on the enemy.");

            // ============================================================ past the old summit: mastery 30 and 40
            // every mastery has one more art at 30 and a master's passive at 40 (the last tiles of its second and third lines)
            High("weapon", "Lotus Tempest", "wspin", 0f, 5.2f, 0.95f, 0.06f, 4, "bleed", 0.1f, 0.01f, 0f, "sweep",
                "Four turns of the jian, each one a ring of cuts; what it touches bleeds.", "Sword Saint", "mag_dmg", "The sword is no longer held; it is meant.");
            High("special", "Rampart Breaker", "wslam", 2.9f, 4.2f, 2.6f, 0.17f, 1, "stun", 0f, 0f, 1.2f, "over",
                "Shield and dao come down together; the ground gives, and all near the enemy are stunned.", "Warden of the Wall", "phys_dmg", "Where you stand is a gate, and it is shut.");
            High("spear", "Skyfall Dragon", "wleap", 14f, 4.5f, 2.8f, 0.18f, 1, "stun", 0f, 0f, 1.2f, "over",
                "Leap higher than the banners and fall point first on the enemy; all at the landing are stunned.", "Dragon's Spine", "mag_dmg", "The shaft is one bone with the arm.");
            High("bow", "Storm of Arrows", "arain", 18f, 6.5f, 0.7f, 0.045f, 8, "slow", 0.3f, 0.01f, 3f, "over",
                "Eight flights of arrows darken a patch of ground; whatever lives walks slowly out of it.", "Eagle's Patience", "phys_dmg", "The arrow has already struck; the bow only says so.");
            High("long", "Ruinous Arc", "wcone", 0f, 5.6f, 3.1f, 0.2f, 1, "sunder", 0.2f, 0.012f, 8f, "sweep",
                "One stroke through everything in front of you; armour it meets is opened.", "Iron Mountain", "phys_dmg", "Nothing that swings this slowly should hit this hard.");
            High("fire", "Sun's Descent", "rain", 15f, 6.5f, 0.85f, 0.05f, 8, "burn", 0.08f, 0.008f, 0f, "",
                "The sky burns over a patch of ground, eight times.", "Heart of Cinders", "fire_dmg", "What you carry can no longer be put out.");
            High("cold", "Winter's Court", "rain", 15f, 6.5f, 0.85f, 0.05f, 8, "slow", 0.4f, 0.01f, 3f, "",
                "Eight falls of ice; nothing under them moves freely.", "Still Water", "cold_dmg", "Cold enough to stop a thought.");
            High("lightning", "Heaven's Loom", "rain", 15f, 6.5f, 0.85f, 0.05f, 8, "stun", 0f, 0f, 0.5f, "",
                "Lightning weaves a patch of ground, eight threads of it.", "Storm Vein", "lightning_dmg", "The storm runs in the arm.");
            High("force", "World's Weight", "rain", 15f, 6.5f, 0.9f, 0.05f, 8, "sunder", 0.1f, 0.006f, 8f, "",
                "Eight stones the size of carts; armour does not outlast them.", "Deep Root", "force_dmg", "The mountain does not hurry.");
            High("poison", "Hundred Venoms", "rain", 15f, 6.5f, 0.7f, 0.045f, 8, "poison", 0.08f, 0.008f, 0f, "",
                "A rain of every poison there is.", "Black Blood", "poison_dmg", "Nothing that bites you lives long.");
            High("shadow", "Night Without End", "rain", 15f, 6.5f, 0.85f, 0.05f, 8, "weaken", 0.2f, 0.008f, 8f, "",
                "Eight falls of darkness; those under it strike like tired men.", "Unseen Hand", "shadow_dmg", "The blow comes from where nobody is.");
            High("blood", "Red Monsoon", "rain", 15f, 6.5f, 0.8f, 0.05f, 8, "leech", 0.2f, 0.01f, 0f, "",
                "Eight red rains, and each one feeds you.", "Old Blood", "blood_dmg", "The body remembers every wound and is owed for each.");
            High("spirit", "Choir of Lanterns", "rain", 15f, 6.5f, 0.85f, 0.05f, 8, "stun", 0f, 0f, 0.4f, "",
                "Eight lights come down singing.", "Clear Bell", "spirit_dmg", "A mind with nothing in the way.");
            High("dragon", "Nine Dragons", "rain", 15f, 6.5f, 0.95f, 0.055f, 8, "burn", 0.08f, 0.008f, 0f, "",
                "The dragons of the nine rivers come down on one patch of ground.", "Dragon's Pearl", "dragon_dmg", "The pearl under the chin, where the strength is kept.");

            // ============================================================ the five builds: the weapon in the hand
            foreach (var t in Arms.Types) Skills.Builds.Add(new BuildDef { Id = t.Id, Name = t.Name, Text = t.Text });
            // the masteries in the builds' order, then the elements
            var order = new System.Collections.Generic.Dictionary<string, int>();
            for (int i = 0; i < Arms.Types.Count; i++) order[Arms.Types[i].Mastery] = i;
            for (int i = 0; i < Skills.Elements.Length; i++) order[Skills.Elements[i]] = 10 + i;
            Skills.Masteries.Sort((a, b) => (order.TryGetValue(a.Id, out int x) ? x : 99).CompareTo(order.TryGetValue(b.Id, out int y) ? y : 99));
        }
    }
}
