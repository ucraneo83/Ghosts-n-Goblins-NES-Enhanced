; Always mapped, where Arthur's throw was ($E0BE-$E165): new objects get their part (parts.s).

part_n   = $22                  ; 3  how many each part has
part_sum = $25
part_y   = $26

; Object X has no way behind it: old = where it is, less the camera's way of its part.
part_fresh:
        ldy part_of,x
        lda obj_draw_x,x
        clc
        adc step_px,y
        sec
        sbc #FAR
        sta old_x,x
        lda obj_draw_y,x
        clc
        adc step_py,y
        sec
        sbc #FAR
        sta old_y,x
        rts

; Objects that the main task (or Arthur) has made. They are spread evenly, and in the order of their
; slots: one with a higher number never gets an earlier part than one with a lower number that came
; with it. So the game reads everything in the same order as in the original: an item looks at
; the enemy that carries it, and each piece of the dragon at the one before it, after that one moved.
; Part 0 counts as if it had two more, because the main task runs in the same frame.
parts_share:
        lda #2
        sta part_n
        lda #0
        sta part_n+1
        sta part_n+2
        sta part_sum            ; the new ones
        ldx #21
@count: lda obj_flags,x
        beq @c
        ldy part_of,x
        bmi @new1
        lda part_n,y
        clc
        adc #1
        sta part_n,y
        bne @c
@new1:  inc part_sum
@c:     dex
        bne @count
        lda part_sum
        beq @ret
        ; each part gets up to a third of all, rounded up
        clc
        adc part_n
        adc part_n+1
        adc part_n+2
        ldy #0
@third: iny
        sec
        sbc #3
        beq @t
        bcs @third
@t:     sty part_sum            ; now: the third
        ldy #0
        ldx #1
@new:   lda obj_flags,x
        beq @n
        lda part_of,x
        bpl @n
@look:  lda part_n,y
        cmp part_sum
        bcc @take
        cpy #2
        bcs @take
        iny
        bne @look
@take:  tya
        sta part_of,x
        lda part_n,y
        clc
        adc #1
        sta part_n,y
        sty part_y
        jsr part_fresh
        ldy part_y
@n:     inx
        cpx #22
        bcc @new
@ret:   rts
