# Mobile Suit Z Gundam (PlayStation) — English Translation

An English fan translation of *Kidou Senshi Z Gundam* (機動戦士Ｚガンダム, Mobile Suit Zeta Gundam, Bandai, 1997) for the
Sony PlayStation, by **shadwolf-labs**. Both discs are translated.

**Also known as:** Mobile Suit Zeta Gundam, Kidou Senshi Z Gundam. **Platform:** PlayStation (PS1 / PSX).

**Current version: 1.0** (23 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![The title screen of disc 1](screenshots/title.png)
![The title screen of disc 2](screenshots/title_disc2.png)

![A movie with subtitles](screenshots/movie.png)
![Radio voices in a battle](screenshots/battle_radio.png)

![An episode title](screenshots/episode_title.png)
![Radio voices before a launch](screenshots/briefing_radio.png)

## Translated

- English subtitles for the speech in the anime movies; songs are not subtitled
- English subtitles for the briefings and for the radio voices in the story battles and the versus mode
- The episode titles, with the official English titles of the TV series
- The Japanese captions in the ending of disc 2
- The cast and staff credits
- The original's own misspelt names in Latin letters (JABRO, ...)
- The title screen (with a credit line)

The subtitles are drawn over the movies by the game while they play; the movies themselves are unchanged.

Names follow the official English names of *Mobile Suit Zeta Gundam* (Kamille Bidan, Quattro Bajeena, Emma Sheen, Haman Karn ...).

## Patching

Only Track 01 of each disc changes; the music tracks stay as they are. Each disc has its own patch:

| Your copy (Redump) | Patch |
|---|---|
| `Mobile Suit Z-Gundam (Japan) (Disc 1) (Track 01).bin` | `Mobile.Suit.Z.Gundam.Disc.1.English.1.0.xdelta` |
| `Mobile Suit Z-Gundam (Japan) (Disc 2) (Track 01).bin` | `Mobile.Suit.Z.Gundam.Disc.2.English.1.0.xdelta` |

Apply it with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. Give the patched file
the original Track 01's name (or edit the `.cue` to match) and start the game from the original `.cue`. The patch refuses a
file that is not the right dump.

Checksums of Track 01 before patching (Redump):

| Disc | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| 1 | 578,660,208 | B95B57CE | aa7b9bf93c93ba8f9664c410c48092bd | 25346ee384a90f976726d964063c37b31bb4f768 |
| 2 | 483,578,256 | CE5AF229 | 949485cf63c9945bf93fbf43b79f686b | b76800bb9345e30ed615620534999ad39f4da3c3 |

After patching (English 1.0):

| Disc | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| 1 | 578,660,208 | A3E650AE | dfbc76e8901f0ec5e17c3202d1323990 | b57fbec52b466821c3d890a60b1ef3ce95d6288a |
| 2 | 483,578,256 | CDAFBAEB | 8ae74b969ca64051a2049dd9e3527f59 | f91dce4c33a53d9f68123be8db20c3657ceb8b87 |

The patched game is meant to run on a real PlayStation; the emulators used in making it were PCSX-Redux and DuckStation.

## Notes

- The game does not give the reading of some staff names in the credits; those use the most likely one.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow). No game data is
included in this repository. Put the Redump files in the project folder and extract the disc files to `work/disc1` and
`work/disc2`; then `python -X utf8 tools/build_disc.py t1` builds both discs and `python -X utf8 tools/release.py t1 1.0`
makes the patches. [`NOTES.md`](NOTES.md) describes the game's formats and the techniques used.

## Credits

Translation and tools by shadwolf-labs. Fonts: Cabin (SIL Open Font Licence) and DejaVu (Bitstream Vera licence), see
[`tools/fonts`](tools/fonts).

*Mobile Suit Z Gundam* © SOTSU AGENCY / SUNRISE, game © BANDAI 1997. This is an unofficial fan translation; it contains no game data.
