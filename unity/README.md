# Jade Caravan Online — Unity client (work in progress)

A Unity 6.3 LTS (6000.3) port of the Godot client in `pc/`. The Godot project
stays the reference; this project reads the same assets and a baked copy of the
same world.

**State: milestone 10, built and run.** Unity 6000.3.30f1 builds the Windows
and Linux players with no errors. The Linux player was run here (software
renderer) with the built-in self test: the world loads, people and monsters
are animated, walking, a fight, loot, the bag, wearing, potions, two
merchants, the saved file, falling and waking, the teleport, the
masteries and every castable skill, the five weapon builds (their rules,
which of STR and INT makes each stronger, how each weapon is held and
swung), the Skill and Character windows (the twelve checks of their
specification), alchemy, the dressing of the character, the look window,
every outfit and costume on both bodies, the worn jewellery, the quests, the
pets and mounts, the start screens (connect, character selection, character
design) and play on a real game server (the Godot server of `pc/`, started
beside the test) work. The Windows player was built but has not been run on
Windows here.

## The start screens

The game opens on three screens of its own (`LoginUi.cs`, `Stage.cs`,
`Deco.cs`, `StoryFilm.cs`), drawn between two dark bands with the game's
logo and frames (`tools/unity/bake_ui.py` paints them into
`Assets/StreamingAssets/ui/`):

1. **Connect.** ID, password (masked; never stored, logged or drawn), and
   the server, with a list of the servers used before. Behind it a film of
   the game's story plays in a loop: five shots of the game's own world
   (Dunhuang Gate, its avenue, a caravan leaving by the east gate, the
   steppe, the walls of Constantinople) with a line of text each. The film
   is `Assets/StreamingAssets/video/story.webm` (VP8, 1280x544, 40 s, no
   sound), played by Unity's `VideoPlayer`. If the file is missing or cannot
   be played the screen shows the living city from a slowly circling camera
   instead. The screen has nothing else but **Connect** and **Exit**: the
   game is entered with an ID and a password only. An ID the server does
   not know yet becomes an account with the first login (the login is tried
   first; when it is refused the client asks for the account to be made, and
   the server's "that ID is taken" leaves the refusal standing, so a wrong
   password to a known account is still refused and makes nothing).
   **When no game server answers** at the address (nothing is listening
   there), the same ID and password open a *profile on this computer*
   instead, and the character screen shows its one character, the **test
   character** (see "The test character" below). The profile keeps a salt
   and a verifier made from the password, the way the server does
   (`<persistentDataPath>/local/<id>.account.json`); the password itself is
   never kept. The first login of an ID makes its profile; after that
   another password is refused. A server that answers and refuses the
   login is not "no server": nothing opens then.
   The old single player (the character of `character.json`) is still in
   the code and the tests use it, but no button leads to it; the test
   character has a file of its own and does not touch it.
2. **Character selection**, after the server has accepted the ID and
   password. Up to six characters of the account stand in a row in the
   city, dressed and armed as the server has them; a click chooses one (it
   steps forward), a double click or **Start** enters the world. **Create**
   opens the design screen, **Delete** asks first, **Exit** goes back to the
   connect screen.
3. **Character design.** Name with a **Check** button (the server answers
   whether the name is free and allowed), gender, class (Blade Warden, Iron
   Knight or Wind Archer, each holding its starting weapon), hair and its colour,
   skin, height, weight, and the kind of the first gear: **Armor**
   (Ironbound: defence and life), **Protector** (Hardened Leather: even) or
   **Garment** (Linen: against magic, and spirit). The figure stands in what
   the server will give: the level 1 chest, legs and feet pieces of that
   kind and the class's level 1 weapon. It can be turned by dragging and
   looked at close ("Face") or whole. **Confirm** has the server make the
   character and returns to the selection screen with the new one chosen;
   **Cancel** returns without making one.

The server (`pc/scripts/net/`) holds six characters an account
(`MAX_CHARS`), answers `name_check`, and keeps `height` and `weight` (0-4)
with each character; both clients scale the body by them
(`Looks.BodyScale`, `Avatar.body_scale`).

**Shooting the film again** (after the world has changed): build the Linux
player, run it with `-jadefilm <folder> -screen-width 1280 -screen-height 544`
(it plays the shots of `Film.cs` at a fixed 24 frames a second and writes
one JPG a frame; `-jadefilmstills` writes three stills a shot to look at
first; a `shots.txt` in the folder replaces the built-in shot list), then
`tools/unity/make_film.sh <folder>` joins the frames with ffmpeg.


## The test character

For now the game is played with a maxed test character, in both ways of
getting in:

- **On a server.** A dedicated server started the usual way replaces every
  account's roster, once, at its next login, by one character made by the
  Godot side's `TestHero` (`pc/scripts/logic/test_hero.gd`): the server's
  highest level (24, the cap of its chapter), 999,999,999 gold and skill
  points, the best piece of every slot at +10 with every stone at its cap,
  full stacks of alchemy materials, every skill of its build. The
  characters the account had are not deleted: they are written to
  `<data>/backup/<id>_<time>.json` first. `--keep-rosters` starts a server
  that leaves the rosters alone. On a server this client still shows and
  moves the character and fights; its bag, skill and character windows are
  closed there, as before.
- **Without a server** (`TestHero.cs`). The profile's character is
  **Tester**: the client's highest level (60), every mastery at 60 and
  every skill at its top, the stat points in STR, the best piece of every
  slot at +10 with every stone at its cap and one element, a dao and a
  shield in the hands and one weapon of each of the other four kinds
  (jian, spear, bow, longsword) at +10 in the bag, a plain copy of the
  weapon and the chest piece to try alchemy on, and a full stack of every
  alchemy material and two of each potion. Gold, skill points, potions
  and alchemy materials are filled up again every second, so nothing runs
  out; the Item Mall is free already (its test mode). Everything of the
  game of one's own works: bag, equipment, shops, alchemy, skills, quests,
  pets. The character is kept in
  `<persistentDataPath>/local/<id>.character.json`.

The online walk (`-jadenet host:port`) checks both: a test-roster server
on the next port, and nobody on the port after it.

## What is in it

- The whole world of the Godot client: terrain (height field and ground
  layers), 956 placed buildings and props, 11 878 trees, rocks and bushes,
  82 townspeople, 178 monster spawns, both cities.
