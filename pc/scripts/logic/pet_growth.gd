class_name PetGrowth
## Levels of the attack pets (Item Mall "Growth Pet" tab).
## An attack pet starts at level 1 and gains EXP whenever its owner gains EXP
## from a kill while the pet is out (alone or as a party share). It can never
## be above its owner's level nor above the game's level cap (Game.level_cap()),
## so it grows up with the character until both reach the last level.
## Growing makes it bite harder (a bigger share of the owner's attack plus a
## per-level bonus), bite faster, land more critical bites and cause its effect
## (bleed, slow, stun) more often, and the model itself grows from a cub
## (SIZE_MIN) to full size (SIZE_MAX).
##
## Saved per character in c.pet_lv = {pet id: {"lv": int, "exp": int}}: it is
## part of the character, so on a server the server's copy grows (kills are
## counted there) and reaches the client with the character sync.

const SIZE_MIN := 0.6
const SIZE_MAX := 1.25
## Share of the pet's base damage at level 1 / at the last level.
const POWER_MIN := 0.55
const POWER_MAX := 1.3
## Cooldown between bites at level 1 / at the last level (× its own cd).
const CD_MIN_LV := 1.2
const CD_MAX_LV := 0.8
## Extra critical chance at the last level.
const CRIT_BONUS := 0.06
## Effect chance at level 1 / at the last level (× its own chance).
const EFFECT_MIN := 0.6
const EFFECT_MAX := 1.2


## True if pet `id` is one that grows (an attack pet).
static func grows(id: String) -> bool:
	return String(ItemMall.pet(id).get("kind", "")) == "attack"


static func _rec(c: Dictionary, id: String) -> Dictionary:
	var all = c.get("pet_lv", {})
	if typeof(all) != TYPE_DICTIONARY:
		return {}
	var r = all.get(id, {})
	return r if typeof(r) == TYPE_DICTIONARY else {}


## Level of pet `id` of character `c` (1 when it never grew).
static func level(c: Dictionary, id: String) -> int:
	return maxi(1, int(_rec(c, id).get("lv", 1)))


## EXP of pet `id` toward its next level.
static func exp_of(c: Dictionary, id: String) -> int:
	return maxi(0, int(_rec(c, id).get("exp", 0)))


## EXP a pet needs from level `lv` to the next (the characters' table).
static func exp_to_next(lv: int) -> int:
	return roundi(100.0 * pow(lv, 1.85))


## The highest level pet of a character at `owner_level` may have when the
## game's last level is `cap`.
static func max_level(owner_level: int, cap: int) -> int:
	return clampi(owner_level, 1, maxi(1, cap))


## Add `amount` EXP to pet `id` of `c`; it cannot pass `limit` (max_level).
## At the limit its EXP stops one short of the next level, so it levels up
## as soon as its owner does. Returns the number of levels gained.
static func grant(c: Dictionary, id: String, amount: int, limit: int) -> int:
	if amount <= 0 or not grows(id):
		return 0
	if typeof(c.get("pet_lv")) != TYPE_DICTIONARY:
		c.pet_lv = {}
	var lv := level(c, id)
	var xp := exp_of(c, id) + amount
	var ups := 0
	while lv < limit and xp >= exp_to_next(lv):
		xp -= exp_to_next(lv)
		lv += 1
		ups += 1
	if lv >= limit:
		xp = mini(xp, exp_to_next(lv) - 1)
	c.pet_lv[id] = {"lv": lv, "exp": xp}
	return ups


## 0 at level 1, 1 at the last level `cap`.
static func growth(lv: int, cap: int) -> float:
	if cap <= 1:
		return 1.0
	return clampf(float(lv - 1) / float(cap - 1), 0.0, 1.0)


## Model size factor at level `lv`.
static func size(lv: int, cap: int) -> float:
	return lerpf(SIZE_MIN, SIZE_MAX, growth(lv, cap))


## Multiplier of the pet's base bite damage at level `lv`.
static func power(lv: int, cap: int) -> float:
	return lerpf(POWER_MIN, POWER_MAX, growth(lv, cap))


## Seconds between bites at level `lv` for a pet whose own cooldown is `cd`.
static func cooldown(cd: float, lv: int, cap: int) -> float:
	return cd * lerpf(CD_MIN_LV, CD_MAX_LV, growth(lv, cap))


static func crit(base: float, lv: int, cap: int) -> float:
	return base + CRIT_BONUS * growth(lv, cap)


## Chance (in %, like the skills' status chances) of the pet's bite effect.
static func effect_chance(ch: float, lv: int, cap: int) -> float:
	return clampf(ch * lerpf(EFFECT_MIN, EFFECT_MAX, growth(lv, cap)), 0.0, 100.0)
