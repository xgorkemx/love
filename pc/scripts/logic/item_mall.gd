class_name ItemMall
## Item Mall catalogue and purchases (original content).
##
## Categories: Avatar and Pet. Avatar has three tabs, Hat, Dress and
## Attachment, each with 10 items for male and 10 for female characters in ten
## themes (ninja, wedding, desert, carnival, vampire, wizard, pirate, royal,
## winter festival, pharaoh). The models are made in Blender
## (tools/pc/mall_models.py): item `id` is the mesh X_<id> on that body.
## Everything is bought with Silk (Economy.spend_silk: free in TEST_MODE,
## otherwise from c.silk) and recorded in c.avatars. A bought item goes into
## the bag as "mall_<id>" (one slot, not sellable); wearing it (double-click in
## the bag, drag onto an Avatar slot, or Wear in the mall) moves it from the
## bag to its tab (c.avatar_hat, c.avatar, c.avatar_att), taking it off puts it
## back into the bag. A dress replaces the outfit and
## covers the armour visually, a hat covers the helmet (and the hair unless it
## is a tiara-like piece), an attachment is added on top. Stats never change.
## Items are for one body only: the mall lists male items on the left and
## female items on the right, and only your own can be bought.

const CATEGORIES := ["avatar", "pet"]
const CATEGORY_LABEL := {"avatar": "Avatar", "pet": "Pet"}
const CATEGORY_ICON := {"avatar": "👘", "pet": "🐾"}
const SUBS := ["hat", "dress", "attachment"]
const SUB_LABEL := {"hat": "Hat", "dress": "Dress", "attachment": "Attachment"}
## Pet tabs: shown under Pet, empty until the pet models arrive.
const PET_SUBS := ["growth_pet", "ability_pet", "vehicle"]
const PET_SUB_LABEL := {"growth_pet": "Growth Pet", "ability_pet": "Ability Pet", "vehicle": "Vehicle"}
## Pets (for every character). Ability pets ("pickup") collect the gold and
## items that drop near you; growth pets ("attack") fight your target. The
## summon item stays in the bag: double-click it to call or send away the pet.
## Models: assets/pets (PetModel).
const PETS := [
	{"id": "pet_bee", "name": "Honey Bee", "sub": "ability_pet", "kind": "pickup", "model": "bee", "price": 600, "tag": "N",
		"desc": "Flies around you and collects the gold and items that drop nearby."},
	{"id": "pet_hummingbird", "name": "Jewel Hummingbird", "sub": "ability_pet", "kind": "pickup", "model": "hummingbird", "price": 650, "tag": "N",
		"desc": "Darts out to collect the gold and items that drop nearby."},
	{"id": "pet_penguin", "name": "Skating Penguin", "sub": "ability_pet", "kind": "pickup", "model": "penguin", "price": 550, "tag": "H",
		"desc": "Skates over to collect the gold and items that drop nearby."},
	{"id": "pet_dog", "name": "Loyal Shiba", "sub": "growth_pet", "kind": "attack", "model": "dog", "price": 900, "tag": "N",
		"desc": "Fights beside you: attacks the monster you are fighting."},
	# ---- five more pickup pets, each with its own way of collecting:
	# range (m around you it searches), speed (m/s), prefer ("gold" / "items":
	# goes for those first)
	{"id": "pet_corgi", "name": "Sunny Corgi", "sub": "ability_pet", "kind": "pickup", "model": "corgi", "price": 700, "tag": "N",
		"range": 18.0, "speed": 9.0,
		"desc": "Herds everything in: searches a wide 18 m around you."},
	{"id": "pet_ferret", "name": "Swift Ferret", "sub": "ability_pet", "kind": "pickup", "model": "ferret", "price": 650, "tag": "N",
		"range": 12.0, "speed": 14.0,
		"desc": "The fastest collector: darts to each drop at full speed (12 m around you)."},
	{"id": "pet_piglet", "name": "Truffle Piglet", "sub": "ability_pet", "kind": "pickup", "model": "piglet", "price": 600, "tag": "N",
		"range": 14.0, "speed": 8.5, "prefer": "gold",
		"desc": "Sniffs out gold first, then collects the items."},
	{"id": "pet_kitten", "name": "Tabby Kitten", "sub": "ability_pet", "kind": "pickup", "model": "kitten", "price": 650, "tag": "N",
		"range": 14.0, "speed": 10.5, "prefer": "items",
		"desc": "Pounces on items before gold: gear and materials come first."},
	{"id": "pet_red_panda", "name": "Ember Red Panda", "sub": "ability_pet", "kind": "pickup", "model": "red_panda", "price": 750, "tag": "N",
		"range": 22.0, "speed": 7.5,
		"desc": "Unhurried but thorough: searches the widest area, 22 m around you."},
	# ---- five more attack pets: mult (share of your attack per bite), cd
	# (seconds between bites), crit (chance), status (on a bite, like a skill:
	# type, ch %, dur, dps or pct), finisher (extra damage on a monster below
	# half health)
	{"id": "pet_tiger", "name": "Bengal Tiger", "sub": "growth_pet", "kind": "attack", "model": "tiger", "price": 1400, "tag": "N",
		"mult": 0.75, "cd": 2.2, "crit": 0.08, "status": {"type": "bleed", "ch": 35.0, "dur": 6.0, "dps_mult": 0.12},
		"desc": "Heavy mauling bites (75 % of your attack) that can make the target bleed."},
	{"id": "pet_lynx", "name": "Frost Lynx", "sub": "growth_pet", "kind": "attack", "model": "lynx", "price": 1200, "tag": "N",
		"mult": 0.35, "cd": 0.9, "crit": 0.3,
		"desc": "Quick, precise strikes almost every second, a third of them critical."},
	{"id": "pet_fox", "name": "Crimson Fox", "sub": "growth_pet", "kind": "attack", "model": "fox", "price": 1000, "tag": "N",
		"mult": 0.3, "cd": 1.0, "crit": 0.06, "status": {"type": "slow", "ch": 40.0, "dur": 3.0, "pct": 30.0},
		"desc": "Nips at the legs: fast bites that can slow the target by 30 %."},
	{"id": "pet_bear_cub", "name": "Brown Bear Cub", "sub": "growth_pet", "kind": "attack", "model": "bear_cub", "price": 1300, "tag": "N",
		"mult": 0.65, "cd": 2.4, "crit": 0.05, "status": {"type": "stun", "ch": 15.0, "dur": 1.2},
		"desc": "Clumsy but strong swipes that can stun the target."},
	{"id": "pet_wild_dog", "name": "Painted Wild Dog", "sub": "growth_pet", "kind": "attack", "model": "wild_dog", "price": 1100, "tag": "N",
		"mult": 0.45, "cd": 1.3, "crit": 0.08, "finisher": 0.6,
		"desc": "A pack hunter: bites 60 % harder once the target is below half health."},
	# ---- mounts (the Vehicle tab): double-click the item to mount or
	# dismount. speed: added to your movement speed while riding (+60 % =
	# 1.6 x). Built in Blender from CC0 meshes (tools/pc/rig_mounts.py).
	# Attacking or casting dismounts you; so does dying.
	{"id": "mount_arabian", "name": "Desert Arabian", "sub": "vehicle", "kind": "mount", "model": "arabian_horse", "price": 1800, "tag": "N",
		"speed": 0.7, "desc": "A swift grey Arabian horse: +70 % movement speed."},
	{"id": "mount_black_stallion", "name": "Black Stallion", "sub": "vehicle", "kind": "mount", "model": "black_stallion", "price": 2200, "tag": "H",
		"speed": 0.75, "desc": "A proud black warhorse, the fastest of the horses: +75 % movement speed."},
	{"id": "mount_steppe_horse", "name": "Steppe Wild Horse", "sub": "vehicle", "kind": "mount", "model": "steppe_horse", "price": 1500, "tag": "N",
		"speed": 0.65, "desc": "A sturdy dun pony of the open steppe: +65 % movement speed."},
	{"id": "mount_bactrian", "name": "Silk Road Bactrian", "sub": "vehicle", "kind": "mount", "model": "bactrian_camel", "price": 1600, "tag": "H",
		"speed": 0.55, "desc": "The two-humped caravan camel of the Silk Road: +55 % movement speed."},
	{"id": "mount_dromedary", "name": "Desert Dromedary", "sub": "vehicle", "kind": "mount", "model": "dromedary", "price": 1500, "tag": "N",
		"speed": 0.55, "desc": "A one-humped racing camel of the dunes: +55 % movement speed."},
	{"id": "mount_yak", "name": "Highland Yak", "sub": "vehicle", "kind": "mount", "model": "wild_yak", "price": 1400, "tag": "N",
		"speed": 0.5, "desc": "A shaggy mountain yak, slow but unshakeable: +50 % movement speed."},
	{"id": "mount_zebra", "name": "Savanna Zebra", "sub": "vehicle", "kind": "mount", "model": "zebra", "price": 1700, "tag": "N",
		"speed": 0.65, "desc": "A striped runner from far lands: +65 % movement speed."},
	{"id": "mount_reindeer", "name": "Frost Reindeer", "sub": "vehicle", "kind": "mount", "model": "reindeer", "price": 1900, "tag": "H",
		"speed": 0.6, "desc": "A great-antlered reindeer of the north: +60 % movement speed."},
	{"id": "mount_war_tiger", "name": "Siberian War Tiger", "sub": "vehicle", "kind": "mount", "model": "war_tiger", "price": 2600, "tag": "H",
		"speed": 0.7, "desc": "A huge tamed tiger that bounds rather than gallops: +70 % movement speed."},
	{"id": "mount_dire_wolf", "name": "Dire Wolf", "sub": "vehicle", "kind": "mount", "model": "dire_wolf", "price": 2400, "tag": "N",
		"speed": 0.65, "desc": "A wolf the size of a pony, ridden by steppe raiders: +65 % movement speed."},
]
## Defaults for the pet abilities above (the first four pets use these).
const PET_DEFAULTS := {"range": 14.0, "speed": 9.0, "prefer": "", "mult": 0.4, "cd": 1.5, "crit": 0.05, "finisher": 0.0}