- The player's character, click-to-move, an MMO camera, basic attacks, levels
  and experience (the game's own formulas and tables).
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
- Every item has a picture of its own: weapons, shields and armour are
  photographed from their models, the rest is drawn (see "Every item its own
  picture" below).
- The inventory (I or B): three pages of 32 beside the character's own
  figure and what it wears (see "The inventory window" below), drag to move,
  right-click or double-click to wear or use, sorting, tooltips that compare
  with what is worn. Thirteen equipment slots; what is worn adds to attack,
  defence, life, mana, critical chance and speed, by the game's own sums.
- Potions on keys Q and W, with the game's 1.5 s wait.
- Merchants: the armorers, weaponsmiths, jewellers and apothecaries of both
  cities, with the Godot catalogues and prices. Buying costs real gold here
  (the Godot development build has purchases free); selling pays the item's
  value; the last five things sold can be bought back.
- The character is kept between sittings in one file on the computer
  (`character.json` beside `Player.log`): level, experience, gold, bag,
  equipment, skills, the look and the costumes owned. Delete the file to
  start anew.

- Masteries, skills, builds, the character sheet and the Skill and
  Character windows, designed anew for this client (they are not the Godot
  client's): see below.
- The character, the clothes and the jewellery, designed anew for this
  client: see "The character" below.

## Masteries, skills and builds

Designed anew for this client (`Skills.cs` the rules, `SkillBook.cs` the
data, `SkillActs.cs` what each skill does). The layout is the familiar one of
mastery trees; every name, icon and effect is this game's own.

- **Fourteen masteries**, each with a level (0 to 60) and a tree of skills:
  five weapon masteries (Sword and Shield, Jian Arts, Spear Arts, Bow Arts,
  Longsword Arts) and nine elements (Fire, Cold, Lightning, Force, Poison,
  Shadow, Blood, Spirit, Dragon). 170 skills in all: active skills,
  strengthenings cast on oneself and passives that are always at work.
- **The rules.** A mastery cannot pass the character's level, and all
  masteries together cannot pass three times the level, so a character
  chooses. A level of a mastery costs `20 + 8 × level` skill points. Level
  *r* of a skill asks for its mastery at `Req + r − 1` and for the skills it
  is joined to above it, and costs `(5 + 2 × Req) × (1 + 0.35 × (r − 1))`
  points. A skill has up to twenty levels: the first ten ask one mastery
  level each, the eleventh to the twentieth three each
  (`Skills.ReqMastery`), and none may ask for more than mastery 60
  (`Skills.TopRank`), so a first-row skill reaches level 20 at mastery 40
  and the highest arts stop earlier. The burning hand stays at ten.
- **Past the old summit.** Every mastery has two arts beyond its old tree
  (`SkillBook.High`): an art at mastery 30 at the end of its second line
  (`<mastery>_high`) and a master's passive at 40 at the end of its third
  (`<mastery>_master`: its own stat, critical rate and life). Skill points: 60 to begin with,
  `30 + 15 × level` at every level, and one or more for every kill.
  Everything can be unlearned for 200 gold a level.
- **Each element has the same bones and its own mark**: an edge on the
  weapon, a bolt, a passive, a strengthening, a wave, a ward, a blast, an
  art of its own, a rain and a master skill. Fire burns; cold slows and
  freezes; lightning stuns and leaps; force breaks armour and throws;
  poison lingers and weakens; shadow strikes critically and curses; blood
  gives life back; spirit heals, wards and gives mana; the dragon hits
  hardest. Element skills strike with **magical attack** against the
  monster's magical defence, whatever weapon is in the hand.
- **The burning hand** (`SkillDef.Grasp`): the first skill of Fire, Cold and
  Lightning (Ember Grasp, Rime Grasp, Storm Grasp) sets the hand that holds
  the weapon alight for 10 s (20 s cooldown). While it burns, every blow and
  weapon skill adds a share of *the blow as it landed* as element damage:
  +110 % at level 1 up to +200 % at level 10, so a blow of 50 becomes 150
  (`Player.Blow`). One such hand at a time. What is seen (`Fx.Grasp`,
  `Fx.GraspFx`): flames, mist or arcs on the fist, shed along the weapon's
  own long line, the element running over the weapon as a shell of the
  enhancement shader, and a flickering light. The other six elements keep
  the plain edge (a flat addition for 30 s).
- **Five builds, and only five: the weapon in the hand is the build**
  (`Arms.cs`). See "The five weapon builds" below.
- The eighteen skills of the earlier versions are in these trees with the
  same ids and strength. A saved file from before the masteries is carried
  over (`Skills.FromOldSave`): what was learned stays, its masteries are
  raised to carry it, the rest of the level's points are free.

## The five weapon builds

| Build | In the hands | Stat | A plain blow | Reach | Its mastery |
| --- | --- | --- | --- | --- | --- |
| Sword and Shield | a dao and a shield | **STR** | every 1.25 s, 100% of physical attack | 2.4 m | Sword and Shield (12 skills); the shield blocks |
| Single Sword | a jian, the other hand empty | **INT** | every 1.06 s, 95% of magical attack | 2.4 m | Jian Arts (10); +10% cast speed |
| Spear | a spear in both hands | **INT** | every 1.38 s, 115% of magical attack | 3.4 m | Spear Arts (10); thrusts go through a line |
| Bow | a bow in both hands | **STR** | every 1.25 s, 90% of physical attack | 16 m | Bow Arts (10); arrows fly and land |
| Longsword | a longsword in both hands, no shield | **STR** | every 1.63 s, 150% of physical attack | 2.8 m | Longsword Arts (10); the heaviest blows |

- **STR or INT.** A STR weapon's blows and skills are counted from physical
  attack against the monster's physical defence; an INT weapon's from
  magical attack against its magical defence. The weapon's own attack goes
  whole into the attack its build uses (and 60% into the other). So points
  in the build's stat make it hit harder; points in the other stat give
  life and defence (STR) or mana and the elements (INT) only. The self test
  measures it in blows on a living monster at level 20 with all 57 points
  one way or the other: every build does about 1.7 to 1.8 times the damage
  with its own stat, and with their own stat the five builds are within
  1.3 times of each other in damage a second (the bow and the shield pay
  for range and blocking).
- **The rules.** A shield goes with a dao only: taking up any other weapon
  puts it into the bag. A weapon mastery's skills need that weapon in the
  hand, and its passives work only while it is held; what was cast with one
  weapon's arts ends when the weapon changes. The nine element masteries go
  with every weapon. The Mastery tab's "Builds" panel takes up a build's
  weapon from the bag; changing costs nothing but the points already spent.
- **The weapons.** The weaponsmith sells three of each kind, at levels 1, 8
  and 20: fifteen models, every one its own (`tools/pc/build_shop_weapons.py`
  makes them in Blender; the dao and the spear lines are new). Monsters
  leave dao and spears beside the jian. A new character wears a dao and a
  shield and carries one plain weapon of every other kind to try them; a
  saved file from before the builds gets the same (`Save.cs`, version 6).
- **The gear of Constantinople.** Its weaponsmith, armourer and jeweller
  sell wares of their own at levels 32, 42 and 52 (shops `c_weaponsmith`,
  `c_armorer`, `c_jeweller`): twenty-one more weapon and shield models
  (seven lines, three themes: Tidewatch, Porphyry, Sunfire), nine armour
  sets with meshes and colours of their own (`Wardrobe.Prefix`:
  `A_armor4_chest` and so on; `Looks.Armours` `armor/3` .. `garment/5`),
  each with an outline of its own (layered pauldrons, tassets, capes,
  wings, crowns), and three sets of earrings, necklace and ring built in
  `Jewels.cs` (forms `pearl`, `porphyry`, `halo`) with hand-drawn icons. The
  level table has sixty rows, so a character can reach them.
- **How they are held and swung** (`ArmPose.cs`). The animation set has no
  spear, bow or two-handed clips, so the arms have a layer of their own
  that runs after the clip: the weapon's path is written in the body's
  space, the right hand is solved to the grip, the left hand to the shaft
  (sliding along a spear) or the hilt, with two-bone IK; what the arms
  cannot reach is brought nearer, so the hands stay on the weapon. A bow is
  lifted, the trunk turns, the right hand draws the string to the jaw with
  an arrow on it, and the arrow that flies is the blow (`Arms.Loose`). Each
  weapon's skills have their own ways (`SkillActs.cs`: a strike, a line run
  through, a fan, full turns, a leap, a slam, arrows shot, fanned, rained
  and sent through a line), swung in the way of the weapon in the hand.
- **The glow of "+"** is laid on every one of the fifteen models the same
  way (`Wardrobe.Glow`): a frost edge at +3, a violet aura at +6, a light
  from +9 and rising sparks with shifting colours at +10.
- **Online** nothing of this is counted here: the server decides blows as
  before, and the class rules of the server's characters stay.

Monsters can be stunned, slowed, weakened, have their defence broken, bleed,
burn and be poisoned (`Monster.cs`; bosses shake a stun off in half the time
and cannot be pushed). Some monsters deal a third of their blow as an
element, met by magical defence and that resistance. Effects are made in
code (`Fx.cs`).

## The character sheet: one source

`CharStats.cs` computes one sheet from the level, STR and INT, what is worn
(with its enhancement and stones), the passives, the weapon in the hand (the build) and what is cast
on the character. The bars, both windows, the bag and every blow read that
sheet (`Player.Stat`, `Player.Blow`, `Player.Spell`), so a number shown is
the number used. With nothing worn, placed or learned it equals the Godot
client's level table at every level (the self test checks it).

- Three stat points a level. **STR**: +5 life, +2.2 physical attack, +0.08%
  physical damage, +0.5 physical defence, a little critical damage.
  **INT**: +10 mana, +2.3 magical attack, +0.08% magical and +0.05%
  elemental damage, +1.2 magical defence. Placing points keeps the share of
  life and mana (it is not a free potion). All points come back for 150 gold
  a level.
- Also on the sheet: critical rate, attack and cast speed, hit and parry,
  physical and magical penetration, block (only with a shield), evasion,
  resistances to fire, cold, lightning and poison (at most 75%), life and
  mana regeneration at rest and in a fight, movement speed, attack range.

## The Skill window (S) and the Character window (C)

Both are drawn with one kit (`UiKit.cs`: brushed dark metal, gold rims, blue
and orange accents, the same tabs, buttons and tooltips) and open and close
with one movement (`UIAnimationController.cs`). The interface is laid out on
a canvas 900 units high and scaled to the screen.

| Script | What it does |
| --- | --- |
| `MMORPGWindowManager.cs` | which windows are open, which give way to which, Esc, the game menu |
| `KeyboardInputManager.cs` | the keys of the windows and of the bar, in one table (`Press` lets a test press one) |
| `SkillWindowController.cs` | the S window: three groups of tabs (Mastery, Weapon, Element) and under them the group's masteries, the detail panel, Upgrade |
| `MasteryWindowController.cs` | the Mastery tab: every mastery with its Upgrade button, the chosen one, the five builds (STR or INT, and the button that takes up the weapon) |
| `SkillTreeController.cs` | a mastery's skills in rows (`Rows`): one line of the tree to a row, each skill a tile with its level in the corner, its name, and ADD or MAX under it; dim when locked, joined to what it needs. `Draw` is the small tree of the Mastery tab |
| `SkillTooltipController.cs` | tooltips and the rows of the detail panel (now and at the next level) |
| `SkillBarController.cs` | the bar of ten: drag and drop, keys 1 to 9 and 0, the mouse, cooldown, mana, level, the flash of use, the cast bar |
| `CharacterWindowController.cs` | the C window |
| `CharacterModelPreview.cs` | the living figure: a second camera on the player's own body, turned and zoomed with the mouse |
| `EquipmentSlotController.cs` | the thirteen slots around the figure |
| `CharacterStatUI.cs` | the header and the four groups of numbers |
| `StatAllocationController.cs` | STR and INT: +, the preview, Confirm, Reset |
| `UIAnimationController.cs`, `UiKit.cs` | the shared movement and look |

Each can be driven without the mouse (`SelectTab`, `Select`, `PressUpgrade`,
`PressRaise`, `Put`, `PressBar`, `Add`, `Confirm`, `Wear`, `TakeOff`,
`Toggle`, `Escape`), which is how the self test goes through the twelve
checks of the specification.

Keys: S skills, C character, I or B the bag, K (or L) quests, M the map, P
pets, A alchemy, O the look window, 1 to 9 and 0 the bar, Esc. The same key
closes what it opened. A window that opens makes room (the Skill window
stands alone; the bag may stay beside the Character window). Esc closes the
window on top; with none open it lets go of the target; with neither it
opens the game menu. The keys named here are the ones the game starts with;
Options, Keys changes them. Under the Skill window, the Character window and the
menu the world does not answer the mouse or the skill keys, so no blow is
struck by accident; the controls are back the moment the window closes.

The thirteenth slot is a second earring ("Accessory 2"): the Godot item
table has twelve slots, and this client wears a second earring in its own.

## The game menu, Options and Help (Esc)

Esc with nothing open and nothing targeted opens the game menu: Return to
the game, Options, Help, Play online (or Leave the server), Save now, Quit
the game. Options and Help take the menu's place; Esc in either goes back
to the menu.

| File | What it holds |
|---|---|
| `Options.cs` | one set of choices (`Options.Set`), the set in force (`Options.Now`), the four ready-made qualities, `Apply` (makes the game follow the set), `Load`/`Save` (PlayerPrefs, `jade.opt.*`) |
| `OptionsUi.cs` | the Options window (a working copy, the four tabs, Default / Confirm / Cancel / Apply) and the Help window |
| `KeyboardInputManager.cs` | the actions and their keys, the keys a player may give away, the names the hint lines write |

The window works on a copy. **Apply** puts the copy in force and keeps it
for the next run, **Confirm** does the same and closes, **Cancel** (or Esc,
or the cross) throws the copy away, **Default** sets the open tab back to
what the game starts with (still to be applied). The line above the buttons
says what the row under the pointer does.

- **Video.** Resolution and full screen or window (`Screen.SetResolution`),
  brightness (the exposure of the finishing pass), and the graphics rows:
  shadows (off, or their resolution, reach and cascades), view distance (the
  far plane, the fog that hides it, the plants' range and the LOD bias),
  character distance (the actors' layer), texture detail (the mipmap limit),
  texture filtering, grass (off, or how far and how thick the blades stand),
  glow, soft shading, edge smoothing (the three switches
  of `JadePost`; a pass that is off is not run), anti-aliasing, vertical
  sync and a frame limit. "Graphic quality" sets the graphics rows at once
  (Low, Medium, High, Ultra); a row changed by hand makes it read Custom.
  Ultra is the picture the game had before the window existed.
- **Sound.** Music, effects and surroundings, each a slider and a switch.
  The slider's square is the loudness. They are heard while they are moved;
  Cancel puts the old levels back.
- **Keys.** Fourteen actions, two keys each: the windows, the Item Mall,
  the two potions, talk, nearest target, sound on and off. Click a box and
  press a key; a key another action had is taken from it and the line says
  so; Delete empties the box, Esc leaves it. 1 to 0, Esc, Enter, F3, F4 and
  F9 cannot be given away. The hint lines, the potion slots and the Help
  window write the keys in force.
- **Game.** Display (damage numbers, the small map, the quest tracker, the
  key hints, the frame rate, a red pulse at the rim of the screen under a
  quarter of health), Names (your own, other players, monsters, townsfolk,
  pets, dropped items; a target keeps its name and quest marks stay), Other
  (camera turn speed, inverted up and down, camera shake).

Everything in the window is this client's own; nothing is sent to a server.
`-jadeoptions` walks through it: the menu, Help, every tab, the Low quality
and what the engine then runs with, Default, the sound while a slider
moves, Cancel, new keys used in the world, and reading the kept choices
back as the next start does.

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

## The character

The body models are the Godot client's (two bodies with every garment as a
part of one skinned model); what is made of them is this client's own
design: the materials, the outfits, the costumes, the jewellery and the
window that chooses among them.

**Materials** (`Resources/Shaders/JadeCharacter.shader`, `CharMat.cs`). One
surface shader with its own lighting, steered by numbers, gives each kind of
surface its look: skin (soft wrapped light with a warm edge to the shadow),
hair (a highlight that runs along the strands), eyes (the iris recoloured in
the shader), cloth, silk, leather, lacquer, plates, polished metal, gems,
jade, fur, veils and ice (`JadeCharacterFade.shader` for the see-through
ones). Polished kinds reflect a made-up sky, since this build has no
reflection probes. The townspeople and the humanoid monsters use the same
materials (`AvatarView.Tinted`).

**The look** (`Looks.cs`, kept in the saved file, version 4):

- body: man or woman, six skins, four hair styles each, ten hair colours,
  six eye colours, headwear (headband, topknot wrap, hair ornament, straw
  hat), and for the man a beard and a chest tattoo;
- five outfits for each body (Indigo Caravaner, River Scholar, Steppe
  Wrestler, Dune Courier, Jade Envoy; Oasis Scout, Lotus Dancer, Court
  Archivist, Silk Road Trader, Pass Ranger), each with a dye of nine colours
  for its main cloth;
- the nine armour sets of the shops in their own materials (Frontier Lamellar,
  Bronze Scale, Bright Mirror; Rawhide, Oxblood Hide, Stormhide; Hemp Robe,
  Cloudsilk, Sunweave). Armour takes the outfit's place where it is worn;
  every worn piece is drawn in its own kind and band, slot by slot, on the
  player's body, on the figures of the character screen and on the other
  players alike (`Wardrobe.Dress`, `Folk.FromLook`), so a character is seen
  everywhere in exactly what it has put on. The plain tunic and shoes that
  characters made before the gear choice still wear are drawn as the cloth
  and leather they are (`Wardrobe.Plain`). The pieces of an outfit that read
  as gear (shoulder guard, weapon strap, bound wrists and shins) are worn
  by the people of the cities only, not by a player's character
  (`Wardrobe.GearLike`);
- ten costumes of three pieces each (outfit, headpiece, companion piece),
  bought with gold in the look window and worn over the armour without
  changing its numbers: Moonshadow, Jade Ceremony, Dune Wind, Harvest Fair,
  Midnight Court, Stargazer, River Corsair, Imperial Dawn, Snowpass, Sun
  Oracle. A costume can be tried on before it is bought.

`Wardrobe.cs` shows the parts by these choices: skin only where nothing
covers it, hair hidden under a helmet or a hood, the tattoo only on a bare
chest. The weapon and the shield are the worn items' own models (seventeen
of them), seated in the fist by the baked mounts.

**Jewellery** (`Jewels.cs`, `MeshKit.cs`). Worn earrings, necklaces and
rings are built in code, in three designs (Caravan Copper: hoops and a
disc; Silver Lotus: petals and a drop; Golden Phoenix: feathers and a cut
stone), plus plain bands, stone rings and signets for the shop's simple
rings. The necklace lies on whatever is worn on the chest: `tools/unity/bake_body.py`
reads the body models and writes `body.json` (the top and the front surface
of every chest-covering part), and the chain is laid over the parts that
show. Gloves hide the rings, a helmet or a hood the earrings; an enhanced
piece glows like an enhanced weapon. The bag's icons are drawn to match
(`Icons.cs`).

**The look window** (`LookUi.cs`, key O, or the Look button of the Character window): the body, the outfit and the
costumes on three pages, beside a picture of the character from a camera of
its own that can be turned and brought close to the face.

Enhanced weapons and shields glow (`Resources/Shaders/JadeEnhance.shader`,
a port of `pc/shaders/enhance_glow.gdshader` with the ten levels of
`weapon_glow.gd`): an additive shell with a rim, a band of light running up
the piece, streaks, a pulse and a travelling hue, from "Silver sheen" at +1
to "Radiant" at +10, with a light from +9 and rising sparks at +10. There is
no bloom in this build, so the shader closes on its colour instead of
clipping to white.

## Quests

The quests of the Godot client: the twelve of Dunhuang and the eighteen of
Constantinople (Lv 30 to 58: the walls, the marauders and their insignia,
the plains' beasts, the corsairs on the coast and Captain Vane's compass,
the frost and ember grounds, the Sun Guardians and, last, the Sun
Colossus). `tools/unity/bake_quests.py` bakes them into
`StreamingAssets/world/quests.json`; the rules are in
`Quests.cs`: kill, collect and talk objectives, level and chain requirements,
rewards of experience, gold and items (refused while the bag has no room),
abandoning, and the saved state. People with a quest to give show "!", those
to return to show "?". Clicking a person (or E beside them) opens the quest
window (`QuestUi.cs`); the tracker stands under the map and K (or L) opens the log.
One objective of the Godot data (the bandit archer) is left out: that monster
is not in the Unity world.

## The caravan trade

Between the two cities runs a trade of this client's own (`Caravan.cs` the
rules, `CaravanUi.cs` the window). It is **single-player**: it is not on the
game server and not in the Godot client, where the two caravan masters only
stand at their posts.

- **Caravan Master Hong** stands across the road from Dunhuang's
  teleporter, **Caravan Master Yusuf** across from Constantinople's. Each
  sells four goods of his city by the crate (Dunhuang: tea, silk,
  porcelain, jade; Constantinople: wool, glass, spice, amber; 150 to 900
  gold a crate) and buys the other city's for about 1.6 times what they
  cost there. Goods sold back where they were bought return four fifths.
- **The pack camel** carries the load and follows the trader (crates in
  the colours of the goods on its back). It carries 10 crates for a Porter;
  the profit brought home raises the rank (Trader at 20 000 gold, Merchant
  at 80 000, Caravan Master at 250 000, Lord of the Road at 700 000) and
  the camel then carries 14, 18, 24 and 30.
- **The road must be walked.** The teleporters take no loaded caravan.
  Every 170 to 260 m walked outside the cities raiders fall on the caravan,
  two to four of them at about the trader's level: bandits near Dunhuang,
  marauders in the ravine, corsairs on the plains. They do not come back
  when they are down. If the trader falls, half the load (the dearest
  crates first) is lost.
- The load, the profit and the runs are in the saved file. A line at the
  top of the screen says what is carried, where it is bound and what it is
  worth there.

## Set bonuses and the glow of + weapons

- **The nine armour sets of Constantinople give bonuses** for two, four and
  six pieces of one set (`Items.SetRules`, added to the sheet in
  `CharStats.Mods`): heavy armour gives physical defence, then life, then
  both attacks; protectors give critical rate, attack speed, then attack
  and evasion; garments give magical defence, mana, then magical attack
  and cast speed. The Lv 42 sets give 1.3 times and the Lv 52 sets 1.6
  times the Lv 32 amounts. A piece's tooltip lists the steps (green when at
  work), and the Character window names the set worn and its count. The
  Godot client and the game server do not have set bonuses.
