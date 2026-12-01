"""Punto medio y selección manual del subintervalo (diapositivas 3 y 6).

El criterio de parada es la longitud del intervalo. Cada fila informa además el error
absoluto aproximado |cᵢ − cᵢ₋₁|, que compara dos aproximaciones sucesivas: no decide la
parada ni es la distancia a la raíz, y no existe en la primera iteración.
"""

from .funciones_reales import SignoIncierto
from .metodos_cerrados import MAX_ITERACIONES, TOLERANCIA as PRECISION, distancia_superior, preparar_intervalo
from .resultados_raices import ClasificacionRaices as Clasificacion
from .tolerancias import ABSOLUTO, cota_relativa_intervalo, motivo_cero


def biseccion(funcion, a, b, precision=PRECISION, max_iteraciones=MAX_ITERACIONES, *, criterio=ABSOLUTO):
    """Biseca [a, b] y devuelve un diccionario serializable con la tabla y su conclusión.

    `preparar_intervalo` valida los parámetros (ValueError) y la aplicabilidad: dominio,
    continuidad y cambio de signo en los extremos; si fallan, no hay filas y `c` es None.
    Converge con un cero verificado ("exacta") o cuando la longitud b − a del intervalo
    actualizado es estrictamente menor que `precision` ("longitud"). `c`, `fc` y `residuo`
    se vuelven a evaluar al terminar. Estados y claves de cada fila: docs/biseccion.md.
    """
    inicial, precision, impedimento = preparar_intervalo(funcion, a, b, precision, max_iteraciones, criterio=criterio)
    a, b, fa, fb = (inicial[k] for k in ("a", "b", "fa", "fb"))
    filas = []

    def resultado(c, estado, mensaje, clasificacion=None):
        fc = (fa if c == a else fb) if c is not None else None
        longitud = distancia_superior(a, b)
        evidencia = "sin_certificar" if impedimento else "cero_verificado" if a == b else "continuidad_y_signos"
        convergio = estado in ("exacta", "longitud", "tolerancia")
        clasificacion = clasificacion or (Clasificacion.RAIZ_APROXIMADA if convergio else Clasificacion.SIN_CONVERGENCIA)
        return {"clasificacion": clasificacion, "inicial": inicial, "max_iteraciones": max_iteraciones,
                "c": c, "fc": fc, "residuo": abs(fc) if fc is not None else None, "a": a, "b": b, "fa": fa, "fb": fb,
                "longitud": longitud, "precision": precision, "iteraciones": filas,
                "evidencia_raiz": evidencia, "intervalo_certificado": None if impedimento else [a, b],
                "cota": longitud if convergio or evidencia == "cero_verificado" else None,
                "error_absoluto": filas[-1]["error_absoluto"] if filas and filas[-1]["c"] == c else None,
                "criterio": criterio,
                "valor_criterio": (longitud if criterio == ABSOLUTO else cota_relativa_intervalo(a, b, c))
                if c is not None else None,
                "estado": estado, "convergio": convergio, "mensaje": mensaje}

    if impedimento:
        estado, clasificacion, mensaje = impedimento
        return resultado(None, estado, mensaje, clasificacion)

    if fa == 0 or fb == 0:
        c = a if fa == 0 else b
        a = b = c
        fa = fb = 0.
        return resultado(c, *motivo_cero(criterio, c, "Raíz verificada en un extremo: f(c) = 0."))
    anterior = None
    for i in range(1, max_iteraciones + 1):
        c = a + (b - a) / 2
        if c == a or c == b:
            return resultado(c, "estancamiento", "No converge a la precisión pedida: se alcanzó el límite de los números de máquina.")
        try:
            _, fc = funcion.evaluar_signo(c)
        except (SignoIncierto, OverflowError):
            return resultado(anterior, "signo_incierto", "No pudimos certificar el signo del punto medio. Se conserva el último intervalo verificado.")
        except ValueError as error:
            return resultado(anterior, "evaluacion", str(error))
        # Diferencia de dos puntos del intervalo: finita y exacta salvo el redondeo de la resta.
        error = None if anterior is None else abs(c - anterior)
        fila = {"i": i, "a": a, "b": b, "c": c, "fa": fa, "fb": fb, "fc": fc,
                "error_absoluto": error}
        filas.append(fila)
        if fc == 0:
            a = b = c
            fa = fb = fc
        elif (fa < 0) != (fc < 0):
            b, fb = c, fc
        else:
            a, fa = c, fc
        longitud = distancia_superior(a, b)
        fila.update({"nuevo_a": a, "nuevo_b": b, "longitud": longitud})
        medida = longitud if criterio == ABSOLUTO else cota_relativa_intervalo(a, b, c)
        fila["valor_criterio"] = medida
        if fc == 0:
            return resultado(c, *motivo_cero(criterio, c, "Se verificó que f(c) = 0."))
        if medida is not None and medida < precision:
            if criterio == ABSOLUTO:
                return resultado(c, "longitud", "Convergencia por longitud del intervalo, con dominio y cambio de signo verificados.")
            return resultado(c, "tolerancia", "La cota relativa del error es menor que la tolerancia; se verificó el intervalo.")
        anterior = c
    if medida is None:
        return resultado(c, "criterio_indefinido", "No se pudo calcular la cota relativa: el intervalo contiene cero o su distancia a cero es demasiado pequeña.")
    return resultado(c, "limite", "No converge a la precisión pedida: se alcanzó el máximo de iteraciones.")
