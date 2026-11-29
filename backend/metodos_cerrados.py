"""Validación y condiciones de aplicabilidad de los métodos cerrados."""

from fractions import Fraction
from math import inf, nextafter

from .funciones_reales import DominioReal, SignoIncierto, finito
from .resultados_raices import ClasificacionRaices as Clasificacion
from .tolerancias import ABSOLUTO, validar_criterio


TOLERANCIA = 0.0001
MAX_ITERACIONES = 200


def validar_tolerancia_raices(tolerancia, criterio, magnitud="tolerancia"):
    validar_criterio(criterio)
    tolerancia = finito(tolerancia)
    if criterio == ABSOLUTO and not 0 < tolerancia <= TOLERANCIA:
        raise ValueError(f"La {magnitud} debe ser positiva y no mayor que 0.0001.")
    if tolerancia <= 0:
        raise ValueError(f"La {magnitud} debe ser positiva.")
    return tolerancia


def distancia_superior(a, b):
    distancia = abs(Fraction(a) - Fraction(b))
    redondeada = float(distancia)
    return nextafter(redondeada, inf) if redondeada < distancia else redondeada


def preparar_intervalo(funcion, a, b, tolerancia, max_iteraciones, magnitud="precisión", *, criterio=ABSOLUTO):
    """Valida los parámetros de un método cerrado y comprueba si puede comenzar en [a, b].

    Devuelve `(inicial, tolerancia, impedimento)`. `inicial` guarda a, b y sus imágenes (None si
    no se pudieron evaluar). `impedimento` es None si el método puede iterar o una terna
    `(estado, clasificacion, mensaje)` si el dominio, la continuidad o los signos de los extremos
    lo impiden. Parámetros inválidos lanzan ValueError; `magnitud` nombra la tolerancia en el mensaje.
    """
    a, b = finito(a), finito(b)
    tolerancia = validar_tolerancia_raices(tolerancia, criterio, magnitud)
    if a >= b:
        raise ValueError("El extremo a debe ser menor que b.")
    if type(max_iteraciones) is not int or not 1 <= max_iteraciones <= 1000:
        raise ValueError("El máximo de iteraciones debe ser un entero entre 1 y 1000.")
    finito(b - a)
    inicial = {"a": a, "b": b, "fa": None, "fb": None}
    try:
        funcion.certificar_intervalo(a, b)
    except (DominioReal, SignoIncierto) as error:
        incierto = isinstance(error, SignoIncierto)
        inicial["dominio"] = "incierto" if incierto else "fuera_dominio"
        # El rango de la gráfica puede sugerir dónde modificar la entrada.
        try:
            funcion.rango(a, b)
        except ValueError as diagnostico:
            error = diagnostico
        prefijo = "No pudimos certificar la continuidad. " if incierto else ""
        return inicial, tolerancia, ("dominio", Clasificacion.NO_APLICABLE, prefijo + str(error))
    inicial["dominio"] = "continuo"
    try:
        _, inicial["fa"] = funcion.evaluar_signo(a)
        _, inicial["fb"] = funcion.evaluar_signo(b)
    except (SignoIncierto, OverflowError) as error:
        return inicial, tolerancia, ("signo_incierto", Clasificacion.NO_APLICABLE,
                                   f"No pudimos certificar los signos de los extremos. {error}")
    fa, fb = inicial["fa"], inicial["fb"]

    # Comparar signos sin multiplicar evita desbordamiento y subdesbordamiento.
    if fa != 0 and fb != 0 and (fa < 0) == (fb < 0):
        estado = "sin_cambio_de_signo"
        mensaje = "Los extremos tienen el mismo signo. El método no puede continuar con estos extremos."
        if funcion.signo_estricto(a, b):
            return inicial, tolerancia, (estado, Clasificacion.SIN_RAICES_DEMOSTRADO,
                mensaje + " La expresión mantiene un signo estricto en todo el intervalo, lo que demuestra que no tiene raíces allí.")
        return inicial, tolerancia, (estado, Clasificacion.NO_APLICABLE,
            mensaje + " Este resultado deja abierta la existencia de raíces dentro del intervalo.")
    return inicial, tolerancia, None
