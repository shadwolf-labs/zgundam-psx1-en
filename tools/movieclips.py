"""Cut the spoken lines of the movies into one clip each, from Whisper large-v2's segment times.

    python -X utf8 -I tools/movieclips.py      -> work/audio/lines/MOVIE_NN.wav + work/audio/lines/lines.tsv

Movies with speech: SPEECH below (the others are music only: OPENING, STG12B/B2/C, STRBOMB).
Each clip gets 0.3 s of margin; the TSV gives movie, number, start, end (seconds in the movie), v2 text.
"""
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import voiceprep

SPEECH = ['ALLDEMO', 'STG01', 'STG02', 'STG03', 'STG05', 'STG06', 'STG07', 'STG08', 'STG09', 'STG10', 'STG11',
          'STG12A', 'ENDING']
SRC = os.path.join(paths.ROOT, 'work', 'audio', 'str')
OUT = os.path.join(paths.ROOT, 'work', 'audio', 'lines')
STOCK = ('ご視聴', 'チャンネル登録', '次回', '次の動画')


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for m in SPEECH:
        segs = voiceprep.srt(os.path.join(paths.ROOT, 'work', 'asr', 'str_v2', m + '.srt')) or []
        w = wave.open(os.path.join(SRC, m + '.wav'))
        rate, n = w.getframerate(), w.getnframes()
        pcm = w.readframes(n)
        k = 0
        for a, b, t in segs:
            if any(s in t for s in STOCK):
                continue
            k += 1
            lo, hi = max(0, int((a - 0.3) * rate)), min(n, int((b + 0.3) * rate))
            name = '%s_%02d' % (m, k)
            o = wave.open(os.path.join(OUT, name + '.wav'), 'wb')
            o.setnchannels(1); o.setsampwidth(2); o.setframerate(rate)
            o.writeframes(pcm[lo * 2:hi * 2]); o.close()
            rows.append('%s\t%d\t%.2f\t%.2f\t%s' % (m, k, a, b, t))
    open(os.path.join(OUT, 'lines.tsv'), 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    print(len(rows), 'lines')


if __name__ == '__main__':
    main()
