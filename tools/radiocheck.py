"""Radio lines where the anime model's reading differs from ours.   python -X utf8 tools/radiocheck.py [limit 0.62]"""
import re, sys, glob, difflib, subprocess
lim = float(sys.argv[1]) if len(sys.argv) > 1 else .62
ours, n = {}, None
for f in sorted(glob.glob('script/parts/3_radio_*.txt')):
    for l in open(f, encoding='utf-8'):
        if l.startswith('# '): n = l[2:].strip(); ours[n] = []
        elif '|' in l and n: ours[n].append(l.split('|')[1].strip())
R = {'神威': 'カミーユ', '神優': 'カミーユ', 'カミーユー': 'カミーユ', 'カミユウ': 'カミーユ', 'カミユ': 'カミーユ', '空': '宇宙', 'アウド村': 'アウドムラ', 'エウーゴ': 'エゥーゴ', 'エウゴ': 'エゥーゴ', 'ピタンズ': 'ティターンズ', 'キターンズ': 'ティターンズ', 'チターンズ': 'ティターンズ', '我が魔': 'アーガマ'}
def norm(s):
    s = re.sub(r'\[[\d.\-]+\]', '', s)
    for a, b in R.items(): s = s.replace(a, b)
    return re.sub(r'[\s/、。!?…!?,.「」ー~]', '', s)
cur = {}; cnt = 0
def show(k):
    global cnt
    if 'anime' not in cur: return
    b = re.sub(r'^disc(\d)_', r'disc\1_', k); o = next((ours[x] for x in (b, b.replace('disc2_', 'disc1_')) if x in ours), None)
    cnt += 1
    a, c = norm(' '.join(o or [])), norm(cur['anime'])
    if o is None and not c: return
    if difflib.SequenceMatcher(None, a, c).ratio() < lim:
        print('#', k, '|', ' '.join(o) if o is not None else 'NOT IN SCRIPT')
        for m in cur: print('   %-14s %s' % (m, re.sub(r'\[[\d.\-]+\] ', '', cur[m])[:150]))
k = None
for l in open('work/asr/xa_all.txt', encoding='utf-8'):
    if l.startswith('## '):
        if k: show(k)
        k = l.split()[1]; cur = {}
    elif ':' in l: m, t = l.strip().split(':', 1); cur[m] = t.strip()
if k: show(k)
print(cnt, 'compared')
