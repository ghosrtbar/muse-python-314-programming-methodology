#!/usr/bin/env python3
"""Generador de sitios estáticos: Markdown → HTML, solo std.

Plantilla `_plantilla.html` con {{titulo}}/{{contenido}}/{{indice}}
(el índice de la plantilla es el de la sección, mismo directorio;
la página índice lista todo el sitio). Enlaces internos rotos
detectados y compilación incremental por huella de contenido:
manifiesto v2 en el destino con clave de entrada, huella de salida
y anclas; escritura atómica. Los ocultos (.env, .git…) no se
publican y los symlinks del origen se omiten con aviso.
"""

import argparse
import hashlib
import html
import json
import os
import re
import sys
import tempfile
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote

PLANTILLA_DEFECTO = """<!DOCTYPE html>
<html lang="es">
<head><meta charset="utf-8"><title>{{titulo}}</title></head>
<body>
{{contenido}}
</body>
</html>
"""
MANIFIESTO = ".manifiesto.json"
MAX_PAGINA = 5 * 1024 * 1024
MAX_PLANTILLA = 1024 * 1024
# Texto y destino acotados: sin tope, "[a]("*n es cuadrático.
ENLACE = re.compile(
    r"(!?)\[([^\]]{0,500})\]\(((?:[^()\s]|\([^()\s]{0,200}\)){1,2048})"
    r"(?:\s+\"[^\"]{0,500}\")?\)"
)
CODIGO = re.compile(r"`([^`]{1,10000})`")
MARCADOR = re.compile(r"\{\{\s*(\w+)\s*\}\}")
ESQUEMA = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):")
ESQUEMAS_OK = {"http", "https", "mailto", "tel"}


class ErrorSitio(Exception):
    pass


def huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def huella_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def slug(texto: str) -> str:
    sin_acentos = unicodedata.normalize("NFKD", texto)
    ascii_ = "".join(c for c in sin_acentos if not unicodedata.combining(c))
    limpio = re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")
    return limpio or "seccion"


def texto_plano(md: str) -> str:
    md = ENLACE.sub(lambda m: m.group(2), md)
    return re.sub(r"[*`]", "", md).strip()


def destino_seguro(destino: str) -> bool:
    limpio = re.sub(r"[\x00-\x20]", "", destino)
    m = ESQUEMA.match(limpio)
    return not m or m.group(1).lower() in ESQUEMAS_OK


def reescribir_destino(destino: str) -> str:
    ruta, sep, resto = destino.partition("#")
    base, qsep, query = ruta.partition("?")
    if base.lower().endswith(".md"):
        base = base[:-3] + ".html"
    elif base.lower().endswith(".md/"):
        base = base[:-4] + ".html"
    return base + (qsep + query if qsep else "") + (sep + resto if sep else "")


def en_linea(texto: str) -> str:
    """Markdown en línea: código, enlaces, negrita, cursiva. Escapa HTML."""
    partes, pos = [], 0
    for m in CODIGO.finditer(texto):
        partes.append(_enlaces(texto[pos : m.start()]))
        partes.append(f"<code>{html.escape(m.group(1))}</code>")
        pos = m.end()
    partes.append(_enlaces(texto[pos:]))
    return "".join(partes)


def _enlaces(texto: str) -> str:
    partes, pos = [], 0
    for m in ENLACE.finditer(texto):
        partes.append(_enfasis(texto[pos : m.start()]))
        crudo = m.group(3)
        if not destino_seguro(crudo):
            # Esquema peligroso (javascript:, data:…): solo el texto.
            partes.append(_enfasis(m.group(2)))
        elif m.group(1):
            destino = html.escape(reescribir_destino(crudo), quote=True)
            alt = html.escape(m.group(2), quote=True)
            partes.append(f'<img src="{destino}" alt="{alt}">')
        else:
            destino = html.escape(reescribir_destino(crudo), quote=True)
            partes.append(f'<a href="{destino}">{_enfasis(m.group(2))}</a>')
        pos = m.end()
    partes.append(_enfasis(texto[pos:]))
    return "".join(partes)


