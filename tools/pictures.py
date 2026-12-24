r"""All pictures with Japanese (or misspelt) text -> English.  files(disc) -> {disc path: new file}
  python -X utf8 tools/pictures.py      writes previews to work/pic/   (needs Pillow: no -I)"""
import glob, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jd, paths, zim
from zsubs import tokens, emit, CHUNK
from PIL import Image, ImageDraw, ImageFont

ARIAL = r'C:\Windows\Fonts\ariali.ttf'          # only used here, to draw pictures
CABIN = os.path.join(paths.ROOT, 'tools', 'fonts', 'CabinCondensed-Bold.ttf')
# official English episode titles
TITLES = {1: {'0A': 'The Black Gundam', '0B': 'A Sign of Zeta', '01': 'Escape from Side One', '02': 'The Dark Side of the Moon',
              '03': 'The Winds of Jaburo', '04': 'Amuro Flies Again', '05': 'Hong Kong City', '06': 'Moon Attack', '07': 'Counterattack',
              '08': 'Crisis at Side Two', '09': 'Forever Four', '10': 'The Day of Dakar', '11': 'The Gate of Zedan', '12': 'Casualties of War'},
          2: {'1': 'Departure', '2': 'The Winds of Jaburo', '3': 'Amuro Flies Again', '4': 'Moon Attack', '5': 'The Messenger from Axis',
              '6': 'Storm over Kilimanjaro', '7': 'Coming from the Heavens', '8': 'Riders in the Skies'}}
# (x, y, width, text) of the words in the menu pictures; the cells are the game's own
ITEM12 = [(103, 0, 112, 'CARD CHECK...'), (39, 48, 164, 'CARD: PLEASE SELECT'), (88, 64, 130, 'CARD NOT FOUND'),
          (80, 96, 152, 'NOT ENOUGH SPACE'), (130, 112, 58, 'LOADING'), (194, 112, 60, 'SAVING'), (103, 128, 74, 'ACCESSING'),
          (4, 144, 250, 'NO Z GUNDAM FILE'), (88, 160, 144, 'SAVE FAILED'), (0, 176, 143, 'LOAD FAILED'), (73, 224, 78, 'FORMAT'), (168, 240, 60, ''), (170, 240, 49, 'MEMORY'), (147, 192, 66, 'KAMILLE')]
ITEM13 = [(0, 32, 56, 'ASCEND'), (56, 32, 56, 'DESCEND'), (112, 32, 56, 'FORWARD'), (168, 32, 56, 'TURN L'), (0, 48, 64, 'COMMAND'),
          (64, 48, 72, 'WEAPON'), (136, 48, 80, 'EVADE/GUARD'), (176, 96, 56, 'TURN R'), (160, 112, 56, 'REVERSE'),
          (0, 144, 178, 'CARD NOT FORMATTED'), (0, 160, 178, 'FORMAT FAILED'), (0, 176, 158, 'IS THIS OK?'), (164, 176, 32, 'YES'), (200, 176, 50, 'NO'),
          (0, 192, 40, 'ATTACK'), (208, 192, 40, 'MORPH'), (0, 208, 250, 'PUSH BOTH STICKS FULLY IN EVERY'),
          (0, 224, 250, 'DIRECTION, THEN LET GO AND'), (0, 240, 174, 'PRESS THE # BUTTON.'), (176, 240, 72, 'VERNIER')]
ITEM14 = [(144, 64, 30, 'YES'), (174, 64, 46, 'NO'), (0, 80, 122, 'OVERWRITE?')]
RADAR = [((104, 10, 164, 28), 'SPEED'), ((4, 36, 68, 54), 'VERNIER'), ((202, 40, 242, 58), 'TURN'), ((3, 100, 62, 117), 'LOCK-ON'),
         ((198, 101, 250, 119), 'ATTACK'), ((110, 134, 150, 152), 'ARMOR')]
CREDIT = 'Translation by shadwolf-labs'


def tim(b):
    """-> mode, picture offset, (x, y, w, h)"""
    fl = struct.unpack_from('<I', b, 4)[0]; o = 8
    if fl & 8: o += struct.unpack_from('<I', b, o)[0]
    return fl & 7, o + 12, struct.unpack_from('<4H', b, o + 4)


