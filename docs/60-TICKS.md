# 60 ticks a second

Phase 3, 2026-12-27 (build 5). It replaces the 30 ticks of builds 3 and 4.
`src/smooth.s` (what a tick does), `src/parts.s` and `src/share.s` (enemies), `src/arthur.s`, `src/fixed2.s`
(Arthur, platforms), `src/engine.s` (sprites), `src/move.s` (two fast routines), `src/nmi_*.s`.

## What runs how often

| | Original | Now |
|---|---|---|
| Arthur: buttons, walking, jumping, climbing, throwing, being hit | 20 | **60** |
| Camera and scrolling | 20 | **60** |
| Picture: all sprites and the background | 20 | **60** |
| Enemies, weapons in flight, platforms, timers, random numbers | 20 | 20, spread over 3 frames, drawn in between |

Nothing got faster or slower. SELECT during play changes to 20 ticks, where the game is exactly the original;
this is only for comparing until there is an options menu. Menus, maps, loading and the demo run as in the original.

Enemies still decide 20 times a second on purpose: their speeds, timers, random numbers and patterns are made for it, and
they stay what they were.

## A tick
A tick is one frame. The original does all its work in one go every third frame, which mostly took more than one frame and at worst more than two.
Now each frame does a third of it:

| Every frame | Every third frame |
|---|---|
| camera, Arthur (a third of a step) | main task: spawning, timers, stage changes (frame 0) |
| one page of sprites, sound, scrolling | loader (frame 0) |
| one part of the objects | each object once |

**If the work does not fit,** the next tick sees that 2 or 3 frames went by and makes up for them: Arthur does 2 or 3
thirds, 2 or 3 parts of the objects run. A picture is left out; the game does not slow down.

## Arthur in thirds (`src/arthur.s`)
One step of the original has three thirds; a tick has `thirds` of them: 1 at 60, 2 or 3 after pictures
left out, 3 at 20. His speeds and the seven numbers of his jump are cut into thirds, whose sum is the original step again.
His counters (walk, climb, jump, invincibility, throw) go on only when a step is complete. At 20 this is the
original, number for number, and is tested as such.

His code moved from `$DA71-$E316` into a bank of its own, at the same place in the bank. That frees 1.5 KB in the bank
that is always mapped. Three routines that others call as well stayed. While he waits, the bank of the stage is
mapped, as the other tasks expect.

## Objects in three parts
- An object gets its part when it is new and keeps it, so it runs exactly every 3 frames.
- **Order.** Some objects read others: an item its carrier, each piece of the dragon the piece before it. New objects are
  spread evenly, but never so that a higher slot gets an earlier part than a lower one that came with it. So all of them read
  the same values as in the original. What an object creates gets the part of its creator.
- **Time.** All parts of one beat see the same frame counter, that of part 0.
- **Drawing.** An object decided 0, 1 or 2 frames ago. It is drawn 2/3, 1/3 or nothing of its last step behind and moved
  with the camera since then. A step of more than 15 pixels, a new object or one that changes its kind is not drawn in between.
- **Pause.** The age counts from the part that ran last; in the pause none runs, and nothing trembles.

## Platforms
A platform tells Arthur in its part that he stands on it, and moves him. That counts until the same part runs again
(`ride_part`). He gets the push in thirds, as the platform is drawn. If he already stood on one when the 60 ticks began, nobody
knows whose it is: every part is asked once.

## Sprites
Two pages are shown in turn, page 2 in the order of the objects, page 3 backwards; that is the original's way
of sharing out flicker. Now each frame builds only the page that is shown next. For that the engine exists twice, the second one with all
streams reversed (bank 10). The background position goes to the screen in the same moment as the page.

## Faster routines
Cycles for the same result, compared directly with the original routine:

| | Original | Now | Compared |
|---|---|---|---|
| speed x direction (`$EFDA`), table instead of a multiplication | 869 | 165 | all 1,104 cases |
| object to screen (`$F0A3` + `$F181`) | 346 | 139 | 3,000 random cases |
| one page of sprites, average of random sets | - | about 8,000 and 8,600 | 3,000 sets, same sprites in the same order |

## Memory
`test/memory.py` follows all code of the original that can be reached, bosses included, and collects every address it can touch.
None of our bytes is among them. This is needed: "never touched while we recorded" was wrong once. `$06FE-$0706`
looked free in 19 recordings, but the dragon keeps its nine pieces there.

## Proof
`test/all.sh`, build 5 (CRC32 `55304CE3`), 2026-12-27.

| Test | Result |
|---|---|
| Does a tick fit into a frame? 14 sections and 6 boss starts, random input | 0 of 38,890 ticks too long; average 45 % of a frame, longest 96 % (dragon) |
| Pictures at 60: places worked out by the test, drawn by the original engine | 14 sections and 6 boss starts, two random plays each, 36,000 frames: all right |
| Arthur stands still: all other memory and video memory every 3 frames | 14 sections and 5 boss starts: as the original |
| Arthur with random buttons, every 6 frames | same movement in 92-96 %, way within 0.5 % |
| Ladders, lift, moving platform | same places, at most 1 pixel apart; platforms move evenly |
| Jump: height / duration | 32 = 32 pixels / 39 -> 37 frames |
| Invincible after a hit, throw, steps of the walk | 87 = 87 frames, 9 = 9 frames, 82 = 82 |
| Tap of B: 1 frame, 2 frames | counts in all cases (original 1/3 and 2/3) |
| Pause: START for 1, 2, 3 frames | 27 cases: stops, picture perfectly still, goes on |
| From power-on through both rounds and the ending at 60, and four other stories | 63430 frames, 16072 ticks in play: none late, no unfinished sprite page |
| At 20 ticks (SELECT): state, video memory and sprites after every tick | 28 runs in 14 sections and 5 stories: as the original |
| Mesen against our core, this ROM | 1,442 ticks: state equal, cycles equal |

"Boss starts" put Arthur and the camera in front of the place where a boss or its like appears
(`BOSSES` in `test/arthur.py`): the dragon twice, and four others.

**Build 6** (new way of drawing the score, faster bank switch): the average frame at the dragon went from 20,546 to 18,543 cycles, the longest one
from 97 % to 88 % of a frame, although the arcade look draws six sprites more. In one random play the version before these two savings had left out 2 of 900
pictures there; now none is left out.

## Differences from the original, and limits
- Arthur can land up to 2 frames earlier, because the ground is tested more often. After a landing or at a wall he can
  be a few pixels off the place where the original would have him.
- Enemies decide 20 times a second. That they are drawn in between makes them up to 2/3 of a step later on the screen
  than their real place: at usual speeds 1 or 2 pixels.
- In the vertical sections the camera can come up to 7 lines closer to the edge of the stage: it stops where its next step
  would cross the edge, and its steps are finer now.
- More than 64 sprites at once: each page keeps the first 64 in its own order, as far as one page goes.
- A sound effect can be heard one frame earlier than in the original.
- Not tested: a console or flash cartridge, other emulators than Mesen, fights with bosses to the end, two players beyond one story.

The division (player, camera and picture fast, enemies at 20 and drawn in between) is also described in the README of
CornN64's 60 fps patch, which we had read. Nothing of that patch was used or opened.
