"""Jeweller Lan Yue NPC model.

Source: Quaternius "RPG Characters - Nov 2020" (CC0), Wizard.
Redesign done here (a different look from the armourer and the weaponsmith):
  * head scaled to 70 % and fists to 82 % (closer to the game's human
    proportions than the original chibi look),
  * the blue robe recoloured to a deep plum silk (the gold trim is kept),
    the white hair and beard to silver-grey,
  * the staff removed; an original black scholar's cap with a jade button,
    a gold-and-jade bead necklace with a jade bi disc, and a brass loupe
    hanging on a cord at the belt,
  * a calm, upright idle (the wizard's own idle holds a staff).
Run: blender -b --factory-startup --python tools/pc/build_jeweller.py [-- --preview out.png]
Input:  tools/pc/.cache/rpg-characters/RPG Characters - Nov 2020/
Output: pc/assets/npcs/jeweller.glb
"""
import bpy, bmesh, os, sys, colorsys, math
import numpy as np
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "tools/pc/.cache/rpg-characters/RPG Characters - Nov 2020")
OUT = os.path.join(ROOT, "pc/assets/npcs/jeweller.glb")
TEX_OUT = os.path.join(ROOT, "tools/pc/.cache/rpg-characters/jeweller_texture.png")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

bpy.ops.wm.open_mainfile(filepath=os.path.join(SRC, "Blends/Wizard.blend"))
arm = bpy.data.objects["CharacterArmature"]
bodies = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Wizard") and o.name != "Wizard_Staff" and len(o.data.vertices) > 0]
face = bpy.data.objects["Face"]

# --- no staff -------------------------------------------------------------------
bpy.data.objects.remove(bpy.data.objects["Wizard_Staff"], do_unlink=True)


def shrink_group(obj, groups, pivot, k):
    idx = {obj.vertex_groups[g].index for g in groups if g in obj.vertex_groups}
    mw = obj.matrix_world
    inv = mw.inverted()
    for v in obj.data.vertices:
        w = min(1.0, sum(g.weight for g in v.groups if g.group in idx))
        if w > 0:
            wv = mw @ v.co
            v.co = inv @ (pivot + (wv - pivot) * (1.0 - (1.0 - k) * w))


# --- proportions -------------------------------------------------------------
head = arm.matrix_world @ arm.data.bones["Head"].head_local
K_HEAD = 0.7
for b in bodies:
    shrink_group(b, ["Head"], head, K_HEAD)
mw = face.matrix_world.copy()
inv = mw.inverted()
for v in face.data.vertices:
    v.co = inv @ (head + ((mw @ v.co) - head) * K_HEAD)
for side in ["L", "R"]:
    pivot = arm.matrix_world @ arm.data.bones["Fist." + side].head_local
    for b in bodies:
        shrink_group(b, ["Fist." + side, "Fist1." + side, "Fist2." + side, "Thumb1." + side, "Thumb2." + side], pivot, 0.82)

