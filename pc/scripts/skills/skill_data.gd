class_name SkillData
## Single source of truth of the skill system (chapter 1, level cap 24): the six
## masteries, the three builds and every skill with its numbers per level.
## The Skill Window, the tooltips, the hotbar and the combat code all read
## these tables through the functions below; nothing else holds skill numbers.
##
## A skill's per-level numbers live in "v": [value at level 1, value at level
## 10] (linear in between) or a single value for every level. Percentages are
## whole numbers (140 = 140 %). Damage: "phys" % of physical attack, "mag" %
## of magical attack, "elem" % of magical attack as the skill's element.

const CHAPTER_CAP := 24          # character and mastery level cap of chapter 1
const MAX_SKILL_LEVEL := 10
const START_SP := 60             # skill points of a new character
const MASTERY_TOTAL_PER_LEVEL := 3   # total mastery levels allowed = character level × 3

## ------------------------------------------------------------------ masteries
const MASTERIES := {
	"shadowblade": {"name": "Shadowblade", "color": Color("b0202e"), "dark": Color("3a070c"), "kind": "weapon", "weapon": "melee",
		"icon": "mastery_shadowblade", "desc": "Close-range blade arts: fast consecutive strikes, bleeding wounds, deadly criticals and whirling area cuts."},
	"arcanum": {"name": "Arcanum", "color": Color("8c2caa"), "dark": Color("22062e"), "kind": "weapon", "weapon": "melee",
		"icon": "mastery_arcanum", "desc": "The sword joined with arcane power: heavy strikes, energy waves, rune circles and the art of guiding meteors."},
	"marksman": {"name": "Phantom Marksman", "color": Color("1f9d62"), "dark": Color("062a19"), "kind": "weapon", "weapon": "bow",
		"icon": "mastery_marksman", "desc": "The bow at any distance: precision and critical shots, volleys of two or three arrows, piercing and elemental arrows."},
	"inferno": {"name": "Inferno", "color": Color("ec6a1a"), "dark": Color("3d1203"), "kind": "element", "element": "fire",
		"icon": "mastery_inferno", "desc": "Fire: burning weapons, flame bolts and explosions, burns that keep hurting, and the meteor from the sky."},
	"frostborn": {"name": "Frostborn", "color": Color("3fa9e6"), "dark": Color("062236"), "kind": "element", "element": "ice",
		"icon": "mastery_frostborn", "desc": "Ice: frozen weapons, shards and novas that slow and freeze, and ice shields that absorb damage."},
	"stormcaller": {"name": "Stormcaller", "color": Color("684eff"), "dark": Color("0c0842"), "kind": "element", "element": "light",
		"icon": "mastery_stormcaller", "desc": "Lightning: charged weapons, strikes from the sky, chains between enemies, storms, stuns and speed."},
}
const MASTERY_ORDER := ["shadowblade", "arcanum", "marksman", "inferno", "frostborn", "stormcaller"]

## ------------------------------------------------------------------ builds
## Which masteries (and skills) each build may learn. Change compatibility here.
##   classes:  the character classes that can take the build
##   exclude:  skills of allowed masteries the build still cannot learn
const BUILDS := {
	"shadow_reaper": {"name": "Shadow Reaper", "primary": "shadowblade", "color": Color("b0202e"), "icon": "build_shadow_reaper",
		"masteries": ["shadowblade", "inferno", "stormcaller"], "classes": ["eastern", "western"],
		"exclude": ["in_meteor", "in_meteor_plus", "st_thunderstorm", "st_wrath"],
		"desc": "A close-range killer: fast blade combos, bleeding, critical strikes, with fire and lightning as support.",
		"identity": ["Close-range combat", "Fast attacks", "Physical damage", "Bleeding", "Critical strikes", "Fire and Lightning support"]},
	"arcane_destroyer": {"name": "Arcane Destroyer", "primary": "arcanum", "color": Color("8c2caa"), "icon": "build_arcane_destroyer",
		"masteries": ["arcanum", "inferno", "frostborn", "stormcaller"], "classes": ["eastern", "western"],
		"exclude": [],
		"desc": "Sword and sorcery: high magical damage, area attacks and meteors, with all three elements.",
		"identity": ["Sword and magic", "High magical damage", "Fire, Frost and Lightning", "Area damage", "Meteor attacks", "Magical enhancements"]},
	"phantom_ranger": {"name": "Phantom Ranger", "primary": "marksman", "color": Color("1f9d62"), "icon": "build_phantom_ranger",
		"masteries": ["marksman", "inferno", "frostborn", "stormcaller"], "classes": ["archer"],
		"exclude": ["in_meteor", "in_meteor_plus", "in_blaze_strike", "in_blazing_fury", "fr_frost_strike", "fr_blizzard", "st_wrath"],
		"desc": "Death from afar: critical, piercing and multiple arrows, with fire, frost and lightning arrows.",
		"identity": ["Long-range combat", "Critical attacks", "Piercing arrows", "Multiple arrows", "Fire, Frost and Lightning arrows"]},
}
const BUILD_ORDER := ["shadow_reaper", "arcane_destroyer", "phantom_ranger"]
const DEFAULT_BUILD := {"eastern": "shadow_reaper", "western": "arcane_destroyer", "archer": "phantom_ranger"}

const TIER_NAMES := ["Basic", "Advanced", "Expert", "Master", "Ultimate"]
const ELEMENT_NAMES := {"phys": "Physical", "arcane": "Arcane", "fire": "Fire", "ice": "Frost", "light": "Lightning"}
const ELEMENT_COLORS := {"phys": Color("e8e2d4"), "arcane": Color("ff96eb"), "fire": Color("ff8a3a"), "ice": Color("8fd8ff"), "light": Color("bfeaff")}

