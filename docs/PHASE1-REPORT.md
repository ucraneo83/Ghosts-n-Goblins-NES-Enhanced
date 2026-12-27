# Phase 1 report: ROM, tools, engine, first measurements

2026-12-26. The game has not been modified. "Measured" means by us, on the original ROM, with
`test/profile.py`; anything taken from others is marked with its source.

## 1. Result in short

1. The ROM is identified and disassembled; the disassembly assembles back to the identical file.
2. **The original does not run at 20 updates per second because it is overloaded. It waits on purpose.**
   The scheduler (`$C39C`) starts a tick only after `tick_frames` (`$CD`) frames, and play sets that to 3
   (`$D242`). In 13,892 measured ticks of play, one took longer than 3 frames (section 13).
3. Raising the rate still needs much faster code: an average tick costs 35,281 cycles, and one frame has
   29,780. The sprite engine alone takes 23,531 of them.
4. 60 updates per second is **not yet shown to be possible** by our own work. One published patch claims it
   (section 5). Section 6 gives what has to be gained.
5. Saving cannot be done on the original board. It needs a mapper with battery RAM (section 7).

## 2. The ROM

| | |
|---|---|
| File | `Ghosts'n Goblins (USA).nes`, 131,088 bytes, iNES header `4E 45 53 1A 08 00 21 00 ..00` |
| CRC32 / SHA-1 with header | `87ED54AA` / `8de81d363e11cecb570a9d18237f7b56b2b659db` |
| CRC32 / SHA-1 without header | `B4E4879E` / `ca03c76b65f0fe5b1d05149d7e9a97b4d5f44a27` |
| SHA-256 with header | `fbd02d2c92b623e23b08cd56c4a1960cbe2d3a24314a7a086a9e5688e1decd08` |
| Board | mapper 2 (UNROM), 8 x 16 KB PRG, CHR RAM, vertical mirroring, no battery |
| Vectors | NMI `$C0F0`, RESET `$C008`, IRQ `$C008` |
| Free runs of `$FF` | bank 0 `$B560` 2,720; bank 1 `$8B0F` 3,313; bank 2 `$89D1` 3,405; fixed bank almost full |

**Open point.** The Fair Knight project names a file with CRC32 `102A8B76` as its clean ROM. All nine places
whose original bytes it publishes are identical in ours, but no header we tried gives that checksum, so we
cannot say whether the two files differ only in the header. Patches made for that file must not be assumed
to fit ours, nor ours theirs.

## 3. Tools

| Tool | Does | State |
|---|---|---|
| `tools/identify.py` | header, checksums, vectors, free runs | works |
| `tools/disasm.py` + `tools/symbols.txt` | ROM -> ca65 source with labels, names, cross references | rebuild identical, with and without the emulator log |
| `tools/build.sh` | disassemble, assemble, link, compare | works |
| `test/core.cpp`, `test/nes.py` | NES core: cycles per ROM byte, code/data log | runs all 14 sections; cycles per tick equal to Mesen (checked later, `docs/MMC3.md`) |
| `test/profile.py` | work per tick for each section | works |

The generated source holds the game's code and data, so it stays in `build/` and is never published. The
repository holds the program that makes it and our names and comments. 10,962 instructions are found from the
recorded entry points. Banks 0, 5 and 6 and most of bank 1 are still undescribed data.

## 4. How the engine works

- **Tasks.** Seven tasks with 32-byte stacks (`$C3BC`, `$C3CE`) run one after another, each until it yields
  (`$C336`) or sleeps (`$C313`). When all are done the game waits for the next tick.
- **NMI** (`$C0F0`): sprite DMA from page 2 and page 3 in turn, PPU queues, 32 attribute bytes, scroll, pads,
  sound (bank 3 `$8380`), task timers.
- **Sprites** (task `$F34F`, bank 4 `$8000`): a display list of at most 20 objects, metasprites into page 2,
  the rest filled with `$FF`, then a copy in reverse order into page 3. Showing the pages in turn is what
  makes the flicker.
- During drawing, objects 0 and 3 are swapped in memory. Any code or test that looks at Arthur
  (object 0) in an NMI can see object 3 instead.
- Speeds are distances per tick, so running ticks more often makes the game faster. Every speed, timer and
  animation counter has to be converted for a higher rate.

## 5. What others have done

| Work | What it is | Use here |
|---|---|---|
| Displaced Gamers, "Behind the Code" (Dec 2024) and "Talkin' Code" 6 (Jan 2025) | videos on this sprite engine and 60 fps | known to us through articles only; the videos were not watched |
| `CornN64/Ghost_n_Goblins-60fps` (Dec 2026) | BPS patch. Its README claims 60 updates, 8,565 cycles per update on average, 23,645 worst; emulators only; enemies keep 20 updates and are drawn in between; jumps can differ slightly | **claims not checked by us**; no licence, so nothing of it is used |
| `andrewjose/fair-knight` | hack with options, 60 fps picture over 20 Hz logic, and a detailed ROM map | its map is our cross reference, credited; no licence, so its code was not read or used |
| romhacking.net: Reset Fix, MMC3 patch, Restoration, arcade graphics hack | listed in search results; the pages refused our requests | to be read in a browser; not used |

