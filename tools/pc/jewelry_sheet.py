"""Put the jeweller's approval renders on one sheet.

  blender -b --factory-startup --python tools/pc/build_shop_jewelry.py -- --preview <dir>
  python3 tools/pc/jewelry_sheet.py <dir> <sheet.png>

Rows: Lv 1, 8, 20. Columns: earring, necklace, pendant close-up, ring.
Each picture has its own framing (the pieces are not to scale).
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

SETS = [('Lv 1', 'Caravan Copper'), ('Lv 8', 'Silver Lotus'), ('Lv 20', 'Golden Phoenix')]
COLS = [('earring', 'Earring'), ('necklace', 'Necklace'), ('necklace_%d_pendant', 'Pendant (close)'), ('ring', 'Ring')]
CELL = 360
LEFT = 230
TOP = 70


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def main(src, out):
    W = LEFT + CELL * len(COLS) + 20
    H = TOP + CELL * len(SETS) + 20
    sheet = Image.new('RGB', (W, H), (24, 21, 18))
    d = ImageDraw.Draw(sheet)
    gold = (238, 206, 130)
    for c, (_, label) in enumerate(COLS):
        d.text((LEFT + c * CELL + CELL // 2, TOP // 2), label, fill=gold, font=font(26), anchor='mm')
    for r, (lv, name) in enumerate(SETS):
        y = TOP + r * CELL
        d.text((LEFT - 20, y + CELL // 2 - 18), lv, fill=gold, font=font(30), anchor='rm')
        d.text((LEFT - 20, y + CELL // 2 + 18), name, fill=(220, 210, 190), font=font(22), anchor='rm')
        for c, (pat, _) in enumerate(COLS):
            fn = (pat % (r + 1)) if '%d' in pat else '%s_%d' % (pat, r + 1)
            im = Image.open(os.path.join(src, fn + '.png')).convert('RGB').resize((CELL - 12, CELL - 12), Image.LANCZOS)
            sheet.paste(im, (LEFT + c * CELL + 6, y + 6))
    sheet.save(out)
    print('SHEET', out, sheet.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
