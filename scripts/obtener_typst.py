"""Obtiene el compilador Typst fijado para la exportación a PDF y lo verifica.

    uv run python scripts/obtener_typst.py            # la plataforma actual
    uv run python scripts/obtener_typst.py --todas    # Windows y Linux (CI)

Descarga la release oficial de https://github.com/typst/typst, comprueba el SHA-256 que esa release
publica (fijado abajo) y deja el ejecutable con su LICENSE y su NOTICE en
``build/typst/<versión>/<plataforma>/``. Si el archivo ya está y su huella coincide, no descarga nada.
Solo lo usan el desarrollo, CI y el build; la app instalada lleva el ejecutable y nunca descarga.
"""

import argparse
import hashlib
import io
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from frontend.web.calculadora.exportacion.motor import VERSION  # noqa: E402

URL = "https://github.com/typst/typst/releases/download/v{version}/{archivo}"
# SHA-256 publicados por la release v0.15.1 («digest» de cada asset en la API de GitHub).
PAQUETES = {
    "x86_64-pc-windows-msvc": ("typst-x86_64-pc-windows-msvc.zip",
                               "19ce3551153c2fe7ee9fa2f95208310c8f4d3209fedb699e0333faf8913f6736", "typst.exe"),
    "x86_64-unknown-linux-musl": ("typst-x86_64-unknown-linux-musl.tar.xz",
                                  "a6d077d0a95eed5a2eba715b2dae06be954f624ccbf85758a03f389ded33118c", "typst"),
}
ACTUAL = {"win32": "x86_64-pc-windows-msvc", "linux": "x86_64-unknown-linux-musl"}
ARCHIVOS = ("LICENSE", "NOTICE")


def destino(plataforma):
    return RAIZ / "build" / "typst" / VERSION / plataforma


def _extraer(datos, archivo, nombre):
    """Del paquete, el ejecutable y los avisos legales: {nombre: bytes}."""
    buscados = {nombre, *ARCHIVOS}
    encontrados = {}
    if archivo.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(datos)) as paquete:
            for info in paquete.infolist():
                base = Path(info.filename).name
                if base in buscados and not info.is_dir():
                    encontrados[base] = paquete.read(info)
    else:
        with tarfile.open(fileobj=io.BytesIO(datos), mode="r:xz") as paquete:
            for miembro in paquete.getmembers():
                base = Path(miembro.name).name
                if base in buscados and miembro.isfile():
                    encontrados[base] = paquete.extractfile(miembro).read()
    faltan = buscados - set(encontrados)
    if faltan:
        raise SystemExit(f"El paquete {archivo} no contiene {', '.join(sorted(faltan))}.")
    return encontrados


def obtener(plataforma):
    archivo, esperado, nombre = PAQUETES[plataforma]
    carpeta = destino(plataforma)
    sello = carpeta / "paquete.sha256"
    if (carpeta / nombre).is_file() and sello.is_file() and sello.read_text().strip() == esperado:
        print(f"Typst {VERSION} ({plataforma}) ya está en {carpeta}")
        return carpeta / nombre
    url = URL.format(version=VERSION, archivo=archivo)
    print(f"Descargando {url}")
    with urllib.request.urlopen(url, timeout=120) as respuesta:
        datos = respuesta.read()
    obtenido = hashlib.sha256(datos).hexdigest()
    if obtenido != esperado:
        raise SystemExit(f"SHA-256 inesperado para {archivo}: {obtenido} (se esperaba {esperado}).")
    shutil.rmtree(carpeta, ignore_errors=True)
    carpeta.mkdir(parents=True)
    for base, contenido in _extraer(datos, archivo, nombre).items():
        (carpeta / base).write_bytes(contenido)
    (carpeta / nombre).chmod(0o755)
    sello.write_text(esperado + "\n")
    print(f"Typst {VERSION} ({plataforma}) verificado en {carpeta}")
    return carpeta / nombre


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--todas", action="store_true", help="Windows y Linux")
    opciones = parser.parse_args()
    plataformas = list(PAQUETES) if opciones.todas else [ACTUAL.get(sys.platform)]
    if None in plataformas:
        raise SystemExit(f"No hay un paquete de Typst fijado para {sys.platform}.")
    for plataforma in plataformas:
        obtener(plataforma)


if __name__ == "__main__":
    main()
