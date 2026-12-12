# Bronze Ding + Stone Plinth: Unity 6 import (Built-in RP, Linear colour space)

Copy this folder (FBX files + `textures/`) somewhere under `Assets/`, e.g. `Assets/Art/Props/BronzeDing/`.

## Models (`SM_BronzeDing.fbx`, `SM_DingPlinth.fbx`)
Model tab:
- **Scale Factor 1**, **Convert Units ON** (the file is in metres; the asset imports at real size: plinth 1.6 m x 1.6 m x 0.5 m).
- Bake Axis Conversion: off (axes are already Unity-oriented: exported Forward -Z, Up Y, "FBX All" scale, transforms applied).
- Read/Write: off. Optimize Mesh: on.
- **Generate Lightmap UVs**: optional. Turn it on only if the prop is marked *Contribute GI* / baked lighting. The mesh has a single UV set (UV0) whose islands do not overlap, but Unity's generated UV2 gives better lightmap padding.
- **Normals: Import** (hard edges are authored and split in the mesh). Blend Shape Normals: none.
- **Tangents: Calculate Mikktspace** (the normal maps were baked against MikkTSpace tangents on the same triangulation).
- Materials tab: Material Creation Mode **None** (or Import via *Use External Materials (Legacy)*), then assign the materials below by hand.

LOD groups: each FBX contains `<name>_LOD0`, `_LOD1`, `_LOD2` children, so Unity creates an **LOD Group** automatically on the prefab. Suggested transitions (screen height): LOD0 > 45 %, LOD1 > 18 %, LOD2 > 4 %, culled below.

Pivots: the plinth pivot is the centre of its bottom face. The cauldron pivot is the centre of its feet plane. Place the cauldron at local **(0, 0.5, 0)** under the plinth (on the plinth top), or simply drop both prefabs at the same position and raise the cauldron by 0.5 m.

## Textures (`textures/`)
| File | Texture Type | sRGB (Color Texture) | Notes |
|---|---|---|---|
| `T_*_Albedo.png` | Default | **ON** | Albedo, alpha unused |
| `T_*_Normal.png` | **Normal map** | (off automatically) | OpenGL / Y+ (Unity convention): no green flip |
| `T_*_MetallicSmoothness.png` | Default | **OFF** | R = metallic, A = smoothness (1 - roughness). *Alpha Source: Input Texture Alpha*, *Alpha Is Transparency* OFF |
| `T_*_Occlusion.png` | Default | **OFF** | Grey-scale AO (Standard reads the G channel) |

All maps are 2048 x 2048; Max Size 2048 (1024 is fine on low settings). Compression: Normal Quality; use High Quality (BC7) for the normal maps if banding is visible.

## Materials (Standard shader, Metallic workflow)
Create two materials with **Shader: Standard** (Rendering Mode Opaque):

- `M_Bronze` -> `T_BronzeDing_*`; `M_Stone` -> `T_DingPlinth_*`
- Albedo: `_Albedo` (colour white)
- Metallic: `_MetallicSmoothness`, **Source: Metallic Alpha**, Smoothness slider 1.0
- Normal Map: `_Normal`, scale 1
- Occlusion: `_Occlusion`, strength 1
- Height / Emission / Detail: none

The bronze material keeps metal = 1 only on bare bronze; verdigris, soot and dust are dielectric (metal 0). The stone is metal 0 everywhere. For correct metal shading place a Reflection Probe near the prop (or rely on the skybox).

## Collision
No collision mesh is shipped. Suggested: a Box Collider for the plinth (1.6 x 0.5 x 1.6, centre y 0.25) and a Capsule/Mesh Collider (convex, from LOD2) for the cauldron.
