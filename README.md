# Jade Caravan Online — Client Prototype

An original Silk-Road fantasy MMORPG client, built with Three.js. It covers the flow from game
launch to character selection, a walkable open world (Phase 1), monster combat with
levelling and loot (Phase 2), inventory, equipment, skill trees, NPCs, shops and quests (Phase 3), and a
2.8 × 1.6 km Silk Road with two cities, portals, 15 hunting zones and 2 hidden glades up to the level-60 cap, gathering, weather and day/night (Phase 4).

```
GAME START → PUBLISHER SPLASH → LOADING → MAIN MENU / LOGIN → SERVER SELECTION
           → CHARACTER SELECTION ⇄ CHARACTER CREATION → OPEN WORLD (Phase 1) → COMBAT / EXP / LOOT (Phase 2) → ITEMS / SKILLS / NPCs / QUESTS (Phase 3)
```

### Roadmap

| Phase | Scope | Status |
|---|---|---|
| 1 | Character → world, movement, camera, terrain collision, basic HUD | **Done** |
| 2 | Monsters, targeting, combat, HP/MP, XP/levelling, loot | **Done** (local; becomes server-authoritative in Phase 5) |
| 3 | Inventory, equipment, skills, NPCs, shops, quests | **Done** (local; becomes server-authoritative in Phase 5) |
| 4 | Two cities + portals, Lv 1–60 world, spawn director (3 s respawn), world map from spawn data, storage, gathering, wildlife, weather, day/night | **Done** (local; see *Phase 4* below for what is deferred) |
| 5 | Authoritative Node/TypeScript WebSocket server, database, chat, parties, guilds, trading, persistence | Not started |
| 6 | Professions, events, effects, optimisation, polish | Not started |

Today everything runs in the browser. Chat is local echo only, and the HUD labels it "Offline".
Character position is saved in `localStorage` until the Phase 5 server replaces it.

## Phase 4 — The Silk Road

| Area | What is implemented |
|---|---|
| World | One 2 840 × 1 560 m map (x −800…2040, z −780…780), chunked heightfield with two LOD levels and stitched borders. Biomes: meadow, desert, red canyon, pine forest, burned forest, mountain, river valley, swamp, snow, volcanic, citadel. Rivers (Jade, Aurel, Meadow Brook, Pine Falls) and lakes with animated water; 14 named roads; bridges. |
| Cities | **Dunhuang Gate** (eastern start city, expanded: inn, storage, gear, herbalist, scout, portal) and **Aurelion** (western stone city, 1 450 m east: captain, storage, gear Lv 4–6, potions, archivist, portal). Gate guards and walking townsfolk are pooled models. Villages and camps along the road (Willowford, Halfway Inn …). |
| Portals | Each city has a portal keeper. The portal window lists every destination with a live-rendered preview image; the player **chooses** the city. Travel is checked by `validateTeleport` (in range of a portal, destination unlocked, not in combat) before the fade-and-place. |
| Levels | `LEVEL_CAP = 60` (`src/logic/config.js`). Start-city zones are Lv 1–20 (Jade Meadows, Dune Fringe, Bandit Ravine, Whispering Pines, Singing Dunes, Ashen Wood, Qilian Pass); Lv 21–60 are beyond the Jade River and around Aurelion, ending at **Sunfall Citadel** (min. level 50, players below are turned back at the edge). Level-up rewards every 5 levels. |
| Spawns | `src/logic/spawns.js` builds 379 spawn slots from the zone table and the bestiary (34 monster types, elites and named uniques). `SpawnDirector`: one record per slot, `kill()` schedules `respawnAt = diedAt + 3 s` (`RESPAWN_SECONDS`), refuses a second kill of the same slot, and `due(now)` returns the slots to revive — so a slot can never hold two monsters. Models are pooled by distance; the logic records always exist. `/respawn` prints live slot stats. |
| Monsters | New rigs: spider, golem, humanoid (bandits, cultists, bone soldiers …) plus recoloured wolf/jackal/scorpion/boar palettes. Ranged enemies shoot arrows. Monsters do not chase into cities or water. |
| World map (`M`) | Rendered from the real terrain colours, roads, water and buildings. Zone circles and `[LV a–b]` labels come from the spawn table, coloured by difficulty for your level. Click a zone for name, description, route, monsters, elites and distance. Hidden zones show only after you discover them. Drag to pan, wheel to zoom. |
| Living world | Deer and rabbits that graze and flee, birds, fish, butterflies by day and fireflies at night. Weather by climate (clear, overcast, rain, thunderstorm, fog, wind; sandstorms in the desert, snowfall and blizzards in the peaks, ashfall in the volcanic basin), changing every 6 minutes, and a 40-minute day/night cycle; HUD clock and weather readout, `/time`. Ambient sound beds (wind, rain, river, city, birds, crickets, owls, bells). |
| Interactables | Herb, ore and fishing nodes (channelled gathering with a progress bar; nodes regrow), treasure chests and lore steles (once per character), campfires (rest bonus ×3 regeneration). Zone and city discovery give EXP. `F` uses the nearest NPC → portal → interactable → attack. |
| Storage | 60-slot storage with the storage NPC of each city; deposit from the bag while it is open, withdraw by clicking. Saved with the character. |
| Quests | Seven new quests from Lv 7 to Lv 46, including the road quest from Dunhuang Gate to Aurelion. |
| Performance | Distance-based model pooling for monsters (build < 150 m, drop > 185 m), NPC extras and wildlife; batched/instanced vegetation and props; LOD terrain; a sanitize pass stops a single NaN pixel from being spread by bloom. |

