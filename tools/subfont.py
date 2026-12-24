"""Subtitle font: Cabin Condensed Bold 13 px, one-bit, as lists of solid rectangles (the subtitle engine draws each
letter as a few GPU rectangles: no picture in video memory, which this game fills completely).

Two versions: NORMAL for 320-wide screens and WIDE for 512-wide screens (cutscenes), where a pixel is 0.625 as wide
(the letters are drawn 1.6 x wider to keep their shape).

Glyph rows: 0..ROWS-1 from the line top; cap tops on row CAPTOP, baseline under row BASE.

    python tools/subfont.py [OUT.png]       preview (needs Pillow, no -I)
As a library: build(wide) -> (adv[95], rects[95] = [(x, y, w, h), ...]); width(text, wide); blob(wide) -> bytes
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf")
SIZE = 13
SS = 8              # supersampling
THR = 0.45          # ink threshold (share of a pixel covered)
CAPTOP = 1
ROWS = 14
XS = {False: 1.0, True: 1.6, 'title': 1.0}
# 'title': big serif capitals for the stage title cards burned into the movies (Gundam)
CFG = {False: (TTF, SIZE, ROWS, CAPTOP), True: (TTF, SIZE, ROWS, CAPTOP),
       'title': (os.path.join(HERE, "fonts", "DejaVuSerif-Bold.ttf"), 24, 26, 2)}
_cache = {}


def build(wide):
    if wide in _cache:
        return _cache[wide]
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    ttf, size, rows, captop = CFG[wide]
    f = ImageFont.truetype(ttf, size * SS)
    cap = f.getbbox("H")[1]
    xs = XS[wide]
    adv, rects = [], []
    for c in range(32, 127):
        ch = chr(c)
        a = round(f.getlength(ch) / SS * xs)
        if ch == " ":
            adv.append(a)
            rects.append([])
            continue
        pad = 3 * SS
        w = int(f.getlength(ch)) + 2 * pad
        im = Image.new("L", (w, rows * SS), 0)
        ImageDraw.Draw(im).text((pad, captop * SS - cap), ch, font=f, fill=255)
        # resample so that pen x 0 lands on a pixel edge: the pad is 3 px (unscaled) -> 3 * xs px
        W = round(w / SS * xs)
        m = np.asarray(im.resize((W, rows), Image.BOX), float) / 255 > THR
        off = round(3 * xs)
        rects.append([(x - off, y, rw, rh) for x, y, rw, rh in merge(m)])
        adv.append(a)
    _cache[wide] = (adv, rects)
    return adv, rects


def merge(m):
    """Cover the ink with rectangles: runs in each row, merged down while the run is the same."""
    out, open_ = [], {}
    for y in range(m.shape[0]):
        row, spans, x = m[y], [], 0
        while x < len(row):
            if row[x]:
                x0 = x
                while x < len(row) and row[x]:
                    x += 1
                spans.append((x0, x))
            else:
                x += 1
        new = {}
        for s in spans:
            new[s] = open_.pop(s) if s in open_ else [s[0], y, s[1] - s[0], 0]
            new[s][3] += 1
        out += open_.values()
        open_ = new
    out += open_.values()
    return [tuple(r) for r in sorted(out, key=lambda r: (r[1], r[0]))]


def width(text, wide):
    adv, _ = build(wide)
    return sum(adv[ord(c) - 32] if 32 <= ord(c) < 127 else adv[0] for c in text)


def count(text, wide):
    _, rects = build(wide)
    return sum(len(rects[ord(c) - 32]) for c in text if 32 <= ord(c) < 127)


def blob(wide):
    """adv[96] bytes, idx[96] u16 (first rect of each glyph; idx[95] = end), rects (x signed, y, w, h bytes)."""
    import struct
    adv, rects = build(wide)
    out = bytearray(adv + [0])
    idx, n = [], 0
    for r in rects:
        idx.append(n)
        n += len(r)
    idx.append(n)
    out += struct.pack("<96H", *idx)
    for r in rects:
        for x, y, w, h in r:
            assert -128 <= x < 128 and 0 < w < 256 and 0 < h < 256
            out += struct.pack("<bBBB", x, y, w, h)
    return bytes(out)


def preview(path, lines, wide):
    from PIL import Image, ImageDraw
    sw = 512 if wide else 320
    im = Image.new("RGB", (sw, 16 * len(lines) + 8), (40, 60, 90))
    d = ImageDraw.Draw(im)
    adv, rects = build(wide)
    for i, t in enumerate(lines):
        x = (sw - width(t, wide)) // 2
        y = 4 + 16 * i
        for c in t:
            k = ord(c) - 32 if 32 <= ord(c) < 127 else 0
            for rx, ry, rw, rh in rects[k]:
                d.rectangle((x + rx, y + ry, x + rx + rw - 1, y + ry + rh - 1), fill=(235, 235, 235))
            x += adv[k]
    im = im.resize((640, im.height * 2), Image.NEAREST)
    im.save(path)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get("TEMP", "."), "subfont.png")
    sample = ["Warrius Zero, commander of Earth's independent fleet,", "reporting. Humankind lost its war (99%)!",
              "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz", "0123456789 .,:;!?'\"-()/&%*+=<>@#$[]_~"]
    preview(out.replace(".png", "_wide.png"), sample, True)
    preview(out, sample, False)
    for w in (False, True):
        b = blob(w)
        print("wide" if w else "normal", len(b), "bytes,", sum(len(r) for r in build(w)[1]), "rectangles")
