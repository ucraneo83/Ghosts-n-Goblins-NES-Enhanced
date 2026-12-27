; Only $E000-$FFFF is certain to be there when an MMC3 powers up: start here.
reset_stub:
        sei
        lda #6
        sta MMC3_SELECT         ; also makes $C000-$DFFF the second last 8 KB
        lda #2*BOOT_BANK
        sta MMC3_DATA
        jmp reset_main
irq_none:
        rti
