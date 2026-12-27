; Moving: two routines of the original that everything in the game goes through, with the same
; results in a fraction of the time.

; $EFDA: way of object X with speed A (1/64 pixels) in its direction $05F1.
; Down: $77 (high) $73 (pixels) $7B (1/256); to the right: $78 $74 $7C. $23 = Y.
; The original multiplied bit by bit, about 1,100 cycles; this takes about 130.
vector_big:
        ldy $23                 ; a speed or direction that does not occur in the game, as far as we know
        sta $A0
        sty $9F
        jmp vector_slow
vector:
        sty $23
        cmp #64
        bcs vector_big
        ldy $05F1,x
        cpy #16
        bcs vector_big
        sta $A0
        lda vec_y_kind,y
        beq @y0
        bmi @up
        lda vec_y_row,y
        ora $A0
        tay
        lda mul_lo,y
        sta $7B
        lda mul_hi,y
        sta $73
        lda #0
        beq @y1
@up:    lda vec_y_row,y
        ora $A0
        tay
        sec
        lda #0
        sbc mul_lo,y
        sta $7B
        lda #0
        sbc mul_hi,y
        sta $73
        lda #0
        sbc #0
        jmp @y1
@y0:    sta $7B
        sta $73
@y1:    sta $77
        ldy $05F1,x
        lda vec_x_kind,y
        beq @x0
        bmi @left
        lda vec_x_row,y
        ora $A0
        tay
        lda mul_lo,y
        sta $7C
        lda mul_hi,y
        sta $74
        lda #0
        beq @x1
@left:  lda vec_x_row,y
        ora $A0
        tay
        sec
        lda #0
        sbc mul_lo,y
        sta $7C
        lda #0
        sbc mul_hi,y
        sta $74
        lda #0
        sbc #0
        jmp @x1
@x0:    sta $7C
        sta $74
@x1:    sta $78
        rts

; $F0A3: is object X away from the screen? Carry set: yes. $78 $74, $77 $73: where it is on it.
place_test:
        lda obj_y,x
        sec
        sbc $67
        sta $73
        lda $056D,x
        sbc $68
        sta $77
        lda obj_x,x
        sec
        sbc $64
        sta $74
        lda $0583,x
        sbc $65
        sta $78
        ora $77
        cmp #1
        rts

; $F181: where object X is drawn.
place_draw:
        lda obj_x,x
        sec
        sbc $64
        sta $74
        lda $0583,x
        sbc $65
        sta $78
        lda obj_y,x
        sec
        sbc $67
        sta $73
        lda $056D,x
        sbc $68
        sta $77
        lda $056D,x             ; a page has 240 lines
        cmp $68
        beq @same
        lda $73
        sec
        sbc #16
        sta $73
@same:  lda $73
        sta obj_draw_y,x
        lda $74
        sta obj_draw_x,x
        rts

; The tables: tables.s
