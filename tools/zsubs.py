r"""Subtitles for movies, radio voices and briefing narration.  NOTES.md "Subtitle engine".

Every program part (.OLP: B.. briefing, G.. battle, TITLE) is unpacked to one fixed address with free memory behind it, up to
0x800CF000. We append one block (code, letters, text) to it and redirect three kinds of calls inside the part itself:
  jal MOVIE  -> MOVIEW : picks the movie's list, hooks the player's LoadImage (STRIP) and StGetNext (NEXT), plays, unhooks
  jal FEND   -> DRAW   : after the end-of-frame routine: draws the box over the finished frame's drawing list
  jal NARR   -> NSTART : notes which narration started and when
The main program on the disc is not changed (only its file table, by build_disc). Movies are never re-encoded.
Movies: text is written into the decoded 16 x 180 strips in memory; timing = picture number from the stream.
Voices: text goes as a 4-bit picture to video memory 256,496 (112 x 16; line 1 = low two bits, line 2 = high two bits), colours
at 368,496 and 368,497. Timing = vertical blanks since the game's own "sound started" time.
Text: script/movies.json {"K01A1": [[start_s, end_s, "line|line"], ...]}, script/voices.json {"K01_f1c0": ...}; a key may have the
prefix "disc1_"/"disc2_" when the two discs differ.
  python -X utf8 tools/zsubs.py      sizes (needs Pillow: no -I)
"""
import glob, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from addr import A, prog, BASE
from mipsasm import assemble
from PIL import Image, ImageDraw, ImageFont

LIMIT = 0x800CF000
FONT = os.path.join(paths.ROOT, 'tools', 'fonts', 'CabinCondensed-Bold.ttf')
FPS, HZ = 20, 60
MW, VW = 284, 440                 # widest line: movies (320 across), voices (512 across)
STRETCH = 1.6
W512 = 448

