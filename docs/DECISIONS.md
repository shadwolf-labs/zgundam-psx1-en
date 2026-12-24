# Decisions

User decisions are in docs/PLAN.md ("Decisions made by the user"). Decisions taken while working
unattended go here, each with how to reverse it.

## 2026-12-23 (unattended)
1. Episode titles = the official English TV episode titles. Reverse: TITLES in tools/pictures.py.
2. Misspelt English names on the briefing map corrected (JABRO -> JABURO ...). Reverse: MAP in tools/pictures.py.
3. Narration subtitles at the bottom, radio subtitles at the top in battle (the bottom holds the game's gauges). Reverse: ybottom in tools/zsubs.py.
4. Identical sound banks share one copy on the disc to make room. Reverse: spare() in tools/build_disc.py.
5. Staff credits in English (user, 2026-12-23: the guessed names are good as they are). Japanese names have no written reading on the disc; voice actors and well-known staff are certain, these readings are
   guesses: Kenichi So, Liu Diyu, Koji Sasaki, Naoaki Isshiki, Hitoshi Mano, Kazunori Sugita, Fumiko Tamura, Tomokazu Nagashima, Hiroaki Yanagishita,
   Takeshi Sato, Hitoshi Waratani, Shinichi Sasakado, Buyu, Yasuko Kadoya, Masumi Asai, Akihisa Saotome, Yuki Abe, Hiromitsu Kohsaka, Yoshie Sawa,
   Haruhisa Hayakawa, Norimasa Yamanaka, Kenya Ueno, Naoto Echizen, Yumiko Kawasaka and most other game staff first names. Reverse: tools/credits_text.py.
6. The speech queue counts only jobs that hold a model, not scripts waiting for a turn (all projects waited for each other). Never more than two on the PC,
   one for this project, as before. Reverse: PS in tools/asr_queue.py.
7. The announcer reading an episode title gets no subtitle: the title is on screen in English. Reverse: add disc1_T01_0 ... to script/speech.txt
   (tools/zsubs.py would also need the T files).
8. Misspelt words in the mobile suit data (disc 2 MS viewer) corrected with the game's own letters: GENERATOR, BAUND-DOC, PSYCHO GUNDAM, M-SHIELD,
   CLAY BAZOOKA, FUNNEL. Reverse: DATA in tools/pictures.py.
9. G10A.OLP (episode 10A) prepares its subtitle letters in smaller steps than the others: it is the fullest program. Reverse: block(tiles=) in tools/zsubs.py.
10. Clip lines that only one speech model heard clearly are used when they fit the scene and the game's own other recordings (05B "do you like my name",
   the first half minute of disc 2's opening); each is marked //? in script/parts/2_movies.txt until another model agrees. Reverse: remove the lines there.
11. Speech settled by majority of large-v2, large-v3, kotoba (2026-12-23). Readings that rest on sense as well as sound: disc 2 clip C3A "it's Katz's voice"
    (heard as kiki/kishu/kiki no koe), K06_f1c12 / VS_L_f1c6 "My Asshimar!" (heard as ashiba ga), K12_f1c1 "You were my...", K06_f1c11 "dead man's keepsake",
    K0A 5.4 "We can take one of them apart". Left without subtitle: single unclear shouts (OPEN_K 18.4 and 33.9, K13_f1c3 5.8, C05_f1c11). Reverse: script/parts.
12. anime-whisper as fourth opinion (2026-12-23): agrees with all narration. Clips K04B 5.1 / C3A 12.4 changed to "It'll hit the Audhumla!" (ataru: 4 of 4 and
    3 of 4 models; was "I'm crossing to"); C4B 111.7 "the power is theirs" (seiken by sense, all models write seisen "holy war"; was "world"). Reverse: script/parts/2_movies.txt.
    Radio C05_f1c14 (disc 2) "Damn you! Apolly...!" (3 of 4: eei, Apolly o; was "Apolly ga"). All other radio lines unchanged.
13. Ending of disc 2: burned-in Japanese captions covered by English on a black box (user's rule for burned-in text). "Haman War" is a literal reading of the
    game's own name; "Char's Counterattack" chosen by the user (2026-12-23); the dates "UC 0089 1. 17" / "UC 0092 12. 13" stay. Reverse: lines with @ in script/parts/2_movies.txt.
