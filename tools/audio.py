"""Get every voice out as wav: python -X utf8 tools/audio.py   -> work/audio/{str,xa,spu}/*.wav (16 kHz mono copies in work/audio/16k)"""
import collections, glob, os, subprocess, sys, wave
from multiprocessing.pool import ThreadPool
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
F = [(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)]


def adpcm(b):
    out, s1, s2 = [], 0, 0
    for i in range(0, len(b) - 15, 16):
        sh, fl = b[i] & 15, b[i] >> 4
        f0, f1 = F[fl] if fl < 5 else (0, 0)
        for k in range(28):
            n = b[i + 2 + k // 2] >> (4 * (k & 1)) & 15
            n = (n - 16 if n > 7 else n) << 12 >> sh
            v = max(-32768, min(32767, n + (s1 * f0 + s2 * f1 + 32 >> 6)))
            out.append(v); s2, s1 = s1, v
    return out


def spu(f):
    import array
    n = f.replace('\\', '/').split('/')
    o = 'work/audio/spu/%s_%s.wav' % (n[2], n[-1].replace('.JD', '').replace('.ADPCM', '').replace('.', '_'))
    a = array.array('h', adpcm(open(f, 'rb').read()))
    w = wave.open(o, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(a.tobytes()); w.close()
    return o


RATE = int(os.environ.get('SPU_RATE', '11025'))


def xa(f):
    """raw sectors -> one stream per (file, channel); returns list of (path, info)"""
    d = open(f, 'rb').read(); n = f.replace('\\', '/').split('/')
    st = collections.defaultdict(bytearray); ci = {}
    for i in range(0, len(d), 2352):
        s = bytearray(d[i:i + 2352])
        if not s[18] & 4: continue
        k = (s[16], s[17]); ci[k] = s[19]; s[18] &= 0x7E; s[22] &= 0x7E; st[k] += s
    r = []
    for (a, c), b in sorted(st.items()):
        kind = 'str' if f.endswith('STR') else 'xa'
        nm = 'work/audio/%s/%s_%s_f%dc%d' % (kind, n[1], n[-1].split('.')[0], a, c)
        pad = bytearray(b[-2352:]); pad[24:24 + 2304] = bytes(2304)
        open(nm + '.xa', 'wb').write(b + pad * 8)      # silence behind: ffmpeg refuses very short files
        subprocess.run([paths.FFMPEG, '-v', 'error', '-y', '-i', nm + '.xa', nm + '.wav'], check=False); os.remove(nm + '.xa')
        try:
            w = wave.open(nm + '.wav'); r.append((nm, w.getnchannels(), w.getframerate(), round(w.getnframes() / w.getframerate(), 1), hex(ci[(a, c)]), len(b) // 2352))
        except Exception as e: r.append((nm, repr(e)))
    return r


if __name__ == '__main__':
    if len(sys.argv) > 1: sys.exit([print(*x) for f in sys.argv[1:] for x in xa(f)] and 0)
    for k in ('str', 'xa', 'spu'): os.makedirs('work/audio/' + k, exist_ok=True)
    fs = sorted(glob.glob('work/disc[12]/**/*.STR', recursive=True) + glob.glob('work/disc[12]/**/*.XA', recursive=True))
    with ThreadPool(6) as p:
        for r in p.imap(xa, fs):
            for x in r: print(*x)
    with Pool(6) as p: p.map(spu, [f for f in glob.glob('work/un/**/*.ADPCM', recursive=True) if os.path.getsize(f) > 9000])