CODE = r"""
V:
NEXTNO:  .word 0
MLIST:   .word 0
MCUR:    .word 0
PREP:    .word 0
TILE:    .word 0
KEY:     .word 0
NKEY:    .word 0
NT0:     .word 0
MOVIEW:                           # a0 = file, a1.. as for MOVIE, 5th argument on the stack
    addiu sp, sp, -56
    sw ra, 52(sp)
    sw a0, 40(sp)
    sw a1, 44(sp)
    sw a2, 48(sp)
    sw a3, 36(sp)
    la t9, V
    la t0, MTAB
    sw zero, MCUR-V(t9)
    sw zero, NEXTNO-V(t9)
MT:
    lw t1, 0(t0)
    lw t2, 4(t0)
    bltz t1, MTX
    move t3, zero
    beq t1, a0, MTX
    addu t3, t2, t9
    b MT
    addiu t0, t0, 8
MTX:
    sw t3, MLIST-V(t9)
    li t0, STRIPSITE
    li t1, JSTRIP
    sw t1, 0(t0)
    li t0, NEXTSITE
    li t1, JNEXT
    sw t1, 0(t0)
    ori t2, zero, 0xa0            # BIOS FlushCache
    jalr t2
    ori t1, zero, 0x44
    lw t0, 72(sp)
    lw a0, 40(sp)
    lw a1, 44(sp)
    lw a2, 48(sp)
    lw a3, 36(sp)
    jal MOVIE
    sw t0, 16(sp)
    sw v0, 40(sp)
    li t0, STRIPSITE
    li t1, JLOADIMAGE
    sw t1, 0(t0)
    li t0, NEXTSITE
    li t1, JSTGETNEXT
    sw t1, 0(t0)
    ori t2, zero, 0xa0
    jalr t2
    ori t1, zero, 0x44
    lw v0, 40(sp)
    lw ra, 52(sp)
    nop
    jr ra
    addiu sp, sp, 56
NEXT:                             # StGetNext(a0, a1 = where the header address goes): 0 = got a picture
    addiu sp, sp, -32
    sw ra, 24(sp)
    jal STGETNEXT
    sw a1, 20(sp)
    bne v0, zero, NEXTO
    nop
    la t1, V
    lw t0, 20(sp)
    nop
    lw t0, 0(t0)
    nop
    lw t0, 8(t0)
    nop
    sw t0, NEXTNO-V(t1)
NEXTO:
    lw ra, 24(sp)
    nop
    jr ra
    addiu sp, sp, 32
STRIP:                            # a0 = rect, a1 = strip; in the decoder's callback
    la t9, V
    lh t0, 0(a0)
    nop
    bne t0, zero, SAME            # a card may only change at the first strip of a picture
    nop
    lw t2, MLIST-V(t9)
    lw t1, NEXTNO-V(t9)
    beq t2, zero, OUT
    ori t8, zero, 0xffff
CARD:
    lhu t3, 0(t2)
    lhu t4, 2(t2)
    beq t3, t8, NONE
    sltu t5, t1, t3
    bne t5, zero, NONE
    sltu t5, t1, t4
    bne t5, zero, HAVE
    nop
    b CARD
    addiu t2, t2, 8
NONE:
    move t2, zero
HAVE:
    lw t3, MCUR-V(t9)
    sw t2, MCUR-V(t9)
    beq t2, zero, OUT
    nop
    beq t2, t3, SAME
    nop
    addiu sp, sp, -8
    sw ra, 4(sp)
    lbu a2, 6(t2)
    lhu t0, 4(t2)
    la t1, COLBUF
    addu t0, t0, t9
    lbu t2, 0(t0)
    lbu t3, 1(t0)
    addiu t0, t0, 2
    sll t2, t2, 1
    sll t3, t3, 1
    la t4, MGLY
    ori t5, zero, 320
EXPM:
    jal EXP
    addiu a2, a2, -1
    bgtz a2, EXPM
    nop
    lw ra, 4(sp)
    addiu sp, sp, 8
SAME:
    lw t2, MCUR-V(t9)
    lh t0, 0(a0)
    beq t2, zero, OUT
    ori t1, zero, 24
    divu t0, t1
    lbu t3, 7(t2)                 # y
    lbu t2, 6(t2)                 # lines
    sll t1, t3, 1
    addu t1, t1, t3
    sll t1, t1, 4
    addu a2, a1, t1
    mflo t0
    sll t0, t0, 4
    la t4, COLBUF
    addu t4, t4, t0
    ori t5, zero, 16
    la v1, MCOL
    lbu t0, 0(t4)
    lbu t1, 15(t4)
    ori t3, zero, 0xff
    beq t0, t3, PCOL              # the box begins or ends in this strip: column by column
    nop
    beq t1, t3, PCOL
    nop
    sll t0, t2, 4                 # whole strip inside the box: black in one go, then only the dots of the letters
    addiu t0, t0, 4
    move a3, a2
FFILL:
    sw zero, 0(a3)
    sw zero, 4(a3)
    sw zero, 8(a3)
    sw zero, 12(a3)
    sw zero, 16(a3)
    sw zero, 20(a3)
    sw zero, 24(a3)
    sw zero, 28(a3)
    sw zero, 32(a3)
    sw zero, 36(a3)
    sw zero, 40(a3)
    sw zero, 44(a3)
    addiu t0, t0, -1
    bne t0, zero, FFILL
    addiu a3, a3, 48
    addiu a2, a2, 96
FCOL:
    move a3, a2
    move t6, t2
    move t7, t4
FLINE:
    lbu t0, 0(t7)
    addiu t7, t7, 320
    beq t0, zero, FLN             # column 0 = empty
    sll t0, t0, 2
    addu t0, t0, v1
    lw t0, 0(t0)
    move t8, a3
FROW:
    andi t1, t0, 3
    beq t1, zero, FSKIP
    addu t1, t1, t9
    lbu t1, LEVEL-V(t1)
    nop
    sb t1, 0(t8)
    sb t1, 1(t8)
    sb t1, 2(t8)
FSKIP:
    srl t0, t0, 2
    bne t0, zero, FROW
    addiu t8, t8, 48
FLN:
    addiu t6, t6, -1
    bne t6, zero, FLINE
    addiu a3, a3, 768
    addiu t4, t4, 1
    addiu t5, t5, -1
    bne t5, zero, FCOL
    addiu a2, a2, 3
    b OUT
    nop
PCOL:
    lbu t0, 0(t4)
    ori t1, zero, 0xff
    beq t0, t1, PNEXT
    move a3, a2
    sb zero, 0(a3)
    sb zero, 1(a3)
    sb zero, 2(a3)
    sb zero, 48(a3)
    sb zero, 49(a3)
    sb zero, 50(a3)
    addiu a3, a3, 96
    move t6, t2
    move t7, t4
PLINE:
    lbu t0, 0(t7)
    addiu t7, t7, 320
    sll t0, t0, 2
    addu t0, t0, v1
    lw t0, 0(t0)
    ori t8, zero, 16
PROW:
    andi t1, t0, 3
    addu t1, t1, t9
    lbu t1, LEVEL-V(t1)
    srl t0, t0, 2
    sb t1, 0(a3)
    sb t1, 1(a3)
    sb t1, 2(a3)
    addiu t8, t8, -1
    bne t8, zero, PROW
    addiu a3, a3, 48
    addiu t6, t6, -1
    bne t6, zero, PLINE
    nop
    sb zero, 0(a3)
    sb zero, 1(a3)
    sb zero, 2(a3)
    sb zero, 48(a3)
    sb zero, 49(a3)
    sb zero, 50(a3)
PNEXT:
    addiu t4, t4, 1
    addiu t5, t5, -1
    bne t5, zero, PCOL
    addiu a2, a2, 3
OUT:
    j LOADIMAGE
    nop
LEVEL:
    .byte 0, 90, 175, 240
EXP:                              # one line of text -> column numbers. t0 text, t1 row, t2 box x, t3 box width, t4 letters, t5 row length
    addu t6, t1, t5
    addiu t7, zero, -1
EXP1:
    sw t7, 0(t1)
    addiu t1, t1, 4
    bne t1, t6, EXP1
    nop
    subu t6, t1, t5
    addu t7, t6, t2
    addu t8, t7, t3
EXP2:
    sb zero, 0(t7)
    addiu t7, t7, 1
    bne t7, t8, EXP2
    nop
    lbu t7, 0(t0)
    addiu t0, t0, 1
    sll t7, t7, 1
    addu t6, t6, t7
EXP3:
    lbu t7, 0(t0)
    addiu t0, t0, 1
    ori t8, zero, 0xff
    beq t7, t8, EXPX
    sll t7, t7, 1
    addu t7, t7, t4
    lhu t8, 0(t7)
    lhu t7, 2(t7)
    addu t8, t8, t4
    addu t7, t7, t4
EXP4:
    beq t8, t7, EXP3
    nop
    lbu v0, 0(t8)
    addiu t8, t8, 1
    sb v0, 0(t6)
    b EXP4
    addiu t6, t6, 1
EXPX:
    jr ra
    nop
"""
VOICE = r"""
NSTART:                           # a0 = address of the sound, a1 = size
    addiu sp, sp, -32
    sw ra, 28(sp)
    sw a0, 24(sp)
    sw a1, 20(sp)
    jal VSYNC
    addiu a0, zero, -1
    la t0, V
    lw a0, 24(sp)
    sw v0, NT0-V(t0)
    sw a0, NKEY-V(t0)
    lw a1, 20(sp)
    lw ra, 28(sp)
    nop
    j NARR
    addiu sp, sp, 32
DRAW:
    addiu sp, sp, -40
    sw ra, 36(sp)
    sw s0, 32(sp)
    sw s1, 28(sp)
    jal FEND
    sw s2, 24(sp)
    la s0, V
    lui t0, %hi(CDFLAG)
    lw t0, %lo(CDFLAG)(t0)
    lui t1, %hi(VSTATE)
    lw t1, %lo(VSTATE)(t1)
    andi t0, t0, 4
    beq t0, zero, NCHK
    ori t2, zero, 8
    bne t1, t2, NCHK
    lui t2, %hi(VREC)
    lw t2, %lo(VREC)(t2)
    lui s1, %hi(VT0)
    lw s1, %lo(VT0)(s1)
    b HAVEKEY
    nop
NCHK:
    lui t0, %hi(NSTATE)
    lw t0, %lo(NSTATE)(t0)
    lw t2, NKEY-V(s0)
    lw s1, NT0-V(s0)
    bgez t0, QUIET
    nop
HAVEKEY:
    sw t2, KEY-V(s0)
    jal VSYNC
    addiu a0, zero, -1
    subu s2, v0, s1               # time
    lw t2, KEY-V(s0)
    la t0, VTAB
VT:
    lw t1, 0(t0)
    lw t3, 4(t0)
    beq t1, zero, QUIET
    nop
    beq t1, t2, VC
    addu s1, t3, s0
    b VT
    addiu t0, t0, 8
VC:
    lhu t1, 0(s1)
    lhu t2, 2(s1)
    ori t3, zero, 0xffff
    beq t1, t3, QUIET
    sltu t3, s2, t2
    bne t3, zero, VFOUND
    nop
    b VC
    addiu s1, s1, 8
QUIET:
    sw zero, PREP-V(s0)
    b DONE
    nop
VFOUND:
    lw t0, PREP-V(s0)
    nop
    beq t0, s1, READY
    nop
    sw s1, PREP-V(s0)
    sw zero, TILE-V(s0)
    lhu t0, 4(s1)
    la t1, COLBUF
    addu t0, t0, s0
    addiu t0, t0, 2
    move t2, zero
    ori t3, zero, 448
    la t4, VGLY
    ori t5, zero, 448
    jal EXP
    nop
    jal EXP
    nop
    la a0, CLUTRECT
    la a1, CLUT
    jal LOADIMAGE
    nop
READY:
    lw t0, TILE-V(s0)
    ori t1, zero, 14
    beq t0, t1, SHOW
    nop
    ori s1, zero, @NT@            # up to 4 tiles of 32 x 16 dots a frame (2 where memory is short: 10A)
    la s2, TILES
TNEXT:
    lw t0, TILE-V(s0)
    ori t1, zero, 14
    beq t0, t1, DONE
    sll t1, t0, 3
    addiu t1, t1, 256
    la a0, RECT
    sh t1, 0(a0)
    addiu t1, t0, 1
    sw t1, TILE-V(s0)
    sll t0, t0, 5
    la t1, COLBUF
    addu t1, t1, t0
    la t9, VCOL
    move t2, zero                 # x
TX:
    lbu t3, 0(t1)
    lbu t4, 448(t1)
    addiu t1, t1, 1
    sll t3, t3, 2
    sll t4, t4, 2
    addu t3, t3, t9
    addu t4, t4, t9
    lw t3, 0(t3)
    lw t4, 0(t4)
    srl t5, t2, 1
    addu t5, t5, s2
    andi t6, t2, 1
    sll t6, t6, 2
    ori t7, zero, 16
TY:
    andi v0, t3, 3
    andi v1, t4, 3
    sll v1, v1, 2
    or v0, v0, v1
    sllv v0, v0, t6
    beq t6, zero, TEVEN
    srl t3, t3, 2
    lbu v1, 0(t5)
    nop
    or v0, v0, v1
TEVEN:
    sb v0, 0(t5)
    srl t4, t4, 2
    addiu t7, t7, -1
    bne t7, zero, TY
    addiu t5, t5, 16
    addiu t2, t2, 1
    sltiu t5, t2, 32
    bne t5, zero, TX
    nop
    jal LOADIMAGE
    move a1, s2
    addiu s1, s1, -1
    bne s1, zero, TNEXT
    addiu s2, s2, 256
    b DONE
    nop
SHOW:
    lhu t0, 0(s1)
    nop
    slt t0, s2, t0
    bne t0, zero, DONE            # not yet
    nop
    la t9, NODEA
    lui t0, %hi(BUFNO)            # which half is being drawn
    lw t0, %lo(BUFNO)(t0)
    ori t1, zero, 92
    multu t0, t1
    lui t2, %hi(ENVB)
    mflo t1
    addu t2, t2, t1
    lh t1, %lo(ENVB)(t2)          # clip.y
    nop
    slti t1, t1, 240
    xori t1, t1, 1
    subu t1, zero, t1
    andi t1, t1, 240              # 0 or 240
    lui t2, 0xe300
    sll t3, t1, 10
    or t2, t2, t3
    sw t2, 4(t9)
    lui t2, 0xe400
    ori t2, t2, 511
    addiu t4, t1, 239
    sll t4, t4, 10
    or t2, t2, t4
    sw t2, 8(t9)
    lui t2, 0xe500
    sll t3, t1, 11
    or t2, t2, t3
    sw t2, 12(t9)
    lhu t0, 4(s1)                 # card text: box x/2, box width/2
    lbu t7, 7(s1)                 # y
    addu t0, t0, s0
    lbu t1, 0(t0)
    lbu t2, 1(t0)
    lbu t3, 6(s1)                 # lines
    sll t1, t1, 1
    sll t2, t2, 1
    sll t4, t7, 16
    or t4, t4, t1
    sw t4, 20(t9)
    sll t5, t3, 4
    addiu t5, t5, 4
    sll t5, t5, 16
    or t5, t5, t2
    sw t5, 24(t9)
    addiu t7, t7, 2
    sll t7, t7, 16
    ori t7, t7, 32                # text starts at x 32 (the lines are centred inside the picture)
    addiu t6, t7, 256
    lui t8, 0x10
    ori t5, t8, 256
    ori t4, t8, 192
    sw t7, NODEB-NODEA+12(t9)
    sw t5, NODEB-NODEA+20(t9)
    sw t6, NODEC-NODEA+12(t9)
    sw t4, NODEC-NODEA+20(t9)
    addu t7, t7, t8               # second line 16 lower
    addu t6, t6, t8
    sw t7, NODEB-NODEA+28(t9)
    sw t6, NODEC-NODEA+28(t9)
    ori t1, zero, 2
    beq t1, t3, TWO
    nop
    move t5, zero
    move t4, zero
TWO:
    sw t5, NODEB-NODEA+36(t9)
    sw t4, NODEC-NODEA+36(t9)
    jal DRAWOTAG
    move a0, t9
DONE:
    lw ra, 36(sp)
    lw s0, 32(sp)
    lw s1, 28(sp)
    lw s2, 24(sp)
    jr ra
    addiu sp, sp, 40
NODEA:
    .word TAGA, 0, 0, 0, 0x60000000, 0, 0
NODEB:
    .word TAGB, 0xE1000414, 0x65808080, 0, 0x7C17F000, 0, 0x65808080, 0, 0x7C57F000, 0
NODEC:
    .word TAGC, 0xE1000415, 0x65808080, 0, 0x7C17F000, 0, 0x65808080, 0, 0x7C57F000, 0
RECT:
    .half 0, 496, 8, 16
CLUTRECT:
    .half 368, 496, 16, 2
CLUT:
    .half 0, 0x2D6B, 0x5AD6, 0x7BDE, 0, 0x2D6B, 0x5AD6, 0x7BDE, 0, 0x2D6B, 0x5AD6, 0x7BDE, 0, 0x2D6B, 0x5AD6, 0x7BDE
    .half 0, 0, 0, 0, 0x2D6B, 0x2D6B, 0x2D6B, 0x2D6B, 0x5AD6, 0x5AD6, 0x5AD6, 0x5AD6, 0x7BDE, 0x7BDE, 0x7BDE, 0x7BDE
"""
CREDIT = r"""
ADDCR:                            # in place of the call that adds the right half of the copyright line: adds it and our line
    addiu sp, sp, -40
    sw ra, 36(sp)
    sw a0, 20(sp)
    sw a1, 24(sp)
    sw a2, 28(sp)
    sw a3, 32(sp)
    lw t0, 56(sp)
    jal ADDPRIM
    sw t0, 16(sp)
    la a0, CRRECT
    la a1, CRPIC
    jal LOADIMAGE
    nop
    lui t0, %hi(BUFNO)
    lw t0, %lo(BUFNO)(t0)
    la t9, CRED
    sll t1, t0, 3
    sll t0, t0, 5
    addu t0, t0, t1
    addu t9, t9, t0
    lw a1, 24(sp)
    lw a0, 20(sp)
    lw t1, 4(a1)                  # same brightness as the copyright line (it fades)
    lw a2, 28(sp)
    lw a3, 32(sp)
    sw t1, 4(t9)
    lw t0, 56(sp)
    move a1, t9
    jal ADDPRIM
    sw t0, 16(sp)
    lw ra, 36(sp)
    nop
    jr ra
    addiu sp, sp, 40
CRED:
    .word 0x09000000, 0x2C808080, 0x0052FF80, 0x7B81F000, 0x0052007F, 0x000FF0FF, 0x0061FF80, 0x0000FF00, 0x0061007F, 0x0000FFFF
    .word 0x09000000, 0x2C808080, 0x0052FF80, 0x7B81F000, 0x0052007F, 0x000FF0FF, 0x0061FF80, 0x0000FF00, 0x0061007F, 0x0000FFFF
CRRECT:
    .half 960, 240, 64, 16
CRPIC:
@CRPIC@
"""
CREDITSITES = {1: (0x800851DC, 0x800853F8), 2: (0x80083B70, 0x80083D8C)}