## ------------------------------------------------------------------ skills
## kind: active | buff | passive.  act (active): strike, shot, bolt, wave, nova,
## blast, meteor, storm, chain, infuse, shield.  "mods": the v-keys a passive
## or buff adds to the character (see MOD_INFO).
const SKILLS := {
	# ======================= SHADOWBLADE =======================
	"sb_twin_fang": {"name": "Twin Fang", "m": "shadowblade", "kind": "active", "act": "strike", "row": 0, "col": 0, "lv": 1, "pre": [],
		"icon": "crossed-slashes", "el": "phys", "anim": "Sword_Regular_Combo", "fx": "slash",
		"desc": "Two lightning-fast cuts at one enemy.",
		"v": {"mp": [10, 28], "cd": 3.0, "range": "weapon", "hits": 2, "phys": [70, 115]}},
	"sb_edge_discipline": {"name": "Edge Discipline", "m": "shadowblade", "kind": "passive", "row": 0, "col": 2, "lv": 1, "pre": [],
		"icon": "sword-brandish", "el": "phys", "desc": "Years of drilling: more physical damage with every attack.",
		"v": {"phys_dmg": [3, 15]}, "mods": ["phys_dmg"]},
	"sb_razor_flurry": {"name": "Razor Flurry", "m": "shadowblade", "kind": "active", "act": "strike", "row": 1, "col": 0, "lv": 4, "pre": ["sb_twin_fang"],
		"icon": "spinning-blades", "el": "phys", "anim": "Sword_Heavy_Combo", "fx": "slash",
		"desc": "A storm of rapid slashes on one enemy.",
		"v": {"mp": [18, 42], "cd": 6.0, "range": "weapon", "hits": 4, "phys": [40, 66]}},
	"sb_crimson_gash": {"name": "Crimson Gash", "m": "shadowblade", "kind": "active", "act": "strike", "row": 1, "col": 1, "lv": 6, "pre": ["sb_twin_fang"],
		"icon": "dripping-blade", "el": "phys", "anim": "Sword_Attack", "fx": "slash",
		"desc": "A deep cut that leaves the enemy bleeding.",
		"v": {"mp": [16, 38], "cd": 8.0, "range": "weapon", "hits": 1, "phys": [120, 190], "bleed_ch": [45, 85], "bleed_dur": 6.0, "bleed_dps": [14, 32]}},
	"sb_quickened_blade": {"name": "Quickened Blade", "m": "shadowblade", "kind": "passive", "row": 1, "col": 2, "lv": 8, "pre": ["sb_edge_discipline"],
		"icon": "sword-spin", "el": "phys", "desc": "Lighter footwork and wrists: faster attacks.",
		"v": {"aspd": [3, 15]}, "mods": ["aspd"]},
	"sb_executioner": {"name": "Executioner's Drop", "m": "shadowblade", "kind": "active", "act": "strike", "row": 2, "col": 0, "lv": 10, "pre": ["sb_razor_flurry"],
		"icon": "blade-fall", "el": "phys", "anim": "Sword_Regular_C", "fx": "heavy",
		"desc": "A heavy leaping blow with the whole body's weight behind it.",
		"v": {"mp": [30, 64], "cast": 0.5, "cd": 12.0, "range": "weapon", "hits": 1, "phys": [220, 420]}},
	"sb_cutthroat": {"name": "Cutthroat Strike", "m": "shadowblade", "kind": "active", "act": "strike", "row": 2, "col": 1, "lv": 13, "pre": ["sb_crimson_gash"],
		"icon": "sword-wound", "el": "phys", "anim": "Sword_Dash", "fx": "slash",
		"desc": "A strike at the weak spot that very often lands critically.",
		"v": {"mp": [28, 58], "cd": 10.0, "range": "weapon", "hits": 1, "phys": [150, 260], "crit": [20, 50]}},
	"sb_reaper_whirl": {"name": "Reaper's Whirl", "m": "shadowblade", "kind": "active", "act": "nova", "row": 3, "col": 0, "lv": 15, "pre": ["sb_executioner"],
		"icon": "whirlwind", "el": "phys", "anim": "Sword_Regular_Combo", "fx": "whirl",
		"desc": "Spin with the blade out and cut every enemy around you three times.",
		"v": {"mp": [40, 80], "cd": 14.0, "radius": [3.5, 5.0], "targets": [5, 8], "hits": 3, "phys": [50, 90]}},
	"sb_killing_intent": {"name": "Killing Intent", "m": "shadowblade", "kind": "buff", "row": 3, "col": 1, "lv": 18, "pre": ["sb_cutthroat"],
		"icon": "dread-skull", "el": "phys", "anim": "Idle_Shield_Break",
		"desc": "Focus on the kill: more attack power and critical chance for a while.",
		"v": {"mp": [45, 80], "cd": 90.0, "dur": 600.0, "atk": [5, 20], "crit": [5, 15]}, "mods": ["atk", "crit"]},
	"sb_thousand_cuts": {"name": "Thousand Cuts", "m": "shadowblade", "kind": "active", "act": "strike", "row": 4, "col": 0, "lv": 22, "pre": ["sb_reaper_whirl", "sb_killing_intent"],
		"icon": "lightning-slashes", "el": "phys", "anim": "Sword_Heavy_Combo", "fx": "slash",
		"desc": "Ultimate: eight cuts too fast to see; the target always bleeds.",
		"v": {"mp": [80, 130], "cast": 0.3, "cd": 30.0, "range": "weapon", "hits": 8, "phys": [45, 80], "bleed_ch": 100, "bleed_dur": 8.0, "bleed_dps": [25, 45]}},

	# ======================= ARCANUM =======================
	"ar_runic_cleave": {"name": "Runic Cleave", "m": "arcanum", "kind": "active", "act": "strike", "row": 0, "col": 0, "lv": 1, "pre": [],
		"icon": "rune-sword", "el": "arcane", "anim": "Sword_Attack", "fx": "arcane_slash",
		"desc": "A powerful sword blow carried by a glowing rune.",
		"v": {"mp": [12, 30], "cd": 4.0, "range": "weapon", "hits": 1, "phys": [120, 200], "mag": [30, 60]}},
	"ar_sword_attunement": {"name": "Sword Attunement", "m": "arcanum", "kind": "passive", "row": 0, "col": 2, "lv": 1, "pre": [],
		"icon": "swords-emblem", "el": "phys", "desc": "Sword mastery: more physical damage and attack power.",
		"v": {"phys_dmg": [2, 11], "atk": [1, 10]}, "mods": ["phys_dmg", "atk"]},
	"ar_arcane_slash": {"name": "Arcane Slash", "m": "arcanum", "kind": "active", "act": "strike", "row": 1, "col": 0, "lv": 4, "pre": ["ar_runic_cleave"],
		"icon": "energy-sword", "el": "arcane", "anim": "Sword_Regular_B", "fx": "arcane_slash",
		"desc": "The blade becomes pure arcane force: a magical cut.",
		"v": {"mp": [18, 42], "cd": 6.0, "range": "weapon", "hits": 1, "mag": [140, 240]}},
	"ar_wellspring": {"name": "Arcane Wellspring", "m": "arcanum", "kind": "passive", "row": 1, "col": 2, "lv": 6, "pre": ["ar_sword_attunement"],
		"icon": "magic-swirl", "el": "arcane", "desc": "A deeper well of power: more magical damage.",
		"v": {"mag_dmg": [3, 15], "matk": [1, 10]}, "mods": ["mag_dmg", "matk"]},
	"ar_astral_wave": {"name": "Astral Wave", "m": "arcanum", "kind": "active", "act": "wave", "row": 2, "col": 0, "lv": 8, "pre": ["ar_arcane_slash"],
		"icon": "wave-strike", "el": "arcane", "anim": "Sword_Regular_C", "fx": "wave",
		"desc": "Release an energy wave that runs forward through several enemies.",
		"v": {"mp": [24, 54], "cd": 9.0, "range": 12.0, "speed": 22.0, "pierce": [4, 7], "mag": [110, 190]}},
	"ar_spellblade": {"name": "Spellblade Strike", "m": "arcanum", "kind": "active", "act": "strike", "row": 2, "col": 1, "lv": 11, "pre": ["ar_arcane_slash"],
		"icon": "sparkling-sabre", "el": "arcane", "anim": "Sword_Regular_Combo", "fx": "arcane_slash",
		"desc": "Steel and spell in one strike: physical and magical damage together.",
		"v": {"mp": [28, 60], "cd": 10.0, "range": "weapon", "hits": 1, "phys": [100, 160], "mag": [100, 170]}},
	"ar_rune_circle": {"name": "Rune Circle", "m": "arcanum", "kind": "active", "act": "nova", "row": 3, "col": 0, "lv": 14, "pre": ["ar_astral_wave"],
		"icon": "magic-gate", "el": "arcane", "anim": "Sword_Heavy_Combo", "fx": "rune",
		"desc": "Drive the sword into the ground: a circle of runes bursts under every enemy around you.",
		"v": {"mp": [38, 78], "cd": 14.0, "radius": [4.0, 5.5], "targets": [6, 10], "mag": [90, 150]}},
	"ar_starfall_sigil": {"name": "Starfall Sigil", "m": "arcanum", "kind": "passive", "row": 3, "col": 2, "lv": 17, "pre": ["ar_rune_circle"],
		"icon": "falling-star", "el": "fire", "desc": "Arcane guidance for meteors: Skyfall Meteor deals more damage over a wider area.",
		"v": {"meteor_dmg": [10, 40], "meteor_radius": [0.5, 1.5]}, "mods": ["meteor_dmg", "meteor_radius"]},
	"ar_arcane_surge": {"name": "Arcane Surge", "m": "arcanum", "kind": "buff", "row": 3, "col": 1, "lv": 19, "pre": ["ar_wellspring"],
		"icon": "orbital-rays", "el": "arcane", "anim": "Spell_Simple_Shoot",
		"desc": "Overflow with arcane power: much more magical attack for a while.",
		"v": {"mp": [50, 90], "cd": 90.0, "dur": 600.0, "matk": [8, 25]}, "mods": ["matk"]},
	"ar_sundering_nova": {"name": "Sundering Nova", "m": "arcanum", "kind": "active", "act": "nova", "row": 4, "col": 0, "lv": 23, "pre": ["ar_rune_circle", "ar_arcane_surge"],
		"icon": "unstable-orb", "el": "arcane", "anim": "Sword_Regular_C", "cast": 0.6, "fx": "rune",
		"desc": "Ultimate: tear the air apart; a great arcane blast that may stun everything near you.",
		"v": {"mp": [90, 140], "cast": 0.6, "cd": 30.0, "radius": 6.0, "targets": 12, "mag": [220, 380], "stun_ch": [25, 45], "stun_dur": 1.5}},

	# ======================= PHANTOM MARKSMAN =======================
	"pm_true_shot": {"name": "True Shot", "m": "marksman", "kind": "active", "act": "shot", "row": 0, "col": 0, "lv": 1, "pre": [],
		"icon": "target-arrows", "look": "gold", "el": "phys", "anim": "Spell_Simple_Shoot",
		"desc": "A carefully aimed precision shot.",
		"v": {"mp": [10, 28], "cd": 3.0, "range": "weapon", "speed": 45.0, "arrows": 1, "phys": [140, 230]}},
	"pm_eagle_eye": {"name": "Eagle Eye", "m": "marksman", "kind": "passive", "row": 0, "col": 2, "lv": 1, "pre": [],
		"icon": "hunter-eyes", "el": "phys", "desc": "Sharper sight: longer range for every shot and a little more critical chance.",
		"v": {"range": [1.0, 5.0], "crit": [1.0, 5.5]}, "mods": ["range", "crit"]},
	"pm_twin_arrows": {"name": "Twin Arrows", "m": "marksman", "kind": "active", "act": "shot", "row": 1, "col": 0, "lv": 4, "pre": ["pm_true_shot"],
		"icon": "arrow-flights", "look": "silver", "el": "phys", "anim": "Spell_Simple_Shoot",
		"spread": "narrow", "desc": "Two arrows at once: at two enemies, or both at one.",
		"v": {"mp": [16, 36], "cd": 5.0, "range": "weapon", "speed": 45.0, "arrows": 2, "phys": [85, 140]}},
	"pm_hawk_focus": {"name": "Hawk's Focus", "m": "marksman", "kind": "buff", "row": 1, "col": 2, "lv": 8, "pre": ["pm_eagle_eye"],
		"icon": "eye-target", "el": "phys",
		"desc": "Range and accuracy enhancement: your sight locks on like a hawk's. Longer bow range and more of your hits land.",
		"v": {"mp": [24, 50], "cd": 90.0, "dur": 600.0, "range": [2.0, 6.0], "hit": [10, 30]}, "mods": ["range", "hit"]},
	"pm_piercing_bolt": {"name": "Piercing Bolt", "m": "marksman", "kind": "active", "act": "wave", "row": 1, "col": 1, "lv": 7, "pre": ["pm_true_shot"],
		"icon": "barbed-arrow", "look": "wind", "el": "phys", "anim": "Spell_Simple_Shoot", "fx": "arrow",
		"desc": "A heavy arrow that flies through several enemies in a line.",
		"v": {"mp": [20, 44], "cd": 8.0, "range": 22.0, "speed": 40.0, "pierce": [3, 6], "phys": [120, 200]}},
	"pm_trinity_volley": {"name": "Trinity Volley", "m": "marksman", "kind": "active", "act": "shot", "row": 2, "col": 0, "lv": 9, "pre": ["pm_twin_arrows"],
		"icon": "striking-arrows", "look": "silver", "el": "phys", "anim": "Spell_Simple_Shoot",
		"spread": "medium", "desc": "A fan of three arrows, four and then five as the skill grows, at up to that many enemies.",
		"v": {"mp": [24, 52], "cd": 7.0, "range": "weapon", "speed": 45.0, "arrows": [3, 5], "phys": [90, 150]}},
	"pm_ember_arrow": {"name": "Ember Arrow", "m": "marksman", "kind": "active", "act": "shot", "row": 2, "col": 2, "lv": 10, "pre": ["pm_twin_arrows"],
		"icon": "flaming-arrow", "look": "red", "el": "fire", "anim": "Spell_Simple_Shoot",
		"desc": "A burning arrow: fire damage that may set the target alight.",
		"v": {"mp": [22, 48], "cd": 6.0, "range": "weapon", "speed": 40.0, "arrows": 1, "phys": [80, 120], "elem": [60, 120], "burn_ch": [30, 70], "burn_dur": 5.0, "burn_dps": [12, 28]}},
	"pm_deadeye": {"name": "Deadeye Shot", "m": "marksman", "kind": "active", "act": "shot", "row": 2, "col": 1, "lv": 12, "pre": ["pm_piercing_bolt"],
		"icon": "bullseye", "look": "blast", "el": "phys", "anim": "Spell_Simple_Shoot",
		"desc": "Wait for the perfect moment: a shot that very often lands critically.",
		"v": {"mp": [26, 56], "cast": 0.4, "cd": 10.0, "range": "weapon", "speed": 55.0, "arrows": 1, "phys": [160, 280], "crit": [25, 60]}},
	"pm_rime_arrow": {"name": "Rime Arrow", "m": "marksman", "kind": "active", "act": "shot", "row": 3, "col": 2, "lv": 13, "pre": ["pm_ember_arrow"],
		"icon": "frozen-arrow", "look": "blue", "el": "ice", "anim": "Spell_Simple_Shoot",
		"desc": "A frost-tipped arrow: frost damage that slows the target.",
		"v": {"mp": [24, 50], "cd": 6.0, "range": "weapon", "speed": 40.0, "arrows": 1, "phys": [80, 120], "elem": [60, 120], "slow_ch": [50, 90], "slow_pct": [30, 50], "slow_dur": 4.0}},
	"pm_thunder_arrow": {"name": "Thunder Arrow", "m": "marksman", "kind": "active", "act": "shot", "row": 4, "col": 2, "lv": 16, "pre": ["pm_rime_arrow"],
		"icon": "charged-arrow", "look": "storm", "el": "light", "anim": "Spell_Simple_Shoot",
		"desc": "A charged arrow whose spark jumps to nearby enemies and may stun.",
		"v": {"mp": [30, 60], "cd": 8.0, "range": "weapon", "speed": 45.0, "arrows": 1, "phys": [80, 120], "elem": [70, 130], "chain": [1, 3], "chain_rng": 6.0, "chain_fall": 75, "stun_ch": [15, 35], "stun_dur": 1.5}},
	"pm_horizon_shot": {"name": "Horizon Shot", "m": "marksman", "kind": "active", "act": "shot", "row": 3, "col": 1, "lv": 18, "pre": ["pm_deadeye"],
		"icon": "arrow-scope", "look": "gold", "el": "phys", "anim": "Spell_Simple_Shoot",
		"desc": "A long-range shot that reaches far beyond a normal bow's range.",
		"v": {"mp": [36, 70], "cast": 0.8, "cd": 15.0, "range": [28.0, 34.0], "speed": 60.0, "arrows": 1, "phys": [250, 420]}},
	"pm_phantom_barrage": {"name": "Phantom Barrage", "m": "marksman", "kind": "active", "act": "storm", "row": 4, "col": 0, "lv": 22, "pre": ["pm_horizon_shot", "pm_trinity_volley"],
		"icon": "arrow-cluster", "look": "phantom", "el": "phys", "anim": "Spell_Simple_Shoot", "fx": "arrows",
		"desc": "Ultimate: phantom arrows rain down in waves on the target's area.",
		"v": {"mp": [80, 130], "cast": 0.4, "cd": 30.0, "range": "weapon", "radius": [4.0, 6.0], "targets": 8, "waves": 5, "interval": 0.45, "phys": [60, 100]}},

	# ======================= INFERNO =======================
	"in_ember_brand": {"name": "Ember Brand", "m": "inferno", "kind": "active", "act": "infuse", "row": 0, "col": 0, "lv": 1, "pre": [],
		"icon": "fire-dash", "el": "fire", "anim": "Idle_Shield_Break",
		"desc": "Set your weapon alight for 10 seconds: every attack adds fire damage and may burn. One weapon infusion at a time.",
		"v": {"mp": [14, 34], "cd": 10.0, "dur": 10.0, "elem": [15, 45], "burn_ch": [10, 25], "burn_dur": 4.0, "burn_dps": [8, 20]}},
	"in_flame_bolt": {"name": "Flame Bolt", "m": "inferno", "kind": "active", "act": "bolt", "row": 0, "col": 1, "lv": 2, "pre": [],
		"icon": "fireball", "el": "fire", "anim": "Spell_Simple_Shoot", "fx": "fire",
		"desc": "Hurl a bolt of flame that may set the target alight.",
		"v": {"mp": [12, 30], "cd": 3.0, "range": 14.0, "speed": 18.0, "elem": [120, 200], "burn_ch": [25, 50], "burn_dur": 4.0, "burn_dps": [10, 24]}},
	"in_cinder_ward": {"name": "Cinder Ward", "m": "inferno", "kind": "passive", "row": 0, "col": 2, "lv": 3, "pre": [],
		"icon": "fire-shield", "el": "fire", "desc": "Fire resistance: less fire damage taken.",
		"v": {"res_fire": [5, 30]}, "mods": ["res_fire"]},
	"in_blaze_strike": {"name": "Blaze Strike", "m": "inferno", "kind": "active", "act": "strike", "row": 1, "col": 0, "lv": 5, "pre": ["in_ember_brand"],
		"icon": "fire-punch", "el": "fire", "anim": "Sword_Attack", "fx": "fire_slash",
		"desc": "A flaming weapon strike: physical and fire damage.",
		"v": {"mp": [16, 38], "cd": 5.0, "range": "weapon", "hits": 1, "phys": [80, 120], "elem": [80, 140], "burn_ch": [30, 55], "burn_dur": 4.0, "burn_dps": [10, 24]}},
	"in_pyre_burst": {"name": "Pyre Burst", "m": "inferno", "kind": "active", "act": "blast", "row": 1, "col": 1, "lv": 8, "pre": ["in_flame_bolt"],
		"icon": "fire-ring", "el": "fire", "anim": "Spell_Simple_Shoot", "fx": "fire",
		"desc": "The target explodes in fire, hurting and burning the enemies around it.",
		"v": {"mp": [26, 56], "cd": 9.0, "range": 14.0, "radius": [3.5, 5.0], "targets": [6, 10], "elem": [110, 180], "burn_ch": [40, 70], "burn_dur": 5.0, "burn_dps": [12, 26]}},
	"in_searing_soul": {"name": "Searing Soul", "m": "inferno", "kind": "passive", "row": 1, "col": 2, "lv": 9, "pre": ["in_cinder_ward"],
		"icon": "burning-passion", "el": "fire", "desc": "Fire damage enhancement: more fire damage, and burns hurt much more.",
		"v": {"fire_dmg": [3, 15], "burn_dmg": [10, 50]}, "mods": ["fire_dmg", "burn_dmg"]},
	"in_hellfire_edge": {"name": "Hellfire Edge", "m": "inferno", "kind": "passive", "row": 2, "col": 0, "lv": 12, "pre": ["in_blaze_strike"],
		"icon": "flame-claws", "el": "fire", "desc": "Burning weapon enhancement: Ember Brand adds more fire damage and burns more often.",
		"v": {"infuse_fire": [10, 40], "infuse_burn": [5, 20]}, "mods": ["infuse_fire", "infuse_burn"]},
	"in_meteor": {"name": "Skyfall Meteor", "m": "inferno", "kind": "active", "act": "meteor", "row": 3, "col": 1, "lv": 15, "pre": ["in_pyre_burst"],
		"icon": "burning-meteor", "el": "fire", "anim": "Spell_Simple_Shoot", "fx": "meteor",
		"desc": "Call a burning meteor down on the target's area: after a short delay it hits every enemy in the crater.",
		"v": {"mp": [50, 95], "cast": 0.8, "cd": 18.0, "range": 16.0, "delay": [1.4, 1.0], "radius": [4.0, 5.5], "targets": [8, 12], "elem": [200, 340], "burn_ch": [40, 60], "burn_dur": 5.0, "burn_dps": [16, 32]}},
	"in_blazing_fury": {"name": "Blazing Fury", "m": "inferno", "kind": "buff", "row": 2, "col": 2, "lv": 13, "pre": ["in_searing_soul"],
		"icon": "fire-punch", "el": "fire",
		"desc": "Melee fire enhancement: flames wrap your arms. Every melee hit adds fire damage and all your fire damage is stronger for a while.",
		"v": {"mp": [36, 70], "cd": 90.0, "dur": 600.0, "melee_fire": [15, 45], "fire_dmg": [5, 20]}, "mods": ["melee_fire", "fire_dmg"]},
	"in_meteor_plus": {"name": "Enhanced Meteor", "m": "inferno", "kind": "passive", "row": 4, "col": 1, "lv": 20, "pre": ["in_meteor"],
		"icon": "meteor-impact", "el": "fire", "desc": "Enhanced Meteor: Skyfall Meteor hits harder, over a wider crater, and falls faster.",
		"v": {"meteor_dmg": [15, 60], "meteor_radius": [0.5, 2.0], "meteor_delay": [10, 30]}, "mods": ["meteor_dmg", "meteor_radius", "meteor_delay"]},

	# ======================= FROSTBORN =======================
	"fr_rime_edge": {"name": "Rime Edge", "m": "frostborn", "kind": "active", "act": "infuse", "row": 0, "col": 0, "lv": 1, "pre": [],
		"icon": "ice-spear", "el": "ice", "anim": "Idle_Shield_Break",
		"desc": "Coat your weapon in ice for 10 seconds: every attack adds frost damage and may slow. One weapon infusion at a time.",
		"v": {"mp": [14, 34], "cd": 10.0, "dur": 10.0, "elem": [12, 40], "slow_ch": [15, 35], "slow_pct": 25, "slow_dur": 3.0}},
	"fr_frost_shard": {"name": "Frost Shard", "m": "frostborn", "kind": "active", "act": "bolt", "row": 0, "col": 1, "lv": 2, "pre": [],
		"icon": "ice-bolt", "el": "ice", "anim": "Spell_Simple_Shoot", "fx": "ice",
		"desc": "Fire a shard of ice that slows the target.",
		"v": {"mp": [12, 30], "cd": 3.0, "range": 14.0, "speed": 20.0, "elem": [110, 185], "slow_ch": [40, 70], "slow_pct": 30, "slow_dur": 3.0}},
	"fr_glacial_hide": {"name": "Glacial Hide", "m": "frostborn", "kind": "passive", "row": 0, "col": 2, "lv": 3, "pre": [],
		"icon": "ice-cube", "el": "ice", "desc": "Cold resistance and a harder skin: less frost damage and more defence.",
		"v": {"res_ice": [5, 30], "def": [2, 11]}, "mods": ["res_ice", "def"]},
	"fr_frost_strike": {"name": "Frost Strike", "m": "frostborn", "kind": "active", "act": "strike", "row": 1, "col": 0, "lv": 5, "pre": ["fr_rime_edge"],
		"icon": "frozen-orb", "el": "ice", "anim": "Sword_Attack", "fx": "ice_slash",
		"desc": "A freezing weapon strike: physical and frost damage that slows.",
		"v": {"mp": [16, 38], "cd": 5.0, "range": "weapon", "hits": 1, "phys": [80, 120], "elem": [70, 130], "slow_ch": [50, 80], "slow_pct": 35, "slow_dur": 3.0}},
	"fr_ice_aegis": {"name": "Ice Aegis", "m": "frostborn", "kind": "active", "act": "shield", "row": 1, "col": 2, "lv": 7, "pre": ["fr_glacial_hide"],
		"icon": "ice-shield", "el": "ice", "anim": "Idle_Shield_Break",
		"desc": "A shell of ice that absorbs damage until it breaks or melts.",
		"v": {"mp": [24, 52], "cd": 40.0, "dur": 20.0, "absorb": [10, 30]}},
	"fr_frost_armor": {"name": "Frost Armour", "m": "frostborn", "kind": "buff", "row": 2, "col": 2, "lv": 12, "pre": ["fr_ice_aegis"],
		"icon": "frozen-body", "el": "ice",
		"desc": "Defence enhancement: a skin of hard rime covers you. Much more physical and magic defence for a while.",
		"v": {"mp": [30, 60], "cd": 90.0, "dur": 600.0, "def": [10, 30], "mdef": [10, 30]}, "mods": ["def", "mdef"]},
	"fr_permafrost": {"name": "Permafrost Heart", "m": "frostborn", "kind": "passive", "row": 1, "col": 1, "lv": 9, "pre": ["fr_frost_shard"],
		"icon": "cold-heart", "el": "ice", "desc": "Ice damage enhancement: more frost damage and stronger slows.",
		"v": {"ice_dmg": [3, 15], "slow_bonus": [5, 15]}, "mods": ["ice_dmg", "slow_bonus"]},
	"fr_frost_nova": {"name": "Frost Nova", "m": "frostborn", "kind": "active", "act": "nova", "row": 2, "col": 0, "lv": 11, "pre": ["fr_frost_strike"],
		"icon": "snowflake-2", "el": "ice", "anim": "Spell_Simple_Shoot", "fx": "ice",
		"desc": "Frost explosion: ice bursts out around you, slowing and maybe freezing everything near.",
		"v": {"mp": [32, 64], "cd": 12.0, "radius": [4.0, 5.5], "targets": [6, 10], "elem": [100, 170], "slow_ch": 100, "slow_pct": 40, "slow_dur": 4.0, "freeze_ch": [20, 40], "freeze_dur": 2.0}},
	"fr_deep_freeze": {"name": "Deep Freeze", "m": "frostborn", "kind": "active", "act": "bolt", "row": 3, "col": 0, "lv": 14, "pre": ["fr_frost_nova"],
		"icon": "ice-golem", "el": "ice", "anim": "Spell_Simple_Shoot", "fx": "ice",
		"desc": "Lock one enemy inside a block of ice: it cannot move or attack.",
		"v": {"mp": [36, 70], "cd": 20.0, "range": 14.0, "speed": 24.0, "elem": [90, 150], "freeze_ch": 100, "freeze_dur": [2.0, 4.0]}},
	"fr_frozen_ground": {"name": "Frozen Ground", "m": "frostborn", "kind": "active", "act": "blast", "row": 2, "col": 1, "lv": 17, "pre": ["fr_permafrost"],
		"icon": "snowing", "el": "ice", "anim": "Spell_Simple_Shoot", "fx": "ice",
		"desc": "Cover the target's area in rime: every enemy in it is badly slowed.",
		"v": {"mp": [34, 66], "cd": 16.0, "range": 14.0, "radius": 5.0, "targets": 10, "elem": [50, 90], "slow_ch": 100, "slow_pct": [40, 60], "slow_dur": 6.0}},
	"fr_blizzard": {"name": "Blizzard", "m": "frostborn", "kind": "active", "act": "storm", "row": 4, "col": 0, "lv": 21, "pre": ["fr_deep_freeze"],
		"icon": "icebergs", "el": "ice", "anim": "Spell_Simple_Shoot", "fx": "ice",
		"desc": "Ultimate: a blizzard batters the target's area in waves, slowing and freezing.",
		"v": {"mp": [80, 130], "cast": 0.6, "cd": 30.0, "range": 16.0, "radius": [5.0, 6.0], "targets": 10, "waves": 6, "interval": 0.5, "elem": [50, 90], "slow_ch": 100, "slow_pct": 35, "slow_dur": 3.0, "freeze_ch": [10, 25], "freeze_dur": 2.0}},

	# ======================= STORMCALLER =======================
	"st_static_edge": {"name": "Static Edge", "m": "stormcaller", "kind": "active", "act": "infuse", "row": 0, "col": 0, "lv": 1, "pre": [],
		"icon": "thunder-blade", "el": "light", "anim": "Idle_Shield_Break",
		"desc": "Charge your weapon with lightning for 10 seconds: every attack adds lightning damage and may stun. One weapon infusion at a time.",
		"v": {"mp": [14, 34], "cd": 10.0, "dur": 10.0, "elem": [12, 40], "stun_ch": [3, 12], "stun_dur": 1.0}},
	"st_thunderclap": {"name": "Thunderclap", "m": "stormcaller", "kind": "active", "act": "bolt", "row": 0, "col": 1, "lv": 2, "pre": [],
		"icon": "lightning-trio", "el": "light", "anim": "Spell_Simple_Shoot", "fx": "sky",
		"desc": "Lightning strike: a bolt falls from the sky on the target and may stun it.",
		"v": {"mp": [12, 30], "cd": 4.0, "range": 14.0, "elem": [120, 200], "stun_ch": [15, 30], "stun_dur": 1.2}},
	"st_grounding": {"name": "Grounding Charm", "m": "stormcaller", "kind": "passive", "row": 0, "col": 2, "lv": 3, "pre": [],
		"icon": "lightning-shield", "el": "light", "desc": "Lightning resistance: less lightning damage taken.",
		"v": {"res_light": [5, 30]}, "mods": ["res_light"]},
	"st_galvanize": {"name": "Galvanize", "m": "stormcaller", "kind": "buff", "row": 1, "col": 2, "lv": 5, "pre": ["st_grounding"],
		"icon": "winged-leg", "el": "light", "anim": "Idle_Shield_Break",
		"desc": "Speed enhancement: lightning in your legs, much faster movement.",
		"v": {"mp": [20, 44], "cd": 60.0, "dur": 600.0, "speed": [8, 25]}, "mods": ["speed"]},
	"st_arc_chain": {"name": "Arc Chain", "m": "stormcaller", "kind": "active", "act": "chain", "row": 1, "col": 1, "lv": 7, "pre": ["st_thunderclap"],
		"icon": "chain-lightning", "el": "light", "anim": "Spell_Simple_Shoot", "fx": "chain",
		"desc": "Chain lightning: the bolt jumps from the target to nearby enemies, weaker with each jump.",
		"v": {"mp": [22, 50], "cd": 7.0, "range": 14.0, "elem": [100, 170], "chain": [2, 5], "chain_rng": [6.0, 9.0], "chain_fall": 85}},
	"st_storm_tempo": {"name": "Storm Tempo", "m": "stormcaller", "kind": "buff", "row": 2, "col": 2, "lv": 9, "pre": ["st_galvanize"],
		"icon": "lightning-frequency", "el": "light", "anim": "Idle_Shield_Break",
		"desc": "Attack speed enhancement: strike and shoot faster for a while.",
		"v": {"mp": [30, 60], "cd": 90.0, "dur": 600.0, "aspd": [8, 25]}, "mods": ["aspd"]},
	"st_overcharge": {"name": "Overcharge", "m": "stormcaller", "kind": "passive", "row": 2, "col": 1, "lv": 11, "pre": ["st_arc_chain"],
		"icon": "power-lightning", "el": "light", "desc": "Lightning damage enhancement: more lightning damage and more stuns.",
		"v": {"light_dmg": [3, 15], "stun_bonus": [1, 10]}, "mods": ["light_dmg", "stun_bonus"]},
	"st_paralysis": {"name": "Paralysis Bolt", "m": "stormcaller", "kind": "active", "act": "bolt", "row": 3, "col": 1, "lv": 13, "pre": ["st_arc_chain"],
		"icon": "thunder-struck", "el": "light", "anim": "Spell_Simple_Shoot", "fx": "sky",
		"desc": "Stun: a focused bolt that always paralyses the target.",
		"v": {"mp": [30, 60], "cd": 18.0, "range": 14.0, "elem": [80, 140], "stun_ch": 100, "stun_dur": [2.0, 3.5]}},
	"st_thunderstorm": {"name": "Thunderstorm", "m": "stormcaller", "kind": "active", "act": "storm", "row": 3, "col": 0, "lv": 17, "pre": ["st_paralysis"],
		"icon": "lightning-storm", "el": "light", "anim": "Spell_Simple_Shoot", "fx": "sky",
		"desc": "A storm gathers over the target's area: bolts strike enemies inside it in waves.",
		"v": {"mp": [60, 110], "cast": 0.5, "cd": 22.0, "range": 16.0, "radius": [5.0, 6.5], "targets": 4, "waves": 6, "interval": 0.5, "elem": [70, 120], "stun_ch": [10, 20], "stun_dur": 1.0}},
	"st_wrath": {"name": "Heaven's Wrath", "m": "stormcaller", "kind": "active", "act": "chain", "row": 4, "col": 0, "lv": 22, "pre": ["st_thunderstorm", "st_storm_tempo"],
		"icon": "lightning-branches", "el": "light", "anim": "Spell_Simple_Shoot", "fx": "chain",
		"desc": "Ultimate: a colossal chain of lightning that jumps across a whole pack, stunning as it goes.",
		"v": {"mp": [90, 140], "cast": 0.5, "cd": 30.0, "range": 16.0, "elem": [160, 260], "chain": [6, 9], "chain_rng": 9.0, "chain_fall": 90, "stun_ch": [20, 40], "stun_dur": 1.5}},
}

