; The sprite engine. Draws the visible objects into the sprite pages, page 2 in the order of the
; objects and page 3 backwards. The NMI shows them in turn; that is how the game makes flicker
; out of more than 8 sprites on a line.
;
; What is drawn, and in which order, is exactly what the original engine (bank 4, $8000) drew.
; The NMI never sends a page that is not finished (docs/SPRITE-ENGINE.md).
;
; Assembled twice, each with its own bank and data:
;   REV = 0  draw_forwards   page 2 alone (60 ticks: every second frame)
;            draw_sprites    both pages (20 ticks and menus)
;   REV = 1  draw_backwards  page 3 alone, filled from its end, with streams that are reversed

.setcpu "6502"
.include "ram.inc"
.include "defs.inc"
.import lag_table, lag_of_age, over_edge

.if REV
.export draw_backwards
.segment "NEW10"
.else
.export draw_forwards, draw_sprites, sprites_drawn
.segment "NEW8"
.endif

spr_rec  = $22                  ; 2  stream of the frame: dy, tile, flip bits, dx for each sprite
spr_pal  = $24                  ; 2  palette bits, the third byte of every four
spr_oam  = $26                  ; 2  where the next sprite goes; REV: the end of what is free
spr_x    = $28                  ;    position of the object on the screen
spr_y    = $29
spr_end  = $2A                  ;    4 x sprites of this frame
spr_new  = $2B
spr_left = $2C                  ;    objects that may still be drawn
spr_tile = $2D
spr_bits = $2E
spr_ty   = $2F
spr_jmp  = $28                  ; 2  (after the last object)

hud_text = $06D8                ;    score and time: tile and flip bits of each sprite, changed by the game

MAX_OBJECTS = 20                ; as in the original

.if REV
.include "sprites_rev_hud.inc"
.else
.include "sprites_hud.inc"
.endif

.macro object n
        .local skip
        lda obj_flags+n
        bpl skip
        ldx #n
        jsr draw_object
skip:
.endmacro

; The weapon at the bottom of the screen: in the arcade look, in its frame, it is moved to the middle of it while it is drawn. The
; memory of the game is the same afterwards.
.macro move_weapon back
        .local try, next, done
        lda obj_flags+24
        bpl done
        lda save_flags
        and #$20
        bne done
        lda phase
        cmp #3
        beq done
        ldy #3
        lda obj_frame+24
try:    cmp weapon_frame,y
        bne next
        lda obj_draw_x+24
.if back
        sec
        sbc weapon_dx,y
.else
        clc
        adc weapon_dx,y
.endif
        sta obj_draw_x+24
        lda obj_draw_y+24
.if back
        sec
        sbc weapon_dy,y
.else
        clc
        adc weapon_dy,y
.endif
        sta obj_draw_y+24
        jmp done
next:   dey
        bpl try
done:
.endmacro

.if REV
draw_backwards:
        jsr parts_view
        lda #0
        sta oam_flip            ; the NMI stays with page 2 until this one is finished
        sta spr_oam
        lda #4
        sta spr_oam+1
.else
draw_forwards:
        jsr parts_view
        lda #0
        sta oam_flip            ; the NMI stays with page 3 until this one is finished
        beq begin
draw_sprites:
        lda #0                  ; hold: the NMI shows page 3, the one finished in the last tick
        sta oam_flip
        lda #3
        sta oam_page
        lda #0
begin:  sta spr_oam
        lda #2
        sta spr_oam+1
.endif
        lda #MAX_OBJECTS
        sta spr_left
        move_weapon 0
        ; On a line with more than 8 sprites only the first ones are seen, and of two that overlap the first is in front. The
        ; original swapped objects 0 and 3 while it drew, so Arthur came fourth, and in the backward page
        ; somewhere behind: he flickered. At 60 he comes first in both pages, and only the others take turns.
