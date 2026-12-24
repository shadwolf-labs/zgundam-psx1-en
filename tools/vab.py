"""Voice banks: STREAM/*.VH + .VB (Sony VAB) -> one WAV per sample.
  python -X utf8 -I tools/vab.py OUTDIR FILE.VH ...     writes NAME_NN.wav + OUTDIR/vab.tsv
Playback rate is not in a VAB: 11025 Hz (centre note 60, played 2 octaves lower) gives natural speech (Whisper speed test 2026-12-22; still to confirm from the SPU pitch in the game).
"""
import os
import struct
import sys
import wave

F = ((0, 0), (60, 0), (115, -52), (98, -55), (122, -60))


def adpcm(b):
    o, s1, s2 = [], 0, 0
    for k in range(0, len(b) - 15, 16):
        sh, fl = b[k] & 15, min(b[k] >> 4, 4)
        a, c = F[fl]
        for i in range(28):
            n = b[k + 2 + i // 2] >> (4 * (i & 1)) & 15
            n = (n - 16 if n > 7 else n) << 12 >> min(sh, 12)
            v = max(-32768, min(32767, n + ((s1 * a + s2 * c + 32) >> 6)))
            o.append(v)
            s1, s2 = v, s1
    return struct.pack('<%dh' % len(o), *o)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rows = []
    for vh in sys.argv[2:]:
        h = open(vh, 'rb').read()
        vb = open(vh[:-1] + 'B', 'rb').read()
        ps, ts, vs = struct.unpack_from('<HHH', h, 18)
        tones = {}
        for t in range(ps * 16):
            p = 32 + 128 * 16 + t * 32
            c, sh = h[p + 4], h[p + 5]
            vag = struct.unpack_from('<h', h, p + 22)[0]
            if vag > 0:
                tones.setdefault(vag, (t // 16, t % 16, c, sh, h[p + 6], h[p + 7]))
        tab = struct.unpack_from('<256H', h, 32 + 128 * 16 + ps * 512)
        pos = 0
        for i in range(vs + 1):
            n = tab[i] * 8
            if i and n:
                pr = tones.get(i, (0, 0, 60, 0, 0, 0))
                rate = round(11025 * 2 ** ((60 - pr[2] - pr[3] / 128) / 12))
                name = '%s_%02d' % (os.path.basename(vh)[:-3], i)
                pcm = adpcm(vb[pos:pos + n])
                w = wave.open(os.path.join(out, name + '.wav'), 'wb')
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm); w.close()
                rows.append('%s\t%d\t%.2f\t%s' % (name, rate, len(pcm) / 2 / rate, pr))
            pos += n
    open(os.path.join(out, 'vab.tsv'), 'w').write('\n'.join(rows) + '\n')
    print(len(rows), 'samples')


if __name__ == '__main__':
    main()
