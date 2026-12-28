import tempfile
import unittest
from pathlib import Path

import sitio


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.origen = Path(self.tmp.name) / "contenido"
        self.destino = Path(self.tmp.name) / "salida"
        self.origen.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def escribir(self, rel, texto):
        ruta = self.origen / rel
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")


class TestSitio(Base):
    def test_markdown_y_escape(self):
        html, anclas = sitio.markdown_html(
            "# Hola *mundo*\n\nTexto **fuerte** y `a<b` <script>x</script>\n\n- uno\n- dos\n"
        )
        self.assertIn('<h1 id="hola-mundo">', html)
        self.assertIn("<strong>fuerte</strong>", html)
        self.assertIn("<code>a&lt;b</code>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertEqual(anclas, ["hola-mundo"])

    def test_construir_indice_y_enlaces(self):
        self.escribir(
            "index.md", "# Inicio\n\nVer [guía](guia/intro.md) y [mal](no.md).\n"
        )
        self.escribir("guia/intro.md", "# Intro\n\n[volver](../index.md#inicio)\n")
        r = sitio.construir(self.origen, self.destino)
        self.assertEqual(r["paginas"], 2)
        self.assertEqual(r["enlaces_rotos"], ["index.md -> no.md"])
        indice = (self.destino / "index.html").read_text(encoding="utf-8")
        self.assertIn("guia/intro.html", indice)
        self.assertIn("Intro", indice)

    def test_incremental_modificar_y_eliminar(self):
        self.escribir("a.md", "# A\n")
        self.escribir("b.md", "# B\n")
        sitio.construir(self.origen, self.destino)
        r = sitio.construir(self.origen, self.destino)
        self.assertEqual((r["reconstruidas"], r["omitidas"]), (0, 3))
        self.escribir("a.md", "# A cambiado\n")
        r = sitio.construir(self.origen, self.destino)
        self.assertEqual(r["reconstruidas"], 2)  # a + índice generado
        (self.origen / "b.md").unlink()
        r = sitio.construir(self.origen, self.destino)
        self.assertEqual(r["eliminados"], 1)
        self.assertFalse((self.destino / "b.html").exists())

    def test_plantilla_y_recurso(self):
        self.escribir("_plantilla.html", "<title>{{titulo}}</title>{{contenido}}")
        self.escribir("a.md", "# Hola\n")
        self.escribir("estilo.css", "body{}")
        sitio.construir(self.origen, self.destino)
        self.assertIn("<title>Hola</title>", (self.destino / "a.html").read_text())
        self.assertEqual((self.destino / "estilo.css").read_text(), "body{}")
        self.escribir("_plantilla.html", "<title>{{titulo}}!</title>{{contenido}}")
        r = sitio.construir(self.origen, self.destino)
        self.assertGreaterEqual(r["reconstruidas"], 1)
        self.assertIn("Hola!", (self.destino / "a.html").read_text())

    def test_manifiesto_corrupto_reconstruye(self):
        self.escribir("a.md", "# A\n")
        sitio.construir(self.origen, self.destino)
        (self.destino / sitio.MANIFIESTO).write_text("no json", encoding="utf-8")
        r = sitio.construir(self.origen, self.destino)
        self.assertEqual(r["reconstruidas"], 2)

    def test_origen_destino_contenidos(self):
        with self.assertRaises(sitio.ErrorSitio):
            sitio.construir(self.origen, self.origen / "salida")

    def test_estricto_falla_con_rotos(self):
        self.escribir("a.md", "# A\n\n[x](falta.md)\n")
        with self.assertRaises(sitio.ErrorSitio):
            sitio.construir(self.origen, self.destino, estricto=True)


if __name__ == "__main__":
    unittest.main()


class TestAuditoria(Base):
    def test_indice_seccion_se_actualiza(self):
        self.escribir("_plantilla.html", "{{indice}}{{contenido}}")
        self.escribir("a.md", "# A\n")
        self.escribir("b.md", "# B\n")
        sitio.construir(self.origen, self.destino)
        self.escribir("b.md", "# B nueva\n")
        sitio.construir(self.origen, self.destino)
        self.assertIn("B nueva", (self.destino / "a.html").read_text())

    def test_colision_y_ocultos(self):
        self.escribir("a.md", "# A\n")
        self.escribir("a.html", "recurso")
        with self.assertRaises(sitio.ErrorSitio):
            sitio.construir(self.origen, self.destino)
        (self.origen / "a.html").unlink()
        self.escribir(".env", "SECRETO=1")
        self.escribir(".git/config", "x")
        sitio.construir(self.origen, self.destino)
        self.assertFalse((self.destino / ".env").exists())
        self.assertFalse((self.destino / ".git").exists())

    def test_salida_manipulada_se_reconstruye(self):
        self.escribir("a.md", "# A\n")
        sitio.construir(self.origen, self.destino)
        (self.destino / "a.html").write_text("MANIPULADO")
        r = sitio.construir(self.origen, self.destino)
        self.assertGreaterEqual(r["reconstruidas"], 1)
        self.assertNotIn("MANIPULADO", (self.destino / "a.html").read_text())

    def test_esquema_peligroso_e_inyeccion_plantilla(self):
        self.escribir("a.md", "# {{contenido}}\n\n[x](javascript:alert(1)) CUERPO\n")
        sitio.construir(self.origen, self.destino)
        html = (self.destino / "a.html").read_text()
        self.assertNotIn("javascript:", html)
        self.assertIn("<title>{{contenido}}</title>", html)

    def test_enlaces_fragmento_y_codificados(self):
        self.escribir(
            "a.md", "# Sección Uno\n\n[yo](#seccion-uno) [b](mi%20pagina.md)\n"
        )
        self.escribir("mi pagina.md", "# B\n")
        r = sitio.construir(self.origen, self.destino)
        self.assertEqual(r["enlaces_rotos"], [])

    def test_symlink_padre_destino_rechazado(self):
        self.escribir("sub/a.md", "# A\n")
        fuera = Path(self.tmp.name) / "fuera"
        fuera.mkdir()
        self.destino.mkdir()
        (self.destino / "sub").symlink_to(fuera, target_is_directory=True)
        with self.assertRaises(sitio.ErrorSitio):
            sitio.construir(self.origen, self.destino)
        self.assertFalse((fuera / "a.html").exists())

    def test_estricto_no_escribe(self):
        self.escribir("a.md", "# A\n\n[x](falta.md)\n")
        with self.assertRaises(sitio.ErrorSitio):
            sitio.construir(self.origen, self.destino, estricto=True)
        self.assertFalse((self.destino / "a.html").exists())
