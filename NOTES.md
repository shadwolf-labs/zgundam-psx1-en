# Technical notes - Kidou Senshi Z Gundam (PS1, SLPS-01142 / SLPS-01143)

First survey 2026-12-23 (from the Claude app, scripts in tools/survey/).

## Discs
- Disc 1: Track 01 MODE2/2352 data, volume ZGUNDAM, 313,302 sectors, program SLPS_011.42 (319,488 bytes);
  Tracks 02-12 CD audio (~11 MB each, 11 = 16.5 MB, 12 = 39.7 MB). Disc 2: 294,924 sectors, SLPS_011.43;
  Tracks 02-17 CD audio. SYSTEM.CNF: BOOT = cdrom:\SLPS_011.42;1, TCB 4, EVENT 16, STACK 801ffff0.
  Redump checked 2026-12-23: both Track 01 files match (SHA-1 25346EE384A90F976726D964063C37B31BB4F768 / B76800BB9345E30ED615620534999AD39F4DA3C3).
  The sector counts above are the whole disc with music; the data tracks are 246,029 / 205,603 sectors, the last 150 of each empty.
- Layout (both discs): TITLE\ (TITLE.OLP, TITLE_KK/KT/CT.JD, OPEN_K.STR opening; Disc 2 also TITLE\MSV_DAT\*.ZIM =
  mobile suit data screens), STORY\<episode>\ (Disc 1: 01A ... 12C, 0A, 0B; Disc 2: 1A ... 8C) with per-episode
  files, VS\ (versus mode: BU, CIN, COMA/COMF/LINK .OLP, FIELD, MS1/MS2 .TAM models, MST .ZIM, PREP, VS_W.XA).
- A story episode folder (e.g. STORY\01A): K01A1.STR / K01A2.STR (anime clips, 3-19 MB), K01.XA (voice),
  T01.JD, W01A.JD (briefing/"war" screen?), B01AK.JD / B01AT.JD, E01ACT.JD / E01AST.JD, S01BGM.JD, E01ASK.PJ,
  B01A/G01A.OLP, sound banks .VB/.VH.
- Types: Disc 1 STR 27 (373 MB), XA 17 (30 MB), JD 189 (17 MB), OLP 97, PJ 42 (21 MB), TAM 45, ZIM 68, VB 119;
  Disc 2 STR 12 (345 MB), XA 10, JD 94, OLP 59, PJ 23, ZIM 89.

## Containers
- .JD files start "JOIN" + u32 version (1/2) + u32 count + ...: a bundle of sub-files; contents are
  packed with the game's own packer (0xFA, u24 token count, flag bytes): tools/jd.py, tools/zim.py.

## Text
- No plain Japanese anywhere (binscan: 0 hits, including the program). On-screen text is in pictures (.ZIM,
  TIM inside JD/OLP) and/or compressed inside JD. Spoken content: STR anime clips (~35-40 minutes over both
  discs, estimate from 718 MB) and XA voice (44 MB: briefings/radio, ~20+ minutes).
- Expect: little written text, a lot of subtitling.

## Related English work
- None for this PS1 version. The Saturn Z Gundam games (1997) may get a fan patch from the team that did the
  Saturn Mobile Suit Gundam (reference only, different hardware).

## The program (found 2026-12-23; all addresses for both discs: tools/addr.py)
- SLPS_011.42/.43: file offset 0 = 0x8000F800. File table in the program from the SYSTEM.CNF record (0x8003FC5C / 0x8003FA6C), 24 bytes a file:
  position (3 BCD bytes + 0), size, name. The game opens files by index in this table, never through the disc directory.
- Episode programs (.OLP) are unpacked to OVL 0x8006A8B8 / 0x80068DA8. Loaded packed to 0x800CF000 (briefing B*) or 0x8011F000 (battle G*, TITLE).
- Episode table 0x8003F860 / 0x8003F674: pairs (B file, G file). Current episode: halfword 0x8005D854 / 0x8005BD44, high byte episode, low byte
  part; parts per episode at 0x80043D54 / 0x80042274. tools/stages.py writes this number just after NEW GAME = jump to any episode.
- Picture bundles are addressed by fixed addresses inside the loaded file (TITLE_KT.JD at 0x8011F000 ...): every item must keep its place and
  the file its size, or the game crashes. tools/pictures.py repack(fixed=True) lowers the number of shades until a picture fits.
- Narration = plain SPU ADPCM at 11,025 Hz in W*.JD, played from memory. Radio = XA. Music = sequences and CD tracks.
- Screens: menus, briefing, battle 512x240; movies 320x240 24 bit, picture lines 30-209, 20 pictures/s.

## Subtitles (tools/zsubs.py)
- Drawn by the game over the running movie / scene; no movie is re-encoded. Each episode program gets a block behind its end: code, letters used
  and its own texts. Calls to MOVIE, FEND (end of frame) and NARR inside the program are redirected to it.
- Movies: text goes into the 24-bit picture strips before they are uploaded. Voices: one strip in video memory at 256,496 (112x16) with colours at
  368,496 - no picture of the game (1,811 checked) uses it.
- G programs have no use for memory behind their end up to 0x800CF000 (least room: G10A, 6,248 bytes). TITLE: our block sits at 0x800C9F00.
- Texts: script/movies.json, script/voices.json. ZTEST=1 at build time labels every sound with its name and time instead.
- Title credit: picture in the title program's block, uploaded to 960,240, drawn with the copyright line's fade.