## How each value is shown: [label, format, higher is better?]
const STAT_INFO := {
	"mp": ["MP cost", "%d", false], "cast": ["Casting time", "%.1f s", false], "cd": ["Cooldown", "%.1f s", false],
	"dur": ["Duration", "%d s", true], "range": ["Range", "%.1f m", true], "radius": ["Area radius", "%.1f m", true],
	"targets": ["Max targets", "%d", true], "hits": ["Hits", "%d", true], "arrows": ["Arrows", "%d", true],
	"speed": ["Projectile speed", "%d m/s", true], "pierce": ["Pierces", "%d enemies", true],
	"crit": ["Critical chance", "+%d%%", true], "delay": ["Impact delay", "%.1f s", false],
	"waves": ["Waves", "%d", true], "interval": ["Wave interval", "%.2f s", false],
	"chain": ["Chain jumps", "%d", true], "chain_rng": ["Chain range", "%.1f m", true], "chain_fall": ["Damage per jump", "%d%%", true],
	"burn_ch": ["Burning chance", "%d%%", true], "burn_dur": ["Burning duration", "%.1f s", true], "burn_dps": ["Burn damage / s", "%d%%", true],
	"bleed_ch": ["Bleeding chance", "%d%%", true], "bleed_dur": ["Bleeding duration", "%.1f s", true], "bleed_dps": ["Bleed damage / s", "%d%%", true],
	"slow_ch": ["Slow chance", "%d%%", true], "slow_pct": ["Slow", "%d%%", true], "slow_dur": ["Slow duration", "%.1f s", true],
	"freeze_ch": ["Freeze chance", "%d%%", true], "freeze_dur": ["Freeze duration", "%.1f s", true],
	"stun_ch": ["Stun chance", "%d%%", true], "stun_dur": ["Stun duration", "%.1f s", true],
	"absorb": ["Ice shield absorption", "%d%% of max HP", true], "elem": ["Elemental damage", "%d%%", true],
}

