; Where the original meets the save system (save.s, files.s). Always mapped.

; X = SV_..: do it, in the bank of the save system. The answer is in X.
save_call:
        lda bank
        pha
        lda #SAVE_BANK
        jsr set_bank
        jsr save_go
        pla
        jmp set_bank

save_stage:                     ; 7:$D48A: a stage is finished
        lda $C2
        sta $AC,x
        lda #SV_STAGE
        jsr save_keep
        lda #$FF
        rts

save_point:                     ; 7:$D343: a new section in the same stage
        inc $AC,x
        inc $C2
        lda #SV_AUTO
        jsr save_keep
        ldy $C2
        rts

save_end:                       ; 7:$C90C, $C94D, $C966: game over
        lda #SV_OVER
        jsr save_keep
        jmp LCB96

game_begin:                     ; 7:$C8EC: the last of the values that every game begins with
        lda #5
        sta $0711
        sta $0712
        lda #SV_SCORE           ; the score of a loaded file, or the lives for the difficulty
        jmp save_keep

; Difficulty (see also a_inc647 in fixed2.s, easy_lives and save_auto in save.s). One second of the clock has gone after
; 60 frames, on EASY after 120. Carry clear: not yet
clock_tick:                     ; 7:$D38D
        jsr is_easy
        beq @sixty
        lda #60
@sixty: clc
        adc #60
        sta $2F                 ; (work space)
        lda frame_count
        sec
        sbc $2F
        rts

title_continue:                 ; 7:$C553
        lda can_continue
        bmi @played             ; $FF: played since power-on: as in the original
        ldx #SV_NEWEST
        jsr save_call
        jmp LC610
@played:
        lda #$FF
        sta $A6
        jmp $C557
