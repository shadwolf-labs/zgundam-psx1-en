"""Build a test disc: a NEW copy of an original data track with some files changed. The originals are only read.
  python -X utf8 tools/build_disc.py NAME [1] [2] [--jump D:EPISODE]      -> test_NAME/ (.bin + .cue per disc)
Files are found by the game through a table in its program (position + size), so a file that grew may move: into the 150
empty sectors at the end of the data track or into the place of a file that moved. Program table and ISO directory are both changed."""
import os, re, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, zsubs
from cdsector import fix_form1
from disc import Disc

SECTOR = 2352
secs = lambda n: (n + 2047) // 2048


def msf(lba):
    a = lba + 150
    bcd = lambda v: (v // 10) << 4 | v % 10
    return bytes((bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75)))


def sector(lba, data, last):
    s = bytearray(SECTOR)
    s[0:12] = b'\0' + b'\xff' * 10 + b'\0'
    s[12:16] = msf(lba) + b'\2'
    s[16:24] = bytes((0, 0, 0x89 if last else 8, 0)) * 2
    s[24:24 + len(data)] = data
    fix_form1(s)
    return s


def spare(n, recs, count=12):
    """[(file, identical file close by)]: the `count` pairs of identical G...VB / E...VB banks that lie closest together"""
    import hashlib
    g = {}
    for p, (l, s) in recs.items():
        if p.endswith('.VB') and s == 259376 or p.endswith('.VB') and secs(s) == 127:
            h = hashlib.sha1(open(os.path.join(paths.ROOT, 'work', 'disc%d' % n, *p.split('/')[1:]), 'rb').read()).digest()
            g.setdefault(h, []).append((l, p))
    v = sorted(max(g.values(), key=len)); r = []
    pairs = sorted((b[0] - a[0], b[1], a[1]) for a, b in zip(v[::2], v[1::2]))
    return [(b, a) for _, b, a in pairs[:count if n == 1 else 8]]


def build(name, n, files, log=print):
    """files: {'/STORY/01A/G01A.OLP': new bytes}; returns the cue's path"""
    src = paths.BIN if n == 1 else paths.BIN2
    out_dir = os.path.join(paths.ROOT, 'test_' + name); os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, 'ZGundam_%s_disc%d.bin' % (name, n))
    shutil.copyfile(src, out); os.chmod(out, 0o644)
    cue = open((paths.DISC if n == 1 else paths.DISC2), encoding='utf-8').read()
    cue = re.sub(r'FILE "([^"]*)"', lambda m: 'FILE "%s"' % (os.path.basename(out) if 'Track 01' in m[1] or m[1] == os.path.basename(src)
                                                             else os.path.abspath(os.path.join(paths.ROOT, m[1]))), cue)
    open(out[:-4] + '.cue', 'w', encoding='utf-8').write(cue)
    d = Disc(src)
    recs = {nm.split(';')[0]: (lba, size) for nm, lba, size, isdir, xa in d.walk()}
    exe = '/SLPS_011.4%d' % (n + 1)
    prg = bytearray(files.pop(exe, None) or open(os.path.join(paths.ROOT, 'work', 'disc%d' % n, exe[1:]), 'rb').read())
    tab = {lba: (nm, size, o) for nm, lba, size, o in zsubs.table(n)}
    f = open(out, 'r+b')

    def put(lba, data):
        for k in range(secs(len(data))):
            a = bytes(data[k * 2048:(k + 1) * 2048]).ljust(2048, b'\0')
            f.seek((lba + k) * SECTOR); f.write(sector(lba + k, a, k == secs(len(data)) - 1))

    end = max(l + secs(s) for l, s in recs.values() if l < d.sectors)
    assert all(not any(d.raw(k)[24:2072]) for k in range(end, d.sectors))
    holes, moved = [[end, d.sectors - end]], {}
    for path, twin in spare(n, recs):              # identical sound banks share one copy: its place becomes free
        lba, size = recs[path]; new = recs[twin][0]
        nm, tsize, o = tab[lba]; prg[o:o + 3] = msf(new); moved[path] = (new, size); holes.append([lba, secs(size)])
    def merge(h):                                  # free places side by side become one
        h = [list(x) for x in sorted(h) if x[1]]; k = 1
        while k < len(h):
            if sum(h[k - 1]) == h[k][0]: h[k - 1][1] += h.pop(k)[1]
            else: k += 1
        return h
    holes = merge(holes + [[recs[p][0], secs(recs[p][1])] for p, x in files.items() if secs(len(x)) > secs(recs[p][1])])     # all grown files leave their places
    for path, data in sorted(files.items(), key=lambda x: -secs(len(x[1]))):
        lba, size = recs[path]; need = secs(len(data)); new = lba
        assert need <= secs(size) or path.endswith('.OLP') or path.rsplit('/', 1)[1][0] == 'T' and '/TITLE' not in path, path + ' takes more sectors than before'
        if need > secs(size):
            h = min((h for h in holes if h[1] >= need), key=lambda h: h[1], default=None)
            assert h, 'no room on the disc for ' + path
            new = h[0]; h[0] += need; h[1] -= need
        put(new, data)
        nm, tsize, o = tab[lba]
        assert nm == path.split('/')[-1] and tsize == size, (path, nm)
        prg[o:o + 3] = msf(new); struct.pack_into('<I', prg, o + 4, len(data))
        moved[path] = (new, len(data))
    # directory records
    for folder in {p.rsplit('/', 1)[0] + '/' for p in moved}:
        dl, dsize = recs[folder]
        for s in range(secs(dsize)):
            b = bytearray(d.raw(dl + s)); pos = 24
            while pos < 24 + 2048 and b[pos]:
                nm = bytes(b[pos + 33:pos + 33 + b[pos + 32]]).decode('latin1').split(';')[0]
                if folder + nm in moved:
                    l, z = moved[folder + nm]
                    struct.pack_into('<I', b, pos + 2, l); struct.pack_into('>I', b, pos + 6, l)
                    struct.pack_into('<I', b, pos + 10, z); struct.pack_into('>I', b, pos + 14, z)
                pos += b[pos]
            fix_form1(b); f.seek((dl + s) * SECTOR); f.write(b)
    assert len(prg) == recs[exe][1]
    for k in range(secs(len(prg))):
        a = bytes(prg[k * 2048:(k + 1) * 2048]).ljust(2048, b'\0'); s = bytearray(d.raw(recs[exe][0] + k))
        if a != bytes(s[24:2072]): s[24:2072] = a; fix_form1(s); f.seek((recs[exe][0] + k) * SECTOR); f.write(s)
    f.close()
    log('disc %d: %d files changed, %d moved, largest free place %d sectors' % (
        n, len(moved), sum(recs[p][0] != l for p, (l, _) in moved.items()), max(h[1] for h in holes)))
    return out[:-4] + '.cue'