## Character modifiers given by passives and buffs (all percent unless noted).
const MOD_INFO := {
	"atk": ["Attack power", "+%d%%"], "matk": ["Magical attack", "+%d%%"], "crit": ["Critical chance", "+%d%%"],
	"aspd": ["Attack speed", "+%d%%"], "speed": ["Movement speed", "+%d%%"], "def": ["Defence", "+%d%%"],
	"phys_dmg": ["Physical damage", "+%d%%"], "mag_dmg": ["Magical damage", "+%d%%"],
	"fire_dmg": ["Fire damage bonus", "+%d%%"], "ice_dmg": ["Frost damage bonus", "+%d%%"], "light_dmg": ["Lightning damage bonus", "+%d%%"],
	"burn_dmg": ["Burning damage", "+%d%%"], "res_fire": ["Fire resistance", "+%d%%"], "res_ice": ["Cold resistance", "+%d%%"],
	"res_light": ["Lightning resistance", "+%d%%"], "range": ["Bow range", "+%.1f m"],
	"hit": ["Hit rate", "+%d%%"], "mdef": ["Magic defence", "+%d%%"], "melee_fire": ["Melee fire damage", "+%d%% of M.ATK"],
	"meteor_dmg": ["Meteor damage", "+%d%%"], "meteor_radius": ["Meteor radius", "+%.1f m"], "meteor_delay": ["Meteor impact delay", "-%d%%"],
	"infuse_fire": ["Ember Brand fire damage", "+%d%%"], "infuse_burn": ["Ember Brand burning chance", "+%d%%"],
	"slow_bonus": ["Slow strength", "+%d%%"], "stun_bonus": ["Stun chance", "+%d%%"],
}

