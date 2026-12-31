# Artículo técnico: edición base para Python 3.14 en proyectos pequeños

Edición Base 1.0.1 (2026-12-31). Licencia: gratis para usar, no es código abierto — ver `../../LICENSE.es.md`.

> Autoría y declaración: proyecto propio de ghostbar, asistido por Shadow,
> una IA Muse (Muse Spark). La edición base es gratis para usar (no es código abierto); la edición
> completa sigue en beta, no está incluida en este repositorio ni disponible
> públicamente, y no tiene fecha ni precio anunciados.

## El problema

Un agente de IA puede entregar un programa pequeño con los tests en verde y
aun así fallar con la primera entrada rara: un BOM, un monto `NaN`, una fecha
imposible o dos archivos que quieren el mismo nombre. La edición base existe
para ese tramo: proyectos pequeños, de un solo propósito y un solo usuario,
en local, con Python 3.14.

## Qué hace la base, en alto nivel

La base ordena el trabajo en construir, medir, hacer una revisión básica de
casos de entrada y entregar con límites declarados. Conserva la primera
versión con su huella para comprobar que las correcciones no rompen el
resultado ya bueno. No es un instalador ni un servicio: es un paquete de
documentos que se entrega al agente, sin cuenta ni clave API.

## Resultados medidos

| Proyecto de prueba | Verificación | Medición |
|---|---|---|
| Analizador de gastos CSV | 15/15 tests, ruff limpio | 100.000 filas en 1,2–3,8 s según corrida, 34,8 MiB trazados |
| Renombrador seguro de archivos | 16 tests, dry-run por defecto, sin sobrescribir, deshacer con diario | 10.000 archivos: dry-run 0,4 s, aplicar ~1,0 s, deshacer ~0,7 s |

La revisión básica encontró montos `NaN`/`Infinity`, montos no positivos, BOM que rompía el encabezado, categorías partidas por espacios y, en el renombrador, una sobrescritura grave por destinos duplicados. Cada corrección quedó con regresión.

## Ventajas y compensaciones

Frente a pedir código sin método, la base deja evidencia: tests, medición,
huella y límites escritos. Frente a un proceso completo, es deliberadamente
más ligera y rápida, a cambio de cubrir menos: revisión básica, no auditoría
profunda ni validación independiente. Esa compensación es el punto: para un
script local sería desproporcionado cargar todo el proceso, y para pagos o
multiusuario la base se queda corta a propósito.

## Límites

- No cubre pagos, multiusuario, tiempo real, datos sensibles, exposición
  pública ni sistemas críticos de archivos, búsqueda, mensajería o
  recuperación. Si aparece algo de eso, toca escalar de edición.
- Formato estricto, una moneda implícita y memoria según la implementación; el deshacer cubre un lote por diario. Medido hasta 100.000 filas y 10.000 archivos; no se promete escala mayor.
- Los resultados son de estos proyectos y esta máquina; no hay promesa de
  resultado para otro proyecto.
- No se promete soporte individual ni plazos de corrección. Las mejoras
  llegan desde el feedback de quienes la prueban, por GitHub Issues, sin
  datos personales ni credenciales.

## Uso

La base se puede descargar y usar en proyectos propios, incluso comerciales,
y copiar o adaptar para uso propio, sin vender ni redistribuir el paquete en
sí ni presentarlo como obra propia, y sin garantía. La edición completa, en
beta, queda fuera de estos términos.

## Conclusión

La base no promete que el agente acierte siempre; promete algo comprobable:
que el resultado se mide, que los bordes obvios se revisan aunque los tests
pasen y que lo no comprobado se declara. En las pruebas, eso bastó para
encontrar y corregir fallos reales antes de entregar.