- **The glow of + weapons is stronger at the steps that matter**
  (`weapon_glow.gd` in the Godot project is the one source; the world
  export carries it to `Wardrobe.cs`): a light on the weapon from +5,
  sparks from +7, and at +10 a wide halo, a rainbow sheen and a burst of
  sparks.

## The far plains and the Celestial Colossus

Past the eleven monster groups of Constantinople's plains (Lv 30 to 58) lie
three new grounds from the Godot world: the **corsairs' landing** in the
north (corsairs, gunners and Captain Vane), the **frost and ember fields**
in the north-east (ice golems, flame golems, and magma scorpions in the
south-east) and the **Sun Altar** in the far north-east, a ring of standing
stones where Sun Guardians keep the **Celestial Colossus**, the Lv 60 world boss.
The Colossus wakes again two minutes after it falls (`respawn` in the
monster data); everything else keeps the usual few seconds.

## Pets and mounts

`tools/unity/bake_pets.py` bakes the Godot client's animals (item mall, pet
models, growth rules, mount seats) into `pets.json`: five collectors, five
fighters and ten mounts. They are bought with gold in the Companions window
(P) and kept as a set; one of each kind is out at a time.

- Collectors fetch what lies within their range into the bag (the kitten
  goes for equipment first, the piglet for the most valuable thing).