## Ability `key` of pet `p` (PETS entry), or its default.
static func pet_stat(p: Dictionary, key: String) -> Variant:
	return p.get(key, PET_DEFAULTS.get(key))
const PET_KIND_LABEL := {"pickup": "Pickup pet", "attack": "Attack pet", "mount": "Mount"}
const SLOT_KEY := {"hat": "avatar_hat", "dress": "avatar", "attachment": "avatar_att"}
const GENDERS := ["male", "female"]
const ALL := ["Torso", "UpperArms", "LowerArms", "Hips", "Thighs", "Calves", "Feet"]

## [sub][gender] -> items: id, name, price (Silk), tag N (new) / H (hot),
## colours per material (html), and for hats `hair` (the hair stays) /
## `face` (also hides the beard), for dresses `covers` (body parts hidden).
const ITEMS := {
	"hat": {
		"male": [
			{"id": "m_hat_ninja", "name": "Shadow Ninja Hood", "price": 300, "tag": "N", "face": true,
				"colors": {"M_Cloth": "1b1c22", "M_Cloth2": "8c1a1a", "M_Metal": "c9ccd2"}},
			{"id": "m_hat_wedding", "name": "Groom's Top Hat", "price": 350, "tag": "N",
				"colors": {"M_Cloth": "151517", "M_Silk": "e9e4d8"}},
			{"id": "m_hat_desert", "name": "Desert Sheikh Headdress", "price": 300, "tag": "H",
				"colors": {"M_Cloth": "f2efe8", "M_Leather2": "151515"}},
			{"id": "m_hat_carnival", "name": "Carnival Jester Cap", "price": 280, "tag": "N",
				"colors": {"M_Diamond": "7a2fb5", "M_Silk": "e8b62c", "M_Silk2": "2a9a4e", "M_Metal": "f0c64a"}},
			{"id": "m_hat_vampire", "name": "Nocturne Crown & Mask", "price": 400, "tag": "N", "hair": true,
				"colors": {"M_Leather2": "121214", "M_Metal": "7d7f8a", "M_Gem": "b0101a"}},
			{"id": "m_hat_wizard", "name": "Archmage Hat", "price": 350, "tag": "H", "hair": true,
				"colors": {"M_Stars": "28307a", "M_Silk": "d8a73a", "M_Glow": "ffe07a"}},
			{"id": "m_hat_pirate", "name": "Captain's Tricorn", "price": 300, "tag": "H",
				"colors": {"M_Leather2": "1a1614", "M_Trim": "e0b44a", "M_Silk": "c42a2a", "M_Cloth2": "efe9dc"}},
			{"id": "m_hat_royal", "name": "King's Crown", "price": 450, "tag": "N",
				"colors": {"M_Metal": "f2c040", "M_Silk": "8e1020", "M_Fur": "f4f2ee", "M_Cloth2": "f2efe6", "M_Gem": "1f4fd8"}},
			{"id": "m_hat_winter", "name": "Winter Festival Hat", "price": 200, "tag": "H",
				"colors": {"M_Cloth": "c41e24", "M_Fur": "f6f6f4"}},
			{"id": "m_hat_pharaoh", "name": "Pharaoh's Nemes", "price": 400, "tag": "H",
				"colors": {"M_Wraps": "e7b53a", "M_Metal": "f0c048", "M_Gem": "1f56c4"}},
		],
		"female": [
			{"id": "f_hat_ninja", "name": "Kunoichi Mask", "price": 280, "tag": "N", "hair": true,
				"colors": {"M_Cloth": "1b1b22", "M_Cloth2": "5b2a86", "M_Metal": "c9ccd2"}},
			{"id": "f_hat_wedding", "name": "Bridal Veil & Tiara", "price": 400, "tag": "N", "hair": true,
				"colors": {"M_Metal": "e8eaf0", "M_Gem": "a8d8ff", "M_Veil": "ffffff78"}},
			{"id": "f_hat_desert", "name": "Desert Rose Circlet", "price": 300, "tag": "H", "hair": true,
				"colors": {"M_Metal": "f0c048", "M_Gem": "d01c3c", "M_Veil": "e85a8a70"}},
			{"id": "f_hat_carnival", "name": "Carnival Plume Crown", "price": 350, "tag": "N", "hair": true,
				"colors": {"M_Metal": "f0c048", "M_Gem": "16b6a8", "M_Silk": "e0208c", "M_Silk2": "ff8a1a", "M_Trim": "ffe04a"}},
			{"id": "f_hat_vampire", "name": "Gothic Mini Hat", "price": 300, "tag": "N", "hair": true,
				"colors": {"M_Cloth": "141416", "M_Silk": "9a0f1e", "M_Gem": "c0142a", "M_Veil": "10101090", "M_Leather2": "161618"}},
			{"id": "f_hat_wizard", "name": "Witch's Hat", "price": 350, "tag": "H", "hair": true,
				"colors": {"M_Stars": "4a2272", "M_Silk": "2f8a5a", "M_Metal": "dcdfe6", "M_Gem": "ff5ab4"}},
			{"id": "f_hat_pirate", "name": "Corsair Bandana", "price": 220, "tag": "H", "hair": true,
				"colors": {"M_Silk": "b4171d", "M_Metal": "f0c048"}},
			{"id": "f_hat_royal", "name": "Queen's Tiara", "price": 450, "tag": "N", "hair": true,
				"colors": {"M_Metal": "f2c040", "M_Gem": "c4102a", "M_Cloth2": "f4f0e6"}},
			{"id": "f_hat_winter", "name": "Snow Queen Crown", "price": 380, "tag": "H", "hair": true,
				"colors": {"M_Metal": "cfe4f4", "M_Ice": "9ad8ffb0", "M_Glow": "8ee8ff"}},
			{"id": "f_hat_pharaoh", "name": "Queen of the Nile Crown", "price": 420, "tag": "H",
				"colors": {"M_Metal": "f0c048", "M_Wraps": "2a54c4", "M_Gem": "c8201a"}},
		],
	},
	"dress": {
		"male": [
			{"id": "m_dress_ninja", "name": "Shadow Ninja Suit", "price": 600, "tag": "N", "covers": ALL,
				"colors": {"M_Cloth": "1d2030", "M_Wraps": "5a5d66", "M_Silk2": "a01c1c", "M_Cloth2": "2a2a30"}},
			{"id": "m_dress_wedding", "name": "Groom's Tuxedo", "price": 800, "tag": "N", "covers": ALL,
				"colors": {"M_Cloth": "141416", "M_Silk": "0c0c0e", "M_Cloth2": "f4f4f2", "M_Leather2": "101012", "M_Metal": "e8c25a"}},
			{"id": "m_dress_desert", "name": "Sultan's Robe", "price": 700, "tag": "H", "covers": ALL,
				"colors": {"M_Cloth2": "f2eee4", "M_Trim": "e0b040", "M_Silk": "136b4a", "M_Silk2": "a8161e"}},
			{"id": "m_dress_carnival", "name": "Harlequin Suit", "price": 650, "tag": "N", "covers": ALL,
				"colors": {"M_Diamond": "c8202a", "M_Silk2": "e8b62c", "M_Trim": "f0d070", "M_Cloth2": "f6f4ef", "M_Silk": "1a1a1e", "M_Metal": "f0c64a"}},
			{"id": "m_dress_vampire", "name": "Count's Tailcoat", "price": 750, "tag": "N", "covers": ALL,
				"colors": {"M_Silk": "121216", "M_Silk2": "8a0c18", "M_Cloth2": "f2f0ea", "M_Cloth": "18181c", "M_Leather2": "101012", "M_Trim": "c9a64a"}},
			{"id": "m_dress_wizard", "name": "Archmage Robe", "price": 700, "tag": "H", "covers": ALL,
				"colors": {"M_Stars": "26307c", "M_Trim": "e0b040", "M_Wraps": "d8a73a", "M_Leather": "5a3a22"}},
			{"id": "m_dress_pirate", "name": "Captain's Coat", "price": 650, "tag": "H", "covers": ["UpperArms", "LowerArms", "Hips", "Thighs", "Calves", "Feet"],
				"colors": {"M_Silk": "6e1518", "M_Trim": "e0b040", "M_Cloth2": "f2ede0", "M_Cloth": "3a2a20", "M_Leather2": "17120e", "M_Silk2": "c4a032"}},
			{"id": "m_dress_royal", "name": "Royal Regalia", "price": 900, "tag": "N", "covers": ALL,
				"colors": {"M_Silk": "1d3c9a", "M_Trim": "f0c040", "M_Cloth": "f2f0ea", "M_Leather": "4a2e1a", "M_Metal": "f2c040", "M_Gem": "c4102a"}},
			{"id": "m_dress_winter", "name": "Winter Festival Suit", "price": 500, "tag": "H", "covers": ALL,
				"colors": {"M_Cloth": "c41e24", "M_Fur": "f6f6f4", "M_Leather2": "121214", "M_Metal": "f0c048"}},
			{"id": "m_dress_pharaoh", "name": "Pharaoh's Kilt", "price": 600, "tag": "H", "covers": ["Hips"],
				"colors": {"M_Cloth2": "f4f0e4", "M_Trim": "e8b83a", "M_Wraps": "2a5ac4", "M_Metal": "f2c040", "M_Leather": "8a5a2a"}},
		],
		"female": [
			{"id": "f_dress_ninja", "name": "Kunoichi Garb", "price": 600, "tag": "N", "covers": ["Torso", "Hips", "Calves", "Feet"],
				"colors": {"M_Cloth": "18181e", "M_Cloth2": "4a2272", "M_Silk2": "b01a24", "M_Wraps": "55555e", "M_Leather": "2a2420"}},
			{"id": "f_dress_wedding", "name": "Bridal Gown", "price": 900, "tag": "N", "covers": ["Hips", "Thighs", "Calves", "Hands", "Feet"],
				"colors": {"M_Silk2": "fbf9f4", "M_Trim": "eae6dc", "M_Veil": "ffffff70", "M_Cloth2": "fbf9f4"}},
			{"id": "f_dress_desert", "name": "Desert Dancer Silks", "price": 650, "tag": "H", "covers": ["Hips", "Thighs", "Calves", "Feet"],
				"colors": {"M_Silk2": "138a86", "M_Trim": "f0c048", "M_Veil": "2ab8b080", "M_Silk": "53c8c0", "M_Metal": "f0c048"}},
			{"id": "f_dress_carnival", "name": "Carnival Samba Dress", "price": 650, "tag": "N", "covers": ["Torso", "Hips", "Hands", "Calves", "Feet"],
				"colors": {"M_Silk": "f0a020", "M_Trim": "ffe04a", "M_Silk2": "e0208c", "M_Leather": "f4f2ee"}},
			{"id": "f_dress_vampire", "name": "Gothic Countess Gown", "price": 800, "tag": "N", "covers": ["Hips", "Thighs", "Calves", "Feet"],
				"colors": {"M_Leather2": "141416", "M_Silk2": "8a0c18", "M_Veil": "101012a0", "M_Silk": "121214", "M_Trim": "a8141e"}},
			{"id": "f_dress_wizard", "name": "Sorceress Gown", "price": 700, "tag": "H", "covers": ["UpperArms", "LowerArms", "Hips", "Thighs", "Calves", "Feet"],
				"colors": {"M_Stars": "4a2272", "M_Trim": "dcdfe6", "M_Silk": "a88ad8", "M_Metal": "dcdfe6", "M_Glow": "ff6ad0"}},
			{"id": "f_dress_pirate", "name": "Corsair Outfit", "price": 600, "tag": "H", "covers": ["UpperArms", "LowerArms", "Hips", "Thighs", "Calves", "Feet"],
				"colors": {"M_Cloth2": "f4efe2", "M_Leather": "5a3a22", "M_Trim": "e0b040", "M_Silk": "a8181e", "M_Cloth": "2a2420", "M_Leather2": "161210", "M_Silk2": "1a1a1e"}},
			{"id": "f_dress_royal", "name": "Queen's Gown", "price": 950, "tag": "N", "covers": ["UpperArms", "LowerArms", "Hips", "Thighs", "Calves", "Feet"],
				"colors": {"M_Silk": "8e1020", "M_Trim": "f0c040", "M_Silk2": "f0c040", "M_Gem": "1f4fd8", "M_Cloth2": "f4f0e6"}},
			{"id": "f_dress_winter", "name": "Snow Maiden Coat", "price": 550, "tag": "H", "covers": ALL,
				"colors": {"M_Silk": "8cc4ec", "M_Trim": "dfe8f2", "M_Fur": "f8f8f8"}},
			{"id": "f_dress_pharaoh", "name": "Nile Queen Gown", "price": 750, "tag": "H", "covers": ["Hips", "Thighs", "Calves"],
				"colors": {"M_Cloth2": "f6f2e8", "M_Trim": "e8b83a", "M_Wraps": "2a54c4", "M_Metal": "f2c040"}},
		],
	},
	"attachment": {
		"male": [
			{"id": "m_att_ninja", "name": "Shadow Katana", "price": 450, "tag": "N",
				"colors": {"M_Leather2": "121214", "M_Metal": "c9ccd2", "M_Wraps": "a01c1c", "M_Leather": "2a2420"}},
			{"id": "m_att_wedding", "name": "Heart Balloon & Rose", "price": 300, "tag": "N",
				"colors": {"M_Gem": "c4102a", "M_Jade": "2a8a3a", "M_Cloth2": "f4f4f2", "M_Silk": "e0203a"}},
			{"id": "m_att_desert", "name": "Golden Scimitar", "price": 450, "tag": "H",
				"colors": {"M_Leather": "4a2e1a", "M_Metal": "f2c040", "M_Silk": "8a1418"}},
			{"id": "m_att_carnival", "name": "Carnival Drum", "price": 350, "tag": "N",
				"colors": {"M_Silk": "c8202a", "M_Cloth2": "f4f0e6", "M_Metal": "f0c64a", "M_Trim": "f0d070", "M_Leather": "6a4428"}},
			{"id": "m_att_vampire", "name": "Count's Cape", "price": 550, "tag": "N",
				"colors": {"M_Silk": "121216", "M_Silk2": "8a0c18"}},
			{"id": "m_att_wizard", "name": "Archmage Staff", "price": 500, "tag": "H",
				"colors": {"M_Leather": "5a3a22", "M_Glow": "5ab4ff", "M_Metal": "e0b040"}},
			{"id": "m_att_pirate", "name": "Captain's Parrot", "price": 400, "tag": "H",
				"colors": {"M_Silk": "d0202a", "M_Silk2": "1f56c4", "M_Gem": "f0c020", "M_Trim": "f0c020", "M_Leather2": "121214"}},
			{"id": "m_att_royal", "name": "Ermine Mantle", "price": 650, "tag": "N",
				"colors": {"M_Silk": "8e1020", "M_Fur": "f6f4f0", "M_Leather2": "121214"}},
			{"id": "m_att_winter", "name": "Gift Sack", "price": 300, "tag": "H",
				"colors": {"M_Cloth": "7a5a36", "M_Trim": "f0c040", "M_Silk": "c41e24", "M_Jade": "1f8a4a"}},
			{"id": "m_att_pharaoh", "name": "Crook & Flail", "price": 500, "tag": "H",
				"colors": {"M_Wraps": "e7b53a", "M_Metal": "f2c040", "M_Gem": "1f56c4"}},
		],
		"female": [
			{"id": "f_att_ninja", "name": "Crimson Scarf", "price": 300, "tag": "N",
				"colors": {"M_Silk": "b4171d"}},
			{"id": "f_att_wedding", "name": "Bridal Train", "price": 450, "tag": "N",
				"colors": {"M_Veil": "ffffff80", "M_Silk": "f6f2ea"}},
			{"id": "f_att_desert", "name": "Coin Hip Scarf", "price": 350, "tag": "H",
				"colors": {"M_Silk": "c81c7a", "M_Trim": "f0c048", "M_Metal": "f0c048"}},
			{"id": "f_att_carnival", "name": "Samba Feather Fan", "price": 600, "tag": "N",
				"colors": {"M_Silk": "e0208c", "M_Silk2": "ff8a1a", "M_Trim": "ffe04a", "M_Gem": "16b6a8"}},
			{"id": "f_att_vampire", "name": "Bat Wings", "price": 600, "tag": "N",
				"colors": {"M_Leather2": "24142c", "M_Leather": "141016", "M_Metal": "c9ccd2"}},
			{"id": "f_att_wizard", "name": "Arcane Orbs", "price": 550, "tag": "H",
				"colors": {"M_Glow": "b46aff", "M_Metal": "dcdfe6", "M_Silk": "4a2272", "M_Cloth2": "efe3c4"}},
			{"id": "f_att_pirate", "name": "Corsair Kit", "price": 300, "tag": "H",
				"colors": {"M_Leather": "5a3a22", "M_Metal": "f0c048", "M_Leather2": "2a1c12", "M_Cloth2": "efe3c4"}},
			{"id": "f_att_royal", "name": "Queen's Lace Collar", "price": 550, "tag": "N",
				"colors": {"M_Silk": "8e1020", "M_Veil": "ffffffb0", "M_Cloth2": "f4f0e6", "M_Gem": "1f4fd8"}},
			{"id": "f_att_winter", "name": "Ice Crystal Wings", "price": 650, "tag": "H",
				"colors": {"M_Ice": "9ad8ffa0", "M_Glow": "c8f0ff"}},
			{"id": "f_att_pharaoh", "name": "Wings of Isis", "price": 650, "tag": "H",
				"colors": {"M_Metal": "f2c040", "M_Silk": "1f56c4", "M_Silk2": "c8201a", "M_Gem": "c8201a"}},
		],
	},
}


