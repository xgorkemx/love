# Jade Caravan Online — Unity client (work in progress)

A Unity 6.3 LTS (6000.3) port of the Godot client in `pc/`. The Godot project
stays the reference; this project reads the same assets and a baked copy of the
same world.

**State: milestone 1, built and run.** Unity 6000.3.30f1 builds the Windows
and Linux players with no errors. The Linux player was run here (software
renderer) with the built-in self test: the world loads, people and monsters
are animated, walking, a fight, falling and waking, and the teleport work. The
Windows player was built but has not been run on Windows yet.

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

## What is not in it yet

Login and server play (this build is single-player), shops, inventory,
skills, quests, alchemy, pets and mounts, grass and flowers, the horizon, and
walking on the footbridges (the player follows the ground under them).

## How it is put together

| Part | Where |
| --- | --- |
| World data baked from the Godot client | `Assets/StreamingAssets/world/` (made by `tools/unity/export_world.gd`) |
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
teleports, saves screenshots and `report.txt` there, and quits (exit code 1 if
anything logged an error).

**From a terminal with the Unity CLI:** `tools/unity/sync_assets.sh`, then
`unity build unity --target StandaloneWindows64 --execute-method JadeBuild.Windows --output <folder>/JadeCaravan.exe`
(or `StandaloneLinux64` and `JadeBuild.Linux`).

**On a PC with Unity 6000.3:** run `tools/unity/sync_assets.sh`, open `unity/`
in the Editor, then menu **Jade → Build Windows x64**.

To bake the world again after changing the Godot world:

```
cd pc && godot --path . -s ../tools/unity/export_world.gd
```
