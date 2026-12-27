; The objects at 60 ticks: 21 slots in three parts, one part in every frame.
; An object gets its part when it is new and keeps it, so it runs exactly every 3 frames.
; (parts_begin: smooth.s; parts_share: share.s; parts_view: engine.s)

ride_was = a_step               ; (Arthur needs a_step only while he moves)

; Run the parts of this tick. Bank 4 is mapped.
; Platforms: if an object carries Arthur, he gets the way in thirds like everything that is drawn;
; what he has not got yet is in pend_x, pend_y. While objects run he is where he belongs.
parts_run:
        jsr arthur_give_back
        lda thirds
        sta parts_left
        lda part_first
@part:  jsr part_run
        ldx part_now
        inx
        cpx #3
        bcc @n
        ldx #0
@n:     txa
        dec parts_left
        bne @part

        ; how much of his ride is still to come
        lda ride_ex
        ora ride_ey
        beq @ret
        lda beat_t
        sec
        sbc ride_part
        bcs @age
        adc #3
@age:   tay
        lda lag_of_age,y
        sta part_tmp
        lda ride_ex
        clc
        adc #FAR
        ora part_tmp
        tay
        lda lag_table,y
        sta pend_x
        lda ride_ey
        clc
        adc #FAR
        ora part_tmp
        tay
        lda lag_table,y
        sta pend_y
        ora pend_x
        beq @ret
        lda #0
        sec
        sbc pend_x
        jsr arthur_add_x
        lda #0
        sec
        sbc pend_y
        jsr arthur_add_y
        ldx #0
        jmp place_draw
@ret:   rts

; A = part
part_run:
        sta part_now
        tay
        ; the camera: where it is now, and how far it went since this part ran last
        lda scroll_x
        sec
        sbc cam_px,y
        clc
        adc #FAR
        sta step_px,y
        lda scroll_x
        sta cam_px,y
        lda scroll_y
        sec
        sbc cam_py,y
        jsr over_edge
        clc
        adc #FAR
        sta step_py,y
        lda scroll_y
        sta cam_py,y
        ; The objects of one beat see the same time, that of part 0.
        cpy #0
        beq @time
@back:  dec frame_count
        dey
        bne @back
@time:
        ; The platform that carries Arthur looks again whether he is on it.
        ldx #0
        stx ride_lost
        lda part_now
        cmp ride_part
        beq @again
        lda ride_part
        bpl @other
        ; He was on one when the 60 ticks began: whose is it? Every part is asked once.
        lda $061D
        and #$08
        sta ride_lost
        lda obj_flags
        and #$10
        ora ride_lost
        sta ride_lost
@again: stx ride_ex
        stx ride_ey
        dex
        stx ride_part
        lda obj_flags
        and #$EF
        sta obj_flags
        lda $061D
        and #$F7
        sta $061D
@other: lda obj_flags
        and #$10
        sta ride_was
        lda obj_x
        sta save_x
        lda obj_y
        sta save_y

        lda part_now
        bne @run
        jsr parts_share
@run:   ldx #1
@slot:  lda obj_flags,x
        beq @free
        lda part_of,x
        bmi @new                ; made by an object before it in this part: it runs at once, as in the original
        cmp part_now
        bne @next
        ; where it was drawn after its last decision
        lda obj_draw_x,x
        sta old_x,x
        lda obj_draw_y,x
        sta old_y,x
        lda obj_flags,x
        and #$80
        ora obj_type,x
        sta part_tmp            ; (types are below $80)
        jsr object_run
        lda obj_flags,x
        beq @free
        and #$80
        ora obj_type,x
        cmp part_tmp
        beq @next
        bne @fresh              ; another object, or just appeared: no way behind it
@new:   lda part_now
        sta part_of,x
        jsr object_run
        lda obj_flags,x
        beq @free
@fresh: jsr part_fresh
        jmp @next
@free:  lda #$FF
        sta part_of,x
@next:  inx
        cpx #22
        bcc @slot

        ; Made by an object behind it: runs from the next beat on.
        ldx #21
@late:  lda obj_flags,x
        beq @l
        lda part_of,x
        bpl @l
        lda part_now
        sta part_of,x
@l:     dex
        bne @late

        ; Does one of them carry Arthur now?
        lda obj_flags
        and #$10
        beq @not
        cmp ride_was
        beq @time2
        lda part_now
        sta ride_part
        lda obj_x
        sec
        sbc save_x
        clc
        adc #FAR
        cmp #2*FAR+1
        bcs @x0
        sbc #FAR-1              ; (carry is clear)
        sta ride_ex
@x0:    lda obj_y
        sec
        sbc save_y
        jsr over_edge
        sta ride_ey
        jmp @time2
@not:   lda part_now
        cmp #2
        beq @time2              ; the last one was asked: he is on none
        lda ride_lost
        and #$10
        ora obj_flags
        sta obj_flags
        lda ride_lost
        and #$08
        ora $061D
        sta $061D
@time2: ldy part_now
        beq @ret
@forth: inc frame_count
        dey
        bne @forth
@ret:   rts

; One object, as the loop of the original at 4:$9CCA does it.
object_run:
        lda obj_type,x
        asl a
        tay
        lda $9CED,y
        sta $26
        lda $9CEE,y
        sta $27
        jsr @go
        jmp place_draw
@go:    jmp ($0026)

.export lag_of_age
lag_of_age:
        .byte LAG_TWO_THIRDS, LAG_THIRD, LAG_NONE

; The sprite task: at 60 one page, the one that is not on the screen.
draw_task:
        lda phase
        cmp #3
        beq @both
        lda oam_page
        cmp #2
        beq @three
        lda #SPRITE_BANK
        jsr set_bank
        jmp draw_forwards
@three: lda #REV_BANK
        jsr set_bank
        jmp draw_backwards
@both:  lda #SPRITE_BANK
        jsr set_bank
        jmp draw_sprites
