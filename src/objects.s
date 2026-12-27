; The task that runs all objects, once in every beat. It waits at the address of the original.
objects_task:
        lda #4
        jsr set_bank
        jsr objects_run
        lda stage_bank
        jsr set_bank
        jmp @wait
        .res 2, $FF
@wait:  jsr task_yield
        jmp objects_task
        .assert @wait = $F379, error, "objects_task has moved"
