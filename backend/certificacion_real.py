"""Cotas exteriores para certificar signos de expresiones reales acotadas."""
import ast
from decimal import Context, Decimal, DecimalException, ROUND_CEILING, ROUND_FLOOR
from fractions import Fraction
from math import factorial, isqrt
import operator


class DominioReal(ValueError):
    """Una operación incumple una condición de su dominio real."""


class SignoIncierto(ValueError):
    """El presupuesto o la envolvente impiden demostrar el signo o el dominio."""


def literal_racional(nodo):
    return getattr(nodo, "racional", None) or Fraction(str(nodo.value))


_OPERACIONES = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                ast.Div: operator.truediv}
_BITS_MAXIMOS = 4096


def racional_exacto(nodo, x=None):
    """Fraction si todo el camino es racional y cabe en el presupuesto."""
    if isinstance(nodo, ast.Constant):
        return literal_racional(nodo)
    if isinstance(nodo, ast.Name):
        return x if nodo.id == "x" else None
    if isinstance(nodo, ast.UnaryOp):
        valor = racional_exacto(nodo.operand, x)
        return -valor if valor is not None and isinstance(nodo.op, ast.USub) else valor
    if isinstance(nodo, ast.Call):
        valor = racional_exacto(nodo.args[0], x)
        if valor is None:
            return None
        nombre = nodo.func.id
        if nombre == "abs":
            return abs(valor)
        if nombre == "sqrt" and valor >= 0:
            a, b = isqrt(valor.numerator), isqrt(valor.denominator)
            if a*a == valor.numerator and b*b == valor.denominator:
                return Fraction(a, b)
        if valor == 0 and nombre in ("sin", "tan", "cos", "exp"):
            return Fraction(int(nombre in ("cos", "exp")))
        if valor == 1 and nombre in ("log", "ln", "log10"):
            return Fraction(0)
        return None
    a, b = racional_exacto(nodo.left, x), racional_exacto(nodo.right, x)
    if a is None or b is None:
        return None
    op = type(nodo.op)
    if op is ast.Pow:
        if b.denominator != 1:
            return None
        if (a == 0 and (b < 0 or b == 0 and getattr(nodo, "exponente_variable", False))):
            raise DominioReal("Potencia fuera del dominio real en una base cero.")
        bits = max(a.numerator.bit_length(), a.denominator.bit_length())
        if a not in (-1, 0, 1) and abs(b.numerator) * bits > _BITS_MAXIMOS:
            return None
        if a in (-1, 0, 1):
            return Fraction((-1 if a == -1 and b.numerator % 2 else 1) if a else int(b == 0))
        valor = a ** b.numerator
    else:
        if op is ast.Div and b == 0:
            raise DominioReal("No se puede dividir entre cero. El denominador se anula en este punto.")
        valor = _OPERACIONES[op](a, b)
    if max(valor.numerator.bit_length(), valor.denominator.bit_length()) <= _BITS_MAXIMOS:
        return valor
    return None


# Dos decimales consecutivos que encierran π. La prueba usa la identidad de Machin
# y el resto de la serie alternante de arctan para verificar ambos extremos.
_PI_INFERIOR = Decimal("3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628034825342117067982148086513282306")
_PI_SUPERIOR = Decimal("3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628034825342117067982148086513282307")
_CERO, _UNO = Decimal(0), Decimal(1)
_UNIDAD = (-_UNO, _UNO)


