"""Weaponsmith Tie Shan NPC model.

Source: Quaternius "RPG Characters - Nov 2020" (CC0), Monk.
Redesign done here (a different face and build from the armourer):
  * bald head with a full dark beard (the white beard is darkened, the bead
    necklace removed); head scaled to 70 % and fists to 82 % (closer to the
    game's human proportions than the original chibi look),
  * yellow tunic recoloured to a soot-dark indigo, trousers to dark leather,
  * an original leather smith's apron (bib + skirt, with straps and rivets),
    a belt with a forging hammer and tongs.
Run: blender -b --factory-startup --python tools/pc/build_weaponsmith.py
Input:  tools/pc/.cache/rpg-characters/RPG Characters - Nov 2020/
Output: pc/assets/npcs/weaponsmith.glb
"""
import bpy, bmesh, os, colorsys, math
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "tools/pc/.cache/rpg-characters/RPG Characters - Nov 2020")
OUT = os.path.join(ROOT, "pc/assets/npcs/weaponsmith.glb")
TEX_OUT = os.path.join(ROOT, "tools/pc/.cache/rpg-characters/weaponsmith_texture.png")

bpy.ops.wm.open_mainfile(filepath=os.path.join(SRC, "Blends/Monk.blend"))
arm = bpy.data.objects["CharacterArmature"]
body = bpy.data.objects["Monk"]
head_obj = bpy.data.objects["Monk.001"]          # beard, brows and the bead necklace


# --- remove the bead necklace (ten loose spheres of 146 vertices) -------------
bm = bmesh.new()
bm.from_mesh(head_obj.data)
bm.verts.ensure_lookup_table()
seen, kill = set(), []
for v in bm.verts:
    if v.index in seen:
        continue
    comp, stack = [], [v]
    seen.add(v.index)
    while stack:
        x = stack.pop()
        comp.append(x)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y.index not in seen:
                seen.add(y.index)
                stack.append(y)
    zs = [(head_obj.matrix_world @ x.co).z for x in comp]
    if len(comp) == 146 and max(zs) < 2.11:
        kill += comp
