# Jade Caravan Online — Unity client (work in progress)

A Unity 6.3 LTS (6000.3) port of the Godot client in `pc/`. The Godot project
stays the reference; this project reads the same assets and a baked copy of the
same world.

**State: milestone 5, built and run.** Unity 6000.3.30f1 builds the Windows
and Linux players with no errors. The Linux player was run here (software
renderer) with the built-in self test: the world loads, people and monsters
are animated, walking, a fight, loot, the bag, wearing, potions, two
merchants, the saved file, falling and waking, the teleport, all
eighteen skills, alchemy and the dressing of the character work. The
Windows player was built but has not been run on Windows here.

## What is in it

- The whole world of the Godot client: terrain (height field and ground
  layers), 956 placed buildings and props, 11 878 trees, rocks and bushes,
  82 townspeople, 178 monster spawns, both cities.
- The player's character with the same look, click-to-move, an MMO camera,
  basic attacks, levels and experience (the game's own formulas and tables).
- Monsters with the game's numbers: wander, aggro, chase, attack, leash,
  death and respawn.
- The Dunhuang ↔ Constantinople teleport: teleporter NPCs, platforms, the
  window, the fee, the charge and the fade.

- A small map in the corner and the whole map on M, painted from the terrain.
- Sound: music, an ambience that follows the ground, hits, swings, coins,
  level-up, the teleport (F6 turns it off).
- The meshes the Godot client makes in code that are plain and opaque (tents,
  footbridges, stalls), baked into `built.bin`.

- Items: the game's whole item table (1 873 things, with the shop and field
  gear the Godot client makes at start-up), baked into `items.json`.
- Loot: a kill leaves what `Rules.roll_loot` and `DropGear.roll` give, lying
  on the ground for a minute; walk over it or click it.
- The bag (I or B): three pages of 32, drag to move, right-click or
  double-click to wear or use, sorting, tooltips that compare with what is
  worn. Twelve equipment slots; what is worn adds to attack, defence, life,
  mana, critical chance and speed, by the game's own sums.
- Potions on keys Q and W, with the game's 1.5 s wait.
- Merchants: the armorers, weaponsmiths, jewellers and apothecaries of both
  cities, with the Godot catalogues and prices. Buying costs real gold here
  (the Godot development build has purchases free); selling pays the item's
  value; the last five things sold can be bought back.
- The character is kept between sittings in one file on the computer
  (`character.json` beside `Player.log`): level, experience, gold, bag,
  equipment, skills. Delete the file to start anew.

- Skills, designed anew for this client (they are not the Godot client's
  skills): see below.

## Skills

Three paths of six skills, five ranks each (`Skills.cs`). A character has one
point at level 1 and two more for every level after (47 at the level cap of
24; all ranks of everything would take 90, so a character chooses). Rank
*r* of a skill asks for level `Req + r − 1`. Every point spent in a path
also gives +1% attack (Blade), +1.5% mana (Storm) or +1% life (Guard).
Mana cost grows 12% a rank and 3.5% a level; 0.8% of the mana comes back
each second. All points can be taken back for 200 gold a level.

| Path | Skills (level of the first rank) |
| --- | --- |
| Way of the Blade | Twin Cut (1), Crescent Sweep (3, cone), Piercing Lunge (6, leap and bleed), Whirling Petals (10, around), Sunder (14, breaks defence), Thousand Cuts (18) |
| Way of the Storm | Spark Bolt (1, thrown), Frost Ring (3, slows), Chain Lightning (6, leaps on), Flame Pillar (10, burns), Thunderclap (14, stuns), Tempest (18, a storm that follows) |
| Way of the Guard | Shield Bash (1, stuns), Iron Stance (3, defence), Mending Breath (6, heals), Bulwark Charge (10, rush and throw back), Thorn Guard (14, ward and reflect), War Cry (18, attack and critical chance) |

Monsters can be stunned, slowed, weakened, have their defence broken, bleed
and burn (`Monster.cs`; bosses shake a stun off in half the time and cannot
be pushed). Effects are made in code (`Fx.cs`: rings, slashes, bursts,
columns, bolts, missiles, lights, a shake of the camera) with one particle
shader. The bar holds eight skills on keys 1 to 8; the window is on K
(`SkillUi.cs`). Skills, ranks and the bar are kept in the saved file.

## Alchemy

The rules are the Godot client's (`pc/scripts/logic/alchemy.gd`, settings
`pc/data/alchemy.json`), baked into `items.json` and carried out by
`Alchemy.cs`; the window is `AlchemyUi.cs` (key A, the bag's Alchemy button,
or a walk to an alchemist, who also sells the materials).

