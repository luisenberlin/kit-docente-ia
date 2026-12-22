"""Pruebas del kit. Ejecutar: python3 -m unittest discover tests  (necesita node, python-docx y soffice)."""
import copy, json, os, re, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EJEMPLO = ROOT / "skills/crear-examen/assets/ejemplo/examen.json"
GENERADOR = ROOT / "skills/crear-examen/scripts/generar_odt.py"

PORTAL = r"""
const fs = require('fs'), vm = require('vm');
const html = fs.readFileSync('web/index.html', 'utf8');
const code = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
const els = {};
const el = () => ({ innerHTML: '', style: {}, addEventListener() {}, querySelectorAll: () => [], querySelector: () => ({ style: {} }) });
const data = JSON.parse(fs.readFileSync('web/recursos.json', 'utf8'));
vm.runInNewContext(code, {
  document: { getElementById: id => els[id] || (els[id] = el()) },
  window: {}, console,
  fetch: () => Promise.resolve({ ok: true, json: () => Promise.resolve(data) })
});
setTimeout(() => console.log(els['recursos-grid'].innerHTML), 20);
"""


class Portal(unittest.TestCase):
    def test_cada_tarjeta_enlaza_con_un_fichero_que_existe(self):
        out = subprocess.run(["node", "-e", PORTAL], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        enlaces = re.findall(r'href="([^"]+)"', out)
        self.assertTrue(enlaces)
        for e in enlaces:
            self.assertTrue((ROOT / "web" / e).is_file(), e)


    def test_no_usa_colores_sin_definir(self):
        html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        css = html + "".join((ROOT / "web" / h).read_text(encoding="utf-8")
                             for h in re.findall(r'<link rel="stylesheet" href="([^"]+)"', html))
        usadas = set(re.findall(r"var\((--[a-z0-9-]+)\)", html))
        self.assertEqual(usadas - set(re.findall(r"(--[a-z0-9-]+)\s*:", css)), set())


class FormatoRecurso(unittest.TestCase):
    def test_el_ejemplo_de_la_skill_pasa_el_validador(self):
        md = (ROOT / "skills/crear-recurso/SKILL.md").read_text(encoding="utf-8")
        bloque = next(b for b in re.findall(r"```javascript\n(.*?)```", md, re.S) if "window.STUDY_DATA" in b)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "data-ejemplo.js"
            f.write_text(bloque, encoding="utf-8")
            r = subprocess.run(["node", "web/tools/validar-recurso.js", str(f)], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
        for campo in ("MCr", "VFr", "CARDr", "OPENr", "SORTr"):
            self.assertRegex(bloque, campo + r": \[\s*(//.*\n\s*)*\[", campo + " sin ningún ejemplo real")


def texto(odt):
    xml = zipfile.ZipFile(odt).read("content.xml").decode("utf-8")
    return re.sub(r"<[^>]+>", " ", re.sub(r"</text:p>", "\n", xml)), xml


def generar(datos, carpeta):
    j = Path(carpeta) / "in.json"
    j.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    return subprocess.run([sys.executable, str(GENERADOR), "--input", str(j), "--output-dir", carpeta],
                          capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


class Examen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.datos = json.loads(EJEMPLO.read_text(encoding="utf-8"))
        cls.tmp = tempfile.TemporaryDirectory()
        r = generar(cls.datos, cls.tmp.name)
        assert r.returncode == 0, r.stdout + r.stderr
        s = cls.datos["slug"]
        cls.docs = {n: texto(Path(cls.tmp.name) / f"{n}_{s}.odt") for n in ("Modelo_practica", "Examen", "Solucionario")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def apartados(self, clave):
        return [a for e in self.datos[clave] for a in e["apartados"]]

    def test_el_solucionario_trae_las_soluciones_y_el_examen_no(self):
        for a in self.apartados("ejercicios"):
            self.assertIn(a["solucion"], self.docs["Solucionario"][0])
            self.assertNotIn(a["solucion"], self.docs["Examen"][0])

    def test_el_solucionario_trae_las_tres_tablas(self):
        t, xml = self.docs["Solucionario"]
        for titulo in ("Tabla 1 · Plano del examen", "Tabla 2 · Criterios", "Tabla 3 · Contenidos"):
            self.assertIn(titulo, t)
        self.assertEqual(len(re.findall(r"<table:table ", xml)), 3)

    def test_el_modelo_no_desvela_el_examen_ni_los_puntos(self):
        modelo = self.docs["Modelo_practica"][0]
        for a in self.apartados("ejercicios"):
            self.assertNotIn(a["texto"], modelo)
        for a in self.apartados("modelo_practica"):
            self.assertIn(a["texto"], modelo)
        self.assertNotRegex(modelo, r"ptos")

    def test_hay_espacio_para_responder_y_datos_de_identificacion(self):
        t = self.docs["Examen"][0]
        self.assertIn("Apellidos", t)
        lineas = sum(a.get("lineas", 3) for a in self.apartados("ejercicios"))
        self.assertGreaterEqual(t.count("." * 40), lineas)

    def test_rechaza_datos_incompletos(self):
        casos = {
            "sin modelo": lambda d: d.pop("modelo_practica"),
            "no suma 10": lambda d: d["ejercicios"][0]["apartados"][0].update(puntos=9),
            "sin solución": lambda d: d["ejercicios"][0]["apartados"][0].pop("solucion"),
        }
        for nombre, romper in casos.items():
            with self.subTest(nombre), tempfile.TemporaryDirectory() as d:
                datos = copy.deepcopy(self.datos)
                romper(datos)
                self.assertNotEqual(generar(datos, d).returncode, 0)
                self.assertEqual(list(Path(d).glob("*.odt")), [])


class Privacidad(unittest.TestCase):
    def test_las_salidas_con_datos_del_alumnado_no_se_versionan(self):
        for f in ("informes/res.json", "informes/informe.odt", "informes/2a/notas.pdf", "examenes/Examen_x.odt"):
            r = subprocess.run(["git", "check-ignore", "-q", f], cwd=ROOT)
            self.assertEqual(r.returncode, 0, f + " se podría subir a GitHub")


if __name__ == "__main__":
    unittest.main()
