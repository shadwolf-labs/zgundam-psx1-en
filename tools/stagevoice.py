r"""Subtitles for the voices in the stages and for the narration after a stage. NOTES.md "Voice subtitles".

One packed file per stage, \IMG\06\VOCnn.BIN: code, small font (only the letters used), text. A small loader (LOADER, in the room of
a function that nothing calls) runs right after the game has loaded the stage's files; it loads ours to the free memory below the
stack and then puts two hooks into the program:
  - voice start (copy of the voice's file record, a2 = voice number) -> VSTART: remembers the voice;
  - the last DrawOTag of a frame -> DRAW: draws the box and lines on top of the finished picture.
Timing: vertical blanks since the voice began to sound. A line of text is made in memory and uploaded, one line per frame, to the
unused strip right of the screen at 384,256 (4 bit, colours at 384,304).
Text: script/voices.json {"S01C01": [[start_s, end_s, "English|second line"], ...]}
  python -X utf8 tools/stagevoice.py       sizes of all stages      (needs Pillow: no -I)
"""
import json
import os
import re
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz
import unusedfn
import paths
from mipsasm import assemble
from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(paths.ROOT, 'tools', 'fonts', 'CabinCondensed-Bold.ttf')
TEXT = os.path.join(paths.ROOT, 'script', 'voices.json')
SIZE = 15
END = 0x801FDE00                  # the game's own data and the stack begin at 0x801FE000
MAXW = 246
TOP, BOTTOM = 40, 216             # in a stage: below the upper monitors; narration: like the movies
HZ = 60
LOADALL, LOOK, READ = (0x80059B3C, 0x60), (0x80059868, 0xE8), (0x80059950, 0x1E8)      # patterns in STG01.EXE, normal
LOADIMAGE = (0x800733EC, 0xC8)          # with its twin StoreImage behind it: only then unique