bmesh.ops.delete(bm, geom=kill, context="VERTS")
bm.to_mesh(head_obj.data)
bm.free()
print("beads removed:", len(kill) // 146)


def shrink_group(obj, groups, pivot, k):
    idx = {obj.vertex_groups[g].index for g in groups if g in obj.vertex_groups}
    for v in obj.data.vertices:
        w = min(1.0, sum(g.weight for g in v.groups if g.group in idx))
        if w > 0:
            v.co = pivot + (v.co - pivot) * (1.0 - (1.0 - k) * w)


# --- proportions -------------------------------------------------------------
head = arm.data.bones["Head"].head_local.copy()
K_HEAD = 0.7
shrink_group(body, ["Head"], head, K_HEAD)
mw = head_obj.matrix_world.copy()
inv = mw.inverted()
for v in head_obj.data.vertices:
    v.co = inv @ (head + ((mw @ v.co) - head) * K_HEAD)
for side in ["L", "R"]:
    pivot = arm.data.bones["Fist." + side].head_local.copy()
    shrink_group(body, ["Fist." + side, "Fist1." + side, "Fist2." + side, "Thumb1." + side, "Thumb2." + side], pivot, 0.82)

# --- recolour the texture, region by region ---------------------------------
# The painted texture is all warm browns, so colours alone cannot tell skin
# from cloth. Each face of the mesh is classed by its bones (and its colour),
# and only the texels under those faces' UVs are recoloured.
import numpy as np
img = bpy.data.images["Monk_Texture.png"]
img.filepath = os.path.join(SRC, "Textures/Monk_Texture.png")
img.reload()
TW, TH = img.size
pix = np.array(img.pixels[:], dtype=np.float32).reshape(TH, TW, 4)
cls_map = np.zeros((TH, TW), dtype=np.int8)        # 0 keep, 1 tunic, 2 trousers, 3 beard, 4 darker


def raster(tri, k):
    (x0, y0), (x1, y1), (x2, y2) = [(u * TW, v * TH) for u, v in tri]
    xa, xb = int(max(0, min(x0, x1, x2) - 1)), int(min(TW - 1, max(x0, x1, x2) + 1))
    ya, yb = int(max(0, min(y0, y1, y2) - 1)), int(min(TH - 1, max(y0, y1, y2) + 1))
    if xb < xa or yb < ya:
        return
    xs, ys = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
    d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(d) < 1e-9:
        return
    l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / d
    l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / d
    inside = (l0 >= -0.02) & (l1 >= -0.02) & (1 - l0 - l1 >= -0.02)
    sub = cls_map[ya:yb + 1, xa:xb + 1]
    sub[inside] = k


def classify(obj, fn):
    me = obj.data
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        k = fn(obj, poly)
        if k:
            uvs = [tuple(uv[li].uv) for li in poly.loop_indices]
            for i in range(1, len(uvs) - 1):
                raster((uvs[0], uvs[i], uvs[i + 1]), k)


def body_class(obj, poly):
    w = {}
    for vi in poly.vertices:
        for g in obj.data.vertices[vi].groups:
            n = obj.vertex_groups[g.group].name
            w[n] = w.get(n, 0.0) + g.weight
    top = max(w, key=w.get) if w else ""
    # mean texel colour under the face
    uv = obj.data.uv_layers.active.data
    cu = sum(uv[li].uv[0] for li in poly.loop_indices) / poly.loop_total
    cv = sum(uv[li].uv[1] for li in poly.loop_indices) / poly.loop_total
    r, g, b, _ = pix[min(TH - 1, int(cv * TH)), min(TW - 1, int(cu * TW))]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if top in ("Torso", "Abdomen", "Body") and 0.1 < h < 0.2 and s > 0.3:
        return 1
    if top in ("Hips", "UpperLeg.L", "UpperLeg.R", "LowerLeg.L", "LowerLeg.R") and s < 0.3 and v > 0.3:
        return 2
    return 4                                         # skin, bracers, boots: a little darker (sun-tanned)


classify(body, body_class)
classify(head_obj, lambda o, p: 3)                  # beard and brows
rgb = pix[..., :3]
mx = rgb.max(axis=2)
for k, (hue, sat, val_k) in {1: (0.64, 0.4, 0.5), 2: (0.07, 0.5, 0.5), 3: (0.07, 0.35, 0.3)}.items():
    sel = cls_map == k
    v = mx[sel] * val_k
    c = np.array(colorsys.hsv_to_rgb(hue, sat, 1.0), dtype=np.float32)
    rgb[sel] = v[:, None] * c[None, :]
rgb[cls_map == 4] *= np.array([0.74, 0.66, 0.6], dtype=np.float32)
pix[..., :3] = rgb
print("recoloured texels:", {k: int((cls_map == k).sum()) for k in (1, 2, 3)})
img.pixels = pix.ravel().tolist()
img.filepath_raw = TEX_OUT
img.file_format = "PNG"
img.save()
img.pack()
m = bpy.data.materials["Monk_Texture"]
nt = m.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
bsdf.inputs["Roughness"].default_value = 0.8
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


LEATHER = mat("ApronLeather", (0.075, 0.036, 0.016), 0.7)
STRAP = mat("ApronStrap", (0.035, 0.02, 0.01), 0.65)
IRON = mat("SmithIron", (0.3, 0.3, 0.32), 0.4, 0.85)
BRASS = mat("SmithBrass", (0.7, 0.5, 0.2), 0.35, 1.0)
WOOD = mat("SmithWood", (0.16, 0.08, 0.035), 0.8)


# --- body surface: the front of the body at a height (for the apron) ---------
bw = body.matrix_world
bverts = [bw @ v.co for v in body.data.vertices]


def front_y(z0, z1, half):
    ys = [c.y for c in bverts if z0 <= c.z <= z1 and abs(c.x) < half]
    return min(ys) if ys else -0.3


def side_x(z0, z1):
    xs = [abs(c.x) for c in bverts if z0 <= c.z <= z1 and abs(c.y) < 0.2]
    return max(xs) if xs else 0.35


class Mesh:
    def __init__(self):
        self.v, self.f, self.m, self.mats = [], [], [], []

    def mi(self, mt):
        if mt not in self.mats:
            self.mats.append(mt)
        return self.mats.index(mt)

    def quad_box(self, corners, mt):
        """8 corners: bottom 4 then top 4 (counter-clockwise from above)."""
        b = len(self.v)
        self.v += corners
        k = self.mi(mt)
        for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            self.f.append(tuple(b + i for i in f))
            self.m.append(k)

    def box(self, cx, cy, cz, hx, hy, hz, mt):
        c = [Vector((cx + sx * hx, cy + sy * hy, cz + sz * hz)) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.quad_box(c, mt)

    def beam(self, p0, p1, w, d, mt):
        p0, p1 = Vector(p0), Vector(p1)
        ax = (p1 - p0).normalized()
        u = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t = ax.cross(u).normalized()
        ring = [u * w + t * d, -u * w + t * d, -u * w - t * d, u * w - t * d]
        self.quad_box([p0 + r for r in ring] + [p1 + r for r in ring], mt)

    def obj(self, name, bone):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(x) for x in self.v], [], self.f)
        for p, k in zip(me.polygons, self.m):
            p.material_index = k
        for mt in self.mats:
            me.materials.append(mt)
        me.update()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        # bone parenting: keep the world placement
        bmat = arm.matrix_world @ arm.data.bones[bone].matrix_local
        tail = arm.matrix_world @ arm.data.bones[bone].tail_local
        head_ = arm.matrix_world @ arm.data.bones[bone].head_local
        o.parent = arm
        o.parent_type = "BONE"
        o.parent_bone = bone
        # the bone-parent frame sits at the bone's tail
        frame = Matrix.Translation(tail) @ bmat.to_3x3().to_4x4()
        o.matrix_parent_inverse = frame.inverted()
        return o


