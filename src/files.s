; The file screen: after "1 PLAYER" on the title. Runs in the task of the title, with this bank mapped
; (stage_bank points here while it is shown). In the font of the title: 0-9, A-Z = 10-35.

.repeat 10, i
        .charmap $30+i, i
.endrepeat
.repeat 26, i
        .charmap $41+i, 10+i
.endrepeat
        .charmap $20, $FF
        .charmap $2A, $27       ; * is a heart

; the memory of the 60 ticks is free here
line     = old_x+1              ; 24  text on its way to the screen
ui_mode  = part_of+1
ui_cur   = part_of+2            ; 0-2 files, 3-6 the lines at the bottom
ui_old   = part_of+3            ; buttons
ui_new   = part_of+4
ui_src   = part_of+5
ui_dst   = part_of+6
ui_do    = part_of+7            ; what is asked for: 0 copy, 1 erase
ui_bank  = part_of+8
ui_n     = part_of+9
ui_used  = part_of+10           ; 3

UI_MAIN  = 0
UI_FROM  = 1
UI_TO    = 2
UI_ERASE = 3
UI_SURE  = 4
UI_OPT   = 5
UI_LOST  = 6                    ; (6 and 7: UI_SURE for copy and erase)

; -> X: 0 back to the title, 1 a new game, 2 the file is loaded
files_screen:
        lda stage_bank
        sta ui_bank
        lda #SAVE_BANK          ; the other tasks give this bank back
        sta stage_bank
        lda #UI_MAIN
        sta ui_mode
        sta ui_cur
        lda #$FF
        sta ui_old
        jsr LF171               ; screen off
        jsr LCA2E               ; empty
        ldx #63
@attr:  lda text_colours,x
        sta $0400,x
        dex
        bpl @attr
        jsr draw_files
        jsr draw_words
        jsr LF17A               ; screen on
@loop:  jsr cursor
        jsr task_yield
        lda pad
        tay
        eor ui_old
        and pad
        sty ui_old
        sta ui_new
        and #$0C
        beq @no_move
        jsr move
        jmp @loop
@no_move:
        lda ui_new
        and #$40
        bne @back
        lda ui_new
        and #$90
        beq @loop
        jsr choose
        cpx #$FF
        beq @loop
        bne @leave
@back:  ldx #0
        lda ui_mode
        beq @leave
        jsr to_main
        jmp @loop

@leave: lda #0                  ; the weapons go
        sta obj_flags+1
        sta obj_flags+2
        sta obj_flags+3
        lda ui_bank
        sta stage_bank
        rts

; up or down between the first and the last line of this mode, round at the ends
move:
        ldx ui_mode
        ldy ui_cur
        and #$08
        beq @down
        tya
        cmp first,x
        bne @up
        ldy last,x
        iny
@up:    dey
        sty ui_cur
        rts
@down:  tya
        cmp last,x
        bne @dn
        ldy first,x
        dey
@dn:    iny
        sty ui_cur
        rts

; A or START. X = $FF: stay here
choose:
        ldx ui_mode
        lda mode_hi,x
        pha
        lda mode_lo,x
        pha
        ldy ui_cur
        rts
mode_lo: .byte <(on_main-1), <(on_from-1), <(on_to-1), <(on_erase-1), <(on_sure-1), <(on_options-1)
mode_hi: .byte >(on_main-1), >(on_from-1), >(on_to-1), >(on_erase-1), >(on_sure-1), >(on_options-1)

on_main:
        cpy #3
        bcs @word
        lda ui_used,y
        beq @new
        tya
        jsr pick
        lda ui_cur
        jmp load_file
@new:   sty cur_slot
        ldx #1
        rts
@word:  ldx #UI_OPT
        cpy #5
        beq @mode
        lda ui_used             ; copy and erase need a file
        ora ui_used+1
        ora ui_used+2
        beq stay
        ldx #UI_FROM
        cpy #3
        beq @mode
        ldx #UI_ERASE
@mode:  jmp to_mode

on_from:
        lda ui_used,y
        beq stay
        sty ui_src
        ldx #UI_TO
        jmp to_mode

on_to:  cpy ui_src
        beq stay
        sty ui_dst
        lda #0
        sta ui_do
        lda ui_used,y
        beq do_it
        ldx #UI_SURE
        jmp to_mode

on_erase:
        lda ui_used,y
        beq stay
        sty ui_dst
        lda #1
        sta ui_do
        ldx #UI_SURE
        jmp to_mode

on_sure:                        ; NO, YES
        cpy #4
        beq do_it
        jmp to_main

