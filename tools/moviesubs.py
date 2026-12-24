r"""Movie subtitles. NOTES.md "Movie subtitles".

The player is the same (unoptimised) code in every program that has a movie, at different addresses; find() locates it
from the pattern of STG01.EXE (normal edition) and reads the addresses out of the instructions.
Patch per program:
  - MOVIE+0xD8..0x19C (copying the movie's position and last frame, very long-winded) is rewritten shorter and then loads
    \IMG\04\SUBnnX.BIN (X = A, B, C: number of the movie in this program) with the game's own loader (packed, tools/lz.py) to BLOB, and flushes the instruction cache.
  - the buffer set-up function is rewritten shorter; the room it leaves holds our file record.
  - the strip callback's jal LoadImage -> STRIP in the blob: draws the subtitle into the 16 x 240 24-bit strip in memory,
    then LoadImage. No GPU drawing, no video memory.
  - the two StGetNext calls -> NEXT1 / NEXT2 in the blob: they note the picture's number from the stream header, so the
    timing follows the movie itself at any CD speed.
Blob: code, then the card list; a card = per 16-pixel strip a column of 2-bit pixels
(0 = picture, 1 = black, 2 = grey edge, 3 = white).
Text: script/movies.json {"G2_ST01": [[start_s, end_s, "English|second line"], ...]}

  python -X utf8 tools/moviesubs.py          report: programs found, sizes      (needs Pillow: no -I)
"""
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz
import cardmsg
import credits
import paths
import stagevoice
from mipsasm import assemble

# BLOB = BUFA + VLC_MAX: the unused end of the player's first buffer for unpacked picture data (0x25800 bytes, cleared by
# the player before every movie, so nothing of the game's can be in it). The largest picture of all movies needs 0xF304
# bytes (tools/survey/vlcmax.py). NOT 0x801F0000 (stage 10 has its sound effect table there before the movie) and NOT
# the loader's scratch buffer (the player uses it as its CD ring buffer).
VLC_MAX = 0x10000
BUF_SIZE = 0x25800
BLOB_MAX = BUF_SIZE - VLC_MAX
SUBS = os.path.join(paths.ROOT, 'script', 'movies.json')
FONT = os.path.join(paths.ROOT, 'tools', 'fonts', 'CabinCondensed-Bold.ttf')
FPS = 15
BOTTOM = 216                      # lowest line of the box (TV-safe)
SIZE, LINE = 16, 17
MOVIE0, MOVIEN = 0x80017848, 0x424         # pattern: the player's main function in STG01.EXE, normal edition
LOOK0, LOOKN = 0x80059868, 0xD0            # file look-up (records, count), then the reader at +0xEC


