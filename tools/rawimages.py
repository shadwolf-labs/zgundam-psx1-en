"""Find pictures stored raw inside the programs (not TIM files): LoadImage calls whose rectangle and source are
constants (rect halfwords stored just before, source built with lui/addiu a1). Renders each as 4-bit, 8-bit
(grey ramp) and 16-bit, so Japanese text can be spotted.   python -X utf8 tools/rawimages.py -> captures/raw/
"""
import os
import struct
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import exefind

EXES = ['BOOT', 'TITLE', 'SELECT'] + exefind.EXES


def scan(name):
    path = os.path.join(paths.DISCDIR, 'EXE', name + '.EXE')
    d = open(path, 'rb').read()
    base = struct.unpack_from('<I', d, 24)[0] - 0x800
    li = exefind.search(d, base, *exefind.sigs()['LOADIMAGE'])
    if not li:
        return []
    jal = 0x0C000000 | (li[0] >> 2) & 0x3FFFFFF
    out = []
    for o in range(0x800, len(d) - 4, 4):
        if struct.unpack_from('<I', d, o)[0] != jal:
            continue
        regs, rect, a1 = {}, {}, None
        for p in range(o - 4 * 24, o, 4):
            w = struct.unpack_from('<I', d, p)[0]
            op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
            if op == 13 and rs == 0:              # ori rt, zero, imm
                regs[rt] = imm
            elif op == 9 and rs == 0:             # addiu rt, zero, imm
                regs[rt] = imm - 0x10000 if imm & 0x8000 else imm
            elif op == 41 and rt == 0:            # sh zero, off(fp)
                rect[imm] = 0
            elif op == 41 and rt in regs:         # sh rt, off(fp)
                rect[imm] = regs[rt]
            elif op == 15 and rt == 5:
                a1 = imm << 16
            elif op == 9 and rt == 5 and rs == 5 and a1 is not None:
                a1 += imm - 0x10000 if imm & 0x8000 else imm
        ks = sorted(rect)
        for k in ks:
            if all(k + 2 * i in rect for i in range(4)):
                x, y, w_, h = (rect[k + 2 * i] for i in range(4))
                if a1 and 0 < w_ <= 1024 and 0 < h <= 512:
                    out.append((base + o, x, y, w_, h, a1, d[a1 - base:a1 - base + 2 * w_ * h]))
                break
    return out


def render(data, w, h, mode):
    if mode == 16:
        im = Image.new('RGB', (w, h))
        v = struct.unpack_from('<%dH' % (w * h), data.ljust(2 * w * h, b'\0'))
        im.putdata([((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3) for c in v])
        return im
    if mode == 8:
        return Image.frombytes('L', (2 * w, h), data.ljust(2 * w * h, b'\0'))
    px = []
    for b in data.ljust(2 * w * h, b'\0'):
        px += [(b & 15) * 17, (b >> 4) * 17]
    im = Image.new('L', (4 * w, h))
    im.putdata(px)
    return im


def main():
    out = os.path.join(paths.ROOT, 'captures', 'raw')
    os.makedirs(out, exist_ok=True)
    seen = set()
    for e in EXES:
        for at, x, y, w, h, src, data in scan(e):
            key = (e, src)
            if key in seen or h <= 1:
                continue
            seen.add(key)
            for m in (4, 8, 16):
                render(data, w, h, m).save(os.path.join(out, '%s_%08x_%d_%d_%dx%d_%d.png' % (e, src, x, y, w, h, m)))
            print(e, hex(at), (x, y, w, h), hex(src))


if __name__ == '__main__':
    main()
