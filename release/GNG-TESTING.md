# Ghosts'n Goblins - Enhanced: testing guide

Build 14, CRC32 78D2A3A1, 2026-12-27. File: `Ghosts'n Goblins - Enhanced.nes`.

The 1986 NES game at 60 pictures a second instead of 20, with three save files, colours after the arcade game and an easier setting. Levels, enemies, music and Arthur's jump are the original's. How to run it, the buttons and the list of builds are in `GNG-README.txt`.

## What we need most
**A whole game, from start to end.** Our automatic tests go through every stage and to the ending, but with an Arthur who cannot be harmed. Nobody has played it through yet. EASY is fine for that: 5 lives and more time.

To see the real ending you have to finish the game twice, as in the original: after the first time it sends you back to the beginning.

## What to try
1. **First start.** The title says ENHANCED in the frame below the logo (new in build 13). Can you read it well on your screen? Then choose 1 PLAYER, an empty file, and watch the intro. Does Arthur put on steel armour?
2. **Smoothness.** Walk, jump and climb, then press SELECT: the picture changes to the original 20 a second. Press it again for 60. The speed of the game must be the same with both.
3. **Saving.** Go past the middle of a stage; the game saves there by itself, without a sign on the screen. Close the emulator completely, start again and choose CONTINUE. You should be at the beginning of that section with your weapon, lives and score.
4. **Files.** Copy one, erase one, start another one. Is the right one still there afterwards?
5. **Game over.** Lose all lives, then use CONTINUE: same section, 3 lives (EASY: 5), score 0.
6. **EASY and NORMAL.** Is EASY easy enough, or too easy? Lives count from the next new game, everything else at once.
7. **Graveyard, changed in build 12.** With COLORS: ARCADE the tombstones that stop Arthur are as light as his armour, fence and crosses are dark. Can you tell at once what is in your way? Are there other stages where you cannot?
8. **Colours, changed in build 14.** Look at every stage with COLORS: ARCADE. Your weapon must stay blue and white all the way (only in the last room it is violet). Does anything change its colour while you look at it? Does something have a strange colour, or parts of one figure that do not belong together?
9. **Bosses.** Fight them to the end, both at 60 and at 20 if you like. This is the part our tests cover least.
10. **Two players.** It should work as in the original. It is not saved.

## What to write down when something is wrong
- the stage, the place and what you did just before
- whether it was at 60 or 20, with the ARCADE or the NES colours, on NORMAL or EASY
- a picture, or better a short film; a save state from just before it helps most
- the emulator or console
- whether the same thing happens after SELECT (20 pictures a second). If it does, it may be in the original too

## This is as in the original, not a fault
- The CONTINUE line on the title flashes in four colours.
- Arthur cannot change his direction while he is in the air.
- Without the cross at the end of stage 6 you are sent back.
- The giants are light grey with red armour; the arcade has the same.

## Known small differences
- Arthur can land up to 2 pictures earlier than in the original, because the ground is tested more often.
- Enemies decide 20 times a second, as in the original, and are drawn in between. At usual speeds they are shown 1 or 2 dots behind their real place.
- With very many figures at once some of them flicker; the NES can only show eight sprites on a line. Arthur does not.

## Tested so far
| | Result |
|---|---|
| Speed at 60 | none of 55,063 steps took too long; the longest used 89 % of its time |
| Mesen | 1,574 steps equal to our own test core; saves survive a new start |
| NORMAL at 20 pictures a second | plays like the original, compared step by step |
| Music and effects | all 39 are equal to the original |
| Saving | also with the power cut in the middle, damaged files, and a new battery full of random data |

**Not tested:** a real NES, flash cartridges, emulators other than Mesen, PAL consoles, and a whole game played by a person.
