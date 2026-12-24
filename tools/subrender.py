"""Subtitle drawing shared by the movie subtitles (copied from Patlabor PSX tools/voicesubs.py, unchanged logic):
RENDER_ASM (packed text -> GPU packet chain: black box + letters as solid rectangles, tools/subfont.py font),
wrap (word-wrap to the subtitle width), pairs_pack (byte-pair text packing). Constants: box padding, line height.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SCREEN_W = 320
LH = 12
PADX, PADT, PADB = 5, 2, 3
MAXW = 300

RENDER_ASM = r"""
RENDER:                     # a0 = packed text -> packet chain at PKT (s7 = BASE); uses s0-s6
    addiu sp, sp, -24
    sw ra, 16(sp)
    addiu s6, s7, FONT-BASE
    lw s4, CX2V-BASE(s7)    # twice the centre x of the lines
    addiu a1, s7, TXT-BASE  # unpack the text (byte pairs, codes 128-255) into TXT
    addiu t2, s7, DSTK-BASE
    move t3, t2
D_NEXT:
    beq t3, t2, D_SRC
    nop
    addiu t3, t3, -1
    lbu t0, 0(t3)
    b D_C
    nop
D_SRC:
    lbu t0, 0(a0)
    addiu a0, a0, 1
D_C:
    sltiu t1, t0, 128
    bne t1, zero, D_LIT
    addiu t1, t0, -128
    sll t1, t1, 1
    addiu t4, s7, PAIRS-BASE
    addu t1, t1, t4
    lbu t0, 0(t1)
    lbu t4, 1(t1)
    nop
    sb t4, 0(t3)            # push the second half, go on with the first
    b D_C
    addiu t3, t3, 1
D_LIT:
    sb t0, 0(a1)
    bne t0, zero, D_NEXT
    addiu a1, a1, 1
    addiu t0, s7, TXT-BASE  # line widths -> LWID, lines -> s5, widest -> t5
    addiu t1, s7, LWID-BASE
    move s5, zero
    move t2, zero
    move t5, zero
R_W:
    lbu t3, 0(t0)
    addiu t0, t0, 1
    beq t3, zero, R_WL
    addiu t4, t3, -10
    beq t4, zero, R_WL
    addiu t3, t3, -32
    sltiu t4, t3, 95
    bne t4, zero, R_WC
    nop
    move t3, zero
R_WC:
    addu t4, s6, t3
    lbu t4, 0(t4)
    b R_W
    addu t2, t2, t4
R_WL:                       # end of a line (t3 = 0 at the end of the text)
    sh t2, 0(t1)
    addiu t1, t1, 2
    addiu s5, s5, 1
    sltu t4, t5, t2
    beq t4, zero, R_WN
    nop
    move t5, t2
R_WN:
    bne t3, zero, R_W
    move t2, zero
    sll t0, s5, 3           # lines * LH (12)
    sll t1, s5, 2
    addu t6, t0, t1
    lw s3, BOTV-BASE(s7)    # bottom of the last line
    nop
    subu s3, s3, t6         # s3 = top of the first line
    lw t7, APPV-BASE(s7)
    nop
    bne t7, zero, R_BOX     # APPV: add to the chain built so far (several boxes)
    nop
    addiu s0, s7, PKT-BASE  # chain: s0 = write pointer, s1 = current packet, s2 = words in it
    move s1, s0
    addiu s0, s0, 4
    move s2, zero
R_BOX:
    lhu t7, BOXV+4-BASE(s7) # BOXV: fixed box (x, y, w, h), text top TOPV; width 0 = box around the text
    nop
    beq t7, zero, R_AUTO
    nop
    lh a0, BOXV-BASE(s7)
    lh a1, BOXV+2-BASE(s7)
    move a2, t7
    lhu a3, BOXV+6-BASE(s7)
    lw s3, TOPV-BASE(s7)
    b R_EMB
    nop
R_AUTO:
    subu t0, s4, t5         # box
    sra t0, t0, 1
    addiu a0, t0, MPADX
    addiu a2, t5, PADX2
    addiu a1, s3, MPADT
    addiu a3, t6, PADTB
R_EMB:
    bal EMIT
    lui v1, 0x6000          # black
    addiu t0, s7, LWID-BASE
    sw t0, 8(sp)            # RENDER's frame: 0 pen x, 4 advance, 8 line width pointer
    addiu s5, s7, TXT-BASE
R_LINE:
    lw t1, 8(sp)
    nop
    lhu t0, 0(t1)
    addiu t1, t1, 2
    sw t1, 8(sp)
    subu t0, s4, t0
    sra t0, t0, 1
    sw t0, 0(sp)            # pen x
