# Sound

Phase 7, 2026-12-27. The sound driver is the original one, unchanged (bank 3, `$8380` called by the NMI once a frame, `$8383` starts a number).

## It sounds like the original
`test/sound.py` starts every number in both ROMs at the same moment, the enhanced one at 60, and compares every write to the sound chip.

| | Result |
|---|---|
| 32 effects, 450 frames each | every write equal, in the same frame |
| 7 pieces of music (`02` `03` `04` `05` `07` `0B` `0D`), a minute each | every write equal, in the same frame |
| From power-on through title and demo, 4,200 frames | 2,996 writes, same order, 0 frames apart |

Number `26` makes no sound in either ROM. With one byte of the sound data changed, the test fails in the first frame.

In play at 60 an effect can begin a frame earlier than in the original, because its cause is noticed earlier (`docs/60-TICKS.md`).

## Why the driver was not made faster
The plan was to measure it and to shorten it. Measured: 453 cycles a frame on average, at most 1,578, in both ROMs. That is 1.5 % and 5 % of a
frame. The longest tick of the whole game leaves more than 3,000 cycles free (`docs/BENCHMARKS.md`). A faster driver would change nothing that a player can
notice, and could only do harm to the music.
