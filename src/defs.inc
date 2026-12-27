; Board and constants. RAM names come from tools/symbols.txt (ram.inc).
MMC3_SELECT = $8000     ; which bank register; bits 6 and 7 stay 0
MMC3_DATA   = $8001
MMC3_MIRROR = $A000     ; 0 = vertical
MMC3_WRAM   = $A001     ; $80 = on, writable; 0 = off, as during the game (see reset.s)
MMC3_IRQOFF = $E000
APU_DMC     = $4010
APU_FRAME   = $4017

; 16 KB banks: 0-6 as in the original, 7-14 ours, the last one is always at $C000
BOOT_BANK   = 7
SPRITE_BANK = 8
ARTHUR_BANK = 9
REV_BANK    = 10
SAVE_BANK   = 11

; save_call: what to do (save_go in save.s)
EASY        = $10       ; save_flags: difficulty EASY (save_hooks.s, fixed2.s, save.s, files.s)

SV_BOOT     = 0         ; look for files, read options and high score
SV_AUTO     = 1         ; a new section, in the middle of play: the file only
SV_OVER     = 2         ; game over
SV_FILES    = 3         ; the file screen. X: 0 back, 1 new game, 2 loaded
SV_NEWEST   = 4         ; load the file saved last
SV_SCORE    = 5         ; the score of the loaded file
SV_STAGE    = 6         ; a new stage: the file and the high score
SV_COLOURS  = 7         ; the colours of this section, arcade look (look.s)
SV_TITLE    = 8         ; the colours of the title and the file screen
SV_MAP      = 9         ; the colours of the map
SV_READY    = 10        ; the colours of PLAYER 1 READY
SV_INTRO    = 11        ; the colours of the figures in the intro and before a stage

; Drawing between two places: lag_table (fixed2.s), index = one of these + step + FAR
FAR            = 15     ; a longer way in 3 frames is no movement but a jump
LAG_THIRD      = 0
LAG_TWO_THIRDS = 32
LAG_NONE       = 64
