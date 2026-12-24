"""Run Whisper models one after another for this project, waiting for a free slot on the PC first (CLAUDE.md: one model at a
time here, never more than 2 Whisper jobs on the PC).   python -X utf8 tools/asr_queue.py MODEL:SET[+SET] ...
SET = folder under work/audio (str, xa, spu, clips); writes work/asr/<model>/<set>/*.srt. Files already done are skipped."""
import glob, os, random, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, asr
# a job = a faster-whisper program, or a Python speech script that holds a model itself (big in memory); scripts that only wait
# for their turn do not count (counting them made every project wait for the others' waiting scripts)
PS = r"""$p=Get-CimInstance Win32_Process; $e=@($p | ? { $_.Name -eq 'faster-whisper-xxl.exe' }).Count
$d=@($p | ? { $_.Name -match '^python' -and $_.CommandLine -match 'asr|whisper|kotoba' -and $_.PrivatePageCount -gt 400MB }).Count
$e+$d"""
MODELS = os.environ.get("ASR_MODELS", os.path.join(paths.ROOT, "..", "Patlabor PSX", "work", "asr", "models"))      # anime, kotoba: read only


def programs():
    """number of running faster-whisper programs, read directly from Windows (fast)"""
    import ctypes
    from ctypes import wintypes as w
    class E(ctypes.Structure):
        _fields_ = [('n', w.DWORD), ('u', w.DWORD), ('pid', w.DWORD), ('h', ctypes.c_size_t), ('m', w.DWORD), ('t', w.DWORD), ('pp', w.DWORD), ('b', ctypes.c_long), ('f', w.DWORD), ('exe', ctypes.c_char * 260)]
    k = ctypes.windll.kernel32; k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p; h = ctypes.c_void_p(k.CreateToolhelp32Snapshot(2, 0)); e = E(); e.n = ctypes.sizeof(E); c = 0
    ok = k.Process32First(h, ctypes.byref(e))
    while ok: c += e.exe.lower() == b'faster-whisper-xxl.exe'; ok = k.Process32Next(h, ctypes.byref(e))
    k.CloseHandle(h); return c


def running():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True)
    return int(r.stdout.strip() or 99)


def wait_slot():
    other = 0; t = 0                              # Python scripts holding a model themselves: looked up every 20 s (slow)
    while True:
        if time.time() - t > 20: other = running() - programs(); t = time.time()
        if programs() + max(0, other) < 2: return
        time.sleep(.2)


if __name__ == "__main__":
    for job in sys.argv[1:]:
        m, sets = job.split(':')
        for s in sets.split('+'):
            out = os.path.join(paths.ROOT, "work", "asr", m, s)
            src = os.path.join(paths.ROOT, "work", "audio", s)
            w = [f for f in sorted(os.listdir(src)) if f.endswith('.wav') and not os.path.exists(os.path.join(out, f[:-4] + '.srt'))]
            for i in range(0, len(w), 100):
                wait_slot()
                print(time.strftime("%H:%M:%S"), "start", m, s, i, len(w), flush=True)
                os.chdir(src)
                rc = asr.run(os.path.join(MODELS, 'faster-whisper-' + m) if m in ('anime', 'kotoba') else m, out, w[i:i + 100])
                print(time.strftime("%H:%M:%S"), "done", rc, flush=True)
