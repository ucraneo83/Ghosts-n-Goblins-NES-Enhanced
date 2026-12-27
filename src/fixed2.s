; Always mapped, where Arthur's code was ($DA71-$E078): it has moved to his own bank.

; The task starts here. He waits with the bank of the stage mapped, as the other tasks expect,
; and gets his own back afterwards.
arthur_entry:
        lda #0
        sta a_frac
        sta pend_x
        sta pend_y
        lda #1
        sta a_wrap
        lda #ARTHUR_BANK
        jsr set_bank
        jmp arthur_start
        .assert arthur_entry = $DA71, error, "the task table points here"

; The end of his tick. At 60, what a platform has told him counts until it runs again (parts.s).
a_tick_end:
        lda phase
        cmp #3
        bne a_yield
        jsr LF33A
        lda $061D,x
        and #$F7
        sta $061D,x
a_yield:
        lda a_frac
        clc
        adc thirds
        cmp #3
        bcc @part
        sbc #3
@part:  sta a_frac
        lda #0
        rol a
        sta a_wrap
        lda stage_bank
        jsr set_bank
        jsr task_yield
a_yield_back:                   ; (the tests need these two names)
        lda #ARTHUR_BANK
        jmp set_bank

a_sleep:
        lda stage_bank
        jsr set_bank
        jsr task_sleep
a_sleep_back:
        lda #ARTHUR_BANK
        jmp set_bank

a_end:  lda stage_bank
        jsr set_bank
        jmp task_end

; His counters: only when a whole step is done
a_inc607:
        lda a_wrap
        beq a_ret
        inc $0607,x
a_ret:  rts
a_dec607:                       ; Z as after DEC; not zero while the step goes on
        lda a_wrap
        beq @on
        dec $0607,x
        rts
@on:    lda #1
        rts
a_inc647:                       ; how long nothing can harm him after a hit; on EASY it counts in every other step only
        lda a_wrap
        beq a_ret
        jsr is_easy
        beq @count
        lda $83                 ; (the decisions of the game)
        lsr a
        bcs a_ret
@count: inc $0647,x
        rts
is_easy:                        ; not zero: difficulty EASY; never in the demo ($94), which runs as recorded
        lda $94
        eor #$FF
        and save_flags
        and #EASY
        rts
a_inc_pose:
        lda a_wrap
        beq a_ret
        inc obj_type,x
        rts
a_start607:                     ; a jump or a hop begins with a new step
        sta $0607,x
        lda #0
        sta a_frac
        rts

; ---------------------------------------------------------------- the ticks

; The next task. At 60 the main task (2), the pause (4) and the loader (14) run in part 0 only.
next_task:
        ldx cur_task
@look:  cpx #16
        bcs @done
        inx
        inx
        lda task_state,x
        cmp #$80
        bne @look
        lda phase
        cmp #3
        beq @run
        cpx #6
        bcc @part0
        cpx #14
        bne @run
@part0: lda main_due
        beq @look
@run:   jmp LC3A9
@done:  jmp sched_done

; After the last task. As in the original: if the game has just changed tick_frames, it counts
; for this tick already.
tick_done:
        lda #0
        sta cur_task
        lda phase
        cmp #3
        bne @ret
        lda tick_frames
        sta tick_len
@ret:   rts

; ---------------------------------------------------------------- platforms

objects_run:
        lda phase
        cmp #3
        bne @parts
        jmp $9CC8               ; bank 4: all objects
@parts: jmp parts_run

arthur_give_back:
        lda pend_x
        ora pend_y
        beq give_ret
        lda pend_x
        jsr arthur_add_x
        lda pend_y
        jsr arthur_add_y
        ldx #0
        stx pend_x
        stx pend_y
        jmp place_draw
give_ret:
        rts

arthur_add_x:                   ; A = -15 .. 15
        ldy #0
        cmp #0
        bpl @hi
        dey
@hi:    clc
        adc obj_x
        sta obj_x
        tya
        adc $0583
        sta $0583
        rts

arthur_add_y:                   ; the same, 240 lines to a page
        cmp #0
        bmi @up
        clc
        adc obj_y
        cmp #240
        bcc @set
        adc #15                 ; (carry is set)
        inc $056D