Reset Fix matters to us: its listing says the game sometimes fails to start because its reset code relies on
the PPU's power-on state. `$C008` waits for one vblank only, which agrees with that. (Confirmed and repaired in phase 2, `docs/MMC3.md`.)

## 6. Measurements

3,000 frames per section, random input, Arthur kept alive, only real play counted. "Work" is cycles from the
start of a tick until all tasks are done, without the NMI.

| Section | Stage | Mean | 95 % | Most | NMI mean | NMI most | Lines per frame with more than 8 sprites |
|---|---|---|---|---|---|---|---|
| 0 | 1 | 36,330 | 42,632 | 46,836 | 2,541 | 3,937 | 7.0 |
| 1 | 1 | 31,707 | 37,758 | 43,407 | 2,546 | 4,999 | 0.2 |
| 2 | 1 | 32,090 | 38,708 | 44,046 | 2,559 | 3,946 | 2.3 |
| 3 | 2 | 40,293 | 47,492 | 55,720 | 2,534 | 4,873 | 1.4 |
| 4 | 2 | 37,392 | 46,817 | 54,357 | 2,530 | 4,873 | 0.3 |
| 5 | 2 | 40,342 | 45,202 | 52,124 | 2,516 | 5,111 | 1.5 |
| 6 | 2 | 30,260 | 39,264 | 43,883 | 2,438 | 4,800 | 8.1 |
| 7 | 3 | 39,154 | 47,984 | 60,338 | 2,573 | 3,815 | 6.5 |
| 8 | 3 | 28,599 | 34,177 | 41,076 | 2,514 | 3,629 | 0.5 |
| 9 | 4 | 44,545 | 53,008 | 60,487 | 2,518 | 4,999 | 1.4 |
| 10 | 4 | 32,530 | 37,110 | 43,051 | 2,513 | 3,591 | 0.4 |
| 11 | 5 | 36,636 | 42,729 | 47,248 | 2,539 | 5,030 | 1.0 |
| 12 | 6 | 34,655 | 40,754 | 47,584 | 2,544 | 4,076 | 1.3 |
| 13 | last | 29,758 | 32,951 | 223,126 * | 2,520 | 5,039 | 5.0 |

\* one tick, probably loading; not looked into yet.

Average tick by part (cycles; NMI, pads and sound are for the three frames of a tick):

| Part | Cycles |
|---|---|
| **Sprite engine** | **23,531** |
| - metasprites | 8,736 |
| - reversed copy to page 3 | 6,517 |
| - three "add 1 to a pointer" helpers, called for every byte | 4,843 |
| - fill with `$FF` | 2,437 |
| - display list and swaps | 951 |
| Game code in the fixed bank (player, scrolling, collisions, objects) | 9,891 |
| NMI | 4,369 |
| Sound | 1,725 |
| Pads | 1,633 |
| Objects, bank 4 | 1,180 |
| Scheduler, generators | 400 |

### What that means for the target

- **30 updates:** two frames hold about 54,500 cycles after a typical NMI. All 95 % values fit already; the
  worst ticks of sections 3, 7 and 9 do not. The reversed copy alone costs 6,517, so this looks within reach.
- **60 updates:** one frame holds about 27,200 after a typical NMI and 24,700 after the longest. The average
  tick must lose at least a quarter, the average of section 9 about 40 %, and the worst tick about 60 %.
  The sprite engine is the place to start, but it cannot give all of that in the worst ticks. The rest has to
  come from game code or from spreading work over several frames.

### Limits of these numbers
Random input reaches only part of each section; bosses, two players and the second round are not covered on
purpose. The core counts like Mesen (134 of 134 ticks, checked in phase 2), but was not compared with a
console. Fair Knight's published
range (30,600-39,400 per tick) is close to ours and was measured with other tools.

## 7. Saving (scope added by the user on 2026-12-26)

UNROM has no memory that survives power-off. Candidates:

| Mapper | For | Against |
|---|---|---|
| **MMC3, 8 KB battery RAM, 8 KB CHR RAM** (chosen by the user) | fast bank switching, IRQ, up to 512 KB, wide support, used in our FF1 project | the switched 16 KB area becomes two 8 KB halves: every bank switch must be rewritten |
| MMC1 | closest bank layout to UNROM | a bank switch takes five writes, and an NMI can break into it |
| UNROM 512 (30) | almost the same as the original | saves by writing flash, no extra RAM, less support |

The added 8 KB would also hold the sprite buffers and in-between positions a higher rate needs. The plan is
in `ROADMAP.md`, phase 6.

## 8. Next step

Phase 2, first item: move the unchanged game to MMC3 and prove with the core that it plays
identically, tick for tick. Then replace the sprite engine and measure again.
