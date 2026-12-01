"""Newton-Raphson explícito con derivación automática y trazabilidad de cada tangente."""

from fractions import Fraction

from .derivacion_real import DerivadaReal
from .funciones_reales import finito
from .metodos_cerrados import MAX_ITERACIONES, TOLERANCIA, validar_tolerancia_raices
from .resultados_raices import ClasificacionRaices as Clasificacion
from .resultados_raices import cero_verificado, impedimento_paso_abierto, intervalo_paso_abierto
from .tolerancias import ABSOLUTO, medida_relativa, motivo_cero


def newton_raphson(funcion, x0, tolerancia=TOLERANCIA, max_iteraciones=MAX_ITERACIONES, *, criterio=ABSOLUTO):
    """Itera Newton-Raphson desde x₀ y devuelve un diccionario serializable con la tabla y su conclusión.

    La derivada se obtiene de `funcion` con `DerivadaReal`, así que solo admite el subconjunto
    derivable de `FuncionReal`; si no se puede, el `estado` es "derivacion". Parámetros inválidos
    (tolerancia inválida o iteraciones fuera de 1–1000) lanzan ValueError. El criterio
    de convergencia es el mismo de `secante`: cero de máquina, o cambio y residuo dentro de la
    tolerancia sin objeción de `impedimento_paso_abierto`. A diferencia de Secante, el estado de
    Newton es una sola abscisa: repetir una aproximación anterior ya es un ciclo ("oscilacion").
    Estados y claves de cada fila: docs/newton-raphson.md.
    """
    x0 = finito(x0)
    tolerancia = validar_tolerancia_raices(tolerancia, criterio)
    tolerancia_residuo = tolerancia if criterio == ABSOLUTO else TOLERANCIA
    if type(max_iteraciones) is not int or not 1 <= max_iteraciones <= 1000:
        raise ValueError("El máximo de iteraciones debe ser un entero entre 1 y 1000.")
    x, fx = x0, None
    derivada = intento_final = None
    filas, visitados = [], {x}

    def resultado(estado, mensaje, evidencia="sin_certificar", intervalo=None):
        convergio = estado in ("exacta", "tolerancia")
        if convergio and evidencia != "sin_certificar":
            clasificacion = Clasificacion.RAIZ_APROXIMADA
        elif convergio or estado == "cero_no_verificado":
            clasificacion = Clasificacion.APROXIMACION_SIN_CERTIFICAR
        elif estado == "sin_raices":
            clasificacion = Clasificacion.SIN_RAICES_DEMOSTRADO
        elif not filas and estado in ("derivada", "dominio_inicial", "dominio_derivada", "derivacion"):
            clasificacion = Clasificacion.NO_APLICABLE
        else:
            clasificacion = Clasificacion.SIN_CONVERGENCIA
        verificado = finito(funcion(x)) if fx is not None else None
        return {"clasificacion": clasificacion, "derivada": derivada.texto if derivada else None,
                "x": x if verificado is not None else None, "fx": verificado, "x0": x0,
                "residuo": abs(verificado) if verificado is not None else None,
                "tolerancia": tolerancia, "max_iteraciones": max_iteraciones,
                "criterio": criterio, "tolerancia_residuo": tolerancia_residuo,
                "valor_criterio": filas[-1]["valor_criterio"] if filas else None,
                "iteraciones": filas, "intento_final": intento_final, "estado": estado,
                "convergio": convergio, "mensaje": mensaje,
                "evidencia_raiz": evidencia, "intervalo_certificado": [x, x] if evidencia == "cero_verificado" else intervalo,
                "cota": 0. if evidencia == "cero_verificado" else None,
                "error_absoluto": filas[-1]["error_absoluto"] if filas else None}

    def resultado_cero():
        if cero_verificado(funcion, x):
            estado, mensaje = motivo_cero(criterio, x, "Se verificó que f(x) = 0.")
            return resultado(estado, mensaje, "cero_verificado")
        return resultado("cero_no_verificado", "La evaluación numérica dio cero. No pudimos verificar que el punto sea una raíz.")

    try:
        derivada = DerivadaReal(funcion)
    except (ValueError, ArithmeticError) as error:
        return resultado("derivacion", f"No se pudo obtener la derivada real de esta expresión. {error}")
    try:
        fx = funcion(x0)
    except ValueError as error:
        return resultado("dominio_inicial", str(error))

    if fx == 0:
        return resultado_cero()
    for i in range(1, max_iteraciones + 1):
        intento_final = {"i": i, "xn": x, "fxn": fx, "dfxn": None, "siguiente": None,
                         "fsiguiente": None, "residuo": None, "error_absoluto": None}
        try:
            dfx = finito(derivada(x))
        except ValueError as error:
            return resultado("dominio_derivada", f"No pudimos evaluar la fórmula de la derivada en la aproximación actual. {error}")
        intento_final["dfxn"] = dfx
        if dfx == 0:
            return resultado("derivada", "La derivada es cero: la tangente no permite calcular otra aproximación.")
        try:
            # La resta racional evita desbordamientos intermedios y cancelación innecesaria.
            nuevo = finito(Fraction(x) - Fraction(fx) / Fraction(dfx))
            cambio = finito(abs(Fraction(nuevo) - Fraction(x)))
        except (ValueError, ArithmeticError):
            return resultado("divergencia", "La pendiente es demasiado pequeña respecto de f(x), o el salto excede el rango de máquina.")
        medida = cambio if criterio == ABSOLUTO else medida_relativa(cambio, nuevo)
        intento_final.update(siguiente=nuevo, error_absoluto=cambio, valor_criterio=medida)
        try:
            fnuevo = finito(funcion(nuevo))
        except ValueError as error:
            return resultado("dominio", f"El siguiente corte de la tangente no se pudo evaluar. {error} Se conserva la última aproximación válida.")
        intento_final.update(fsiguiente=fnuevo, residuo=abs(fnuevo))
        filas.append(intento_final)
        intento_final = None
        repetido = nuevo in visitados
        quieto = nuevo == x
        anterior, x, fx = x, nuevo, fnuevo
        if fx == 0:
            return resultado_cero()
        if quieto:
            return resultado("estancamiento", "La máquina repite la aproximación sin obtener cero; no se declara convergencia.")
        if repetido:
            return resultado("oscilacion", "Se repite una aproximación anterior: el método entró en un ciclo sin convergencia.")
        if medida is not None and medida <= tolerancia and abs(fx) <= tolerancia_residuo:
            impedimento = impedimento_paso_abierto(funcion, anterior, x)
            if impedimento:
                return resultado(*impedimento)
            intervalo = intervalo_paso_abierto(funcion, anterior, x)
            evidencia = "sin_certificar" if intervalo is None else "continuidad_y_signos"
            mensaje = "El cambio seleccionado y el residuo cumplen sus tolerancias."
            if evidencia == "sin_certificar":
                mensaje += " Estos valores no establecen que exista una raíz."
            return resultado("tolerancia", mensaje, evidencia, intervalo)
        visitados.add(x)
    if medida is None:
        return resultado("criterio_indefinido", "El cambio relativo queda indefinido; revisa la escala o elige el criterio absoluto.")
    return resultado("limite", "Se alcanzó el máximo de iteraciones sin cumplir el criterio de convergencia; puede haber divergencia u oscilación.")
