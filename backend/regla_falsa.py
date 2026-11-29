"""Regla falsa clásica con error absoluto aproximado y confirmación por signos."""

from fractions import Fraction
import math

from .funciones_reales import FuncionReal, SignoIncierto, finito
from .metodos_cerrados import MAX_ITERACIONES, TOLERANCIA, distancia_superior, preparar_intervalo
from .resultados_raices import ClasificacionRaices as Clasificacion
from .tolerancias import ABSOLUTO, medida_relativa, motivo_cero


def interseccion_secante(a, b, fa, fb):
    """Corte con el eje x de la recta que une (a, f(a)) y (b, f(b))."""
    try:
        # Interpolar los floats como racionales evita desbordamiento y cancelación intermedios.
        a, b, fa, fb = map(Fraction, (a, b, fa, fb))
        return finito((a * fb - b * fa) / (fb - fa))
    except (ArithmeticError, ValueError) as error:
        raise ValueError("No se puede calcular xr: la recta secante excede el rango de los números de máquina.") from error


def confirmar_cercania(funcion, xr, fxr, a, b, tolerancia):
    """Buscar un cambio de signo a no más de una tolerancia hacia el otro extremo."""
    # Tras la sustitución xr es un extremo; la raíz quedó hacia el extremo opuesto.
    centro, radio = Fraction(xr), Fraction(tolerancia)
    limite = min(centro + radio, Fraction(b)) if xr == a else max(centro - radio, Fraction(a))
    prueba = float(limite)
    # La suma redondeada puede alejar el punto más de la tolerancia solicitada.
    if abs(Fraction(prueba) - centro) > radio:
        prueba = math.nextafter(prueba, xr)
    f_prueba = funcion.evaluar_signo(prueba)[1] if isinstance(funcion, FuncionReal) else funcion(prueba)
    return prueba, f_prueba, f_prueba == 0 or (f_prueba < 0) != (fxr < 0)


