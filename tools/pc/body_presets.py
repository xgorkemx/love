"""Body builds of the preset characters: uniform bone scales, the same in Blender and in the game.

A build is a dict of the parameters below, each a factor around 1.0. Every
parameter scales one set of bones uniformly; their children are scaled back by
the inverse, so a parameter changes the size of its own part and the place where
the next part starts (a wider clavicle moves the shoulder joint outwards, a
longer thigh lowers the knee), but not the size of the parts after it.

Uniform scales do not depend on the axes of the bones, so the game applies the
same numbers to the same bone names (Unity: Wardrobe, after the animation).
Keep every factor within LIMITS: the presets are fit, athletic bodies, and
garments are skinned to these bones, so large factors stretch the clothes.
"""

# parameter -> bones it scales (left and right together)
PARAMS = {
    'head':      ['Head'],
    'neck':      ['neck_01'],
    'chest':     ['spine_03'],
    'waist':     ['spine_01'],
    'belly':     ['spine_02'],
    'hips':      ['pelvis'],
    'shoulders': ['clavicle_l', 'clavicle_r'],
    'upperarm':  ['upperarm_l', 'upperarm_r'],
    'forearm':   ['lowerarm_l', 'lowerarm_r'],
    'hand':      ['hand_l', 'hand_r'],
    'thigh':     ['thigh_l', 'thigh_r'],
    'calf':      ['calf_l', 'calf_r'],
    'foot':      ['foot_l', 'foot_r'],
}

# fit bodies only: no parameter may leave these bounds
LIMITS = {
    'head': (0.94, 1.05), 'neck': (0.94, 1.08), 'chest': (0.95, 1.07), 'waist': (0.92, 1.03),
    'belly': (0.93, 1.02), 'hips': (0.94, 1.06), 'shoulders': (0.94, 1.10), 'upperarm': (0.95, 1.07),
    'forearm': (0.95, 1.06), 'hand': (0.96, 1.04), 'thigh': (0.95, 1.07), 'calf': (0.95, 1.06),
    'foot': (0.96, 1.04),
}


def bone_scales(build):
    """bone name -> its own uniform factor for a build (missing parameters are 1)."""
    out = {}
    for p, f in (build or {}).items():
        if p not in PARAMS:
            raise KeyError('unknown build parameter %r' % p)
        lo, hi = LIMITS[p]
        if not lo <= f <= hi:
            raise ValueError('build parameter %s=%.3f is outside %s (fit bodies only)' % (p, f, LIMITS[p]))
        for b in PARAMS[p]:
            out[b] = f
    return out


def apply_blender(arm, build):
    """Pose an armature object in Blender with a build. Every bone's local scale is its own
    factor over its parent's (bones inherit scale), so each part gets exactly its own factor."""
    own = bone_scales(build)
    for pb in arm.pose.bones:
        mine = own.get(pb.name, 1.0)
        par = own.get(pb.parent.name, 1.0) if pb.parent else 1.0
        f = mine / par
        pb.scale = (f, f, f)


def reset_blender(arm):
    for pb in arm.pose.bones:
        pb.scale = (1.0, 1.0, 1.0)