## Monsters: elemental resistances (fraction, negative = weak) by body type,
## and the element some species mix into their bites and blows (30 % of a hit).
const MONSTER_RESIST := {
	"boar": {"ice": -0.1}, "wolf": {"fire": -0.15, "ice": 0.15}, "spider": {"fire": -0.2, "light": 0.1},
	"humanoid": {}, "scorpion": {"fire": 0.25, "ice": -0.2}, "golem": {"phys": 0.15, "light": -0.2, "fire": 0.1},
}
const MONSTER_ELEMENT := {"jackal": "fire", "bandit": "fire", "banditArcher": "light", "wolf": "ice", "pineSpider": "ice",
	"scorpion": "fire", "sandGuardian": "light", "shadowWolf": "ice", "cultist": "fire", "crawler": "ice"}
const MONSTER_ELEMENT_SHARE := 0.3


# ------------------------------------------------------------------ lookups
static func skill(id: String) -> Dictionary:
	return SKILLS.get(id, {})


static func exists(id: String) -> bool:
	return SKILLS.has(id)


static func mastery(id: String) -> Dictionary:
	return MASTERIES.get(id, {})


static func build(id: String) -> Dictionary:
	return BUILDS.get(id, {})


static func skills_of(m: String) -> Array:
	var out: Array = []
	for id in SKILLS:
		if SKILLS[id].m == m:
			out.append(id)
	return out


