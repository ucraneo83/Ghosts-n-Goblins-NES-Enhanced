# Benchmarks

Build 11 against the original ROM, 2026-12-27. Measured on a console of our own (`test/core.cpp`), whose cycles are equal to those of Mesen
(`test/mesen.py`: 1,574 ticks, difference at most 0 cycles). NTSC, 60.1 frames a second, 29,780 cycles in a frame. No overclocking.

## Speed and smoothness: `test/benchmark.py`
Both ROMs begin at the same place with the same state and get the same buttons, two plays of up to 900 frames at each of 20 places (14 sections and
six boss scenes).

| | Original | Enhanced |
|---|---|---|
| Decisions of the game a second (the speed) | 20.0 | 20.0 |
| Steps a second in which Arthur walks | 20.0 | 60 (59.7 to 60.1) |

- The speed is the same at every place, and neither of the two slows down there. In the throne hall both count 15.0, because the counter rests in the
  opening scene.
- Enemies decide 20 times a second in both; the enhanced ROM draws them 60 times, in between (`docs/60-TICKS.md`).

## Does the work fit into a frame? `test/load.py`
Cycles of a tick, mean / longest, random buttons, 900 to 3,000 ticks for each place. A longer tick than 29,780 would leave out a picture.

| Section | Original colours | Arcade look |
|---|---|---|
| 0 | 13452 / 22483 (75 %) | 13731 / 22684 (76 %) |
| 1 | 12384 / 21325 (72 %) | 12811 / 18417 (62 %) |
| 2 | 12672 / 21209 (71 %) | - |
| 3 | 14022 / 23847 (80 %) | 14449 / 24051 (81 %) |
| 4 | 13251 / 21175 (71 %) | - |
| 5 | 14147 / 23789 (80 %) | - |
| 6 | 10946 / 18082 (61 %) | - |
| 7 | 15096 / 24891 (84 %) | 14862 / 22973 (77 %) |
| 8 | 12160 / 23524 (79 %) | - |
| 9 | 14886 / 23043 (77 %) | 15119 / 23250 (78 %) |
| 10 | 11433 / 19257 (65 %) | - |
| 11 | 13246 / 20558 (69 %) | - |
| 12 | 13471 / 23019 (77 %) | 14639 / 23050 (77 %) |
| 13 | 12750 / 16807 (56 %) | - |
| 0:18 raft at the end of the graveyard | 11324 / 19476 (65 %) | 11563 / 19680 (66 %) |
| 6:0 giant at the hill | 12079 / 21890 (74 %) | 13104 / 22340 (75 %) |
| 8:32 dragon, teal cave | 17918 / 26332 (88 %) | 18845 / 26367 (89 %) |
| 10:22 dragon, bridge | 15756 / 25529 (86 %) | 17052 / 25571 (86 %) |
| 12:7 castle, upper stage | 13306 / 23941 (80 %) | 13834 / 22210 (75 %) |
| 13:0 final devil | 12811 / 19030 (64 %) | 12932 / 18731 (63 %) |

**0 of 55,063 ticks were too long;** the longest took 26,367 cycles, 89 % of a frame.

## Other comparisons
| | Original | Enhanced |
|---|---|---|
| Sprite engine, average of 200 random scenes (`test/sprites.py duel`) | 33,218 cycles | 13,058 cycles |
| A tap of one frame counts (`test/smooth.py --taps`) | 1 of 3 | 3 of 3 |
| A save at a checkpoint | - | about 3,200 cycles, a tenth of a frame |

## What this does not say
Nothing here was measured on a real console. Fights with bosses were measured with an Arthur who cannot be harmed, not played to the end.
