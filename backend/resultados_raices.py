"""Clasificaciones que comparten los métodos de raíces y la exploración."""

from enum import StrEnum

from .funciones_reales import FuncionReal


class ClasificacionRaices(StrEnum):
    """Conclusión común de los métodos de raíces y de la exploración gráfica.

    `estado` es el motivo de parada propio de cada método; la clasificación es lo que la
    interfaz puede afirmar a partir de él. La tabla de cuándo se emite cada valor está en
    docs/newton-raphson.md.
    """

    ENTRADA_INVALIDA = "entrada_invalida"
    NO_APLICABLE = "no_aplicable"
    RAIZ_APROXIMADA = "raiz_aproximada"
    SIN_CONVERGENCIA = "sin_convergencia"
    APROXIMACION_SIN_CERTIFICAR = "aproximacion_sin_certificar"
    SIN_RAICES_DEMOSTRADO = "sin_raices_demostrado"
    EXPLORACION_NO_CONCLUYENTE = "exploracion_no_concluyente"
    INDICIOS_NUMERICOS = "indicios_numericos"


def impedimento_paso_abierto(funcion, *puntos):
    """Descartar falsos positivos cuando el cambio y el residuo son pequeños."""
    if not isinstance(funcion, FuncionReal):
        return None
    if funcion.excluye_cero():
        return ("sin_raices", "La expresión no puede valer cero en su dominio real, según sus signos.")
    try:
        funcion.certificar_intervalo(min(puntos), max(puntos))
    except ValueError as error:
        return ("continuidad", f"No pudimos verificar la continuidad en el último paso. {error}")
    return None


def intervalo_paso_abierto(funcion, *puntos):
    """Solo se llama después de certificar la continuidad del último paso."""
    if not isinstance(funcion, FuncionReal):
        return None
    try:
        signos = {funcion.evaluar_signo(p)[0] for p in puntos}
    except (ValueError, OverflowError):
        return None
    return [min(puntos), max(puntos)] if 0 in signos or signos == {-1, 1} else None


def cero_verificado(funcion, x):
    if isinstance(funcion, FuncionReal):
        try:
            return funcion.evaluar_signo(x)[0] == 0
        except (ValueError, OverflowError):
            pass
    return False


def evidencia_muestreo(ordenadas):
    """Contar indicios numéricos a partir de muestras con sus huecos preservados."""
    ceros = ordenadas.count(0)
    cambios = sum(a is not None and b is not None and a != 0 and b != 0 and (a < 0) != (b < 0)
                  for a, b in zip(ordenadas, ordenadas[1:]))
    clasificacion = (ClasificacionRaices.INDICIOS_NUMERICOS if ceros or cambios
                     else ClasificacionRaices.EXPLORACION_NO_CONCLUYENTE)
    return {"clasificacion": clasificacion,
            "evidencia": {"muestras_validas": len(ordenadas) - ordenadas.count(None),
                          "ceros_calculados": ceros, "cambios_de_signo": cambios}}