class EnvolventeReal:
    """Evalúa un AST con redondeo hacia fuera. Una cota nula exige extremos nulos."""

    def __init__(self, precision):
        self.inferior = Context(prec=precision, rounding=ROUND_FLOOR, Emin=-9999, Emax=9999)
        self.superior = Context(prec=precision, rounding=ROUND_CEILING, Emin=-9999, Emax=9999)
        self.cercano = Context(prec=precision, Emin=-9999, Emax=9999)

    @staticmethod
    def negar(a):
        return a[1].copy_negate(), a[0].copy_negate()

    @staticmethod
    def absoluto(a):
        lo, hi = sorted(v.copy_abs() for v in a)
        return (_CERO if a[0] <= 0 <= a[1] else lo), hi

    def sumar(self, a, b):
        return self.inferior.add(a[0], b[0]), self.superior.add(a[1], b[1])

    def multiplicar(self, a, b):
        pares = tuple((x, y) for x in a for y in b)
        return (min(self.inferior.multiply(x, y) for x, y in pares),
                max(self.superior.multiply(x, y) for x, y in pares))

    def dividir(self, a, b, mensaje="No pudimos descartar un denominador cero."):
        if b == (_CERO, _CERO):
            raise DominioReal("No se puede dividir entre cero. " + mensaje)
        if b[0] <= 0 <= b[1]:
            raise SignoIncierto(mensaje)
        return self.multiplicar(a, (self.inferior.divide(_UNO, b[1]), self.superior.divide(_UNO, b[0])))

    def racional(self, q):
        a, b = Decimal(q.numerator), Decimal(q.denominator)
        return self.inferior.divide(a, b), self.superior.divide(a, b)

    def potencia_entera(self, base, n):
        if n < 0:
            return self.dividir((_UNO, _UNO), self.potencia_entera(base, -n))
        if n == 0:
            return _UNO, _UNO
        if n % 2 == 0:
            base = self.absoluto(base)

        def extremo(valor, contexto):
            if valor in (-1, 0, 1):
                return valor
            if n.bit_length() > 20:
                raise SignoIncierto("El exponente supera el presupuesto de certificación.")
            # Calcular magnitudes positivas evita invertir el sentido del redondeo
            # en los productos intermedios de un exponente impar sobre base negativa.
            negativo = valor < 0
            if negativo:
                contexto = self.superior if contexto is self.inferior else self.inferior
                valor = valor.copy_abs()
            potencia, exponente = _UNO, n
            while exponente:
                if exponente % 2:
                    potencia = contexto.multiply(potencia, valor)
                exponente //= 2
                if exponente:
                    valor = contexto.multiply(valor, valor)
            return potencia.copy_negate() if negativo else potencia

        return extremo(base[0], self.inferior), extremo(base[1], self.superior)

    def monotona(self, nombre, a):
        if nombre in ("ln", "log10") and a[0] <= 0:
            error = DominioReal if a[1] <= 0 else SignoIncierto
            raise error("El logaritmo solo admite cantidades mayores que cero.")
        if nombre == "sqrt" and a[0] < 0:
            error = DominioReal if a[1] < 0 else SignoIncierto
            raise error("La raíz cuadrada real solo admite cantidades mayores o iguales que cero.")
        f = getattr(self.cercano, nombre)
        exacto = {"sqrt": (0, 0), "exp": (0, 1), "ln": (1, 0), "log10": (1, 0)}
        punto, valor = exacto[nombre]
        # Decimal redondea estas cuatro operaciones al más cercano correctamente.
        # Un número representable hacia fuera a cada lado encierra el valor real.
        lo = Decimal(valor) if a[0] == punto else f(a[0]).next_minus(self.cercano)
        hi = Decimal(valor) if a[1] == punto else f(a[1]).next_plus(self.cercano)
        return (max(_CERO, lo) if nombre in ("sqrt", "exp") else lo), hi

    def trigonometrica(self, a, seno):
        # Reducción de un punto central por kπ/2. Cualquier k sirve si el
        # argumento final queda en [-1,1]. La anchura añade el error por |f'| ≤ 1.
        medio = self.cercano.divide(self.cercano.add(*a), Decimal(2))
        if medio.adjusted() >= self.cercano.prec - 4:
            return _UNIDAD
        k = Decimal(round(self.cercano.divide(medio, Decimal("1.57079632679489661923"))))
        desplazamiento = self.multiplicar((k, k), self.dividir((_PI_INFERIOR, _PI_SUPERIOR),
                                                               (Decimal(2), Decimal(2))))
        u = self.sumar((medio, medio), self.negar(desplazamiento))
        if u[0] < -1 or u[1] > 1:
            return _UNIDAD
        cuadrante = int(k) % 4
        negativo = cuadrante in ((2, 3) if seno else (1, 2))
        if cuadrante % 2:
            seno = not seno
        termino = u if seno else (_UNO, _UNO)
        total = termino
        menos_u2 = self.negar(self.potencia_entera(u, 2))
        grado = int(seno)
        for _ in range(self.cercano.prec // 3):
            grado += 2
            divisor = Decimal(grado * (grado - 1))
            termino = self.dividir(self.multiplicar(termino, menos_u2), (divisor, divisor))
            total = self.sumar(total, termino)
        resto = self.superior.divide(_UNO, Decimal(factorial(grado+1)))
        if negativo:
            total = self.negar(total)
        ancho = max(self.superior.subtract(medio, a[0]), self.superior.subtract(a[1], medio))
        error = self.superior.add(resto, ancho)
        lo, hi = self.sumar(total, (error.copy_negate(), error))
        return max(-_UNO, lo), min(_UNO, hi)

    def potencia(self, nodo, a, b, x):
        variable = getattr(nodo, "exponente_variable", True)
        exponente = getattr(nodo, "exponente_constante", None)
        if variable and a[0] <= 0 and x[0] == x[1]:
            exponente = racional_exacto(nodo.right, Fraction(x[0]))
        if a == (_CERO, _CERO) and (b[1] < 0 or variable and b[1] == 0):
            raise DominioReal("Potencia fuera del dominio real en una base cero.")
        if exponente is not None and exponente.denominator == 1:
            if variable and a[0] <= 0 <= a[1] and exponente == 0:
                raise SignoIncierto("Una base cero exige un exponente variable positivo.")
            return self.potencia_entera(a, exponente.numerator)
        if a[0] < 0:
            if a[1] < 0 and exponente is not None:
                raise DominioReal("Potencia fuera del dominio real: una base negativa exige un exponente entero.")
            raise SignoIncierto("Una base negativa exige un exponente entero que se pueda verificar.")
        if a[0] == 0:
            if b[0] <= 0:
                raise SignoIncierto("No se pudo verificar un exponente positivo para la base cero.")
            if a[1] == 0:
                return _CERO, _CERO
            a_extremo = (a[1], a[1])
            alto = self.monotona("exp", self.multiplicar(self.monotona("ln", a_extremo), b))[1]
            return _CERO, alto
        return self.monotona("exp", self.multiplicar(self.monotona("ln", a), b))

    def evaluar(self, nodo, x):
        if isinstance(nodo, ast.Constant):
            return self.racional(literal_racional(nodo))
        if isinstance(nodo, ast.Name):
            if nodo.id == "x":
                return x
            return (_PI_INFERIOR, _PI_SUPERIOR) if nodo.id == "pi" else self.monotona("exp", (_UNO, _UNO))
        if isinstance(nodo, ast.UnaryOp):
            a = self.evaluar(nodo.operand, x)
            return self.negar(a) if isinstance(nodo.op, ast.USub) else a
        if isinstance(nodo, ast.Call):
            a = self.evaluar(nodo.args[0], x)
            nombre = nodo.func.id
            if nombre == "abs":
                return self.absoluto(a)
            if nombre in ("sin", "cos"):
                return self.trigonometrica(a, nombre == "sin")
            if nombre == "tan":
                return self.dividir(self.trigonometrica(a, True), self.trigonometrica(a, False),
                                    "No pudimos descartar un polo de la tangente en el intervalo.")
            return self.monotona("ln" if nombre == "log" else nombre, a)
        a, b = self.evaluar(nodo.left, x), self.evaluar(nodo.right, x)
        op = type(nodo.op)
        if op is ast.Add:
            return self.sumar(a, b)
        if op is ast.Sub:
            return self.sumar(a, self.negar(b))
        if op is ast.Mult:
            return self.multiplicar(a, b)
        if op is ast.Div:
            return self.dividir(a, b)
        return self.potencia(nodo, a, b, x)


def encerrar(nodo, a, b, precision=40):
    entorno = EnvolventeReal(precision)
    try:
        return entorno.evaluar(nodo, (Decimal.from_float(a), Decimal.from_float(b)))
    except DecimalException as error:
        raise SignoIncierto("La evaluación supera el rango de certificación.") from error


def evaluar_signo(nodo, x):
    """(signo certificado, valor aproximado); la incertidumbre lanza SignoIncierto."""
    exacto = racional_exacto(nodo, Fraction(x))
    if exacto is not None:
        return (exacto > 0) - (exacto < 0), float(exacto)
    for precision in (40, 100):
        try:
            lo, hi = encerrar(nodo, x, x, precision)
        except SignoIncierto:
            continue
        if lo > 0 or hi < 0 or lo == hi == 0:
            contexto = Context(prec=precision)
            valor = float(contexto.divide(contexto.add(lo, hi), Decimal(2)))
            if lo == hi == 0:
                return 0, valor
            return (1 if lo > 0 else -1), valor
    raise SignoIncierto("No pudimos certificar el signo con el presupuesto disponible.")
