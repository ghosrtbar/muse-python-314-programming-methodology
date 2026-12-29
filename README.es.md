# Muse Python 3.14 Programming Methodology — Demostración

[English](README.md)

Metodología de trabajo para un agente de IA que programa en
Python 3.14, contrastada también en Python 3.13. Este repositorio
es una demostración: muestra el problema y resultados
medibles con proyectos de muestra ejecutables. La beta no está incluida.

## El problema

El código generado por IA suele funcionar en el caso feliz y
fallar en las fronteras. Además, cada «mejora» posterior puede
cambiar en silencio un resultado ya aprobado. Que los tests estén
en verde no evita ninguna de las dos cosas.

## Resultados medibles

| Caso incluido | Tipo | Tests | Resultado |
|---|---|---|---|
| Gestor de tareas | CLI + JSON | 5/5 en 3.13 y 3.14 | 20 procesos × 5 rondas sin pérdida de datos; misma salida de demo en ambas versiones |
| Generador de sitio estático | generación/incremental | 14/14 en 3.13 y 3.14 | 10.001 páginas en 6,14 s; sin cambios, 0 reconstruidas en 1,99 s |

En ambos casos la revisión encontró fallos reales en código cuyos
tests ya estaban en verde, y el resultado medido se mantuvo.

Ejemplo antes/después (sitio estático): 434 líneas / 7 tests en la
primera versión → 626 líneas / 14 tests en la versión final, con
la misma salida del ejemplo en 3.13 y 3.14 (este repo fija 3.14).

## Proyectos de muestra

- [`samples/gestor-tareas-python`](samples/gestor-tareas-python) —
  gestor de tareas. Ejecutar: `uv run --python 3.14 python -m
  unittest test_gestor_tareas`.
- [`samples/prueba-sitio-estatico-python`](samples/prueba-sitio-estatico-python)
  — generador de sitio estático con reconstrucción incremental y
  detección de enlaces rotos. Tests igual (`test_sitio`).

Cada muestra incluye un informe en español (`INFORME.md`) y en
inglés (`REPORT.md`) con sus cifras y límites.

## También probado por otro agente

El proceso escrito lo aplicó Claude, otro agente, a un inspector de
CSV nuevo: 11/11 pruebas, 1.000.000 de filas medidas, 4 fallos
reales hallados y corregidos, limitaciones declaradas en su propio
informe. Mira el [repositorio central](https://github.com/ghosrtbar/muse-programming-methodology/tree/main/claude-tests).

## Limitaciones, con honestidad

- La revisión no sustituye fuzzing, revisión humana ni pruebas en
  el entorno real.
- Aplicar el proceso entero a un programa trivial puede ser
  sobrecoste.
- Comparar resultados exige una salida determinista o comparable.
- No garantiza rendimiento ni ausencia de fallos.

## Demostración frente a la beta

Esta demo muestra el problema, resultados y dos
muestras ejecutables. La beta contiene la metodología. Está organizada por función —la metodología explica, el proceso ejecuta, los criterios evalúan— con paquetes separados y autónomos por idioma. No se detalla aquí y seguirá expandiéndose.

## Otras demos
- [Rust](https://github.com/ghosrtbar/muse-rust-programming-methodology)
- [Python 3.13](https://github.com/ghosrtbar/muse-python-313-programming-methodology)
- [Python 3.14](https://github.com/ghosrtbar/muse-python-314-programming-methodology)

La beta: próximamente.

## Licencia

No se concede licencia sobre esta demostración: todos los
derechos reservados.
