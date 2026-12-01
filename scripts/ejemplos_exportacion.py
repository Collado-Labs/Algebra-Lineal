"""PDF de ejemplo y mediciones de la exportación, con resoluciones reales calculadas por la app.

    uv run python scripts/ejemplos_exportacion.py [--destino docs/ejemplos/exportacion] [--grande 6] [--solo-medir]

Crea un cuaderno temporal (nunca toca el de la app) con dos proyectos: «Banco de ejercicios · muestra»
(ejercicios de la guía con su enunciado original) y «Casos límite» (sintéticos, marcados como tales).
Exporta las variantes de revisión, consulta las marcas ``<desborde>`` de la plantilla y escribe
``mediciones.json`` con el tiempo y el pico de memoria del proceso auxiliar (Typst) y del proceso
principal. ``--grande N`` añade un proyecto sintético con la guía repetida N veces para medir escala.
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
_CARPETA = Path(tempfile.mkdtemp(prefix="pygebra-ejemplos-"))
os.environ["ALGEBRA_RESOLUCIONES"] = str(_CARPETA / "resoluciones.sqlite3")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "frontend.web.algebra_web.settings")

import django  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402

from frontend.web.calculadora.exportacion import modelo, motor, servicio, trabajos  # noqa: E402
from frontend.web.calculadora.resoluciones.almacen import almacen  # noqa: E402
from tests import exportacion_casos as casos  # noqa: E402

VARIANTES = [
    ("guia", "editorial-completo-carta", dict(diseno="editorial", nivel="completo", papel="carta")),
    ("guia", "editorial-esencial-carta", dict(diseno="editorial", nivel="esencial", papel="carta")),
    ("guia", "editorial-respuestas-carta", dict(diseno="editorial", nivel="respuestas", papel="carta")),
    ("guia", "compacto-completo-carta", dict(diseno="compacto", nivel="completo", papel="carta")),
    ("guia", "editorial-completo-a4", dict(diseno="editorial", nivel="completo", papel="a4")),
    ("limite", "limite-editorial-completo-carta", dict(diseno="editorial", nivel="completo", papel="carta")),
    ("limite", "limite-compacto-completo-a4", dict(diseno="compacto", nivel="completo", papel="a4")),
]


def _memoria_principal():
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    class Contadores(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t)] + [(f"x{i}", ctypes.c_size_t) for i in range(6)]

    contadores = Contadores()
    contadores.cb = ctypes.sizeof(Contadores)
    kernel32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD)
    psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(contadores), contadores.cb)
    return contadores.WorkingSetSize, contadores.PeakWorkingSetSize


def exportar(proyecto, nombre, opciones, destino):
    inicio = time.perf_counter()
    arbol = servicio.arbol("proyecto", proyecto)
    opciones = modelo.Opciones(titulo=arbol["titulo"], autor="Erving Miranda",
                               institucion="Ingeniería en Sistemas · Álgebra lineal y métodos numéricos",
                               fecha="28/11/2026", **opciones)
    trabajo, preparado = servicio.exportar(nombre, arbol, opciones)
    t_principal = time.perf_counter() - inicio
    trabajo.terminado.wait(600)
    if trabajo.estado != "listo":
        raise SystemExit(f"{nombre}: {trabajo.estado} {trabajo.error}")
    desbordes = motor.consultar(trabajo.carpeta, "<desborde>")
    escalados = motor.consultar(trabajo.carpeta, "<escalado>")
    if destino:
        shutil.copyfile(trabajo.pdf, destino / f"{nombre}.pdf")
    if desbordes and destino:
        shutil.copyfile(trabajo.carpeta / "documento.typ", destino / f"{nombre}.typ")
    memoria = _memoria_principal()
    return {"pdf": f"{nombre}.pdf", "paginas": trabajo.paginas, "bytes": trabajo.bytes,
            "segundos_proceso_principal": round(t_principal, 3), "segundos_typst": trabajo.segundos,
            "memoria_pico_typst_mb": trabajo.memoria_pico and round(trabajo.memoria_pico / 2**20),
            "memoria_principal_mb": memoria and round(memoria[0] / 2**20),
            "memoria_pico_principal_mb": memoria and round(memoria[1] / 2**20),
            "desbordes": len(desbordes), "detalle_desbordes": desbordes, "escalados": len(escalados),
            "escala_minima": min(escalados) if escalados else 1, "avisos": preparado.avisos}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--destino", type=Path)
    parser.add_argument("--grande", type=int, default=0)
    opciones = parser.parse_args()
    destino = opciones.destino
    if destino:
        destino.mkdir(parents=True, exist_ok=True)
    cliente, cuaderno = Client(), almacen()
    inicio = time.perf_counter()
    guia, _, fallidos_guia = casos.poblar(cliente, cuaderno, casos.GUIA, "Banco de ejercicios · muestra de exportación", 64)
    limite, _, fallidos_limite = casos.poblar(cliente, cuaderno, casos.LIMITE, "Casos límite de la exportación")
    proyectos = {"guia": guia, "limite": limite}
    if opciones.grande:
        plan = [(f"Bloque {i + 1}", f"{i + 1}.{numero}", titulo, enunciado, casos_)
                for i in range(opciones.grande) for _, numero, titulo, enunciado, casos_ in casos.GUIA + casos.LIMITE]
        proyectos["grande"], _, _ = casos.poblar(cliente, cuaderno, plan, f"Proyecto sintético extenso (guía y casos límite ×{opciones.grande})")
    informe = {"tiempo_poblar_s": round(time.perf_counter() - inicio, 1), "fallidos": fallidos_guia + fallidos_limite,
               "typst": motor.VERSION, "exportaciones": []}
    variantes = VARIANTES + ([("grande", "grande-editorial-completo-carta", dict(diseno="editorial", nivel="completo", papel="carta"))]
                             if opciones.grande else [])
    for clave, nombre, ajustes in variantes:
        resultado = exportar(proyectos[clave], nombre, ajustes, destino if clave != "grande" else None)
        print(json.dumps(resultado, ensure_ascii=False))
        informe["exportaciones"].append(resultado)
    trabajos.limpiar()
    if destino:
        (destino / "mediciones.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in informe.items() if k != "exportaciones"}, ensure_ascii=False))
    shutil.rmtree(_CARPETA, ignore_errors=True)


if __name__ == "__main__":
    main()
