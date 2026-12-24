"""Short pieces of the recordings for the anime-trained model, which loops and invents words on anything long.
  python -X utf8 tools/pieces.py SET ...    work/audio/SET/*.wav -> work/audio/SET_p/NAME@START.wav, cut at large-v2's lines, joined up to 8 s.
tools/consensus.py puts work/asr/anime/SET_p/*.srt together again. The pieces can be deleted when the model has read them."""
import glob, os, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from consensus import srt, R
for s in sys.argv[1:]:
    out = os.path.join(R, 'work', 'audio', s + '_p'); os.makedirs(out, exist_ok=True); n = tot = 0
    for p in sorted(glob.glob(os.path.join(R, 'work', 'audio', s, '*.wav'))):
        name = os.path.basename(p)[:-4]; t = os.path.join(R, 'work', 'asr', 'large-v2', s, name + '.srt')
        w = wave.open(p); rate = w.getframerate(); end = w.getnframes() / rate; g = []
        for a, b, _ in (srt(t) if os.path.exists(t) else []):
            a = max(0, a); b = min(b, end)
            while b - a > 12: g.append([a, a + 10]); a += 9.5        # one very long "line": plain slices with a little overlap
            if b - a < .15: continue
            if g and a - g[-1][1] < 1 and b - g[-1][0] <= 8: g[-1][1] = b
            else: g.append([a, b])
        for a, b in g or ([[0, end]] if end <= 12 else []):
            a = max(0, a - .15); b = min(end, b + .25); w.setpos(int(a * rate)); f = w.readframes(int((b - a) * rate))
            o = wave.open(os.path.join(out, '%s@%06.2f.wav' % (name, a)), 'wb'); o.setparams(w.getparams()); o.writeframes(f); o.close(); n += 1; tot += b - a
    print(s, n, 'pieces, %.0f s' % tot)
