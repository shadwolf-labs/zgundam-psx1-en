"""Where the outside programs and the disc live (installs shared with Space Griffon, not copied)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE = r"D:\Claude"
EXT = os.environ.get("YM_EXT", os.path.join(CLAUDE, "Space Griffon", "tools", "ext"))
REDUX = os.path.join(EXT, "pcsx-redux", "pcsx-redux.exe")
DUCKSTATION = os.path.join(EXT, "duckstation", "duckstation-qt-x64-ReleaseLTCG.exe")
BIOS_JP = os.path.join(EXT, "duckstation", "bios", "SCPH1000.BIN")   # Japanese BIOS v1.0
BIOS_US = os.path.join(EXT, "duckstation", "bios", "SCPH1001.BIN")
FFMPEG = os.path.join(EXT, "ffmpeg", "ffmpeg.exe")
FFPROBE = os.path.join(EXT, "ffmpeg", "ffprobe.exe")
GHIDRA = os.path.join(EXT, "ghidra_12.1.4_PUBLIC")
WHISPER = os.path.join(CLAUDE, "SubtitleEdit-Windows-x64")

NAME = "Mobile Suit Z-Gundam (Japan) (Disc 1)"
NAME2 = "Mobile Suit Z-Gundam (Japan) (Disc 2)"
DISC = os.path.join(ROOT, NAME + ".cue")
DISC2 = os.path.join(ROOT, NAME2 + ".cue")
BIN = os.path.join(ROOT, NAME + " (Track 01).bin")
BIN2 = os.path.join(ROOT, NAME2 + " (Track 01).bin")
DISCDIR = os.path.join(ROOT, "work", "disc1")
DISCDIR2 = os.path.join(ROOT, "work", "disc2")
