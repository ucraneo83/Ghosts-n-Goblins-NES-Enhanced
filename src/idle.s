; The scheduler. The addresses of sched_done and of the waiting loop are those of the original.
sched_next:
        jmp next_task
        .res 21, $FF
sched_done:
        ldx #$FF
        txs
        jsr tick_done
        nop
sched_idle:
        lda vblanks
        cmp tick_len
        bcc sched_idle
        jmp tick_start
        .res 4, $FF
        .assert sched_done = $C395 .and sched_idle = $C39C, error, "the scheduler has moved"
