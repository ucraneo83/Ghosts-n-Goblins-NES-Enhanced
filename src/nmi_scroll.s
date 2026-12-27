; In the NMI: the scroll position that belongs to the sprites (smooth.s). PPUCTRL gets bit 7 as
; well: the vblank flag has just been read, so the next NMI comes with the next frame.
        lda shown_x
        sta PPUSCROLL
        lda shown_y
        sta PPUSCROLL
        lda shown_ctrl
        sta PPUCTRL
