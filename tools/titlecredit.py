r"""'Translation by shadwolf-labs' in the title background (\BIN\00\OPTTEX01.BIN, first picture: 256 x 224 8-bit, drawn from the left edge), at the
top: below, the menu and its copyright line take all the room. Logo and copyright are separate pictures and stay as they are.
  python -X utf8 tools/titlecredit.py OUT.png     preview      (needs Pillow: no -I)
"""
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz
import paths
from PIL import Image, ImageDraw, ImageFont

PICTURE = '/BIN/00/OPTTEX01.BIN'
TEXT, SIZE, BASE = "Translation by shadwolf-labs", 13, 12     # BASE: line the letters stand on (on screen: + 16)


def picture(preview=None):
    raw = open(os.path.join(paths.ROOT, 'work', 'disc', *PICTURE.split('/')), 'rb').read()
    u = bytearray(lz.unpack(raw)[0])
    p = 0x40 + 8
    n = struct.unpack_from('<I', u, p)[0]
    pal = [((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3) for v in struct.unpack_from('<256H', u, p + 12)]
    p += n
    assert struct.unpack_from('<4H', u, p + 4) == (512, 256, 128, 256)
    d = p + 12
    f = ImageFont.truetype(os.path.join(paths.ROOT, 'tools', 'fonts', 'CabinCondensed-Bold.ttf'), SIZE)
    m = Image.new('L', (256, 256), 0)
    ImageDraw.Draw(m).text((160, BASE), TEXT, fill=255, font=f, anchor='ms')
    e = Image.new('L', (256, 256), 0)
    ImageDraw.Draw(e).text((160, BASE), TEXT, fill=255, font=f, anchor='ms', stroke_width=1, stroke_fill=255)
    near = lambda c: min(range(1, 256), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))
    cache = {}
    x0, y0, x1, y1 = e.getbbox()
    for y in range(y0, y1):
        for x in range(x0, x1):
            a, b = m.getpixel((x, y)), e.getpixel((x, y))
            if b > 100:
                k = round(a / 255 * 4)
                if k not in cache:
                    cache[k] = near((12 + 50 * k,) * 3)
                u[d + y * 256 + x] = cache[k]
    out = lz.pack(bytes(u))
    assert len(out) <= (len(raw) + 2047) // 2048 * 2048, 'title picture too big: %d' % len(out)
    if preview:
        im = Image.new('RGB', (256, 256))
        im.putdata([pal[c] for c in u[d:d + 65536]])
        im.resize((1024, 1024), 0).save(preview)
        print((x0, y0, x1, y1), len(raw), len(out))
    return {PICTURE: out}


if __name__ == '__main__':
    picture(sys.argv[1])
