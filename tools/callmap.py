"""Find library functions by their strings, and callers.  python tools/callmap.py 1|2 callers ADDR ... | lib
Program at 0x8000f800; every overlay (work/un/*.OLP.0.bin) loads at OVL."""
import struct, sys, glob
OVL = {1: 0x8006a8b8, 2: None}
def words(b): return struct.unpack('<%dI' % (len(b) // 4), b[:len(b) // 4 * 4])
def load(disc):
    exe = open('work/disc%d/SLPS_011.4%d' % (disc, disc + 1), 'rb').read()
    return exe, 0x8000f800
def callers(w, base, t):
    j = 0x0C000000 | (t >> 2) & 0x3FFFFFF
    return [base + 4 * i for i, x in enumerate(w) if x == j]
def func(w, base, a):
    i = (a - base) // 4
    while not (w[i] >> 16 == 0x27BD and w[i] & 0x8000): i -= 1
    return base + 4 * i
if __name__ == '__main__':
    disc = int(sys.argv[1]); e, b = load(disc); w = words(e)
    for t in sys.argv[2:]:
        t = int(t, 16)
        print(hex(t), 'exe:', [(hex(c), 'in ' + hex(func(w, b, c))) for c in callers(w, b, t)])
        for f in ('TITLE/TITLE', 'STORY/01A/B01A', 'STORY/01A/G01A', 'VS/LINK/LP') if disc == 1 else ():
            x = words(open('work/un/disc1/%s.OLP.0.bin' % f, 'rb').read())
            c = callers(x, OVL[1], t)
            if c: print('   ', f, [hex(k) for k in c])
