#!/usr/bin/env python3
"""Gestor de tareas CLI: JSON, validaciones, flock y guardado atómico.

Solo biblioteca estándar. Python 3.13 (verificado también en 3.14).
"""

import fcntl
import json
import os
import sys
import tempfile
import time
from pathlib import Path

PRIORIDADES = ("baja", "media", "alta")
AYUDA = """Uso: gestor-tareas [--archivo RUTA] <comando>
  agregar "título" [--prioridad baja|media|alta]
  listar
  editar ID ["nuevo título"] [--prioridad P]
  completar ID
  eliminar ID
  ayuda"""


class Error(Exception):
    pass


def validar_titulo(titulo):
    titulo = titulo.strip()
    if not 1 <= len(titulo) <= 200:
        raise Error("el título debe tener 1-200 caracteres")
    return titulo


def validar_prioridad(prioridad):
    if prioridad not in PRIORIDADES:
        raise Error(f"prioridad inválida: {prioridad} (baja|media|alta)")
    return prioridad


def validar_id(texto):
    try:
        ident = int(texto)
    except ValueError:
        raise Error(f"id inválido: {texto}") from None
    if ident < 1 or str(ident) != texto.strip():
        raise Error(f"id inválido: {texto}")
    return ident


def cargar(ruta):
    if not ruta.exists():
        return []
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise Error(f"archivo corrupto: {e}") from None
    if not isinstance(datos, list):
        raise Error("archivo corrupto: se esperaba una lista")
    ids = set()
    for t in datos:
        if not isinstance(t, dict) or set(t) != {"id", "titulo", "prioridad", "hecha"}:
            raise Error("archivo corrupto: tarea con campos inválidos")
        # bool es subclase de int: excluirlo explícitamente.
        if isinstance(t["id"], bool) or not isinstance(t["id"], int) or t["id"] < 1:
            raise Error("archivo corrupto: id inválido")
        if t["id"] in ids:
            raise Error("archivo corrupto: id duplicado")
        ids.add(t["id"])
        if not isinstance(t["titulo"], str) or not 1 <= len(t["titulo"].strip()) <= 200:
            raise Error("archivo corrupto: título inválido")
        if t["prioridad"] not in PRIORIDADES or not isinstance(t["hecha"], bool):
            raise Error("archivo corrupto: prioridad o estado inválido")
    return datos


def guardar(ruta, tareas):
    texto = json.dumps(tareas, ensure_ascii=False, indent=2) + "\n"
    fd, temporal = tempfile.mkstemp(dir=ruta.parent, prefix=".tareas-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporal, ruta)  # atómico: nunca queda a medias
    except BaseException:
        try:
            os.unlink(temporal)
        except OSError:
            pass
        raise


class Bloqueo:
    """flock del sistema: si el dueño muere, el núcleo lo libera solo.

    El archivo .lock queda en disco a propósito; borrarlo en uso
    crearía otro inode y rompería la exclusión. En sistemas de
    archivos de red puede no excluir entre máquinas.
    """

    def __init__(self, ruta):
        self.ruta_lock = ruta.with_suffix(".lock")
        self.archivo = None

    def __enter__(self):
        try:
            self.archivo = open(self.ruta_lock, "a+")
        except OSError as e:
            raise Error(f"no se pudo bloquear {self.ruta_lock}: {e}") from None
        limite = time.monotonic() + 5
        while True:
            try:
                fcntl.flock(self.archivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except BlockingIOError:
                if time.monotonic() >= limite:
                    self.archivo.close()
                    raise Error("otro proceso usa el archivo de tareas") from None
                time.sleep(0.02)

    def __exit__(self, *exc):
        fcntl.flock(self.archivo, fcntl.LOCK_UN)
        self.archivo.close()
        return False


def buscar(tareas, ident):
    for t in tareas:
        if t["id"] == ident:
            return t
    raise Error(f"no existe la tarea {ident}")


def separar_prioridad(args):
    """Extrae --prioridad P de args; devuelve (resto, prioridad|None)."""
    resto, prioridad, i = [], None, 0
    while i < len(args):
        if args[i] == "--prioridad":
            if prioridad is not None or i + 1 >= len(args):
                raise Error("uso: --prioridad baja|media|alta")
            prioridad = validar_prioridad(args[i + 1])
            i += 2
        else:
            resto.append(args[i])
            i += 1
    return resto, prioridad


def ejecutar(ruta, comando, args):
    if comando == "listar":
        if args:
            raise Error("listar no acepta argumentos")
        with Bloqueo(ruta):
            for t in cargar(ruta):
                marca = "x" if t["hecha"] else " "
                print(f"{t['id']} [{marca}] ({t['prioridad']}) {t['titulo']}")
        return
    if comando not in ("agregar", "editar", "completar", "eliminar"):
        raise Error(f"comando desconocido: {comando}\n{AYUDA}")
    with Bloqueo(ruta):
        tareas = cargar(ruta)
        if comando == "agregar":
            resto, prioridad = separar_prioridad(args)
            if len(resto) != 1:
                raise Error('uso: agregar "título" [--prioridad P]')
            ident = max((t["id"] for t in tareas), default=0) + 1
            tareas.append(
                {
                    "id": ident,
                    "titulo": validar_titulo(resto[0]),
                    "prioridad": prioridad or "media",
                    "hecha": False,
                }
            )
            guardar(ruta, tareas)
            print(f"Agregada tarea {ident}.")
        elif comando == "editar":
            resto, prioridad = separar_prioridad(args)
            if not 1 <= len(resto) <= 2 or (len(resto) == 1 and prioridad is None):
                raise Error('uso: editar ID ["nuevo título"] [--prioridad P]')
            tarea = buscar(tareas, validar_id(resto[0]))
            if len(resto) == 2:
                tarea["titulo"] = validar_titulo(resto[1])
            if prioridad is not None:
                tarea["prioridad"] = prioridad
            guardar(ruta, tareas)
            print(f"Editada tarea {tarea['id']}.")
        elif comando == "completar":
            if len(args) != 1:
                raise Error("uso: completar ID")
            tarea = buscar(tareas, validar_id(args[0]))
            tarea["hecha"] = True
            guardar(ruta, tareas)
            print(f"Completada tarea {tarea['id']}.")
        else:  # eliminar
            if len(args) != 1:
                raise Error("uso: eliminar ID")
            tarea = buscar(tareas, validar_id(args[0]))
            tareas.remove(tarea)
            guardar(ruta, tareas)
            print(f"Eliminada tarea {tarea['id']}.")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ruta = Path("tareas.json")
    if argv[:1] == ["--archivo"]:
        if len(argv) < 3:
            print("Error: uso: --archivo RUTA <comando>", file=sys.stderr)
            return 1
        ruta, argv = Path(argv[1]), argv[2:]
    if not argv or argv[0] == "ayuda":
        print(AYUDA)
        return 0
    try:
        ejecutar(ruta, argv[0], argv[1:])
    except Error as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
