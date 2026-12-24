"""lists subtitle lines that are too wide, or on screen too short to read (over 24 letters a second)"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, 'tools'))
import zsubs as Z
bad = 0
for f, wide, rows in ('movies', False, 3), ('voices', True, 2):
    for k, q in json.load(open(os.path.join(R, 'script', f + '.json'), encoding='utf-8')).items():
        for a, b, t, *_ in q:
            try: l = Z.wrap(t, wide)
            except ValueError: l = [t] * 9
            if len(l) > rows or max(Z.width(x, wide) for x in l) > (Z.VW if wide else Z.MW): print('LONG', k, a, t); bad += 1
            elif len(t) / (b - a) > 24: print('fast %d' % (len(t) / (b - a)), k, a, t)
print(bad, 'too long')