# --- recolour: blue robe -> plum silk; white hair -> silver-grey ----------------
img = bpy.data.images["Wizard_Texture.png"]
img.filepath = os.path.join(SRC, "Textures/Wizard_Texture.png")
img.reload()
TW, TH = img.size
pix = np.array(img.pixels[:], dtype=np.float32).reshape(TH, TW, 4)
rgb = pix[..., :3]
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
blue = (b >= r) & (b >= g) & (sat > 0.25)
plum = np.array(colorsys.hsv_to_rgb(0.88, 0.62, 1.0), dtype=np.float32)
rgb[blue] = (mx[blue] * 0.78)[:, None] * plum[None, :]
white = (sat < 0.1) & (mx > 0.6)
rgb[white] *= np.array([0.78, 0.78, 0.8], dtype=np.float32)
pix[..., :3] = rgb
print("recoloured texels: plum", int(blue.sum()), "silver", int(white.sum()))
img.pixels = pix.ravel().tolist()
img.filepath_raw = TEX_OUT
img.file_format = "PNG"
img.save()
img.pack()
m = bpy.data.materials["Wizard_Texture"]
nt = m.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
bsdf.inputs["Roughness"].default_value = 0.7
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def mat(name, col, rough, metal=0.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    p = mt.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*col, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return mt


GOLD = mat("JwGold", (0.95, 0.68, 0.25), 0.3, 1.0)
JADE = mat("JwJade", (0.12, 0.55, 0.32), 0.25)
CAP = mat("JwCap", (0.03, 0.03, 0.035), 0.6)
CORD = mat("JwCord", (0.25, 0.04, 0.05), 0.7)
GLASS = mat("JwGlass", (0.75, 0.85, 0.9), 0.05, 0.3)

# --- body surface helpers -------------------------------------------------------
bverts = []
for b in bodies:
    bverts += [b.matrix_world @ v.co for v in b.data.vertices]


def front_y(z0, z1, half):
    ys = [c.y for c in bverts if z0 <= c.z <= z1 and abs(c.x) < half]
    return min(ys) if ys else -0.3


def top_z(half):
    zs = [(face.matrix_world @ v.co).z for v in face.data.vertices] + [c.z for c in bverts if abs(c.x) < half]
    return max(zs)


def bone_attach(o, bone):
    """Parent `o` to `bone`, keeping its world placement."""
    bmat = arm.matrix_world @ arm.data.bones[bone].matrix_local
    tail = arm.matrix_world @ arm.data.bones[bone].tail_local
    o.parent = arm
    o.parent_type = "BONE"
    o.parent_bone = bone
    frame = Matrix.Translation(tail) @ bmat.to_3x3().to_4x4()
    o.matrix_parent_inverse = frame.inverted()


parts = {}


def add(bone, me_fn, mt, name):
    """Create a primitive with `me_fn`, give it `mt`, collect it for `bone`."""
    me_fn()
    o = bpy.context.active_object
    o.data.materials.clear()
    o.data.materials.append(mt)
    bpy.ops.object.shade_smooth()
    parts.setdefault(bone, []).append(o)
    return o


def join(bone, name):
    objs = parts.get(bone, [])
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bone_attach(o, bone)
    return o


# --- scholar's cap on the head ---------------------------------------------------
hd = arm.matrix_world @ arm.data.bones["Head"].head_local
tz = top_z(0.25)
fx = [(face.matrix_world @ v.co) for v in face.data.vertices]
cx = sum(c.x for c in fx) / len(fx)
cy = sum(c.y for c in fx if c.z > tz - 0.25) / max(1, len([c for c in fx if c.z > tz - 0.25]))
hw = max(abs(c.x - cx) for c in fx if c.z > tz - 0.3) if fx else 0.3
add("Head", lambda: bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=hw * 0.92, depth=0.12, location=(cx, cy, tz - 0.02)), CAP, "cap")
add("Head", lambda: bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=hw * 0.88, location=(cx, cy, tz + 0.03), scale=(1, 1, 0.45)), CAP, "dome")
add("Head", lambda: bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.045, location=(cx, cy, tz + 0.03 + hw * 0.4)), JADE, "button")
add("Head", lambda: bpy.ops.mesh.primitive_torus_add(major_radius=hw * 0.93, minor_radius=0.014, location=(cx, cy, tz - 0.075)), GOLD, "band")
cap = join("Head", "ScholarCap")

