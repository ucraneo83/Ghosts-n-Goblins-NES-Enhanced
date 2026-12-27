; The task that draws the sprites, once in every tick. It waits at the same address as in the
; original ($F361), so that a test can put the state of the original into this ROM.
sprite_task:
        jsr draw_task
        lda stage_bank
        jsr set_bank
        jmp @wait
        .res 7, $FF
@wait:  jsr task_yield
        jmp sprite_task
        .assert @wait = $F361, error, "sprite_task has moved"