R_CH:
    lbu t0, 0(s5)
    addiu s5, s5, 1
    beq t0, zero, R_END
    addiu t1, t0, -10
    bne t1, zero, R_GL
    nop
    lw t1, LHV-BASE(s7)     # line height
    nop
    b R_LINE
    addu s3, s3, t1
R_GL:
    addiu t0, t0, -32
    sltiu t1, t0, 95
    bne t1, zero, R_G2
    nop
    move t0, zero
R_G2:
    sll t1, t0, 1
    addu t1, t1, s6
    lhu t2, 96(t1)          # its first rectangle
    lhu t3, 98(t1)          # the next glyph's first
    addu t4, s6, t0
    lbu t4, 0(t4)           # advance
    nop
    sw t4, 4(sp)
R_R:
    beq t2, t3, R_ADV
    sll t5, t2, 2
    addu t5, t5, s6
    lb a0, 288(t5)          # x (signed), y, w, h
    lbu a1, 289(t5)
    lbu a2, 290(t5)
    lbu a3, 291(t5)
    lw t4, 0(sp)
    addu a1, a1, s3
    addu a0, a0, t4
    lui v1, 0x60e8
    bal EMIT
    ori v1, v1, 0xe8e8      # near white
    b R_R
    addiu t2, t2, 1
R_ADV:
    lw t4, 4(sp)
    lw t0, 0(sp)
    nop
    addu t0, t0, t4
    b R_CH
    sw t0, 0(sp)
R_END:
    sll t0, s2, 24          # last packet: its length, end of list
    lui t1, 0x00ff
    ori t1, t1, 0xffff
    or t0, t0, t1
    sw t0, 0(s1)
    lw ra, 16(sp)
    nop
    jr ra
    addiu sp, sp, 24

EMIT:                       # rectangle a0 = x, a1 = y, a2 = w, a3 = h, v1 = command + colour (keeps t0-t5)
    addiu t6, s7, PKTEND-BASE
    sltu t6, s0, t6
    beq t6, zero, EM_R      # packet space full: drop it
    addiu t6, zero, 252
    bne s2, t6, EM_1
    lui t7, 0xfc00          # packet full (252 words): close it, start the next
    lui t8, 0x00ff
    ori t8, t8, 0xffff
    and t9, s0, t8
    or t7, t7, t9
    sw t7, 0(s1)
    move s1, s0
    addiu s0, s0, 4
    move s2, zero
EM_1:
    sw v1, 0(s0)
    sll t7, a1, 16
    andi t9, a0, 0xffff
    or t7, t7, t9
    sw t7, 4(s0)
    sll t8, a3, 16
    or t8, t8, a2
    sw t8, 8(s0)
    addiu s0, s0, 12
    addiu s2, s2, 3
EM_R:
    jr ra
    nop


RVARS:                      # RENDER's settings (the defaults draw one card centred above BOTV)
CX2V:
    .word SCREEN_W
APPV:
    .word 0
TOPV:
    .word 0
LHV:
    .word LH
BOXV:
    .word 0
    .word 0
"""


def wrap(text, maxlines=3):
    import subfont
    words = text.replace('|', ' | ').split()
    lines, cur = [], ''
    for w in words:
        if w == '|':
            lines.append(cur)
            cur = ''
            continue
        t = (cur + ' ' + w).strip()
        if subfont.width(t, False) <= MAXW:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    lines = [l for l in lines if l]
    if len(lines) == 2:     # balance two lines
        ws = text.replace('|', ' ').split()
        best = None
        for i in range(1, len(ws)):
            a, b = ' '.join(ws[:i]), ' '.join(ws[i:])
            w = max(subfont.width(a, False), subfont.width(b, False))
            if w <= MAXW and (best is None or w < best[0]):
                best = (w, [a, b])
        if best and '|' not in text:
            lines = best[1]
    assert len(lines) <= maxlines, text
    return lines


def pairs_pack(texts):
    """Byte-pair packing: codes 128-255 stand for two codes. -> (pair table 256 bytes, packed texts)."""
    seqs = [list(t) for t in texts]
    table = []
    for code in range(128, 256):
        cnt = {}
        for s in seqs:
            for a, b in zip(s, s[1:]):
                cnt[(a, b)] = cnt.get((a, b), 0) + 1
        if not cnt:
            break
        (a, b), n = max(cnt.items(), key=lambda kv: kv[1])
        if n < 3:
            break
        table.append((a, b))
        for i, s in enumerate(seqs):
            o, j = [], 0
            while j < len(s):
                if j + 1 < len(s) and s[j] == a and s[j + 1] == b:
                    o.append(code)
                    j += 2
                else:
                    o.append(s[j])
                    j += 1
            seqs[i] = o
    pt = bytearray(256)
    for k, (a, b) in enumerate(table):
        pt[2 * k], pt[2 * k + 1] = a, b
    return bytes(pt), [bytes(s) + b'\0' for s in seqs]