def _enfasis(texto: str) -> str:
    texto = html.escape(texto)
    texto = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", texto)
    return re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", texto)


def titulo_de(texto: str, ruta: Path) -> str:
    for linea in texto.splitlines():
        if linea.startswith("# "):
            return texto_plano(linea[2:]) or ruta.stem
    return ruta.stem.replace("-", " ").replace("_", " ")


def markdown_html(texto: str) -> tuple[str, list[str]]:
    """Convierte el subconjunto Markdown; devuelve (html, anclas)."""
    salida: list[str] = []
    anclas: list[str] = []
    conteo: dict[str, int] = {}
    lineas = texto.splitlines()
    i = 0
    parrafo: list[str] = []

    def cerrar_parrafo() -> None:
        if parrafo:
            salida.append(f"<p>{en_linea(' '.join(parrafo))}</p>")
            parrafo.clear()

    while i < len(lineas):
        linea = lineas[i]
        if linea.startswith("```"):
            cerrar_parrafo()
            bloque = []
            i += 1
            while i < len(lineas) and not lineas[i].startswith("```"):
                bloque.append(lineas[i])
                i += 1
            salida.append(
                f"<pre><code>{html.escape(chr(10).join(bloque))}</code></pre>"
            )
        elif re.match(r"#{1,6} ", linea):
            cerrar_parrafo()
            nivel = len(linea) - len(linea.lstrip("#"))
            contenido = linea[nivel + 1 :].strip()
            base = slug(texto_plano(contenido))
            conteo[base] = conteo.get(base, 0) + 1
            ancla = base if conteo[base] == 1 else f"{base}-{conteo[base]}"
            anclas.append(ancla)
            salida.append(f'<h{nivel} id="{ancla}">{en_linea(contenido)}</h{nivel}>')
        elif re.fullmatch(r"\s*(-{3,}|\*{3,})\s*", linea):
            cerrar_parrafo()
            salida.append("<hr>")
        elif re.match(r"\s*[-*] ", linea) or re.match(r"\s*\d+\. ", linea):
            cerrar_parrafo()
            ordenada = bool(re.match(r"\s*\d+\. ", linea))
            patron = r"\s*\d+\. " if ordenada else r"\s*[-*] "
            items = []
            while i < len(lineas) and re.match(patron, lineas[i]):
                items.append(re.sub(patron, "", lineas[i], count=1))
                i += 1
            i -= 1
            etiqueta = "ol" if ordenada else "ul"
            lis = "".join(f"<li>{en_linea(x)}</li>" for x in items)
            salida.append(f"<{etiqueta}>{lis}</{etiqueta}>")
        elif linea.startswith("> "):
            cerrar_parrafo()
            salida.append(f"<blockquote>{en_linea(linea[2:])}</blockquote>")
        elif not linea.strip():
            cerrar_parrafo()
        else:
            parrafo.append(linea.strip())
        i += 1
    cerrar_parrafo()
    return "\n".join(salida), anclas


def enlaces_de(texto: str) -> list[str]:
    """Destinos fuera de código; un fence sin cerrar llega al final."""
    sin_bloques = re.sub(r"```.*?(?:```|\Z)", "", texto, flags=re.DOTALL)
    return [m.group(3) for m in ENLACE.finditer(CODIGO.sub("", sin_bloques))]