def words(b, off, n):
    return struct.unpack_from('<%dI' % (n // 4), b, off)


def mask(w):
    op = w >> 26
    if op in (2, 3):
        return w & 0xFC000000
    if op == 15 or op >= 8 and op != 0 and ((w >> 21) & 31) not in (29, 30):
        return w & 0xFFFF0000        # address halves differ; stack offsets do not
    return w


def base(b):
    return struct.unpack_from('<I', b, 24)[0] - 0x800


_pat = {}


def search(b, a0, n):
    if a0 not in _pat:
        o = open(os.path.join(paths.ROOT, 'work', 'disc', 'EXE', 'STG01.EXE'), 'rb').read()
        _pat[a0] = [mask(w) for w in words(o, a0 - base(o), n)]
    p = _pat[a0]
    m = [mask(w) for w in words(b, 0x800, (len(b) - 0x800) & ~3)]
    hits, k = [], -1
    while True:
        try:
            k = m.index(p[0], k + 1)
        except ValueError:
            break
        if m[k:k + len(p)] == p:
            hits.append(base(b) + 0x800 + 4 * k)
    return hits


def find(b):
    """-> dict of addresses, or None (no movie player in this program). Two versions of the player exist (the older one has
    no frame counter), so only its first function is matched as a pattern; the rest is followed through its calls."""
    h = search(b, MOVIE0, MOVIEN)
    if not h:
        return None
    assert len(h) == 1, h
    look = search(b, LOOK0, LOOKN)
    assert len(look) == 1, look
    m = h[0]
    raw = lambda a: struct.unpack_from('<I', b, a - base(b))[0]
    at = lambda a: raw(m + (a - MOVIE0))
    s16 = lambda v: (v & 0xFFFF) - ((v & 0x8000) << 1)
    pair = lambda hi, lo: ((at(hi) & 0xFFFF) << 16) + s16(at(lo))
    jal = lambda w: 0x80000000 | (w & 0x3FFFFFF) << 2

    def func(a):
        """[(address, word)] up to its jr ra + delay slot"""
        out = []
        while raw(a) != 0x03E00008:
            out.append((a, raw(a)))
            a += 4
        return out + [(a, raw(a)), (a + 4, raw(a + 4))]
    calls = lambda f: [(a, jal(w)) for a, w in f if w >> 26 == 3]
    setup = func(jal(at(0x80017A00)))
    bufs, v1 = {}, 0
    for _, w in setup:                           # lui v1 / ori v1 / sw v1, n(v0)
        if w >> 16 == 0x3C03:
            v1 = (w & 0xFFFF) << 16
        elif w >> 16 == 0x3463:
            v1 |= w & 0xFFFF
        elif w >> 16 == 0xAC43:
            bufs[w & 0xFFFF] = v1
    assert sorted(bufs) == [0, 4, 0xC, 0x10], bufs
    strip = calls(func(pair(0x80017A10, 0x80017A14)))
    nxt = calls(func(calls(func(jal(at(0x80017A28))))[0][1]))
    assert len(nxt) == 3, nxt                    # StGetNext variants 1 and 2, ClearImage
    assert all(raw(a + 8) >> 16 == 0x1440 for a, _ in nxt[:2])       # bnez v0: 0 = got a picture
    return dict(MOVIE=m, TABLE=pair(0x800178B8, 0x800178BC), LAST=pair(0x800179DC, 0x800179E0),
                SETUP=setup[0][0], SETUPEND=setup[-1][0] + 4, HAS3C=int(any(w == 0xAC40003C for _, w in setup)),
                MEMSET=calls(setup)[0][1], BUFA=bufs[0], BLOB=bufs[0] + VLC_MAX, VLC_MAX=VLC_MAX, BUFB=bufs[4], BUFC=bufs[0xC], BUFD=bufs[0x10],
                LOADSITE=strip[-1][0], LOADIMAGE=strip[-1][1], NEXTSITE1=nxt[0][0], NEXTSITE2=nxt[1][0],
                GETNEXT1=nxt[0][1], GETNEXT2=nxt[1][1], LOOK=look[0], READ=look[0] + 0xEC)


def movies(b, ad):
    """names in the movie table, in order"""
    out, o = [], ad['TABLE'] - base(b)
    while b[o:o + 5] == b'\\STR\\':
        out.append(b[o + 5:b.index(b'.', o)].decode())
        o += 0x60
    return out


START = r"""
    lw v0, 0xc0(fp)
    la t0, TABLE
    sll v1, v0, 1
    addu v1, v1, v0
    sll v1, v1, 5
    addu t0, t0, v1
    lw v1, 0x48(t0)          # position on the disc (3 bytes used)
    lw v0, 0x44(t0)          # last frame
    sw v1, 0x98(fp)
    lui at, %hi(LAST)
    sw v0, %lo(LAST)(at)
    lw v0, 0xc0(fp)
    la a0, REC
    addiu v0, v0, 0x41       # one file per movie: SUBnnA, SUBnnB ...
    sb v0, 13(a0)
    jal LOOK
    ori a1, zero, 1
    la a0, REC
    ori a1, zero, 1
    jal READ
    move a2, zero
    ori t2, zero, 0xa0       # BIOS FlushCache
    jalr t2
    ori t1, zero, 0x44
    b DONE
    nop
"""
SETUP = r"""
    addiu sp, sp, -24
    sw ra, 20(sp)
    sw s0, 16(sp)
    move s0, a0
    lhu v0, 40(sp)           # 5th argument
    sh a1, 0x18(s0)
    sh a2, 0x1a(s0)
    sh a3, 0x20(s0)
    sh v0, 0x22(s0)
    sh a1, 0x2c(s0)
    sh a2, 0x2e(s0)
    ori v0, zero, 0x18
    sh v0, 0x30(s0)
    sw zero, 8(s0)
    sw zero, 0x14(s0)
    sw zero, 0x28(s0)
    sw zero, 0x34(s0)
    sw zero, 0x38(s0)
@3C@    li a0, BUFA
    sw a0, 0(s0)
    move a1, zero
    li a2, VLC_MAX           # not the subtitles behind it
    jal MEMSET
    nop
    li a0, BUFB
    sw a0, 4(s0)
    move a1, zero
    li a2, 0x25800
    jal MEMSET
    nop
    li a0, BUFC
    sw a0, 0xc(s0)
    move a1, zero
    jal MEMSET
    ori a2, zero, 0x2d00
    li a0, BUFD
    sw a0, 0x10(s0)
    move a1, zero
    jal MEMSET
    ori a2, zero, 0x2d00
    lw ra, 20(sp)
    lw s0, 16(sp)
    jr ra
    addiu sp, sp, 24
"""
STRIP = r"""
MOVNO:
    .word 0                  # number of the picture whose strips are arriving
    .word 0                  # number of the picture being decoded (from the stream)
NEXT1:                       # StGetNext(a0, a1 = where the header address goes): 0 = got a picture
    la t0, GETNEXT1
    b NEXTX
    nop
NEXT2:
    la t0, GETNEXT2
NEXTX:
    addiu sp, sp, -32
    sw ra, 24(sp)
    jalr t0
    sw a1, 20(sp)
    bne v0, zero, NEXTO
    lui t1, %hi(MOVNO)
    lw t0, 20(sp)
    nop
    lw t0, 0(t0)
    nop
    lw t0, 8(t0)             # frameCount
    nop
    sw t0, %lo(MOVNO+4)(t1)
NEXTO:
    lw ra, 24(sp)
    nop
    jr ra
    addiu sp, sp, 32
STRIP:                       # a0 = rect, a1 = strip (16 pixels x 3 bytes x 240 lines), in the MDEC callback
    la t9, MOVNO
    lh t0, 0(a0)
    nop
    bne t0, zero, SAME       # the next picture's number may come while this one's strips still arrive: take it over
    nop                      # only at the first strip, or a subtitle would switch in the middle of a picture
    lw t1, 4(t9)
    nop
    sw t1, 0(t9)
SAME:
    lw t1, 0(t9)
    addiu t2, t9, LISTS-MOVNO  # the cards: start, end (frames), offset; 0xffff ends
    ori t8, zero, 0xffff
CARD:
    lhu t3, 0(t2)
    lhu t4, 2(t2)
    beq t3, t8, OUT
    sltu t5, t1, t3
    bne t5, zero, OUT        # sorted: not yet
    sltu t5, t1, t4
    bne t5, zero, SHOW
    nop
    b CARD
    addiu t2, t2, 8
SHOW:
    lw t6, 4(t2)
    nop
    addu t6, t6, t9          # card: first strip, strips, y, lines, then lines words per strip
    lh t0, 0(a0)             # strip x in 16-bit units: 24 per strip
    lbu t1, 0(t6)
    lbu t2, 1(t6)
    ori t3, zero, 24
    divu t0, t3
    lbu t4, 2(t6)            # y
    lbu t5, 3(t6)            # lines
    mflo t0
    subu t0, t0, t1          # strip number inside the card
    sltu t3, t0, t2
    beq t3, zero, OUT
    nop
    multu t0, t5
    mflo t0
    sll t0, t0, 2
    addu t6, t6, t0
    addiu t6, t6, 4          # pixels of this strip
    sll t0, t4, 1
    addu t0, t0, t4
    sll t0, t0, 4            # y * 48
    addu a2, a1, t0
ROW:
    lw t0, 0(t6)
    addiu t6, t6, 4
    move a3, a2
    beq t0, zero, NEXT
    nop
PIX:
    andi t1, t0, 3
    beq t1, zero, SKIP
    addu t2, t1, t9
    lbu t2, LEVEL-MOVNO(t2)
    nop
    sb t2, 0(a3)
    sb t2, 1(a3)
    sb t2, 2(a3)
SKIP:
    srl t0, t0, 2
    bne t0, zero, PIX
    addiu a3, a3, 3
NEXT:
    addiu t5, t5, -1
    bne t5, zero, ROW
    addiu a2, a2, 48
OUT:
    j LOADIMAGE
    nop
LEVEL:
    .byte 0, 0, 128, 240
LISTS:
"""


def card(text):
    """-> bytes: white letters with a grey edge on a black box, centred"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, SIZE)
    lines = text.split('|')
    assert len(lines) <= 3, text
    ws = [f.getlength(t) for t in lines]
    assert max(ws) <= 284, (text, max(ws))
    h = LINE * len(lines) + 4
    y = BOTTOM - h
    im = Image.new('L', (320, h), 0)
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines):
        d.text((round(160 - ws[i] / 2), 1 + i * LINE), t, font=f, fill=255)
    x0, x1 = int(160 - max(ws) / 2) - 5, int(160 + max(ws) / 2) + 5
    s0, s1 = x0 // 16, x1 // 16
    out = bytearray((s0, s1 - s0 + 1, y, h))
    p = im.load()
    for s in range(s0, s1 + 1):
        for yy in range(h):
            w = 0
            for x in range(16):
                X = s * 16 + x
                if x0 <= X <= x1:
                    v = p[X, yy]
                    w |= (3 if v > 160 else 2 if v > 70 else 1) << (2 * x)
            out += struct.pack('<I', w)
    return bytes(out)


def blob(name, ad, subs):
    """one movie's file: code, card list, cards (an empty list for a movie without subtitles)"""
    code, lab = assemble(STRIP, ad['BLOB'], ad)
    cards = subs.get(name, [])
    out = bytearray(code) + bytes(8 * len(cards)) + struct.pack('<HH', 0xFFFF, 0xFFFF)
    prev, seen = 0, {}
    for j, (a, z, t) in enumerate(cards):
        fa, fz = round(a * FPS), round(z * FPS)
        assert prev <= fa < fz, (name, t)
        prev = fz
        if t not in seen:
            seen[t] = len(out)
            out += card(t)
        struct.pack_into('<HHI', out, len(code) + 8 * j, fa, fz, seen[t])
    assert len(out) <= BLOB_MAX, (name, len(out))
    return bytes(out), lab


def patch(b, number, subs):
    """program bytes -> (patched program, {file name: packed file}) or None"""
    ad = find(b)
    if not ad:
        return None
    names = movies(b, ad)
    if not any(subs.get(n) for n in names):
        return None
    files = {}
    for i, n in enumerate(names):
        raw, lab = blob(n, ad, subs)
        files['SUB%s%c.BIN' % (number, 65 + i)] = lz.pack(raw)
        print('  %-8s %3d cards %6d bytes, packed %6d' % (n, len(subs.get(n, [])), len(raw), len(files['SUB%s%c.BIN' % (number, 65 + i)])))
    out = bytearray(b)
    m, bs = ad['MOVIE'], base(b)
    setup0, setup1 = ad['SETUP'], ad['SETUPEND']
    code, _ = assemble(SETUP.replace('@3C@', '    sw zero, 0x3c(s0)\n' if ad['HAS3C'] else ''), setup0, ad)
    rec = (setup0 + len(code) + 3) & ~3
    r = b'\\IMG\\04\\SUB%sA.BIN;1' % number.encode()
    r = r.ljust(0x40, b'\0') + struct.pack('<I', ad['BLOB']) + bytes(0x18)
    assert rec + len(r) <= setup1, 'set-up function: no room for the record'
    out[setup0 - bs:setup1 - bs] = (code.ljust(rec - setup0, b'\0') + r).ljust(setup1 - setup0, b'\0')
    a, z = m + 0xD8, m + 0x19C
    code, _ = assemble(START, a, dict(ad, REC=rec, DONE=z))
    assert len(code) <= z - a
    out[a - bs:z - bs] = code.ljust(z - a, b'\0')
    for site, name in (('LOADSITE', 'STRIP'), ('NEXTSITE1', 'NEXT1'), ('NEXTSITE2', 'NEXT2')):
        struct.pack_into('<I', out, ad[site] - bs, 0x0C000000 | (lab[name] >> 2) & 0x3FFFFFF)
    return bytes(out), files


def load():
    return json.load(open(SUBS, encoding='utf-8')) if os.path.exists(SUBS) else {}


def programs(exedir, subs):
    """-> {'/EXE/X.EXE': bytes}, {'SUBnn.BIN': bytes}"""
    exes, files = {}, {}
    for f in sorted(os.listdir(exedir)):
        num = re.sub(r'\D', '', f) or {'BOOT.EXE': 'BT', 'TITLE.EXE': 'TT'}.get(f, 'XX')
        b = open(os.path.join(exedir, f), 'rb').read()
        card = cardmsg.patch(b)
        for r in (patch(b, num, subs), stagevoice.patch(b, num, search, base) if f.startswith('STG') else None,
                  card and (card, {}), (cardmsg.title(b), {}), (cardmsg.names(b), {}), (credits.patch(b), {}) if f == 'ENDING.EXE' else None):
            if r:                    # independent changes to one program: put them together
                out = bytearray(exes.get('/EXE/' + f, b))
                for i, (x, y) in enumerate(zip(b, r[0])):
                    if x != y:
                        out[i] = y
                exes['/EXE/' + f] = bytes(out)
                files.update(r[1])
    return exes, files


if __name__ == '__main__':
    for d in ('disc', 'disc_le'):
        ed = os.path.join(paths.ROOT, 'work', d, 'EXE')
        for f in sorted(os.listdir(ed)):
            b = open(os.path.join(ed, f), 'rb').read()
            a = find(b)
            print(d, f, movies(b, a) if a else '-', ' '.join('%s=%x' % x for x in a.items()) if a else '')
