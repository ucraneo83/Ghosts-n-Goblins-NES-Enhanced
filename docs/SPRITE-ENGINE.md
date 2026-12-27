# The new sprite engine

Phase 2, second step, 2026-12-26 (build 2; the numbers below are from it). `src/engine.s` in its own bank, `src/sprite_task.s`, `src/nmi_oam.s`, data
from `tools/sprites.py`. The picture is the one of the original; only the time it takes and the pages the NMI
sends have changed.

## What the original does (bank 4, `$8000`)
1. Swaps objects 0 and 3 in five tables (and back at the end), so that Arthur is drawn fourth.
2. Copies position, frame and attribute of up to 20 visible objects into a list at `$0480`.
3. For each object: looks up the frame (count, number of an offset list, then tile and flip bits), the offsets
   and a palette list, and writes sprite by sprite into page 2. Three helper routines add 1 to a pointer and are
   called for almost every byte.
4. Fills the rest of page 2 with `$FF`, byte by byte.
5. Copies page 2 backwards into page 3. The NMI shows both pages in turn; that is how the game flickers.

Rules that the new engine keeps: tile `$FF` is left out; a sprite to the right of or below its object that
passes 255 is left out, one to the left or above goes round to the other side; attribute `$FF` ends the list;
the 65th and later sprites go to the beginning of page 3, and page 2 follows them backwards.

Frame `$FF` is not in the ROM: it is the score and the time, a frame of 19 sprites in RAM at `$06D6`.

## What is new
- **Data:** the build joins frame, offsets and palettes into streams of 4 bytes for each sprite, in the order
  of the OAM (7,440 bytes, and 2,784 bytes of palette lists). One index runs through all of them.
- **Two paths:** if the whole object is on the screen and page 2 has room, no sprite needs a check. Everything else goes
  through `careful`, with every rule above. The score has a path of its own.
- **No swapping:** the objects are visited in the order 3, 1, 2, 0, 4 .. 24. Their tables are only read.
- **Copy and fill** without loops, entered at the right place.
- **Empty sprites** (tile `$FF`) inside of a frame, as in the last boss and 55 others, have a loop of their own since build 5
  (71 -> about 80 cycles a sprite instead of 160).
- **The score** (19 characters, some of them empty) is written character by character without any loop at 60 (build 6). Before, it
  needed room for all 19 in the page and otherwise took the slow path, which was the case in the most crowded frames.
- **Enemies that moved in this frame** are drawn where they are, without working out a place in between (build 6).
- **At 60 ticks** each frame makes one page only; the engine is assembled twice, forwards and backwards (`docs/60-TICKS.md`).
- **Finished pages only:** while page 2 is made, the NMI goes on sending page 3; then page 2, while page 3 is
  made; then both in turn again. No extra memory is needed.

## Time
Cycles per tick at 20 ticks a second; the same seven sections and the same input for both.

| | Original | New |
|---|---|---|
| Sprite engine | 24,350 | 6,859 |
| Whole tick without NMI, average | 36,187 | 19,896 |
| Highest 95 % value of a section | 52,649 | 35,181 |
| Longest tick | 60,338 | 44,396 |
| Ticks that need more than one frame | 96.5 % | 11.3 % |

(Sections 0, 1, 3, 7, 9, 12, 13; 1,500 frames each. Two frames are 59,561 cycles: the longest tick with the two
longest NMIs is 52,266, so every tick measured now fits into two frames. Bank switches cost 1,137 cycles a tick.)

## Proof
| Test | Result |
|---|---|
| Duel: random sets of objects, both engines (`test/sprites.py duel`) | 3,000 sets, 2,094 with more than 64 sprites: no difference |
| Referee: the original engine draws again what the new one drew, in every tick of whole playthroughs | no difference |
| NMI forced at random moments of the engine | 1,800 cases, no unfinished page |
| Unfinished pages in play | original up to 12 % of the frames in the sections counted, new none |
| Five engines broken on purpose | all noticed |