def picture_words():
    import pictures
    b = pictures.credit()
    return '\n'.join('    .word ' + ', '.join('0x%08X' % x for x in struct.unpack_from('<8I', b, i)) for i in range(0, len(b), 32))


def glyph(c, wide):
    """-> columns (16 dots, 2 bits each, top = lowest bits)"""
    k = 4
    f = ImageFont.truetype(FONT, 15 * k)
    adv = f.getlength(c) / k
    im = Image.new('L', (int(adv * k) + 8 * k, 24 * k), 0)
    ImageDraw.Draw(im).text((2 * k, 4 * k - 3 * k), c, fill=255, font=f)
    sx = STRETCH if wide else 1
    w = max(2, round(adv * sx))
    im = im.resize((round(im.width / k * sx), 24), Image.LANCZOS)
    x0 = round(2 * sx)
    im = im.crop((x0, 4, x0 + w, 20))
    return [sum(min(3, round(im.getpixel((x, y)) / 80)) << 2 * y for y in range(16)) for x in range(w)]


_w = {}


def width(t, wide):
    for c in t:
        if (c, wide) not in _w: _w[c, wide] = len(glyph(c, wide))
    return sum(_w[c, wide] for c in t)


def font(chars, wide):
    """-> (glyph table + column numbers, column words)"""
    cols, runs, tab = [0], b'', []
    head = 2 * (len(chars) + 1)
    for c in chars:
        tab.append(head + len(runs))
        for x in glyph(c, wide):
            if x not in cols: cols.append(x)
            runs += bytes((cols.index(x) if cols.index(x) < 255 else near(x, cols),))
        cols = cols[:255]
    tab.append(head + len(runs))
    g = struct.pack('<%dH' % len(tab), *tab) + runs
    return g + bytes(-len(g) % 4), struct.pack('<%dI' % len(cols), *cols)


