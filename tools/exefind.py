"""Find the movie player and graphics-library routines in each stage program by masked code patterns taken from
S01.EXE (addresses and jal targets masked), and read the addresses they use.

    python -X utf8 -I tools/exefind.py          -> table for every EXE (also used by tools/moviesubs.py: find(data))
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

REF = 'EXE/S01.EXE'
# name: (start, end) in S01 (addresses)
FUNCS = {
    'CALLBACK': (0x800416bc, 0x80041804),     # MDEC done: LoadImage the slice, next DecDCTout / frame done
    'NEXTVLC': (0x80041804, 0x80041888),      # once per frame: strNext + DecDCTvlc + StFreeRing
    'NEXT': (0x80041888, 0x800419d8),         # StGetNext loop, frame number -> FRAMEVAR, movie end check
    'DRAWSYNC': (0x80056810, 0x80056840),
    'LOADIMAGE': (0x80056890, 0x800568cc),
    'DRAWOTAG': (0x80056a84, 0x80056adc),
}


def words(d, base, a, b):
    return [struct.unpack_from('<I', d, a - base + 4 * i)[0] for i in range((b - a) // 4)]


def mask(ws):
    out, hi = [], {}
    for w in ws:
        op, rs, rt = w >> 26, (w >> 21) & 31, (w >> 16) & 31
        m = 0xFFFFFFFF
        if op == 3 or op == 2:
            m = 0xFC000000
        elif op == 0xF:
            m = 0xFFFF0000
            hi[rt] = 4
        elif op >= 8 and (rs == 1 or rs in hi):
            m = 0xFFFF0000
        out.append(m)
        hi = {k: v - 1 for k, v in hi.items() if v > 1}
    return out


def load(name):
    d = open(os.path.join(paths.DISCDIR, name), 'rb').read()
    return d, struct.unpack_from('<I', d, 24)[0] - 0x800


_ref = None


def sigs():
    global _ref
    if _ref is None:
        d, base = load(REF)
        _ref = {}
        for k, (a, b) in FUNCS.items():
            ws = words(d, base, a, b)
            _ref[k] = (ws, mask(ws))
    return _ref


def search(d, base, ws, ms):
    n = len(ws)
    first = ws[0] & ms[0]
    hits = []
    for o in range(0x800, len(d) - 4 * n, 4):
        if struct.unpack_from('<I', d, o)[0] & ms[0] != first:
            continue
        if all(struct.unpack_from('<I', d, o + 4 * i)[0] & ms[i] == ws[i] & ms[i] for i in range(n)):
            hits.append(base + o)
    return hits


def hilo(d, base, a_lui, a_lo):
    hi = struct.unpack_from('<I', d, a_lui - base)[0] & 0xFFFF
    lo = struct.unpack_from('<h', d, a_lo - base)[0]
    return (hi << 16) + lo


def find(d):
    base = struct.unpack_from('<I', d, 24)[0] - 0x800
    out = {}
    for k, (ws, ms) in sigs().items():
        h = search(d, base, ws, ms)
        if len(h) != 1:
            raise SystemExit(f'{k}: {len(h)} matches')
        out[k] = h[0]
    cb, nv, nx = out['CALLBACK'], out['NEXTVLC'], out['NEXT']
    # offsets taken from S01 (relative to the function starts)
    out['LOADIMAGE_CALL'] = cb + (0x80041704 - 0x800416bc)      # jal LoadImage(rect, pixels) in the callback
    out['VLC_CALL'] = nv + (0x80041850 - 0x80041804)            # jal DecDCTvlc, once per frame
    out['FRAMEVAR'] = hilo(d, base, nx + (0x80041980 - 0x80041888), nx + (0x80041984 - 0x80041888))
    out['MOVIEVAR'] = hilo(d, base, nx + (0x80041904 - 0x80041888), nx + (0x80041908 - 0x80041888))
    out['ENDTAB'] = hilo(d, base, nx + (0x80041920 - 0x80041888), nx + (0x80041924 - 0x80041888))
    out['RECT'] = hilo(d, base, cb + (0x8004170c - 0x800416bc), cb + (0x80041710 - 0x800416bc))
    for k in ('LOADIMAGE_CALL', 'VLC_CALL'):
        w = struct.unpack_from('<I', d, out[k] - base)[0]
        assert w >> 26 == 3, k
    assert struct.unpack_from('<I', d, out['LOADIMAGE_CALL'] - base)[0] & 0x3FFFFFF == (out['LOADIMAGE'] >> 2) & 0x3FFFFFF
    out['DECDCTVLC'] = 0x80000000 | (struct.unpack_from('<I', d, out['VLC_CALL'] - base)[0] & 0x3FFFFFF) << 2
    # movie table: name strings at ENDTAB - 0x44, records of 0x60 bytes
    names, i = [], 0
    while True:
        a = out['ENDTAB'] - 0x44 + 0x60 * i
        o = a - base
        s = d[o:o + 0x40].split(b'\0')[0]
        if not s.startswith(b'\\'):
            break
        names.append((s.decode('ascii'), struct.unpack_from('<I', d, o + 0x44)[0]))
        i += 1
    out['MOVIES'] = names
    return out


EXES = ['S01', 'S02', 'S03', 'S05', 'S06', 'S07', 'S08', 'S09', 'S10', 'S11', 'S12', 'S13']

if __name__ == '__main__':
    for e in EXES:
        d, base = load(f'EXE/{e}.EXE')
        f = find(d)
        print(e, ' '.join('%s=%08x' % (k, v) for k, v in f.items() if k != 'MOVIES'))
        print('   ', f['MOVIES'])
