"""Cut the stage sound banks (SE/*.VB, raw SPU ADPCM) into one WAV per sample, to listen for speech.

    python -X utf8 -I tools/vbsplit.py [RATE]     -> work/audio/vb/<BANK>_<NN>.wav + list.tsv (default 22050 Hz)

A sample ends at a 16-byte block whose flag byte has bit 0 (end) set. The real rate of each sample is in the
program's tables (unknown); 22050 Hz is close enough to hear whether it is speech.
"""
import os
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

F = [(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)]


def decode(blocks):
    out = []
    s1 = s2 = 0
    for b in blocks:
        sh, fl = b[0] & 15, (b[0] >> 4) & 7
        f0, f1 = F[fl] if fl < 5 else (0, 0)
        for byte in b[2:16]:
            for nib in (byte & 15, byte >> 4):
                v = nib - 16 if nib >= 8 else nib
                v = (v << 12) >> sh
                v += (s1 * f0 + s2 * f1 + 32) >> 6
                v = max(-32768, min(32767, v))
                s2, s1 = s1, v
                out.append(v)
    return out


def split(d):
    samples, cur = [], []
    for o in range(0, len(d) - 15, 16):
        b = d[o:o + 16]
        if not cur and b == bytes(16):
            continue
        cur.append(b)
        if b[1] & 1 and not b[1] & 2:      # end (not loop)
            samples.append((o - 16 * (len(cur) - 1), cur))
            cur = []
        elif b[1] & 1:                     # end + loop: also a sample end
            samples.append((o - 16 * (len(cur) - 1), cur))
            cur = []
    if cur:
        samples.append((len(d) - 16 * len(cur), cur))
    return samples


def main(rate=22050):
    src = os.path.join(paths.DISCDIR, 'SE')
    out = os.path.join(paths.ROOT, 'work', 'audio', 'vb')
    os.makedirs(out, exist_ok=True)
    rows = []
    for name in sorted(os.listdir(src)):
        if not name.endswith('.VB'):
            continue
        d = open(os.path.join(src, name), 'rb').read()
        for i, (off, blocks) in enumerate(split(d)):
            pcm = decode(blocks)
            fn = '%s_%02d.wav' % (name[:-3], i)
            with wave.open(os.path.join(out, fn), 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(struct.pack('<%dh' % len(pcm), *pcm))
            rows.append('%s\t%d\t%.2f' % (fn, off, len(pcm) / rate))
    open(os.path.join(out, 'list.tsv'), 'w').write('file\toffset\tseconds\n' + '\n'.join(rows) + '\n')
    print(len(rows), 'samples')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 22050)
