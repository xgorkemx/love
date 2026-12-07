"""Skill, mastery, build and status-effect icons for the PC client.

Pictograms: game-icons.net (CC BY 3.0, Lorc, Delapouite and contributors),
read from the @iconify-json/game-icons npm package (`icons.json`). Each glyph
is painted on an original background in its mastery's colours (radial light,
brushed noise, rays for active skills, a ring for passives) with an element
glow and a metal bevel. Output: pc/assets/ui/skills/<name>.png (128 px) and
pc/assets/ui/skills/CREDITS.md listing every glyph used.

    python3 -I tools/pc/build_skill_icons.py /path/to/icons.json
"""
import json
import math
import os
import re
import sys

import cairosvg
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import io
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "pc/scripts/skills/skill_data.gd")
OUT = os.path.join(ROOT, "pc/assets/ui/skills")
S = 128

MASTERY = {  # light colour, dark colour
    "shadowblade": ((176, 32, 46), (34, 4, 8)),
    "arcanum": ((140, 44, 170), (34, 6, 46)),
    "marksman": ((31, 157, 98), (4, 30, 18)),
    "inferno": ((236, 106, 26), (52, 14, 3)),
    "frostborn": ((63, 169, 230), (5, 28, 48)),
    "stormcaller": ((104, 78, 255), (12, 8, 66)),
}
ELEMENT_GLOW = {
    "phys": (255, 214, 150), "arcane": (255, 150, 235), "fire": (255, 140, 40),
    "ice": (140, 220, 255), "light": (190, 235, 255),
}
EXTRA = {
    # name: (glyph, mastery colours, element, style)
    "mastery_shadowblade": ("crescent-blade", "shadowblade", "phys", "emblem"),
    "mastery_arcanum": ("winged-sword", "arcanum", "arcane", "emblem"),
    "mastery_marksman": ("bow-arrow", "marksman", "phys", "emblem"),
    "mastery_inferno": ("fire", "inferno", "fire", "emblem"),
    "mastery_frostborn": ("snowflake-1", "frostborn", "ice", "emblem"),
    "mastery_stormcaller": ("lightning-helix", "stormcaller", "light", "emblem"),
    "build_shadow_reaper": ("grim-reaper", "shadowblade", "phys", "emblem"),
    "build_arcane_destroyer": ("swords-power", "arcanum", "arcane", "emblem"),
    "build_phantom_ranger": ("bowman", "marksman", "phys", "emblem"),
    "status_burn": ("burning-embers", "inferno", "fire", "status"),
    "status_bleed": ("bleeding-wound", "shadowblade", "phys", "status"),
    "status_slow": ("snail", "frostborn", "ice", "status"),
    "status_freeze": ("frozen-block", "frostborn", "ice", "status"),
    "status_stun": ("knocked-out-stars", "stormcaller", "light", "status"),
    "basic_attack": ("crossed-swords", "shadowblade", "phys", "active"),
}


def skills():
    src = open(DATA, encoding="utf-8").read()
    out = []
    for m in re.finditer(r'"([a-z]{2}_[a-z_]+)": \{"name": "([^"]+)", "m": "([a-z]+)", "kind": "([a-z]+)"(.*?)"icon": "([a-z0-9-]+)", "el": "([a-z]+)"', src, re.S):
        sid, name, mastery, kind, _, glyph, el = m.groups()
        out.append((sid, name, glyph, mastery, el, "passive" if kind == "passive" else "active"))
    return out


