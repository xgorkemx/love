"""Dunhuang's armour: the nine eastern sets (Lv 2, 12 and 22) with meshes of their own.

The first three bands of each category used to share one mesh per category
(A_<category>_<slot>, built in build_characters.armour_parts) and differ in
colour only. Here each of the nine sets is modelled on its own, in an eastern
style of our own design (Tang-era court and frontier dress as the source, no
game's designs): a set per category and band lives in east_<category>.py as
the function <category><band>(k, A) -> {slot: pieces}, for band 1, 2 and 3.

Every slot becomes one mesh A_<category><band>_<slot> with the materials
AM_main / AM_trim / AM_accent the game recolours per set, exactly like
city_armour.py's bands 4 to 6. The helpers of city_armour.py (shell,
chest_shell, pauldron, breast, tasset, hang, cape, fin, surf ...) and of
build_characters.py are available in those modules without importing them;
a module's own function of the same name wins.

A category module that is missing, or a band function it does not have, is
simply left out: the game then keeps drawing that set with the shared mesh.
"""
import importlib

BANDS = (1, 2, 3)
CATEGORIES = ('armor', 'protector', 'garment')
SLOTS = ('head', 'shoulders', 'chest', 'legs', 'hands', 'feet')


def build(k, A, h, mm):
    import city_armour as ca
    skip = ('build', 'THEMES', 'BANDS', 'CATEGORIES', 'SLOTS')
    # city_armour's helpers read build_characters' and the mall's helpers from their globals
    vars(mm).update({n: v for n, v in h.items() if not n.startswith('__') and n not in skip})
    vars(ca).update({n: v for n, v in vars(mm).items() if not n.startswith('__') and n not in skip and n not in vars(ca)})
    vars(ca).update({n: v for n, v in h.items() if not n.startswith('__') and n not in skip})
    shared = {n: v for n, v in vars(ca).items() if not n.startswith('__') and n not in skip}
    out = []
    for cat in CATEGORIES:
        try:
            mod = importlib.import_module('east_' + cat)
        except ImportError:
            continue
        for n, v in shared.items():
            if n not in vars(mod):
                vars(mod)[n] = v
        for band in BANDS:
            fn = getattr(mod, '%s%d' % (cat, band), None)
            if fn is None:
                continue
            slots = fn(k, A)
            assert sorted(slots) == sorted(SLOTS), (cat, band, sorted(slots))
            for slot in SLOTS:
                name = 'A_%s%d_%s' % (cat, band, slot)
                pieces = ca.flat(slots[slot])
                o = ca.join(pieces, name) if len(pieces) > 1 else pieces[0]
                o.name = name
                o.data.name = name
                out.append(o)
    return out