CODE = r"""
V:
CUR:     .word 0                  # next card of the voice, 0 = none
T0:      .word 0
STARTED: .word 0
PREP:    .word 0                  # card whose lines are (being) made
LINE:    .word 0
TXT:     .word 0
VSTART:                           # a0, a1, a2 as for COPYREC; a2 = voice number
    lui t0, %hi(VSTATE)
    lhu t0, %lo(VSTATE)(t0)
    nop
    andi t0, t0, 0x3f
    bne t0, zero, VGO             # one is still playing: the game refuses this one
    nop
    la t9, V
    sll t0, a2, 1
    addu t0, t0, t9
    lhu t0, VOICES-V(t0)
    sw zero, STARTED-V(t9)
    beq t0, zero, VSET
    sw zero, PREP-V(t9)
    addu t0, t0, t9
VSET:
    sw t0, 0(t9)
VGO:
    j COPYREC
    nop
DRAW:
    addiu sp, sp, -40
    sw ra, 36(sp)
    sw s0, 32(sp)
    sw s1, 28(sp)
    sw s2, 24(sp)
    jal DRAWOTAG
    nop
    lw t0, 0x10(fp)               # the caller's view number: 0 = the last one
    la s0, V
    bne t0, zero, OUT
    nop
    lw s1, 0(s0)
    lui t0, %hi(VSTATE)
    beq s1, zero, OUT
    nop
    lhu t0, %lo(VSTATE)(t0)
    lw t1, STARTED-V(s0)
    andi t0, t0, 0x3f
    ori t2, zero, 10
    beq t0, t2, PLAY
    nop
    beq t0, zero, KILL
    nop
    beq t1, zero, OUT             # still loading
    nop
KILL:
    sw zero, 0(s0)
    b OUT
    nop
PLAY:
    jal VSYNC
    addiu a0, zero, -1
    lw t1, STARTED-V(s0)
    nop
    bne t1, zero, RUN
    ori t1, zero, 1
    sw t1, STARTED-V(s0)
    sw v0, T0-V(s0)
RUN:
    lw t0, T0-V(s0)
    nop
    subu t0, v0, t0               # time
CARD:
    lhu t1, 0(s1)
    lhu t2, 2(s1)
    ori t3, zero, 0xffff
    beq t1, t3, KILL
    sltu t3, t0, t2
    bne t3, zero, FOUND
    nop
    b CARD
    addiu s1, s1, 12
FOUND:
    sw s1, 0(s0)
    subu s2, t0, t1               # < 0: not yet
    lw t0, PREP-V(s0)
    nop
    beq t0, s1, READY
    nop
    lhu t1, 4(s1)
    sw s1, PREP-V(s0)
    sw zero, LINE-V(s0)
    addu t1, t1, s0
    sw t1, TXT-V(s0)
    la a0, CLUTRECT
    la a1, CLUT
    jal LOADIMAGE
    nop
READY:
    lbu t0, 6(s1)
    lw t1, LINE-V(s0)
    nop
    beq t0, t1, SHOW
    nop
    la t2, BUF                    # make one line
    addiu t3, t2, 2048
CLEAR:
    sw zero, 0(t2)
    addiu t2, t2, 4
    bne t2, t3, CLEAR
    nop
    lw t4, TXT-V(s0)
    move t5, zero                 # x
CHAR:
    lbu t0, 0(t4)
    addiu t4, t4, 1
    ori t1, zero, 0xff
    beq t0, t1, UPLOAD
    sll t0, t0, 1
    addu t0, t0, s0
    lhu t6, GLYPHS-V(t0)
    lhu t7, GLYPHS-V+2(t0)
    addu t6, t6, s0
    addu t7, t7, s0
COL:
    beq t6, t7, CHAR
    nop
    lw t0, 0(t6)                  # 16 dots from top to bottom, 2 bits each
    addiu t6, t6, 4
    srl t1, t5, 1
    la t2, BUF
    addu t1, t1, t2
    andi t2, t5, 1
    sll t2, t2, 2
DOT:
    beq t0, zero, COLX
    andi t3, t0, 3
    sllv t3, t3, t2
    lbu t8, 0(t1)
    srl t0, t0, 2
    or t8, t8, t3
    sb t8, 0(t1)
    b DOT
    addiu t1, t1, 128
COLX:
    b COL
    addiu t5, t5, 1
UPLOAD:
    sw t4, TXT-V(s0)
    lw t0, LINE-V(s0)
    la a0, RECT
    sll t1, t0, 4
    addiu t1, t1, 256
    sh t1, 2(a0)
    addiu t0, t0, 1
    sw t0, LINE-V(s0)
    la a1, BUF
    jal LOADIMAGE
    nop
    b OUT
    nop
SHOW:
    bltz s2, OUT
    nop
    la t9, BOX
    lbu t1, 7(s1)                 # y
    lbu t2, 11(s1)                # box width
    ori t3, zero, 320
    subu t4, t3, t2
    srl t4, t4, 1
    sll t5, t1, 16
    or t4, t4, t5
    sw t4, 8(t9)
    sll t5, t0, 4
    addiu t5, t5, 4
    sll t5, t5, 16
    or t5, t5, t2
    sw t5, 12(t9)
    addiu t1, t1, 2
    addiu t6, t9, SPR-BOX
    addiu t7, s1, 8               # widths
    lui t8, 0x10
NEXT:
    lbu t2, 0(t7)
    addiu t7, t7, 1
    subu t4, t3, t2
    srl t4, t4, 1
    sll t5, t1, 16
    or t4, t4, t5
    sw t4, 8(t6)
    or t2, t2, t8                 # 16 lines high
    sw t2, 16(t6)
    addiu t1, t1, 16
    addiu t0, t0, -1
    lui t5, 0x0400
    beq t0, zero, LAST
    addiu t4, t6, 20
    sll t4, t4, 8
    srl t4, t4, 8
    or t4, t4, t5
    sw t4, 0(t6)
    b NEXT
    addiu t6, t6, 20
LAST:
    lui t4, 0x04ff
    ori t4, t4, 0xffff
    sw t4, 0(t6)
    jal DRAWOTAG
    move a0, t9
OUT:
    lw ra, 36(sp)
    lw s0, 32(sp)
    lw s1, 28(sp)
    lw s2, 24(sp)
    jr ra
    addiu sp, sp, 40
BOX:                              # black box; texture page; up to 3 lines
    .word TAGBOX
    .word 0x60000000
    .word 0
    .word 0
PAGE:
    .word TAGPAGE
    .word 0xE1000016
SPR:
    .word 0
    .word 0x65808080
    .word 0
    .word 0x4C180000
    .word 0
    .word 0
    .word 0x65808080
    .word 0
    .word 0x4C181000
    .word 0
    .word 0
    .word 0x65808080
    .word 0
    .word 0x4C182000
    .word 0
RECT:
    .half 384, 256, 64, 16
CLUTRECT:
    .half 384, 304, 16, 1
CLUT:
    .half 0, 0x294A, 0x5AD6, 0x7BDE
    .word 0, 0, 0, 0, 0, 0
VOICES:
"""