.if REV
        ; Backwards the first place is the last one to be filled: keep it free for him.
        ldy obj_frame
        lda rec_r4,y
        ldx obj_flags
        bmi @low
        lda #0
@low:   sta spr_low
.else
        lda phase
        cmp #3
        beq fwd_original
        object 0
        object 3
        object 1
        object 2
        jmp fwd_rest
fwd_original:
.endif
        object 3
        object 1
        object 2
.if !REV
        object 0
fwd_rest:
.endif
        .repeat 21, i
        object i+4
        .endrepeat

finish:
        move_weapon 1
        ; The arcade look has the weapon in a frame (one corner, four times) and the spare lives at the left: Arthur's
        ; head (face and helmet) and a number. At 60 only, and if there is room.
EXTRA = 7*4
.macro corner n, yy, xx, flip
        .local base
        base = $0200+$0100*REV
        lda #yy
        sta base+4*n,x
        lda #$6F
        sta base+4*n+1,x
        lda #flip
        ora spr_bits
        sta base+4*n+2,x
        lda #xx
        sta base+4*n+3,x
.endmacro
        lda obj_flags+24
        bmi frame_wanted
frame_none:
        jmp frame_done
frame_wanted:
        lda save_flags
        and #$20
        bne frame_none
        lda #2                  ; brown
        sta spr_bits
.if REV
        lda spr_oam+1
        cmp #3
        bne frame_crowded
        lda spr_oam             ; the places below spr_oam, and above Arthur's
        sec
        sbc #EXTRA
        bcc frame_crowded
        cmp spr_low
        bcc frame_crowded
        tax
.else
        lda phase
        cmp #3
        beq frame_none
        lda spr_oam+1
        cmp #2
        bne frame_crowded
        ldx spr_oam
        cpx #$100-EXTRA+1
        bcs frame_crowded
        txa
        adc #EXTRA              ; (carry is clear)
        bcs frame_crowded       ; exactly full: leave it out, the page must not end at 256
        tay
.endif
        ; Room in this page, but in the other one? The frame may not come and go with every picture: it waits until there has been
        ; room in all pages for half a second, counted in the bits 0 to 6 of spr_hud. One page without room, and it is hidden.
STEADY = 30
        lda spr_hud
        and #$7F
        cmp #STEADY
        bcs frame_corners
        inc spr_hud
        jmp frame_done
frame_crowded:
        lda spr_hud
        and #$80
        sta spr_hud
        jmp frame_done
frame_corners:
.if REV
        stx spr_oam
.else
        sty spr_oam
.endif
        corner 0, 201, 113, $00
        corner 1, 201, 135, $40
        corner 2, 214, 113, $80
        corner 3, 214, 135, $C0
LIVES_Y = 214
        lda #LIVES_Y
        sta $0200+$0100*REV+20,x
        lda #LIVES_Y+1
        sta $0200+$0100*REV+16,x
        lda #LIVES_Y-3
        sta $0200+$0100*REV+24,x
        lda #$10                ; his face
        sta $0200+$0100*REV+17,x
        lda #2
        sta $0200+$0100*REV+18,x
        lda #$11                ; his helmet
        sta $0200+$0100*REV+25,x
        lda #1
        sta $0200+$0100*REV+26,x
        lda #20
        sta $0200+$0100*REV+19,x
        sta $0200+$0100*REV+27,x
        lda #30
        sta $0200+$0100*REV+23,x
        ldy $BA                 ; the player
        lda $0715,y
        sec
        sbc #1
        cmp #10
        bcc lives_ok
        lda #9
lives_ok:
        sta $0200+$0100*REV+21,x
        lda #0
        sta $0200+$0100*REV+22,x
frame_done:
        ; the scroll position goes to the screen together with the sprites
.macro show_scroll
        ldx scroll_x
        ldy scroll_y
        lda ppuctrl_copy
        stx shown_x
        sty shown_y
        sta shown_ctrl
