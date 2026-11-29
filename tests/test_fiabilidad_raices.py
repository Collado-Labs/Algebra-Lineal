"""Regresiones con referencias matemáticas independientes de los motores."""
from fractions import Fraction
import math
import random
import unittest

from backend.biseccion import biseccion
from backend.certificacion_real import _PI_INFERIOR, _PI_SUPERIOR, SignoIncierto
from backend.derivacion_real import DerivadaReal
from backend.funciones_reales import FuncionReal
from backend.newton_raphson import newton_raphson
from backend.regla_falsa import regla_falsa
from backend.secante import secante


class FiabilidadRaicesTests(unittest.TestCase):
    def test_cotas_con_cancelacion(self):
        for metodo in (biseccion, regla_falsa):
            for texto, b, raiz in (
                ("(10000000000000000+x)-10000000000000000-1.5", 2, Fraction(3, 2)),
                ("(1+x)-1-1.5e-16", 2e-16, Fraction("1.5e-16")),
            ):
                for criterio in ("absoluto", "relativo", "porcentual"):
                    with self.subTest(metodo=metodo.__name__, texto=texto, criterio=criterio):
                        r = metodo(FuncionReal(texto), 0, b, 1e-6, criterio=criterio)
                        self.assertTrue(r["convergio"])
                        x = r.get("c", r.get("xr"))
                        self.assertLessEqual(abs(Fraction(x) - raiz), Fraction(r["cota"]))
                        if metodo is biseccion and criterio != "absoluto":
                            self.assertLessEqual(abs(Fraction(x) - raiz) / raiz, Fraction(r["valor_criterio"]))

    def test_metodos_abiertos_umbrales_sin_raiz(self):
        f = FuncionReal("x^2-2*x+1.000000000001")
        for resultado in (newton_raphson(f, 1.000002), secante(f, 1.000004, 1.000002)):
            self.assertEqual(resultado["estado"], "tolerancia")
            self.assertEqual(resultado["clasificacion"], "aproximacion_sin_certificar")

    def test_exponente_de_base_negativa(self):
        for texto in ("(-2)^2.0000000000000001", "(-2)^(2+1e-55)", "(-2)^(x+1e-55)"):
            with self.subTest(texto=texto), self.assertRaisesRegex(ValueError, "exponente entero"):
                FuncionReal(texto)(2)
        self.assertEqual(FuncionReal("(-1)^9007199254740993")(0), -1)
        self.assertEqual(FuncionReal("(-2)^(1.5+0.5)")(0), 4)

    def test_pi_encerrado_por_identidad_de_machin(self):
        def arctan(x, n):
            p = sum(((-1)**k * x**(2*k+1) / (2*k+1) for k in range(n)), Fraction())
            siguiente = (-1)**n * x**(2*n+1) / (2*n+1)
            return sorted((p, p+siguiente))
        a, b = arctan(Fraction(1, 5), 100), arctan(Fraction(1, 239), 30)
        self.assertLess(Fraction(_PI_INFERIOR), 16*a[0] - 4*b[1])
        self.assertGreater(Fraction(_PI_SUPERIOR), 16*a[1] - 4*b[0])

    def test_signos_en_cuadrantes_y_polo_por_cancelacion(self):
        for nombre in ("sin", "cos", "tan"):
            for x in (-5.4, -3.8, -2.4, -.7, .5, 2.2, 3.7, 5.2):
                f = FuncionReal(f"{nombre}(x)")
                s, y = f.evaluar_signo(x)
                referencia = getattr(math, nombre)(x)
                self.assertEqual(s, math.copysign(1, referencia))
                self.assertAlmostEqual(y, referencia, places=14)
        expresion = "1/((1e16+x)-1e16-1.5)"
        for metodo in (biseccion, regla_falsa):
            r = metodo(FuncionReal(expresion), 1, 2)
            self.assertIsNone(r["cota"])
            self.assertIsNone(r["intervalo_certificado"])
            self.assertFalse(r["convergio"])

    def test_un_signo_estricto_no_fabrica_una_ordenada(self):
        # El signo es positivo para todo x, pero [1, 3] no fija f(x).
        with self.assertRaises(SignoIncierto):
            FuncionReal("sin(x)+2").evaluar_signo(1e100)

    def test_cero_redondeado_sin_garantia(self):
        f = FuncionReal("cos(1e-70)-1")
        # cos(t) < 1 para 0 < t < pi. La serie presupuestada no resuelve el signo.
        with self.assertRaises(SignoIncierto):
            f.evaluar_signo(1.)
        for metodo in (biseccion, regla_falsa):
            r = metodo(f, 0, 2)
            self.assertEqual(r["estado"], "signo_incierto")
            self.assertIsNone(r["cota"])
        for r in (newton_raphson(f, 1), secante(f, 1, 2)):
            self.assertEqual(r["estado"], "cero_no_verificado")
            self.assertEqual(r["clasificacion"], "aproximacion_sin_certificar")
            self.assertIsNone(r["cota"])

    def test_cotas_con_oraculo_racional_en_distintas_escalas(self):
        rng = random.Random(210029)
        for _ in range(24):
            n, d = rng.randrange(1, 19), rng.randrange(20, 50)
            escala = rng.choice((8, 16, 32, 48))
            grande = f"1e{escala}"
            f = FuncionReal(f"(({grande}+x)-{grande})-{n}/{d}")
            raiz = Fraction(n, d)
            for metodo in (biseccion, regla_falsa):
                r = metodo(f, 0, 1, 1e-7)
                self.assertTrue(r["convergio"])
                x = r.get("c", r.get("xr"))
                a, b = map(Fraction, r["intervalo_certificado"])
                self.assertTrue(a <= raiz <= b)
                self.assertLessEqual(abs(Fraction(x)-raiz), Fraction(r["cota"]))

    def test_derivada_en_cero(self):
        f = FuncionReal("sqrt(x^4)-2x+1")
        self.assertEqual(DerivadaReal(f)(0), -2)
        self.assertEqual(newton_raphson(f, 0)["iteraciones"][0]["siguiente"], 0.5)
        for texto in ("sqrt(x^2)", "sqrt(x-1)"):
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                DerivadaReal(FuncionReal(texto))(0)
