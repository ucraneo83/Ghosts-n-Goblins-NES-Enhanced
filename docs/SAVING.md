# Saving

Phase 6, first part, 2026-12-27 (build 6). `src/save.s` (files), `src/files.s` (file screen), `src/save_hooks.s` (where the original
meets them), bank 11. Test: `test/save.py`.

## For the player
- **1 PLAYER** opens the file screen: three files with stage, round, weapon, lives and score. An empty file begins a new game,
  a used one goes on. COPY, ERASE (asks first) and OPTIONS are below. B goes back.
- **The game saves by itself** when a new section or stage is reached. Going on begins at the start of that section with the
  weapon, lives and score of that moment. Between two such places nothing is saved.
- **Game over** saves what the CONTINUE of the original gives: the same section, 3 lives, score 0.
- **CONTINUE** on the title goes straight to the file saved last. If a game was played since power-on, it is the original one.
- **Both rounds finished:** the file begins again and shows a heart.
- **OPTIONS:** autosave on or off, frame rate 60 or 20 (the original), colours, difficulty. Kept, like the high score.
- Two players: played as in the original, not saved; their high score is.

## How it is stored
8 KB of battery RAM at `$6000`; 256 bytes hold the files.

| Address | |
|---|---|
| `$6000-$603F`, `$6040-$607F`, `$6080-$60BF` | files 1 to 3, two copies of 32 bytes each |
| `$60C0-$60FF` | options and high score, two copies |
| `$7846-$7929` | always `$78`: the game reads here by mistake (`docs/MMC3.md`) and must find what an open bus gives, also on emulators that never switch the RAM off |

A copy: `GNG`, version, serial number (2 bytes), flags, section, round, weapon, lives, score (6 digits), next bonus life (4),
zeros, two check sums. All copies share one serial number that goes up with every save.

- **Power failure.** A save goes over the older copy and writes its first byte last. Until then the other copy counts.
- **Damage.** A copy with a wrong sum does not exist; the other one is used.
- **The RAM is off** except for the moments of reading and writing (`$A001`), so a dying console cannot write into it.
- After a death the original goes back from sections 2, 5 and 6 to 1 and 4; the file holds that section.

## Memory and time
Four bytes of RAM (`stamp`, `cur_slot`, `save_flags`), proven free by `test/memory.py`. A save at a checkpoint takes 3,157 cycles
(a tenth of a frame), after a stage 6,111. The file screen uses the memory of the 60 ticks, which is set up anew when play begins.

## Proof
`test/save.py`, played through the title and the file screen.

| Test | Result |
|---|---|
| New game, checkpoint, power off, CONTINUE | section, weapon, lives, score, bonus: all back |
| The same from the file screen; after a stage; after a game over; the CONTINUE of the original | right |
| Two players, demo | file unchanged |
| Power cut after each write of three saves | 63 cases: always the old or the new file, never none |
| Each byte of the newest copy damaged | 32 cases: the older copy is used |
| Battery RAM full of rubbish (60 times), `$00`, `$FF`, `$78` | no file, no crash |
| An emulator that never switches the RAM off, full of rubbish | same picture and state for 900 frames of play |
| Copy, erase (NO and YES), options kept without power | right |
| Both rounds finished | file begins again, with its mark |

## Not there yet
- Play time in the file. The difficulty is an option for all files (`docs/DIFFICULTY.md`).
- Nothing on the screen says that the game saves. Up to build 13 the frame of the weapon blinked; it was taken for a fault and is gone.
- Not tested on a console or flash cartridge. In Mesen the file survives a new start (`test/mesen_save.py`).
