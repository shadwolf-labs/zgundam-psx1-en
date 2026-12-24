"""The game's file compression (IMG, TTL, VEW, BIN, HED, LMD ...). NOTES.md "Compression".

u16 LE number of tokens; then flag bytes (MSB first, 1 = copy) each followed by its 8 tokens:
literal = 1 byte; copy = 2 bytes, big-endian: 6 bits length-1, 10 bits distance-1.
  python -X utf8 -I tools/lz.py unpack IN OUT | test DIR     (test: unpack every file, report bytes left over)
"""
import os
import sys


def unpack(b, pos=0):
    """-> (data, end position)"""
    n = b[pos] | b[pos + 1] << 8
    pos += 2
    out = bytearray()
    fl = left = 0
    for _ in range(n):
        if not left:
            fl, left = b[pos], 8
            pos += 1
        if fl & 0x80:
            v = b[pos] << 8 | b[pos + 1]
            pos += 2
            ln, src = (v >> 10) + 1, len(out) - (v & 1023) - 1
            if src < 0:
                raise ValueError('bad copy')
            for i in range(ln):
                out.append(out[src + i])
        else:
            out.append(b[pos])
            pos += 1
        fl = fl << 1 & 255
        left -= 1
    return bytes(out), pos


def pack(d):
    """Greedy packer with one-step lazy matching; same format."""
    toks, heads, i, n = [], {}, 0, len(d)

    def best(i):
        bl = bd = 0
        for j in reversed(heads.get(d[i:i + 3], ())):
            if i - j > 1024:
                break
            k = 3
            m = min(64, n - i)
            while k < m and d[j + k] == d[i + k]:
                k += 1
            if k > bl:
                bl, bd = k, i - j
                if k == m:
                    break
        return bl, bd

    def add(i):
        heads.setdefault(d[i:i + 3], []).append(i)
    while i < n:
        bl, bd = best(i) if i + 3 <= n else (0, 0)
        add(i)
        if bl >= 3 and bl < 64 and i + 4 <= n and best(i + 1)[0] > bl:
            bl = 0
        if bl >= 3:
            v = (bl - 1) << 10 | (bd - 1)
            toks.append(bytes((v >> 8, v & 255)))
            for k in range(1, bl):
                add(i + k)
            i += bl
        else:
            toks.append(d[i:i + 1])
            i += 1
    assert len(toks) < 65536, 'too many tokens'
    out = bytearray((len(toks) & 255, len(toks) >> 8))
    for k in range(0, len(toks), 8):
        g = toks[k:k + 8]
        out.append(sum(0x80 >> j for j, t in enumerate(g) if len(t) == 2))
        out += b''.join(g)
    return bytes(out)


if __name__ == '__main__':
    if sys.argv[1] == 'unpack':
        open(sys.argv[3], 'wb').write(unpack(open(sys.argv[2], 'rb').read())[0])
    else:
        for dp, _, fs in os.walk(sys.argv[2]):
            for f in sorted(fs):
                b = open(os.path.join(dp, f), 'rb').read()
                try:
                    o, e = unpack(b)
                    r = pack(o)
                    print(f, len(b), '->', len(o), 'left', len(b) - e, 'repacked', len(r), unpack(r)[0] == o)
                except (ValueError, IndexError) as x:
                    print(f, len(b), 'FAILS', x)
