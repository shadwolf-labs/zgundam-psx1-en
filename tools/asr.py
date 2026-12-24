"""Speech recognition (faster-whisper-xxl, GPU), one model at a time.
  python tools/asr.py MODEL OUTDIR [--vad] file1.wav [file2.wav ...]   MODEL: large-v2 | large-v3 | large-v3-turbo | a folder .../faster-whisper-NAME
  (anime-whisper: ../Patlabor PSX/work/asr/models/faster-whisper-anime, a CTranslate2 conversion of litagin/anime-whisper)
ASR_DEVICE=cpu: run on the processor. Writes OUTDIR/<name>.srt (Japanese). Default: no voice-activity filter, so quiet lines are not skipped (but
Whisper then invents YouTube sign-offs on music/noise); --vad: silero speech detector first (for "is it speech?").
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

EXE = os.path.join(paths.WHISPER, "SpeechToText", "Purfview-Faster-Whisper-XXL", "faster-whisper-xxl.exe")


def run(model, outdir, wavs, vad=False):
    os.makedirs(outdir, exist_ok=True)
    mdir = []
    if os.path.isdir(model):        # a converted model folder <dir>/faster-whisper-<name> (e.g. anime-whisper)
        mdir = ["--model_dir", os.path.dirname(model)]
        model = os.path.basename(model).replace("faster-whisper-", "")
    cmd = [EXE, *wavs, *mdir, "--model", model, "--language", "Japanese", "--vad_filter", str(vad),
           "--output_format", "srt", "--output_dir", outdir, "--beep_off"]
    if model == 'anime':            # made for one short line at a time and without any prompt (the program adds one by default): otherwise it loops
        cmd += ['--word_timestamps', 'False', '--without_timestamps', 'True', '--initial_prompt', 'None', '--condition_on_previous_text', 'False',
                '--reprompt', 'False', '--no_repeat_ngram_size', '5', '--temperature_increment_on_fallback', 'None', '--max_new_tokens', '120']
    if os.environ.get("ASR_DEVICE") == "cpu":      # when the graphics card is busy: processor, 8-bit weights
        cmd += ["--device", "cpu", "--compute_type", "int8"]
    else:
        cmd += ["--compute_type", "float16"]     # RTX 50: int8 fails; float32 fills the card and crawls beside other jobs
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
    return r.returncode


if __name__ == "__main__":
    a = sys.argv[3:]
    vad = "--vad" in a
    sys.exit(run(sys.argv[1], sys.argv[2], [x for x in a if x != "--vad"], vad))
