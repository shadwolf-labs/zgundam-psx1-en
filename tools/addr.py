"""Addresses of the main program's functions and variables on both discs.  python tools/addr.py  -> table (disc 2 found by pattern)
A(disc) -> dict.  Functions: matched as instruction patterns with addresses masked; variables: read from the same instructions."""
import struct, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x8000f800
F1 = dict(MOVIE=0x80013924, MOVSETUP=0x80013C7C, STRIPCB=0x80013D6C, NEXTW=0x80014020, LOAD=0x80014450, UNPACK=0x80016DD0,
          VOICE=0x800179BC, VSTOP=0x80017A30, VPOLL=0x80017A80, SE=0x80017DAC, NARR=0x80019DB8, FBEGIN=0x8001DA98, FEND=0x8001DB94,
          LOADIMAGE=0x80035014, DRAWSYNC=0x80034D50, DRAWOTAG=0x80035350, VSYNC=0x8002EFC0, STGETNEXT=0x80032604, ADDPRIM=0x8001CE9C)
# variables: name -> (function, offset of lui or gp instruction, kind)
_c = {}
def prog(d):
    if d not in _c:
        b = open(os.path.join(ROOT, 'work', 'disc%d' % d, 'SLPS_011.4%d' % (d + 1)), 'rb').read()
        _c[d] = struct.unpack('<%dI' % (len(b) // 4), b[:len(b) // 4 * 4])
    return _c[d]
def mask(w):
    op = w >> 26
    if op in (2, 3): return w & 0xFC000000
    if op == 15 or (op >= 8 and (w >> 21 & 31) != 29): return w & 0xFFFF0000
    return w
def find(d, a, n=48):
    p = [mask(x) for x in prog(1)[(a - BASE) // 4:(a - BASE) // 4 + n]]
    m = [mask(x) for x in prog(d)]
    return [BASE + 4 * i for i in range(len(m) - n) if m[i] == p[0] and m[i:i + n] == p]
def A(d):
    r = {}
    for k, a in F1.items():
        if d == 1: r[k] = a; continue
        for n in (60, 40, 28, 20, 14, 10, 8):
            h = find(d, a, n)
            if len(h) == 1: break
        r[k] = h[0] if len(h) == 1 else h
    w = prog(d); at = lambda a: w[(a - BASE) // 4]
    s16 = lambda v: (v & 0xffff) - ((v & 0x8000) << 1)
    pair = lambda a, b: ((at(a) & 0xffff) << 16) + s16(at(b))
    e = struct.unpack_from('<I', struct.pack('<I', w[4]))[0]
    r['OVL'] = pair(e + 8, e + 12)
    for i in range(80):
        if at(e + 4 * i) >> 16 == 0x3C1C: r['GP'] = pair(e + 4 * i, e + 4 * i + 4); break
    v = r['VOICE']; g = r['GP']
    r['CDFLAG'] = pair(v + 8, v + 0xC)
    r['VREC'] = g + s16(at(v + 0x34)); r['VSTATE'] = g + s16(at(v + 0x4C)); r['VT0'] = g + s16(at(r['VPOLL'] + 0x16C))
    r['NSTATE'] = g + s16(at(r['NARR'] + 4))
    r['BUFNO'] = pair(r['FBEGIN'], r['FBEGIN'] + 4)
    r['STRIPSITE'] = r['STRIPCB'] + (0x80013F7C - 0x80013D6C); r['NEXTSITE'] = r['NEXTW'] + (0x8001403C - 0x80014020)
    return r
if __name__ == '__main__':
    a, b = A(1), A(2)
    for k in a: print('%-10s %s %s' % (k, hex(a[k]), hex(b[k]) if isinstance(b[k], int) else [hex(x) for x in b[k]]))
    for d, r in ((1, a), (2, b)):
        jal = lambda s: hex(0x80000000 | (prog(d)[(s - BASE) // 4] & 0x3ffffff) << 2)
        print(d, 'strip site ->', jal(r['STRIPSITE']), 'next site ->', jal(r['NEXTSITE']))