- The animals that are out show as portraits at the top right, left of the
  minimap: picture, name, and for a fighter its level and EXP bar. A click
  on a portrait opens the Companions window at its kind.
- Fighters bite the monster being fought. They earn a share of the owner's
  experience, never pass the owner's level, grow in size, bite harder and
  faster with level, and each has its own gift (bleed, slow, stun, critical
  bites, harder bites on weak prey).
- Mounts add 50–75 % to the speed. The rider sits on a seat point carried by
  the mount's spine bone, in the riding pose, with legs spread to the
  mount's girth; attacking, casting or falling dismounts.

A pet or a mount that is bought (with gold in the Companions window, or in
the Item Mall) drops into the bag as its own item, "summon_<pet>", with a
picture taken from its model. A double click (or a right click) on the item
calls the animal; the same again sends it back. The item cannot be sold and
does not stack; a full bag refuses the purchase. `Pets.Owned` stays the
truth for growth and saves: when a saved game is read, `Pets.StockBag()`
puts back the item of every owned animal that is missing from the bag, so
animals bought before this change appear there too.

Not ported: the pet storage window of the Godot client (collectors bring
things straight to the bag), and four older pets without a walking rig.

## The Item Mall (F10)

The Godot client's Item Mall (`pc/scripts/logic/item_mall.gd`, its F10) in
this client: `Mall.cs` is the catalogue and the rules, `MallUi.cs` the
window.

