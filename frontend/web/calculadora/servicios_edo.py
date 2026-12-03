"""Encuadre, muestras y tabla de lectura para ecuaciones diferenciales."""

import math

from backend.ecuaciones_diferenciales import numero_texto, resolver
from backend.polinomios import FueraDeDominio, PresupuestoPolinomio


def _numero_seguro(funcion, *args):
    try:
        valor = funcion(*args)
        return float(valor) if valor is not None and math.isfinite(valor) else None
    except (ArithmeticError, ValueError):
        return None


def _grafica(campo, solucion, inicial):
    x0, y0 = map(float, inicial[:2]) if inicial else (0., 0.)
    if max(abs(x0), abs(y0)) > 1e6:
        return None, None
    plano = {"x": [x0 - 4, x0 + 4], "y": [y0 - 4, y0 + 4], "series": [],
             "titulo": "Campo de pendientes" if campo else "Curva de la solución"}
    if campo:
        m, n = campo
        def pendiente(x, y):
            return -m.evaluar(x=x, y=y) / n.evaluar(x=x, y=y)
        segmentos = []
        for i in range(-7, 8):
            x = x0 + i / 2
            for j in range(-7, 8):
                y = y0 + j / 2
                p = _numero_seguro(pendiente, x, y)
                if p is not None:
                    dx = .17 / math.hypot(1, p)
                    dy = dx * p
                    segmentos.extend(([x - dx, y - dy], [x + dx, y + dy], None))
        if segmentos:
            plano["series"].append({"tipo": "campo", "nombre": "Pendientes locales", "puntos": segmentos})
        descripcion = "Cada segmento muestra la inclinación de una solución en ese punto. Los puntos donde la pendiente no está definida se omiten."
    else:
        descripcion = "Las muestras unen valores de la solución evaluada cerca de la condición inicial."
    filas = []
    if solucion is not None:
        curva = []
        for i in range(-80, 81):
            x = x0 + i / 20
            y = y0 if i == 0 else _numero_seguro(solucion, x)
            curva.append([x, y] if y is not None and abs(y - y0) < 1e6 else None)
            if i % 20 == 0 and y is not None:
                filas.append([f"{x:.6g}", f"{y:.6g}"])
        plano["series"].append({"tipo": "curva", "nombre": "Solución particular", "puntos": curva})
    if inicial:
        plano["series"].append({"tipo": "puntos", "nombre": "Condición ingresada", "puntos": [[x0, y0]]})
        descripcion += f" Condición ingresada ({numero_texto(inicial[0])}, {numero_texto(inicial[1])})."
    if solucion is not None:
        descripcion += " La tabla y la curva muestran muestras aproximadas de la solución particular."
    elif campo:
        filas = [[f"{x0:.6g}", f"{(y0 + j):.6g}", f"{p:.6g}"] for j in (-2, -1, 0, 1, 2)
                 if (p := _numero_seguro(pendiente, x0, y0 + j)) is not None]
    plano["descripcion"] = descripcion
    encabezado = ["x (≈)", "y (≈)"] if solucion is not None else ["x (≈)", "y (≈)", "Pendiente (≈)"]
    return (plano if plano["series"] else None), ({"encabezado": encabezado, "filas": filas} if filas else None)


def presentar_edo(datos):
    expresion, metodo, inicial = (datos[campo] for campo in ("expresion", "metodo", "inicial"))
    try:
        resultado, solucion, campo = resolver(expresion, metodo, inicial, datos["candidata"])
    except (PresupuestoPolinomio, FueraDeDominio) as error:
        es_presupuesto = isinstance(error, PresupuestoPolinomio)
        resultado = {"titulo": "Presupuesto de cálculo agotado" if es_presupuesto else "Dominio fuera del alcance",
                     "respuesta": str(error), "estado": "sin_certificar", "restricciones": [], "pasos": [],
                     "caso": "presupuesto" if es_presupuesto else "fuera_dominio"}
        solucion = campo = None
    grafica, tabla = _grafica(campo, solucion, inicial) if campo or solucion is not None else (None, None)
    enunciado = expresion + (" · Condición inicial: " + "; ".join(map(numero_texto, inicial)) if inicial else "")
    if metodo == "verificar":
        enunciado += f" · Candidata: y(x) = {datos['candidata']}"
    return resultado | {"grafica": grafica, "tabla": tabla, "enunciado": enunciado,
                        "formula_resultado": metodo not in ("verificar", "clasificar") and resultado["estado"] == "exacto"}
