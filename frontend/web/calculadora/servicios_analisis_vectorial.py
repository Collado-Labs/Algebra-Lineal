"""Presentación y muestreo de campos y curvas de Análisis vectorial."""

import math

from backend.polinomios import FueraDeDominio, PresupuestoPolinomio


def _muestra(funciones, **valores):
    try:
        resultado = [float(f.evaluar(**valores)) for f in funciones]
        return resultado if all(math.isfinite(n) and abs(n) < 1e10 for n in resultado) else None
    except (ArithmeticError, ValueError):
        return None


def _flecha(x, y, dx, dy):
    punta = [x + dx, y + dy]
    izquierda = [punta[0] - .31 * dx - .18 * dy, punta[1] - .31 * dy + .18 * dx]
    derecha = [punta[0] - .31 * dx + .18 * dy, punta[1] - .31 * dy - .18 * dx]
    return [[x, y], punta, izquierda, punta, derecha, None]


def _campo(visual):
    funciones = visual["funciones"]
    punto = list(map(float, visual["punto"]))
    if any(abs(n) > 1e6 for n in punto):
        return None, None
    x0, y0 = punto[:2]
    tres = len(punto) == 3
    z = punto[2] if tres else 0.
    rejilla = []
    for i in range(-5, 6):
        x = x0 + .7 * i
        for j in range(-5, 6):
            y = y0 + .7 * j
            f = _muestra(funciones, x=x, y=y, z=z)
            if f is not None:
                rejilla.append((i, j, x, y, f, math.hypot(*f[:2])))
    maximo = max((fila[-1] for fila in rejilla), default=0)
    flechas, ceros, tabla = [], [], []
    for i, j, x, y, f, norma in rejilla:
        if norma:
            escala = .49 / maximo
            flechas.extend(_flecha(x, y, escala * f[0], escala * f[1]))
        else:
            ceros.append([x, y])
        if j == 0 and i % 2 == 0:
            tabla.append([f"{n:.6g}" for n in (*((x, y, z) if tres else (x, y)), *f)])
    series = []
    if flechas:
        series.append({"tipo": "campo", "nombre": "Vectores proyectados" if tres else "Vectores del campo", "puntos": flechas})
    if ceros:
        series.append({"tipo": "puntos", "nombre": "Proyección nula" if tres else "Campo nulo", "puntos": ceros})
    desc = "La punta indica dirección y sentido. La longitud compara las magnitudes de las componentes representadas."
    if tres:
        desc += f" Se proyectan (P, Q) sobre el plano a la altura z = {z:.6g}. La tabla incluye R."
    encabezado = [f"{n} (≈)" for n in ("x", "y", "z", "P", "Q", "R") if tres or n not in {"z", "R"}]
    return ({"titulo": "Plano del campo vectorial", "descripcion": desc,
             "x": [x0 - 4, x0 + 4], "y": [y0 - 4, y0 + 4], "series": series} if series else None,
            {"encabezado": encabezado, "filas": tabla} if tabla else None)


def _limites(rango):
    inicio, final = min(rango), max(rango)
    espacio = max((final - inicio) * .12, max(abs(inicio), abs(final)) * 1e-10, .001)
    return [inicio - espacio, final + espacio]


def _curva(visual):
    funciones = visual["funciones"]
    a, b = map(float, visual["intervalo"])
    if not all(math.isfinite(x) for x in (a, b)) or max(abs(a), abs(b)) > 1e8:
        return None, None
    puntos = []
    tabla = []
    for i in range(121):
        t = a + (b - a) * i / 120
        muestra = _muestra(funciones, t=t)
        puntos.append(muestra[:2] if muestra is not None else None)
        if muestra is not None and i % 30 == 0:
            tabla.append([f"{n:.6g}" for n in (t, *muestra)])
    visibles = [p for p in puntos if p is not None]
    if not visibles:
        return None, None
    rx, ry = (_limites(rango) for rango in zip(*visibles))
    minimo = min(rx[1] - rx[0], ry[1] - ry[0])
    maximo = max(rx[1] - rx[0], ry[1] - ry[0])
    if minimo < maximo / 4:
        estrecho = rx if rx[1] - rx[0] < ry[1] - ry[0] else ry
        centro = (estrecho[0] + estrecho[1]) / 2
        estrecho[:] = [centro - maximo / 8, centro + maximo / 8]
    series = [{"tipo": "curva", "nombre": "Trayectoria", "puntos": puntos}]
    extremos = [p for p in (puntos[0], puntos[-1]) if p is not None]
    if extremos:
        series.append({"tipo": "puntos", "nombre": "Extremos del recorrido", "puntos": extremos})
    if "posicion" in visual and min(a, b) <= visual["parametro"] <= max(a, b):
        cantidades = (*visual["posicion"][:2], *visual["tangente"][:2])
        if all(abs(n) < 1e10 for n in cantidades):
            x, y, dx, dy = map(float, cantidades)
            norma = math.hypot(dx, dy)
            series.append({"tipo": "puntos", "nombre": "Posición evaluada", "puntos": [[x, y]]})
            if norma:
                escala = .13 * maximo / norma
                series.append({"tipo": "campo", "nombre": "Sentido de la velocidad", "puntos": _flecha(x, y, dx * escala, dy * escala)})
    tres = len(funciones) == 3
    encabezado = [f"{n} (≈)" for n in ("t", "x", "y", *(["z"] if tres else []))]
    descripcion = "Las filas se leen en el orden de recorrido del parámetro."
    if tres:
        descripcion += " El dibujo proyecta la trayectoria sobre el plano xy. La tabla conserva la coordenada z."
    if "tangente" in visual:
        descripcion += " La flecha, cuando es visible, indica el sentido de la velocidad proyectada."
    return ({"titulo": "Plano de la trayectoria", "descripcion": descripcion, "x": rx, "y": ry, "series": series},
            {"encabezado": encabezado, "filas": tabla})


def presentar_analisis(calcular, datos, enunciado):
    """Convierte objetos matemáticos a datos archivables. La reapertura usa esos datos."""
    try:
        resultado = calcular(datos)
    except (FueraDeDominio, PresupuestoPolinomio) as error:
        es_presupuesto = isinstance(error, PresupuestoPolinomio)
        return {"titulo": "Presupuesto de cálculo agotado" if es_presupuesto else "Dominio fuera del alcance",
                "estado": "sin_certificar", "respuesta": str(error), "formula_resultado": False,
                "restricciones": [], "pasos": [], "enunciado": enunciado,
                "caso": "presupuesto" if es_presupuesto else "fuera_dominio"}
    visual = resultado.pop("visual")
    plano, tabla = (None, None)
    if visual:
        plano, tabla = (_campo if visual["tipo"] == "campo" else _curva)(visual)
    respuestas = [{"rotulo": rotulo, "valor": valor} for rotulo, valor in resultado["respuestas"].items()]
    resultado["respuestas"] = respuestas
    resumen = respuestas[0]
    return resultado | {"enunciado": enunciado, "respuesta": f"{resumen['rotulo']} = {resumen['valor']}",
                        "grafica": plano, "tabla": tabla}
