; Arthur's own bank: his code from the original ($DA71-$E316, except three routines that others
; call as well), at the same place in the bank, and what it needs to run in ticks of any length.
;
; The original moves him one step in every tick of 3 frames. Here a step has three thirds, and a
; tick has `thirds` of them: 3 (20 ticks a second, exactly the original) or 2 (30 ticks).
; a_frac = thirds of the present step that are done; a_wrap = 1 if a step was finished in the
; last tick: only then his counters (walk, climb, jump, invincibility, throw) go on.

.segment "NEW9"
.include "moved.s"

; Move by speed A (12 or 6 for a whole step) in the direction of $05F1.
a_move: lsr a
        lsr a                   ; 3 or 1
        ora a_set
        tay
        lda a_speed-4,y
        jmp LF03E
a_speed: .byte 0, 2, 0, 4,  0, 4, 0, 8,  0, 6, 0, 12

; How far up in this tick: a_step. $0607 = steps left, 6 .. 1
a_rise: lda #6
        sec
        sbc $0607,x
        jsr a_index
        lda a_rise_sum,y
        sta a_step
        rts

; How far down in this tick: A. $0607 = steps done, 0 .. 7
a_fall: lda $0607,x
        jsr a_index
        lda a_fall_sum,y
        rts

; Falling at full speed
a_fall7:
        lda #6
        jsr a_index
        lda a_fall_sum,y
        jmp LDF3E

; Walked over an edge: always 6 for a whole step
a_fall6:
        lda thirds
        asl a
        jmp LDF3E

; Y = place in the tables: 3 x A + a_frac, in the part for `thirds`
a_index:
        sta a_step
        asl a
        adc a_step              ; (carry is clear)
        adc a_frac
        adc a_tab
        tay
        rts

.include "arthur.inc"