## Items of one tab for one body, each with "sub", "gender" and its model "part".
static func items_for(gender: String, sub: String) -> Array:
	var out := []
	for a: Dictionary in ITEMS.get(sub, {}).get(gender, []):
		var e := a.duplicate()
		e.sub = sub
		e.gender = gender
		e.part = "X_" + String(a.id)
		out.append(e)
	return out


## Any Avatar item by id (on body `gender`, or on any body with ""), or {}.
static func item(gender: String, id: String) -> Dictionary:
	if id == "":
		return {}
	for g: String in (GENDERS if gender == "" else [gender]):
		for sub: String in SUBS:
			for a: Dictionary in items_for(g, sub):
				if a.id == id:
					return a
	return {}


static func owns(c: Dictionary, id: String) -> bool:
	return id in c.get("avatars", [])


## The worn item id of a tab ("" = none).
static func worn_id(c: Dictionary, sub: String) -> String:
	return String(c.get(SLOT_KEY[sub], ""))


## The worn item of a tab (it must belong to this body), or {}.
static func worn_extra(c: Dictionary, sub: String) -> Dictionary:
	var a := item(c.get("gender", "male"), worn_id(c, sub))
	return a if a.get("sub", "") == sub else {}


## Catalogue entries of one body: one tab, or all tabs with sub "" (optionally
## filtered by a name search).
static func entries(gender: String, sub := "", query := "") -> Array:
	var out := []
	for s: String in SUBS:
		if sub != "" and s != sub:
			continue
		for a: Dictionary in items_for(gender, s):
			if query == "" or a.name.to_lower().contains(query.to_lower()):
				out.append(a)
	return out