def regla_falsa(funcion, a, b, tolerancia=TOLERANCIA, max_iteraciones=MAX_ITERACIONES, *, criterio=ABSOLUTO):
    """Aplica Regla falsa en [a, b] y devuelve un diccionario serializable con la tabla y su conclusión.

    Valida como `biseccion`, mediante `preparar_intervalo`. Converge con un cero verificado
    ("exacta") o cuando Ea = |xrᵢ − xrᵢ₋₁| no supera la tolerancia y un cambio de signo a esa
    distancia de xr confirma una raíz ("tolerancia"); solo entonces `cota` acota |xr − raíz|.
    Sin esa confirmación sigue iterando; si se agotan las iteraciones con Ea ya pequeño, el
    estado es "estancamiento", no convergencia.
    Estados y claves de cada fila: docs/regla-falsa.md.
    """
    inicial, tolerancia, impedimento = preparar_intervalo(funcion, a, b, tolerancia, max_iteraciones, "tolerancia", criterio=criterio)
    a, b, fa, fb = (inicial[k] for k in ("a", "b", "fa", "fb"))
    filas = []

    def resultado(xr, estado, mensaje, clasificacion=None):
        fxr = (fa if xr == a else fb) if xr is not None else None
        ultima = filas[-1] if filas and filas[-1]["xr"] == xr else {}
        convergio = estado in ("exacta", "tolerancia")
        clasificacion = clasificacion or (Clasificacion.RAIZ_APROXIMADA if convergio else Clasificacion.SIN_CONVERGENCIA)
        evidencia = "sin_certificar" if impedimento else "cero_verificado" if a == b else "continuidad_y_signos"
        intervalo = None if impedimento else [a, b]
        cota = 0. if evidencia == "cero_verificado" else None
        if estado == "tolerancia":
            cota = distancia_superior(ultima["prueba"], xr)
            intervalo = sorted((ultima["prueba"], xr))
        return {"clasificacion": clasificacion, "inicial": inicial, "max_iteraciones": max_iteraciones,
                "xr": xr, "fxr": fxr, "residuo": abs(fxr) if fxr is not None else None, "a": a, "b": b, "fa": fa, "fb": fb,
                "longitud": distancia_superior(a, b), "tolerancia": tolerancia, "iteraciones": filas, "estado": estado,
                "convergio": convergio, "mensaje": mensaje,
                "criterio": criterio, "valor_criterio": ultima.get("valor_criterio"),
                "tolerancia_prueba": ultima.get("tolerancia_prueba"),
                "error_absoluto": ultima.get("error_absoluto"), "prueba": ultima.get("prueba"),
                "f_prueba": ultima.get("f_prueba"), "extremo_fijo": ultima.get("extremo_fijo"),
                "veces_fijo": ultima.get("veces_fijo", 0),
                "evidencia_raiz": evidencia, "intervalo_certificado": intervalo, "cota": cota}

    if impedimento:
        estado, clasificacion, mensaje = impedimento
        return resultado(None, estado, mensaje, clasificacion)

    if fa == 0 or fb == 0:
        xr = a if fa == 0 else b
        a = b = xr
        fa = fb = 0.
        return resultado(xr, *motivo_cero(criterio, xr, "Raíz verificada en un extremo: f(xr) = 0."))
    anterior = fijo = None
    veces_fijo = 0
    prueba_incierta = False
    for i in range(1, max_iteraciones + 1):
        xr = interseccion_secante(a, b, fa, fb)
        repetido = not a < xr < b
        if repetido and xr != anterior:
            return resultado(min(max(xr, a), b), "maquina",
                             "No converge a la tolerancia pedida: se alcanzó el límite de los números de máquina.")
        try:
            _, fxr = funcion.evaluar_signo(xr)
        except (SignoIncierto, OverflowError):
            return resultado(anterior, "signo_incierto", "No pudimos certificar el signo de la nueva aproximación. Se conserva el último intervalo verificado.")
        except ValueError as error:
            return resultado(anterior, "evaluacion", str(error))
        error = None if anterior is None else abs(xr - anterior)
        fila = {"i": i, "a": a, "b": b, "fa": fa, "fb": fb, "xr": xr, "fxr": fxr, "error_absoluto": error}
        filas.append(fila)
        if fxr == 0:
            sustituido = None
            a = b = xr
            fa = fb = fxr
        elif (fa < 0) == (fxr < 0):
            sustituido = "a"
            a, fa = xr, fxr
        else:
            sustituido = "b"
            b, fb = xr, fxr
        # Regla Falsa suele mover un solo extremo: se cuenta cuánto lleva quieto el otro.
        quieto = {"a": "b", "b": "a"}.get(sustituido)
        veces_fijo = 0 if quieto is None else veces_fijo + 1 if quieto == fijo else 1
        fijo = quieto
        medida = error if criterio == ABSOLUTO else medida_relativa(error, xr)
        cumple = medida is not None and medida <= tolerancia
        tolerancia_prueba = tolerancia
        if criterio != ABSOLUTO:
            # El extremo opuesto limita el radio incluso con tolerancias relativas grandes.
            tolerancia_prueba = min(b - a, Fraction(tolerancia) * abs(Fraction(xr)))
        prueba = f_prueba = None
        confirmada = False
        if cumple and fxr != 0:
            try:
                prueba, f_prueba, confirmada = confirmar_cercania(funcion, xr, fxr, a, b, tolerancia_prueba)
            except (ValueError, OverflowError):
                prueba_incierta = True
        fila.update({"sustituido": sustituido, "nuevo_a": a, "nuevo_b": b, "extremo_fijo": fijo,
                     "veces_fijo": veces_fijo, "cumple_tolerancia": cumple, "prueba": prueba,
                     "valor_criterio": medida, "tolerancia_prueba": float(tolerancia_prueba),
                     "f_prueba": f_prueba, "confirmada": confirmada})
        if fxr == 0:
            return resultado(xr, *motivo_cero(criterio, xr, "Se verificó que f(xr) = 0."))
        if confirmada:
            return resultado(xr, "tolerancia", "Convergencia: el cambio seleccionado cumple la tolerancia y un cambio de signo confirma una raíz dentro del radio de prueba.")
        if repetido:
            return resultado(xr, "maquina", "El corte se redondeó a un extremo y la prueba de cercanía no confirmó una raíz.")
        anterior = xr
    if criterio != ABSOLUTO and medida is None and len(filas) > 1:
        return resultado(xr, "criterio_indefinido", "El cambio relativo queda indefinido; revisa la escala o elige el criterio absoluto.")
    if cumple and prueba_incierta:
        return resultado(xr, "signo_incierto", "El cambio cumple la tolerancia, pero el signo del punto de prueba no se pudo certificar.")
    if cumple:
        return resultado(xr, "estancamiento", "No converge: el cambio cumple la tolerancia, pero ninguna raíz quedó confirmada dentro del radio de prueba. El método está estancado.")
    return resultado(xr, "limite", "No converge a la tolerancia pedida: se alcanzó el máximo de iteraciones.")
