"""Método de la secante explícito: dos aproximaciones, la recta que las une y su corte con el eje x.

xₙ₊₁ = xₙ − f(xₙ)·(xₙ − xₙ₋₁) / [f(xₙ) − f(xₙ₋₁)]. No exige cambio de signo: x₀ y x₁ no son
extremos de un intervalo, solo los dos primeros puntos de la recta.
"""

from fractions import Fraction

from .funciones_reales import finito
from .metodos_cerrados import MAX_ITERACIONES, TOLERANCIA, validar_tolerancia_raices
from .resultados_raices import ClasificacionRaices as Clasificacion
from .resultados_raices import cero_verificado, impedimento_paso_abierto, intervalo_paso_abierto
from .tolerancias import ABSOLUTO, medida_relativa, motivo_cero

# Por debajo de esta fracción de |f| la diferencia f(xₙ) − f(xₙ₋₁) es del orden del redondeo de
# las evaluaciones (unas miles de ulp): la pendiente de la secante ya no significa nada.
DENOMINADOR_RELATIVO = 1e-12


def _flotante(valor):
    """Cifra para mostrar; None si no cabe en un float (solo afecta a la lectura)."""
    try:
        return finito(valor)
    except (ValueError, ArithmeticError):
        return None


def secante(funcion, x0, x1, tolerancia=TOLERANCIA, max_iteraciones=MAX_ITERACIONES, *, criterio=ABSOLUTO):
    """Itera la secante desde x₀ ≠ x₁ y devuelve un diccionario serializable con la tabla y su conclusión.

    `funcion` recibe y devuelve floats; cada corte se calcula con diferencias racionales exactas y
    solo el resultado se redondea a float. Parámetros inválidos (x₀ = x₁, tolerancia inválida, iteraciones fuera de 1–1000) lanzan ValueError. Converge (`estado` "exacta" o
    "tolerancia", `convergio=True`) si f(x) = 0 en máquina, o si el cambio |xₙ₊₁ − xₙ| y el residuo
    |f(xₙ₊₁)| no superan la tolerancia y `impedimento_paso_abierto` no objeta el último paso.
    `x`, `fx` y `residuo` se vuelven a evaluar al terminar (None si no hubo evaluación válida).
    `iteraciones` reúne los pasos completos; `intento_final`, el paso interrumpido o None.
    Estados y claves de cada fila: docs/secante.md; clasificaciones: `ClasificacionRaices`.
    """
    x0, x1 = finito(x0), finito(x1)
    if x0 == x1:
        raise ValueError("x₀ y x₁ deben ser distintos: la secante necesita dos puntos.")
    tolerancia = validar_tolerancia_raices(tolerancia, criterio)
    tolerancia_residuo = tolerancia if criterio == ABSOLUTO else TOLERANCIA
    if type(max_iteraciones) is not int or not 1 <= max_iteraciones <= 1000:
        raise ValueError("El máximo de iteraciones debe ser un entero entre 1 y 1000.")
    x, fx = x1, None
    filas, intento_final = [], None

    def resultado(estado, mensaje, evidencia="sin_certificar", intervalo=None):
        convergio = estado in ("exacta", "tolerancia")
        if convergio and evidencia != "sin_certificar":
            clasificacion = Clasificacion.RAIZ_APROXIMADA
        elif convergio or estado == "cero_no_verificado":
            clasificacion = Clasificacion.APROXIMACION_SIN_CERTIFICAR
        elif estado == "sin_raices":
            clasificacion = Clasificacion.SIN_RAICES_DEMOSTRADO
        elif not filas and estado in ("dominio_inicial", "denominador", "denominador_pequeno"):
            clasificacion = Clasificacion.NO_APLICABLE
        else:
            clasificacion = Clasificacion.SIN_CONVERGENCIA
        verificado = finito(funcion(x)) if fx is not None else None
        return {"clasificacion": clasificacion, "x": x if verificado is not None else None,
                "fx": verificado, "x0": x0, "x1": x1,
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

    evaluaciones = []
    for nombre, punto in (("x₀", x0), ("x₁", x1)):
        try:
            evaluaciones.append(finito(funcion(punto)))
        except (ValueError, ArithmeticError) as error:
            return resultado("dominio_inicial", f"No se puede evaluar f({nombre}). {error}")
    xa, fa = x0, evaluaciones[0]
    fx = evaluaciones[1]
    if fx == 0:
        return resultado_cero()
    if fa == 0:
        x, fx = x0, fa
        return resultado_cero()
    # El estado es la pareja ordenada (xₙ₋₁, xₙ): una abscisa que reaparece con otra compañera
    # define otra recta y puede dar un punto nuevo. Solo una pareja repetida cierra un ciclo.
    parejas_visitadas = {(x0, x1)}

    for i in range(1, max_iteraciones + 1):
        intento_final = {"i": i, "anterior": xa, "fanterior": fa, "actual": x, "factual": fx,
                         "numerador": None, "denominador": None, "siguiente": None,
                         "fsiguiente": None, "residuo": None, "error_absoluto": None}
        # Aritmética racional: la diferencia y el producto son exactos; solo el resultado se redondea.
        denominador = Fraction(fx) - Fraction(fa)
        numerador = Fraction(fx) * (Fraction(x) - Fraction(xa))
        intento_final.update(numerador=_flotante(numerador), denominador=_flotante(denominador))
        if denominador == 0:
            return resultado("denominador", "f(xₙ) − f(xₙ₋₁) = 0: la secante es horizontal y no corta el eje x.")
        if abs(denominador) <= DENOMINADOR_RELATIVO * max(abs(Fraction(fa)), abs(Fraction(fx))):
            return resultado("denominador_pequeno", "f(xₙ) − f(xₙ₋₁) es casi nulo frente a f: la pendiente de la "
                                                     "secante queda dominada por el redondeo y el paso no es fiable.")
        try:
            nuevo = finito(Fraction(x) - numerador / denominador)
            cambio = finito(abs(Fraction(nuevo) - Fraction(x)))
        except (ValueError, ArithmeticError):
            return resultado("divergencia", "La secante es casi horizontal: su corte con el eje x excede el rango de máquina.")
        medida = cambio if criterio == ABSOLUTO else medida_relativa(cambio, nuevo)
        intento_final.update(siguiente=nuevo, error_absoluto=cambio, valor_criterio=medida)
        try:
            fnuevo = finito(funcion(nuevo))
        except ValueError as error:
            return resultado("dominio", f"El corte de la secante no se pudo evaluar. {error} Se conserva la última aproximación válida.")
        except ArithmeticError:
            return resultado("dominio", "El corte de la secante produjo un error aritmético. Se conserva la última aproximación válida.")
        intento_final.update(fsiguiente=fnuevo, residuo=abs(fnuevo))
        filas.append(intento_final)
        intento_final = None
        pareja_siguiente = (x, nuevo)
        pareja_repetida = pareja_siguiente in parejas_visitadas
        quieto = nuevo == x
        # Se desplazan los dos puntos: xₙ₋₁ ← xₙ y xₙ ← xₙ₊₁.
        anterior, xa, fa, x, fx = xa, x, fx, nuevo, fnuevo
        if fx == 0:
            return resultado_cero()
        if quieto:
            return resultado("estancamiento", "La máquina repite la aproximación sin obtener cero; no se declara convergencia.")
        if pareja_repetida:
            return resultado("oscilacion", "Se repite una pareja de aproximaciones consecutivas: el método entró en un ciclo sin convergencia.")
        # Un cambio pequeño no basta: el residuo también debe cumplir la tolerancia.
        if medida is not None and medida <= tolerancia and abs(fx) <= tolerancia_residuo:
            impedimento = impedimento_paso_abierto(funcion, anterior, xa, x)
            if impedimento:
                return resultado(*impedimento)
            intervalo = intervalo_paso_abierto(funcion, anterior, xa, x)
            evidencia = "sin_certificar" if intervalo is None else "continuidad_y_signos"
            mensaje = "El cambio seleccionado y el residuo cumplen sus tolerancias."
            if evidencia == "sin_certificar":
                mensaje += " Estos valores no establecen que exista una raíz."
            return resultado("tolerancia", mensaje, evidencia, intervalo)
        parejas_visitadas.add(pareja_siguiente)
    if medida is None:
        return resultado("criterio_indefinido", "El cambio relativo queda indefinido; revisa la escala o elige el criterio absoluto.")
    return resultado("limite", "Se alcanzó el máximo de iteraciones sin cumplir el criterio de convergencia; puede haber divergencia u oscilación.")