on_options:
        lda #EASY
        cpy #6
        beq @flip
        lda #SAVE_OFF
        cpy #3
        beq @flip
        lda #NES_LOOK
        cpy #5
        beq @flip
        lda classic
        eor #1
        sta classic
        lda #SPEED_20
@flip:  eor save_flags
        sta save_flags
        jsr title_colours       ; (the colours may have changed)
        jsr save_options
        jsr draw_words
stay:   ldx #$FF
        rts

do_it:  lda ui_do
        bne @erase
        jsr copy
        jmp @done
@erase: lda ui_dst
        jsr erase
@done:  jsr draw_files
to_main:
        ldx #UI_MAIN
to_mode:
        stx ui_mode
        lda first,x
        sta ui_cur
        jsr draw_words
        ldx #$FF
        rts

first:  .byte 0, 0, 0, 0, 3, 3
last:   .byte 5, 2, 2, 2, 4, 6

cursor: ldx ui_cur
        lda cursor_y,x
        sta obj_draw_y
        lda cursor_x,x
        sta obj_draw_x
        rts
cursor_y: .byte 6*8+2, 11*8+2, 16*8+2, 21*8+2, 23*8+2, 25*8+2, 27*8+2
cursor_x: .byte 5*8-12, 5*8-12, 5*8-12, 9*8-12, 9*8-12, 9*8-12, 9*8-12

; ---------------------------------------------------------------- drawing

; The line at the top and the four at the bottom
draw_words:
        ldx ui_mode
        cpx #UI_SURE
        bne @lines
        lda ui_do               ; what will be lost: OVERWRITE FILE n or ERASE FILE n
        clc
        adc #UI_LOST
        tax
@lines: lda times5,x            ; 5 lines for each mode
        sta ui_n
        ldx #0
@line:  txa
        pha
        clc
        adc ui_n
        tay
        lda words_lo,y
        sta $26
        lda words_hi,y
        sta $27
        lda row_lo,x
        sta $24
        lda row_hi,x
        sta $25
        ldy #17
@copy:  lda ($26),y
        sta line,y
        dey
        bpl @copy
        lda ui_mode
        cmp #UI_SURE
        bne @not_sure
        cpx #0
        bne @send
        lda ui_dst
        clc
        adc #1
        sta line+16
        bne @send
@not_sure:
        cmp #UI_OPT
        bne @send
        cpx #1
        beq @auto
        cpx #3
        beq @look
        cpx #4
        beq @easy
        cpx #2
        bne @send
        lda save_flags          ; FRAME RATE 60 or 20
        and #SPEED_20
        beq @send
        lda #2
        sta line+12
        bne @send
@easy:  lda save_flags          ; DIFFICULTY NORMAL or EASY
        and #EASY
        beq @send
        ldy #5
@soft:  lda easy_text,y
        sta line+12,y
        dey
        bpl @soft
        bmi @send
@look:  lda save_flags          ; COLOURS ARCADE or NES
        and #NES_LOOK
        beq @send
        ldy #5
@nes:   lda nes_text,y
        sta line+12,y
        dey
        bpl @nes
        bmi @send
@auto:  lda save_flags          ; AUTOSAVE ON or OFF
        bpl @send
        lda #$0F
        sta line+13
        sta line+14
@send:  lda #18
        jsr send_line
        pla
        tax
        pha
        and #1                  ; two lines in a tick; the last one alone
        bne @wait
        cpx #4
        bne @more
@wait:  jsr task_yield
@more:  pla
        tax
        inx
        cpx #5
        beq @ret
        jmp @line
@ret:   rts
times5: .byte 0, 5, 10, 15, 20, 25, 30, 35

; Two lines for each file, and its weapon
draw_files:
        lda #0
@file:  sta ui_n
        jsr pick
        ldy #41
@tmpl:  lda file_text,y         ; 24 and 18 characters
        sta line,y
        dey
        bpl @tmpl
        ldx ui_n
        lda #0
        sta ui_used,x
        sta obj_flags+1,x
        inx
        stx line+5
        lda sv_new
        cmp #$FF
        beq @empty
        tay
        lda #$C0
        sta MMC3_WRAM
        lda R_FLAGS,y
        lsr a
        bcs @used
@empty: ldy #23
@e1:    lda empty_text,y
        sta line+6,y
        dey
        bpl @e1
        ldy #17
        lda #$FF
@e2:    sta line+24,y
        dey
        bpl @e2
        bmi @show

@used:  lsr a
        bcs @heart              ; finished once
        lda #$FF
        sta line+24