def glyph_mask(icons, name, size):
    body = icons[name]["body"].replace("currentColor", "#ffffff")
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="%d" height="%d">%s</svg>' % (size, size, body)
    png = cairosvg.svg2png(bytestring=svg.encode())
    return Image.open(io.BytesIO(png)).convert("RGBA").split()[3]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def background(light, dark, style, seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (S, S))
    px = img.load()
    cx, cy = S * 0.42, S * 0.36
    for y in range(S):
        for x in range(S):
            d = math.hypot(x - cx, y - cy) / (S * 0.85)
            t = min(1.0, d ** 0.9)
            px[x, y] = lerp(lerp(light, (255, 255, 255), 0.12), dark, t)
    # brushed noise
    noise = Image.effect_noise((S // 4, S // 4), 64).resize((S, S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    noise = Image.merge("RGB", (noise, noise, noise))
    img = ImageChops.blend(img, ImageChops.multiply(img, noise.point(lambda v: 150 + v // 2)), 0.55)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    if style in ("active", "emblem"):
        n = 14 if style == "active" else 22
        a0 = rnd.random() * math.pi
        for i in range(n):
            a = a0 + i * 2 * math.pi / n
            w = 0.07
            pts = [(cx, cy), (cx + math.cos(a - w) * S * 1.2, cy + math.sin(a - w) * S * 1.2), (cx + math.cos(a + w) * S * 1.2, cy + math.sin(a + w) * S * 1.2)]
            dr.polygon(pts, fill=(255, 255, 255, 16 if i % 2 else 9))
    elif style == "passive":
        for r, al in ((S * 0.44, 70), (S * 0.40, 30)):
            dr.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), outline=lerp(light, (255, 240, 200), 0.5) + (al,), width=3)
    elif style == "status":
        dr.ellipse((S * 0.1, S * 0.1, S * 0.9, S * 0.9), fill=(0, 0, 0, 60))
    img = Image.alpha_composite(img.convert("RGBA"), ov.filter(ImageFilter.GaussianBlur(1.2)))
    # vignette
    vig = Image.new("L", (S, S), 0)
    vd = ImageDraw.Draw(vig)
    for i in range(18):
        vd.rectangle((i, i, S - 1 - i, S - 1 - i), outline=int(150 * (1 - i / 18) ** 2))
    black = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    img = Image.composite(black, img, vig)
    return img


def paint(icons, glyph, mastery, element, style, seed):
    light, dark = MASTERY[mastery]
    glow_c = ELEMENT_GLOW[element]
    img = background(light, dark, style, seed)
    gs = int(S * (0.74 if style != "emblem" else 0.8))
    m = glyph_mask(icons, glyph, gs)
    mask = Image.new("L", (S, S), 0)
    off = ((S - gs) // 2, (S - gs) // 2 + 2)
    mask.paste(m, off)
    # outer glow in the element's colour
    glow = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(5))
    img = Image.composite(Image.new("RGBA", (S, S), glow_c + (255,)), img, glow.point(lambda v: int(v * 0.85)))
    # drop shadow
    sh = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2))
    sh = ImageChops.offset(sh, 2, 3)
    img = Image.composite(Image.new("RGBA", (S, S), (10, 5, 3, 255)), img, sh.point(lambda v: int(v * 0.9)))
    # glyph fill: bright top, mastery-tinted bottom, plus a soft inner shade
    fill = Image.new("RGBA", (S, S))
    fp = fill.load()
    top = (255, 251, 236)
    bottom = lerp(lerp(light, glow_c, 0.4), (255, 255, 255), 0.35)
    for y in range(S):
        t = max(0.0, min(1.0, (y - off[1]) / gs))
        c = lerp(top, bottom, t ** 1.2)
        for x in range(S):
            fp[x, y] = c + (255,)
    inner = mask.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(2.5))
    shade = ImageChops.subtract(mask, inner).point(lambda v: int(v * 0.45))
    fill = Image.composite(Image.new("RGBA", (S, S), lerp(dark, light, 0.35) + (255,)), fill, shade)
    img = Image.composite(fill, img, mask)
    # thin dark outline
    edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(3)), mask)
    img = Image.composite(Image.new("RGBA", (S, S), (18, 10, 6, 255)), img, edge.point(lambda v: int(v * 0.8)))
    # metal bevel frame
    dr = ImageDraw.Draw(img)
    dr.rectangle((0, 0, S - 1, S - 1), outline=(12, 9, 6, 255), width=3)
    dr.rectangle((3, 3, S - 4, S - 4), outline=(214, 178, 104, 200), width=1)
    dr.line((4, 4, S - 5, 4), fill=(255, 238, 190, 150))
    dr.line((4, 4, 4, S - 5), fill=(255, 238, 190, 110))
    if style == "passive":
        # passive mark: small gold corner triangle
        dr.polygon([(S - 4, S - 26), (S - 4, S - 4), (S - 26, S - 4)], fill=(214, 178, 104, 230))
    return img.convert("RGB")


def main():
    icons = json.load(open(sys.argv[1], encoding="utf-8"))["icons"]
    os.makedirs(OUT, exist_ok=True)
    only = set(sys.argv[2:])
    used = []
    jobs = [(sid, glyph, mastery, el, style) for sid, _n, glyph, mastery, el, style in skills()]
    jobs += [(k,) + v for k, v in EXTRA.items()]
    for i, (name, glyph, mastery, el, style) in enumerate(jobs):
        used.append((name, glyph))
        if only and name not in only:
            continue
        paint(icons, glyph, mastery, el, style, i * 7 + 3).save(os.path.join(OUT, name + ".png"))
    with open(os.path.join(OUT, "CREDITS.md"), "w", encoding="utf-8") as f:
        f.write("# Skill icon pictograms\n\n")
        f.write("The pictograms are from **game-icons.net** (Lorc, Delapouite and contributors),\n")
        f.write("licensed **CC BY 3.0** (https://creativecommons.org/licenses/by/3.0/), taken from the\n")
        f.write("`@iconify-json/game-icons` npm package. They were recoloured and painted onto\n")
        f.write("original backgrounds by `tools/pc/build_skill_icons.py`.\n\n")
        f.write("| Icon file | game-icons.net glyph |\n| --- | --- |\n")
        for name, glyph in used:
            f.write("| `%s.png` | %s |\n" % (name, glyph))
    print("icons:", len(jobs))


if __name__ == "__main__":
    main()
