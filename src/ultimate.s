; The enhanced game: the original, disassembled from your ROM into build/ult, with our source.
.setcpu "6502"
.include "ram.inc"
.include "defs.inc"

.segment "HEADER"               ; NES 2.0: mapper 4, 256 KB PRG, 8 KB battery RAM, 8 KB CHR RAM
        .byte "NES", $1A, 256/16, 0, $43, $08, 0, 0, $70, $07, 0, 0, 0, 0

.include "bank0.s"
.include "bank1.s"
.include "bank2.s"
.include "bank3.s"
.include "bank4.s"
.include "bank5.s"
.include "bank6.s"
.import draw_sprites, draw_forwards, draw_backwards       ; engine.s
.import save_go                                           ; save.s
.export task_yield, ppu_queue_add, LF171, LF17A, LCA2E, LCC86, LEEBF, LEEBA
.include "arthur.s"
.include "smooth.s"
.include "reset.s"
.include "bank7.s"