.endmacro

.if REV
        ; free: $0300 .. spr_oam. Hide it, from the end
        lda spr_oam+1
        cmp #3
        bcc rev_full
        beq @part
        lda #0                  ; nothing drawn: all 64
        beq @hide
@part:  lda spr_oam
        beq rev_full
        lsr a                   ; 2m, m = free places
        sta spr_new
        lsr a
        clc
        adc spr_new             ; 3m
        sta spr_new
        lda #3*64
        sec
        sbc spr_new
@hide:  sta spr_jmp
        lda #>hide3
        sta spr_jmp+1
        lda #$FF
        jmp (spr_jmp)
hide3_end:
rev_full:
        lda obj_flags           ; now Arthur, up to the end of his place
        bpl @no
        ldx obj_attr            ; (this one ends the list; draw_object must not leave by way of quit here)
        inx
        beq @no
        lda spr_low
        beq @no
        sta spr_oam
        lda #3
        sta spr_oam+1
        ldx #0
        stx spr_low
        lda #1
        sta spr_left
        jsr draw_object
@no:    show_scroll
        lda #3
        sta oam_page
        rts
.else
        lda spr_oam+1
        cmp #2
        bne full
        ; n sprites were drawn, n < 64. Hide the rest of page 2.
        lda spr_oam
        lsr a
        sta spr_new             ; 2n
        lsr a
        tax                     ; n
        adc spr_new             ; 3n (carry is clear)
        sta spr_jmp
        sta spr_new
        lda #>hide2
        sta spr_jmp+1
        lda #$FF
        jmp (spr_jmp)
hide2_end:
        stx spr_left
        show_scroll
        ldx spr_left
        lda #2                  ; page 2 is finished
        sta oam_page
        lda phase
        cmp #3
        bne sprites_drawn       ; 60 ticks: that is all. Else the NMI may show it while page 3 is made
        lda copy_lo,x
        sta spr_jmp
        lda copy_hi,x
        sta spr_jmp+1
        jmp (spr_jmp)
copy_end:
        lda spr_new
        sta spr_jmp
        lda #>hide3
        sta spr_jmp+1
        lda #$FF
        jmp (spr_jmp)
hide3_end:

release:                        ; both finished: go on in turn after the page shown last
        lda oam_shown
        sta oam_page
        lda #1
        sta oam_flip
sprites_drawn:
        rts

; 64 sprites or more. Those after the 64th are already at the beginning of page 3; page 2
; follows backwards, as far as there is room.
full:
        show_scroll
        lda phase
        cmp #3
        bne sprites_drawn
        ldx spr_oam
        ldy #$FC
@copy:  lda $0200,y
        sta $0300,x
        lda $0201,y
        sta $0301,x
        lda $0202,y
        sta $0302,x
        lda $0203,y
        sta $0303,x
        dey
        dey
        dey
        dey
        inx
        inx
        inx
        inx
        bne @copy
        jmp release
.endif

; For the engine: how far behind each part is drawn, and the way of the camera since it ran.
parts_view:
        ldy #2
@part:  lda scroll_x
        sec
        sbc cam_px,y
        sta cor_px,y
        lda scroll_y
        sec
        sbc cam_py,y
        jsr over_edge
        sta cor_py,y
        tya
        tax
        lda part_now            ; (not beat_t: in the pause no part runs, and nothing may move)
        sec
        sbc part_id,x           ; age: 0, 1 or 2 frames
        bcs @age
        adc #3
@age:   tax
        lda lag_of_age,x
        cmp #LAG_NONE
        bne @lag
        lda cor_px,y            ; it ran in this tick, and the camera stood still since then: its objects are where they say
        ora cor_py,y
        cmp #1
        lda #LAG_NONE
        bcs @lag
        lda #$FF
@lag:   sta lag_p,y
        dey
        bpl @part
        rts
part_id:
        .byte 0, 1, 2