# --- the apron: bib on the chest (Torso), skirt below the belt (Hips) --------
bib = Mesh()
yb = front_y(1.55, 1.95, 0.25) - 0.035
bib.quad_box([Vector(p) for p in [(-0.24, yb - 0.02, 1.5), (0.24, yb - 0.02, 1.5), (0.24, yb + 0.02, 1.5), (-0.24, yb + 0.02, 1.5),
                                  (-0.2, yb - 0.02, 1.98), (0.2, yb - 0.02, 1.98), (0.2, yb + 0.02, 1.98), (-0.2, yb + 0.02, 1.98)]], LEATHER)
for sx in (-1, 1):                                   # neck straps
    bib.beam((sx * 0.17, yb, 1.97), (sx * 0.12, front_y(1.9, 2.05, 0.3) + 0.12, 2.08), 0.025, 0.012, STRAP)
    bib.box(sx * 0.17, yb - 0.03, 1.94, 0.025, 0.01, 0.025, BRASS)        # rivets
bib.box(0, yb - 0.025, 1.68, 0.09, 0.012, 0.07, STRAP)                     # chest pocket
bib.obj("ApronBib", "Torso")

skirt = Mesh()
ys = front_y(1.0, 1.35, 0.3) - 0.04
yk = front_y(0.55, 0.8, 0.35) - 0.06
skirt.quad_box([Vector(p) for p in [(-0.34, yk - 0.02, 0.62), (0.34, yk - 0.02, 0.62), (0.34, yk + 0.02, 0.62), (-0.34, yk + 0.02, 0.62),
                                    (-0.3, ys - 0.02, 1.4), (0.3, ys - 0.02, 1.4), (0.3, ys + 0.02, 1.4), (-0.3, ys + 0.02, 1.4)]], LEATHER)
# belt around the waist
r = side_x(1.3, 1.45) + 0.03
yback = max(c.y for c in bverts if 1.3 <= c.z <= 1.45) + 0.03
yfront = front_y(1.3, 1.45, 0.4) - 0.06
pts = [(0, yfront), (r * 0.8, yfront + 0.04), (r, (yfront + yback) / 2), (r * 0.8, yback), (-r * 0.8, yback), (-r, (yfront + yback) / 2), (-r * 0.8, yfront + 0.04)]
for i in range(len(pts)):
    a, b = pts[i], pts[(i + 1) % len(pts)]
    skirt.beam((a[0], a[1], 1.38), (b[0], b[1], 1.38), 0.05, 0.02, STRAP)
skirt.box(0, yfront - 0.03, 1.38, 0.07, 0.015, 0.06, BRASS)                # buckle
# forging hammer hanging at the right hip (character's right = -x)
hx = -(r + 0.05)
skirt.beam((hx, 0.0, 1.42), (hx, 0.0, 0.92), 0.025, 0.025, WOOD)
skirt.box(hx, 0.0, 0.88, 0.05, 0.11, 0.05, IRON)
skirt.box(hx, -0.12, 0.88, 0.055, 0.03, 0.055, IRON)
# tongs at the left hip
tx = r + 0.05
skirt.beam((tx, 0.03, 1.42), (tx - 0.02, 0.0, 0.85), 0.012, 0.012, IRON)
skirt.beam((tx, -0.03, 1.42), (tx + 0.02, -0.06, 0.85), 0.012, 0.012, IRON)
skirt.box(tx, 0.0, 1.42, 0.02, 0.05, 0.02, IRON)
skirt.obj("ApronSkirt", "Hips")

# --- an upright, calm idle (the monk's own idle is a fighting stance) ---------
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
    """Rotate a bone by `ang` about a world axis through its head."""
    pb = arm.pose.bones[name]
    bpy.context.view_layer.update()
    hd = pb.head.copy()
    pb.matrix = Matrix.Translation(hd) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-hd) @ pb.matrix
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
    turn("Torso", "X", math.radians(-2.0 * breath))           # chest rises a little
    for side, sgn in (("L", 1), ("R", -1)):
        turn("UpperArm." + side, "Y", sgn * math.radians(76 + 2 * breath))
        turn("UpperArm." + side, "X", math.radians(6))
        turn("LowerArm." + side, "X", math.radians(14))
    turn("Head", "X", math.radians(1.5 * breath))
    key_all(f)
bpy.ops.object.mode_set(mode="OBJECT")
print("idle keys:", len(act.fcurves))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_animations=True,
                          export_animation_mode="ACTIONS", export_yup=True)
print("WROTE", OUT)
