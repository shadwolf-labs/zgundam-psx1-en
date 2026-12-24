"""The story plays itself from an episode on (every battle won by autoplay.lua).   python -X utf8 tools/autoplay.py NAME DISC:EP:FRAMES ... [-j 4]
-> captures/auto_NAME/D_EP/f*.png + log.txt; prints the episodes reached. Needs the title states of stages.py (made if missing)."""
import sys, os, struct, glob
from concurrent.futures import ThreadPoolExecutor
a = sys.argv[1:]; J = 4
if '-j' in a: i = a.index('-j'); J = int(a[i + 1]); del a[i:i + 2]
name, todo = a[0], [x.split(':') for x in a[1:]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv = ['x', name]
import subprocess, stages as S
OUT = 'captures/auto_' + name


def run(x):
    d, ep, last = int(x[0]), x[1], int(x[2]); ad, tb = S.table(d); cap = '%s/%d_%s' % (OUT, d, ep); os.makedirs(OUT, exist_ok=True)
    f = '%s/%d_%s.bin' % (OUT, d, ep); open(f, 'wb').write(struct.pack('<H', tb[ep]))
    e = dict(os.environ, YM_LAST=str(last), YM_SHOTFROM='600', YM_EVERY=os.environ.get('EVERY', '150'), YM_KEYS='40:CIRCLE,290:CIRCLE' + os.environ.get('K', ''), YM_STATES='', YM_EP=hex(ad),
             YM_POKE=','.join('%d:%s:0x%08x' % (n, f, ad) for n in range(44, 341)))
    c = [sys.executable, '-X', 'utf8', '-I', 'tools/redux.py', 'tools/redux/plans/autoplay.lua', cap, '--disc', S.cue(d), '--bios', 'us', '--state', '%s/title%d/s2760.sstate' % (S.out, d)]
    r = subprocess.run(c, env=e, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout or ''
    open(cap + '.log', 'w', encoding='utf-8').write(r); nm = {v: k for k, v in tb.items()}
    eps = [nm.get(int(l.split()[-1], 16), l.split()[-1]) + '@' + l.split()[0][1:] for l in r.split('\n') if 'EPISODE' in l]
    bad = []                                      # garbled video pictures: large areas of pure green and pink
    from PIL import Image
    for x in sorted(glob.glob(cap + '/f*.png')):
        q = Image.open(x).convert('RGB').resize((80, 60), 0).tobytes()
        if sum(1 for i in range(0, len(q), 3) if q[i + 1] > 230 and max(q[i], q[i + 2]) < 30 or q[i] > 230 and q[i + 2] > 200 and 100 < q[i + 1] < 160) > 60: bad.append(int(x[-10:-4]))
    print(d, ep, len(glob.glob(cap + '/f*.png')), 'pictures;', 'garbled %s;' % bad if bad else '', ' '.join(eps), ';', (r.strip().split('\n') or [''])[-1], flush=True)


for d in {int(x[0]) for x in todo}:
    if not os.path.exists('%s/title%d/s2760.sstate' % (S.out, d)): S.redux('%s/title%d' % (S.out, d), d, 2765, 2760, 100, '1950:START,2600:START', None, '2760')
with ThreadPoolExecutor(J) as p: list(p.map(run, todo))
