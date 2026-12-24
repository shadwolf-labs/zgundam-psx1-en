"""Find code that builds an address (lui hi + addiu/ori/lw/sw lo) in a PS-X EXE.
  python -X utf8 -I tools/xref.py FILE.EXE ADDR_HEX [ADDR_HEX ...]      (or a string: s:TEXT)
"""
import struct, sys
d = open(sys.argv[1], 'rb').read()
base = struct.unpack_from('<I', d, 24)[0] - 0x800
def ws():
    for o in range(0x800, len(d) - 3, 4):
        yield o, struct.unpack_from('<I', d, o)[0]
W = list(ws())
for a in sys.argv[2:]:
    if a.startswith('s:'):
        k = d.find(a[2:].encode()); t = base + k
        print('string', a[2:], 'at', hex(t))
    else:
        t = int(a, 16)
    hi, lo = (t + 0x8000) >> 16, t & 0xFFFF
    for i, (o, w) in enumerate(W):
        if w >> 26 == 0xF and w & 0xFFFF == hi:
            r = (w >> 16) & 31
            for o2, w2 in W[i + 1:i + 12]:
                if (w2 >> 21) & 31 == r and w2 & 0xFFFF == lo and w2 >> 26 in (8, 9, 13, 0x23, 0x2b, 0x21, 0x25, 0x20, 0x24, 0x29, 0x28):
                    print(hex(t), 'used at', hex(base + o2))
                    break
