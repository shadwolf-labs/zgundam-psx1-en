"""Runs every episode of a test disc from the title menu (jump = the game's episode number is replaced in memory just after NEW GAME)
and makes one contact sheet per episode: captures/st_NAME/d1_02B.png.   python -X utf8 tools/stages.py NAME [1:0A 2:1A ...] [-j 4]"""
import sys, os, struct, subprocess, shutil, glob
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zsubs
from addr import prog, BASE
args = sys.argv[1:]; J = 4
if '-j' in args: i = args.index('-j'); J = int(args[i + 1]); del args[i:i + 2]
name = args[0]; out = 'captures/st_' + name; os.makedirs(out, exist_ok=True)


def table(d):
    """address of the episode number (high byte episode, low byte part) and {episode: number}, in the order of the game's own table"""
    t = [x[0] for x in zsubs.table(d)]; W = prog(d); b = struct.pack('<%dI' % len(W), *W); H = lambda a: struct.unpack_from('<H', b, a - BASE)[0]
    first = [t.index(n + '.OLP') for n in (('B0A', 'G0A', 'B01A', 'G01A') if d == 1 else ('B1A', 'G1A', 'B1B', 'G1B'))]
    i = b.index(struct.pack('<4H', *first)); names = []
    while t[struct.unpack_from('<H', b, i)[0]][0] == 'B': names.append(t[struct.unpack_from('<H', b, i)[0]][1:-4]); i += 4
    parts = b[(0x80043d54 if d == 1 else 0x80042274) - BASE:][:14]        # parts per episode
    codes = [e << 8 | p for e, n in enumerate(parts) for p in range(n)]
    return (0x8005d854 if d == 1 else 0x8005bd44), dict(zip(names, codes))


def cue(d):
    if name != 'orig': return 'test_%s/ZGundam_%s_disc%d.cue' % (name, name, d)
    import paths
    return (paths.DISC, paths.DISC2)[d - 1]


def redux(cap, d, last, frm, every, keys, state=None, states='', poke='', t=420):
    shutil.rmtree(cap, True)
    e = dict(os.environ, YM_LAST=str(last), YM_SHOTFROM=str(frm), YM_EVERY=str(every), YM_KEYS=keys, YM_STATES=states, YM_POKE=poke)
    c = [sys.executable, '-X', 'utf8', '-I', 'tools/redux.py', 'tools/redux/plans/zdump.lua', cap, '--disc', cue(d), '--bios', 'us']
    if state: c += ['--state', state]
    try: r = subprocess.run(c, env=e, capture_output=True, text=True, timeout=t, encoding='utf-8', errors='replace').stdout
    except subprocess.TimeoutExpired as x: r = 'TIMEOUT'
    return (r or '').strip().split('\n')[-1]


def run(x):
    d, ep = x; a, tb = table(d); cap = '%s/w%d_%s' % (out, d, ep); f = '%s/%d_%s.bin' % (out, d, ep)
    open(f, 'wb').write(struct.pack('<H', tb[ep]))
    r = redux(cap, d, int(os.environ.get('LAST', 4210)), 900, int(os.environ.get('EVERY', 300)), '40:CIRCLE,290:CIRCLE,' + os.environ.get('KEYS', '1700:START'), '%s/title%d/s2760.sstate' % (out, d), '', ','.join('%d:%s:0x%08x' % (n, f, a) for n in range(44, 341)))
    s = sorted(glob.glob(cap + '/f*.png'))
    if s: subprocess.run([sys.executable, '-X', 'utf8', 'tools/contact.py', '%s/d%d_%s.png' % (out, d, ep), '6'] + s)
    shutil.rmtree(cap, True); os.remove(f)
    print(d, ep, len(s), r, flush=True)


if __name__ == '__main__':
    todo = [(int(x[0]), x[2:]) for x in args[1:]] or [(d, e) for d in (1, 2) for e in table(d)[1]]
    need = [d for d in (1, 2) if any(x[0] == d for x in todo) and not os.path.exists('%s/title%d/s2760.sstate' % (out, d))]
    with ThreadPoolExecutor(J) as p:
        list(p.map(lambda d: redux('%s/title%d' % (out, d), d, 2765, 2760, 100, '1950:START,2600:START', None, '2760'), need))
        list(p.map(run, todo))
