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
    /// Each element's tree has the same bones (an edge on the weapon, a bolt,
    /// a strengthening, a wave, a passive, a ward, a blast, a special art, a
    /// rain and a master skill) with its own marks: fire burns, cold slows and
    /// freezes, lightning is quick and stuns, force breaks armour and throws,
    /// poison lingers and weakens, shadow strikes critically and curses, blood
    /// returns life, spirit heals and wards, the dragon hits hardest.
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
            d.Magic = d.Element != "" && act != "imbue" && act != "ward";
            d.NeedsTarget = act == "bolt" || act == "strike" || act == "blast" || act == "rain" || act == "chain" || act == "curse";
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
        static SkillDef Bolt(string id, string name) => N(id, name, "bolt", 1, 14f, 3f, 0.3f, 16f).Dmg(1.4f, 0.14f).At(0, 1);
        static SkillDef Pass(string id, string name) => N(id, name, "passive", 2, 0f, 0f, 0f).At(0, 2);
        static SkillDef Body(string id, string name, string pre) => N(id, name, "body", 4, 22f, 45f, 0f).Lasts(30f, 2f).At(1, 0, pre);
        static SkillDef Wave(string id, string name, string pre) => N(id, name, "nova", 4, 22f, 9f, 0.2f, 0f, 5.5f).Dmg(1f, 0.09f).At(1, 1, pre);
        static SkillDef Ward(string id, string name, string pre) => N(id, name, "ward", 8, 30f, 40f, 0f).Dmg(0.14f, 0.02f).Lasts(15f, 1f).At(2, 0, pre);
        static SkillDef Blast(string id, string name, string pre) => N(id, name, "blast", 8, 32f, 12f, 0.5f, 14f, 3.5f).Dmg(1.7f, 0.16f).At(2, 1, pre);
        static SkillDef Rain(string id, string name, string pre) => N(id, name, "rain", 13, 42f, 22f, 0.7f, 14f, 5f).Dmg(0.6f, 0.06f, 5).At(3, 1, pre);
        static SkillDef Cap(string id, string name, string pre) => N(id, name, "blast", 18, 60f, 40f, 1f, 14f, 5.5f).Dmg(3.6f, 0.3f).At(4, 1, pre);

        static string Pct(float x) => Mathf.RoundToInt(x * 100f) + "%";
        static string Sec(float x) => x.ToString("0.#") + " s";

        public static void Fill()
        {
            const float Melee = 2.7f;

            // ============================================================ the weapon
            Open("weapon", "Blade Arts", "Weapon", "weapon", new Color(1f, 0.62f, 0.5f),
                "The sword itself: cuts, sweeps and lunges. Its skills strike with physical attack, so STR makes them stronger.");
            Old("twin", "Twin Cut", 1, 12f, 4f, Melee, 0f, true,
                (d, r) => "Two quick cuts, each for " + Pct(d.PowerAt(r)) + " of your physical attack.", SkillActs.Twin).Dmg(0.8f, 0.08f, 2).At(0, 0);
            Old("crescent", "Crescent Sweep", 3, 18f, 8f, 0f, 4.2f, false,
                (d, r) => "A wide sweep: " + Pct(d.PowerAt(r)) + " of your physical attack to every enemy in front of you.", SkillActs.Crescent).Dmg(1.25f, 0.12f).At(1, 0, "twin");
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
            N("w_honed", "Honed Edge", "passive", 2, 0f, 0f, 0f).Mod("atk", 2f, 1f).At(0, 2).Says("An edge kept keen.");
            N("w_footing", "Sure Footing", "passive", 5, 0f, 0f, 0f).Mod("hit", 3f, 2f).Mod("parry", 3f, 2f).At(1, 2, "w_honed").Says("Feet that find their place.");
            N("w_dance", "Sword Dance", "body", 9, 24f, 40f, 0f).Mod("aspd", 12f, 2f).Mod("speed", 5f, 1f).Lasts(20f, 1f).At(2, 2, "w_footing").Says("The blade and the feet move as one.");
            N("w_tempo", "Killing Tempo", "passive", 15, 0f, 0f, 0f).Mod("crit", 1f, 0.5f).Mod("ppen", 3f, 1f).At(3, 2, "w_dance").Says("Every opening is taken.");

            // ============================================================ fire
            Open("fire", "Fire", "Fire", "element", Skills.Flame, "Burning. Fire skills leave enemies alight and make the caster's blows and spells land harder.");
            Edge("fire_edge", "Ember Edge").Rid("burn", 0.06f, 0.01f).Says("Fire runs along the weapon.");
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
            Edge("cold_edge", "Rime Edge").Rid("slow", 0.25f, 0.02f, 3f).Says("Frost creeps along the weapon.");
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
            Edge("light_edge", "Storm Edge").Rid("stun", 0f, 0f, 0.6f, 0.05f).Says("Sparks crawl along the weapon.");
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

            // ============================================================ the guardian's special arts
            Open("special", "Guardian Arts", "Special", "special", new Color(1f, 0.86f, 0.45f),
                "The guardian's arts: the shield, the set stance, the healing breath and the war cry. They hold the line whatever else is learned.");
            Old("bash", "Shield Bash", 1, 12f, 8f, Melee, 0f, true,
                (d, r) => "Strike with the shield for " + Pct(d.PowerAt(r)) + " of your physical attack and stun for " + Sec(d.RDurAt(r)) + ".", SkillActs.Bash)
                .Dmg(1.1f, 0.1f).Rid("", 0f, 0f, 1.2f, 0.2f).At(0, 0);
            var stance = Old("stance", "Iron Stance", 3, 20f, 30f, 0f, 0f, false,
                (d, r) => "Set your feet: " + Pct(d.AmtAt(r)) + " more defence for 20 s.", SkillActs.Stance).Rid("", 0.2f, 0.04f).At(1, 0, "bash");
            stance.Kind = "buff";
            Old("breath", "Mending Breath", 6, 30f, 20f, 0f, 0f, false,
                (d, r) => "Heal " + Pct(d.AmtAt(r)) + " of your life at once and 2% more each second for 5 s.", SkillActs.Breath).Rid("", 0.1f, 0.02f).At(1, 1, "bash");
            Old("charge", "Bulwark Charge", 10, 26f, 14f, 13f, 2.8f, true,
                (d, r) => "Rush shield first into the enemy: " + Pct(d.PowerAt(r)) + " to all at the landing, thrown back and stunned for 1 s.", SkillActs.Charge)
                .Dmg(1.2f, 0.12f).At(2, 0, "stance");
            var thorns = Old("thorns", "Thorn Guard", 14, 36f, 40f, 0f, 0f, false,
                (d, r) => "For 10 s a ward takes up to " + Pct(d.PowerAt(r)) + " of your life in blows, and " + Pct(d.AmtAt(r)) + " of every blow is returned.", SkillActs.Thorns)
                .Dmg(0.12f, 0.03f).Rid("", 0.25f, 0.05f).At(2, 1, "breath");
            thorns.Kind = "buff";
            thorns.Act = "ward";
            var cry = Old("cry", "War Cry", 18, 45f, 60f, 0f, 8f, false,
                (d, r) => "For 15 s: " + Pct(d.AmtAt(r)) + " more attack and " + Pct(0.06f + 0.01f * (r - 1)) + " more critical chance. Enemies who hear it hit 15% weaker for 8 s.", SkillActs.Cry)
                .Rid("", 0.15f, 0.03f).At(3, 0, "charge");
            cry.Kind = "buff";
            N("g_bulwark", "Bulwark", "passive", 2, 0f, 0f, 0f).Mod("def", 2f, 1f).Mod("block", 2f, 1f).At(0, 2).Says("The shield is part of the arm.");
            N("g_vigour", "Vigour", "passive", 5, 0f, 0f, 0f).Mod("hp", 2f, 1f).Mod("hpregen", 10f, 5f).At(1, 2, "g_bulwark").Says("A body that does not tire.");
            N("g_resolve", "Resolve", "passive", 9, 0f, 0f, 0f).Mod("res_all", 3f, 1.5f).Mod("mdef", 3f, 1.5f).At(2, 2, "g_vigour").Says("Neither fire nor frost turns you.");
            N("g_stand", "Last Stand", "heal", 15, 40f, 90f, 0f).Dmg(0.25f, 0.03f).At(3, 2, "g_resolve").Says("On the edge of falling, rise.");

            // ============================================================ the eighteen builds: nine elements, two ways each
            string[][] names =
            {
                new[] { "fire", "Ember Blade", "Pyre Sage", "a burning sword", "fire called from afar" },
                new[] { "cold", "Frost Warden", "Winter Sage", "a sword of rime that slows what it cuts", "ice and blizzards that hold enemies still" },
                new[] { "lightning", "Storm Blade", "Tempest Caller", "the fastest sword and the quickest feet", "bolts that leap from enemy to enemy" },
                new[] { "force", "Iron Fist", "Earthshaker", "blows that break armour", "the earth itself thrown at the enemy" },
                new[] { "poison", "Viper Blade", "Plague Doctor", "a venomed edge and a long fight", "clouds and rains that wear enemies away" },
                new[] { "shadow", "Night Blade", "Umbral Sage", "critical strikes from behind", "curses and darkness" },
                new[] { "blood", "Crimson Reaver", "Blood Seer", "a sword that feeds its bearer", "spells that take life and give it back" },
                new[] { "spirit", "Spirit Knight", "Soul Mender", "a guarded fighter who never runs dry", "healing, wards and holy light" },
                new[] { "dragon", "Dragon Knight", "Dragon Sage", "the heaviest blows there are", "the dragon's breath and roar" },
            };
            foreach (var n in names)
            {
                string el = Skills.ElementName(n[0]);
                Skills.Builds.Add(new BuildDef
                {
                    Id = n[0] + "_blade", Name = n[1], Element = n[0], Focus = "weapon", StrShare = 0.8f,
                    Text = "Blade Arts with " + el + ": " + n[3] + ". Most points into STR.",
                });
                Skills.Builds.Add(new BuildDef
                {
                    Id = n[0] + "_sage", Name = n[2], Element = n[0], Focus = "spell", StrShare = 0.2f,
                    Text = el + " with the Guardian Arts: " + n[4] + ". Most points into INT.",
                });
            }
        }
    }
}