def get4(b): m, o, r = tim(b); return bytearray(v for c in b[o:o + r[2] * r[3] * 2] for v in (c & 15, c >> 4))
def put4(b, px): m, o, r = tim(b); return b[:o] + bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2)) + b[o + len(px) // 2:]


def word(t, w, size=14.4):
    """text as brightness picture w x 16, capitals 11 lines high on line 13, like the game's own; squeezed if too wide"""
    k = 6; f = ImageFont.truetype(ARIAL, round(size * k))
    ln = f.getlength(t.replace('#', 'O')) / k; sx = min(.96, (w - 3) / ln); assert sx > .62, (t, w, sx)
    im = Image.new('L', (int(ln * k) + 8 * k, 16 * k), 0); d = ImageDraw.Draw(im); x = 2 * k
    for part in t.replace('#', '\0#\0').split('\0'):
        if part == '#':                                   # the round button
            r = 5 * k; cx, cy = x + r + k, 8.5 * k; d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=round(1.4 * k)); x += 2 * r + 2 * k
        elif part: d.text((x, 13.4 * k), part, fill=255, font=f, anchor='ls', stroke_width=2, stroke_fill=255); x += f.getlength(part)
    im = im.resize((round(im.width * sx / k), 16), Image.LANCZOS)
    return im.crop((1, 0, 1 + w, 16))


def shade(v, steps): return round(min(1, v / 255 * 1.15) * steps) * 14 // steps


def words4(b, cells, steps=14):
    px = get4(b)
    for x, y, w, t in cells:
        im = word(t, w) if t else Image.new('L', (w, 16), 0)
        for yy in range(16):
            for xx in range(w):
                v = im.getpixel((xx, yy)); px[(y + yy) * 256 + x + xx] = shade(v, steps)
    return put4(b, px)


def radar(b, steps=14):
    px = get4(b); bg = max(set(px[256 * 60:256 * 61]), key=px[256 * 60:256 * 61].count)
    f = lambda s: ImageFont.truetype(ARIAL, s)
    for (x0, y0, x1, y1), t in RADAR:
        im = word(t, x1 - x0, 13); keep = {}
        for y in range(y0, y1):
            for x in range(x0, x1): px[y * 256 + x] = bg
        for yy in range(16):
            for xx in range(x1 - x0):
                v = shade(im.getpixel((xx, yy)), steps)
                if v > bg: px[(y0 + yy) * 256 + x0 + xx] = v
    return put4(b, px)


TITLEFONT = r'C:\Windows\Fonts\arialbi.ttf'