# --- bead necklace with a jade bi disc (Torso) ------------------------------------
nk = arm.matrix_world @ arm.data.bones["Neck"].head_local
yf = front_y(nk.z - 0.35, nk.z - 0.05, 0.2)
yb_ = max(c.y for c in bverts if nk.z - 0.15 <= c.z <= nk.z + 0.05)
ny = (yf + yb_) * 0.5
rx = hw * 0.62
ry = (yb_ - yf) * 0.5 + 0.01
N = 30
for i in range(N):
    t = i / N * math.tau
    # the loop hangs lower at the front
    x = nk.x + math.sin(t) * rx
    y = ny - math.cos(t) * ry
    z = nk.z - 0.06 - 0.22 * max(0.0, math.cos(t)) ** 2
    mt = JADE if i % 3 == 0 else GOLD
    add("Torso", lambda x=x, y=y, z=z: bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.028, location=(x, y - 0.01, z)), mt, "bead")
pz = nk.z - 0.06 - 0.22 - 0.1
py = front_y(pz - 0.08, pz + 0.08, 0.15) - 0.03
add("Torso", lambda: bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.032, location=(nk.x, py, pz), rotation=(math.pi / 2, 0, 0)), JADE, "bi")
add("Torso", lambda: bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.03, location=(nk.x, py, pz + 0.11)), GOLD, "cap")
neck = join("Torso", "JadeNecklace")

# --- loupe on a red cord at the belt (Hips) -----------------------------------------
hp = arm.matrix_world @ arm.data.bones["Hips"].head_local
lz = hp.z - 0.05
ly = front_y(lz - 0.1, lz + 0.1, 0.4) - 0.02
lx = hp.x + 0.22
add("Hips", lambda: bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.012, depth=0.22, location=(lx, ly, lz + 0.12)), CORD, "cord")
add("Hips", lambda: bpy.ops.mesh.primitive_torus_add(major_radius=0.055, minor_radius=0.014, location=(lx, ly - 0.01, lz - 0.02), rotation=(math.pi / 2, 0, 0)), GOLD, "rim")
add("Hips", lambda: bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.05, depth=0.012, location=(lx, ly - 0.01, lz - 0.02), rotation=(math.pi / 2, 0, 0)), GLASS, "lens")
loupe = join("Hips", "Loupe")

# --- a calm, upright idle ------------------------------------------------------------
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
act = bpy.data.actions.new("Idle")
arm.animation_data_create()
arm.animation_data.action = act
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)


def turn(name, axis, ang):
    pb = arm.pose.bones[name]
    bpy.context.view_layer.update()
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def key_all(frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)


for f, breath in ((1, 0.0), (41, 1.0), (81, 0.0)):
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    turn("Torso", "X", math.radians(-2.0 * breath))
    for side, sgn in (("L", 1), ("R", -1)):
        turn("UpperArm." + side, "Y", sgn * math.radians(76 + 2 * breath))
        turn("UpperArm." + side, "X", math.radians(6))
        turn("LowerArm." + side, "X", math.radians(14))
    turn("Head", "X", math.radians(1.5 * breath))
    key_all(f)
bpy.ops.object.mode_set(mode="OBJECT")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
if "--preview" in ARGS:
    out_png = ARGS[ARGS.index("--preview") + 1]
    bpy.context.scene.frame_set(20)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.render.resolution_x, sc.render.resolution_y = 700, 900
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("W") if not sc.world else sc.world
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.24, 0.23, 1)
    for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]:
        bpy.data.objects.remove(o, do_unlink=True)
    zs = [c.z for c in bverts]
    h = max(zs) - min(zs)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    yaw = float(ARGS[ARGS.index("--yaw") + 1]) if "--yaw" in ARGS else 0.35
    d = h * 2.3
    c = Vector((0, 0, min(zs) + h * 0.5))
    cam.location = c + Vector((math.sin(yaw) * d, -math.cos(yaw) * d, h * 0.12))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 50
    for rot, e in (((50, 0, 30), 3.5), ((60, 0, 200), 1.5)):
        l = bpy.data.objects.new("L", bpy.data.lights.new("L", "SUN"))
        l.data.energy = e
        l.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(l)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", out_png)
else:
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_animations=True,
                              export_animation_mode="ACTIONS", export_yup=True)
    print("WROTE", OUT)