@contextmanager
def _salida_atomica(ruta: Path, modo: int):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, temporal = tempfile.mkstemp(dir=ruta.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as f:
            yield f
        os.chmod(temporal, modo)
        os.replace(temporal, ruta)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise


def escribir_atomico(ruta: Path, datos: bytes, modo: int = 0o644) -> None:
    with _salida_atomica(ruta, modo) as f:
        f.write(datos)


def copiar_atomico(origen: Path, ruta: Path, modo: int) -> None:
    with _salida_atomica(ruta, modo) as salida, origen.open("rb") as entrada:
        for bloque in iter(lambda: entrada.read(1024 * 1024), b""):
            salida.write(bloque)


def leer_manifiesto(destino: Path) -> dict:
    ruta = destino / MANIFIESTO
    if ruta.is_dir():
        raise ErrorSitio(f"el manifiesto es un directorio: {ruta}")
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(datos, dict) or not isinstance(datos.get("archivos"), dict):
        return {}
    # Solo entradas v2 bien formadas; lo demás se reconstruye.
    return {
        rel: v
        for rel, v in datos["archivos"].items()
        if isinstance(rel, str)
        and isinstance(v, dict)
        and isinstance(v.get("clave"), str)
        and isinstance(v.get("salida"), str)
    }


def descubrir(origen: Path) -> tuple[list[Path], list[Path], list[str]]:
    paginas, recursos, avisos = [], [], []
    for ruta in sorted(origen.rglob("*")):
        rel = ruta.relative_to(origen)
        if any(parte.startswith(".") for parte in rel.parts):
            continue  # ocultos (.env, .git…) nunca se publican
        if ruta.is_symlink():
            avisos.append(f"symlink omitido: {rel.as_posix()}")
            continue
        if not ruta.is_file():
            continue
        try:
            rel.as_posix().encode("utf-8")
        except UnicodeEncodeError:
            raise ErrorSitio(f"nombre no UTF-8: {rel.as_posix()!r}") from None
        if ruta.name == "_plantilla.html" and ruta.parent == origen:
            continue
        (paginas if ruta.suffix.lower() == ".md" else recursos).append(ruta)
    return paginas, recursos, avisos


def indice_html(paginas: list[tuple[str, str]]) -> str:
    items = "".join(
        f'<li><a href="{html.escape(rel, quote=True)}">{html.escape(t)}</a></li>'
        for rel, t in paginas
    )
    return f"<nav><ul>{items}</ul></nav>"


def aplicar_plantilla(plantilla: str, titulo: str, contenido: str, indice: str) -> str:
    valores = {
        "titulo": html.escape(titulo),
        "contenido": contenido,
        "indice": indice,
    }
    desconocidos = set(MARCADOR.findall(plantilla)) - set(valores)
    if desconocidos:
        raise ErrorSitio(
            f"marcadores desconocidos en la plantilla: {sorted(desconocidos)}"
        )
    # Una sola pasada: un título «{{contenido}}» no se expande.
    return MARCADOR.sub(lambda m: valores[m.group(1)], plantilla)


def comprobar_enlaces(
    textos: dict[str, str],
    anclas: dict[str, list[str]],
    existentes: set[str],
) -> list[str]:
    rotos = []
    for rel, texto in sorted(textos.items()):
        salida_rel = rel[:-3] + ".html"
        for destino in enlaces_de(texto):
            limpio = re.sub(r"[\x00-\x20]", "", destino)
            if limpio.startswith("//") or ESQUEMA.match(limpio):
                continue  # externo; el esquema peligroso ya no se emite
            ruta, _, ancla = destino.partition("#")
            ruta = unquote(ruta.partition("?")[0])
            if not ruta:
                objetivo = salida_rel
            elif ruta.startswith("/"):
                objetivo = os.path.normpath(ruta.lstrip("/")).replace(os.sep, "/")
            else:
                objetivo = os.path.normpath(Path(salida_rel).parent / ruta).replace(
                    os.sep, "/"
                )
            if objetivo == ".":
                objetivo = "index.html"
            if objetivo.lower().endswith(".md"):
                objetivo = objetivo[:-3] + ".html"
            elif objetivo.lower().endswith(".md/"):
                objetivo = objetivo[:-4] + ".html"
            elif objetivo.rstrip("/") + "/index.html" in existentes:
                objetivo = objetivo.rstrip("/") + "/index.html"
            if objetivo.startswith("../") or objetivo not in existentes:
                rotos.append(f"{rel} -> {destino}")
            elif (
                ancla and objetivo in anclas and unquote(ancla) not in anclas[objetivo]
            ):
                rotos.append(f"{rel} -> {destino} (ancla inexistente)")
    return rotos


def _componente_symlink(destino: Path, rel: str) -> bool:
    actual = destino
    for parte in Path(rel).parts[:-1]:
        actual = actual / parte
        if actual.is_symlink():
            return True
    return False


def _preflight(destino: Path, salidas: list[str]) -> None:
    for rel in salidas:
        if _componente_symlink(destino, rel):
            raise ErrorSitio(f"directorio symlink en el destino: {rel}")
        actual = destino
        for parte in Path(rel).parts[:-1]:
            actual = actual / parte
            if actual.exists() and not actual.is_dir():
                raise ErrorSitio(f"un archivo bloquea el directorio: {rel}")
        if (destino / rel).is_dir():
            raise ErrorSitio(f"la salida es un directorio: {rel}")


def _limpiar_temporales(destino: Path) -> None:
    for ruta in destino.rglob(".tmp-*"):
        if ruta.is_file() and not ruta.is_symlink():
            ruta.unlink(missing_ok=True)


def construir(origen: Path, destino: Path, estricto: bool = False) -> dict:
    origen, destino = origen.resolve(), destino.resolve()
    if not origen.is_dir():
        raise ErrorSitio(f"el origen no es un directorio: {origen}")
    if origen == destino or origen in destino.parents or destino in origen.parents:
        raise ErrorSitio("origen y destino no pueden contenerse ni coincidir")

    avisos: list[str] = []
    ruta_plantilla = origen / "_plantilla.html"
    if ruta_plantilla.is_file() and not ruta_plantilla.is_symlink():
        if ruta_plantilla.stat().st_size > MAX_PLANTILLA:
            raise ErrorSitio("la plantilla supera 1 MiB")
        try:
            plantilla = ruta_plantilla.read_bytes().decode("utf-8-sig")
        except UnicodeDecodeError as e:
            raise ErrorSitio(f"plantilla no UTF-8: {e}") from e
    else:
        if ruta_plantilla.exists() or ruta_plantilla.is_symlink():
            avisos.append("plantilla no usable, se usa la de defecto")
        plantilla = PLANTILLA_DEFECTO
    # Validar marcadores antes de escribir nada.
    aplicar_plantilla(plantilla, "", "", "")
    usa_indice = "indice" in MARCADOR.findall(plantilla)
    huella_plantilla = huella(plantilla.encode())

    paginas, recursos, avisos_descubrir = descubrir(origen)
    avisos += avisos_descubrir
    textos: dict[str, str] = {}
    titulos: dict[str, str] = {}
    huellas: dict[str, str] = {}
    for ruta in paginas:
        rel = ruta.relative_to(origen).as_posix()
        if ruta.stat().st_size > MAX_PAGINA:
            raise ErrorSitio(f"página mayor de 5 MiB: {rel}")
        datos = ruta.read_bytes()
        try:
            texto = datos.decode("utf-8-sig")
        except UnicodeDecodeError as e:
            raise ErrorSitio(f"página no UTF-8: {rel}: {e}") from e
        textos[rel] = texto
        titulos[rel] = titulo_de(texto, ruta)
        huellas[rel] = huella(datos)

    def es_indice_raiz(rel: str) -> bool:
        return "/" not in rel and Path(rel).stem.lower() == "index"

    indice_raiz = next((r for r in textos if es_indice_raiz(r)), None)
    lista_global = sorted(
        (rel[:-3] + ".html", titulos[rel]) for rel in textos if rel != indice_raiz
    )
    huella_global = huella(json.dumps(lista_global, ensure_ascii=False).encode())
    # Índice de sección: hermanas del mismo directorio (escala).
    secciones: dict[str, list[tuple[str, str]]] = {}
    for rel in textos:
        directorio = str(Path(rel).parent)
        secciones.setdefault(directorio, []).append(
            (Path(rel).stem + ".html", titulos[rel])
        )
    for lista in secciones.values():
        lista.sort()
    huellas_seccion = {
        d: huella(json.dumps(l, ensure_ascii=False).encode())
        for d, l in secciones.items()
    }

    # Plan completo y colisiones antes de escribir.
    plan: dict[str, dict] = {}

    def registrar(salida_rel: str, entrada: dict) -> None:
        clave = salida_rel.lower()
        if clave in plan or clave == MANIFIESTO:
            raise ErrorSitio(f"colisión de salida: {salida_rel}")
        plan[clave] = {"rel": salida_rel, **entrada}

    for rel in sorted(textos):
        salida_rel = rel[:-3] + ".html"
        if es_indice_raiz(rel):
            salida_rel = "index.html"
        extra = huella_global if rel == indice_raiz else ""
        if usa_indice:
            extra += huellas_seccion[str(Path(rel).parent)]
        clave = huella(f"{huellas[rel]}:{huella_plantilla}:{extra}".encode())
        registrar(salida_rel, {"tipo": "pagina", "fuente": rel, "clave": clave})
    if indice_raiz is None:
        clave = huella(f"indice:{huella_global}:{huella_plantilla}".encode())
        registrar("index.html", {"tipo": "indice", "fuente": None, "clave": clave})
    for ruta in recursos:
        rel = ruta.relative_to(origen).as_posix()
        registrar(
            rel,
            {"tipo": "recurso", "fuente": rel, "clave": huella_archivo(ruta)},
        )

    destino.mkdir(parents=True, exist_ok=True)
    antes = leer_manifiesto(destino)
    _preflight(destino, [e["rel"] for e in plan.values()])

    # Anclas: de la caché del manifiesto si la entrada no cambió.
    anclas: dict[str, list[str]] = {}
    contenidos: dict[str, str] = {}
    for entrada in plan.values():
        if entrada["tipo"] != "pagina":
            continue
        rel, salida_rel = entrada["fuente"], entrada["rel"]
        previo = antes.get(salida_rel, {})
        if previo.get("clave") == entrada["clave"] and isinstance(
            previo.get("anclas"), list
        ):
            anclas[salida_rel] = [a for a in previo["anclas"] if isinstance(a, str)]
        else:
            contenido, anclas[salida_rel] = markdown_html(textos[rel])
            contenidos[rel] = contenido
    existentes = {e["rel"] for e in plan.values()}
    rotos = comprobar_enlaces(textos, anclas, existentes)
    if estricto and rotos:
        raise ErrorSitio(f"{len(rotos)} enlaces rotos; no se escribió nada")

    _limpiar_temporales(destino)
    ahora: dict[str, dict] = {}
    reconstruidas = omitidas = copiados = 0
    for entrada in plan.values():
        salida_rel, clave = entrada["rel"], entrada["clave"]
        salida = destino / salida_rel
        previo = antes.get(salida_rel, {})
        intacta = False
        if (
            previo.get("clave") == clave
            and salida.is_file()
            and not salida.is_symlink()
        ):
            estado = salida.stat()
            # Vía rápida tamaño+mtime; si difieren, manda la huella.
            intacta = (
                estado.st_size == previo.get("tamano")
                and estado.st_mtime_ns == previo.get("mtime_ns")
            ) or huella_archivo(salida) == previo.get("salida")
        if intacta:
            omitidas += 1
            estado = salida.stat()
            ahora[salida_rel] = {
                "clave": clave,
                "salida": previo["salida"],
                "tamano": estado.st_size,
                "mtime_ns": estado.st_mtime_ns,
                **({"anclas": anclas[salida_rel]} if salida_rel in anclas else {}),
            }
            continue
        if entrada["tipo"] == "recurso":
            fuente = origen / entrada["fuente"]
            modo = fuente.stat().st_mode & 0o777
            copiar_atomico(fuente, salida, modo)
            copiados += 1
            huella_salida = clave  # copia idéntica a la fuente
        else:
            if entrada["tipo"] == "indice":
                titulo, contenido = "Índice", indice_html(lista_global)
                indice = indice_html(secciones.get(".", []))
            else:
                rel = entrada["fuente"]
                titulo = titulos[rel]
                if rel not in contenidos:
                    contenidos[rel], anclas[salida_rel] = markdown_html(textos[rel])
                contenido = contenidos[rel]
                if rel == indice_raiz:
                    contenido = contenido + "\n" + indice_html(lista_global)
                indice = indice_html(secciones[str(Path(rel).parent)])
            pagina = aplicar_plantilla(plantilla, titulo, contenido, indice)
            datos = pagina.encode()
            escribir_atomico(salida, datos)
            reconstruidas += 1
            huella_salida = huella(datos)
        estado = salida.stat()
        ahora[salida_rel] = {
            "clave": clave,
            "salida": huella_salida,
            "tamano": estado.st_size,
            "mtime_ns": estado.st_mtime_ns,
            **({"anclas": anclas[salida_rel]} if salida_rel in anclas else {}),
        }

    eliminados = 0
    for rel, previo in antes.items():
        if rel in ahora or not _ruta_segura(rel):
            continue
        objetivo = destino / rel
        # Solo se borra lo que sigue siendo exactamente lo generado:
        # un manifiesto manipulado no borra archivos ajenos.
        if (
            objetivo.is_file()
            and not objetivo.is_symlink()
            and not _componente_symlink(destino, rel)
            and huella_archivo(objetivo) == previo.get("salida")
        ):
            objetivo.unlink()
            eliminados += 1
            _podar_vacios(objetivo.parent, destino)

    nuevo = {"version": 2, "archivos": ahora}
    escribir_atomico(
        destino / MANIFIESTO,
        (
            json.dumps(nuevo, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
        ).encode(),
    )
    return {
        "paginas": len(textos),
        "reconstruidas": reconstruidas,
        "omitidas": omitidas,
        "recursos_copiados": copiados,
        "eliminados": eliminados,
        "enlaces_rotos": rotos,
        "avisos": avisos,
    }


def _ruta_segura(rel: str) -> bool:
    return (
        bool(rel)
        and not rel.startswith(("/", "../"))
        and "/../" not in rel
        and rel != MANIFIESTO
    )


def _podar_vacios(directorio: Path, raiz: Path) -> None:
    while directorio != raiz and raiz in directorio.parents:
        if directorio.is_symlink():
            return
        try:
            directorio.rmdir()
        except OSError:
            return
        directorio = directorio.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generador de sitios estáticos")
    sub = parser.add_subparsers(dest="comando", required=True)
    b = sub.add_parser("construir", help="Markdown → HTML incremental")
    b.add_argument("origen")
    b.add_argument("destino")
    b.add_argument("--estricto", action="store_true", help="falla si hay enlaces rotos")
    args = parser.parse_args(argv)
    try:
        r = construir(Path(args.origen), Path(args.destino), args.estricto)
    except (ErrorSitio, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(
        f"Páginas: {r['paginas']} · reconstruidas: {r['reconstruidas']} · "
        f"omitidas: {r['omitidas']} · recursos: {r['recursos_copiados']} · "
        f"eliminados: {r['eliminados']}"
    )
    for aviso in r["avisos"]:
        print(f"Aviso: {aviso}")
    for roto in r["enlaces_rotos"]:
        print(f"Enlace roto: {roto}")
    print(f"Enlaces rotos: {len(r['enlaces_rotos'])}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(1)
