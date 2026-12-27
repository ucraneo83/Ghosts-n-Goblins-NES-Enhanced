; At the end of the NMI. PPUCTRL has its final value already (nmi_scroll.s).
LC267:  lda ppuctrl_copy        ; (the original jumps here)
        ora #$80
        sta ppuctrl_copy
        nop
        nop
        nop
