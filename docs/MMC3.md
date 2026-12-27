# The move from UNROM to MMC3

Phase 2, first step, 2026-12-26. The game is unchanged; only the board under it is new. Build 1,
CRC32 `4984EC68`.

## The board
Mapper 4 (MMC3), 256 KB PRG, 8 KB CHR RAM, 8 KB battery RAM, NES 2.0 header.
16 KB banks: 0-6 as in the original, 7 holds our reset code, 8-14 were empty (112 KB; now 8 and 10 hold the sprite engine, 9 Arthur and the ticks, 11 saving), the original bank 7 is
last and always at `$C000`. In the fixed bank 143 bytes are now free (`$C03A-$C0C8`): the reset code moved out.

## What changed in the original code
32 bank switches (`sta $C00n`, `sta $C000,y`) became `jsr set_bank` or `jsr map_bank`, three bytes for three.
No other instruction moved or changed. The list is `src/patches.txt`; the build stops if a switch is left.

`set_bank` (`src/kernel.s`) sets `bank` before it touches the MMC3. The NMI maps the sound driver and puts
back the bank in `bank`, so an NMI at any point of the switch does no harm. Seven switches of the original set
`bank` only afterwards; there the gap was one instruction, here it would have been the whole routine.

## Start and reset
The original waits for one vblank and may then switch its NMI on while the PPU still ignores it; it never
starts. In our core, with undefined memory and a PPU that warms up as on a console, it starts in 20 of 20
cases when the vblank flag is clear at power-on and in 0 of 20 when it is set. The new reset waits for two
vblanks and starts in 40 of 40. That the original has this fault was known (Reset Fix by TakuikaNinja,
romhacking.net 8028); our fix is our own.

## The battery RAM is off while the game runs
While loading the first section the game looks up the screen left of the stage (`$E95C`) and reads
60 bytes from `$7846` to `$7929`. The original board has nothing there, and every read gives `$78`. With battery RAM switched
on, saved data would become picture and attribute data for columns left of the start. So `$A001` stays 0 except for the moments
of saving and loading, and these bytes of the RAM hold `$78` as well, for emulators that never switch it off (`docs/SAVING.md`).

## Proof that it plays the same (`test/all.sh`)
| Test | Result |
|---|---|
| Cost-neutral: switches charged as in the original; RAM, video memory and picture in every frame | 86,691 frames, all identical: 14 sections, the whole game twice round with the ending, demo, two players until game over, stage door, stage 6 without the cross |
| True speed: game state whenever both have finished a tick | 14 sections, two input sequences, one with deaths: identical |
| Mesen: state after every tick of a scripted game | 1,097 ticks identical |
| Bank switches used in these runs | all 32 |
| NMI forced before every instruction of a switch | 720 cases, all right; 760 of 760 wrong with a kernel that sets `bank` too late |
| Planted faults (tick length, invincibility timer) | both found |
| Cold start with undefined memory, reset button | right |

Our core counts the cycles of a tick exactly like Mesen (134 ticks of play, no difference).

## Cost
Work per tick rises by about 650-1,000 cycles (2-3 %), because a switch takes about 70 cycles instead of 5. The game
still runs at 3 frames per tick everywhere. Up to 5 % of the pictures differ from the original at true speed:
the sprite engine is often still building when the NMI sends its page (in up to 16 % of the frames, in both
ROMs), and the interruption now falls a little later. The new sprite engine has to end this.

## Not tested
A real console or flash cartridge; other emulators than Mesen; PAL.
