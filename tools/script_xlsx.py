"""Writes script/ZGundam_script.xlsx: the whole translation (Japanese, English, where used). Game text: not in git.
Speech: Japanese = the agreed reading of several speech recognition models.   python -X utf8 tools/script_xlsx.py"""
import os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, speech, pictures as P, credits_text
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
wb = Workbook(); wb.remove(wb.active)
def sheet(name, head, wid, rows):
    s = wb.create_sheet(name); s.append(head)
    for r in rows: s.append([str(x).replace('|', '\n') if isinstance(x, str) else x for x in r])
    for c in s[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F3864')
    for i, w in enumerate(wid): s.column_dimensions['ABCDEFG'[i]].width = w
    for r in s.iter_rows(min_row=2):
        for c in r: c.alignment = Alignment(wrap_text=True, vertical='top')
    s.freeze_panes = 'A2'; return len(rows)
sp = speech.read(); n = []
where = lambda k: ('opening movie' if 'OPEN' in k else 'narration, briefing ' + k.split('_')[1][1:] if '_W' in k else 'title card' if '_T' in k else 'radio / battle' if '_f' in k else 'movie, episode ' + k.split('_')[1][1:])
rows = lambda f: [(k.split('_')[0][-1], k.split('_', 1)[1], where(k), round(a, 1), round(b, 1), ja, en) for k, v in sorted(sp.items()) if f(k) for a, b, en, ja, *_ in v]
H = ['Disc', 'Sound', 'Where', 'From (s)', 'To (s)', 'Japanese', 'English']; W = [6, 16, 26, 9, 9, 60, 60]
mov = lambda k: os.path.exists(os.path.join(paths.ROOT, 'work', 'audio', 'str', k + '_f1c1.wav'))
n.append(sheet('Movies', H, W, rows(mov))); n.append(sheet('Narration and radio', H, W, rows(lambda k: not mov(k))))
n.append(sheet('Episode titles', ['Disc', 'Episode', 'English'], [6, 10, 50], [(d, e, t) for d, x in P.TITLES.items() for e, t in x.items()]))
pic = [('menu words, picture %d' % i, t) for i, c in ((12, P.ITEM12), (13, P.ITEM13), (14, P.ITEM14)) for *_, t in c if t]
pic += [('briefing map', x[4]) for x in P.MAP] + [('title screen', P.CREDIT)]
n.append(sheet('Pictures', ['Where', 'English'], [26, 60], pic))
n.append(sheet('Staff credits', ['Page', 'Line', 'Left', 'Right'], [6, 6, 34, 40], [(p + 1, l + 1, t if isinstance(t, str) else t[0].strip(), '' if isinstance(t, str) else t[1]) for p, g in credits_text.PAGES.items() for l, t in g.items()]))
wb.save(os.path.join(paths.ROOT, 'script', 'ZGundam_script.xlsx')); print(n)
