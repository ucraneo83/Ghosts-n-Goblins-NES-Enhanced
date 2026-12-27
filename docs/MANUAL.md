# Manual

Ghosts'n Goblins - Enhanced, for the NES (NTSC). The game itself is the original: same levels, enemies, speed and, if you
want, difficulty.

## Buttons
| | |
|---|---|
| Control pad | walk, duck, climb |
| A | jump |
| B | throw the weapon (up to three are on the screen) |
| START | pause |
| SELECT | in play: 60 pictures a second, or the original 20 |

## Starting
**1 PLAYER** opens the file screen. Choose an empty file for a new game or a used one to go on. **2 PLAYERS** plays as in the original and is
not saved. **CONTINUE** goes on at once with the file that was saved last; it appears as soon as there is one.

### The file screen
Up and down move, A or START chooses, B goes back.

- **A file** shows stage, round, weapon, lives and score. A heart means that both rounds were finished with it once.
- **COPY** asks from which file and to which one. **ERASE** asks which one. Both name the file and ask again before anything is lost.
- **OPTIONS**
  - AUTOSAVE: ON or OFF.
  - FRAME RATE: 60, or the original 20. The speed of the game is the same.
  - COLORS: ARCADE, colours and figures after the arcade game, or NES, the original ones.
  - DIFFICULTY: NORMAL, exactly the original, or EASY.

### EASY
Levels and enemies are the same. But:
- you begin with **5 lives** instead of 3, also after a game over;
- after a hit nothing can harm you for about **3 seconds** instead of 1.5;
- the **clock** runs at half speed;
- at every checkpoint and in every new stage you get your **armour** back.

You can change it at any time in the options. Lives count from the next new game, everything else at once.

## Saving
The game saves by itself when you reach a new section (about the middle and the end of a stage) and when a stage is finished. With the
arcade colours the frame around the weapon blinks for a second. You go on at the beginning of that section, with the
weapon, lives and score you had there.

After a **game over** the file holds the same section with 3 lives (EASY: 5) and a score of 0, as the CONTINUE of the original gives.

The high score and the options are kept too. If the power fails while the game saves, the save before it is still there.

## On the screen
With the arcade colours at 60: the weapon in its frame at the bottom, and the spare lives at the left (a head and a number).

## What it needs
A flash cartridge or emulator that knows the MMC3 board (mapper 4) with 8 KB of battery RAM and CHR RAM. It was tested in Mesen, and in
the project's own NES core. It has not been tested on a console yet.