- F10 asks first ("The world does not stop while the Item Mall is open. It
  is safest to use it inside a city."). Yes opens the window, F10 or Esc
  closes it. While it is open the world's keys and clicks are held back.
- Categories as in the Godot client: Avatar (Hat, Dress, Attachment: the ten
  costume themes for each body, sixty pieces) and Pet (Growth Pet: the five
  fighters, Ability Pet: the five collectors, Vehicle: the ten mounts). The
  main page shows the new pieces for each body and the animals.
- A search line ("Write item name"), cards with a picture taken of the thing
  itself (a figure in the piece from a small studio out of sight, or the
  animal), a NEW or HOT mark, the price in Silk and the state (1 Unit, Owned,
  Worn, Out, or the body it is cut for).
- A click chooses: a costume piece is tried on by the character's own figure
  in the picture on the right (drag to turn, wheel to come closer,
  "Original" shows the character as it is), an animal is shown large. A
  double click, or the button, buys; the same button then wears, takes off,
  calls, sends back, mounts or dismounts. "Take off all" takes every costume
  piece off. Under it the buying list (the last thirty purchases) and the
  obtained list.
- Silk follows the Godot client's rule: `Mall.TestMode` (on in this build)
  shows 999,999 Silk and makes every purchase free; with it off Silk is paid
  from the saved balance. There is no way to buy Silk in this build, and
  nothing is sold for real money.
- What is bought is owned exactly as what is bought with gold: the look
  window (O) and the Companions window (P) show it, and their gold shops
  stay as they were. The buying list is in the saved file.
- The mall is single-player only for now: on a game server F10 says so and
  opens nothing (the server keeps no Silk for this client yet).

The connection screen moved from F10 to **F9** (F9 also leaves a server).

### The dresses: woven, not painted

The twenty outfits of the Dress page (ten for each body) were designed again
for this client's renderer. `Resources/Shaders/JadeFabric.shader`
(`Jade/Fabric`) and `Fabrics.cs` make cloth out of a design, not a flat
colour:

- a pattern woven across the garment (scales, plumes, damask, trellis,
  stripes, coins, harlequin diamonds, stars, twill, roundels, ermine,
  snowflakes, pleats, bands, basket weave), painted by code at first use into
  a small texture (motif, metal thread, sequins and relief in its four
  channels) and laid over the cloth in the garment's resting shape, so it
  does not swim when the body moves and needs no texture coordinates;
- metal thread that catches the sky, sequins that flash as the wearer turns,
  and a relief that takes the light;
- a colour that changes from the shoulders to the hem, and a border band
  (key, vine, scallop, northern stars, wave, dagger points) woven a set
  height above the lowest edge of each piece;
- five new cloth kinds (satin, brocade, velvet, linen, knit) beside the
  character shader's own.

The same materials are on the player, on the figures of the mall's pictures
and on anyone else who wears a costume. Everything is drawn by this
project's own code; there are no bought or copied textures in it.

## The status frame (top left)

The Godot client's status frame (`pc/scripts/ui/character_status.gd`) in
this client: `StatusUi.cs` and `Resources/Shaders/JadeHud.shader`.

- A round, live picture of the character's face (the character's own body,
  seen by a camera of its own with two lamps that shine for it alone) in a
  forged ring with a gold inlay and rivets, beside an iron plate with the
  name and the level.