const BAG_PREFIX := "mall_"


## The bag key of item `id`.
static func bag_key(id: String) -> String:
	return BAG_PREFIX + id


## The item id of a bag key, or "" when it is not an Item Mall item.
static func id_of(k: String) -> String:
	return k.substr(BAG_PREFIX.length()) if k.begins_with(BAG_PREFIX) else ""


## The bag entry definition of a "mall_<id>" key (Items.item uses it), or {}.
static func bag_item(k: String) -> Dictionary:
	var pt := pet(id_of(k))
	if not pt.is_empty():
		return {"name": pt.name, "kind": "pet", "mall_id": pt.id, "pet_kind": pt.kind, "rarity": "legendary", "nosell": true, "value": 0,
			"desc": ("%s. %s Double-click to mount or dismount. Attacking or casting dismounts you." % [PET_KIND_LABEL[pt.kind], pt.desc]) if pt.kind == "mount"
				else "%s. %s%s Double-click to call or send away." % [PET_KIND_LABEL[pt.kind], pt.desc,
				" It grows from level 1 up to your level, getting bigger and stronger." if pt.kind == "attack" else ""]}
	var a := item("", id_of(k))
	if a.is_empty():
		return {}
	return {"name": a.name, "kind": "avatar", "mall_id": a.id, "sub": a.sub, "gender": a.gender,
		"rarity": "legendary", "nosell": true, "value": 0,
		"desc": "Item Mall %s (%s). Double-click to wear." % [SUB_LABEL[a.sub], a.gender.capitalize()]}