@set:   sta obj_y
        rts
@up:    clc
        adc obj_y
        bcs @set
        sbc #15                 ; (carry is clear)
        dec $056D
        jmp @set

; A = difference of two lines 0-239, at most 10 apart (the camera makes up to 5 in a tick, and there
; can be two ticks between two beats): put right if they lie on two sides of the edge, where it is
; 16 too much; 0 if they are further apart.
.export over_edge
over_edge:
        cmp #0
        bmi @up
        cmp #11
        bcc @ret
        sbc #16                 ; (carry is set)
        bmi @none
        cmp #11
        bcc @ret
@none:  lda #0
@ret:   rts
@up:    cmp #<-10
        bcs @ret
        adc #16                 ; (carry is clear)
        bpl @none
        cmp #<-10
        bcs @ret
        bcc @none

; How far behind to draw, for a step of -15 .. 15 in the last beat; index: set + step + 15.
; Rounded the same way in both directions. (FAR: defs.inc.)
.export lag_table
lag_table:
.repeat 31, i
        .if i >= 15
        .byte ((i-15)*2+3)/6
        .else
        .byte <(-(((15-i)*2+3)/6))
        .endif
.endrepeat
        .byte 0
.repeat 31, i
        .if i >= 15
        .byte ((i-15)*4+3)/6
        .else
        .byte <(-(((15-i)*4+3)/6))
        .endif
.endrepeat
        .byte 0
        .res 32, 0

.include "move.s"
.include "vector1.inc"

; ---------------------------------------------------------------- the arcade look

; A = SV_..: like save_call, but X and Y come back as they were. All places where the original goes on afterwards need
; this: it uses leftover registers, once even to make a random number.
save_keep:
        sta $2F                 ; (work space)
        txa
        pha
        tya
        pha
        ldx $2F
        jsr save_call
        pla
        tay
        pla
        tax
        rts

title_palette:                  ; 7:$C7F5
        lda #SV_TITLE
        bne look_call
map_palette:                    ; 7:$D035
        lda #SV_MAP
        bne look_call
ready_palette:                  ; 7:$CB93
        lda #SV_READY
        bne look_call
intro_palette:                  ; 7:$CEEF, $D14A: the figures before a stage begins
        lda save_flags
        and #$20
        bne @nes
        lda #SV_INTRO
        bne look_call
@nes:   jmp ppu_queue_add
look_palette:                   ; 7:$D87F: $26 $27 = the 16 colours of this section
        lda save_flags
        and #$20
        bne look_nes
        lda #SV_COLOURS
look_call:
        jsr save_keep
        txa                     ; A = X, as ppu_queue_add leaves it: the game makes its random number ($CA) out of A
        rts
look_nes:
        jmp LEEBA

; The palette list of the zombie, and of the ground he comes out of
zombie_look:                    ; 7:$F838, $F8BF
        lda save_flags
        and #$20
        beq @arcade
        lda #$0B                ; as the original
        bne set_look
@arcade:
        lda #$21                ; all of him in blue, white, red
        bne set_look
hatch_look:                     ; 7:$F8B3
        lda save_flags
        and #$20
        beq @arcade
        lda #$1F
        bne set_look
@arcade:
        lda #$02
set_look:
        sta obj_attr,x
        rts

; The flying knights of the forest: violet armour, white shield
knight_look:                    ; 4:$A5AD. They have list 1 in the original, as the demon
; The demon of the intro and Satan in the castle, the same tiles: with the violet cape of the arcade he needs the colours red, white, violet
demon_look:                     ; 7:$EDA2, 4:$AE89
        lda save_flags
        and #$20
        beq @arcade
        lda #$01
        bne set_look
@arcade:
        lda #$21
        bne set_look

; The final devil: his body in the colours of skin instead of those of Arthur's armour. His lists $10 to $17 have copies
; for that, $22 to $29 (tools/sprites.py). A = the list; it stays in A.
devil_first:                    ; 4:$BCF7
        lda #$14
devil_look:                     ; 4:$BE66
        sta obj_attr,x
        pha
        lda save_flags
        and #$20
        bne @nes
        clc
        lda obj_attr,x
        adc #$12
        sta obj_attr,x
@nes:   pla
        rts

.include "parts.s"
