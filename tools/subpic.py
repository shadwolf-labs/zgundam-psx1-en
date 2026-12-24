"""Redraw the game's text pictures (TIM, 4-bit) with English lines.

The Japanese text pictures are sheets of rows (14 px per row in the launch-scene subtitles, I\\SORTIE*.BIN):
palette 0 = white letters, 1 = dark outline, 2 = transparent. The game cuts each line out by its row, so the
English for a row is drawn centred in the same row band. Letters are rendered from a TrueType font, made
1-bit, and get a 1-pixel outline all round (as the original letters).

  python tools/subpic.py demo OUT.png        try the fonts on a few lines (enlarged preview)

As a library:
  tim = Tim(bytes)               # parses one TIM (4-bit with palette)
  draw_rows(tim, rows, band=14)  # rows = {row number: "English"}; erases and redraws those rows
  tim.bytes()                    # the TIM again, same size
"""
import os
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
WHITE, OUTLINE, CLEAR = 0, 1, 2


class Tim:
    def __init__(self, data):
        self.data = bytearray(data)
        assert data[:4] == b"\x10\0\0\0" and data[4] == 8, "4-bit TIM with palette expected"
        q = 8 + struct.unpack_from("<I", data, 8)[0]
        self.pix = q + 12
        _, self.x, self.y, w, self.h = struct.unpack_from("<I4H", data, q)
        self.w = w * 4

    def get(self, x, y):
        b = self.data[self.pix + y * self.w // 2 + x // 2]
        return (b >> (4 * (x & 1))) & 15

    def set(self, x, y, v):
        i = self.pix + y * self.w // 2 + x // 2
        b = self.data[i]
        self.data[i] = (b & 0xF0) | v if x & 1 == 0 else (b & 0x0F) | v << 4

    def bytes(self):
        return bytes(self.data)


def font(name="DejaVuSans-Bold.ttf", size=10):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


# Hand-drawn digits for the small 1-bit launch text: at 10 px the font's 8 reads as "B" (user review 2026-12-07).
DIGITS = {
    "0": ".###.|##.##|##.##|##.##|##.##|##.##|.###.", "1": ".##..|###..|.##..|.##..|.##..|.##..|####.",
    "2": ".###.|##.##|...##|..##.|.##..|##...|#####", "3": "####.|...##|...##|.###.|...##|...##|####.",
    "4": "...##|..###|.#.##|#..##|#####|...##|...##", "5": "#####|##...|####.|...##|...##|##.##|.###.",
    "6": ".###.|##...|####.|##.##|##.##|##.##|.###.", "7": "#####|...##|...##|..##.|..##.|.##..|.##..",
    "8": ".###.|##.##|##.##|.###.|##.##|##.##|.###.", "9": ".###.|##.##|##.##|##.##|.####|...##|.###.",
}


def render(text, fnt, thresh=110, spacing=0, pixel_digits=None):
    """1-bit letter mask (list of rows of 0/1) for one line, cropped to its ink width (height = font box).
    pixel_digits: draw 0-9 from DIGITS (default: on for fonts of 12 px or less)."""
    if pixel_digits is None:
        pixel_digits = fnt.size <= 12
    asc, desc = fnt.getmetrics()
    w = int(fnt.getlength(text)) + 4 + spacing * len(text) + 2 * len(text)
    im = Image.new("L", (w, asc + desc + 2), 0)
    d = ImageDraw.Draw(im)
    if pixel_digits and any(c in DIGITS for c in text):
        cap = fnt.getbbox("H")[1] + 1          # top row of capitals in this image
        x = 1.0
        for ch in text:
            if ch in DIGITS:
                for yy, row in enumerate(DIGITS[ch].split("|")):
                    for xx, c in enumerate(row):
                        if c == "#":
                            im.putpixel((round(x) + xx, cap + yy), 255)
                x += 6 + spacing
            else:
                d.text((round(x), 1), ch, fill=255, font=fnt)
                x += fnt.getlength(ch) + spacing
    elif spacing:
        x = 1
        for ch in text:
            d.text((x, 1), ch, fill=255, font=fnt)
            x += fnt.getlength(ch) + spacing
    else:
        d.text((1, 1), text, fill=255, font=fnt)
    px = im.load()
    rows = [[1 if px[x, y] >= thresh else 0 for x in range(w)] for y in range(im.height)]
    cols = [x for x in range(w) if any(r[x] for r in rows)]
    if not cols:
        return [[0]], 0
    x0, x1 = cols[0], cols[-1] + 1
    return [r[x0:x1] for r in rows], x1 - x0


def outline_mask(mask):
    h, w = len(mask), len(mask[0])
    out = [[0] * (w + 2) for _ in range(h + 2)]
    for y in range(h):
        for x in range(w):
            if mask[y][x]:
                for dy in (0, 1, 2):
                    for dx in (0, 1, 2):
                        out[y + dy][x + dx] = max(out[y + dy][x + dx], 1)
    for y in range(h):
        for x in range(w):
            if mask[y][x]:
                out[y + 1][x + 1] = 2
    return out   # 0 clear, 1 outline, 2 letter


def draw_line(tim, text, top, band, fnt, baseline=None, **kw):
    """Erase rows top..top+band-1 and draw text centred in them."""
    for y in range(top, min(top + band, tim.h)):
        for x in range(tim.w):
            tim.set(x, y, CLEAR)
    if not text:
        return 0
    mask, width = render(text, fnt, **kw)
    o = outline_mask(mask)
    asc = fnt.getmetrics()[0]
    # place the letters so that capitals sit in the band like the Japanese (ink rows top+1 .. top+band-1)
    ink = [y for y, r in enumerate(o) if any(r)]
    y0 = top + (band - (ink[-1] - ink[0] + 1)) // 2 - ink[0] if baseline is None else top + baseline - asc - 2
    x0 = (tim.w - len(o[0])) // 2
    if len(o[0]) > tim.w:
        raise ValueError(f"line too wide ({len(o[0])} > {tim.w} px): {text}")
    for y, r in enumerate(o):
        for x, v in enumerate(r):
            yy = y0 + y
            if v and top <= yy < top + band:
                tim.set(x0 + x, yy, WHITE if v == 2 else OUTLINE)
    return len(o[0])


def draw_rows(tim, rows, band=14, fnt=None, **kw):
    fnt = fnt or font()
    return {r: draw_line(tim, t, r * band, band, fnt, **kw) for r, t in rows.items()}


def preview(tim, scale=3):
    pal = {WHITE: (255, 255, 255), OUTLINE: (40, 40, 40), CLEAR: (40, 90, 140)}
    im = Image.new("RGB", (tim.w, tim.h))
    im.putdata([pal.get(tim.get(x, y), (255, 0, 255)) for y in range(tim.h) for x in range(tim.w)])
    return im.resize((tim.w * scale, tim.h * scale), Image.NEAREST)


if __name__ == "__main__":
    if sys.argv[1] == "demo":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import paths
        raw = open(os.path.join(paths.DISCDIR, "I", "SORTIEG1.BIN"), "rb").read()
        lines = ["Checking your brainwave sync", "with the YF-21...",
                 "Link rate now 82%. Unison status: A-plus.", "His mind, with its Zentradi blood,"]
        sheets = []
        for name, size, sp in (("DejaVuSans-Bold.ttf", 10, 0), ("DejaVuSans-Bold.ttf", 11, 0),
                               ("CabinCondensed-Bold.ttf", 12, 0), ("CabinCondensed-Bold.ttf", 13, 0)):
            t = Tim(raw[8:])
            for i, s in enumerate(lines):
                try:
                    print(name, size, draw_line(t, s, i * 14, 14, font(name, size), spacing=sp), "px:", s)
                except ValueError as e:
                    print(name, size, e)
            sheets.append(preview(t).crop((0, 0, 256 * 3, 14 * 6 * 3)))
        out = Image.new("RGB", (256 * 3, 14 * 6 * 3 * len(sheets)))
        for i, s in enumerate(sheets):
            out.paste(s, (0, i * 14 * 6 * 3))
        out.save(sys.argv[2])


# ---- story-scene sheets (H0/T04-T27): rows of 24 px, left-aligned, anti-aliased letters with a dark edge.
# Palette: 0 = white, 1..14 = grey ramp dark -> light, 15 = transparent.
STORY_LUM = [248, 8, 32, 48, 64, 80, 104, 128, 136, 160, 176, 184, 200, 208, 232]


def story_line(tim, text, top, fnt, pitch=24, x0=2, edge=0.55):
    from PIL import ImageFilter
    for y in range(top, min(top + pitch, tim.h)):
        for x in range(tim.w):
            tim.set(x, y, 15)
    if not text:
        return 0
    w = int(fnt.getlength(text)) + 8
    im = Image.new("L", (w, pitch), 0)
    asc, desc = fnt.getmetrics()
    ImageDraw.Draw(im).text((2, (pitch - asc - desc) // 2 + 1), text, fill=255, font=fnt)
    ol = im.filter(ImageFilter.MaxFilter(3))
    a, o = im.load(), ol.load()
    used = 0
    for y in range(pitch):
        for x in range(w):
            t, e = a[x, y] / 255, o[x, y] / 255
            alpha = max(t, e * edge)
            if alpha < 0.2:
                continue
            lum = t * 248 + (1 - t) * 8
            idx = min(range(15), key=lambda i: abs(STORY_LUM[i] - lum))
            X = x0 + x - 2
            if X >= tim.w:
                raise ValueError(f"line too wide: {text}")
            tim.set(X, top + y, idx)
            used = max(used, X + 1)
    return used


def story_preview(tim, scale=2):
    pal = [(v, v, v) for v in STORY_LUM] + [(30, 60, 110)]
    im = Image.new("RGB", (tim.w, tim.h))
    im.putdata([pal[tim.get(x, y)] for y in range(tim.h) for x in range(tim.w)])
    return im.resize((tim.w * scale, tim.h * scale), Image.NEAREST)