def near(x, cols):
    d = lambda a, b: sum(abs((a >> 2 * i & 3) - (b >> 2 * i & 3)) for i in range(16))
    return min(range(min(255, len(cols))), key=lambda i: d(x, cols[i]))


def wrap(t, wide):
    """keep given line breaks; otherwise at most the widest line, as even as possible"""
    m = VW if wide else MW
    if '|' in t or width(t, wide) <= m: return t.split('|')
    ws = t.split(' ')
    best = None
    for n in (2, 3):
        import itertools
        for cut in itertools.combinations(range(1, len(ws)), n - 1):
            if any(ws[c][0].isdigit() or ws[c - 1] in ('Lieutenant', 'Captain', 'General', 'Von', 'The') for c in cut) and len(ws) > 4: continue
            p = [0, *cut, len(ws)]
            ls = [' '.join(ws[a:b]) for a, b in zip(p, p[1:])]
            x = [width(l, wide) for l in ls]
            if max(x) <= m and (best is None or max(x) < best[0]): best = (max(x), ls)
        if best: return best[1]
    raise ValueError('too long: ' + t)


def block(d, org, movies, voices, ybottom, credit=False, tiles=4):
    """movies: {file index: cards}, voices: {key: cards}; -> (bytes, labels). ybottom: None = top (battle)"""
    ad = A(d)
    J = lambda a: 0x0C000000 | (a >> 2) & 0x3FFFFFF
    s16 = lambda v: (v & 0xffff) - ((v & 0x8000) << 1)
    w = prog(d); at = lambda a: w[(a - BASE) // 4]
    envb = ((at(ad['FEND'] + 0x28) & 0xffff) << 16) + s16(at(ad['FEND'] + 0x2C)) + 0x3C + 2
    ext = dict(ad, ENVB=envb, JLOADIMAGE=J(ad['LOADIMAGE']), JSTGETNEXT=J(ad['STGETNEXT']))
    vo = bool(voices)
    lines = {False: {}, True: {}}
    # a movie card may carry (rows, y, width): a caption that hides Japanese text burned into the picture; its text is centred in that box
    boxes = {(k, a): x[0] for k, cs in movies.items() for a, z, t, *x in cs if x}; brows = max([3] + [b[0] for b in boxes.values()])
    movies = {k: [c[:3] for c in cs] for k, cs in movies.items()}
    for wide, src in ((False, movies), (True, voices)):
        for k, cs in src.items():
            for a, z, t in cs:
                l = wrap(t, wide); lines[wide][t] = l
                assert len(l) <= (2 if wide else 3), t
                assert max(width(x, wide) for x in l) <= (VW if wide else MW), (k, t, [width(x, wide) for x in l])
    chars = {q: sorted({c for l in lines[q].values() for x in l for c in x}) for q in lines}
    mg, mc = font(chars[False], False) if movies else (b'', b'')
    vg, vc = font(chars[True], True) if vo else (b'', b'')
    c0 = CODE if movies else CODE[:CODE.index('MOVIEW:')] + CODE[CODE.index('LEVEL:'):]      # no movie: no code for movies
    src = c0 + (VOICE.replace('@NT@', str(tiles)) if vo else '') + (CREDIT.replace('@CRPIC@', picture_words()) if credit else '')
    names = ('MTAB', 'VTAB', 'MGLY', 'MCOL', 'VGLY', 'VCOL', 'COLBUF', 'TILES', 'JSTRIP', 'JNEXT', 'TAGA', 'TAGB', 'TAGC')
    code, lab = assemble(src, org, dict(ext, **{n: org for n in names}))
    p = len(code); at_ = {}
    out = bytearray(code)

    def put(n, b):
        while len(out) % 4: out.append(0)
        at_[n] = org + len(out); out.extend(b)
    put('MCOL', mc); put('VCOL', vc); put('MGLY', mg); put('VGLY', vg)
    put('MTAB', bytes(8 * (len(movies) + 1)) if movies else struct.pack('<ii', -1, 0)); put('VTAB', bytes(8 * (len(voices) + 1)))
    pool = {}
    def lists(tab, src, wide, hz, end):
        for n, (k, cs) in enumerate(src.items()):
            while len(out) % 4: out.append(0)
            struct.pack_into('<II', out, at_[tab] - org + 8 * n, k, len(out))
            pos = len(out); out.extend(bytes(8 * len(cs)) + struct.pack('<HHI', 0xffff, 0xffff, 0)); prev = 0
            for a, z, t in cs:
                fa, fz = max(round(a * hz), 0), round(z * hz)
                assert prev <= fa < fz, (k, t, prev, fa, fz); prev = fz
                l = lines[wide][t]; bx3 = None if wide else boxes.get((k, a))
                if bx3: u = bx3[0] - len(l); assert u >= 0 and u % 2 == 0, t; l = [''] * (u // 2) + l + [''] * (u // 2)
                h = 16 * len(l) + 4; tk = (t, *bx3) if bx3 else t
                if (wide, tk) not in pool:
                    pool[wide, tk] = len(out)
                    ws = [width(x, wide) for x in l]; W = 512 if wide else 320
                    bw = (max(ws) + (16 if wide else 10) + 1) // 2 * 2; 
                    if bx3: assert bw <= bx3[2] <= 304, (t, bw); bw = bx3[2]
                    bx = (W - bw) // 4 * 2
                    out.extend((bx // 2, bw // 2))
                    for i, x in enumerate(l + [''] * ((2 - len(l)) if wide else 0)):
                        x0 = ((W512 if wide else 320) - width(x, wide)) // 4 if x else 0
                        out.append(x0); out.extend(chars[wide].index(c) for c in x); out.append(255)
                y = (176 - h) if not wide else 38 if ybottom is None else ybottom - h
                if bx3: y = bx3[1]; assert 0 <= y and y + h <= 180, t
                struct.pack_into('<HHHBB', out, pos, fa, fz, pool[wide, tk], len(l), y); pos += 8
        if tab == 'MTAB' and src: struct.pack_into('<iI', out, at_[tab] - org + 8 * len(src), -1, 0)
    lists('MTAB', movies, False, FPS, 0); lists('VTAB', voices, True, HZ, 0)
    while len(out) % 4: out.append(0)
    # work space: need not be in the file, but the unpacked part is cleared that way
    at_['COLBUF'] = org + len(out); n = 320 * brows if movies else 896
    at_['TILES'] = at_['COLBUF'] + n
    total = len(out) + n + (256 * tiles if vo else 0)
    tag = lambda n, l: n << 24 | (lab[l] & 0xFFFFFF if l else 0xFFFFFF)
    code2, lab2 = assemble(src, org, dict(ext, **at_, JSTRIP=J(lab.get('STRIP', 0)), JNEXT=J(lab.get('NEXT', 0)),
                           **(dict(TAGA=tag(6, 'NODEB'), TAGB=tag(9, 'NODEC'), TAGC=tag(9, None)) if vo else dict(TAGA=0, TAGB=0, TAGC=0))))
    assert lab2 == lab or all(lab2[k] == lab[k] for k in lab if k not in names)
    out[:len(code2)] = code2
    return bytes(out), lab, total


def table(d):
    """file table of the program: [(name, lba, size, offset in the program file)]"""
    e = open(os.path.join(paths.ROOT, 'work', 'disc%d' % d, 'SLPS_011.4%d' % (d + 1)), 'rb').read()
    o = e.index(b'SYSTEM.CNF\0') - 8; r = []
    bcd = lambda v: (v >> 4) * 10 + (v & 15)
    while e[o + 8] >= 0x20 and e[o] < 0x75:
        r.append((e[o + 8:o + 24].split(b'\0')[0].decode(), (bcd(e[o]) * 60 + bcd(e[o + 1])) * 75 + bcd(e[o + 2]) - 150,
                  struct.unpack_from('<I', e, o + 4)[0], o)); o += 24
    return r


def texts():
    r = []
    if os.environ.get('ZTEST'):       # test disc: every sound shows its own name and running time
        for k in (('str',), ('xa', 'spu')):
            q = {}
            for x in k:
                for f in glob.glob(os.path.join(paths.ROOT, 'work', 'audio', x, '*.wav')):
                    n = os.path.basename(f)[:-4]; l = (os.path.getsize(f) - 44) / (37800 * 4 if x == 'str' else 18900 * 2 if x == 'xa' else 22050)
                    if x == 'str': n = n.split('_f')[0]
                    q[n] = [[t + .05, min(t + 5, l + .3), '%s|%d s of %d s' % (n.replace('_', ' '), t, l)] for t in range(0, max(1, min(int(l), 60)), 5)]
            r.append(q)
        return r
    for f in ('movies.json', 'voices.json'):
        p = os.path.join(paths.ROOT, 'script', f)
        r.append(json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {})
    return r


def pick(t, d, k):
    return t.get('disc%d_%s' % (d, k)) or t.get(k) or (t.get('disc1_' + k) if k.startswith('VS_') else None)     # the versus voices are the same on both discs


# versus mode: the programs fill the memory up to the stage data, so the subtitles live in the unused end of the first model's place
# (0x8015F000-0x80187000; largest model file 144,500 bytes). They travel in the blank variables at the program's end; the first
# instruction jumps to MOVER, which carries them over, clears the blank part again and goes on with the program.
VSPLACE, VSEND = 0x80183000, 0x80187000
MOVER = r"""
    la t0, SRC
    la t1, DST
    la t2, SRCEND
    lw t3, PROBE-SRC(t0)
    nop
    beq t3, zero, MVX             # already carried over
    nop
MV:
    lw t3, 0(t0)
    sw zero, 0(t0)
    addiu t0, t0, 4
    sw t3, 0(t1)
    bne t0, t2, MV
    addiu t1, t1, 4
MVX:
    .word @W0@
    .word @W1@
    j ENTRY8
    nop
"""


def versus(d, name, b, w, voices, sites):
    ad = A(d); base = ad['OVL']; J = lambda a: 0x0C000000 | (a >> 2) & 0x3FFFFFF
    tab = table(d); voices = {k: v for k, v in voices.items() if tab[k & 0xffff][0].startswith('VS_')}    # always the same block: code stays the same
    blk, lab, total = block(d, VSPLACE, {}, voices, None); assert VSPLACE + total <= VSEND and len(blk) % 4 == 0 and len(b) % 4 == 0
    assert sites['FEND'] and not sites['MOVIE'] and not sites['NARR'], name
    src = base + len(b) - len(blk); assert not any(b[-len(blk) - 64:]), name
    stub = base + (len(b) + 15 & ~15)
    assert w[0] == 0x27BDFFE8 and w[1] >> 16 == 0x3C04
    code, _ = assemble(MOVER.replace('@W0@', hex(w[0])).replace('@W1@', hex(w[1])), stub,
                       dict(SRC=src, DST=VSPLACE, SRCEND=src + len(blk), PROBE=src + lab['DRAW'] - VSPLACE, ENTRY8=base + 8))
    assert stub + len(code) <= LIMIT
    w[0], w[1] = 0x08000000 | (stub >> 2) & 0x3FFFFFF, 0
    for i in sites['FEND']: w[i] = J(lab['DRAW'])
    out = struct.pack('<%dI' % len(w), *w)
    return (out[:-len(blk)] + blk).ljust(stub - base, b'\0') + code, dict(movies=0, voices=len(voices), size=len(blk), spare=VSEND - VSPLACE - total)


def part(d, path, b, tx=None):
    """one unpacked program part -> patched part (or the same bytes)"""
    import jd
    mv, vo = tx or texts(); ad = A(d); base = ad['OVL']; tab = table(d)
    w = list(struct.unpack('<%dI' % (len(b) // 4), b[:len(b) // 4 * 4]))
    J = lambda a: 0x0C000000 | (a >> 2) & 0x3FFFFFF
    sites = {k: [i for i, x in enumerate(w) if x == J(ad[k])] for k in ('MOVIE', 'FEND', 'NARR')}
    name = os.path.basename(path)
    movies, unknown = {}, False
    for i in sites['MOVIE']:
        n = [x & 0xffff for x in w[i - 8:i + 2] if x >> 16 == 0x2404]
        if n and tab[n[-1]][0].endswith('.STR'):
            movies[n[-1]] = pick(mv, d, tab[n[-1]][0][:-4])
        else: unknown = True
    if unknown: movies = {i: pick(mv, d, t[0][:-4]) for i, t in enumerate(tab) if t[0].endswith('.STR')}
    movies = {k: v for k, v in movies.items() if v}
    voices = {}
    have = set(w)
    for i, t in enumerate(tab):
        n = t[0].split('.')[0]
        if t[0].endswith('.XA') and not name.startswith(('B', 'T')):
            for f in range(1, 3):
                for c in range(32):
                    k = i | f << 16 | c << 24; cs = pick(vo, d, '%s_f%dc%d' % (n, f, c))
                    if cs and k in have: voices[k] = cs
        if name.startswith('B') and t[0] == 'W' + name[1:].split('.')[0] + '.JD':
            f = glob.glob(os.path.join(paths.ROOT, 'work', 'disc%d' % d, '**', t[0]), recursive=True)[0]
            q = open(f, 'rb').read(); cnt = struct.unpack_from('<I', q, 4)[0]
            offs = [4 * (cnt + 2)] + [4 * x for x in struct.unpack_from('<%dI' % (cnt - 1), q, 12)]
            for m, o in enumerate(offs):
                cs = pick(vo, d, '%s_%d' % (n, m))
                assert 0x8011F000 + o in have, (name, m)      # the briefing's own table has this address
                if cs: voices[0x8011F000 + o] = cs
    if name == 'ED.OLP':
        import pictures
        assert not movies and not voices and not sites['MOVIE']; return pictures.staffprogram(b), dict(movies=0, voices=0, size=0, spare=0)
    if not movies and not voices and name != 'TITLE.OLP': return b, None
    if '/VS/' in path.replace('\\', '/'): return versus(d, name, b, w, voices, sites)
    org = base + (len(b) + 15 & ~15)
    if name.startswith('T'): org = 0x800C9F00 if d == 1 else 0x800C9F00
    blk, lab, total = block(d, org, movies, voices, 206 if name.startswith('B') else None, name == 'TITLE.OLP')
    if name == 'TITLE.OLP':
        for a in CREDITSITES[d]: assert w[(a - base) // 4] == J(ad['ADDPRIM']), hex(a); w[(a - base) // 4] = J(lab['ADDCR'])
    lim = 0x800AF000 if name.startswith('B') else LIMIT
    if org + total > lim: blk, lab, total = block(d, org, movies, voices, 206 if name.startswith('B') else None, name == 'TITLE.OLP', 2)
    assert org + total <= lim, '%s: %d bytes too many' % (name, org + total - lim)
    if movies:
        for i in sites['MOVIE']: w[i] = J(lab['MOVIEW'])
    if voices:
        for i in sites['FEND']: w[i] = J(lab['DRAW'])
        for i in sites['NARR']: w[i] = J(lab['NSTART'])
    out = struct.pack('<%dI' % len(w), *w) + b[len(w) * 4:]
    return out.ljust(org - base, b'\0') + blk, dict(movies=len(movies), voices=len(voices), size=len(blk), spare=lim - org - total)


CHUNK = 8192


def tokens(job):
    """(data, start, end) -> tokens (literal: int; copy: (distance, length)) of data[start:end], cheapest parse; remembered in work/cache"""
    import hashlib, pickle
    d, a, z = job; h0 = max(0, a - 1024); d = d[h0:z]; a -= h0
    p = os.path.join(paths.ROOT, 'work', 'cache', hashlib.sha1(b'%d ' % a + d).hexdigest())
    if os.path.exists(p):
        try: return pickle.load(open(p, 'rb'))
        except OSError: pass                      # another process is just putting it there: work it out again
    n = len(d); best = [(0, 0)] * n; heads = {}
    for i in range(n - 2):
        k = d[i:i + 3]
        if i >= a:
            bl = bd = 0; m = min(66, n - i)
            for j in reversed(heads.get(k, ())):
                if i - j > 1024: break
                if bl and d[j:j + bl + 1] != d[i:i + bl + 1]: continue
                l = 3
                while l < m and d[j + l] == d[i + l]: l += 1
                if l > bl:
                    bl, bd = l, i - j
                    if l == m: break
            best[i] = (bl, bd)
        heads.setdefault(k, []).append(i)
    cost = [0] * (n + 1); step = [1] * n
    for i in range(n - 1, a - 1, -1):
        c, s = cost[i + 1] + 9, 1
        for l in range(3, best[i][0] + 1):
            if cost[i + l] + 17 < c: c, s = cost[i + l] + 17, l
        cost[i], step[i] = c, s
    t, i = [], a
    while i < n:
        t.append(d[i] if step[i] == 1 else (best[i][1], step[i])); i += step[i]
    os.makedirs(os.path.dirname(p), exist_ok=True); q = p + '.%d' % os.getpid()
    
    with open(q, 'wb') as f: pickle.dump(t, f)
    try: os.replace(q, p)
    except OSError: os.remove(q)
    return t


def emit(t):
    out = bytearray(b'\xfa' + len(t).to_bytes(3, 'little'))
    for i in range(0, len(t), 8):
        f, b = 0, bytearray()
        for k, x in enumerate(t[i:i + 8]):
            if isinstance(x, int): b.append(x)
            else: f |= 0x80 >> k; v = x[0] - 1; b += bytes((v & 255, v >> 8 | (x[1] - 3) << 2))
        out.append(f); out += b
    return bytes(out)


def keep(packed, new):
    """tokens for new data that keep the original's packing wherever its bytes still come out right; around a change the count of tokens is brought
    back in step (groups of 8 share a flag byte), so the rest of the packed file stays byte for byte the same: small patches"""
    count = int.from_bytes(packed[1:4], 'little'); p = 4; pos = 0; out = []; drift = 0
    for t in range(count):
        if t & 7 == 0: f = packed[p]; p += 1
        if f << (t & 7) & 0x80:
            a, c = packed[p], packed[p + 1]; p += 2; x = ((a | (c & 3) << 8) + 1, (c >> 2) + 3); l = x[1]
            ok = all(new[pos + i] == new[pos + i - x[0]] for i in range(l))
        else: x = packed[p]; p += 1; l = 1; ok = True; x = new[pos]
        if not ok: q = tokens((new, pos, pos + l)); out += q; drift += len(q) - 1
        elif drift % 8 and l == 3 and drift % 8 <= 6: out += new[pos:pos + 3]; drift += 2
        elif drift % 8 and l > 3: out += [new[pos], (x[0], l - 1)]; drift += 1
        else: out.append(x)
        pos += l
    for a in range(pos, len(new), CHUNK): out += tokens((new, a, min(a + CHUNK, len(new))))
    return out


def packlike(x):
    """like the original wherever possible, but never more disc sectors than the tightest packing: the end of the file is packed tightly as far as needed"""
    f, n = x; k = keep(open(f, 'rb').read(), n); t = [y for a in range(0, len(n), CHUNK) for y in tokens((n, a, min(a + CHUNK, len(n))))]
    size = lambda q: 1 if isinstance(q, int) else q[1]
    q, room = emit(k), (len(emit(t)) + 2047) // 2048 * 2048
    if len(q) <= room: return q
    end, pos, bits = {}, len(n), 0                # place in the data -> (tokens left, bits) of the tight packing from there on
    for i in range(len(t) - 1, -1, -1): pos -= size(t[i]); bits += 9 if isinstance(t[i], int) else 17; end[pos] = i, bits
    pos = bits = 0; best = 0, 0
    for i, y in enumerate(k):
        if pos in end and bits + end[pos][1] <= (room - 6) * 8: best = i, end[pos][0]
        pos += size(y); bits += 9 if isinstance(y, int) else 17
    q = emit(k[:best[0]] + t[best[1]:]); assert len(q) <= room; return q


def parts(d, tx=None, log=print):
    """-> {disc path: new packed file}"""
    import zim
    from multiprocessing.pool import ThreadPool
    r, jobs = {}, []
    for f in sorted(glob.glob(os.path.join(paths.ROOT, 'work', 'disc%d' % d, '**', '*.OLP'), recursive=True)):
        rel = os.path.relpath(f, os.path.join(paths.ROOT, 'work', 'disc%d' % d)).replace('\\', '/')
        b = zim.unpack(open(f, 'rb').read(), 0)
        n, info = part(d, f, b, tx)
        if info: jobs.append((rel, n)); log and log(d, rel, info)
    from multiprocessing import Pool
    with Pool(6) as p: z = p.map(packlike, [(os.path.join(paths.ROOT, 'work', 'disc%d' % d, rel), n) for rel, n in jobs], 2)
    for (_, n), q in zip(jobs, z): assert zim.unpack(q, 0) == n
    for (rel, n), q in zip(jobs, z):
        r['/' + rel] = q
    return r


if __name__ == '__main__':
    for d in (1, 2): parts(d)