- Life and spirit as glossy bars: they ease to the real value, a pale trail
  shows for a moment what was just lost, a sheen moves across them, the life
  pulses under a quarter. The target's bar is drawn the same way.
- A new level flashes the ring and makes the level leap.
- What strengthens the character stands beside the frame (below it on a
  narrow screen): the skill's sign in its colour, a clock hand darkening
  what has run out, the time left under it, a leap when it arrives and a
  pulse in its last three seconds. The pointer over one names it.

The metal, the bars and the clock hands are painted by the shader into small
textures the HUD shows, so they look the same at every resolution.

## The inventory window (I or B)

The Godot client's inventory (`pc/scripts/ui/inventory_window.gd`) in this
client's own drawing: `BagUi.cs`, in the frame, tabs and buttons of `UiKit`.

- **Left, the bag.** Three page tabs, a page of four slots across and eight
  down (as `items.json` lays a page out), and under it Sort, Alchemy and the
  gold. A slot's rim is the colour of the piece's rarity; a stack shows its
  count, an enhanced piece its "+n".
- **Right, the figure.** The character's own living picture (the same camera
  as the Character window's: what is worn or taken off shows at once), turned
  by dragging on it or with the buttons under it, the wheel looks closer.
  Round it stand the slots of what is worn: weapon and shield above; head,
  chest, legs, earring and ring down the left; shoulders, hands, feet, the
  second earring and ring facing the first, and the necklace down the right.
  Between weapon and shield: level, build, attack, the two defences, life and
  mana. A piece is dragged from the bag onto its slot (or let go on the
  figure, which puts it where it belongs); right-click or double-click takes
  it off; dragging it onto a bag slot puts it there.
- **Under the figure, the Avatar slots**: headpiece, outfit, companion. They
  show the costume pieces worn (`Looks`). A click opens that slot's wardrobe,
  the list of the pieces owned (from the Item Mall or the look window) that
  the body now can wear; right-click takes the piece off. Nothing is bought
  here and a piece that is not owned cannot be put on.

The window stands at the right edge, under the map and above the skill bar.
Where another window needs the room its right side folds away and the pages
stay: beside the Character window (which has the figure and the slots
itself), the look window, the pets, a quest giver's words, and when a
merchant and alchemy are both open. Alchemy alone stands to its left, a
merchant alone at the left edge, with the whole inventory open.

`-jadebag` walks through it (the places of every slot, wearing each piece
from the bag, taking off into a named slot, the pages, sorting, the Avatar
slots and their wardrobe, folding and unfolding, alchemy and a merchant
beside it) and takes ten pictures.

## Every item its own picture

The pictogram of a kind (one helmet for every helmet) is only what stands in
for a frame or two. Each item now has a picture of its own (`ItemPics.cs`),
shown wherever an item is: the bag, the slots of what is worn, a merchant's
rows and buy-back, alchemy, the quick slots and under the mouse while
dragging (`Icons.For` gives it, `Icons.TintFor` leaves it in its own colours).

- **Weapons, shields and armour are photographed.** The model the character
  would hold or wear stands in a small studio far under the world, on a layer
  of its own with its own three lamps (the sun does not reach it, so a picture
  is the same at any hour), and a camera with no perspective takes it twice,
  on black and on white: what differs is background, so the picture has none.
  A piece of armour is the part of the body mesh it is, alone, in the set's
  materials (one glove, the left pauldron); a blade lies across the picture
  and is drawn broader than it is, a spear shows its head, a shield its face.
