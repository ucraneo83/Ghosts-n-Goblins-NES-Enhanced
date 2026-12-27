; The arcade look: colours for every section, chosen from the picture of the arcade game. In the bank of the save system.
; The tiles that go with it are in the banks 12 to 14 (tools/art.py). COLOURS in the options changes between
; this and the original.

; $26 $27 = the 32 colours of this section, into the queue for the NMI. The game asks for them every 12 frames, so fire
; and water can move by changing colours.
look_colours:
        lda save_flags          ; one step of the countdown after a save
        and #SAVED
        beq @steady
        dec save_flags
        dec save_flags
@steady:
        ldy $C2
        lda $83                 ; counts the decisions of the game
        lsr a
        lsr a
        and look_moves,y
        clc
        adc look_first,y
        sta $27
        tya
        bne @here
        lda $64                 ; the graveyard, $64 $65 = camera: from the last mountain on, the colours with blue for the water.
        cmp #<NO_MOUNTAIN       ; Before the start the camera is at $FEC0: that is not behind it either
        lda $65
        sbc #>NO_MOUNTAIN
        bmi @here
        lda #(look_water - look_table) / 32
        sta $27
@here:
        lda look_dragon,y       ; the dragon or Satan is there? Then the lines with their violet
        beq @line
        ldx #21
@who:   lda obj_flags,x
        beq @next
        lda obj_type,x
        cmp #$15                ; the dragon's head
        beq @his
        cmp #$09                ; Satan
        beq @his
@next:  dex
        bne @who
        beq @line
@his:   lda $27
        clc
        adc look_dragon,y
        sta $27
@line:                          ; x 32
        lda #0
        .repeat 3
        lsr $27
        ror a
        .endrepeat
        clc
        adc #<look_table
        sta $26
        lda $27
        adc #>look_table
        sta $27
        jmp LEEBF

; The last mountain ends at $0540, the water begins at $0680 and comes into sight at $0580
NO_MOUNTAIN = $0550

; The title and the file screen
title_colours:
        lda #<title_arcade
        ldx #>title_arcade
        ldy save_flags
        sta $26
        tya
        and #NES_LOOK
        beq @set
        lda #<$C80C             ; the original ones, always mapped
        sta $26
        ldx #>$C80C
@set:   stx $27
        jmp LEEBF

; The map; $26 $27 = the original ones
map_colours:
        lda save_flags
        and #NES_LOOK
        bne @go
        lda #<map_arcade
        sta $26
        lda #>map_arcade
        sta $27
@go:    jmp LEEBA
map_arcade:
        .byte $0F,$1A,$10,$17, $0F,$11,$10,$17, $0F,$16,$10,$17, $0F,$14,$10,$17

; PLAYER 1 READY; $26 $27 = the original ones, all red
ready_colours:
        lda save_flags
        and #NES_LOOK
        bne @go
        lda #<ready_arcade
        sta $26
        lda #>ready_arcade
        sta $27
@go:    jmp LEEBA
ready_arcade:
        .byte $0F,$2C,$2C,$2C, $0F,$2C,$2C,$2C, $0F,$2C,$2C,$2C, $0F,$2C,$2C,$2C

; The figures before a stage begins, 16 colours; $26 $27 = the original ones. $CB36 is for the intro with the demon and for the
; throne hall, $CB26 for all other stages.
intro_colours:
        ldy #<(look_table + 16)
        ldx #>(look_table + 16)
        lda $26
        cmp #$36
        bne @set
        ldy #<(look_hall + 16)
        ldx #>(look_hall + 16)
@set:   sty $26
        stx $27
        jmp ppu_queue_add

.macro colours b0, b1, b2, b3, s0, s1, s2, s3
        .dbyt $0F00|((b0)>>16), (b0)&$FFFF
        .dbyt $0F00|((b1)>>16), (b1)&$FFFF
        .dbyt $0F00|((b2)>>16), (b2)&$FFFF
        .dbyt $0F00|((b3)>>16), (b3)&$FFFF
        .dbyt $0F00|((s0)>>16), (s0)&$FFFF
        .dbyt $0F00|((s1)>>16), (s1)&$FFFF
        .dbyt $0F00|((s2)>>16), (s2)&$FFFF
        .dbyt $0F00|((s3)>>16), (s3)&$FFFF