def title(b, t):
    m, o, (x, y, w, h) = tim(b); assert (m, w, h) == (2, 512, 180)
    bg = struct.unpack_from('<H', b, o)[0]; k = 4
    f = ImageFont.truetype(TITLEFONT, 27 * k); ln = f.getlength(t) / k; sx = min(1.45, 440 / ln)
    L = Image.new('L', (int(ln * k) + 20 * k, 60 * k), 0); ImageDraw.Draw(L).text((8 * k, 42 * k), t, fill=255, font=f, anchor='ls')
    L = L.resize((round(L.width * sx / k), 60), Image.LANCZOS)
    full = Image.new('L', (512, 180), 0); full.paste(L, ((512 - L.width) // 2, 58))
    c = lambda v: ((v & 31), (v >> 5 & 31), (v >> 10 & 31)); B = c(bg)
    px = full.load(); out = bytearray(b)
    sh = lambda x, y: max(px[x - i, y - j] for i, j in ((4, 3), (3, 2), (2, 2), (1, 1), (4, 2))) if x > 4 and y > 3 else 0
    for yy in range(h):
        for xx in range(w):
            a, s = px[xx, yy] / 255, sh(xx, yy) / 255
            q = [round((v * (1 - s) + 1 * s) * (1 - a) + 31 * a) for v in B]
            struct.pack_into('<H', out, o + 2 * (yy * w + xx), q[0] | q[1] << 5 | q[2] << 10 | (bg & 0x8000))
    return bytes(out)


def ramp(b):
    """palette of a 4-bit picture -> [palette number for brightness 0..15] by its brightest channel"""
    n = struct.unpack_from('<16H', b, 20); br = [max(v & 31, v >> 5 & 31, v >> 10 & 31) for v in n]; top = max(br)
    c = get4(b); used = sorted(set(c)); bg = max(used, key=c.count)      # the paper = the commonest colour
    return [bg] + [min(used, key=lambda i: abs(br[i] - top * k / 15)) for k in range(1, 16)]


SERIF = lambda: ImageFont.truetype(r'C:\Windows\Fonts\timesbd.ttf', 14 * 4)
swidth = lambda t: round(SERIF().getlength(t.strip()) / 4) + 2


def pieces(ov):
    """ED.OLP (unpacked): the credits are cut into pieces: 16 bytes each: x, y in video memory, width, height ...; then 8 bytes each:
    piece, row, column (16 dots), 0.  -> (offset of the pieces, offset of the rows, {(page, line): [piece ...] from left to right}, {piece: row entry})"""
    P = ov.index(struct.pack('<4H', 512, 0, 32, 16)); R = ov.index(struct.pack('<8h', 0, 5, 5, 0, 1, 5, 20, 0)); L = {}; rec = {}
    for i in range(R, len(ov), 8):
        k, row, col, z = struct.unpack_from('<4h', ov, i)
        if z == -1 or k < 0: break
        rec[k] = i
    for k in range((R - P) // 16):
        x, y, w, h = struct.unpack_from('<4H', ov, P + 16 * k)
        if h and k in rec: L.setdefault(((x - 512) // 64 + 8 * (y >= 256), y % 256 // 16), []).append((x, k))
    return P, R, {a: [k for x, k in sorted(v)] for a, v in L.items()}, rec


def staffplan(page):
    """{line: [(left edge in the page, width of the piece, column on screen, text)]}; names start at one column, as the long ones of the original"""
    r = {}
    for l, t in page.items():
        if isinstance(t, str): r[l] = [(64, 128, 11, t)]; continue
        q = []
        if t[0]: q.append((0, (swidth(t[0]) + 3) // 4 * 4, 5 + (len(t[0]) - len(t[0].lstrip())) // 3, t[0]))
        if t[1]: w = (swidth(t[1]) + 3) // 4 * 4; q.append((256 - w, w, min(20, (480 - w) // 16), t[1]))
        assert sum(x[1] for x in q) <= 256 and (len(q) < 2 or q[0][2] * 16 + q[0][1] <= q[1][2] * 16), t
        r[l] = q
    return r


def staffprogram(ov):
    """the credits program with the pieces cut to fit the English lines"""
    from credits_text import PAGES
    b = bytearray(ov); P, R, L, rec = pieces(ov)
    for p, g in PAGES.items():
        for l, q in staffplan(g).items():
            assert len(L[p, l]) == len(q), (p, l)
            for k, (x, w, col, t) in zip(L[p, l], q):
                struct.pack_into('<H', b, P + 16 * k, 512 + p % 8 * 64 + x // 4); struct.pack_into('<H', b, P + 16 * k + 4, w); struct.pack_into('<h', b, rec[k] + 4, col)
    return bytes(b)


def staff(b, page, steps):
    """one page of the staff credits"""
    px = get4(b); R = ramp(b); f = SERIF()
    for r, q in staffplan(page).items():
        for i in range(256 * 16): px[r * 4096 + i] = R[0]
        for x, w, col, t in q:
            t = t.strip(); im = Image.new('L', (w * 4, 64), 0); ln = f.getlength(t)
            ImageDraw.Draw(im).text(((w * 4 - ln) / 2 if t[0] == '-' else 4, 50), t, fill=255, font=f, anchor='ls'); im = im.resize((w, 16), Image.LANCZOS)
            for yy in range(16):
                for xx in range(w): px[(r * 16 + yy) * 256 + x + xx] = R[shade(im.getpixel((xx, yy)), steps) * 15 // 14]
    return put4(b, px)


# misspelt names on the briefing map: (picture, line, first and last dot column of the word, correct name)
MAP = [(2, 1, 76, 162, 'AUDHUMLA'), (2, 1, 171, 230, 'JABURO'), (2, 2, 188, 253, 'GARUDA'), (2, 6, 4, 57, 'SUDORI'), (2, 11, 133, 241, 'VON BRAUN'),
       (2, 12, 2, 120, 'KILIMANJARO'), (2, 12, 131, 182, 'GRYPS'), (2, 13, 61, 245, 'THE GATE OF ZEDAN'), (3, 5, 148, 228, 'KAI SHIDEN'), (3, 6, 157, 253, 'UNKNOWN')]


def mapnames(b, pic, steps):
    """the letters stand on a filled box (colour 15); box and underline stay"""
    px = get4(b); R = [15] + ramp(b)[1:]
    for p, line, x0, x1, t in MAP:
        if p != pic: continue
        im = word(t, x1 - x0, 12.2); bb = im.point(lambda v: 255 * (v > 60)).getbbox(); up = line * 16 + 12 - bb[3] - (line == 5 and p == 3)
        for y in range(line * 16 + 1, line * 16 + 13):
            for x in range(x0, x1):
                yy = y - up; v = im.getpixel((x - x0, yy)) if 0 <= yy < im.height else 0
                if y < line * 16 + 12 + (line != 5): px[y * 256 + x] = R[shade(v, steps) * 15 // 14]
    return put4(b, px)


# mobile suit data (disc 2 MS viewer): picture: [(line, first character, corrected text)]; every letter is copied from these pictures
DATA = {'BAU': [(0, 7, 'A')], 'GAP': [(6, 16, ' ')], 'PSY': [(0, 11, ('PSY', 0, 10, 8)), (0, 10, 'H')], 'RIC': [(6, 9, 'LA')],
        'QUB': [(7, 10, ('QUB', 7, 11, 5)), (7, 8, 'FU')]}         # a tuple = a run of letters moved as one piece: picture, line, character, how many
LETTERS = {}                                      # character: (picture, line, character number)
for _p, _l, _k, _t in (('RIC', 0, 0, 'NAME: RICK-DIAS'), ('RIC', 1, 0, 'CODE:'), ('RIC', 2, 0, 'HEIGHT:'), ('RIC', 4, 0, 'GENERATER:'), ('RIC', 6, 8, 'CREY BAZOOKA'),
                       ('RIC', 8, 8, 'BEAM PISTOL'), ('QUB', 0, 6, 'QUBELEY'), ('HAM', 6, 8, 'F-RIFLE'), ('QUB', 1, 0, 'CODE:'), ('QUB', 7, 8, 'PHANNEL')):
    for _i, _c in enumerate(_t): LETTERS.setdefault(_c, (_p, _l, _k + _i))


def msdata(name, unpacked):
    """unpacked(picture name) -> TIM bytes"""
    def raster(b): cl = struct.unpack_from('<I', b, 8)[0]; w, h = struct.unpack_from('<2H', b, 8 + cl + 8); return 8 + cl + 12, w * 2, h
    def rows(n):                                  # top line of every text line
        b = unpacked(n); o, w, h = raster(b); ink = [any(b[o + y * w + x] not in (b[o + 3 * w + 3],) for x in range(4, w // 2)) for y in range(2, h - 2)]
        return [y + 2 for y in range(1, len(ink)) if ink[y] and not ink[y - 1]]
    def dots(b, y0, k):                           # the slanted cell of character k: dot positions (4-bit)
        for r in range(-1, 13):
            x = 10 + round(k * 8 + (10 - r) * .2)
            for i in range(8): yield (y0 + r, x + i)
    b = bytearray(unpacked(name)); o, w, h = raster(b); R = rows(name)
    get = lambda q, y, x: q[raster(q)[0] + y * raster(q)[1] + x // 2] >> (4 * (x & 1)) & 15
    def put(y, x, v): i = o + y * w + x // 2; b[i] = b[i] & (0xF0 if x & 1 == 0 else 0x0F) | v << (4 * (x & 1))
    org = bytes(b)
    for l, k, t in [(4, 7, 'O')] + DATA.get(name, []):
        if isinstance(t, tuple):
            for y, x in [(R[l] + r, 10 + round((10 - r) * .2) + 8 * k + v) for r in range(-1, 13) for v in range(8 * t[3])]: put(y, x, get(org, y, x + 8 * (t[2] - k)))
            continue
        for i, c in enumerate(t):
            if c == ' ':
                for y, x in dots(b, R[l], k + i):
                    put(y, x, get(org, 5, 5)); (y > R[l] + 4) and put(y, x - 1, get(org, 5, 5))
                continue
            sn, sl, sk = (name, 1, 1) if c == 'O' else LETTERS[c]; q = org if sn == name else unpacked(sn)
            for (y, x), (yy, xx) in zip(dots(b, R[l], k + i), dots(q, (R if sn == name else rows(sn))[sl], sk)): put(y, x, get(q, yy, xx))
    return bytes(b)


def mslist(b, steps=14):
    """names in the list of the MS viewer (disc 2): PSYCO -> PSYCHO, BOUND -> BAUND, with the picture's own letters"""
    px = get4(b); q = bytes(px); cut = lambda r, x: x - round((r - 3) * .3)
    for r in range(1, 15):
        a = cut(r, 128 + 42)                      # before the O of PSYCO: the rest moves 9 dots, an H from HYAKU-SHIKI goes in
        for x in range(a + 9, 254): px[r * 256 + x] = q[r * 256 + x - 9]
        for i in range(9): px[r * 256 + a + i] = q[(96 + r) * 256 + cut(r, 5) + i]
        a = 13 if r < 7 else 12 if r < 10 else 11 # the O of BOUND: the first A of MARASAI
        for i in range(9 if r == 6 else 10): px[(48 + r) * 256 + 128 + a + i] = q[(64 + r) * 256 + a + i] if i or r > 7 else 0
    if steps < 14: px[:] = type(px)(0 if v == 1 else v for v in px)    # nearly black dots go: it must not pack bigger than the original
    return put4(b, px)


def credit():
    """our line, 256 x 16 dots, 4 bit; it is part of the title program (zsubs CREDIT): the picture file has no room"""
    k = 6; f = ImageFont.truetype(CABIN, 13 * k); ln = f.getlength(CREDIT) / k
    im = Image.new('L', (int((ln + 8) * k), 16 * k), 0); ImageDraw.Draw(im).text((4 * k, 12 * k), CREDIT, fill=255, font=f, anchor='ls')
    im = im.resize((round(im.width / k * 1.6), 16), Image.LANCZOS); assert im.width <= 256, im.width
    x0 = (256 - im.width) // 2; px = bytearray(4096)
    for y in range(16):
        for x in range(im.width): px[y * 256 + x0 + x] = min(15, round(im.getpixel((x, y)) / 255 * 21))
    return bytes(px[i] | px[i + 1] << 4 for i in range(0, 4096, 2))


def packit(u): return emit([t for a in range(0, len(u), CHUNK) for t in tokens((u, a, min(a + CHUNK, len(u))))])


def repack(raw, change, fixed=True):
    """JOIN file, {item: function(unpacked, shading steps) -> unpacked} -> new file. fixed: the items keep their places (the programs
    know them by address), so a picture must not pack bigger than the original: fewer shading steps until it fits"""
    it = jd.items(raw)
    for i, fn in change.items():
        pk = it[i][:1] == b'\xfa'; u = zim.unpack(it[i], 0) if pk else it[i]
        for steps in (14, 7, 5, 4, 3):
            new = fn(u, steps); assert len(new) == len(u)
            n = packit(new) if pk else new; n += bytes(-len(n) % 4)
            if len(n) <= len(it[i]) or not fixed: break
        else: raise ValueError('item %d: %d > %d' % (i, len(n), len(it[i])))
        if pk: assert zim.unpack(n, 0) == new
        it[i] = n.ljust(len(it[i]), b'\0') if fixed else n
    r = jd.join(it); assert not fixed or len(r) == len(raw) and [len(x) for x in jd.items(r)] == [len(x) for x in jd.items(raw)]
    return r


def job(x): d, rel, kind = x; return '/' + rel, make(d, rel, kind)


def data(d, rel, raw):
    un = lambda n: zim.unpack(open(os.path.join(paths.ROOT, 'work', 'disc%d' % d, 'TITLE', 'MSV_DAT', 'DAT_%s.ZIM' % n), 'rb').read(), 0)
    new = msdata(rel[-7:-4], un); n = packit(new); assert zim.unpack(n, 0) == new and (len(n) + 2047) // 2048 <= (len(raw) + 2047) // 2048, rel
    return n


def make(d, rel, kind):
    raw = open(os.path.join(paths.ROOT, 'work', 'disc%d' % d, *rel.split('/')), 'rb').read()
    n = os.path.basename(rel)
    if kind == 'title': return repack(raw, {1: lambda u, q: title(u, TITLES[d][n[1:-3]])}, False)
    if kind == 'menu': return repack(raw, {12: lambda u, q: words4(u, ITEM12, q), 13: lambda u, q: words4(u, ITEM13, q), 14: lambda u, q: words4(u, ITEM14, q), **({11: lambda u, q: mslist(u, q)} if d == 2 else {})})
    if kind == 'data': return data(d, rel, raw)
    if kind == 'map': return repack(raw, {2: lambda u, q: mapnames(u, 2, q), 3: lambda u, q: mapnames(u, 3, q)})
    if kind == 'staff':
        from credits_text import PAGES
        return repack(raw, {i: (lambda u, q, g=g: staff(u, g, q)) for i, g in PAGES.items()})
    if kind == 'radar': return repack(raw, {8: radar})


def jobs(d):
    r = [(d, 'STORY/%sA/T%s.JD' % (k, k) if k[0] != '0' or k[1].isdigit() else 'STORY/%s/T%s.JD' % (k, k), 'title') for k in TITLES[d]]
    for f in sorted(glob.glob(os.path.join(paths.ROOT, 'work', 'disc%d' % d, 'STORY', '*', '*.JD'))):
        n = os.path.basename(f)
        if n == 'END_T.JD': r.append((d, 'STORY/%s/%s' % (f.replace('\\', '/').split('/')[-2], n), 'staff'))
        if n[0] == 'B' and n.endswith('T.JD'): r.append((d, 'STORY/%s/%s' % (f.replace('\\', '/').split('/')[-2], n), 'map'))
    if d == 2: r += [(d, 'TITLE/MSV_DAT/' + os.path.basename(f), 'data') for f in sorted(glob.glob(os.path.join(paths.ROOT, 'work', 'disc2', 'TITLE', 'MSV_DAT', '*.ZIM')))]
    return r + [(d, 'TITLE/TITLE_%s.JD' % ('KT' if d == 1 else 'CT'), 'menu'), (d, 'VS/PREP/VP_T.JD', 'radar')]


def files(d):
    from multiprocessing import Pool
    import hashlib
    js, same = jobs(d), {}
    for x in js:                                  # identical files are made once
        k = (x[2], hashlib.sha1(open(os.path.join(paths.ROOT, 'work', 'disc%d' % d, *x[1].split('/')), 'rb').read()).digest() if x[2] == 'map' else x[1])
        same.setdefault(k, []).append(x)
    with Pool(6) as p: r = dict(p.map(job, [v[0] for v in same.values()], 1))
    return {'/' + x[1]: r['/' + v[0][1]] for v in same.values() for x in v}


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(paths.ROOT, 'work'))
    from show import img
    for d in (1, 2):
        r = files(d); ims = []
        for p, b in r.items():
            it = jd.items(b)
            for i in ((1,) if '/T' in p and 'TITLE' not in p else (12, 13, 14) if 'TITLE' in p else (8,) if 'VP_T' in p else (2, 3) if '01AT' in p else range(15) if 'END' in p else ()):
                u = zim.unpack(it[i], 0) if it[i][:1] == b'\xfa' else it[i]
                im = img(u); ims.append(im.resize((256, 90)) if im.width == 512 else im)
        W = Image.new('RGB', (1024, 3000)); x = y = h = 0
        for im in ims:
            if x + im.width > 1024: x, y, h = 0, y + h + 2, 0
            W.paste(im, (x, y)); x += im.width; h = max(h, im.height)
        W.crop((0, 0, 1024, y + h)).save(os.path.join(paths.ROOT, 'work', 'pic', 'new%d.png' % d))