- **Elixirs** raise a piece by one level, to +10; each level adds 8% of the
  piece's base stats. Chance for +1 to +10: 90, 80, 70, 55, 40, 25, 15, 10,
  6, 3 percent. A failure keeps the level up to +3, costs one level for +4
  to +6, two for +7 and +8, and destroys the piece for +9 and +10.
- **Helper stones** (up to three an attempt): Lucky (+5% chance), Protection
  (no loss up to +7), Astral (no loss of level), Immortal (no destruction:
  three levels are lost instead), Enhancement Stabilizer (a failed attempt
  keeps the elixir), Advanced Alchemy (a stone always takes, from the upper
  half of its range), Elemental (a new element replaces the old one).
- **Magic stones** add a lasting bonus up to a limit: physical attack and
  defence in percent, critical chance, hit rate, parry, HP, MP. A stone that
  does not take is lost; the piece is never harmed.
- **Attribute stones** give one element. On a weapon every blow adds that
  share of the attack as a second number.

A bag entry carries its level and stones (`Stack.Plus`, `Stack.Opts`), worn
pieces keep theirs by slot, the tooltip lists them, a sold piece comes back
from the buy-back as it was, and the saved file (version 3) keeps all of it;
older files load with plain pieces.

Not used in a fight yet: the resistances that attribute stones give armour,
and the Magical Attack and Magical Defense stones (monsters here deal no
elemental or magical damage). They are stored and shown.

## What the character wears

`Wardrobe.cs` builds the player's body with every part of the model and
shows them by the Godot client's rules, baked by the exporter as
`world.json` "wardrobe": the cloth outfit, the nine armour sets of the
shops (Armor, Protector and Garment in three tiers, six slots each), skin
only where nothing covers it, hair hidden under a helmet. The weapon and the
shield are the worn items' own models (seventeen of them), seated in the
fist by the baked mounts.

Enhanced weapons and shields glow (`Resources/Shaders/JadeEnhance.shader`,
a port of `pc/shaders/enhance_glow.gdshader` with the ten levels of
`weapon_glow.gd`): an additive shell with a rim, a band of light running up
the piece, streaks, a pulse and a travelling hue, from "Silver sheen" at +1
to "Radiant" at +10, with a light from +9 and rising sparks at +10. There is
no bloom in this build, so the shader closes on its colour instead of
clipping to white.

## What is not in it yet

Login and server play (this build is single-player, and its saved file is
local), quests, pets and mounts, the look of worn jewellery, bows in
use (the player is the eastern swordsman), grass and flowers, the horizon,
and walking on the footbridges (the player follows the ground under them).

## How it is put together

| Part | Where |
| --- | --- |
| World and item data baked from the Godot client | `Assets/StreamingAssets/world/` (made by `tools/unity/export_world.gd`) |
| Models, textures, animations, game data | copied from `pc/` by `tools/unity/sync_assets.sh` into `Assets/Resources/G/` (not in git) |
| Game code | `Assets/Scripts/` (namespace `Jade`; `Boot.cs` builds the scene at start-up) |
| Shaders | `Assets/Resources/Shaders/` |
| Build script | `Assets/Editor/JadeBuild.cs` |

Godot and Unity use mirrored coordinates: a Godot point (x, y, z) stands at
(−x, y, z) here (`G.P`, `G.Q`, `G.Yaw`).

## Building

**On GitHub (no Unity needed on your PC):** `.github/workflows/unity-build.yml`
builds the Windows player with GameCI. It needs three repository secrets
(Settings → Secrets and variables → Actions): `UNITY_LICENSE` (the contents of
`Unity_lic.ulf`), `UNITY_EMAIL`, `UNITY_PASSWORD`. The result is the artifact
`JadeCaravan-Unity-Windows` of the run.

**Self test:** start the player with `-jadeshot <folder>`. It walks, fights,
picks up loot, buys and sells, teleports, uses every skill, saves screenshots and `report.txt`
there, and quits (exit code 1 if anything logged an error). A test walk does
not read or write the saved character.

**From a terminal with the Unity CLI:** `tools/unity/sync_assets.sh`, then
`unity build unity --target StandaloneWindows64 --execute-method JadeBuild.Windows --output <folder>/JadeCaravan.exe`
(or `StandaloneLinux64` and `JadeBuild.Linux`).

**On a PC with Unity 6000.3:** run `tools/unity/sync_assets.sh`, open `unity/`
in the Editor, then menu **Jade → Build Windows x64**.

To bake the world again after changing the Godot world:

```
cd pc && godot --path . -s ../tools/unity/export_world.gd
```