; no more objects: back to finish instead of the caller
quit:
        pla
        pla
        jmp finish

; X = object
draw_object:
        dec spr_left
        bmi quit
        ; Where? Arthur (0) and score, time and weapon (22-24) where they say; at 20 ticks all.
        txa
        beq @raw
        cpx #22
        bcs @raw
        lda phase
        cmp #3
        bne @world
@raw:   lda obj_draw_y,x
        sta spr_y
        lda obj_draw_x,x
        sta spr_x
        jmp @what
        ; 60 ticks: the object decided 0, 1 or 2 frames ago, in the frame of its part. It is drawn
        ; 2/3, 1/3 or nothing of its last step behind, and moved with the camera since then.
@world: ldy part_of,x
        lda lag_p,y
        bmi @raw
        lda obj_draw_y,x
        sec
        sbc old_y,x
        clc
        adc step_py,y           ; its way in the world, + FAR
        cmp #2*FAR+1
        bcs @fary
        ora lag_p,y
        tay
        lda lag_table,y
        ldy part_of,x
        clc
        adc cor_py,y
        jmp @sety
@fary:  lda cor_py,y
@sety:  sta spr_new
        lda obj_draw_y,x
        sec
        sbc spr_new
        sta spr_y
        lda obj_draw_x,x
        sec
        sbc old_x,x
        clc
        adc step_px,y
        cmp #2*FAR+1
        bcs @farx
        ora lag_p,y
        tay
        lda lag_table,y
        ldy part_of,x
        clc
        adc cor_px,y
        jmp @setx
@farx:  lda cor_px,y
@setx:  sta spr_new
        lda obj_draw_x,x
        sec
        sbc spr_new
        sta spr_x
        lda spr_new             ; left of the screen or right of it? (sbc has set the carry)
        bmi @left
        bcs @what
        rts
@left:  bcc @what
        rts
@what:  ldy obj_attr,x
        beq @first
        cpy #$21
        beq @first
        cpy #$FF                ; ends the list, as in the original
        bne @go
        jmp quit
@first: ldy obj_frame,x
        cpy #$91
        bcc @blue
        lda violet_of-$91,y
        beq @blue
        lda save_flags
        and #$20
        bne @blue
        ldy #$2A
        bne @go
@blue:  ldy obj_attr,x
@go:
        lda pal_lo,y
        sta spr_pal
        lda pal_hi,y
        sta spr_pal+1
        ldy obj_frame,x
.if REV
        lda rec_po,y
        clc
        adc spr_pal
        sta spr_pal
        bcc @p
        inc spr_pal+1
@p:
.endif
        lda rec_lo,y
        sta spr_rec
        lda rec_hi,y
        sta spr_rec+1
        lda rec_n4,y
        sta spr_end
        lda spr_x
        ; Can a sprite leave the screen to the right or at the bottom, or is the page full?
        sec                     ; (one too careful, so that 255 always goes to careful)
        adc rec_mx,y
        bcs to_careful
        lda spr_y
        adc rec_my,y
        bcs to_careful
.if REV
        lda spr_oam
        sec
        sbc rec_r4,y
        sta spr_new
        lda spr_oam+1
        sbc #0
        cmp #3
        bcc to_careful
        bne @far                ; (page 4 is above: nothing drawn yet)
        lda spr_new
        cmp spr_low
        bcc to_careful
        lda #3
@far:   sta spr_oam+1
        lda spr_new
        sta spr_oam
.else
        lda spr_oam
        adc rec_r4,y
        bcs to_careful
        sta spr_new
.endif
        lda rec_r4,y
        cmp spr_end
        beq @all
        jmp holes
@all:   clc
        ldy #0
