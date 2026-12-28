import json
import tempfile
import unittest
from pathlib import Path

import gestor_tareas as g


class TestGestor(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.ruta = Path(self.dir.name) / "tareas.json"

    def tearDown(self):
        self.dir.cleanup()

    def test_flujo_completo(self):
        g.ejecutar(self.ruta, "agregar", ["Comprar pan", "--prioridad", "alta"])
        g.ejecutar(self.ruta, "agregar", ["Revisar el disco"])
        g.ejecutar(
            self.ruta,
            "editar",
            ["2", "Revisar el informe", "--prioridad", "baja"],
        )
        g.ejecutar(self.ruta, "completar", ["1"])
        tareas = g.cargar(self.ruta)
        self.assertEqual([t["id"] for t in tareas], [1, 2])
        self.assertTrue(tareas[0]["hecha"])
        self.assertEqual(tareas[1]["prioridad"], "baja")
        g.ejecutar(self.ruta, "eliminar", ["2"])
        self.assertEqual(len(g.cargar(self.ruta)), 1)

    def test_json_corrupto_no_se_sobrescribe(self):
        self.ruta.write_text("no es json", encoding="utf-8")
        with self.assertRaises(g.Error):
            g.ejecutar(self.ruta, "agregar", ["x"])
        self.assertEqual(self.ruta.read_text(encoding="utf-8"), "no es json")

    def test_validaciones(self):
        for args in ([""], ["x" * 201], ["ok", "--prioridad", "urgente"]):
            with self.assertRaises(g.Error):
                g.ejecutar(self.ruta, "agregar", args)
        with self.assertRaises(g.Error):
            g.ejecutar(self.ruta, "editar", ["99", "x"])
        with self.assertRaises(g.Error):
            g.ejecutar(self.ruta, "completar", ["abc"])
        self.assertFalse(self.ruta.exists())

    def test_datos_invalidos_en_archivo(self):
        for datos in (
            [{"id": True, "titulo": "x", "prioridad": "media", "hecha": False}],
            [{"id": 1, "titulo": "x", "prioridad": "media", "hecha": False}] * 2,
        ):
            self.ruta.write_text(json.dumps(datos), encoding="utf-8")
            with self.assertRaises(g.Error):
                g.cargar(self.ruta)

    def test_bloqueo_huerfano_y_vivo(self):
        # Lock vacío de una versión anterior: flock lo toma al instante.
        self.ruta.with_suffix(".lock").touch()
        g.ejecutar(self.ruta, "agregar", ["recuperado"])
        # Dueño vivo: el segundo intento espera y da error claro.
        import fcntl

        with open(self.ruta.with_suffix(".lock"), "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            with self.assertRaises(g.Error):
                g.ejecutar(self.ruta, "agregar", ["bloqueado"])


if __name__ == "__main__":
    unittest.main()
