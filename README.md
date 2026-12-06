# Jade Caravan Online — Client Prototype

An original Silk-Road fantasy MMORPG client, built with Three.js. It covers the flow from game
launch to character selection, a walkable open world (Phase 1), monster combat with
levelling and loot (Phase 2), and inventory, equipment, skill trees, NPCs, shops and quests (Phase 3).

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
| 4 | More towns, world map travel, dungeons, bosses, weather, day/night | Not started |
| 5 | Authoritative Node/TypeScript WebSocket server, database, chat, parties, guilds, trading, persistence | Not started |
| 6 | Professions, events, effects, optimisation, polish | Not started |

Today everything runs in the browser. Chat is local echo only, and the HUD labels it "Offline".
Character position is saved in `localStorage` until the Phase 5 server replaces it.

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
| World (Phase 1) | 640 × 640 m zone. A heightfield terrain (dunes to the west, meadows to the east, a snow-capped mountain ring, an oasis basin) is shared by rendering, collision, click-picking and the map. Walled caravan town "Dunhuang Gate" has four gates with towers, a temple and pagoda, a paved avenue, a bazaar with 10 stalls, lanterns, 20 houses, a well and a caravanserai with camels. Beyond the walls: the Crescent Oasis with palms, roads, pines, rocks, wind-swayed grass and a ruined beacon. Sun shadows follow the player, plus fog, bloom and ambient motes. |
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
  logic/
    combat.js           pure rules (no DOM/THREE): monster tables, damage/hit/crit,
                        EXP curve, loot rolls, death penalty — to be shared with the Phase 5 server
    items.js            item and gear tables, inventory/stack/equip rules, equipment bonuses
    skills.js           class skill trees, ranks, learn rules
    quests.js           quest definitions and state machine (accept, progress, turn-in)
styles/  main.css · login.css · character-selection.css · hud.css
public/assets/  manifest.json + models/ textures/ audio/ fonts/ images/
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
- Monsters are drawn within 95 m (the fog hides anything further) and run AI within 130 m.
- The world is ~490 draw calls and ~230k triangles at High. Vegetation, rocks and grass are instanced.
  The Low quality preset turns off shadows and bloom and reduces grass and particles.
- The name, factions, places, characters and artwork are original and only inspired by the genre.
- Equipment changes stats but not yet the 3D model's look; visible gear swaps come later.