@next:  lda (spr_rec),y         ; carry is clear here: from above, and from cpy
        adc spr_y
        sta (spr_oam),y
        iny
        lda (spr_rec),y
        sta (spr_oam),y
        iny
        lda (spr_rec),y
        ora (spr_pal),y
        sta (spr_oam),y
        iny
        lda (spr_rec),y
        clc
        adc spr_x
        sta (spr_oam),y
        iny
        cpy spr_end
        bne @next
.if !REV
        lda spr_new
        sta spr_oam
.endif
        rts

; The same with every rule of the original: tile $FF is left out; a sprite right of or below
; its object that passes 255 is left out; one left of or above it goes round to the other side.
to_careful:
        ldy obj_frame,x
        iny
        bne careful_rom
        jmp hud                 ; frame $FF
careful_rom:
        lda #0
careful_as:                     ; bit 7 of A -> bit 7 of spr_hud; the others count (see finish)
        asl spr_hud
        asl a
        ror spr_hud
.if REV
        lda spr_end             ; the first sprite of the object is the last of the stream
        bne @some
        rts
@some:
        sec
        sbc #4
        tay
.else
        ldy #0
.endif
careful_next:
.if !REV
        cpy spr_end
        beq careful_ret
.endif
        lda (spr_rec),y
        bmi @up
        clc
        adc spr_y
        bcc @ty
        jmp careful_skip4
@up:    clc
        adc spr_y
@ty:    sta spr_ty
        iny
        lda (spr_rec),y
        bit spr_hud
        bpl @tile
        jsr hud_index
        lda hud_text,x
@tile:  cmp #$FF
        beq careful_skip3
        sta spr_tile
        iny
        lda (spr_rec),y
        bit spr_hud
        bpl @flip
        lda hud_text+1,x
@flip:  ora (spr_pal),y
        sta spr_bits
        iny
        lda (spr_rec),y
        bmi @left
        clc
        adc spr_x
        bcs careful_skip1
        bcc @put
@left:  clc
        adc spr_x
@put:   iny
        sty spr_new
.if REV
        pha
        lda spr_oam
        sec
        sbc #4
        sta spr_oam
        bcs @room
        dec spr_oam+1
@room:  lda spr_oam+1
        cmp #3
        bcc @no_room
        lda spr_oam
        cmp spr_low
        bcs @place
@no_room:
        lda spr_oam             ; the place was not used
        clc
        adc #4
        sta spr_oam
        bcc @nr
        inc spr_oam+1
@nr:    pla
        jmp careful_full
@place: pla
.endif
        ldy #3
        sta (spr_oam),y
        dey
        lda spr_bits
        sta (spr_oam),y
        dey
        lda spr_tile
        sta (spr_oam),y
        dey
        lda spr_ty
        sta (spr_oam),y
        ldy spr_new
.if !REV
        lda spr_oam
        clc
        adc #4
        sta spr_oam
        bcc careful_more
        inc spr_oam+1           ; page 2 is full and finished; the original went on into page 3
        lda #2
        sta oam_page
        lda phase
        cmp #3
        bne careful_full        ; (60 ticks: the others are on the other page)
        lda spr_oam+1
        cmp #4
        beq careful_full        ; page 3 full as well
.endif
careful_more:
.if REV
        tya                     ; behind this sprite: to the one before it
        sec
        sbc #8
        tay
        bcc careful_ret
        jmp careful_next
.else
        jmp careful_next
.endif
careful_ret:
        rts
careful_skip4: iny
careful_skip3: iny
        iny
careful_skip1: iny
        jmp careful_more
careful_full:
        jmp quit

; The same for a frame with empty sprites (tile $FF) between the others: they take no place. The
; last one of a stream is never empty.
holes:  lda spr_oam+1
        sta spr_ty
        ldy #0
@next:  lda (spr_rec),y
        clc
        adc spr_y
        sta (spr_oam),y
        iny
        lda (spr_rec),y
        cmp #$FF
        beq @hole
        sta (spr_oam),y
        iny
        lda (spr_rec),y
        ora (spr_pal),y
        sta (spr_oam),y
        iny
        lda (spr_rec),y
        clc
        adc spr_x
        sta (spr_oam),y
        iny
        cpy spr_end
        bne @next
        lda spr_new
        sta spr_oam
        lda spr_ty
        sta spr_oam+1
        rts
