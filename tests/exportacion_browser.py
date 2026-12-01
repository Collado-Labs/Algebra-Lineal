"""Exportar PDF en DOM real: python -m tests.exportacion_browser.

Abrir http://127.0.0.1:8908/__pruebas/. Al arrancar, el cuaderno temporal (tests/__init__.py) recibe
resoluciones reales de la guía, una suelta y un proyecto vacío. Necesita el compilador fijado
(``uv run python scripts/obtener_typst.py``).
"""

import json
import os
from pathlib import Path
from wsgiref.simple_server import make_server

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "frontend.web.algebra_web.settings")

from tests.operandos_browser import ServidorConHilos, aplicacion  # noqa: E402

from django.test import Client  # noqa: E402

from frontend.web.calculadora.resoluciones.almacen import almacen  # noqa: E402
from tests import exportacion_casos as casos  # noqa: E402

PROYECTOS = {}


def preparar():
    cuaderno = almacen()
    PROYECTOS["datos"], ids, _ = casos.poblar(Client(), cuaderno, casos.GUIA[:5], "Muestra para exportar")
    PROYECTOS["vacio"] = cuaderno.crear_proyecto("Sin contenido")
    PROYECTOS["resolucion"] = ids["g20d"]
    # Una resolución suelta: la barra de selección del cuaderno solo aparece si hay algo que marcar.
    _, ruta, datos = casos.GUIA[5][4][0]
    assert casos.resolver(Client(), cuaderno, ruta, datos) is not None


def pruebas(environ, start_response):
    ruta = environ["PATH_INFO"]
    if ruta == "/__pruebas/":
        contenido = ('<!doctype html><html lang="es"><meta charset="utf-8">'
                     '<title>PyGebra: exportar PDF</title><h1>Exportar PDF</h1>'
                     '<ol id="resultados"></ol><p id="total">Ejecutando…</p>'
                     '<script src="/__pruebas/pruebas.js"></script></html>').encode()
        tipo = "text/html"
    elif ruta == "/__pruebas/pruebas.js":
        contenido, tipo = Path(__file__).with_suffix(".js").read_bytes(), "text/javascript"
    elif ruta == "/__pruebas/proyectos":
        contenido, tipo = json.dumps(PROYECTOS).encode(), "application/json"
    else:
        return aplicacion(environ, start_response)
    start_response("200 OK", [("Content-Type", tipo + "; charset=utf-8"), ("Cache-Control", "no-store")])
    return [contenido]


if __name__ == "__main__":
    preparar()
    print("Exportar PDF: http://127.0.0.1:8908/__pruebas/", flush=True)
    make_server("127.0.0.1", 8908, pruebas, server_class=ServidorConHilos).serve_forever()