@heart: ldx ui_n
        inc ui_used,x
        lda R_DATA+2,y          ; the weapon
        sta obj_frame+1,x
        lda #$80
        sta obj_flags+1,x
        lda #0
        sta obj_attr+1,x
        lda #6*8
        sta obj_draw_x+1,x
        lda weapon_y,x
        sta obj_draw_y+1,x
        ldx R_DATA,y
        lda LCC86,x             ; section -> stage
        clc
        adc #1
        sta line+14
        ldx R_DATA+1,y
        inx
        stx line+23
        lda R_DATA+3,y
        cmp #10
        bcc @lives
        lda #9
@lives: sta line+24+8
        ldx #0
@score: lda R_DATA+4,y
        sta line+24+11,x
        iny
        inx
        cpx #6
        bne @score

@show:  lda #0
        sta MMC3_WRAM
        ldx ui_n
        lda file_lo,x
        sta $24
        lda file_hi,x
        sta $25
        lda #24
        jsr send_line
        ldx ui_n
        lda file_lo,x
        clc
        adc #$46                ; two lines down, six to the right
        sta $24
        lda file_hi,x
        adc #0
        sta $25
        lda #18
        ldy #24
        jsr send_from
        jsr task_yield
        lda ui_n
        clc
        adc #1
        cmp #3
        beq @ret
        jmp @file
@ret:   rts

; A characters from `line` to $25 $24 in the next vertical blank (the caller waits for it with task_yield)
send_line:
        ldy #0
send_from:                      ; from line+Y
        sta $23
        tya
        clc
        adc #<line
        sta $26
        lda #>line
        adc #0
        sta $27
        lda #1
        sta $22
        jmp ppu_queue_add

.define AT(row, col) $2000+32*(row)+(col)
row_lo: .lobytes AT 3,8, AT 21,9, AT 23,9, AT 25,9, AT 27,9
row_hi: .hibytes AT 3,8, AT 21,9, AT 23,9, AT 25,9, AT 27,9
file_lo: .lobytes AT 6,5, AT 11,5, AT 16,5
file_hi: .hibytes AT 6,5, AT 11,5, AT 16,5
weapon_y: .byte 8*8+4, 13*8+4, 18*8+4

file_text:
        .byte "FILE 1  STAGE 1  ROUND 1"
        .byte "* LIVES 0  0000000"
empty_text:                     ; from the 7th character on
        .byte "  EMPTY           "
        .res 6, $FF

.define WORDS1 w_main, w_copy, w_erase, w_opt, w_none, w_from, w_none, w_none, w_b, w_none, w_to, w_none, w_none, w_b, w_none, w_which, w_none, w_none, w_b, w_none
.define WORDS2 w_none, w_none, w_none, w_none, w_none, w_title, w_auto, w_speed, w_look, w_diff, w_over, w_no, w_yes, w_none, w_none, w_lose, w_no, w_yes, w_none, w_none
words_lo: .lobytes WORDS1
          .lobytes WORDS2
words_hi: .hibytes WORDS1
          .hibytes WORDS2
;                0123456789ABCDEF01
w_main:  .byte "  SELECT A FILE   "
w_from:  .byte " COPY WHICH FILE  "
w_to:    .byte "  COPY TO WHICH   "
w_which: .byte " ERASE WHICH FILE "
w_over:  .byte " OVERWRITE FILE 1 "
w_lose:  .byte "     ERASE FILE 1 "
w_title: .byte "OPTIONS     B BACK"
w_copy:  .byte "COPY              "
w_erase: .byte "ERASE             "
w_opt:   .byte "OPTIONS           "
w_no:    .byte "NO                "
w_yes:   .byte "YES               "
w_auto:  .byte "AUTOSAVE    ON    "
w_speed: .byte "FRAME RATE  60    "
w_look:  .byte "COLORS      ARCADE"
nes_text: .byte "NES   "
w_diff:  .byte "DIFFICULTY  NORMAL"
easy_text: .byte "EASY  "
w_b:     .byte "B BACK            "
w_none:  .byte "                  "

; palettes of the background, 4 x 4 characters in a byte: top line pink, first lines yellow, hearts pink
text_colours:                   ; two lines of characters in half a byte: 0-1 | 2-3, 4-5 | 6-7 ..
        .res 8, $F0
        .res 8, $A0
        .byte $A0, $A0, $A4, $A0, $A0, $A0, $A0, $A0
        .byte $00, $00, $40, $00, $00, $00, $00, $00
        .byte $0A, $0A, $4A, $0A, $0A, $0A, $0A, $0A
        .res 24, 0
