# MMORPG development roadmap — PC client

How the five areas (characters, world, skills and VFX, UI, QA) are taken
forward from the current project. Every step extends what exists; nothing that
works is rewritten. A step is "done" only after it was run, screenshotted and
tested (see *Definition of done*).

Art direction: a modernised Silk Road atmosphere, **original** to this project
(inspired by the genre, not copying any existing game's names, art or
layouts). Third-party assets are free and licence-checked (CC0 / CC-BY / OFL)
and recorded in `CREDITS.md`, as today.

## 1. What exists (inventory, 2026-12-07)

| Area | Exists and works | Missing or weak |
| --- | --- | --- |
| Characters | Quaternius CC0 bodies, Universal Animation Library (retargeted), six looks per gender, hair / hair colour / skin, Blender-built garments and shop armour that show when equipped (`armor_visual.gd`), weapons with +0..+10 glow, bow draw | Face and body sliders, profession-specific silhouettes beyond the looks, higher-detail heads |
| World | 1280 m streamed terrain with PBR splat (Poly Haven), Dunhuang Gate city (walls, gate towers, hall, pagodas, market, shops, inn, caravanserai), river and bridges, vegetation with MultiMesh and visibility ranges, day/night, 25 spawn zones Lv 1–25, bosses | Second city (Merv), villages, farms, ruins, canyons, waterfalls, dungeons and boss arenas, weather, occlusion culling |
| Skills / VFX | 60 skills in 6 masteries with real combat effects, server-side; `SkillFx` (projectiles, bursts, meteor, chains, auras, buffs, bow ribbons and lights, pooled sparks) | Holy and dark element looks, healing / teleport / ground-eruption effects, GPU particle presets, **one preview scene per skill** (1.4, in progress) |
| UI | Shared theme (`UI`), HUD, inventory with equipment, character, skill window and tree, hotbar, quest log and dialog, party, trade, NPC shops, Item Mall, alchemy, pet window and bar, settings, world map, minimap, target frame, chat | Storage window, guild window (no guild system), one drawn frame for every window, resizing, closing animations, translation of item / skill / quest texts. (Done in 1.3: shared window handling, English / Türkçe interface, 13 px minimum) |
| Server | ENet game server: accounts, characters, monsters and combat, party, trade, alchemy, all checked server-side | Guilds, storage, instances (dungeons), weather sync |
| QA | Test scripts for skills, characters, inventory, quests, net, alchemy, bow VFX, launcher, client | A performance budget check |

## 2. Phases

Each phase is a set of small steps; each step is committed when its tests pass.

### Phase 1 — Foundations (shared by every department)

1. **QA runner** `tools/pc/run_tests.sh`: runs every test, fails on a non-zero
   exit or any `SCRIPT ERROR`, restores the test account, prints one table.
2. **Monster AI robustness** (`monster.gd`): perception at 8 Hz instead of
   every frame, 0.3 s reaction delay, line of sight against walls, a stuck
   guard (no progress in 2 s → new wander point / walk home / reset at home).
3. **UI foundation:**
   - `GameWindow`: one frame for all windows (title bar drag, optional
     resize grip, close button, open/close tween, remembered position), so
     every window looks and behaves the same.
   - UI scale setting (90–150 %, `Window.content_scale_factor`); minimum text
     size raised to 13 px at the 1600×900 base.
   - Localization scaffold: `tr()` keys, `assets/i18n/ui.csv` (English, Türkçe),
     language choice in settings; new and touched windows use it first.
4. **VFX library** `scripts/vfx/`: reusable effect presets per element (fire,
   ice, lightning, dark, holy, physical, bow), built on `GPUParticles3D` and
   shader materials, pooled, with the existing light budget and distance LOD.
   **Skill preview scenes:** `scenes/skill_preview/<skill_id>.tscn` (generated,
   one per skill) that cast the real skill on a training dummy;
   `tools/pc/skill_previews.gd` renders a contact sheet of all of them.

### Phase 2 — UI windows connected to real systems

- Move every existing window onto `GameWindow` (one at a time, test after each).
- **Storage** (warehouse NPC in the city): server-side storage per account,
  deposit / withdraw / gold, window with the same slots as the inventory.
- **Guild:** server system first (create, invite, ranks, leave, kick, guild
  chat, notice, saved in the account DB), then the window.
- Equipment window split from the inventory (paper doll with slot icons,
  stats preview), monster information / target window (level, type, element,
  resistances, drops seen).
- Rarity colours and frames standardised in `UI` and used by every slot.

### Phase 3 — Skills and VFX

- Move the 60 skills onto the library presets, keeping their mechanics,
  damage, cooldowns and MP exactly (tests compare before and after).
- New looks: holy (healing, shields, buff light), dark (the Darkness attribute
  stone, shadow hits), ground eruptions, teleport (return to town), better
  meteors, ice explosions and chain lightning.

### Phase 4 — World

- Villages with farms and barns, ruins, a canyon with a waterfall, from the
  existing CC0 kits plus Blender-made pieces; no copy-paste rows of the same
  house (variation by size, colour, damage, props).
- Weather (rain, sandstorm, fog) decided by the server and synced.
- First dungeon with a boss arena (an instance on the server).
- Second city, Caravanserai of Merv.
- Performance: occlusion culling for city walls, MultiMesh for props, LOD on
  every new mesh, a frame-time budget test.

### Phase 5 — Characters

- Face and body sliders (face shape, height, build), saved on the character.
- Stronger profession silhouettes (warrior, mage, archer, rogue shapes).
- Monster and NPC animation polish (hit reactions, idle variety).

## 3. Status

| Step | State |
| --- | --- |
| 1.1 QA runner | Done: `tools/pc/run_tests.sh`; tests exit non-zero on failure |
| 1.2 Monster AI | Done: 8 Hz perception, line of sight, 0.3 s reaction, stuck guard (`ai_test`, 8 checks). Monsters keeping apart from each other is still open |
| 1.3 UI foundation | Done: interface size 90–150 %; `GameWindow` handling on every window (title drag, remembered place, kept on screen, raise on click, fade in); English / Türkçe through `assets/i18n/ui.csv` with the language choice in Settings; 13 px text minimum (`window_test`, 16 checks). Limits: each window still draws its own frame, no resizing, no closing animation; item, skill, quest and monster texts are not translated yet |
| 1.4 VFX library and skill previews | In progress, not in the game yet: `scripts/vfx/` (the `Vfx` particle library, its shader, the preview stage and training dummy), `tools/pc/skill_previews.gd` and `tools/pc/tests/vfx_test.gd` are written and parse, but `SkillFx` does not call the library yet, the preview scenes are not generated and none of it has been run |
| Phases 2–5 | Not started |

## 4. Definition of done (QA)

A step is done when:

1. The compile check is clean and all tests pass (`run_tests.sh`).
2. The feature was run in the real world scene, with screenshots looked at.
3. Interactions were tested (scripted, and for UI at 1280×720, 1600×900 and
   2560×1080).
4. FPS did not drop compared with the step before (same scene, same settings).
5. Online behaviour (if any) is decided by the server and covered by `net_test`.
6. README / CREDITS updated; test account restored; committed and pushed.
