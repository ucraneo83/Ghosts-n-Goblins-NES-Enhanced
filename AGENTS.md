# Working on this project

Goal, order of work and open decisions: `ROADMAP.md`. Engine and measurements: `docs/PHASE1-REPORT.md`.

## Rules
- Native NES only: no emulator change, no overclocking, no PC remake.
- Classic mode keeps the original behaviour; every enhancement is an option beside it.
- Keep the original game speed at every update rate.
- Small steps; every step leaves a ROM that builds and runs.
- Say that something works only after it was built and tested. Write down what was not tested.
- Never publish the ROM, `build/`, or anything else holding game data. Distribution is a BPS patch.
- No code from projects without a licence (see Credits in `README.md`). Facts such as addresses may be
  used with credit, after checking them in our own disassembly.
- On the maintainer's machine, long runs need a ticket and uploads need a review first: the rules of the workspace
  say how.

## Commands (WSL, in this folder)
In a ticket request count every emulator: `test/mesen.py` starts 2 at once. Read the limits in the grant message
(the ledger line leaves them out) and look at `/proc/loadavg` before starting several processes.

    python3 -I tools/identify.py roms/original/gng-usa.nes
    sh tools/build.sh                         # must print IDENTICAL
    sh tools/build-ult.sh                     # the enhanced ROM, build/Ghosts'n Goblins - Enhanced.nes
    bash test/all.sh                          # everything, ~10 minutes with 4 processes (`JOBS=2` for two), then 2 Mesen at once; needs a ticket
    python3 test/compare.py --sections 3      # one part of it; see --help and --story
    python3 test/profile.py --sections 0,9 --frames 1500      # needs a ticket

`--sections` splits a profile into independent parts, but each run writes `build/profile.json` and
`build/gng.cdl`: do not start two at once in the same folder.

## Traps
- Objects 0 and 3 are swapped while sprites are built. Read or write Arthur's data from outside only while
  the CPU waits at `$C39C-$C3A1`.
- Enhanced ROM: switch banks only with `jsr set_bank` (A = bank). Original: writes to `$C000 + bank`.
- At 60 every object belongs to one of three parts and runs every third frame (`docs/60-TICKS.md`). Whatever one object tells
  another, or Arthur, counts until its part runs again. In the pause no part runs, but sprites are still drawn.
- Memory: name new bytes in `tools/symbols.txt` with `[ours]` and run `test/memory.py`. Recordings are not enough: `$06FE` was never
  touched in 19 of them and belongs to the dragon. Indexed instructions reach bytes that no search finds (`$45`).
- The arcade look must not change the game: `test/look.py`. Even a register left different after a palette routine did (`docs/GRAPHICS.md`).
- Macros with `.local` end the reach of `@labels` in ca65: use normal labels around them.
- A core function without a declaration in `test/nes.py` gets half a pointer; the harness now refuses it.
- Bosses: tests take `--sections 8:32` = section 8, entry 32 of its spawn list; `BOSSES` in `test/arthur.py`.
- Try a build under another name first: `OUT=.. W=.. LBL=..` for `tools/build-ult.sh`, `GNG_ROM=.. GNG_LBL=..` for the tests.
- `finish` in `test/jobs.sh` cannot wait inside of a pipe.
- The battery RAM is on only inside of `src/save.s` and `src/files.s`; `$7846-$7929` must stay `$78` (`docs/MMC3.md`).
- The title is not the original's any more: it has ENHANCED in the frame. Tests that compare the whole picture use `with_ribbon()` (`test/nes.py`), the original with only that data; `test/title.py` uses the untouched one.
- Tests press A on the file screen by themselves (`Nes.files` in `test/nes.py`); `test/save.py` switches that off.
- `/mnt/d` can be very slow while another session copies files: build with `OUT`, `W`, `LBL` on the WSL disk.
- Shell variables inside `wsl.exe bash -c '...'` are expanded too early: put anything with `$` in a file.
- `task_end` (`$C2FA`) does not return, even when called with JSR.
- Free RAM: see the warnings in Fair Knight's ROM map (`$07D8-$07FC` is a scroll buffer) before using any.

## Our source
`src/patches.txt` says which places of the original are replaced; the files beside it are assembled there.
`tools/disasm.py --patch` refuses a wrong ROM, a cut instruction, a file that does not fit and a bank switch
that was forgotten.

## Names
Add names and comments to `tools/symbols.txt`, never to the generated files. Mark the origin: `[own]` when
read in our disassembly, `[FK]` when taken from Fair Knight's map and not yet checked.
