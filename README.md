# Ghosts 'n Goblins NES Enhanced

A native NES enhancement of Ghosts'n Goblins (USA), in development. Aim: 60 updates per second on a stock
NTSC console at the original game speed, less flicker, graphics closer to the arcade,
save slots with autosave, and a Classic mode.

**State: build 15. Arthur, the camera and the picture run at 60 instead of 20 a second, at the original speed;
half-built sprites are gone; three save files with autosave; colours after the arcade game (the original ones are an option); an easier setting.** See `ROADMAP.md`, `CHANGELOG.md` and `docs/`.

**Tested** in Mesen and in the project's own NES core; stage 1 also in QuickNES, the core RetroArch has on telephones and
handhelds. **Not tested yet:** a real console or flash cartridge, other emulators, and a whole game played by a person from start to end (`docs/COMPATIBILITY.md`).

## AI disclosure

What this project adds was written with Claude, an AI model from Anthropic, under the maintainer's supervision.

## Playing
Apply `patches/Ghosts'n Goblins - Enhanced.bps` to your own ROM (`docs/PATCH.md`), then read `docs/MANUAL.md`.

All builds with checksum and date: `release/GNG-README.txt`, at the end.

## Building
Needs your own ROM as `roms/original/gng-usa.nes` (CRC32 `87ED54AA` with header, `B4E4879E` without),
Python 3 and cc65. `sh tools/build.sh` disassembles it, assembles it again and compares the two. `sh tools/build-ult.sh` makes `build/Ghosts'n Goblins - Enhanced.nes`.

This repository contains no ROM, and none may be added; nothing in `build/` may be published either. What the patch holds is
described in `docs/PATCH.md`.

## Who made this
The code of this project (tools, tests, documents) was built with Claude, from Anthropic, under the
maintainer's supervision. What this project adds is licensed under PolyForm Noncommercial 1.0.0; see [LICENSE](LICENSE). This makes no
claim over the original game, which belongs to Capcom.

## Credits
- Fair Knight by andrewjose (github.com/andrewjose/fair-knight): its published ROM map was used as a cross
  reference for addresses, marked `[FK]` in `tools/symbols.txt`. None of its code is used.
- Reset Fix by TakuikaNinja (romhacking.net 8028) made the start-up fault known; our fix is our own.
- cc65 (ca65, ld65) is used to assemble, Mesen to check.
- The memory map of the arcade board (`tools/arcade`) is known from the documentation and driver of MAME (mamedev.org). None of its code is
  used. The colours were also compared with the screenshots of StrategyWiki.