- **What shares a model is told apart by its make.** The class weapons
  (jian, longsword and bow, six of each), the recruits' dao and spear and the
  six plain shields have one model per kind in the hand; in the picture each
  is in the steel, wood, silk and stone its name promises (`metals`, and for
  the shields' painted face a turn of colour, `grades`). The class armour and
  the plain boots, which have no model at all, are shown as the cut of a set
  in colours of their own (`pieces`).
- **What has no model is drawn** (`ItemArt.cs`, in code, 64 x 64, lit from
  the upper left): the fifteen pieces of jewellery, thirty materials, the
  nine magic stones (the cut tells the family, the mark what it adds), the
  five attribute stones, the helper stones, three elixirs, two potions and
  the two trophies: 73 drawings, each its own.
- **A found piece** ("Honed ...", "Exalted ...") shows the picture of the
  piece it is made as; the rim of its slot tells its quality, as before.
- Pictures are made when first asked for, two a frame, and kept.

`-jadeicons` makes them all (none may be empty, no two pieces of one slot
may look the same), writes two sheets of them and takes pictures of the bag
and of two merchants.

## The merchant's window

A merchant's window (`BagUi.ShopWindow`) is drawn in the look of the
inventory that stands beside it: the same frame and title band, the
catalogue's tabs, and the wares in rows: the ware's own picture in a slot
rimmed in the colour of its rarity, its name in that colour, what it gives
(or "Not for your class"), the price with a coin (red when the gold is
short) and Buy, or ×1 and ×10 for what stacks. The list scrolls with the
wheel behind a thin gold bar; a row cut off by the edge answers nothing
outside it. Under the list stand the five buy-back slots, the gold, and the
last message. The window fades in and out like the others. Buying, selling
(right-click in the bag) and buying back are what they were (`Economy`).

`-jadeicons` also checks that every part stands inside the frame, that the
list stops at its end and that the window is gone once shut.

## Constantinople, rebuilt

This client builds Constantinople from its own kit of models
(`tools/unity/city/`, made in Blender 4.2 from Python): 109 models,
244 placements, about 517,000 triangles in the whole city. The design is
the project's own, drawn from late-antique and Byzantine building: banded
walls of limestone and brick, lead-covered domes on windowed drums, timber
upper floors jettied over stone, courtyards, arcades, spolia.

* **Houses: 64, no two alike.** Eight ways of building a house (a banded
  stone-and-brick house with arcaded windows, a timber house with a jettied
  upper floor, a shop with living rooms above, a tower house, a courtyard
  house, a plastered house with a small dome and a roof terrace, a workshop
  with a hoist and a lean-to, a house built of old marble), each drawn anew
  from its own seed for its own plot: size, storeys, roof, colours, doors,
  windows, balconies, chimneys, awnings, and what stands in front of it.
  Neighbours never share a way of building.
* **Walls:** four curtain walls, three square and three eight-sided towers,
  outer walls and towers, a great gate and three different side gates.
* **Landmarks:** the great domed church with its atrium, fountain and four
  slender towers, each different; a cross-domed chapel; the vaulted market hall; the
  caravanserai round its court; the baths; a watch tower; the palace gate; a
  porphyry column; a fountain house; four arcades of shops, four market
  stalls, graves, three street lamps, cypresses and pines.

Every model is one watertight mesh (solids joined with Blender's exact
boolean solver), with texture coordinates in metres, tangents for normal
maps, and a second set of coordinates carrying ambient occlusion baked in
Cycles, with the ground under it, so buildings sit on the street and their
recesses are dark. Each passes the asset check (no open or doubled edges,
no flipped or coplanar faces, no loose parts) before it is exported; two
things are accepted knowingly: the first texture set overlaps, because it
tiles in metres, and flat faces keep more than four corners until export.

`tools/unity/city/layout.py` puts each kit model on the spot of one model of
the old city (same position, heading and footprint, so streets, townsfolk,
the teleport gate and the walk limits stay as they were) and writes
`Assets/StreamingAssets/world/city2.json`. `world.json` still lists the old
city, which the Godot client builds; `WorldBuilder` leaves those out and
places the kit (`City2.cs`). Without the kit in the build the old city
stands as before.

```
python3 tools/unity/city/layout.py lots          # one plot per house of the old city
blender -b --factory-startup --python tools/unity/city/kit.py -- --part 0/4    # ... 3/4, side by side
python3 tools/unity/city/layout.py place         # manifest, placements, blocked-spot check
tools/unity/sync_assets.sh
```

## Light, surfaces and the finished picture

* **Surfaces** (`Jade/Building`): albedo, normal and AO/roughness/metal maps
  of the texture sets, tiled in metres; the baked occlusion; grime where the
  occlusion is deep; a far larger copy of the texture laid over long walls
  so the repeat does not show; lit windows and lamps that glow. Lead roofs,
  foliage, bark, terracotta and trim take a texture set under a tint; glazed
  wall tiles (a lozenge, a boss, grout) and striped awning cloth are drawn
  by the shader from the same metre coordinates and fade out where they
  would be smaller than a pixel.
* **Reflections:** glass, gilding and polished marble mirror the sky,
  drawn once into a cube map at start-up.
* **Shadows:** four cascades to 150 m at the highest resolution, the first
  cascades close to the player.
* **Finishing passes** (`JadePost`, on the main camera, HDR): ambient
  occlusion from the depth buffer (half size, blurred along depth edges,
  faded out by 150 m), bloom on what is brighter than white, a tone curve
  that leaves the picture as it was up to a knee and rolls the highlights
  off instead of clipping them, a light grade (cool shade, warm light), a
  vignette, and a last pass that smooths jagged edges along their
  direction. `-nopost` on the command line switches them off.

## The land: ground, water, air, grass and what grows

The open world is drawn to look like land, not like a painted board.

* **Ground** (`Jade/Terrain`, `TerrainBuilder.cs`): every ground layer of
  `world.json` brings its colour, normal and occlusion/roughness maps (texture
  arrays, one slice per layer). The layers blend by the height in their maps,
  so gravel lies in the hollows of paving and grass grows out of sand; a second,
  far larger copy of each map breaks up the repeat. Where the ground is steep
  it turns to rock by itself, laid on from the side (no stretched texture),
  with level strata. Grass and forest ground are tinted towards the blades
  that stand on them. With texture detail on Low the ground falls back to
  plain colour maps (`Jade/TerrainLite`).
* **Water** (`Jade/Water`): the bed shows through at the bank and the colour
  deepens with the water's depth (from the depth buffer), two layers of
  ripples move across each other, the sky mirrors more the flatter the view,
  and a narrow line of foam lies where water meets land.
* **Air** (`JadePost`): haze that thickens with distance and thins with
  height, so valleys lie in it and far ridges stand pale one behind the
  other; it brightens towards the sun.
* **Grass** (`GrassField.cs`, `Jade/Grass`): real blades in tufts, built in
  8 m patches around the player from the ground's layers (grass and forest
  ground only; never under water, on paving or on cliffs). Three bands of
  detail by distance (many thin blades close by, fewer and wider ones
  further out), wind in travelling waves, the blades lean away from the
  player's feet and shrink into the ground at the rim of the field, and the
  sun shines through them. Options, Video: **Grass** (Off, Low, Medium, High).
* **Trees, bushes, rocks and plants** (`Nature.cs`, `Jade/Scan`,
  `Jade/Foliage`): photogrammetry scans from Poly Haven (CC0) take the
  places of the drawn models that `world.json` scatters: broadleaf trees and
  firs, leafy and dry bushes, boulders and stones, ferns, weeds, nettles,
  flowers (gazania, ursinia, dandelion, in small groups) and fallen trunks;
  each as large as the model it replaces. Every model has three levels of
  detail under a `LODGroup` that cross-fade: the scan itself, a lighter one
  (leaf cards fewer and larger, wood reduced), and for a tree two crossed
  cards with a picture of it for the far distance. Leaves are cut to shape
  by their colour map's alpha, seen from both sides, sway with the trunk
  and flutter on top of that, and let the sun through. The same model
  draws in one call however often it stands (GPU instancing). With texture
  detail on Low the heaviest level is never used. Poplars, reeds and
  everything inside the towns are still the drawn models.