@hole:  iny
        iny
        iny
        lda spr_oam             ; (carry is set)
        sbc #4
        sta spr_oam
        bcs @next
        dec spr_oam+1
        bcc @next

; Y = 4i+1 (REV: of the reversed stream) -> X = 2 x number of the character
hud_index:
.if REV
        tya
        lsr a
        and #$FE
        sta spr_new
        lda #HUD_N4/2-2
        sec
        sbc spr_new
.else
        tya
        lsr a
        and #$FE
.endif
        tax
        rts

; Frame $FF: the score and the time. At 60, at the place where the game always has it, only the text is
; read, and empty characters take no place, as everywhere.
hud_careful:
        lda #$80
        jmp careful_as

hud:
        lda phase
        bne hud_careful
        cpx #22
        bne hud_careful
        lda spr_x
        cmp #HUD_X
        bne hud_careful
        lda spr_y
        cmp #HUD_Y
        bne hud_careful
        lda obj_attr,x
        cmp #HUD_ATTR
        bne hud_careful
        ldx spr_oam
.if REV
        beq hud_careful         ; (nothing drawn yet: the place before the first one is not in this page)
        hud_quick $0300
        stx spr_oam
        rts
hud_full:
        stx spr_oam
        jmp quit
.else
        hud_quick $0200
        stx spr_oam
        rts
hud_full:
        lda #0
        sta spr_oam
        lda #3
        sta spr_oam+1
        lda #2                  ; page 2 is full and finished
        sta oam_page
        jmp quit
.endif

; A = $FF: hide the sprites
.if !REV
; n .. 63 of page 2 (jump in at 3n)
        .align 256
hide2:
        .repeat 64, i
        sta $0200+4*i
        .endrepeat
        jmp hide2_end
.endif

; and 63-n .. 0 of page 3 (jump in at 3n)
        .align 256
hide3:
        .repeat 64, i
        sta $0300+4*(63-i)
        .endrepeat
        jmp hide3_end

.if !REV
; sprite i of page 2 -> 63-i of page 3, for i = n-1 .. 0 (jump in from copy_lo/hi)
copy:
        .repeat 64, j
        .ident(.sprintf("copy_%d", 64-j)):
        .repeat 4, b
        lda $0200+4*(63-j)+b
        sta $0300+4*j+b
        .endrepeat
        .endrepeat
copy_0:
        jmp copy_end
copy_lo:
        .repeat 65, n
        .byte <.ident(.sprintf("copy_%d", n))
        .endrepeat
copy_hi:
        .repeat 65, n
        .byte >.ident(.sprintf("copy_%d", n))
        .endrepeat
.endif

.if REV
.include "sprites_rev.inc"
.else
.include "sprites.inc"
.endif

weapon_frame: .byte $40, $4F, $36, $48      ; the others lie in the middle
weapon_dx:    .byte <-4,  0,  <-1, 0
weapon_dy:    .byte 0,   <-5, <-4, <-2

; What is violet in the arcade look: small devils, dragon, Satan. By their pictures, from $91 on: 1 = the fourth palette (list $2A)
; instead of the first (lists 0 and $21), which has the blue of the weapons and of the fire
violet_of:
        .repeat $100-$91, i
        .byte (i+$91 = $91) || (i+$91 = $92) || (i+$91 = $93) || (i+$91 = $94) || (i+$91 = $A3) || (i+$91 = $A4) || (i+$91 = $97) || (i+$91 = $99) || (i+$91 = $A7) || (i+$91 >= $D6 && i+$91 <= $D9) || (i+$91 >= $E6 && i+$91 <= $E9)
        .endrepeat
