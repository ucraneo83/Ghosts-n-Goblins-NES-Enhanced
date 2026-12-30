# Roadmap

Ghosts 'n Goblins NES Enhanced: a native NES enhancement of Ghosts'n Goblins (USA), aiming at
stable 60 updates per second on a stock NTSC console, at the original game speed.

A box is ticked only when the item is built **and** tested. Nothing here is a promise that a goal can
be reached; where one cannot, the measurements that show it go into `docs/`.

## Phase 1: research, ROM, tools, disassembly
- [x] ROM identified: checksums, mapper, vectors, free space (`tools/identify.py`)
- [x] Reproducible disassembly that assembles back to the identical ROM (`tools/build.sh`)
- [x] Profiling core for the original engine (`test/core.cpp`, `test/profile.py`)
- [x] Existing hacks, patches and investigations surveyed
- [x] Research report (`docs/PHASE1-REPORT.md`)
- [ ] Routines and memory named and commented in full (`tools/symbols.txt`, goes on through phase 2)
- [x] Core compared with a second emulator (Mesen): same cycles in 134 of 134 ticks

## Phase 2: engine
- [x] Mapper change UNROM -> MMC3 with 8 KB battery RAM and CHR RAM, game otherwise unchanged (`docs/MMC3.md`)
- [x] Cold start made certain (the original sometimes does not start)
- [x] Sprite engine rewritten, picture identical to the original, no unfinished sprite pages (`docs/SPRITE-ENGINE.md`)
- [ ] Tile lookup `$E95C` made faster (its reads outside of the ROM do no harm any more, `docs/MMC3.md`)
- [ ] Bank switches made cheaper or fewer (2-3 % of a tick since the mapper change)
- [ ] NMI: sound and PPU work measured and shortened
- [x] Our memory proven free by following all code of the original, bosses included (`test/memory.py`)
- [ ] New state in the added 8 KB

## Phase 3: frame rate
- [x] 30 updates per second at the original speed (builds 3 and 4)
- [x] 60 updates per second at the original speed for Arthur, camera and picture; enemies decide 20 times, spread over 3
      frames, and are drawn in between (`docs/60-TICKS.md`)
- [x] Worst case of every section and six boss starts measured on every build (`test/load.py`, part of `test/all.sh`)
- [ ] Checked on a real console
- [x] Classic mode keeps the original 20 updates per second (SELECT in play, or in the options)

## Phase 4: play
- Collisions and enemy behaviour stay as in the original: other rules were dropped by the maintainer (2026-12-28)
- Controls stay as in the original: steering in the air was proposed and declined (2026-12-27)
- [ ] Checkpoints
- [x] Difficulty: NORMAL (the original) or EASY (`docs/DIFFICULTY.md`)
- A harder setting: dropped by the maintainer (2026-12-28)

## Phase 5: graphics (`docs/GRAPHICS.md`)
- [x] Arcade look: colours of all sections, figures, title, map, intro and ending after the arcade game, measured surface by surface (build 7); moving fire and water; the
      original look stays as an option
- [x] Arthur never flickers (60 ticks)
- [x] The weapon in a frame and the spare lives on the screen, as in the arcade
- ENHANCED on the title was in builds 13 and 14 and removed at the user's wish (build 15)
- [ ] Redrawn figures
- [ ] Seen on a real television

## Phase 6: saving (scope extended by the user, 2026-12-26: save slots and autosave), `docs/SAVING.md`
- [x] **Save slots**: three files, chosen on a file screen; copy and erase, with a question first
- [x] **Autosave**: progress is kept without the player doing anything, when a stage is cleared and at
      every checkpoint inside a stage; after a game over what the original CONTINUE gives
- [x] CONTINUE goes straight to the newest file
- [x] Kept per file: section, round, weapon, lives, score, next bonus life, finished once
- Play time in the files: dropped by the maintainer (2026-12-28). The difficulty is an option for all files
- [x] Options (autosave, frame rate) and high score kept too
- [x] Safe against power-off while saving: two copies with checksum and version; the older one is
      used when the newer one is damaged
- [x] Menu to switch autosave off
- [x] Tests: power cut at every write of a save, damaged files, first start with random RAM (`test/save.py`)
- A sign on the screen when the game saves (the frame of the weapon blinked) was in builds 6 to 13 and removed at the user's wish (build 14)
- [ ] Checked on a real console or flash cartridge

## Phase 7: sound
- [x] Every piece of music and every effect proven equal to the original, frame by frame (`docs/SOUND.md`)
- [x] Sound driver measured: 1.5 % of a frame, at most 5 %. Not shortened, it would gain nothing

## Phase 8: release
- [x] Regression suite (`test/all.sh`), manual, changelog
- [x] BPS patch, checked against Flips (`docs/PATCH.md`)
- [x] Benchmarks (`docs/BENCHMARKS.md`)
- [x] Compatibility report (`docs/COMPATIBILITY.md`), as far as it can be tested here
- [ ] Other emulators, flash cartridges, a real console
- [ ] A whole game played by a person
- [x] Published on GitHub, 2026-12-27: source and patch

## Decisions by the maintainer, 2026-12-26 and 27
1. **Mapper:** MMC3 with 8 KB battery RAM and 8 KB CHR RAM.
2. **Save slots:** 3.
3. **Autosave:** at every stage clear and checkpoint; continuing starts at the beginning of the last
   section reached, with weapon, lives and score.
4. **Steering in the air:** no. The jump stays the original one.
5. **Publishing:** source and patch, never the ROM.
