"""Medición local y comprobación de archivos generados en instantáneas anteriores."""

import argparse
import json
from pathlib import Path
from statistics import median, quantiles
from tempfile import TemporaryDirectory
from time import perf_counter

from tests.test_resoluciones import CASOS
from django.test import Client, override_settings

from frontend.web.calculadora.resoluciones import contrato, servicio
from frontend.web.calculadora.resoluciones.almacen import almacen


def guardar(cliente, ruta, **cambios):
    url, campos = CASOS[ruta]
    respuesta = cliente.post(url, campos | cambios)
    assert respuesta.status_code == 200
    return respuesta.context_data["resolucion_cuaderno"]


def generar(archivo, cliente):
    """Ejecutar desde el código que creó el esquema, con su motor y serializador."""
    cuaderno = almacen()
    filas = []
    for ruta in ("regla-falsa", "matriz-inversa"):
        cambios = {"funcion": "x^2-2", "a": "1", "b": "2"} if ruta == "regla-falsa" else {}
        aviso = guardar(cliente, ruta, **cambios)
        assert aviso["estado"] == "guardada"
        with cuaderno.conexion() as db:
            huella, texto = db.execute("SELECT huella, documento FROM resoluciones WHERE id = ?",
                                       (aviso["id"],)).fetchone()
        filas.append([huella, texto])
    archivo.write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")


def comprobar(archivos, cliente):
    cuaderno = almacen()
    proyecto = cuaderno.crear_proyecto("Cuaderno de pruebas")
    seccion = cuaderno.crear_seccion(proyecto, "Versiones anteriores")
    ejercicio = cuaderno.crear_ejercicio("Ejercicio de prueba", proyecto, seccion, numero="1")
    for archivo in archivos:
        for huella, texto in json.loads(archivo.read_text(encoding="utf-8")):
            doc = contrato.leer(texto)
            herramienta = doc["herramienta"]
            ruta, esquema = herramienta["ruta"], herramienta["esquema"]
            id_, nueva = cuaderno.guardar(huella=huella, ruta=ruta, herramienta=herramienta["id"],
                                          nombre=ruta, documento=texto)
            # Las tres versiones pueden contener la misma identidad antigua de Matriz inversa.
            if not nueva:
                assert ruta == "matriz-inversa"
                continue
            cuaderno.anadir([id_], ejercicio)

            def estado():
                with cuaderno.conexion() as db:
                    return [list(map(tuple, db.execute(f"SELECT * FROM {tabla} ORDER BY id")))
                            for tabla in ("resoluciones", "proyectos", "secciones", "ejercicios", "referencias")]

            antes = estado()
            abierta = cliente.get(servicio.url_reabrir(ruta, id_))
            assert abierta.context_data["resolucion_cuaderno"]["estado"] == "abierta"
            assert cliente.get(f"/resoluciones/proyectos/{proyecto}/").status_code == 200
            assert cuaderno.obtener(id_)[1] == texto
            if ruta == "regla-falsa":
                resultado = doc["resultado"]["resultado"]
                assert abierta.context_data["resultado"]["xr"] == resultado["xr"]
                assert abierta.context_data["grafica_calculo"] == doc["grafica"]
                assert abierta.context_data["resolucion_cuaderno"]["resumen"] == f"x ≈ {resultado['xr']:.10g}"
            assert estado() == antes
            aviso = cliente.post(CASOS[ruta][0], doc["entrada"]).context_data["resolucion_cuaderno"]
            assert (aviso["id"] == id_) == (ruta == "matriz-inversa")
            assert cuaderno.obtener(id_)[1] == texto
            print(f"{archivo.name}: {ruta}, esquema {esquema}, id={id_}, huella y bytes intactos")
    with cuaderno.conexion() as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def medir(cliente, repeticiones):
    for ruta in ("regla-falsa", "matriz-inversa"):
        url, campos = CASOS[ruta]
        campos = dict(campos)
        if ruta == "regla-falsa":
            campos |= {"funcion": "x^2=2", "a": "1", "b": "2", "precision": "0,01%"}
        tiempos = {nombre: [] for nombre in ("guardar", "repetir", "reabrir")}
        for i in range(repeticiones + 5):
            if ruta == "regla-falsa":
                campos["max_iteraciones"] = str(100 + i)
            else:
                campos["celda_A_0_0"] = str(10 + i)
            t0 = perf_counter()
            nueva = cliente.post(url, campos).context_data["resolucion_cuaderno"]
            t1 = perf_counter()
            repetida = cliente.post(url, campos).context_data["resolucion_cuaderno"]
            t2 = perf_counter()
            abierta = cliente.get(nueva["url"]).context_data["resolucion_cuaderno"]
            t3 = perf_counter()
            assert (nueva["estado"], repetida["estado"], abierta["estado"]) == ("guardada", "existente", "abierta")
            assert nueva["id"] == repetida["id"] == abierta["id"]
            if i >= 5:
                for nombre, segundos in zip(tiempos, (t1 - t0, t2 - t1, t3 - t2)):
                    tiempos[nombre].append(segundos * 1000)
        for nombre, ms in tiempos.items():
            print(f"{ruta:16} {nombre:8} p50={median(ms):.2f} ms p95={quantiles(ms, n=20)[18]:.2f} ms")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modos = parser.add_mutually_exclusive_group()
    modos.add_argument("--generar", type=Path)
    modos.add_argument("--comprobar", nargs="+", type=Path)
    modos.add_argument("--medir", type=int, default=40)
    args = parser.parse_args()
    with TemporaryDirectory(ignore_cleanup_errors=True) as carpeta, override_settings(
        RESOLUCIONES_ARCHIVO=str(Path(carpeta) / "cuaderno.sqlite3"), DESKTOP_PREFERENCES_FILE=None
    ):
        cliente = Client()
        if args.generar:
            generar(args.generar, cliente)
        elif args.comprobar:
            comprobar(args.comprobar, cliente)
        else:
            if not 2 <= args.medir <= 895:
                parser.error("--medir admite de 2 a 895 repeticiones")
            medir(cliente, args.medir)


if __name__ == "__main__":
    main()
