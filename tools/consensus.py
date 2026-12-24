"""All models' transcripts side by side.   python -X utf8 tools/consensus.py SET [name part ...]
SET = str | xa | spu. Prints per sound: length, then per model its lines with times (single repeated junk lines are kept: they show noise)."""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def srt(p):
    r = []
    for b in re.split(r'\n\s*\n', open(p, encoding='utf-8-sig').read().strip()):
        l = b.split('\n')
        if len(l) < 3: continue
        t = [sum(float(x) * k for x, k in zip(q.replace(',', '.').split(':'), (3600, 60, 1))) for q in l[1].split(' --> ')]
        r.append((t[0], t[1], ' '.join(l[2:]).strip()))
    return r
if __name__ == '__main__':
    s = sys.argv[1]; pats = sys.argv[2:]
    for w in sorted(glob.glob(os.path.join(R, 'work', 'audio', s, '*.wav'))):
        n = os.path.basename(w)[:-4]
        if pats and not any(p in n for p in pats): continue
        rate = int.from_bytes(open(w, 'rb').read(32)[28:32], 'little'); print('## %s %.1fs' % (n, (os.path.getsize(w) - 44) / rate))
        for m in ('large-v2', 'large-v3', 'anime', 'kotoba', 'large-v3-turbo'):
            p = os.path.join(R, 'work', 'asr', m, s, n + '.srt')
            q = [] if m != 'anime' else glob.glob(os.path.join(R, 'work', 'asr', m, s + '_p', glob.escape(n) + '@*.srt'))
            if q:                                 # read in short pieces (tools/pieces.py): this replaces its reading of the whole recording
                x = sorted((float(f[:-4].rsplit('@', 1)[1]) + a, float(f[:-4].rsplit('@', 1)[1]) + b, t) for f in q for a, b, t in srt(f))
                print(' %s: ' % m + ' / '.join('[%.1f-%.1f] %s' % y for y in x))
            elif os.path.exists(p): print(' %s: ' % m + ' / '.join('[%.1f-%.1f] %s' % x for x in srt(p)))
