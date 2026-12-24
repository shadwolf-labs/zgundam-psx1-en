"""script/parts/*.txt -> script/movies.json + script/voices.json (what tools/zsubs.py reads).   python -X utf8 tools/speech.py
Format:   # disc1_W01A_0            sound name (movies: disc1_K01A1)
          = disc2_W2A_0             (optional) same recording, same lines
          0.5 4.2 | Japanese | English line one|line two     ('|' inside the English = forced line break; none = wrapped automatically)
          0.5 4.2 @5,48,290 | ...   caption over Japanese text burned into the picture: box of 5 rows at picture line 48, 290 wide (movies only)
          - reason                  nothing to subtitle (music, noise, shout without words)"""
import glob, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read():
    r, names = {}, []
    for no, l in enumerate((l for f in sorted(glob.glob(os.path.join(R, 'script', 'parts', '*.txt'))) for l in open(f, encoding='utf-8')), 1):
        l = l.strip()
        if not l or l.startswith('//'): continue
        if l[0] == '#': names = [l[1:].strip()]; assert names[0] not in r, l; r[names[0]] = []
        elif l[0] == '=': r[l[1:].strip()] = r[names[0]]
        elif l[0] == '-': continue
        else:
            m = re.match(r'([\d.]+) ([\d.]+)(?: @(\d+),(\d+),(\d+))? \| ?(.*?) \| (.+)$', l); assert m, (no, l)
            a, b = float(m[1]), float(m[2]); q = r[names[0]]; assert b > a and (not q or a >= q[-1][0]), (no, l)
            if q and q[-1][1] > a: q[-1][1] = a
            q.append([a, b, m[7], m[6]] + ([[int(m[3]), int(m[4]), int(m[5])]] if m[3] else []))
    return r
def main():
    r = read(); mov = {}; voi = {}
    for k, v in r.items():
        if v: (mov if os.path.exists(os.path.join(R, 'work', 'audio', 'str', k + '_f1c1.wav')) else voi)[k] = [x[:3] + x[4:] for x in v]
    for n, d in (('movies', mov), ('voices', voi)):
        json.dump(d, open(os.path.join(R, 'script', n + '.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
    print(len(mov), 'movies,', len(voi), 'voices,', sum(map(len, mov.values())) + sum(map(len, voi.values())), 'lines')
if __name__ == '__main__': main()
