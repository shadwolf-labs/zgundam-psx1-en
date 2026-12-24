"""JOIN containers (.JD): "JOIN", u32 count, u32 header size in words, (count-1) u32 = word position of items 2..n.
Item 1 starts right after the header.   python -X utf8 -I tools/jd.py [FILE.JD ...]   -> list items with a guess of the type
"""
import glob, os, struct, sys


def items(b):
    assert b[:4] == b'JOIN'
    n, h = struct.unpack_from('<II', b, 4)
    pos = [h] + list(struct.unpack_from('<%dI' % (n - 1), b, 12)) + [len(b) // 4]
    return [b[a * 4:z * 4] for a, z in zip(pos, pos[1:])]


def join(parts):
    n = len(parts)
    h = n + 2
    pos, out = [], b''
    for p in parts:
        assert len(p) % 4 == 0
        pos.append(h + len(out) // 4)
        out += p
    return b'JOIN' + struct.pack('<II', n, h) + struct.pack('<%dI' % (n - 1), *pos[1:]) + out


def is_adpcm(b):
    n = min(len(b) // 16, 400)
    if n < 20:
        return False
    return sum((b[i * 16] >> 4) < 5 and (b[i * 16] & 15) < 13 and b[i * 16 + 1] < 8 for i in range(n)) > n * .97


def kind(b):
    if len(b) >= 12 and b[:4] == b'\x10\0\0\0' and struct.unpack_from('<I', b, 4)[0] & ~0xF == 0:
        return 'TIM'
    if b[:4] == b'pBAV':
        return 'VH'
    if b[:4] == b'pQES':
        return 'SEQ'
    if is_adpcm(b):
        return 'ADPCM'
    return '? ' + b[:16].hex()


if __name__ == '__main__':
    for f in sys.argv[1:] or sorted(glob.glob('work/disc[12]/**/*.JD', recursive=True)):
        b = open(f, 'rb').read()
        print(f, len(b))
        for i, p in enumerate(items(b)):
            print('   ', i, len(p), kind(p))
        assert join(items(b)) == b[:len(b) // 4 * 4], f
