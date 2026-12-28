# Gestor de tareas Python — informe

Muestra en Python, solo biblioteca estándar, cero dependencias:
`agregar/listar/editar/completar/eliminar/ayuda`, `--archivo RUTA`
y `--prioridad baja|media|alta`. El título admite de 1 a 200
caracteres.

## Cifras y evidencia

- 221 líneas de programa y 68 de tests.
- Tests: 5/5 en Python 3.13 y 5/5 en Python 3.14.
- La misma demo produjo la misma salida en ambas versiones.
- Concurrencia: 20 procesos × 5 rondas, 21/21 tareas sin pérdida
  en todas.
- JSON corrupto: error claro y archivo intacto.
- Recuperación automática tras la muerte del proceso dueño del
  bloqueo: 0,06 s.

## Límites

- El bloqueo entre procesos usado es de Unix; Windows requeriría
  otra vía.
- En sistemas de archivos de red puede no excluir entre máquinas.
- Borrar la tarea de id mayor y agregar otra reutiliza ese id.
