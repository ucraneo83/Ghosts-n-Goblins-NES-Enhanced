# Changelog

The ROM is always called `Ghosts'n Goblins - Enhanced.nes`.

## Build 15, 2026-12-30, CRC32 DA4EA844
- Title: the word ENHANCED is gone, the title is the original's own again (the user's wish).
- Corrected, a slip of the original: when Arthur was hit in armour while ducking, two bytes stayed on the stack of his task (`JSR` instead of `JMP` at
  `$DD26`). After about a dozen such hits in one life, each with new armour, the game stopped. The original stops at the 12th, build 14 at the 11th;
  now nothing is lost. One byte of the program is different, everything else is that of build 14. New test: `test/stack.py`.
- New test `test/weapons.py`: every weapon against every kind of enemy that can be brought to it, bosses included. Each hit does the same as in the original.

## Build 14, 2026-12-27, CRC32 78D2A3A1
Only the arcade look, after play notes; the game itself is that of build 13.
- Corrected: weapon, fire and bats turned violet when Arthur walked from the graveyard into the forest, in the town, and whenever the dragon or Satan
  appeared. They shared a palette with the violet figures. Small devils, dragon and Satan have the fourth palette now, and the first one stays the same
  in the whole game except for the throne hall. The flying knights of the forest are blue instead of violet: their place in the fourth palette
  is taken by the green plants.
- Corrected: the lance lay 4 dots right of the middle of its frame and stuck out, the cross 5 dots too low; two others were slightly off.
- Corrected: in the fights with the dragon and Satan the frame flickered, because only every second picture had room for it. Now it is hidden there.
- The frame no longer blinks when the game saves (the user's wish).
- The head beside the spare lives has its helmet; before only a bit of brown was to be seen, and nothing at all on brown earth.

## Build 13, 2026-12-27, CRC32 9FE980A2
Only the title; the program is that of build 12, no instruction has changed.
- Title: ENHANCED stands in the lower line of the frame around the logo, white to red with a blue shadow like the logo itself (asked for by the
  user, who chose this version out of three). It is there with both sets of colours.
- `test/title.py`: the title of the original and ours differ in nothing else, and no other picture of the game does.

## Build 12, 2026-12-27, CRC32 897F7479
Only the arcade look; the program is that of build 11 except for the choice of one palette.
- Graveyard: the tombstones that stop Arthur have the colour of his armour now, and fence and crosses behind them are dark (asked for by the user
  after playing: obstacle and background had the same grey). The arcade game does the same: light stones in front, dark ones behind.
- For the light colour the small castle on the mountain gave up its blue; it is grey with light windows.

## Build 11, 2026-12-27, CRC32 59E9F21F
- New option DIFFICULTY: NORMAL, exactly the original, or EASY: 5 lives, twice as long without harm after a hit, the clock at half speed,
  armour back at every checkpoint. NORMAL is preset. Files and options of older builds stay valid.
- The options are left with B; the line BACK is gone.
- A BPS patch with its own tool, benchmarks and a compatibility report (`docs/PATCH.md`, `docs/BENCHMARKS.md`, `docs/COMPATIBILITY.md`).

## Build 10, 2026-12-27, CRC32 64BB0099
Only the arcade look; the program is that of build 9.
- Ice palace and water are blue as in the arcade, in mixed blues. Before they were turquoise, and on an old television green.
- `test/tv.py`: what an old television makes of the picture.

## Build 9, 2026-12-27, CRC32 969B380B
Only the arcade look; the game itself is that of build 6.
- Corrected (builds 7 and 8): Satan in the castle was grey with pale horns. He uses the tiles of the demon of the intro, which had been recoloured
  for the intro only. Now he is red with a dark violet cape, as in the arcade.
- The dragon is violet in the castle, too.
- Title: the letters go from white to red with a blue shadow, as in the arcade.

## Build 8, 2026-12-27, CRC32 6306FFDE
Only the arcade look; the game itself is that of build 6.
- Flying knights: violet armour with light on its edges, white shield with a violet cross. Small devils in the town: violet with red wings.
  Before, the knights were pale blue and the small devils white and blue.
- The violet of the dragon, the demon, the final devil and the princess's hair is the dark one of the arcade.
- Bats in the teal cave and over the fire are blue again; violet comes only with the dragon.
- The wall with the gate behind the dragon is tan instead of bright cream, ladders in the caves look like wood.
- Corrected (build 7): the fire turned salmon pink in two of its four steps.

## Build 7, 2026-12-27, CRC32 CA237394
Only the arcade look; the game itself is that of build 6.
- Intro: Arthur's armour is steel, on the grass and when he puts it on (reported by the user). The demon has a purple cape.
- All backgrounds measured against the arcade game instead of chosen by eye: graveyard (olive grass, darker stones and mountains, brown earth),
  forest (dark treetops with light leaves, brown trunks), water, ice palace (white snow, light middle of the towers), town
  (bricks, window glass, mossy roof), cave, teal cave, bridge and fire, castle (mauve floors, tan rock), throne hall (grey blocks and pillars).
- The final devil's body is cream-coloured with a red cape. Skin is tan instead of pink everywhere.
- Ending: the princess keeps her purple hair (blue in the original).
- Corrected: the towers of the ice palace shimmered together with the water.

## Build 6, 2026-12-27, CRC32 6EB07EC9
- Three save files. "1 PLAYER" opens the file screen, with copy, erase and options.
- The game saves by itself at every checkpoint, after every stage and at a game over.
- CONTINUE on the title goes on with the newest file, also after the power was off.
- Options: autosave on or off, frame rate 60 or 20 (the original), colours ARCADE or NES. They and the high score are kept.
- Arcade look: new colours for every stage, the figures, the title and the map, chosen after the arcade game. Fire and water
  move. Zombies have blue clothes and red hair, Arthur has steel armour, the dragon is purple.
- Arthur does not flicker any more when many figures are on a line, and is always in front.
- The weapon is shown in a frame and the spare lives at the left, as in the arcade. The frame blinks when the game saves.

## Build 5, 2026-12-27, CRC32 55304CE3
- Arthur, the camera and the picture run 60 times a second, at the original speed.
- Enemies decide as often as in the original and are drawn smoothly in between.
- A short tap of a button always counts.
- SELECT during play changes between 60 and the original 20 (until there is an options menu).

## Build 4, 2026-12-27, CRC32 85485BA2 (played and approved by the user)
- Arthur and the camera run 30 times a second instead of 20, at the original speed. The buttons react faster.
- He and moving platforms move evenly together.
- The demo runs as in the original.

## Build 3, 2026-12-26, CRC32 21C4EF72 (not sent)
- 30 pictures a second: everything on the screen moves in finer steps, at the original speed.
- Short taps of the buttons are missed less often.
- SELECT during play changes between 30 and the original 20 (until there is an options menu).

## Build 2, 2026-12-26, CRC32 DC7C1D64 (not sent)
- New sprite engine, 3.5 times as fast, same picture. Half-built sprites are never shown any more.

## Build 1, 2026-12-26, CRC32 4984EC68
- New board: MMC3 with battery RAM (not used yet). The game plays exactly as before.
- The game now always starts after power-on; the original sometimes stays black.

## Phase 1, 2026-12-26
- ROM identified, disassembly tool, rebuild identical to the original ROM.
- Profiling core and first measurements of the original engine.
- Research report.
- Scope: save slots and autosave added (phase 6).