**Not done in Phase 4 — deferred, not faked:**

- **Server authority.** Spawn, respawn, combat and teleport logic are pure modules in `src/logic/` so the Phase 5 server can run them unchanged, but today they still run in the browser. There is no multiplayer yet, so nothing is described as synchronised.
- Economy and trading, PvP, guilds and fortress wars, world-boss sync, dungeons and raids, mounts, pets and housing: these all need the Phase 5 server.
- Character animations from Mixamo (needs a login; deferred). City architecture and props now come from real 3D model libraries and Blender — see *Environment models* below.

## Graphics — Poly Haven PBR

The open world uses CC0 materials and a sky HDRI from [Poly Haven](https://polyhaven.com), stored as compact WebP files (the HDRI as a log-encoded PNG)
in `public/assets/environment/materials/polyhaven/` (~13 MB). Each source asset is listed in `credits.json`. They are fetched and converted by:

```bash
python3 tools/assets/fetch_polyhaven_materials.py   # needs Python 3 + Pillow; add --force to fetch everything again
```

| Area | What it does |
|---|---|
| Terrain | 8-layer PBR splat shader (grass, steppe, sand, rock, snow, mud, forest floor, red soil) built from two texture arrays (albedo; normal + roughness + AO). Layer weights per vertex come from the zone styles, water banks, slope and snow line. Cliffs are triplanar, a rotated second sample breaks up tiling, the zone tint from the vertex colours is kept, and textures fade into the zone colour in the distance. |
| Buildings & props | World-space triplanar PBR (albedo, normal, AO/roughness) on the shared materials: rammed-earth walls, adobe, plaster, sandstone blocks, castle stone, cobbles, paving, planks, roof tiles and slate. Each texture is scaled by its real-world size from Poly Haven. |
| Vegetation & rocks | Smooth, noise-shaped canopies, trunks and boulders replace the faceted low-poly shapes. Trunks get the bark texture; canopies take leaf light-and-shade and normal detail. |
| Lighting | The sky HDRI (sun clamped) lights the scene through PMREM image-based lighting, scaled by the day/night cycle and weather. The flat hemisphere fill is reduced, and daytime haze is more neutral. Sun shadows use soft PCF (Vogel disk) with a per-quality radius. |
| Fallback | Medium/Low quality use 512 px terrain layers. If the files cannot be loaded (or with `?nopbr`), the world uses the previous procedural materials. |

Trees and the open-world rocks are still procedural meshes with Poly Haven surfaces; the cities now use real
models (next section).

## Environment models — castles, buildings, props

```
public/assets/environment/
  castles/     keep, curtain walls, round towers, gatehouse, bridges, kit castle pieces   (GLB)
  buildings/   cathedral, palace, pagoda, 9 house / hall designs, KayKit buildings          (GLB)
  props/       fountain, statues, obelisk, arch, lamps, stalls, carts, barrels, crates…    (GLB)
  materials/   Poly Haven PBR texture sets + sky HDRI
  manifest.json   per model: file, size (m), triangles LOD0/LOD1, colliders, source, author, licence
  CREDITS.md      every model and texture with its source and licence; licenses/ holds the packs' licence files
```

**Sources.** Only free licences that allow commercial use; all third-party assets are CC0 and recorded one by one in
`tools/assets/sources.json` and `public/assets/environment/CREDITS.md`:

| Library | Used for | Licence |
|---|---|---|
| Poly Haven | PBR materials, sky HDRI, 19 scanned props (statues, bust, lion head, wine barrel, crates, vases, lantern, bench, rocks, stump…) | CC0 |
| Kenney — Castle Kit, Fantasy Town Kit | market stalls, cart, banners, lantern, siege engines, castle kit pieces | CC0 |
| KayKit — Medieval Hexagon Pack (free edition only) | houses, tavern, blacksmith, barracks, windmill, well, tents, props | CC0 |
| Blender (this project) | grand keep, curtain wall, round tower, gatehouse, stone and garden bridges, cathedral, eastern palace, pagoda, timber / stone / town / adobe / eastern / tower houses, merchant hall, guild hall with clock tower, market hall, grand fountain, triumphal arch, obelisk, street lamp | project-original |

Sketchfab and Blend Swap need a signed-in account and Quaternius is served through Google Drive / poly.pizza, which the
pipeline cannot reach, so no model was taken from them. ambientCG and cgbookcase textures were not needed. Paid KayKit
editions are not used.

**Pipeline** (Blender 4.2, Python 3):

```bash
python3 tools/assets/fetch_models.py                                         # download packs -> tools/.cache/raw
blender -b --factory-startup --python tools/blender/process_models.py       # kits + Poly Haven -> GLB
blender -b --factory-startup --python tools/blender/architecture.py         # project architecture -> GLB
python3 tools/assets/write_credits.py                                        # CREDITS.md + licences
```

- Every GLB is in metres, origin at the centre of the footprint on the ground, and holds `<id>_lod0` and a lighter `<id>_lod1`.
- Kit models use a palette texture; each face is sorted by palette colour and slope into a surface class (stone, plaster,
  wood, roof, paint, metal, cloth, water) with the colour baked into vertex colours. Poly Haven scans are decimated to a
  triangle budget (800–7000) with their own PBR maps downsized to 512/1024 px WebP.
- The project's architecture is built from real geometry in `architecture.py`: arched passages cut through walls,
  corbelled parapets and merlons, buttresses, flying buttresses, rose window, spires, flared double eaves. Faces carry a
  surface class and a tint; colliders are exported with each model (passages stay walkable).

**In the game** (`src/world/modelLib.js`): surface classes become shared world-space triplanar Poly Haven materials
(castle stone, sandstone, plaster, adobe, planks, roof tiles, slate…) tinted by the vertex colours. Each (model, part,
LOD) is one `InstancedMesh`; every half second instances are re-sorted by distance into LOD0 or LOD1 and dropped
beyond the far range, so ~860 placed models in Aurelion cost ~220 draw calls. Big buildings sit on the lowest corner of
their footprint, and their colliders are registered in the collision grid and the minimap. `?nomodels` turns the
library off and the cities fall back to the previous procedural buildings.

| City | Library models placed |
|---|---|
| Aurelion | curtain walls + round towers on all four sides, four gatehouses, Royal Keep with barracks, tents and siege engines, Cathedral of Dawn with lion statues, triumphal arch, grand fountain, Poly Haven statues on plinths, obelisks, street lamps, market hall with Kenney stalls, cart, barrels and crates, KayKit blacksmith, guild hall with busts, merchant hall, tavern + well, windmill; residential blocks mix nine different house designs |
| Dunhuang Gate | governor's palace (Hall of Martial Arts), seven-tier pagoda, marble garden bridge on the walkable deck, garden rocks, grand fountain, inn, adobe houses, wares at the merchant stalls, barrels / crates in the storage quarter, lanterns |

## Run

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # production build in dist/
npm run preview    # serve the build
```

Test account: **demo / caravan123** (also `merchant / silkroute`).

## Features

| Area | What is implemented |
|---|---|
| Launch | Publisher splash (animated lotus), painted Silk Road artwork with a moving caravan, ember particles, rotating tips, progress bar driven by real loading work (scene generation, shader pre-compilation, model warm-up), "press any key". |
| Main menu | 3D temple courtyard at golden hour: curved-eave halls, gateway, pagodas, stone lanterns, waving banners, blossom trees, layered mountains, fog, petals, embers, incense smoke, slow cinematic camera tour with mouse parallax. Login, remember-me, gateway status, version, settings and exit. |
| Login | Empty-field validation, simulated gateway round-trip, SHA-256 credential check against mock accounts, lockout after 5 failures. The password is never stored, logged or shown, and it is cleared after each attempt. |
| Servers | Dunhuang, Samarkand, Constantinople, Kashgar and Merv, each Online / Busy / Full / Offline, with live population and ping, a queue simulation for busy servers, and keyboard navigation. |
| Character select | Night-time ancestral hall: lacquered pillars, moon gate with starry vista, braziers with shader fire, rune-ringed dais, volumetric light beam, dust motes. Character list (4 slots), info panel with equipment, drag-to-rotate with inertia, wheel zoom, idle/walk preview, and a "materialize" swap effect (clipping-plane reveal). |
| Models | Three procedurally built, rigged characters (Blade Warden, Iron Knight, Wind Archer), male and female, with 4 hairstyles, 8 hair colours and 4 faces. Unique armour and weapons, plus procedural idle and walk animation with secondary motion (cape, skirt panels, hair, tassel). |
| Creation | Name validation (3–16 characters, allowed characters, no duplicates or reserved names), race/class, gender, hair, colour and face, randomize, face/body camera, live preview. |
| Audio | Web Audio manager with master/music/SFX buses, crossfaded procedural music (menu and hall themes, never overlapping), and synthesized UI, login, server, switch, materialize and gong sounds. |
| World (Phase 1) | Originally a 640 × 640 m zone (now part of the Phase 4 map). A heightfield terrain (dunes to the west, meadows to the east, a snow-capped mountain ring, an oasis basin) is shared by rendering, collision, click-picking and the map. Walled caravan town "Dunhuang Gate" has four gates with towers, a temple and pagoda, a paved avenue, a bazaar with 10 stalls, lanterns, 20 houses, a well and a caravanserai with camels. Beyond the walls: the Crescent Oasis with palms, roads, pines, rocks, wind-swayed grass and a ruined beacon. Sun shadows follow the player, plus fog, bloom and ambient motes. |
| Player | The selected character spawns, or resumes where it last stood. Camera-relative WASD, click-to-move with a ground marker, run/walk (`Shift` hold, `R` toggle), jump with gravity, terrain following, slope limit, deep-water blocking, world bounds, and collision against buildings, walls, stalls, trees and props. Gait speed, lean and jump pose are driven by velocity. Footstep sounds change with the surface (sand/grass/stone). |
| Camera | Third-person orbit: right-drag or `Q`/`E` to rotate, wheel to zoom (2.5–26 m), `PgUp`/`PgDn` to pitch, smooth follow, stays above terrain and pulls in front of buildings. |
| HUD | Player frame with portrait crest, level and HP/MP from derived stats; EXP bar; 10 hotbar slots (skills 1–4, potions 9/0, with cooldown sweeps); minimap built from the real terrain with view cone, zoom, coordinates, region name and clock; zone banners; chat with tabs, `/help` `/loc` `/stuck` `/clear`; menu bar; character window (`C`); world map (`M`); controls help (`H`); system menu (`Esc`: settings, back to character select, log out, exit); FPS, draw-call and triangle readout. |
| Monsters (Phase 2) | 40 procedurally rigged monsters with gait, attack, hit and death motion: Steppe Boars (Lv 1–4, passive) in the Jade Meadows, Sand Jackals (Lv 3–6, aggressive) and Giant Scorpions (Lv 7–11, aggressive) in the Singing Dunes, and the elite **Old Tusk** (Lv 12). AI: idle, wander, aggro radius, chase, attack, leash and reset, stun, separation, corpse fade, respawn timers. |
| Combat (Phase 2) | Click a monster (or `Tab`/`F`) to target it. The character walks into range, faces the target and auto-attacks with a sword swing; Wind Archers shoot homing arrows. Class skills on `1`–`4` cost MP and have cooldowns (see Skills). Hit, miss, parry and crits are rolled from stats and the level gap. Monsters hit back and the screen flashes red. Shown in the HUD: floating damage, heal and EXP numbers; target frame (level, HP, elite/aggressive tag); health plates over monsters you are fighting; target ring; hit sparks; skill shockwave. |
| Progression (Phase 2) | EXP per kill scales with the level gap, so grey monsters give almost nothing. Level-ups recompute stats, fully heal and show a light pillar and banner. Out-of-combat HP/MP regeneration; HP/MP potions on `9`/`0` with a shared cooldown. Death plays a fall animation, costs 3 % of the level's EXP and offers resurrection at the town gate. |
| Loot (Phase 2) | Kills drop a glowing bag with gold and items from each monster's drop table (pelts, stingers, chitin, hides, tusks, potions, rare Jade Shards, Old Tusk's Ivory). Pick it up by clicking the bag or pressing `G`. Loot goes into the inventory; whatever does not fit stays in the bag on the ground. |
| Inventory (Phase 3) | 30-slot bag (`I`) with stacking (50 per stack), rarity-coloured borders and tooltips with stats, level and class requirements. Click an item to equip or use it, or to sell it while a shop is open. Five equipment slots (weapon, shield, chest, feet, ring); the equipment doll unequips on click. Four generated gear tiers (Lv 1/8/20/35) per class, plus shields, boots and rings; equipment adds attack, defence, HP, MP, crit and speed, and the character window shows the totals. Wardens and Knights can use shields; Archers cannot. |
| Skills (Phase 3) | Skill window (`K`) with a 4-skill tree per class, unlocked at Lv 1/3/6/10, ranks 1–5 (each rank needs 2 more levels), one skill point per level. Blade Warden: Rising Dragon Cut, Whirling Lotus (AoE around you), Iron Will (defence buff), Heaven Splitter. Iron Knight: Shield Bash (stun), Cleave (AoE), Bulwark (buff), Judgement. Wind Archer: Piercing Shot, Arrow Rain (AoE on the target), Hawk Eye (buff), Phoenix Arrow. Rank raises damage, buff strength and MP cost. |
| NPCs (Phase 3) | Four townsfolk in Dunhuang Gate: Rustam the Caravan Master, Mei Lan the Apothecary, Old Bao the Blacksmith and Captain Han of the gate garrison. They turn to face you and show `!` (quest available), `?` (ready to hand in) or a grey `?` (in progress). Click one, or press `F` near one, to walk up and talk; dialogues close when you walk away. They also appear on the minimap. |
| Shops (Phase 3) | Mei Lan sells potions and Old Bao sells gear tiers 1–3 for every class. Everything can be sold back for its value. Buying checks gold and free bag space. |
| Quests (Phase 3) | Five quests with talk, kill and collect objectives and prerequisites: Dust of the Road, Pests in the Meadows, Pelts for the Tanner, The Stinging Sands and The Legend of Old Tusk. They give EXP, gold, potions and (class-specific) gear. Includes a journal (`J`) with active, available and completed lists, objective progress and the option to abandon, an on-screen quest tracker, and chat messages as objectives progress. |
| Saving | Level, EXP, HP/MP, gold, inventory, equipment, skill ranks and quest state are saved with the character in `localStorage`; older saves are migrated. |
| Settings | Graphics Low/Medium/High/Ultra (shadows, bloom, particles, render scale), fullscreen/windowed, resolution, volumes and mutes, mouse sensitivity. Saved in localStorage. |

Shortcuts: `Alt+Enter` fullscreen · `↑/↓` switch character · `Enter` start/confirm · `Esc` back/close.
In the world: `WASD` move · click ground to walk there · click monster / `F` attack · `Tab` next target ·
`1`–`4` skills · `9`/`0` potions · `G` loot · `I` inventory · `K` skills · `J` quests · `F` talk to a nearby NPC · `Space` jump · `Shift`/`R` walk/run ·
right-drag/`Q`/`E` camera · wheel zoom · `Enter` chat · `C` character · `M` map · `H` help · `Esc` system menu.

## Structure

```
index.html
src/
  main.js               entry, WebGL check
  game.js               boot/loading, screen flow, character-select UI
  scene.js              renderer, post-processing, render loop, disposal
  camera.js             cinematic camera rig (eased flights, drift, parallax)
  lighting.js           quality presets, sun, flickering fire lights
  particles.js          GPU particle fields, falling petals
  textures.js           procedural canvas textures (stone, lacquer, lamellar…)
  audio.js              audio manager, procedural music + SFX
  login.js              login controller + mock auth
  servers.js            server list
  characters.js         character models, animation, character stage
  characterCreation.js  roster persistence + creation screen
  settings.js           settings model + panel
  transitions.js        screen switching, fades, dialogs, toasts, UI sounds
  environments/
    architecture.js     roofs, columns, halls, pagodas, lanterns, terrain, sky
    temple.js           login / server backdrop
    hall.js             character hall
  world/
    world.js            GameWorld: enter/leave, frame loop, input, save, chat commands
    worldEnv.js         zone builder: town, oasis, roads, wilderness, colliders, map data, regions
    terrain.js          noise, biome masks, heightfield (render + collision + picking)
    collision.js        circle / oriented-box static collision with grid broad-phase
    props.js            houses, stalls, walls, towers, palms, rocks, grass, camels, well
    player.js           player controller (movement, jump, slopes, collision, animation)
    followCamera.js     third-person orbit camera
    hud.js              HUD, windows, chat
    minimap.js          minimap + world map rendered from the terrain
    stats.js            derived stats (HP/MP/attack/defence/crit)
    monsterModels.js    rigged procedural jackal, scorpion, boar (+ elite)
    monsters.js         spawning, AI state machine, picking, respawn
    combat.js           targeting, auto-attack, skills, buffs, AoE, arrows, potions, EXP, death, loot bags, FX
    npcs.js             town NPCs: models, quest markers, name plates, picking
    panels.js           inventory, skills, quest journal, NPC dialogue and shop windows, tooltips, tracker
    cities.js           Dunhuang Gate outer districts and Aurelion
    pbr.js              Poly Haven loader, terrain splat, triplanar surfaces, HDRI
    modelLib.js         environment model library: GLB loading, PBR class materials, instancing + LOD
  logic/
    combat.js           pure rules (no DOM/THREE): monster tables, damage/hit/crit,
                        EXP curve, loot rolls, death penalty — to be shared with the Phase 5 server
    items.js            item and gear tables, inventory/stack/equip rules, equipment bonuses
    skills.js           class skill trees, ranks, learn rules
    quests.js           quest definitions and state machine (accept, progress, turn-in)
styles/  main.css · login.css · character-selection.css · hud.css
public/assets/  manifest.json + models/ textures/ audio/ fonts/ images/
public/assets/environment/  castles/ buildings/ props/ materials/ manifest.json CREDITS.md licenses/
tools/assets/   sources.json (every model's source + licence), fetch_models.py, fetch_polyhaven_materials.py, write_credits.py
tools/blender/  process_models.py (kits -> GLB), architecture.py (project architecture), inspect.py
```

## Optional assets

Everything is generated procedurally, so the client needs no binary assets. To use real audio,
put files in `public/assets/audio/` and list them in `public/assets/manifest.json`:

```json
{ "audio": { "click": "audio/click.ogg", "music:menu": "audio/menu.ogg", "music:hall": "audio/hall.ogg", "music:world": "audio/world.ogg" } }
```

If a listed file is missing or invalid, the client falls back to the procedural version.

## Notes

- The render loop runs only while a 3D screen is visible and pauses when the tab is hidden.
  Replaced character models are disposed, while shared textures are cached.
- Monster models exist within 150–185 m; logic records for all 379 slots always run.
- The world is ~300–1 400 draw calls depending on where you stand (cities are the heaviest). Vegetation, rocks and grass are instanced.
  The Low quality preset turns off shadows and bloom and reduces grass and particles.
- The name, factions, places, characters and artwork are original and only inspired by the genre.
- Equipment changes stats but not yet the 3D model's look; visible gear swaps come later.
