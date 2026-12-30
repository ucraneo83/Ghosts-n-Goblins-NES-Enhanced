GHOSTS'N GOBLINS - ENHANCED (NES)
=================================
The 1986 NES game (USA version), improved for the NES itself: 60 pictures a second instead of 20 at the same
game speed, three save files with autosave, colours after the arcade game, and an easier setting.

Current build: 15, CRC32 DA4EA844, 2026-12-30

FILES
  Ghosts'n Goblins - Enhanced.nes  the game. It always has this name, so your saves keep working with new builds
  GNG-README.txt                   this file
  GNG-TESTING.md                   what to try, and what to write down when something is wrong

  The .nes file holds the original game, so do not pass it on. On GitHub there is no .nes file, only the source
  and a patch that makes it from your own ROM (docs/PATCH.md there):
  https://github.com/ucraneo83/Ghosts-n-Goblins-NES-Enhanced

HOW TO RUN IT
  An NES emulator, or a flash cartridge that knows the MMC3 board (mapper 4) with 8 KB of battery RAM and CHR RAM.
  Set it to NTSC. We tested it in Mesen, and stage 1 in QuickNES (RetroArch); other emulators should work, and it helps to hear which ones do.
  The game saves like a cartridge with a battery (.sav or .srm). RetroArch writes that file when the game is
  closed: use "Close Content", or set Settings > Saving > SaveRAM Autosave Interval.

BUTTONS
  Control pad  walk, duck, climb
  A            jump (in menus: choose)
  B            throw the weapon (in menus: back)
  START        pause (in menus: choose)
  SELECT       while playing: 60 pictures a second, or the original 20

STARTING
  1 PLAYER     opens the file screen: choose an empty file for a new game, or a used one to go on
  2 PLAYERS    as in the original, not saved
  CONTINUE     goes on at once with the newest file; it appears as soon as there is one
  On the file screen there are also COPY, ERASE and OPTIONS (autosave, frame rate, colors, difficulty).

WHAT CHANGED
  - Arthur, the camera and the picture move 60 times a second instead of 20. The game is not faster.
    Enemies still decide 20 times a second, as in the original, and are drawn smoothly in between.
  - Half-built figures are no longer shown, and Arthur does not flicker.
  - Three save files. The game saves by itself at every checkpoint, after every stage and at a game over. You go
    on at the beginning of the last section you reached, with weapon, lives and score.
  - COLORS: ARCADE gives stages, figures, title, intro and ending colours after the arcade game. NES gives the
    original ones.
  - The weapon in a frame and the spare lives are on the screen (with the arcade colours).
  - DIFFICULTY: EASY gives 5 lives instead of 3, twice as long without harm after a hit, the clock at half
    speed, and your armour back at every checkpoint. NORMAL is the original.
  - The game always starts after power-on; the original sometimes stays black.
  - The original stops after about a dozen hits in armour while ducking, all in one life. This one goes on.
  Levels, enemies, music, sound effects and Arthur's jump are the original's.

NOT TESTED
  - a real NES or a flash cartridge
  - emulators other than Mesen and QuickNES
  - a whole game played by a person from start to end

ABOUT THE CODE
  The code of this project was built with Claude, from Anthropic, under the maintainer's supervision. What this project adds is licensed under PolyForm Noncommercial 1.0.0; see the LICENSE file. The original game belongs to Capcom.
  Credits: Fair Knight by andrewjose (its published ROM map was used as a reference for addresses, none of its code),
  Reset Fix by TakuikaNinja (made the start-up fault known; our fix is our own), cc65, Mesen, and the MAME
  project's documentation of the arcade board.

BUILDS
  4   85485BA2   2026-12-27   30 pictures a second
  5   55304CE3   2026-12-27   60 pictures a second
  6   6EB07EC9   2026-12-27   three save files, autosave, options, arcade colours; Arthur does not flicker any more
  7   CA237394   2026-12-27   Arthur's armour in the intro is steel; all backgrounds measured against the arcade
  8   6306FFDE   2026-12-27   knights and small devils violet; the fire no longer turns pink
  9   969B380B   2026-12-27   Satan in the castle has the right colours; title with a blue shadow
  10  64BB0099   2026-12-27   ice palace and water blue instead of turquoise
  11  59E9F21F   2026-12-27   DIFFICULTY: NORMAL or EASY
  12  897F7479   2026-12-27   graveyard: the tombstones that stop Arthur are light, fence and crosses dark
  13  9FE980A2   2026-12-27   ENHANCED on the title, in the manner of the logo; the game itself is that of build 12
  14  78D2A3A1   2026-12-27   weapon, fire and bats keep their blue everywhere; weapon in the middle of its frame, which no longer flickers
  15  DA4EA844   2026-12-30   the title is the original's own again; a rare stop of the original game corrected (many hits while ducking)
