#!/bin/bash
# Everything that proves the enhanced ROM still plays and draws like the original.
# Up to 4 processes (JOBS), 1 while the load is above 10; then two Mesen at once (test/mesen.py).
# RESUME=1 goes on after an interruption. Another ROM than the official one: OUT, W, LBL (build-ult.sh) and GNG_ROM, GNG_LBL (tests).
cd "$(dirname "$0")/.."
sh tools/build.sh | tail -1 && bash tools/build-ult.sh | grep "^file" || exit 1
python3 -c "import sys; sys.path.insert(0,'test'); import nes" || exit 1
. test/jobs.sh
[ -n "$RESUME" ] || rm -f build/log/t_*.txt
job t_memory test/memory.py
job t_difficulty test/difficulty.py
job t_sound_1 test/sound.py --frames 450 --numbers 1,6,8,9,10,12,14,15,16,17,18,19,20,21,22,23
job t_sound_2 test/sound.py --frames 450 --numbers 24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39
job t_sound_3 test/sound.py --frames 3600 --numbers 2,3,4
job t_sound_4 test/sound.py --frames 3600 --numbers 5,7,11,13
for s in play cut damage "files end"; do job t_save_${s%% *} test/save.py $s; done
for s in cross two demo door lance; do
  job t_story_$s test/compare.py --real --story $s
  job t_ref_$s test/sprites.py play $s
done
for s in 0,1,2 3,4,5,6 7,8,9,10 11,12,13; do       # these play at 20 pictures, like the original
  job t_real2_$s test/compare.py --real --frames 900 --sections $s
  job t_real3_$s test/compare.py --real --frames 900 --seed 3 --sections $s
  job t_ref_$s test/sprites.py play $s 900
done
for s in 0,1,2,3 4,5,6,7 8,9,10 11,12,13; do       # and these at 60
  job t_60_2_$s test/smooth.py --sections $s
  job t_60_3_$s test/smooth.py --seed 3 --sections $s
  job t_60_still_$s test/smooth.py --still --sections $s
  job t_60_arthur_$s test/arthur.py --sections $s
done
# the bosses. 12:7 is not compared: the camera may rest up to 7 lines away from the edge of the stage
job t_60_boss test/smooth.py --sections 0:18,6:0,8:32,10:22,12:7,13:0
job t_60_boss3 test/smooth.py --seed 3 --sections 0:18,6:0,8:32,10:22,12:7,13:0
job t_60_boss_still test/smooth.py --still --sections 0:18,6:0,8:32,10:22
job t_60_boss_end test/smooth.py --still --sections 13:0 --frames 240
job t_60_boss_load test/load.py --seeds 2,3 --sections 0:18,6:0,8:32,10:22,12:7,13:0
job t_60_ladder test/arthur.py --ladder 7,11,12
job t_60_ride test/arthur.py --ride 5,9
job t_60_times test/arthur.py --times
for s in 0,1,2,3 4,5,6,7 8,9,10 11,12,13; do job t_60_load_$s test/load.py --sections $s; done
for s in cross two demo door lance; do job t_60_story_$s test/smooth.py --story $s; done
for s in cross lance door; do job t_look_story_$s test/smooth.py --arcade --story $s; done
job t_60_taps test/smooth.py --taps
job t_60_pause test/smooth.py --pause --sections 0,3,8:32
job t_duel test/sprites.py duel 3000
# the arcade look: the same game, and it fits into a frame as well
for s in intro 0,1,2,3 4,5,6,7 8,9,10,8:32 11,12,13; do job t_look_$s test/look.py --sections $s; done
for s in 0,1,2,3 4,5,6 7,8,9,10 11,12,13; do job t_look_figures_$s test/look.py --figures $s; done
job t_look_stones test/look.py --stones
job t_look_weapon test/look.py --weapon
for s in "0 1 1:1 2 3" "0:6 0:16 4 5 5:9 6:0 7 7:11 8 8:1" 8:32 10:22 "11 11:17 11:27 12:7" "12 12:29 13"; do      # every weapon against every enemy
  job t_weapons_$(echo ${s%% *} | tr : _) test/weapons.py $s
done
job t_stack test/stack.py                          # hit again and again while ducking
job t_title test/title.py                          # the title is the original's
job t_look_load test/load.py --arcade --frames 900 --sections 0,1,3,7,9,12
job t_look_load2 test/load.py --arcade --frames 900 --seeds 2,3 --sections 0:18,6:0,8:32,10:22,12:7,13:0
job t_nmi test/sprites.py nmi 150
job t_board1 test/board.py nmi reset
job t_board2 test/board.py cold rubbish
job t_board3 test/board.py stacks
wait
if [ -x "${MESENH:-$HOME/ff1-work/harness/mesenh}" ]; then job t_mesen test/mesen.py --frames 2600; wait; job t_mesen_save test/mesen_save.py
else echo "Mesen runner not found: that part was left out"; fi
finish "t_*.txt"
