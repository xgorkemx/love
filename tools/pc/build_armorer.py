"""Armorer Gao Jin NPC model.

Source: Quaternius "RPG Characters - Nov 2020" (CC0), Warrior.
Redesign done here:
  * head scaled to 66 % and fists to 80 % (closer to the game's human
    proportions than the original chibi look),
  * cloth recoloured from red to bronze / dark leather (armourer's colours),
  * sword replaced by an original smithing hammer.
Run: blender -b --factory-startup --python tools/pc/build_armorer.py
Input:  tools/pc/.cache/rpg-characters/RPG Characters - Nov 2020/
Output: pc/assets/npcs/armorer.glb
"""
import bpy, os, colorsys
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "tools/pc/.cache/rpg-characters/RPG Characters - Nov 2020")
OUT = os.path.join(ROOT, "pc/assets/npcs/armorer.glb")
TEX_OUT = os.path.join(ROOT, "tools/pc/.cache/rpg-characters/armorer_texture.png")

bpy.ops.wm.open_mainfile(filepath=os.path.join(SRC, "Blends/Warrior.blend"))
arm = bpy.data.objects["CharacterArmature"]
body = bpy.data.objects["Warrior_Body"]


def shrink_group(obj, groups, pivot, k):
    idx = {obj.vertex_groups[g].index for g in groups if g in obj.vertex_groups}
    for v in obj.data.vertices:
        w = min(1.0, sum(g.weight for g in v.groups if g.group in idx))
        if w > 0:
            v.co = pivot + (v.co - pivot) * (1.0 - (1.0 - k) * w)


# --- proportions -------------------------------------------------------------
head = arm.data.bones["Head"].head_local.copy()
K_HEAD = 0.66
shrink_group(body, ["Head"], head, K_HEAD)
face = bpy.data.objects["Face"]
mw = face.matrix_world.copy()
inv = mw.inverted()
for v in face.data.vertices:
    wv = mw @ v.co
    v.co = inv @ (head + (wv - head) * K_HEAD)
for side in ["L", "R"]:
    pivot = arm.data.bones["Fist." + side].head_local.copy()
    shrink_group(body, ["Fist." + side, "Fist1." + side, "Fist2." + side, "Thumb1." + side, "Thumb2." + side], pivot, 0.8)

# --- recolour the texture: red cloth -> bronze / dark leather ---------------
img = bpy.data.images.load(os.path.join(SRC, "Textures/Warrior_Texture.png"))
px = list(img.pixels)
for i in range(0, len(px), 4):
    r, g, b = px[i], px[i + 1], px[i + 2]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s > 0.3 and (h < 0.06 or h > 0.9):           # reds
        h, s, v = 0.075, s * 0.75, v * 0.85          # bronze-brown
    elif s < 0.12 and v > 0.35:                      # steel: slightly warm
        r, g, b = r * 1.02, g * 0.99, b * 0.94
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
    px[i], px[i + 1], px[i + 2] = colorsys.hsv_to_rgb(h, s, v)
img.pixels = px
img.filepath_raw = TEX_OUT
img.file_format = "PNG"
img.save()
img.pack()
# the source uses a Diffuse BSDF, which glTF does not export: rebuild the
# material as Principled BSDF with the recoloured texture as base colour
m = bpy.data.materials["Warrior_Texture"]
nt = m.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
bsdf.inputs["Roughness"].default_value = 0.75
bsdf.inputs["Metallic"].default_value = 0.0
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# --- hammer instead of the sword ---------------------------------------------
sword = bpy.data.objects["Warrior_Sword"]
bm_mesh = bpy.data.meshes.new("SmithHammer")
verts, faces, mats = [], [], []


def box(cx, cy, cz, hx, hy, hz, mat):
    b = len(verts)
    for x in (-hx, hx):
        for y in (-hy, hy):
            for z in (-hz, hz):
                verts.append((cx + x, cy + y, cz + z))
    for f in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
        faces.append(tuple(b + i for i in f))
        mats.append(mat)


box(0, 0, 0.45, 0.06, 0.06, 0.9, 0)          # handle (local z = along the old blade)
box(0, 0, -0.42, 0.075, 0.075, 0.05, 1)      # pommel ring
box(0, 0, 1.38, 0.24, 0.1, 0.11, 1)          # head
box(0.29, 0, 1.38, 0.05, 0.08, 0.09, 1)      # striking face
box(0, 0, 1.25, 0.08, 0.08, 0.03, 1)         # collar
bm_mesh.from_pydata(verts, [], faces)
for p, m in zip(bm_mesh.polygons, mats):
    p.material_index = m
wood = bpy.data.materials.new("HammerWood")
wood.use_nodes = True
wood.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.18, 0.09, 1)
wood.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
iron = bpy.data.materials.new("HammerIron")
iron.use_nodes = True
iron.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.35, 0.37, 1)
iron.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
iron.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.4
bm_mesh.materials.append(wood)
bm_mesh.materials.append(iron)
old = sword.data
sword.data = bm_mesh
sword.name = "SmithHammer"
bpy.data.meshes.remove(old)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_animations=True,
                          export_animation_mode="ACTIONS", export_yup=True)
print("WROTE", OUT)
