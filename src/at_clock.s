; See save_hooks.s
        jsr clock_tick
        bcc LD3ED
        sta frame_count
        nop
        nop
