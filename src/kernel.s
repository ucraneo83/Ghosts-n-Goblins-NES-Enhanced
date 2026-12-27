; Always mapped, at $C000: bank switching and the end of the reset.

; Put bank A at $8000-$BFFF. Keeps A, X, Y and the flags, as the STA of the original did.
;
; The NMI may come at any moment, maps the sound driver and then puts back the bank in
; `bank`, both halves. So `bank` must be set first; then every point is safe. (An NMI just
; before the first MMC3_DATA leaves register 7 selected: the lower half goes there, and is
; replaced by the upper half right after.) Checked for every instruction by test/board.py.
set_bank:
        sta bank
        php
        lda #6
        sta MMC3_SELECT         ; $8000-$9FFF
        lda bank
        asl a
        sta MMC3_DATA
        lda #7
        sta MMC3_SELECT         ; $A000-$BFFF
        lda bank
        sec
        rol a
        sta MMC3_DATA
        lda bank
        plp
        rts
set_bank_end:
; Bank A without telling the NMI: only for the NMI itself.
map_bank:
        php
        pha
        asl a
        pha
        lda #6
        sta MMC3_SELECT         ; $8000-$9FFF
        pla
        sta MMC3_DATA
        ora #1
        pha
        lda #7
        sta MMC3_SELECT         ; $A000-$BFFF
        pla
        sta MMC3_DATA
        pla
        plp
        rts

; A new tick: smooth.s decides what it is for (tick_done, next_task: fixed2.s).
tick_start:
        lda vblanks
        ldx #0
        stx vblanks
        tax
        lda bank
        pha
        lda #ARTHUR_BANK
        jsr set_bank
        txa
        jsr tick_plan
        pla
        jsr set_bank
        jmp sched_next

; The end of the reset, after reset_main (reset.s). The NMI is off until here.
boot_tail:
        ldx #SV_BOOT
        jsr save_call
        lda #1
        sta stage_bank
        jsr set_bank
        jsr sound_reset
        lda #2
        sta tick_frames
        lda #$1E
        sta ppumask_copy
        lda #$90
        sta ppuctrl_copy
        sta PPUCTRL
        jmp sched_next

; "1 PLAYER" or "2 PLAYERS" on the title (7:$C550; for the save system, see save_hooks.s)
title_new:
        lda menu_row
        bne @two
        ldx #SV_FILES
        jsr save_call
        txa
        beq @back
        lsr a
        bcc @loaded
        jmp LC5F2
@loaded:
        jmp LC610
@back:  jmp LC3DC
@two:   lda #$FF                ; not saved
        sta cur_slot
        jmp LC5F2

; Tiles for the queue (7:$C0E3, $E5C0, $E630). In the arcade look they come from the copies of the banks 0, 5 and 6 in
; 12, 13 and 14.
chr_add:
        lda save_flags
        and #$20
        bne @as_is
        lda bank
        pha
        beq @letters
        cmp #5
        bcc @go
        adc #7                  ; (carry is set)
        bcc @map
@letters:
        lda #12
@map:   jsr set_bank
@go:    jsr ppu_queue_add
        pla
        jmp set_bank
@as_is: jmp ppu_queue_add
