; In the NMI: send a sprite page. Normally 2 and 3 in turn. While the sprite engine works
; oam_flip is 0, and the page it has put into oam_page is sent again.
        lda oam_page
        eor oam_flip
        sta oam_page
        sta oam_shown
        sta OAMDMA
        nop
        nop
