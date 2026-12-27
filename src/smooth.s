; 60 ticks a second (in Arthur's bank).
;
; The original decides, moves and draws every 3 frames. Now a tick is 1 frame long:
;   every tick        the camera, Arthur (a third of a step, arthur.s) and one new picture
;   every third tick  the main task, the loader (part 0)
;   every object      in one of three parts, one part in every tick (parts.s): so each decides
;                     every 3 frames, as in the original, and is drawn in between (engine.s)
; phase = 0 here. phase = 3 is a tick as in the original: menus, maps, the demo, and play with
; `classic` (SELECT).
;
; If the work does not fit into a frame, the next tick knows how many frames went by (`thirds`,
; 1 to 3) and makes up for them: a picture is left out, but the game does not get slower.

.segment "NEW9"

; At the start of every tick, called by tick_start. A = frames since the last one.
tick_plan:
        sta elapsed
        lda tick_frames
        cmp #3                  ; only in play; menus and maps have 2
        bne @as_was
        ldy $94                 ; the demo plays recorded buttons
        beq @play
@as_was:
        jmp plain
@play:
        lda pad                 ; SELECT changes between 60 and the original 20
        and #$20
        cmp select_old
        sta select_old
        beq @same
        and #$20
        beq @same
        lda classic
        eor #1
        sta classic
@same:  lda tick_frames
        ldx classic
        bne @as_was
        lda #1
        sta tick_len
        lda phase
        beq @going_on
        jsr parts_begin         ; the first tick
        lda #1
        sta elapsed
@going_on:
        ldx elapsed
        bne @min
        inx
@min:   cpx #4
        bcc @max
        ldx #3
@max:   stx thirds
        lda t_tab-1,x
        sta a_tab
        lda t_set-1,x
        sta a_set
        lda t_max-1,x
        sta cam_max
        lda t_min-1,x
        sta cam_min
        ; the parts of this tick: `thirds` of them, from part_first on
        lda #0
        sta main_due
        ldy beat_t
        iny
        cpy #3
        bcc @f
        ldy #0
@f:     sty part_first
@each:  cpy #0
        bne @not0
        inc main_due
@not0:  sty beat_t
        iny
        cpy #3
        bcc @g
        ldy #0
@g:     dex
        bne @each

        ; The buttons for Arthur, as the main task sets them. START counts for the main task also if
        ; it was only pressed in between.
        lda pad
        sta $89
        lda pad+2
        sta $8A
        ldy $BA
        lda a:$0089,y
        sta $CC
        lda pad+2
        and #$10
        asl a
        sta pad_seen+1          ; (for a moment)
        lda pad
        and #$10
        ora pad_seen+1          ; $10: pad 1, $20: pad 2
        tay
        eor pad_old
        sty pad_old
        and pad_old             ; newly pressed
        ora pad_seen
        sta pad_seen
        lda main_due
        beq @ret
        lda pad_seen
        and #$10
        ora pad
        sta pad
        lda pad_seen
        and #$20
        lsr a
        ora pad+2
        sta pad+2
        lda #0
        sta pad_seen
@ret:   rts

t_tab:  .byte 0*32, 1*32, 2*32          ; part of the jump tables
t_set:  .byte 1*4, 2*4, 3*4             ; part of the speeds
t_max:  .byte 3, 5, 7                   ; the camera: at most 7 and 8 pixels in 3 frames, as in the original
t_min:  .byte <-3, <-5, <-8

plain:  sta tick_len
        lda phase
        cmp #3
        beq @p
        jsr arthur_give_back
@p:     ldx #3
        stx phase
        stx thirds
        lda #2*32
        sta a_tab
        lda #3*4
        sta a_set
        lda #7
        sta cam_max
        lda #<-8
        sta cam_min
        lda #0
        sta pad_seen
        rts

; From 20 ticks to 60: everything is new.
parts_begin:
        lda #0
        sta phase
        sta pend_x
        sta pend_y
        sta ride_ex
        sta ride_ey
        sta pad_seen
        sta pad_old
        lda #$FF
        sta ride_part
        ldx #21
@slot:  sta part_of,x
        dex
        bne @slot
        ldy #2
        sty beat_t              ; the next tick is part 0
        sty part_now
@part:  lda scroll_x
        sta cam_px,y
        lda scroll_y
        sta cam_py,y
        lda #FAR                ; no way yet
        sta step_px,y
        sta step_py,y
        dey
        bpl @part
        rts

