"""blender -b --python tools/blender/inspect.py -- <files...>  → size (m) and triangle count per model."""
import bpy, sys, os
from mathutils import Vector
files = sys.argv[sys.argv.index('--') + 1:]
for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if f.endswith(('.glb', '.gltf')): bpy.ops.import_scene.gltf(filepath=f)
    elif f.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=f)
    elif f.endswith('.obj'): bpy.ops.wm.obj_import(filepath=f)
    lo, hi, tris = Vector((1e9,) * 3), Vector((-1e9,) * 3), 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); tris += len(m.loop_triangles)
    d = hi - lo
    print(f'INSPECT {os.path.basename(f):40s} size {d.x:7.2f} x {d.z:7.2f} (h) x {d.y:7.2f}  tris {tris}')