LOADER = """
    addiu sp, sp, -24
    sw ra, 20(sp)
    jal LOADALL
    nop
    la a0, REC
    jal LOOK
    ori a1, zero, 1
    la a0, REC
    ori a1, zero, 1
    jal READ
    move a2, zero
    li t0, VSITE             # hooks only now that their code is there
    li t1, VJAL
    sw t1, 0(t0)
    li t0, DSITE
    li t1, DJAL
    sw t1, 0(t0)
    ori t2, zero, 0xa0       # BIOS FlushCache
    jalr t2
    ori t1, zero, 0x44
    lw ra, 20(sp)
    nop
    jr ra
    addiu sp, sp, 24
REC:
    .byte @NAME@
    .word VORG
    .space 24
"""


def glyphs(chars):
    font = ImageFont.truetype(FONT, SIZE)
    out = {}
    for c in chars:
        w = max(1, round(font.getlength(c)))
        im = Image.new('L', (w + 2, 20), 0)
        ImageDraw.Draw(im).text((0, -3), c, fill=255, font=font)
        full = Image.new('L', (w + 2, 40), 0)
        ImageDraw.Draw(full).text((0, 10), c, fill=255, font=font)
        assert not any(full.crop((0, 0, w + 2, 13)).tobytes()), 'cut at the top: ' + c
        assert not any(im.crop((0, 16, w + 2, 20)).tobytes()), 'too tall: ' + c
        out[c] = [sum(round(im.getpixel((x, y)) / 85) << 2 * y for y in range(16)) for x in range(w)]
    return out


def names(b):
    return [m[1].decode() for m in re.finditer(rb'\\STREAM\\\d\d\\([A-Z0-9]+)\.VH;1', b)]


def make(voices, texts, ext):
    """-> (origin, bytes, labels)"""
    cards = [texts.get(n, []) for n in voices]
    chars = sorted({c for v in cards for _, _, t in v for c in t if c != '|'})
    g = glyphs(chars)

    def build(org):
        e = dict(ext, TAGBOX=0, TAGPAGE=0)
        code, lab = assemble(CODE.replace('GLYPHS-V+2', 'GLYPHS2-V'), org, dict(e, GLYPHS=org, GLYPHS2=org, BUF=org))
        v, base = lab['VOICES'] - org, 2 * len(voices)
        gl = v + base
        dat = gl + 2 * (len(chars) + 1)
        dat = (dat + 3) & ~3
        off, cols = [], b''
        for c in chars:
            off.append(dat + len(cols))
            cols += struct.pack('<%dI' % len(g[c]), *g[c])
        off.append(dat + len(cols))
        p = dat + len(cols)
        vt, body, txt = [], b'', b''
        n = sum(len(x) + 1 for x in cards if x)
        tp = p + 12 * n
        for name, cs in zip(voices, cards):
            vt.append(p + len(body) if cs else 0)
            prev = 0
            for a, z, t in cs:
                ls = t.split('|')
                ws = [sum(len(g[c]) for c in l) for l in ls]
                assert len(ls) <= 3 and max(ws) <= MAXW, (name, t, ws)
                fa, fz = round(a * HZ), round(z * HZ)
                assert prev <= fa < fz, (name, t)
                prev = fz
                h = 16 * len(ls) + 4
                body += struct.pack('<HHHBB4B', fa, fz, tp + len(txt), len(ls), BOTTOM - h if name.endswith('CLR') else TOP,
                                    *(ws + [0, 0])[:3], max(ws) + 8)
                txt += b''.join(bytes(chars.index(c) for c in l) + b'\xff' for l in ls)
            if cs:
                body += struct.pack('<HH', 0xFFFF, 0xFFFF) + bytes(8)
        size = (tp + len(txt) + 3) & ~3
        code, lab = assemble(CODE.replace('GLYPHS-V+2', 'GLYPHS2-V'), org, dict(
            ext, GLYPHS=org + gl, GLYPHS2=org + gl + 2, BUF=org + size,
            TAGBOX=0x03000000 | lab['PAGE'] & 0xFFFFFF, TAGPAGE=0x01000000 | lab['SPR'] & 0xFFFFFF))
        out = code + struct.pack('<%dH' % len(vt), *vt) + struct.pack('<%dH' % len(off), *off)
        out = out.ljust(dat, b'\0') + cols + body + txt
        assert len(out) < 0x8000
        return out.ljust(size, b'\0'), lab
    total = len(build(0x801F8000)[0]) + 2048
    org = (END - total) & ~15
    out, lab = build(org)
    return org, out, lab


