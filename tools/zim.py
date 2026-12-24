"""The game's packer (.ZIM, .OLP, packed items in .JD): 0xFA, u24 number of tokens, then flag bytes (bit 7 first; 1 = copy).
Copy = 2 bytes a, c: distance (a | (c & 3) << 8) + 1, length (c >> 2) + 3.   python -X utf8 -I tools/zim.py FILE OUT
"""
import sys


def unpack(b, start=0, info=False):
    assert b[start] == 0xFA
    count = b[start + 1] | b[start + 2] << 8 | b[start + 3] << 16
    o, p = bytearray(), start + 4
    for t in range(count):
        if t & 7 == 0:
            f = b[p]; p += 1
        if f << (t & 7) & 0x80:
            a, c = b[p], b[p + 1]; p += 2
            d, l = (a | (c & 3) << 8) + 1, (c >> 2) + 3
            if d > len(o):
                raise ValueError('distance %d at %d' % (d, len(o)))
            for _ in range(l):
                o.append(o[-d])
        else:
            o.append(b[p]); p += 1
    return (bytes(o), p - start) if info else bytes(o)


def pack(d):
    """Optimal parse (cost in bits: literal 9, copy 17)."""
    n = len(d)
    best = [(0, 0)] * n                        # longest match at each position
    heads = {}
    for i in range(n):
        k = d[i:i + 3]
        if len(k) == 3:
            bl = bd = 0
            for j in reversed(heads.get(k, ())):
                if i - j > 1024:
                    break
                l = 3
                m = min(66, n - i)
                while l < m and d[j + l] == d[i + l]:
                    l += 1
                if l > bl:
                    bl, bd = l, i - j
                    if l == m:
                        break
            best[i] = (bl, bd)
            heads.setdefault(k, []).append(i)
    cost = [0] * (n + 1)
    step = [1] * n
    for i in range(n - 1, -1, -1):
        c, s = cost[i + 1] + 9, 1
        for l in range(3, best[i][0] + 1):
            if cost[i + l] + 17 < c:
                c, s = cost[i + l] + 17, l
        cost[i], step[i] = c, s
    out = bytearray(b'\xfa\0\0\0')
    i, cnt, fp, tok = 0, 8, 0, 0
    while i < n:
        if cnt == 8:
            fp, cnt = len(out), 0
            out.append(0)
        l = step[i]
        if l > 1:
            x = best[i][1] - 1
            out[fp] |= 0x80 >> cnt
            out += bytes((x & 255, x >> 8 | (l - 3) << 2))
        else:
            out.append(d[i])
        i += l
        cnt += 1
        tok += 1
    out[1:4] = tok.to_bytes(3, 'little')
    return bytes(out)


if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(unpack(open(sys.argv[1], 'rb').read()))
