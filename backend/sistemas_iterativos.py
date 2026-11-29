"""Jacobi y Gauss-Seidel con los despejes de Ax = b en el orden de entrada."""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from numbers import Rational, Real
from sys import float_info

from backend.gauss import aplicar_gauss
from backend.presupuesto_sistemas import validar_dimensiones
from backend.seguridad_numerica import MENSAJE_CALCULO_GRANDE
from backend.sistemas import INCONSISTENTE, SOLUCION_UNICA, clasificar_sistema
from backend.tolerancias import ABSOLUTO, medida_relativa, validar_criterio

METODOS = (("jacobi", "Jacobi"), ("gauss_seidel", "Gauss-Seidel"))
TOLERANCIA = Fraction(1, 10_000)
ITERACIONES_PREDETERMINADAS = 100
ITERACIONES_MAXIMAS = 500


@dataclass(frozen=True)
class Termino:
    columna: int
    coeficiente: float
    usa_nuevo: bool


@dataclass(frozen=True)
class Despeje:
    independiente: float
    diagonal: float
    terminos: tuple[Termino, ...]


@dataclass(frozen=True)
class Iteracion:
    k: int
    x: tuple[float, ...]
    cambio: float | None
    residuo: tuple[Fraction, ...]
    norma_residuo: Fraction
    valor_criterio: Fraction | float | None = None


@dataclass(frozen=True)
class ResultadoIterativo:
    metodo: str
    estado: str
    tolerancia: Fraction
    limite: int
    # Por fila: |aᵢᵢ| y la suma de |aᵢⱼ| con j ≠ i, con los coeficientes exactos ingresados.
    dominancia: tuple[tuple[Fraction, Fraction], ...]
    despejes: tuple[Despeje, ...]
    iteraciones: tuple[Iteracion, ...]
    clasificacion: str
    rango_a: int
    rango_aumentada: int
    criterio: str = ABSOLUTO
    tolerancia_residuo: Fraction = TOLERANCIA

    @property
    def final(self):
        return self.iteraciones[-1] if self.iteraciones else None

    @property
    def filas_no_dominantes(self):
        return tuple(i for i, (diagonal, resto) in enumerate(self.dominancia, 1) if diagonal <= resto)


def _finito(valor, mensaje):
    if isinstance(valor, bool) or not isinstance(valor, Real):
        raise ValueError(mensaje)
    try:
        numero = float(valor)
    except OverflowError:
        raise ValueError(mensaje) from None
    if not isfinite(numero) or (numero == 0 and valor != 0):
        raise ValueError(mensaje)
    return numero


def _vector(valores, n):
    if not isinstance(valores, Sequence) or len(valores) != n:
        raise ValueError(f"El vector debe tener {n} componentes.")
    return tuple(_finito(valor, "A, b y x inicial deben contener números finitos representables.")
                 for valor in valores)


def _exacto(valor):
    return Fraction(valor) if isinstance(valor, Rational) else Fraction(float(valor))


def _clasificar(a, b, dominancia):
    n = len(a)
    if all(diagonal > resto for diagonal, resto in dominancia):
        # La dominancia estricta exacta implica que A es invertible.
        return SOLUCION_UNICA, n, n
    try:
        escalonada, _, pivotes = aplicar_gauss(
            [[*fila, bi] for fila, bi in zip(a, b)], columnas_pivote=n,
        )
    except ValueError as error:
        if str(error) != MENSAJE_CALCULO_GRANDE:
            raise
        raise ValueError("La clasificación exacta supera el presupuesto de cálculo. Reduce el tamaño de los coeficientes.") from error
    clasificacion = clasificar_sistema(escalonada, pivotes, n)
    rango_a = len(pivotes)
    return clasificacion, rango_a, rango_a + (clasificacion == INCONSISTENTE)


def _registrar(k, a, b, x, cambio=None, criterio=ABSOLUTO):
    # Se comprueba el vector realmente obtenido contra los coeficientes ingresados.
    x_exacto = tuple(Fraction(xi) for xi in x)
    residuo = tuple(bi - sum(aij * xj for aij, xj in zip(fila, x_exacto))
                    for fila, bi in zip(a, b))
    norma = max(abs(ri) for ri in residuo)
    if norma > float_info.max:
        return None
    medida = cambio
    if criterio != ABSOLUTO and cambio is not None:
        medida = medida_relativa(Fraction(cambio), max(map(abs, x_exacto)))
    return Iteracion(k, tuple(x), cambio, residuo, norma, medida)


