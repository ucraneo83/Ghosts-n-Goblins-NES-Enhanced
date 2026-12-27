; Saving: three files in the battery RAM, in a bank of their own.
;
; Every file has two copies of 32 bytes. A save always goes over the older one (or a damaged one), and
; its first byte is written last. If the power fails while saving, the other copy is still there.
; The battery RAM is switched on only for the moment it is used ($A001).
;
; copy: +0 "GNG", version, +4 serial number (2), +6 what follows, +$1E two sums over +1 .. +$1D
; file: +6 flags (1 in use, 2 game finished once), section, round, weapon, lives, score (6), next bonus life (4)
; the fourth pair, for all files: +6 $81, options, 0, high score (7)

.setcpu "6502"
.include "ram.inc"
.include "defs.inc"
.import task_yield, ppu_queue_add, LF171, LF17A, LCA2E, LCC86, LEEBF, LEEBA
.export save_go

REC      = $6000                ; 8 x 32 bytes
R_FLAGS  = REC+6
R_DATA   = REC+7
OPTIONS  = 3                    ; number of the fourth pair

SAVE_OFF = $80                  ; save_flags: no autosave
SPEED_20 = $40                  ;             begin with the original 20 ticks
NES_LOOK = $20                  ;             the original colours and tiles
KEPT     = SAVE_OFF|SPEED_20|NES_LOOK|EASY
SAVED    = $0E                  ;             countdown after a save: the frame of the weapon blinks
LOAD_DUE = $01                  ;             the score of the file comes when the game begins

stamp    = task_x               ; 2  serial number of the last save (task 0 does not exist, so its bytes are free)

sv_a     = $28                  ; work space, never kept over a task_yield
sv_b     = $29
sv_n     = $2A
sv_x     = $2B
sv_new   = $2C                  ; newest good copy ($FF: none)
sv_old   = $2D                  ; where the next one goes
sv_t     = $2E
sv_kind  = $2F
sv_f     = $27

.segment "NEW11"

; X = what to do (SV_ in defs.inc). The answer is in X.
save_go:
        lda @hi,x
        pha
        lda @lo,x
        pha
        rts
@lo:    .byte <(save_boot-1), <(save_auto-1), <(save_over-1), <(files_screen-1), <(load_newest-1), <(load_score-1), <(save_new_stage-1), <(look_colours-1), <(title_colours-1), <(map_colours-1), <(ready_colours-1), <(intro_colours-1)
@hi:    .byte >(save_boot-1), >(save_auto-1), >(save_over-1), >(files_screen-1), >(load_newest-1), >(load_score-1), >(save_new_stage-1), >(look_colours-1), >(title_colours-1), >(map_colours-1), >(ready_colours-1), >(intro_colours-1)

; ---------------------------------------------------------------- one copy

; Is the copy at X good? Carry clear: yes. Keeps X.
valid:
        lda #$C0                ; on, read only
        sta MMC3_WRAM
        stx sv_x
        lda REC,x
        cmp #$47
        bne @bad
        lda REC+1,x
        cmp #$4E
        bne @bad
        lda REC+2,x
        cmp #$47
        bne @bad
        lda REC+3,x
        cmp #1
        bne @bad
        jsr sums_begin
        lda #$1D
        sta sv_n
@sum:   inx
        lda REC,x
        jsr sums_add
        dec sv_n
        bne @sum
        lda REC+1,x
        cmp sv_a
        bne @bad
        lda REC+2,x
        cmp sv_b
        bne @bad
        clc
        bcc @off
@bad:   sec
@off:   lda #0
        sta MMC3_WRAM
        ldx sv_x
        rts

sums_begin:
        lda #$A5
        sta sv_a
        lda #0
        sta sv_b
        rts
sums_add:
        clc
        adc sv_a
        sta sv_a
        clc
        adc sv_b
        sta sv_b
        rts

; A = file (or OPTIONS) -> sv_new, sv_old. Carry set: there is no good copy.
pick:
        asl a
        asl a
        asl a
        asl a
        asl a
        asl a
        tax
        jsr valid
        bcs @first_bad
        txa
        ora #32
        tax
        jsr valid
        bcs @only_first
        ; both are good: which one is newer?
        lda #$C0
        sta MMC3_WRAM
        lda REC+4,x
        sec
        sbc REC+4-32,x
        lda REC+5,x
        sbc REC+5-32,x
        asl a                   ; the sign
        lda #0
        sta MMC3_WRAM
        bcs @only_first
@only_second:
        stx sv_new
        txa
        eor #32
        sta sv_old
        clc
        rts
@only_first:
        stx sv_old
        txa
        eor #32
        sta sv_new
        clc
        rts
@first_bad:
        txa
        ora #32
        tax
        jsr valid
        bcc @only_second
        lda #$FF
        sta sv_new
        txa
        eor #32
        sta sv_old
        rts                     ; (carry is set)