## The bag index holding item `id`, or -1.
static func bag_index(c: Dictionary, id: String) -> int:
	var inv: Array = c.get("inv", [])
	for i in inv.size():
		if inv[i] != null and inv[i].key == bag_key(id):
			return i
	return -1


## Older saves kept bought items only in c.avatars: every owned item that is
## neither worn nor in the bag is put into the bag (when there is room).
static func ensure(c: Dictionary) -> void:
	var worn := []
	for sub: String in SUBS:
		worn.append(worn_id(c, sub))
	for id in c.get("avatars", []):
		if String(id) in worn or bag_index(c, id) >= 0:
			continue
		var i: int = c.inv.find(null)
		if i < 0:
			return
		c.inv[i] = {"key": bag_key(id), "n": 1}


## Buy item `id`; it goes into the bag. Returns {ok, msg}.
static func buy(c: Dictionary, id: String) -> Dictionary:
	var a := item(c.get("gender", "male"), id)
	if a.is_empty():
		a = pet(id)
	if a.is_empty():
		var other := item("", id)
		if not other.is_empty():
			return {"ok": false, "msg": "%s is for %s characters only." % [other.name, other.gender]}
		return {"ok": false, "msg": "This item is not sold here."}
	if owns(c, id):
		return {"ok": false, "msg": "You already own %s." % a.name}
	var slot: int = c.inv.find(null)
	if slot < 0:
		return {"ok": false, "msg": "Your inventory is full. Free a slot first."}
	var why := Economy.spend_silk(c, int(a.price))
	if why != "":
		return {"ok": false, "msg": why}
	if typeof(c.get("avatars")) != TYPE_ARRAY:
		c.avatars = []
	c.avatars.append(id)
	c.inv[slot] = {"key": bag_key(id), "n": 1}
	if typeof(c.get("mall_log")) != TYPE_ARRAY:
		c.mall_log = []
	c.mall_log.push_front({"id": id, "name": a.name, "price": int(a.price), "time": int(Time.get_unix_time_from_system())})
	while c.mall_log.size() > 30:
		c.mall_log.pop_back()
	return {"ok": true, "msg": "Bought %s for %s Silk%s. It is in your inventory." % [a.name, Economy.fmt(int(a.price)), " (test mode: free)" if Economy.TEST_MODE else ""]}


