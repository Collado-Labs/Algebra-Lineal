"""Muestras para Plotly; la exploración no ejecuta el método numérico."""

import math

from backend.funciones_reales import finito
from backend.resultados_raices import evidencia_muestreo


def verificacion_inicial(inicial):
    def signo(y):
        return "positivo" if y > 0 else "negativo" if y < 0 else "cero"

    return {**inicial, "signo_a": signo(inicial["fa"]), "signo_b": signo(inicial["fb"])}


def muestrear(funcion, a, b):
    a, b = finito(a), finito(b)
    if a >= b:
        raise ValueError("El extremo a debe ser menor que b.")
    ancho = finito(b - a)
    puntos = {"x": [], "y": []}
    anterior = None
    evaluar = funcion.evaluador_muestras()
    for i in range(801):
        x = a + ancho * (i / 800)
        try:
            y = evaluar(x)
        except ValueError:
            y = anterior = None
        else:
            previo, anterior = anterior, x
            if previo is not None:
                # No unir muestras válidas si el tramo entre ellas puede cruzar un hueco.
                try:
                    funcion.rango(previo, x)
                except ValueError:
                    y = None
        puntos["x"].append(x)
        puntos["y"].append(y)
    return puntos


def grafica_inicial(funcion, datos):
    """Encuadra la primera construcción, o los puntos de partida si no hubo iteraciones."""
    a, b = datos["inicial_a"], datos["inicial_b"]
    pasos = datos["resultado"]["iteraciones"]
    if pasos:
        claves = {
            "newton_raphson": ("xn", "siguiente"),
            "secante": ("anterior", "actual", "siguiente"),
        }.get(datos["metodo"], ("a", "b"))
        puntos = [pasos[0][clave] for clave in claves]
        lo, hi = min(puntos), max(puntos)
        margen = max((hi - lo) / 4, abs(lo) * 1e-8, 1e-8)
    else:
        lo, hi = a, b
        margen = (hi - lo) / 4
    inicio, fin = lo - margen, hi + margen
    if not (inicio < fin and math.isfinite(fin - inicio)):
        inicio, fin = a, b
    curva = muestrear(funcion, inicio, fin)
    return {"tipo": "funcion", "funcion": datos["funcion"], "intervalo": [inicio, fin],
            **curva, **evidencia_muestreo(curva["y"])}
