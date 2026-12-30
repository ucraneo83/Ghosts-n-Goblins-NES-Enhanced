# Compatibility

Build 14, 2026-12-30. **Tested is only what is called tested here.**

## What the ROM needs
| | |
|---|---|
| Board | MMC3 (mapper 4), 256 KB PRG ROM, 8 KB CHR RAM, 8 KB battery RAM |
| Header | NES 2.0: mapper 4, vertical mirroring, battery, 8 KB of PRG-NVRAM, 8 KB of CHR RAM |
| Used of the board | bank switches, protection of the battery RAM (`$A001`); not its interrupt |
| Console | NTSC. On PAL everything would run slower, as with the original; nobody has tried it |

CHR RAM on an MMC3 board is unusual (TGROM and TNROM have it). Flash cartridges and emulators that go by the header know it.

## Tested
| | Result |
|---|---|
| Mesen 2 (headless) | 1,574 ticks of play equal to our own core in every state and cycle; saves survive a new start |
| QuickNES, libretro core ebe10a0 (RetroArch on telephones and handhelds) | stage 1 played from power-on to stage 2 with the same buttons as in our own core, `$FF` in all memory at power-on: 10,336 of 10,336 frames equal, picture and saving right (`test/quicknes.py`) |
| Our own core (`test/core.cpp`) | everything in `test/all.sh` |
| An emulator that never switches the battery RAM off | works (simulated in our core, `test/save.py`) |
| Battery RAM full of rubbish, damaged, power cut while saving | works (simulated) |
| Files and options of build 10 in build 11 | read completely |
| An NTSC television | calculated only (`test/tv.py`) |

## Not tested
- A real NES, front loader or top loader, and clones
- Flash cartridges (EverDrive N8, PowerPak and others)
- Other emulators: FCEUX, Nestopia, puNES
- PAL and Dendy
- A whole game played by a person from start to end. The tests run through all sections and to the ending with scripted steps and an Arthur who cannot be harmed.

Whoever tries one of these: please note the build (CRC32), the device and what happened.