## Wear item `id` from the bag (the one worn in its tab goes back into that bag
## slot), or take off the one worn in tab `sub` with id "" (sub "": all) into
## the bag (into bag slot `to` when given and free).
static func wear(c: Dictionary, id: String, sub := "dress", to := -1) -> Dictionary:
	if id == "":
		var subs: Array = SUBS if sub == "" else [sub]
		var n := 0
		for s: String in subs:
			if worn_id(c, s) != "":
				n += 1
		if n == 0:
			return {"ok": false, "msg": "Nothing to take off."}
		if c.inv.count(null) < n:
			return {"ok": false, "msg": "Your inventory is full. Free a slot first."}
		for s: String in subs:
			var w := worn_id(c, s)
			if w == "":
				continue
			var i: int = to if to >= 0 and to < c.inv.size() and c.inv[to] == null else c.inv.find(null)
			c.inv[i] = {"key": bag_key(w), "n": 1}
			c.erase(SLOT_KEY[s])
		return {"ok": true, "msg": "Avatar items taken off." if sub == "" else "%s taken off." % SUB_LABEL[sub]}
	var a := item(c.get("gender", "male"), id)
	if a.is_empty() or not owns(c, id):
		return {"ok": false, "msg": "You do not own this item."}
	if worn_id(c, a.sub) == id:
		return {"ok": true, "msg": "You are wearing %s." % a.name}
	var i := bag_index(c, id)
	if i < 0:
		return {"ok": false, "msg": "%s is not in your inventory." % a.name}
	var prev := worn_id(c, a.sub)
	c.inv[i] = {"key": bag_key(prev), "n": 1} if prev != "" else null
	c[SLOT_KEY[a.sub]] = id
	return {"ok": true, "msg": "You are wearing %s." % a.name}


