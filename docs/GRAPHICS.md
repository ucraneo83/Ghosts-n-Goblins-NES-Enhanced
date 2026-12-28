# The arcade look

Phase 5, first part, 2026-12-27. `src/look.s` (colours), `tools/art.py` (tiles), `src/engine.s` (sprites), `src/fixed2.s` and
`src/kernel.s` (where the original meets them). Tests: `test/look.py`, `test/title.py`.

COLORS in the options changes between ARCADE and NES. NES is the original picture: its own colours and tiles.

## The reference
`tools/arcade/` runs a set of the arcade ROMs that the player owns (`roms/arcade/gng.zip`, never part of the project) and shows any
scene with its real colours: a 6809, the memory map, two tile layers, sprites and the palette, written for this purpose. It is only
something to look at. **No graphics of the arcade game are in the ROM or in this project;** every changed tile is made from the NES
tile by a rule.

Build 6 chose the colours by eye, from small pictures. That was not good enough: the intro was forgotten, the castle was bright purple and
the throne hall white. For build 7 Arthur was flown through the first four stages of the arcade game, for build 9 also up through both stages of
the castle; the main colours of about 40 surfaces were read there, and for each the nearest colour of the NES was calculated (distance in CIELAB), also for fine mixes of two
colours of similar brightness.

## Colours
One table of 32 colours for each section: the background and, new, the sprites.

| | NES | Arcade look |
|---|---|---|
| Graveyard | bright grass, olive earth, light stones | olive grass, brown earth; tombstones that stop Arthur in the colour of his armour, fence, crosses and mountains dark |
| Forest | olive trunks, light treetops | brown trunks, dark treetops with light leaves |
| Water | blue | light blue waves on dark blue |
| Ice palace | pale violet | blue towers with dark edges and a light middle, white snow |
| Town | pale orange, light grey | brown brick, grey walls, dark teal window glass, mossy roof |
| Hill, cave | yellow green | tan rock, dark brown wall |
| Teal cave | blue | teal rock in front of a dark green wall |
| Bridge | pink sea | red flames on orange, moving; tan ceiling, brown bridge |
| Castle | bright pink floors | mauve floors, tan rock |
| Throne hall | magenta, white blocks | dark red, grey blocks and pillars |
| Arthur | white, black lines, pink skin | steel, dark grey shading, brown beard, tan skin; also in the intro and the ending |
| Zombies | red clothes, blue hair | blue clothes, red hair |
| Flying knights | pale, red cross | blue armour, light on its upper edges, white shield with a blue cross (violet in the arcade, see below) |
| Small devils (town) | white and blue | violet, light from above, red wings |
| Dragon | blue | dark violet |
| Demon of the intro, Satan in the castle | white cape | dark violet cape, white horns and claws |
| Final devil | pale blue body | cream-coloured body, red cape |
| Title, map | pink logo, olive hills | logo white to red with a blue shadow, in a red frame; brown hills, blue water |

Checked and left as they are, because the arcade has the same: the giants (light grey with red armour), bats, the small winged imps of the ice palace, the
skulls. Crows are blue in the graveyard and red in the town there; on the NES they appear only in the town, and are red. The skin-coloured
giants of the arcade's town do not exist on the NES. Shading was tried on the giants and left out: at this size it looks restless.

**Violet has the fourth palette, blue the first.** Weapons, fire, bats and imps are blue and must stay so while Arthur walks: the first three palettes of the
figures are the same in all sections but the throne hall. In builds 7 to 13 the violet figures shared the first one, and everything blue changed with them.
Small devils, dragon and Satan are now drawn with the fourth palette, which nothing else needs in their sections; the sprite engine chooses it by the
picture of the figure (`violet_of` in `src/engine.s`). In the forest it is needed for the green of the plants, so the flying knights are blue. In the throne hall
the final devil and the princess need violet in the first palette, and the weapon is violet there.

- **Fire and water move.** The game sends its colours every 12 frames anyway; two of them change in a rhythm of four steps. In the ice
  palace the water stands still, because parts of the towers use the same colours.
- **Obstacles are light, background is dark** (graveyard, build 12). On the NES the tombstones that stop Arthur have the grey of the fence and the
  crosses. The arcade game draws them light (`999999`) and everything behind them dark (`666666` and less); builds 7 to 11 had measured the
  small stones of the background and made all of them dark. Both kinds of stone needed a light colour in their palette, so mountains, fence and crosses do without it.
  One palette has to serve the mountains (two greys) and the water (blue) as well: `look_colours` changes between two lines
  where neither of them is on the screen (camera at `$0550`; the last mountain has gone at `$0540`, the water comes at `$0580`).
