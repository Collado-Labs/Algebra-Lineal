"""Puente con la ventana de escritorio: elegir dónde guardar, abrir el PDF y mostrarlo en su carpeta.

``desktop.py`` registra su ventana de pywebview al crearla; en el navegador de desarrollo no hay ventana
y la página ofrece una descarga. Abrir y mostrar solo actúan sobre rutas que esta sesión guardó: una
petición nunca puede abrir un archivo cualquiera del equipo.
"""

import os
import subprocess
import sys
import threading
from pathlib import Path

_ventana = None
_ultima_carpeta = None
_CANDADO = threading.Lock()


def registrar(ventana):
    global _ventana
    _ventana = ventana


def disponible():
    return _ventana is not None


def _documentos():
    carpeta = Path.home() / "Documents"
    return carpeta if carpeta.is_dir() else Path.home()


def elegir_destino(nombre):
    """El diálogo nativo «Guardar como». Devuelve la ruta elegida (con .pdf) o None si se canceló."""
    global _ultima_carpeta
    import webview

    with _CANDADO:  # un diálogo a la vez, aunque lleguen dos peticiones
        carpeta = _ultima_carpeta if _ultima_carpeta and _ultima_carpeta.is_dir() else _documentos()
        elegido = _ventana.create_file_dialog(webview.FileDialog.SAVE, directory=str(carpeta), save_filename=nombre,
                                              file_types=("Documento PDF (*.pdf)",))
    if not elegido:
        return None
    ruta = Path(elegido[0] if isinstance(elegido, (list, tuple)) else elegido)
    if ruta.suffix.lower() != ".pdf":
        ruta = ruta.with_name(ruta.name + ".pdf")
    _ultima_carpeta = ruta.parent
    return ruta


def abrir(ruta):
    """Abre el PDF con la aplicación predeterminada del sistema."""
    if sys.platform == "win32":
        os.startfile(ruta)  # noqa: S606 — ruta guardada por esta sesión
    else:
        subprocess.Popen(["xdg-open", str(ruta)])


def mostrar(ruta):
    """Abre el Explorador con el archivo seleccionado."""
    if sys.platform == "win32":
        # El Explorador solo entiende la ruta entre comillas DESPUÉS de «/select,»; con la lista de
        # argumentos, Python entrecomilla todo el argumento y el Explorador abre Documentos. Una ruta de
        # Windows no puede contener comillas, así que la línea es segura.
        subprocess.Popen(f'explorer /select,"{ruta}"')
    else:
        subprocess.Popen(["xdg-open", str(Path(ruta).parent)])
