# Generador de sitios estáticos en Python — informe

Muestra en Python, solo biblioteca estándar, cero dependencias.

## Uso

```bash
uv run --python 3.14 python sitio.py construir ejemplo/contenido salida
uv run --python 3.14 python sitio.py construir contenido salida --estricto
```

Convierte un subconjunto de Markdown a HTML, aplica una plantilla
opcional, detecta enlaces internos rotos y reconstruye solo lo que
cambió. Los archivos ocultos no se publican.

## Cifras

| Momento | Líneas | Tests | Resultado |
|---|---:|---:|---|
| Primera versión | 434 | 7/7 | salida del ejemplo registrada |
| Versión final | 626 | 14/14 | misma salida del ejemplo en 3.13 y 3.14 |

Escala medida con 10.001 páginas y 10.000 enlaces rotos
detectados:

- Construcción completa: 6,14 s y 58,4 MiB de memoria.
- Sin cambios: 0 páginas reconstruidas en 1,99 s.
- Cambiar el cuerpo de 1 página: 1 reconstruida en 2,31 s.
- Cambiar el título de 1 página: 201 reconstruidas en 2,43 s.
- Eliminar una sección de 200 páginas: 200 salidas eliminadas en
  2,08 s.
- Interrupción en plena escritura: ningún HTML vacío; al repetir,
  la construcción se completó.

## Límites

- Markdown es un subconjunto: sin tablas ni HTML incrustado.
- Si el registro de la construcción incremental se pierde, pueden
  quedar salidas de páginas ya eliminadas.
- Un corte de energía puede perder lo último escrito, aunque no
  deja páginas a medias.
- Los archivos ocultos no se publican, aunque alguno sea legítimo.