def file_top(b):
    """end of the highest file the program loads to a fixed place (sound effect tables etc.)"""
    top = 0
    for m in re.finditer(rb'\\(?:BIN|IMG|TMD|BGM)\\[ -~]{4,40}?;1', b):
        a = struct.unpack_from('<I', b, m.start() + 0x40)[0]
        if 0x801C0000 <= a < 0x80200000:
            raw = open(os.path.join(paths.ROOT, 'work', 'disc', *m.group()[1:-2].decode().split('\\')), 'rb').read()
            try:
                n = len(lz.unpack(raw)[0])
            except Exception:
                n = len(raw)
            top = max(top, a + n)
    return top


def find(b, search, base):
    """addresses of the voice and frame functions (STG01.EXE, normal edition, is the pattern), or None"""
    a = {}
    for k, o, n in (('VSTARTF', 0x8005CB64, 0x5C), ('VSTATF', 0x8005D744, 0x60), ('DRAWF', 0x80014014, 0xBC),
                    ('SYNCF', 0x80013EC0, 0x34)):
        h = search(b, o, n)
        if len(h) != 1:
            return None
        a[k] = h[0]
    raw = lambda x: struct.unpack_from('<I', b, x - base(b))[0]
    jal = lambda x: 0x80000000 | (raw(x) & 0x3FFFFFF) << 2
    lo = raw(a['VSTATF'] + 0x10) & 0xFFFF
    s1, s2 = a['VSTARTF'] + 0x28, a['DRAWF'] + 0x44
    assert all(raw(x) >> 26 == 3 for x in (s1, s2, a['SYNCF'] + 0x18))
    return dict(VSITE=s1, DSITE=s2, COPYREC=jal(s1), DRAWOTAG=jal(s2), VSYNC=jal(a['SYNCF'] + 0x18),
                VSTATE=((raw(a['VSTATF'] + 0xC) & 0xFFFF) << 16) + lo - ((lo & 0x8000) << 1))


def one(b, search, pattern):
    h = search(b, *pattern)
    assert len(h) == 1, (hex(pattern[0]), h)
    return h[0]


def patch(b, number, search, base):
    """program -> (patched program, {file name: packed file}) or None"""
    v = stage(b, search, base)
    if not v:
        return None
    n = 'VOC%s.BIN' % number
    bs = base(b)
    loadall, look, read = (one(b, search, x) for x in (LOADALL, LOOK, READ))
    call = 0x0C000000 | (loadall >> 2) & 0x3FFFFFF
    sites = [i for i in range(0x800, len(b) - 3, 4) if struct.unpack_from('<I', b, i)[0] == call]
    assert len(sites) == 1
    room, size = unusedfn.unused(b, bs)[0]
    name = ('\\IMG\\06\\%s;1' % n).encode().ljust(0x40, b'\0')
    code, _ = assemble(LOADER.replace('@NAME@', ', '.join(map(str, name))), room, dict(
        LOADALL=loadall, LOOK=look, READ=read, VORG=v['org'], **{k: v[k] for k in ('VSITE', 'VJAL', 'DSITE', 'DJAL')}))
    assert len(code) <= size
    out = bytearray(b)
    out[room - bs:room - bs + len(code)] = code
    struct.pack_into('<I', out, sites[0], 0x0C000000 | (room >> 2) & 0x3FFFFFF)
    return bytes(out), {n: lz.pack(v['data'])}


def stage(b, search, base):
    """-> dict(org, data, VSITE, VJAL, DSITE, DJAL) or None"""
    ns = names(b)
    texts = json.load(open(TEXT, encoding='utf-8'))
    if not any(texts.get(n) for n in ns):
        return None
    ad = find(b, search, base)
    if not ad:
        return None
    org, data, lab = make(ns, texts, dict(ad, LOADIMAGE=one(b, search, LOADIMAGE)))
    top = file_top(b)
    assert org >= top, 'no room: %x < %x' % (org, top)
    j = lambda x: 0x0C000000 | (x >> 2) & 0x3FFFFFF
    return dict(org=org, data=data, VSITE=ad['VSITE'], VJAL=j(lab['VSTART']), DSITE=ad['DSITE'], DJAL=j(lab['DRAW']), room=org - top)


if __name__ == '__main__':
    import moviesubs as M
    for ed in ('disc', 'disc_le'):
        for i in range(1, 19):
            b = open(os.path.join(paths.ROOT, 'work', ed, 'EXE', 'STG%02d.EXE' % i), 'rb').read()
            r = stage(b, M.search, M.base)
            _, f = patch(b, '%02d' % i, M.search, M.base)
            print(ed, i, hex(r['org']), len(r['data']), 'packed', *[len(x) for x in f.values()], 'spare', r['room'])