## Every skill that lists `id` as a prerequisite.
static func unlocks(id: String) -> Array:
	var out: Array = []
	for k in SKILLS:
		if id in SKILLS[k].pre:
			out.append(k)
	return out


static func element(id: String) -> String:
	return String(skill(id).get("el", "phys"))


static func icon_path(name: String) -> String:
	return "res://assets/ui/skills/%s.png" % name


static var _tex := {}


static func icon(name: String) -> Texture2D:
	if not _tex.has(name):
		var p := icon_path(name)
		_tex[name] = load(p) if ResourceLoader.exists(p) else null
	return _tex[name]


## Value `key` of skill `id` at level `lv` (1..10); `fallback` when the skill
## does not have it. "weapon" ranges are resolved by the caller.
static func value(id: String, key: String, lv: int, fallback: Variant = 0) -> Variant:
	var v: Dictionary = skill(id).get("v", {})
	if not v.has(key):
		return fallback
	var x = v[key]
	if x is Array:
		var t := clampf(float(clampi(lv, 1, MAX_SKILL_LEVEL) - 1) / float(MAX_SKILL_LEVEL - 1), 0.0, 1.0)
		var a = x[0]
		var b = x[1]
		if a is int and b is int:
			return roundi(lerpf(a, b, t))
		return snappedf(lerpf(float(a), float(b), t), 0.01)
	return x