## Building (tools/build_disc.py NAME [1] [2])
- Grown files move to free sectors; room comes from the 150 empty sectors and from identical sound banks that share one copy
  (9 pairs on disc 1, 5 on disc 2). Program file table and disc directory both updated, then everything is read back.

## Staff credits (STORY/12C and 8C: ED.OLP + END_T.JD)
- The pictures are cut into pieces by tables in ED.OLP (piece: x, y, width, height; then piece, row, column of 16 dots). Longer names need both:
  tools/pictures.py staffplan / staffprogram. Jump: write 0x0B to the step byte (GP+0x48 = 0x8005D694 disc 1, GP+0x44 = 0x8005BB84 disc 2)
  during the title card (frame 380 after the title state).

## Test runs
- tools/stages.py NAME: every episode in PCSX-Redux from the title menu; one START skips the briefing. 2026-12-23: all 49 ran with test labels.
- anime-whisper loops and invents words on recordings longer than ~10 s: give it short pieces (tools/pieces.py SET, then asr_queue.py anime:SET_p; consensus.py joins them again). It also needs --initial_prompt None (the program adds a prompt by default), no word timestamps and no temperature fallback (tools/asr.py): with that it read the whole narration cleanly.
- DuckStation: work/ds.sh waits until no other project uses the shared DuckStation (ds_run.ps1 changes its settings file during a run).
  CD speed 4x (-CDSpeed 4): opening movie, subtitles and title fine on disc 2.
- Whisper: float16 (int8 fails on RTX 50 cards, float32 fills the card's memory and crawls beside other jobs).
- Title card voices (T*.JD) = the announcer reading the episode title that is on screen: no subtitle.

## Versus mode (VS CPU FREE BATTLE / 2P LINK)
- 24 programs VS/COMA, COMF, LINK (A_/F_/L_*.OLP; AP/FP/LP = pilot choice, no voices). Voices VS_L.XA / VS_W.XA (loser / winner, the same on
  both discs), said in the closing scene after the fight. Same drawing and voice routines as the story battles.
- No room behind these programs: the subtitle block travels in the blank variables at the program's end; the first instruction jumps to MOVER
  (tools/zsubs.py) which carries it to 0x80183000-0x80187000 = unused end of the first model's place (0x8015F000, 0x28000 long, largest .TAM
  144,500 bytes). Seen working on both discs in a full fight.
- G10A.OLP is the tightest story battle: it prepares 2 letter tiles a frame instead of 4.
- Disc space: 12 (disc 1) / 8 (disc 2) pairs of identical sound banks share one copy, which frees room for the programs that grew.

## Patch size (user: videos are never re-encoded; keep patches small)
- All 39 STR videos on both test discs are byte for byte the originals, at their original places (checked 2026-12-23): subtitles are drawn over them.
- What fills a patch is re-packed program code. zsubs.packlike() keeps the original's packed bytes and re-encodes only around changes (and the end, if the
  file would need one more sector). release.py takes moved files from their old place in the original and finds data shifted by a few bytes.
  Disc 1 13.1 -> 4.8 MB, disc 2 8.7 -> 2.9 MB.
- The patches were checked with our own reader (tools/vcdiff.py) and with the real xdelta3 3.0.11 (2026-12-23, github.com/jmacd/xdelta-gpl): both discs come out identical.
  D:\Claude\Delta Patcher is a window-only program with xdelta built in.

## Self-playing test (tools/autoplay.py, tools/redux/plans/autoplay.lua) - emulator only, nothing of it is on the discs
- Finds the mobile suits' records in memory by their shape (health, full health = 1000, sizes, ...; 0x16c bytes each, player first; the address differs
  per episode), sets the enemies' health to 0 and presses CIRCLE when a menu waits. So after-battle scenes, clips and endings can be seen.
- Enemies may only be destroyed while the fight display is on the screen (hud()). Before that the ORIGINAL game crashes too (LoadAddressError: 02A 8009b1f8,
  04A 8009a73c, disc 2 5B 80076c6c). Value 13 of a record is a gauge (0-20), not a constant. Records with size 10 are helper objects.
- 06A and disc 2 4A never end this way, on the original disc either: the ship must be shot down. YM_WAIT = checks before a hit, YM_HP = health left.
- The jump to an episode puts its number in memory on every frame 44-340 (stages.py, autoplay.py). Writing it only from 296 on went wrong when the title state was
  already one menu further (NEW GAME): the game had begun loading episode 1A, mixed two briefings and ran wild (PC 8001c938). A fault of the test, not of the disc.
- Title menu of disc 2: OPTION has MS VIEWER and MOVIE VIEWER; the movie viewer uses the title program's MOVIE call, so its clips have subtitles.
- Found that way: the ending of disc 2 (C8C.STR 65-109 s) has Japanese captions burned into the picture.

## Captions over burned-in text
- script/parts: "start end @rows,line,width | ..." = a black box of that size at that picture line, our text centred in it (zsubs boxes). Runtime overlay like all
  subtitles. Drawing: strips fully inside a box are blackened in one go, then only the letters' dots are written (the old way took too long for large
  boxes: one garbled video picture seen in 1 of 5 runs; none in the runs since).
- Programs without a movie carry no movie code. build_disc frees the places of all grown files before placing them.
