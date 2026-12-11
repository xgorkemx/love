# Jade Caravan Online — Unity client (work in progress)

A Unity 6.3 LTS (6000.3) port of the Godot client in `pc/`. The Godot project
stays the reference; this project reads the same assets and a baked copy of the
same world.

**State: milestone 8, built and run.** Unity 6000.3.30f1 builds the Windows
and Linux players with no errors. The Linux player was run here (software
renderer) with the built-in self test: the world loads, people and monsters
are animated, walking, a fight, loot, the bag, wearing, potions, two
merchants, the saved file, falling and waking, the teleport, all
eighteen skills, alchemy, the dressing of the character, the look window,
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
   instead. "New account" adds a repeat field; "Single player" goes straight
   into the world with the character saved on this PC.
2. **Character selection**, after the server has accepted the ID and
   password. Up to six characters of the account stand in a row in the
   city, dressed and armed as the server has them; a click chooses one (it
   steps forward), a double click or **Start** enters the world. **Create**
   opens the design screen, **Delete** asks first, **Exit** goes back to the
   connect screen.
3. **Character design.** Name with a **Check** button (the server answers
   whether the name is free and allowed), gender, class (Blade Warden, Iron
   Knight or Wind Archer, each holding its starting weapon), hair and its colour,
   skin, height, weight, clothes. The figure can be turned by dragging and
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
  equipment, skills, the look and the costumes owned. Delete the file to
  start anew.

- Skills, designed anew for this client (they are not the Godot client's
  skills): see below.
- The character, the clothes and the jewellery, designed anew for this
  client: see "The character" below.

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
- the nine armour sets of the shops in their own materials (Blackened Iron,
  Bronze Scale, Dawn Plate; Rawhide, Oxblood Hide, Stormhide; Hemp Robe,
  Cloudsilk, Sunweave). Armour takes the outfit's place where it is worn;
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

**The look window** (`LookUi.cs`, key C): the body, the outfit and the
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

The twelve quests of the Godot client (`tools/unity/bake_quests.py` bakes
them into `StreamingAssets/world/quests.json`), with its rules in
`Quests.cs`: kill, collect and talk objectives, level and chain requirements,
rewards of experience, gold and items (refused while the bag has no room),
abandoning, and the saved state. People with a quest to give show "!", those
to return to show "?". Clicking a person (or E beside them) opens the quest
window (`QuestUi.cs`); the tracker stands under the map and L opens the log.
One objective of the Godot data (the bandit archer) is left out: that monster
is not in the Unity world.

## Pets and mounts

`tools/unity/bake_pets.py` bakes the Godot client's animals (item mall, pet
models, growth rules, mount seats) into `pets.json`: five collectors, five
fighters and ten mounts. They are bought with gold in the Companions window
(P) and kept as a set; one of each kind is out at a time.

- Collectors fetch what lies within their range into the bag (the kitten
  goes for equipment first, the piglet for the most valuable thing).
- Fighters bite the monster being fought. They earn a share of the owner's
  experience, never pass the owner's level, grow in size, bite harder and
  faster with level, and each has its own gift (bleed, slow, stun, critical
  bites, harder bites on weak prey).
- Mounts add 50–75 % to the speed. The rider sits on a seat point carried by
  the mount's spine bone, in the riding pose, with legs spread to the
  mount's girth; attacking, casting or falling dismounts.

Not ported: the pet storage window of the Godot client (collectors bring
things straight to the bag), and four older pets without a walking rig.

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
bag and equipment windows, shops, potions, skills, alchemy, quests, pets and
mounts, the teleporters, parties and trade. The health bar's maximum is worked out here from the level
and the equipment and can be off for a character with spent stat points.
The single-player character is put away on entering a server's world and is
back, unchanged, on leaving it. ENet traffic is not encrypted (the Godot
server's own limit).

## What is not in it yet

The server-side systems listed above for online play, bows in use (the
single-player character is the eastern swordsman), grass and flowers, the
horizon, and walking on the footbridges (the player follows the ground
under them). Elemental resistance and the magical attack and defence stones
are stored and shown but have no effect in a fight.

## How it is put together

| Part | Where |
| --- | --- |
| World and item data baked from the Godot client | `Assets/StreamingAssets/world/` (made by `tools/unity/export_world.gd`) |
| Models, textures, animations, game data | copied from `pc/` by `tools/unity/sync_assets.sh` into `Assets/Resources/G/` (not in git) |
| Game code | `Assets/Scripts/` (namespace `Jade`; `Boot.cs` builds the scene at start-up) |
| Shaders | `Assets/Resources/Shaders/` |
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
companions. With `-jadenet <host>:<port>` it walks only through online play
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
