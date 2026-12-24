"""Makes the xdelta (VCDIFF) patches for Track 01 of a built test disc against the Redump images and checks them by applying them to the originals.
  python -X utf8 tools/release.py NAME VERSION [1] [2]    test_NAME -> release_VERSION/ (patches + checksums only; the discs stay in test_NAME)"""
import hashlib, os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, vcdiff
from disc import Disc
WIN = 16 * 2352
SHA1 = {1: '25346ee384a90f976726d964063c37b31bb4f768', 2: 'b76800bb9345e30ed615620534999ad39f4da3c3'}


def sums(b): return 'size %d, CRC32 %08X, MD5 %s, SHA-1 %s' % (len(b), zlib.crc32(b), hashlib.md5(b).hexdigest(), hashlib.sha1(b).hexdigest())


def windows(src, tgt, names=((), ())):
    """(place in the new disc, place in the original, length) of each patch window. Files we only moved are taken from their old place in the original
    (a moved sector differs in its 3 address bytes only), so none of the game's own data ends up in the patch."""
    S = 2352; n = len(tgt) // S; old = {}; frm = list(range(n)); assert len(tgt) % S == 0
    diff = [i for i in range(n) if src[i * S:i * S + S] != tgt[i * S:i * S + S]]
    want = {hash(tgt[i * S + 16:i * S + S]) for i in diff}
    for i in range(n):
        h = hash(src[i * S + 16:i * S + S])
        if h in want: old.setdefault(h, []).append(i)
    home = {}                                     # sector of a changed file -> the same sector of that file in the original
    A = {nm: (l, (z + 2047) // 2048) for nm, l, z in names[0]}
    for nm, l, z in names[1]:
        if nm in A:
            for k in range((z + 2047) // 2048): home[l + k] = A[nm][0] + min(k, A[nm][1] - 1)
    prev = None
    for i in diff:
        c = [j for j in old.get(hash(tgt[i * S + 16:i * S + S]), ()) if src[j * S + 16:j * S + S] == tgt[i * S + 16:i * S + S]]
        if c: frm[i] = prev + 1 if prev is not None and prev + 1 in c and frm[i - 1] == prev else c[0]
        elif i in home: frm[i] = home[i]
        prev = frm[i]
    i = 0
    while i < n:
        k = i + 1
        while k < n and k - i < 16 and frm[k] == frm[k - 1] + 1: k += 1
        yield i * S, frm[i] * S, (k - i) * S
        i = k


def main():
    name, version = sys.argv[1:3]; out = os.path.join(paths.ROOT, 'release_' + version); os.makedirs(out, exist_ok=True)
    for d in [int(x) for x in sys.argv[3:]] or [1, 2]:
        src = open((paths.BIN, paths.BIN2)[d - 1], 'rb').read(); assert hashlib.sha1(src).hexdigest() == SHA1[d], 'not the Redump image'
        tgt = open(os.path.join(paths.ROOT, 'test_' + name, 'ZGundam_%s_disc%d.bin' % (name, d)), 'rb').read(); assert len(tgt) == len(src)
        p = bytearray(b'\xd6\xc3\xc4\x00\x00')
        names = [[(nm, l, z) for nm, l, z, *_ in Disc(f).walk()] for f in ((paths.BIN, paths.BIN2)[d - 1], os.path.join(paths.ROOT, 'test_' + name, 'ZGundam_%s_disc%d.bin' % (name, d)))]
        for i, j, n in windows(src, tgt, names):
            t = tgt[i:i + n]; w = vcdiff.window(src[j:j + n], t, j)
            if len(w) > 200 + n // 100: a = max(0, j - 3 * 2352); w = min(w, vcdiff.shifted(src[a:j + n + 3 * 2352], t, a), key=len)
            p += w
        assert vcdiff.apply(src, bytes(p)) == tgt, 'patch does not reproduce the disc'
        n = 'Mobile.Suit.Z.Gundam.Disc.%d.English.%s.xdelta' % (d, version); open(os.path.join(out, n), 'wb').write(p)
        t = '%s (Track 01).bin\n  original (Redump): %s\n  patched:           %s\n' % ((paths.NAME, paths.NAME2)[d - 1], sums(src), sums(tgt))
        open(os.path.join(out, 'checksums_disc%d.txt' % d), 'w').write(t); print(n, len(p), 'bytes, applied and checked')


main()
