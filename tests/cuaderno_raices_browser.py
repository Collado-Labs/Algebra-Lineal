"""Regresiones de SQLite a Plotly con la aplicación y el navegador reales."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from wsgiref.simple_server import make_server

from django.test import Client, override_settings

from tests.operandos_browser import ServidorConHilos, aplicacion
from tests.test_resoluciones import CASOS
from frontend.web.calculadora.resoluciones import contrato, servicio
from frontend.web.calculadora.resoluciones.almacen import almacen


def preparar():
    cliente = Client()
    cuaderno = almacen()
    casos = {}
    for ruta, cambios in (
        ("regla-falsa", {"funcion": "x^2=2", "a": "1", "b": "2", "precision": "0,01%"}),
        ("biseccion", {"funcion": "1/(x-1.5)", "a": "1", "b": "2"}),
        ("newton-raphson", {"funcion": "x^2-2*x+1.000000000001", "x0": "1.000002"}),
        ("secante", {"funcion": "x^2=2", "x0": "1", "x1": "2"}),
    ):
        url, campos = CASOS[ruta]
        aviso = cliente.post(url, campos | cambios).context_data["resolucion_cuaderno"]
        ficha, texto = cuaderno.obtener(aviso["id"])
        casos[ruta] = {"url": aviso["url"], "id": aviso["id"], "post": url, "campos": campos | cambios}
        if ruta != "regla-falsa":
            continue
        for nombre, esquema in (("centinela", 2), ("ausente", 1), ("invalida", 3)):
            doc = contrato.leer(texto)
            doc["herramienta"]["esquema"] = esquema
            doc["resumen"] = ""
            # Formatos originales: muestras tomadas en los extremos escritos en el formulario.
            doc["grafica"] = {"tipo": "funcion", "funcion": "x^2-2", "intervalo": [1, 2],
                              "x": [1 + i / 800 for i in range(801)], "y": [0] * 801}
            doc["grafica"]["y"][397:399] = [314159, None]
            if nombre == "ausente":
                doc["grafica"] = None
            elif nombre == "invalida":
                doc["grafica"]["y"].pop()
            # Grafías equivalentes conservan campos válidos y distinguen las copias de prueba.
            precision = "0.01%" if esquema != 1 else "0.0001"
            doc["entrada"]["precision"] = [precision]
            doc["resultado"]["datos_raices"]["tolerancia_original"] = precision
            if esquema == 1:
                doc["resultado"]["datos_raices"]["resultado"].pop("criterio")
                doc["resultado"]["resultado"].pop("criterio")
            huella = contrato.huella(ficha["herramienta"], esquema, doc["entrada"])
            identificador, nueva = cuaderno.guardar(
                huella=huella, ruta=ruta, herramienta=ficha["herramienta"], nombre=nombre,
                documento=contrato.serializar(doc),
            )
            assert nueva
            casos[nombre] = {"id": identificador, "url": servicio.url_reabrir(ruta, identificador)}
    return casos


def aplicacion_pruebas(casos):
    def pruebas(environ, start_response):
        ruta = environ["PATH_INFO"]
        if ruta == "/__pruebas/":
            contenido = (b'<!doctype html><html lang="es"><meta charset="utf-8">'
                         b'<link rel="icon" href="/static/calculadora/favicon.svg">'
                         b'<title>Cuaderno y gr&aacute;ficas</title><h1>Cuaderno y gr&aacute;ficas</h1>'
                         b'<ol id="resultados"></ol><p id="total">Ejecutando...</p>'
                         b'<script src="/__pruebas/pruebas.js"></script></html>')
            tipo = "text/html"
        elif ruta == "/__pruebas/pruebas.js":
            contenido, tipo = Path(__file__).with_suffix(".js").read_bytes(), "text/javascript"
        elif ruta == "/__pruebas/casos":
            filas = {}
            cuaderno = almacen()
            with cuaderno.conexion() as db:
                for nombre, caso in casos.items():
                    huella, texto = db.execute("SELECT huella, documento FROM resoluciones WHERE id = ?",
                                               (caso["id"],)).fetchone()
                    doc = contrato.leer(texto)
                    filas[nombre] = caso | {
                        "huella": huella, "sha256": sha256(texto.encode()).hexdigest(), "grafica": doc["grafica"],
                        "resultado": doc["resultado"]["resultado"], "resumen": doc["resumen"],
                    }
            contenido, tipo = json.dumps(filas).encode(), "application/json"
        else:
            return aplicacion(environ, start_response)
        start_response("200 OK", [("Content-Type", tipo + "; charset=utf-8"), ("Cache-Control", "no-store")])
        return [contenido]
    return pruebas


def servir(ejecutar):
    """El mismo escenario para el runner CDP y el host WebView2 de verificación."""
    with TemporaryDirectory(ignore_cleanup_errors=True) as carpeta, override_settings(
        RESOLUCIONES_ARCHIVO=str(Path(carpeta) / "cuaderno.sqlite3"),
        DESKTOP_PREFERENCES_FILE=str(Path(carpeta) / "preferencias.json"),
    ):
        ejecutar(aplicacion_pruebas(preparar()))


def servidor_dom(aplicacion):
    with make_server("127.0.0.1", 0, aplicacion, server_class=ServidorConHilos) as servidor:
        print(f"Cuaderno y gráficas: http://127.0.0.1:{servidor.server_port}/__pruebas/", flush=True)
        servidor.serve_forever()


def servidor_webview2(aplicacion):
    import desktop
    import webview

    desktop.ensure_webview2_runtime()
    servidor, hilo, origen, _ = desktop.start_waitress(aplicacion)
    try:
        url = origen.rstrip("/") + "/__pruebas/"
        print(url, flush=True)
        webview.create_window("PyGebra · Cuaderno y gráficas", url, width=1400, height=1000)
        webview.start(gui="edgechromium", private_mode=True)
    finally:
        servidor.close()
        hilo.join(5)


if __name__ == "__main__":
    servir(servidor_webview2 if sys.argv[1:] == ["--webview2"] else servidor_dom)
