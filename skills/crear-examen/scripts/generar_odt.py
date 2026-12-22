# -*- coding: utf-8 -*-
"""
Genera los tres documentos ODT de un examen: Modelo de práctica, Examen y Solucionario.
Compone con python-docx y convierte con LibreOffice (soffice).

Uso: python3 generar_odt.py --input examen.json --output-dir examenes/
Formato del JSON: ver SKILL.md y assets/ejemplo/examen.json.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

LINEA = "." * 110
NOTA_MODELO = ("Este modelo se parece mucho al examen. Practicar ayuda: ¡ánimo! "
               "Recuerda revisar las pistas si te atascas.")


def validar(data):
    """Devuelve la lista de problemas del JSON; vacía si se puede generar."""
    errores = []
    for clave in ("ejercicios", "modelo_practica"):
        if not data.get(clave):
            errores.append(f"falta '{clave}' (el modelo de práctica necesita ejercicios propios, distintos del examen)")
    total = 0.0
    for clave in ("ejercicios", "modelo_practica"):
        for i, ej in enumerate(data.get(clave) or [], 1):
            if not ej.get("apartados"):
                errores.append(f"{clave}, ejercicio {i}: sin apartados")
            for ap in ej.get("apartados") or []:
                donde = f"{clave} {i}{ap.get('letra', '')}"
                if not ap.get("texto"):
                    errores.append(f"{donde}: falta 'texto'")
                if not ap.get("solucion"):
                    errores.append(f"{donde}: falta 'solucion'")
                if clave == "ejercicios":
                    faltan = [c for c in ("puntos", "contenido", "criterio", "dok") if c not in ap]
                    if faltan:
                        errores.append(f"{donde}: falta {', '.join(faltan)}")
                    total += float(ap.get("puntos", 0))
    if data.get("ejercicios") and abs(total - 10) > 0.001:
        errores.append(f"los puntos del examen suman {total:g}, no 10")
    return errores


def num(x):
    return f"{float(x):g}".replace(".", ",")


def documento():
    doc = Document()
    for s in doc.sections:
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Cm(2.5)
    estilo = doc.styles["Normal"]
    estilo.font.name = "Liberation Serif"
    estilo.font.size = Pt(11)
    estilo.paragraph_format.line_spacing = 1.15
    lang = estilo.element.get_or_add_rPr().makeelement(qn("w:lang"), {qn("w:val"): "es-ES"})
    estilo.element.get_or_add_rPr().append(lang)
    return doc


def parrafo(doc, texto, size=None, negrita=False, cursiva=False, centrado=False, gris=False):
    p = doc.add_paragraph()
    if centrado:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(texto)
    r.bold, r.italic = negrita, cursiva
    if size:
        r.font.size = Pt(size)
    if gris:
        r.font.color.rgb = RGBColor(90, 90, 90)
    return p


def tabla(doc, titulo, cabecera, filas):
    parrafo(doc, titulo, size=12, negrita=True)
    t = doc.add_table(rows=1, cols=len(cabecera))
    t.style = "Table Grid"
    for celda, texto in zip(t.rows[0].cells, cabecera):
        celda.text = texto
        celda.paragraphs[0].runs[0].bold = True
    for fila in filas:
        for celda, texto in zip(t.add_row().cells, fila):
            celda.text = str(texto)


def cabecera(doc, data, subtitulo):
    asignatura = " · ".join(x for x in (data.get("asignatura", "Materia"), data.get("curso")) if x)
    parrafo(doc, f"{data.get('institucion', 'Kit Docente con IA')} — {asignatura}", size=14, negrita=True, centrado=True)
    parrafo(doc, f"{subtitulo}: {data.get('titulo', 'Tema')}", size=12, centrado=True, gris=True)


def ejercicios(doc, lista, puntos=False, huecos=False, pistas=False, soluciones=False):
    for i, ej in enumerate(lista, 1):
        parrafo(doc, f"Ejercicio {i}: {ej.get('enunciado', '')}", negrita=True).paragraph_format.keep_with_next = True
        for j, ap in enumerate(ej["apartados"]):
            letra = ap.get("letra") or "abcdefghij"[j]
            p = parrafo(doc, f"{letra}) {ap['texto']}")
            if puntos:
                p.add_run(f"  [{num(ap['puntos'])} ptos]").italic = True
            if pistas and ap.get("pista"):
                parrafo(doc, f"Pista: {ap['pista']}", cursiva=True, gris=True)
            if soluciones:
                parrafo(doc, f"Solución: {ap['solucion']}")
            if huecos:
                for _ in range(int(ap.get("lineas", 3))):
                    parrafo(doc, LINEA, gris=True)


def modelo(data):
    doc = documento()
    cabecera(doc, data, "Modelo de Práctica")
    parrafo(doc, NOTA_MODELO, cursiva=True)
    ejercicios(doc, data["modelo_practica"], huecos=True, pistas=True)
    return doc


def examen(data):
    doc = documento()
    cabecera(doc, data, "Prueba de Evaluación")
    parrafo(doc, "Apellidos: ______________________________   Nombre: ____________________")
    parrafo(doc, "Fecha: ________________   Convocatoria: ________________")
    calculadora = "permitida" if data.get("calculadora") else "no permitida"
    instrucciones = data.get("instrucciones") or "Lee cada enunciado con calma y escribe los pasos."
    duracion = f"Duración: {data['duracion']} minutos. " if data.get("duracion") else ""
    parrafo(doc, f"{duracion}Calculadora {calculadora}. {instrucciones}", cursiva=True)
    ejercicios(doc, data["ejercicios"], puntos=True, huecos=True, pistas=True)
    return doc


def solucionario(data):
    doc = documento()
    cabecera(doc, data, "Solucionario y Criterios de Calificación")
    ejercicios(doc, data["ejercicios"], puntos=True, soluciones=True)
    parrafo(doc, "Soluciones del modelo de práctica", size=12, negrita=True)
    ejercicios(doc, data["modelo_practica"], soluciones=True)

    plano = [(i, ap.get("letra") or "abcdefghij"[j], ap) for i, ej in enumerate(data["ejercicios"], 1)
             for j, ap in enumerate(ej["apartados"])]
    tabla(doc, "Tabla 1 · Plano del examen", ["Ejercicio", "Apartado", "Puntos", "Contenido", "Criterio", "DOK"],
          [[i, l, num(a["puntos"]), a["contenido"], a["criterio"], a["dok"]] for i, l, a in plano])
    for titulo, campo, nombres in (("Tabla 2 · Criterios de evaluación", "criterio", data.get("criterios", {})),
                                   ("Tabla 3 · Contenidos evaluados", "contenido", data.get("contenidos", {}))):
        filas = []
        for clave in dict.fromkeys(a[campo] for _, _, a in plano):
            suyos = [(i, l, a) for i, l, a in plano if a[campo] == clave]
            filas.append([clave, nombres.get(clave, ""), ", ".join(f"{i}{l}" for i, l, _ in suyos),
                          num(sum(float(a["puntos"]) for _, _, a in suyos))])
        tabla(doc, titulo, ["Código", "Descripción", "Apartados", "Puntos"], filas)
    return doc


def generar(json_path, output_dir):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    errores = validar(data)
    if errores:
        sys.exit("❌ No se genera nada:\n  - " + "\n  - ".join(errores))
    if not shutil.which("soffice"):
        sys.exit("❌ No se encuentra LibreOffice (soffice).")

    os.makedirs(output_dir, exist_ok=True)
    slug = data.get("slug", "examen")
    with tempfile.TemporaryDirectory() as tmp:
        rutas = []
        for prefijo, componer in (("Modelo_practica", modelo), ("Examen", examen), ("Solucionario", solucionario)):
            ruta = os.path.join(tmp, f"{prefijo}_{slug}.docx")
            componer(data).save(ruta)
            rutas.append(ruta)
        for ruta in rutas:
            r = subprocess.run(["soffice", "--headless", "--convert-to", "odt", "--outdir", tmp, ruta],
                               capture_output=True, text=True)
            odt = ruta[:-5] + ".odt"
            if r.returncode != 0 or not os.path.exists(odt):
                sys.exit(f"❌ Falló la conversión de {os.path.basename(ruta)}: {r.stderr or r.stdout}")
        for ruta in rutas:
            destino = os.path.join(output_dir, os.path.basename(ruta)[:-5] + ".odt")
            shutil.move(ruta[:-5] + ".odt", destino)
            print(f"✓ Generado: {destino}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generador ODT de exámenes")
    parser.add_argument("--input", required=True, help="Archivo JSON con los datos del examen")
    parser.add_argument("--output-dir", default="examenes", help="Carpeta de salida")
    args = parser.parse_args()
    generar(args.input, args.output_dir)