; Begin a new copy at sv_old; then emit what it holds; then end_copy.
begin_copy:
        inc stamp
        bne @s
        inc stamp+1
@s:     ldx sv_old
        lda #$80                ; on, and may be written
        sta MMC3_WRAM
        lda #0                  ; from here to the end it is not a good one
        sta REC,x
        inx
        jsr sums_begin
        lda #$4E
        jsr emit
        lda #$47
        jsr emit
        lda #1
        jsr emit
        lda stamp
        jsr emit
        lda stamp+1
emit:
        sta REC,x
        inx
        jmp sums_add

end_copy:                       ; zeros up to +$1D, then the sums, then the first byte
        txa
        and #31
        cmp #$1E
        beq @sums
        lda #0
        jsr emit
        jmp end_copy
@sums:  lda sv_a
        sta REC,x
        lda sv_b
        sta REC+1,x
        ldx sv_old
        lda #$47
        sta REC,x
        lda #0
        sta MMC3_WRAM
        rts

; ---------------------------------------------------------------- saving

save_over:                      ; game over: what the CONTINUE of the original gives
        lda #1
        jsr save_file
        jmp save_options        ; (the high score of two players as well)
save_new_stage:
        jsr save_auto
        jmp save_options
save_auto:                      ; a new section
        lda save_flags          ; on EASY Arthur gets his armour back here
        and #EASY
        beq @file
        lda $94
        bne @file
        lda obj_flags
        and #$DF                ; $20: without armour
        sta obj_flags
@file:  lda #0
save_file:
        sta sv_kind
        lda $94                 ; the demo
        ora $A2                 ; two players
        bne @no
        lda save_flags
        bmi @no
        lda cur_slot
        bpl @yes
@no:    rts
@yes:   jsr pick
        lda #1
        ldx sv_new
        bmi @flags
        ldy #$C0
        sty MMC3_WRAM
        lda R_FLAGS,x
        and #2
        ora #1
        ldy #0
        sty MMC3_WRAM
@flags: sta sv_f
        lda $AA                 ; both rounds finished: begin again, with the mark
        cmp #2
        bcc @on
        lda sv_f
        ora #2
        sta sv_f
@on:    jsr begin_copy
        lda sv_f
        jsr emit
        ldy $AC
        lda $AA
        cmp #2
        bcc @same
        ldy #0
@same:  lda back_to,y           ; the section: where the game goes back to after a death
        jsr emit
        lda $AA
        cmp #2
        bcc @round
        lda #0
@round: jsr emit
        lda $C5
        jsr emit
        lda sv_kind
        bne @over
        lda $0715
        jsr emit
        ldy #0
@score: lda $04E0,y
        jsr emit
        iny
        iny
        cpy #12
        bne @score
        ldy #0
@bonus: lda $070D,y
        jsr emit
        iny
        iny
        cpy #8
        bne @bonus
        beq @end
@over:  ldy #1
        lda save_flags          ; lives: 3, or 5
        and #EASY
        beq @three
        lda #5-3
@three: clc
        adc #3
        bne @first
@fresh: lda fresh,y
        iny
@first: jsr emit
        cpy #12
        bne @fresh
@end:   lda sv_kind             ; (not after a game over: it would only be seen in the next game)
        bne @done
        lda save_flags
        ora #SAVED
        sta save_flags
@done:  jmp end_copy

fresh:  .byte 3, 0,0,0,0,0,0, 0,0,5,0
back_to: .byte 0, 1, 1, 3, 4, 4, 4, 7, 8, 9, 10, 11, 12, 13

; Options and high score, if they have changed
save_options:
        lda #OPTIONS
        jsr pick
        bcs @write
        ldx sv_new
        lda #$C0
        sta MMC3_WRAM
        lda save_flags
        and #KEPT
        eor R_DATA,x
        sta sv_t
        ldy #0
@cmp:   lda $8D,y
        eor R_DATA+2,x
        ora sv_t
        sta sv_t
        inx
        iny
        cpy #7
        bne @cmp
        lda #0
        sta MMC3_WRAM
        lda sv_t
        beq @ret
@write: jsr begin_copy
        lda #$81
        jsr emit
        lda save_flags
        and #KEPT
        jsr emit
        lda #0
        jsr emit
        ldy #0
@high:  lda $8D,y
        jsr emit
        iny
        cpy #7
        bne @high
        jmp end_copy
@ret:   rts

; Make an empty file. It is a new copy as well: the old ones stay good until it is finished.
erase:                          ; A = file
        jsr pick
        jsr begin_copy
        jmp end_copy

copy:                           ; file ui_src to file ui_dst
        lda ui_src
        jsr pick
        bcs @ret
        lda sv_new
        sta sv_kind
        lda ui_dst
        jsr pick
        jsr begin_copy
        ldy sv_kind
        lda #15
        sta sv_t
