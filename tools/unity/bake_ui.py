#!/usr/bin/env python3
"""Draws the art of the Unity client's start screens (login, character
select, character design) into unity/Assets/StreamingAssets/ui: the
wordmark, the band ornament, the panel and button frames and the slider
bead. Everything is drawn here from lines, rings and the project's own
font (Cinzel, SIL OFL, pc/assets/fonts) - no outside pictures.

    python3 tools/unity/bake_ui.py [out_folder]
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "unity", "Assets", "StreamingAssets", "ui")
FONT = os.path.join(ROOT, "pc", "assets", "fonts", "Cinzel.ttf")

GOLD_HI, GOLD, GOLD_LO = (255, 236, 170), (222, 176, 82), (140, 92, 30)
JADE_HI, JADE, JADE_LO = (176, 232, 200), (62, 150, 118), (18, 62, 52)
INK = (14, 12, 10)


def font(size, weight=700):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def vgrad(size, stops):
    """A top-to-bottom gradient through (position 0..1, colour) stops."""
    w, h = size
    col = Image.new("RGB", (1, h))
    px = col.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            a, b = stops[i], stops[i + 1]
            if a[0] <= t <= b[0]:
                k = (t - a[0]) / max(1e-6, b[0] - a[0])
                px[0, y] = tuple(int(a[1][c] + (b[1][c] - a[1][c]) * k) for c in range(3))
                break
    return col.resize((w, h))


def tracked(draw, xy, text, f, spacing, **kw):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=f, **kw)
        x += draw.textlength(ch, font=f) + spacing
    return x


def tracked_width(text, f, spacing):
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    return sum(d.textlength(ch, font=f) + spacing for ch in text) - spacing


def bi_disc(r):
    """The jade disc with a round hole (a 'bi'), lit from the upper left."""
    s = r * 2 + 8
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    mask = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(mask)
    c = s // 2
    d.ellipse((c - r, c - r, c + r, c + r), fill=255)
    d.ellipse((c - r * 0.36, c - r * 0.36, c + r * 0.36, c + r * 0.36), fill=0)
    body = vgrad((s, s), [(0, JADE_HI), (0.45, JADE), (1, JADE_LO)])
    im.paste(body, (0, 0), mask)
    # grain: the raised dots of a carved disc, in rings
    dd = ImageDraw.Draw(im)
    for ring, n in ((0.52, 14), (0.70, 20), (0.86, 26)):
        for i in range(n):
            a = 2 * math.pi * (i + (0.5 if ring == 0.70 else 0)) / n
            x, y = c + math.cos(a) * r * ring, c + math.sin(a) * r * ring
            rr = max(1.5, r * 0.035)
            dd.ellipse((x - rr, y - rr, x + rr, y + rr), fill=JADE_HI + (150,))
            dd.ellipse((x - rr + 1, y - rr + 1, x + rr + 1, y + rr + 1), outline=JADE_LO + (170,))
    # rims
    for rad, colr in ((r, GOLD_LO), (r - 2, GOLD), (r * 0.36 + 2, GOLD), (r * 0.36, GOLD_LO)):
        dd.ellipse((c - rad, c - rad, c + rad, c + rad), outline=colr + (255,), width=2)
    return im


def logo():
    W, H, S = 1400, 440, 2
    big = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    f = font(150 * S, 900)
    text = "JADE CARAVAN"
    tw = tracked_width(text, f, 6 * S)
    x0, y0 = (W * S - tw) / 2, 120 * S
    # the letters as a mask
    mask = Image.new("L", big.size, 0)
    tracked(ImageDraw.Draw(mask), (x0, y0), text, f, 6 * S, fill=255)
    outline = mask.filter(ImageFilter.MaxFilter(13 * S // 2 * 2 + 1))
    glow = outline.filter(ImageFilter.GaussianBlur(14 * S))
    # a dark halo, the outline, then the gold face
    big.paste(Image.new("RGBA", big.size, (0, 0, 0, 255)), (0, 0), glow.point(lambda v: int(v * 0.85)))
    big.paste(Image.new("RGBA", big.size, INK + (255,)), (0, 0), outline)
    rim = mask.filter(ImageFilter.MaxFilter(5 * S // 2 * 2 + 1))
    big.paste(Image.new("RGBA", big.size, GOLD_LO + (255,)), (0, 0), rim)
    face = vgrad(big.size, [(0, GOLD_HI), (0.30, GOLD_HI), (0.50, GOLD), (0.62, GOLD_LO), (0.66, GOLD_HI), (1, GOLD)])
    big.paste(face, (0, 0), mask)
    # a bevel: light from above on the upper edge of every stroke
    up = ImageChops.subtract(mask, ImageChops.offset(mask, 0, 3 * S))
    big.paste(Image.new("RGBA", big.size, (255, 250, 220, 255)), (0, 0), up.point(lambda v: int(v * 0.55)))
    d = ImageDraw.Draw(big)
    # the jade disc above, between two rules
    disc = bi_disc(46 * S)
    cx = W * S // 2
    big.alpha_composite(disc, (cx - disc.width // 2, 14 * S))
    for sx in (-1, 1):
        xa, xb = cx + sx * 70 * S, cx + sx * 330 * S
        d.line((xa, 62 * S, xb, 62 * S), fill=GOLD + (255,), width=2 * S)
        d.line((xa, 68 * S, xb - sx * 60 * S, 68 * S), fill=GOLD_LO + (255,), width=S)
        d.polygon([(xb, 62 * S - 5 * S), (xb + sx * 9 * S, 62 * S), (xb, 62 * S + 5 * S), (xb - sx * 9 * S, 62 * S)], fill=GOLD + (255,))
    # ONLINE, widely spaced, in pale jade
    f2 = font(46 * S, 600)
    t2 = "ONLINE"
    w2 = tracked_width(t2, f2, 40 * S)
    y2 = 318 * S
    m2 = Image.new("L", big.size, 0)
    tracked(ImageDraw.Draw(m2), ((W * S - w2) / 2, y2), t2, f2, 40 * S, fill=255)
    o2 = m2.filter(ImageFilter.MaxFilter(7 * S // 2 * 2 + 1))
    big.paste(Image.new("RGBA", big.size, INK + (255,)), (0, 0), o2)
    big.paste(vgrad(big.size, [(0, JADE_HI), (0.72, JADE_HI), (0.80, (230, 250, 238)), (0.86, JADE), (1, JADE)]), (0, 0), m2)
    for sx in (-1, 1):
        xa, xb = cx + sx * (w2 / 2 + 36 * S), cx + sx * (w2 / 2 + 250 * S)
        d.line((xa, y2 + 30 * S, xb, y2 + 30 * S), fill=GOLD + (230,), width=2 * S)
    return big.resize((W, H), Image.LANCZOS)


def medallion():
    """A quarter of a great wheel for the corner of a band: rims, spokes and a
    meander, in dim jade lines. The whole disc is drawn; the screens show the
    part that lies inside the band."""
    R, S = 512, 2
    s = R * 2 * S
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s // 2
    line, dim = (46, 92, 88, 255), (28, 58, 58, 255)

    def ring(r, col, w=2):
        d.ellipse((c - r * S, c - r * S, c + r * S, c + r * S), outline=col, width=w * S)

    d.ellipse((0, 0, s, s), fill=(10, 20, 22, 255))
    for r in (508, 496, 430, 418, 300, 292, 170, 162, 64):
        ring(r, line)
    # a square meander between the two outer rims
    n = 72
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 0.5) / n
        for (ra, aa), (rb, ab) in (((440, a0), (486, a0)), ((486, a0), (486, a1)), ((486, a1), (452, a1)), ((452, a1), (452, a0 + (a1 - a0) * 0.45))):
            d.line((c + math.cos(aa) * ra * S, c + math.sin(aa) * ra * S, c + math.cos(ab) * rb * S, c + math.sin(ab) * rb * S), fill=dim, width=2 * S)
    # spokes and petals
    for i in range(24):
        a = 2 * math.pi * i / 24
        d.line((c + math.cos(a) * 170 * S, c + math.sin(a) * 170 * S, c + math.cos(a) * 292 * S, c + math.sin(a) * 292 * S), fill=line, width=2 * S)
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        px, py = c + math.cos(a) * 360 * S, c + math.sin(a) * 360 * S
        pr = 44 * S
        d.ellipse((px - pr, py - pr, px + pr, py + pr), outline=line, width=2 * S)
        d.ellipse((px - pr * 0.45, py - pr * 0.45, px + pr * 0.45, py + pr * 0.45), outline=dim, width=2 * S)
    for i in range(8):
        a = 2 * math.pi * i / 8
        d.line((c, c, c + math.cos(a) * 162 * S, c + math.sin(a) * 162 * S), fill=dim, width=2 * S)
        px, py = c + math.cos(a + math.pi / 8) * 112 * S, c + math.sin(a + math.pi / 8) * 112 * S
        d.ellipse((px - 20 * S, py - 20 * S, px + 20 * S, py + 20 * S), outline=line, width=2 * S)
    return im.resize((R * 2, R * 2), Image.LANCZOS)


def frame(size, fill_top, fill_bottom, border, inner, radius=0, notch=0):
    """A nine-slice frame: a filled body, a bright border and a thin inner line."""
    S = 4
    w = h = size * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    if notch:
        n = notch * S
        md.polygon([(n, 0), (w - n, 0), (w, n), (w, h - n), (w - n, h), (n, h), (0, h - n), (0, n)], fill=255)
    else:
        md.rounded_rectangle((0, 0, w - 1, h - 1), radius * S, fill=255)
    im.paste(vgrad((w, h), [(0, fill_top), (1, fill_bottom)]), (0, 0), mask)
    d = ImageDraw.Draw(im)
    b = 2 * S
    if notch:
        n = notch * S
        pts = [(n, b / 2), (w - n, b / 2), (w - b / 2, n), (w - b / 2, h - n), (w - n, h - b / 2), (n, h - b / 2), (b / 2, h - n), (b / 2, n), (n, b / 2)]
        d.line(pts, fill=border + (255,), width=b, joint="curve")
        g = 5 * S
        pts2 = [(n + g * 0.4, g), (w - n - g * 0.4, g), (w - g, n + g * 0.4), (w - g, h - n - g * 0.4), (w - n - g * 0.4, h - g), (n + g * 0.4, h - g), (g, h - n - g * 0.4), (g, n + g * 0.4), (n + g * 0.4, g)]
        d.line(pts2, fill=inner + (255,), width=S)
    else:
        d.rounded_rectangle((b / 2, b / 2, w - 1 - b / 2, h - 1 - b / 2), radius * S, outline=border + (255,), width=b)
        d.rounded_rectangle((4 * S, 4 * S, w - 1 - 4 * S, h - 1 - 4 * S), max(0, radius - 3) * S, outline=inner + (255,), width=S)
    return im.resize((size, size), Image.LANCZOS)


def bead(size=40):
    S = 4
    s = size * S
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse((3 * S, 3 * S, s - 3 * S, s - 3 * S), fill=255)
    im.paste(vgrad((s, s), [(0, JADE_HI), (0.5, JADE), (1, JADE_LO)]), (0, 0), mask)
    d = ImageDraw.Draw(im)
    d.ellipse((3 * S, 3 * S, s - 3 * S, s - 3 * S), outline=GOLD + (255,), width=2 * S)
    d.ellipse((s * 0.30, s * 0.22, s * 0.52, s * 0.40), fill=(240, 255, 246, 190))
    return im.resize((size, size), Image.LANCZOS)


def gem():
    """The ornament at the middle of the upper rule: a jade stone in a gold star."""
    W, H, S = 160, 64, 4
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = W * S // 2, H * S // 2
    for k, col in ((1.0, GOLD_LO), (0.86, GOLD), (0.6, GOLD_HI)):
        pts = []
        for i in range(8):
            a = math.pi * i / 4
            r = (30 if i % 2 == 0 else 13) * S * k
            rx = r * (2.4 if i % 4 == 0 and i % 8 != 2 and i % 8 != 6 else 1.0)
            pts.append((cx + math.cos(a) * rx, cy + math.sin(a) * r))
        d.polygon(pts, fill=col + (255,))
    b = bead(26).resize((26 * S, 26 * S), Image.LANCZOS)
    im.alpha_composite(b, (cx - b.width // 2, cy - b.height // 2))
    return im.resize((W, H), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    made = {
        "logo.png": logo(),
        "medallion.png": medallion(),
        "panel.png": frame(96, (22, 26, 30), (10, 12, 14), GOLD, GOLD_LO, notch=10),
        "button.png": frame(64, (34, 52, 58), (14, 24, 30), GOLD, (70, 96, 96), radius=5),
        "button_hot.png": frame(64, (58, 92, 92), (24, 44, 48), GOLD_HI, (120, 160, 150), radius=5),
        "button_down.png": frame(64, (16, 28, 32), (30, 50, 54), GOLD_LO, (60, 84, 84), radius=5),
        "field.png": frame(48, (6, 8, 9), (12, 15, 17), GOLD_LO, (40, 44, 44), radius=2),
        "bead.png": bead(),
        "gem.png": gem(),
    }
    for name, im in made.items():
        im.save(os.path.join(OUT, name), optimize=True)
        print(name, im.size, os.path.getsize(os.path.join(OUT, name)) // 1024, "KB")


if __name__ == "__main__":
    main()
