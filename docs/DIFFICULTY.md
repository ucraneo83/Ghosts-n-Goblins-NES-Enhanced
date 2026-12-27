# Difficulty

Phase 4, first part, 2026-12-27 (build 11). An option with two settings, NORMAL and EASY, kept in the battery RAM like the others.

**NORMAL is the original.** It is what a new cartridge begins with, and also what files and options of older builds get.

**EASY** changes four things, each at one place. Levels, enemies, their number, speed and behaviour stay as they are.

| | Original, NORMAL | EASY | Where |
|---|---|---|---|
| Lives of a new game and after a game over | 3 | 5 | `easy_lives`, `save_file` in `src/save.s` |
| One second of the clock | 60 frames | 120 | `clock_tick` in `src/save_hooks.s` |
| No harm after a hit | 86 frames | 173 | `a_inc647` in `src/fixed2.s`: the counter counts in every other step |
| Armour at a checkpoint or in a new stage | as he comes | given back | `save_auto` in `src/save.s` |

The demo runs with recorded buttons and always as NORMAL (`is_easy`).

## Proof
`test/difficulty.py` chooses the option on the screen as a player does and measures all of the above with both settings, the protection also at 20 ticks.
The option is kept without power, and the demo is the same with both. `test/compare.py` plays NORMAL against the original ROM, byte by byte.

## Not there yet
- A HARD setting.
- The difficulty is one for all three files.
- Nobody has judged by playing whether EASY is easy enough.
