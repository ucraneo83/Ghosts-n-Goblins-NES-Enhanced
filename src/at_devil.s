; The palette list for each frame of the final devil: $DA to $DD get $10 to $13, $EA to $ED get $14 to $17, as in the original,
; only shorter. See devil_look in fixed2.s
B4_BE66:
        lda obj_frame,x
        cmp #$E0
        and #$0F
        bcc @low
        adc #3                  ; (and 1)
@low:   adc #6
        jmp devil_look