`tools/unity/nature/build.py` (Blender) makes the models from the scans:
sets each on its base, reduces rock and wood as surfaces, thins leaf cards
instead (they do not survive being reduced), bakes the far pictures and
writes `tools/unity/nature/out` (`nature.json` names every model's levels
and maps). `tools/unity/nature/SOURCES.json` lists each scan with its
authors; `tools/unity/sync_assets.sh` copies the result into the project.
`-jadescene` walks twelve places and one of each kind of plant and takes
their pictures.

## Bridges

The ground has no collider: a walker stands at the height of the height
field, and may not step where that is under water. A bridge is therefore a
second floor. `world.json` lists them under `"bridges"` (written by
`tools/unity/export_world.gd` from the Godot terrain's bridges and the
city's canal bridges): a centre, a direction, half the walking width, and
the height of the deck along its length, ramps included. `G.DeckAt` finds
the deck over a point, `G.HeightAt` is the higher of ground and deck, and
`G.CanStep` lets a walker on to it only from near its own height (not up
from the stream bed under it). Eleven bridges: four stone bridges over the
streams, the timber bridge over the river, three footbridges and the three
bridges over the canal of Constantinople.

A step is never longer than the way still to go, so a slow frame or a fast
mount does not carry the walker past where it was sent.

`-jadebridge` walks every bridge from one bank to the other and back and
fails if a walk ends more than half a metre from where it was sent.

## Online play

`Assets/Scripts/Net/` is a client for the game server of the Godot project
(`pc/scripts/net/game_server.gd`, started with `Launcher.exe --headless
--server`), written against its wire format and tested against the real
server:

- `Enet.cs`: the ENet 1.3 protocol over UDP in managed code (connect and
  verify, acknowledgements and resends, reliable ordered packets with
  fragments, unreliable sequenced packets and fragments, pings, time-outs).
  Godot's `ENetMultiplayerPeer` is what the server listens with; a peer names
  itself with the connect data, reliable packets go on ENet channel 0 and
  unreliable ones on channel 2.
- `GodotVariant.cs`: Godot's binary values (`var_to_bytes`), which the
  packets are.
- `NetAuth.cs`: the server's challenge login. The password never leaves the
  PC: an account is made with a verifier (SHA-256, 20 000 rounds, salted),
  a login answers the server's nonce with HMAC-SHA-256 of it.
- `NetClient.cs`, `Online.cs`, `LoginUi.cs`: the messages, the game side and
  the start screens (masked password field; the password is not stored,
  logged or drawn).

What works on a server, all of it decided by the server: making an account
and logging in, the character list (six an account), checking a name, creating
and deleting characters, entering the world, walking (the server checks the
speed), seeing the other players (Unity or Godot clients) walk with their
names, bodies, height and weight, clothes, armour and what they hold, chat, the server's monsters (place, facing, health, blows, death),
attacking a monster (the server strikes and sends the numbers), dying and
waking in the city, experience, level and gold, and the things monsters drop
(walking over one makes the server put it in the bag).

What is **not** connected to the server in this client, and therefore
switched off while on one (nothing is simulated locally in its place): the
bag and equipment windows, shops, potions, skills, alchemy, quests, the
caravan trade, pets and mounts, the teleporters, parties and trade. The health bar's maximum is worked out here from the level
and the equipment and can be off for a character with spent stat points.
The single-player character is put away on entering a server's world and is
back, unchanged, on leaving it. ENet traffic is not encrypted (the Godot
server's own limit).

## What is not in it yet

The server-side systems listed above for online play, bows in use (the
single-player character is the eastern swordsman), grass and flowers, the
horizon, and walking on the footbridges (the player follows the ground
under them). On a game server the Skill and Character windows are closed:
masteries, skills and stat points are not on the server yet.

## How it is put together

| Part | Where |
| --- | --- |
| World and item data baked from the Godot client | `Assets/StreamingAssets/world/` (made by `tools/unity/export_world.gd`) |
| Models, textures, animations, game data | copied from `pc/` by `tools/unity/sync_assets.sh` into `Assets/Resources/G/` (not in git) |
| Game code | `Assets/Scripts/` (namespace `Jade`; `Boot.cs` builds the scene at start-up) |
| Shaders | `Assets/Resources/Shaders/` |
| Constantinople's kit | `tools/unity/city/` (`citylib.py` solids and booleans, `parts.py`, `houses.py`, `walls.py`, `landmarks.py`, `kit.py`, `layout.py`); the models in `tools/unity/city/out/`, copied to `Assets/Resources/G/city2/` by `sync_assets.sh` |
| Game-server client | `Assets/Scripts/Net/`, `Online.cs`, `LoginUi.cs` |
| Start screens | `LoginUi.cs`, `Stage.cs`, `Deco.cs`, `StoryFilm.cs`; art in `Assets/StreamingAssets/ui/` (`tools/unity/bake_ui.py`), film in `Assets/StreamingAssets/video/` (`Film.cs`, `tools/unity/make_film.sh`) |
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
picks up loot, buys and sells, teleports, uses every skill, walks through
alchemy and the look, saves screenshots and `report.txt` there, and quits
(exit code 1 if anything logged an error). With `-jadelook` as well it walks
only through the look: every outfit, costume and jewellery set on both
bodies; `-jadequest` and `-jadepets` walk only through the quests and the
companions; `-jadebridge` only across the eleven bridges; `-jadeoptions`
only through the game menu, Options and Help; `-jadecity` walks only through the rebuilt Constantinople (the
gate, streets, church, market, caravanserai, from the ground and from
above) and looks once at Dunhuang. With `-jadenet <host>:<port>` it walks only through online play
on a running game server: it goes through the connect screen (the film, a
refused account, a new account with a random name and password made in the
process and never shown), designs six characters with different classes,
sizes and looks (name check, refused names, a seventh refused), deletes
one, enters with another, watches a
second player walk and chat, walks out to the nearest of the server's
monsters, lets the server fight it, and leaves again. `-jadeall` together
with `-jadenet` runs every walk and the online one after them. A test walk
does not read or write the saved character.

**From a terminal with the Unity CLI:** `tools/unity/sync_assets.sh`, then
`unity build unity --target StandaloneWindows64 --execute-method JadeBuild.Windows --output <folder>/JadeCaravan.exe`
(or `StandaloneLinux64` and `JadeBuild.Linux`).

**On a PC with Unity 6000.3:** run `tools/unity/sync_assets.sh`, open `unity/`
in the Editor, then menu **Jade → Build Windows x64**.

To bake the world again after changing the Godot world, and the bodies'
shape after changing the body models:

```
cd pc && godot --path . -s ../tools/unity/export_world.gd
python3 tools/unity/bake_body.py
```