## The arrow a bow skill shoots and draws (BowDraw.LOOKS): its "look", or
## its element.
static func arrow_look(id: String) -> String:
	var s := skill(id)
	if s.has("look"):
		return String(s.look)
	var el := String(s.get("el", "phys"))
	return "arrow" if el == "phys" else el


## How far apart the arrows of a volley fly (metres between neighbours at
## mid-flight): a skill's "spread" (narrow / medium / wide). Visual only:
## who is hit is decided by the combat code, not by the fan.
const SPREADS := {"narrow": 0.8, "medium": 1.3, "wide": 1.9}


## Sideways swing (half the fan's width, m) of an `n`-arrow volley of `id`.
static func volley_bend(id: String, n: int) -> float:
	if n <= 1:
		return 0.0
	var gap := float(SPREADS.get(String(skill(id).get("spread", "medium")), SPREADS.medium))
	return minf(gap * float(n - 1) * 0.5, 3.2)


static func has_value(id: String, key: String) -> bool:
	return skill(id).get("v", {}).has(key)


## Character level / mastery level needed for level `lv` of skill `id`: the
## base requirement at level 1, rising evenly to the chapter cap at level 10.
static func req_level(id: String, lv: int) -> int:
	var base := int(skill(id).lv)
	return base + floori(float(lv - 1) * float(CHAPTER_CAP - base) / float(MAX_SKILL_LEVEL - 1))


static func req_mastery(id: String, lv: int) -> int:
	return req_level(id, lv)


## Skill points for raising skill `id` to level `lv`.
static func sp_cost(id: String, lv: int) -> int:
	var base := 5 + 2 * int(skill(id).lv)
	return ceili(base * (1.0 + 0.35 * (lv - 1)))


## Skill points to raise a mastery from level `ml` to `ml + 1`.
static func mastery_cost(ml: int) -> int:
	return 20 + 8 * ml


## Skill points granted on reaching character level `lv`.
static func sp_for_level(lv: int) -> int:
	return 30 + 15 * lv


## Skill points granted for a kill worth `exp` experience.
static func sp_for_kill(exp: int) -> int:
	return maxi(1, roundi(exp / 30.0))


## All points a character of level `lv` has earned from levelling (used to
## give existing characters their points when the skill system arrives).
static func sp_earned_by_level(lv: int) -> int:
	var n := START_SP
	for l in range(2, mini(lv, CHAPTER_CAP) + 1):
		n += sp_for_level(l)
	return n