.endmacro

; sprites: 1 lance, zombies, dragon; 2 Arthur's armour, red devil, giants; 3 skin, pots, vultures; 4 grass, arrows
.define FIGURES $162011, $32162D, $173716, $16202A
; violet: light for knights and small devils (forest and town), dark for the dragon, the demon, the final devil, the princess
.define VIOLET  $162023, $32162D, $173716, $16202A
.define DRAGON  $162004, $32162D, $173716, $16202A
.define DEVIL   $162004, $32162D, $173716, $0F2004

; section -> its first line in the table, and how many it changes between (0, 1 or 3 = one, two, four)
look_first: .byte 0, 1, 5, 6, 7, 8, 12, 13, 14, 14, 16, 24, 24, 26
look_moves: .byte 0, 3, 0, 0, 0, 3,  0,  0,  0,  0,  3,  0,  0,  0
; how many lines further the colours with the dragon or Satan are
look_dragon: .byte 0, 0, 0, 0, 0, 0, 0,  0,  1,  1,  4,  1,  1,  0
title_arcade:                   ; the menu, with red and blue for the lower half of ENHANCED; the logo: white and red with a blue shadow, in a red frame. The ending uses these colours too: violet for the princess's hair
        colours $162C11, $161130, $002800, $002500, $162004, $32162D, $173716, $16102A
look_table:
        colours $08170A, $0A1928, $2D0032, $322D0A, FIGURES     ; 0  graveyard: the stones that stop Arthur have the colour of his armour
        colours $08170A, $0A1929, $021C21, $071727, VIOLET      ; 1  forest, water
        colours $08170A, $0A1929, $02111C, $071727, VIOLET
        colours $08170A, $0A1929, $021C21, $071727, VIOLET
        colours $08170A, $0A1929, $02211C, $071727, VIOLET
        colours $08170A, $0A1929, $2D0019, $071727, VIOLET      ; 5  deep forest
        colours $2D0010, $1C2120, $021C21, $071729, FIGURES     ; 6  ice palace. The towers use the colours of the water: it stands still
        colours $2D0010, $080C10, $011121, $071727, VIOLET      ; 7  town
        colours $2D0010, $080C10, $021C21, $071727, VIOLET      ; 8  town, water
        colours $2D0010, $080C10, $02111C, $071727, VIOLET
        colours $2D0010, $080C10, $021C21, $071727, VIOLET
        colours $2D0010, $080C10, $02211C, $071727, VIOLET
        colours $2D0010, $071700, $2D0010, $2D000A, FIGURES     ; 12 hill
        colours $071700, $001027, $0C0B1C, $170027, FIGURES     ; 13 cave
        colours $071700, $001027, $0C0B1C, $170027, FIGURES     ; 14 teal cave
        colours $071700, $001027, $0C0B1C, $170027, DRAGON      ; 15 the same with the dragon
        colours $071700, $271637, $001021, $170027, FIGURES     ; 16 bridge over the fire
        colours $071700, $270637, $001021, $170027, FIGURES
        colours $071700, $271637, $001021, $170027, FIGURES
        colours $071700, $271737, $001021, $170027, FIGURES
        colours $071700, $271637, $001021, $170027, DRAGON      ; 20 the same with the dragon
        colours $071700, $270637, $001021, $170027, DRAGON
        colours $071700, $271637, $001021, $170027, DRAGON
        colours $071700, $271737, $001021, $170027, DRAGON
        colours $150010, $2D0010, $170010, $150010, FIGURES     ; 24 castle
        colours $150010, $2D0010, $170010, $150010, DRAGON      ; 25 the same with Satan or the dragon
look_hall:
        colours $001006, $002D10, $001019, $001006, DEVIL       ; 26 throne hall
look_water:
        colours $08170A, $0A1928, $010032, $322D0A, FIGURES     ; 27 end of the graveyard, water
look_end:

.segment "NEW12"
        .incbin "art0.bin"
.segment "NEW13"
        .incbin "art5.bin"
.segment "NEW14"
        .incbin "art6.bin"
.segment "NEW11"