- **Colours that the NES does not have** are mixed finely out of two, one dot in two or one in four, as long as both are about equally
  bright: tan rock (orange brown and grey), mauve floors (red violet and grey), earth, treetops, teal rock.

## Tiles
The original reads all its tiles from the banks 0, 5 and 6. The banks 12, 13 and 14 hold complete copies with our changes, and the
option decides from which ones the game reads. Changed: the zombie, the final devil's body and the
demon (colour numbers exchanged, so that they can use another palette), the surfaces with mixed colours, and one
new tile, the corner of the weapon's frame.

The devil needs other palette lists as well. They are ours, $22 to $29 (`tools/sprites.py`); `devil_look` in `src/fixed2.s` chooses them.
To make room, the lists of the sprite engine are now woven into each other: it reads only every fourth byte.

## ENHANCED on the title (in both looks)
`tools/ribbon.py` makes it out of `src/title_ribbon.txt`, our own drawing. Only data changes, no code, so the title takes no longer:
- The word lies in the last two lines of the logo's own map (bank 3): the lower line of the frame and an empty one.
- Its 25 tiles take the numbers from `$CC` on. The logo, the small print and the travel map, which use the same set, never show them; every stage loads
  a whole set of its own.
- The lower half lies in the palette of the menu, whose letters use only one of three colours. The two others, grey before, are now the red and
  the blue of the logo. There is no place left for white, so the letters have turned red before the lower half begins.

## Sprites (in both looks, at 60)
- **Arthur does not flicker any more.** The NES shows 8 sprites on a line, and the game reverses their order in every frame, so
  that they take turns. Arthur was in the middle and vanished in every other frame when it got crowded. Now he
  has the first place in both orders; only the others take turns. He is also always in front.
- With 20 ticks (the original) the order is the original one.
- Arcade look: the weapon is in a frame and the spare lives are shown at the left, as in the arcade. Seven sprites, left out when
  there is no room. So that they do not flicker they wait until there has been room in every picture for half a second. In the fights with the
  dragon they are hidden all the time. The weapon is moved to the middle of the frame while it is drawn, its place in the memory stays.
  It no longer blinks when the game saves (build 14, the user's wish).

## Proof
| Test | Result |
|---|---|
| The same play in both looks: state of the game, background map, places of all sprites, in every frame | equal |
| Writes to the picture memory while the picture is drawn | none |
| From the title over the intro into the game, and in all sections: every palette on the screen comes from the tables of the arcade look | yes; build 6 fails here, in the intro |
| Every kind of enemy in the lists of all sections: each recoloured tile is drawn with the palette it was made for | yes; builds 7 and 8 fail here, at Satan |
| The graveyard walked through and back: every stone that stops Arthur is light, everything he walks past is dark; mountains and water always have their colours | yes; build 11 fails here |
| The title of the untouched original beside ours, with and without CONTINUE | equal in every dot, except for the word |
| Ours with and without the data of the word: demo, two players, the file screen, all stages with both endings | same memory and same picture in every frame, except for the word on the title |
| The first palette of the figures, in every frame of all sections but the throne hall | the same; build 13 fails here, in the forest |
| All six weapons: distance from the middle of the frame; the frame in the fights with the dragon and Satan | at most 1 dot, inside of the frame; no flicker; build 13 fails here |
| COLORS changed in the middle of play | the picture follows within half a second |
| One page of sprites against the original engine, with Arthur first | same sprites, same places |

One mistake of the first version is worth remembering. The game makes a random number out of whatever is left in a register
after it has sent its colours. A routine of ours left something else there, and enemies would have appeared differently in the arcade look.
`test/look.py` found it. `look_palette` now gives all registers back as the original does.

## Not done
- The outlines of all figures are those of the NES game. Knights and small devils got new light and shade inside; only 1 to 11 tiles of each enemy set are free, too few for larger or more detailed figures.
- More than 8 sprites on a line still take turns, except Arthur.
- Not seen on a real television or console. The mixed colours depend on the screen: with very large, sharp pixels they can be seen as a pattern.
  On an old television they should blend, says `test/tv.py`. It calculates the composite signal of the NES and turns it back into colours. All mixes
  keep their hue there, the rock gets a little warmer, and the patterns disappear. That calculation also showed the towers of the ice palace in green;
  they are mixed out of two blues since build 10. It is a calculation, not a measurement.
