; Reset, in its own bank at $8000. Sets up the board and the memory as the original does.
; New: the PPU gets two vertical blanks to warm up. The original waited for one, and the
; vblank flag is often already set at power-on; it could then switch its NMI on while the
; PPU still ignored it, and never start.
.segment "NEW7"
reset_main:
        cld
        ldx #$FF
        txs
        inx                     ; 0
        stx PPUCTRL
        stx PPUMASK
        stx APU_DMC
        lda #$40
        sta APU_FRAME           ; no interrupts from the APU
        sta MMC3_IRQOFF
        stx MMC3_MIRROR
        ; The battery RAM stays off while the game runs. While it loads the first section the
        ; game reads $7846-$7849 (tile lookup $E95C for the screen left of the first one),
        ; where the original board has nothing: with the RAM off this reads the same as there.
        stx MMC3_WRAM
        ldx #5                  ; the 8 KB of CHR RAM in order
@chr:   stx MMC3_SELECT
        lda @chrbank,x
        sta MMC3_DATA
        dex
        bpl @chr
        bit PPUSTATUS
@vb1:   bit PPUSTATUS
        bpl @vb1
@vb2:   bit PPUSTATUS
        bpl @vb2

        lda #$10
        sta PPUCTRL
        lda #$06
        sta PPUMASK
        sta ppumask_copy

        ; the scores and settings outlive the reset button
        lda warm_mark
        cmp #$14
        bne @cold
        lda warm_mark+1
        cmp #$22
        beq @warm
@cold:  lda #0
        tax
@clr:   sta $00,x
        sta $0200,x             ; the original left this page as it was
        sta $0300,x
        sta $0400,x
        sta $0500,x
        sta $0600,x
        sta $0700,x
        inx
        bne @clr
        lda #$14
        sta warm_mark
        lda #$22
        sta warm_mark+1
        lda #1
        sta $A2
@warm:  lda #0
        ldx #warm_mark-1
@zp:    sta $00,x
        dex
        cpx #$FF
        bne @zp

        lda #$FF
        sta ppu_queue
        lda #$0F
        sta SND_CHN
        lda #<$23C0             ; where the NMI writes attribute rows, and from where
        sta attr_dst
        lda #>$23C0
        sta attr_dst+1
        lda #>$0400
        sta attr_src+1
        lda #1
        sta menu_row
        lda #2                  ; the first tick draws before the first NMI: both must be set
        sta oam_page
        sta oam_shown
        lda #1
        sta oam_flip
        lda #$90                ; the scroll position is 0
        sta shown_ctrl
        lda #2
        sta tick_len
        lda #3
        sta phase
        lda #0
        sta pend_x
        sta pend_y
        lda #$0C                ; tasks: sprites, title, armour
        jsr task_start
        lda #$02
        jsr task_start
        lda #$0E
        jsr task_start
        lda #0
        sta can_continue
        sta $070C
        ldx #3
@z:     sta $AA,x
        dex
        bpl @z
        jmp boot_tail

@chrbank: .byte 0, 2, 4, 5, 6, 7