def resolver_iterativo(a, b, metodo, *, inicial=None, tolerancia=TOLERANCIA,
                       max_iteraciones=ITERACIONES_PREDETERMINADAS, criterio=ABSOLUTO):
    """Aplica Jacobi o Gauss-Seidel a Ax = b con los despejes en el orden de filas recibido.

    Las aproximaciones se calculan en float; el residuo b − Ax⁽ᵏ⁾ se calcula con los coeficientes
    exactos ingresados (`Fraction`). `iteraciones[0]` es la entrada (k = 0, con `cambio` None);
    cada fila k ≥ 1 guarda x⁽ᵏ⁾, el cambio máx |xᵢ⁽ᵏ⁾ − xᵢ⁽ᵏ⁻¹⁾| y la norma máxima del residuo.
    Siempre se calcula al menos x⁽¹⁾, aunque x⁽⁰⁾ ya resuelva el sistema. `estado` es
    "convergio" para la parada por tolerancias de cambio y residuo,
    "rango" si la siguiente aproximación no es finita (no se registra) y "limite" al agotar
    `max_iteraciones`. Un sistema incompatible devuelve "incompatible" sin iteraciones.
    La clasificación algebraica es exacta e independiente del motivo de parada. Una diagonal
    nula en un sistema compatible o datos no finitos lanzan ValueError.
    """
    if metodo not in ("jacobi", "gauss_seidel"):
        raise ValueError("Elige Jacobi o Gauss-Seidel.")
    if not isinstance(a, Sequence) or not a:
        raise ValueError("Ingresa una matriz A cuadrada.")
    n = len(a)
    validar_dimensiones(n, n)
    if any(not isinstance(fila, Sequence) or len(fila) != n for fila in a):
        raise ValueError("Jacobi y Gauss-Seidel requieren una matriz A cuadrada.")
    if type(max_iteraciones) is not int or not 1 <= max_iteraciones <= ITERACIONES_MAXIMAS:
        raise ValueError(f"Indica entre 1 y {ITERACIONES_MAXIMAS} iteraciones.")
    mensaje_tolerancia = "La tolerancia debe ser un número finito y positivo."
    if _finito(tolerancia, mensaje_tolerancia) <= 0:
        raise ValueError(mensaje_tolerancia)
    validar_criterio(criterio)
    tolerancia = _exacto(tolerancia)
    tolerancia_residuo = tolerancia if criterio == ABSOLUTO else TOLERANCIA

    a_numerica = tuple(_vector(fila, n) for fila in a)
    b_numerico = _vector(b, n)
    a_exacta = tuple(tuple(_exacto(valor) for valor in fila) for fila in a)
    b_exacto = tuple(_exacto(valor) for valor in b)
    anterior = (0.0,) * n if inicial is None else _vector(inicial, n)
    dominancia = tuple(
        (abs(fila[i]), sum(abs(coef) for j, coef in enumerate(fila) if j != i))
        for i, fila in enumerate(a_exacta)
    )
    clasificacion, rango_a, rango_aumentada = _clasificar(a_exacta, b_exacto, dominancia)
    if clasificacion == INCONSISTENTE:
        return ResultadoIterativo(metodo, "incompatible", tolerancia, max_iteraciones, dominancia, (), (),
                                  clasificacion, rango_a, rango_aumentada, criterio, tolerancia_residuo)

    despejes = []
    for i, fila in enumerate(a_numerica):
        diagonal = fila[i]
        if diagonal == 0:
            raise ValueError(
                f"El coeficiente diagonal de la fila {i + 1} es cero. "
                "Revisa el orden de las ecuaciones."
            )
        terminos = tuple(Termino(j, coef, metodo == "gauss_seidel" and j < i)
                         for j, coef in enumerate(fila) if j != i and coef != 0)
        despejes.append(Despeje(b_numerico[i], diagonal, terminos))

    primera = _registrar(0, a_exacta, b_exacto, anterior)
    if primera is None:
        raise ValueError("El residuo inicial supera el rango numérico. Revisa A, b y el vector inicial.")
    iteraciones = [primera]
    estado = "limite"
    for k in range(1, max_iteraciones + 1):
        nuevo = [0.0] * n
        for i, despeje in enumerate(despejes):
            # Jacobi lee solo x⁽ᵏ⁻¹⁾; Gauss-Seidel toma x⁽ᵏ⁾ de las columnas j < i ya actualizadas.
            suma = sum(t.coeficiente * (nuevo if t.usa_nuevo else anterior)[t.columna]
                       for t in despeje.terminos)
            nuevo[i] = (despeje.independiente - suma) / despeje.diagonal

        cambio = max(abs(nuevo[i] - anterior[i]) for i in range(n))
        fila = (_registrar(k, a_exacta, b_exacto, nuevo, cambio, criterio)
                if all(map(isfinite, (*nuevo, cambio))) else None)
        if fila is None:
            estado = "rango"
            break
        iteraciones.append(fila)
        if fila.valor_criterio is None:
            estado = "criterio_indefinido"
        else:
            estado = "limite"
        if fila.valor_criterio is not None and fila.valor_criterio < tolerancia and fila.norma_residuo < tolerancia_residuo:
            estado = "convergio"
            break
        anterior = fila.x

    return ResultadoIterativo(metodo, estado, tolerancia, max_iteraciones,
                              dominancia, tuple(despejes), tuple(iteraciones), clasificacion, rango_a,
                              rango_aumentada, criterio, tolerancia_residuo)