@byte:  lda R_FLAGS,y
        jsr emit
        iny
        dec sv_t
        bne @byte
        jmp end_copy
@ret:   rts

; ---------------------------------------------------------------- loading

; At power-on and reset
save_boot:
        ; Boards and emulators that cannot switch the RAM off: the game reads $7846-$7929 by
        ; mistake (docs/MMC3.md) and must find what it finds where nothing is.
        lda #$80
        sta MMC3_WRAM
        ldx #$7929-$7846
@hole:  lda #$78
        cmp $7846,x
        beq @h
        sta $7846,x
@h:     dex
        cpx #$FF
        bne @hole
        lda #0
        sta MMC3_WRAM
        sta stamp
        sta stamp+1
        sta save_flags
        sta sv_t                ; nothing found yet
        lda #$FF
        sta cur_slot
        ldx #0
@each:  jsr valid               ; the highest serial number of all copies
        bcs @next
        lda #$C0
        sta MMC3_WRAM
        lda sv_t
        beq @take
        lda REC+4,x
        sec
        sbc stamp
        lda REC+5,x
        sbc stamp+1
        bmi @next
@take:  inc sv_t
        lda REC+4,x
        sta stamp
        lda REC+5,x
        sta stamp+1
@next:  lda #0
        sta MMC3_WRAM
        txa
        clc
        adc #32
        tax
        bne @each

        jsr newest
        bcs @none
        lda #1
        sta can_continue        ; the title shows CONTINUE
@none:  lda #OPTIONS
        jsr pick
        bcs @ret
        lda #$C0
        sta MMC3_WRAM
        ldx sv_new
        lda R_DATA,x
        and #KEPT
        sta save_flags
        and #SPEED_20
        beq @fast
        lda #1
@fast:  sta classic
        ldy #0                  ; the higher one of the two high scores (reset keeps the one in RAM)
@high:  lda R_DATA+2,x
        cmp $8D,y
        bcc @off
        bne @load
        inx
        iny
        cpy #7
        bne @high
        beq @off
@load:  ldx sv_new
        ldy #0
@l:     lda R_DATA+2,x
        sta $8D,y
        inx
        iny
        cpy #7
        bne @l
@off:   lda #0
        sta MMC3_WRAM
@ret:   rts

; The file that was saved last -> A, sv_new. Carry set: there is none.
newest:
        lda #$FF
        sta sv_f
        lda #0
@file:  pha
        jsr pick
        bcs @next
        lda #$C0
        sta MMC3_WRAM
        ldx sv_new
        lda R_FLAGS,x
        lsr a
        bcc @next               ; empty
        ldy sv_f
        bmi @take
        lda REC+4,x
        sec
        sbc REC+4,y
        lda REC+5,x
        sbc REC+5,y
        bmi @next
@take:  stx sv_f
@next:  lda #0
        sta MMC3_WRAM
        pla
        clc
        adc #1
        cmp #3
        bne @file
        lda sv_f
        cmp #$FF
        beq @ret                ; (carry is set)
        sta sv_new
        lsr a                   ; offset / 64
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        clc
@ret:   rts

load_newest:
        jsr newest
        bcs load_none
; A = file, sv_new = its copy: section, round, weapon and lives now, the score when the game begins
load_file:
        sta cur_slot
        ldx sv_new
        lda #$C0
        sta MMC3_WRAM
        lda R_DATA,x
        sta $AC
        lda R_DATA+1,x
        sta $AA
        lda R_DATA+2,x
        sta $C5
        lda R_DATA+3,x
        sta $0715
        lda #0
        sta MMC3_WRAM
        sta $A2                 ; one player
        lda #$FF
        sta $A6                 ; not from the beginning: the map is shown
        lda save_flags
        ora #LOAD_DUE
        sta save_flags
        ldx #2
        rts
load_none:
        ldx #0
        rts

load_score:
        lda save_flags
        lsr a
        bcs load_file_score

; A new game, no file: on EASY five lives instead of three, for everybody who plays. Not in the demo.
easy_lives:
        lda save_flags
        and #EASY
        beq @no
        lda $94
        bne @no
        ldx #1
@each:  lda $0715,x
        beq @next
        lda #5
        sta $0715,x
@next:  dex
        bpl @each
@no:    rts

load_file_score:
        lda save_flags
        and #<~LOAD_DUE
        sta save_flags
        lda cur_slot
        jsr pick
        bcs @ret
        lda #$C0
        sta MMC3_WRAM
        ldx sv_new
        ldy #0
@score: lda R_DATA+4,x
        sta $04E0,y
        inx
        iny
        iny
        cpy #12
        bne @score
        ldy #0
@bonus: lda R_DATA+4,x
        sta $070D,y
        inx
        iny
        iny
        cpy #8
        bne @bonus
        lda #0
        sta MMC3_WRAM
@ret:   rts

.include "files.s"
.include "look.s"