def check(cue, n, files):
    """read the finished disc back through its own directory and program table"""
    d = Disc(cue[:-4] + '.bin'); e = None
    recs = {nm.split(';')[0]: (lba, size) for nm, lba, size, isdir, xa in d.walk()}
    exe = b''.join(d.user(recs['/SLPS_011.4%d' % (n + 1)][0] + k)[:2048] for k in range(153))
    orig = {nm.split(';')[0]: (lba, size) for nm, lba, size, isdir, xa in Disc(paths.BIN if n == 1 else paths.BIN2).walk()}
    twins = spare(n, orig)
    for p, (l, s) in recs.items():
        if p in files:
            assert b''.join(d.user(l + k)[:2048] for k in range(secs(s)))[:s] == files[p], p
            i = exe.index(p.split('/')[-1].encode() + b'\0') - 8
            assert exe[i:i + 3] == msf(l) and struct.unpack_from('<I', exe, i + 4)[0] == s, p
        elif orig[p] != (l, s): assert (p, True) in [(a, recs[b] == (l, s)) for a, b in twins], p
    gone = {a for a, _ in twins}
    r = sorted((l, l + secs(s), p) for p, (l, s) in recs.items() if l < d.sectors and s and p not in gone)
    for a, b in zip(r, r[1:]): assert a[1] <= b[0], (a, b)
    return True


def everything(n, log=print):
    r = zsubs.parts(n, log=None)
    for m in ('pictures',):                       # each: files(disc, already changed) -> {path: bytes}
        if os.path.exists(os.path.join(paths.ROOT, 'tools', m + '.py')): r.update(__import__(m).files(n))
    return r


if __name__ == '__main__':
    a = sys.argv[1:]; name = a[0]
    for n in [int(x) for x in a[1:]] or [1, 2]:
        fs = everything(n); c = build(name, n, dict(fs)); print(c, 'read back:', check(c, n, {k: v for k, v in fs.items() if 'SLPS' not in k}))
