# Python task manager — report

Python sample, standard library only, zero dependencies:
`agregar/listar/editar/completar/eliminar/ayuda`, `--archivo RUTA`
and `--prioridad baja|media|alta`. The title accepts from 1 to 200
characters.

## Figures and evidence

- 221 lines of program and 68 of tests.
- Tests: 5/5 on Python 3.13 and 5/5 on Python 3.14.
- The same demo produced the same output on both versions.
- Concurrency: 20 processes × 5 rounds, 21/21 tasks with no loss
  in all of them.
- Corrupt JSON: clear error and file intact.
- Automatic recovery after the death of the process owning the
  lock: 0.06 s.

## Limits

- The inter-process lock used is Unix; Windows would require
  another route.
- On network filesystems it may not exclude between machines.
- Deleting the task with the highest id and adding another reuses
  that id.