# ------------------------------------------------------------------ pets
## A pet by id, or {}.
static func pet(id: String) -> Dictionary:
	for p: Dictionary in PETS:
		if p.id == id:
			return p
	return {}


## The pets of one tab ("ability_pet", "growth_pet", "vehicle"), optionally
## filtered by a name search.
static func pets_for(sub: String, query := "") -> Array:
	return PETS.filter(func(p): return p.sub == sub and (query == "" or String(p.name).to_lower().contains(query.to_lower())))


## Movement speed added by the mount being ridden (0.7 = +70 %), or 0.
static func mount_speed(c: Dictionary) -> float:
	var m := pet(pet_out(c, "mount"))
	return float(m.get("speed", 0.0))


## Get off the mount (attacking, casting, dying); true when there was one.
static func dismount(c: Dictionary) -> bool:
	if pet_out(c, "mount") == "":
		return false
	c.pets_out.erase("mount")
	return true


## The pet out of kind `kind` ("pickup" / "attack" / "mount": the one ridden), or "".
static func pet_out(c: Dictionary, kind: String) -> String:
	var o = c.get("pets_out", {})
	return String(o.get(kind, "")) if typeof(o) == TYPE_DICTIONARY else ""


## Call pet `id` (its summon item must be in the bag) or send it away when it
## is out. One pet of each kind can be out. Returns {ok, msg}.
static func toggle_pet(c: Dictionary, id: String) -> Dictionary:
	var p := pet(id)
	if p.is_empty() or not owns(c, id) or bag_index(c, id) < 0:
		return {"ok": false, "msg": "You do not have this pet."}
	if typeof(c.get("pets_out")) != TYPE_DICTIONARY:
		c.pets_out = {}
	if pet_out(c, p.kind) == id:
		c.pets_out.erase(p.kind)
		return {"ok": true, "msg": ("You dismount %s." if p.kind == "mount" else "%s goes back to rest.") % p.name}
	var old := pet(pet_out(c, p.kind))
	c.pets_out[p.kind] = id
	if p.kind == "mount":
		return {"ok": true, "msg": ("You mount %s." % p.name) if old.is_empty() else "You change to %s." % p.name}
	return {"ok": true, "msg": ("%s is here (%s goes back to rest)." % [p.name, old.name]) if not old.is_empty() else "%s is here." % p.name}
