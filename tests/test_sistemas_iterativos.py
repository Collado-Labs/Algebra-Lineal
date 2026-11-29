import unittest
from fractions import Fraction
from math import inf, nan
from random import Random

from backend.sistemas import INCONSISTENTE, SOLUCION_UNICA, SOLUCIONES_INFINITAS
from backend.sistemas_iterativos import ITERACIONES_MAXIMAS, METODOS, resolver_iterativo


CLASE_A = [[10, -1, 2, 0], [-1, 11, -1, 3], [2, -1, 10, -1], [0, 3, -1, 8]]
CLASE_B = [6, 25, -11, 15]
PRACTICA_A = [[8, -1, 1, 0], [-1, 10, -2, 1], [1, -2, 9, -1], [0, 1, -1, 7]]
PRACTICA_B = [8, 7, -4, 5]


class SistemasIterativosTest(unittest.TestCase):
    def assertVector(self, real, esperado):
        self.assertEqual(len(real), len(esperado))
        for valor, referencia in zip(real, esperado):
            self.assertAlmostEqual(valor, float(referencia), places=13)

    def test_jacobi_corrige_las_cuentas_de_la_diapositiva_15(self):
        resultado = resolver_iterativo(CLASE_A, CLASE_B, "jacobi")
        self.assertVector(resultado.iteraciones[1].x, (0.6, Fraction(25, 11), -1.1, 1.875))
        # La diapositiva imprime 1.704545 y 0.906818; las sustituciones dan
        # 151/88 y 779/880, como en la tabla de la diapositiva 16 y del Word.
        self.assertVector(resultado.iteraciones[2].x, (
            Fraction(288, 275), Fraction(151, 88), Fraction(-3543, 4400), Fraction(779, 880),
        ))

    def test_gauss_seidel_corrige_diapositivas_20_21_y_sustituciones_del_word(self):
        resultado = resolver_iterativo(CLASE_A, CLASE_B, "gauss_seidel")
        # Diapositiva 20: 0.751591 es un error aritmético que se arrastra a la 21.
        self.assertAlmostEqual(resultado.iteraciones[1].x[3], 3867 / 4400, places=13)
        # Word §5: al calcular x2 aún se leen x3 y x4 de k=1.
        # Al calcular x3, x4 también viene de k=1. La tabla del Word es correcta.
        self.assertVector(resultado.iteraciones[2].x, (
            Fraction(2833, 2750), Fraction(492939, 242000),
            Fraction(-306873, 302500), Fraction(9528423, 9680000),
        ))

    def test_coincide_bit_a_bit_con_el_script_de_referencia(self):
        # Transcripción de jacobi() y gauss_seidel() del script de clase (jacobi_gauss_seidel.py).
        def referencia(a, b, anterior, metodo):
            nuevo = [0.0] * len(a) if metodo == "jacobi" else list(anterior)
            fuente = anterior if metodo == "jacobi" else nuevo
            for i in range(len(a)):
                suma = 0.0
                for j in range(len(a)):
                    if j != i:
                        suma += a[i][j] * fuente[j]
                nuevo[i] = (b[i] - suma) / a[i][i]
            return nuevo

        for a, b in ((CLASE_A, CLASE_B), (PRACTICA_A, PRACTICA_B)):
            for metodo in ("jacobi", "gauss_seidel"):
                with self.subTest(metodo=metodo, b=b):
                    resultado = resolver_iterativo(a, b, metodo)
                    x = [0.0] * len(a)
                    for paso in resultado.iteraciones[1:]:
                        x = referencia(a, b, x, metodo)
                        self.assertEqual(paso.x, tuple(x))

    def test_primeras_tres_iteraciones_de_la_diapositiva_28(self):
        casos = {
            "jacobi": (
                (1, Fraction(7, 10), Fraction(-4, 9), Fraction(5, 7)),
                (Fraction(823, 720), Fraction(403, 630), Fraction(-101, 315), Fraction(347, 630)),
                (Fraction(1129, 1008), Fraction(35033, 50400), Fraction(-16697, 45360), Fraction(509, 882)),
            ),
            "gauss_seidel": (
                (1, Fraction(4, 5), Fraction(-17, 45), Fraction(172, 315)),
                (Fraction(413, 360), Fraction(17251, 25200), Fraction(-10181, 28350), Fraction(897293, 1587600)),
                (Fraction(2051107, 1814400), Fraction(86962829, 127008000),
                 Fraction(-50737549, 142884000), Fraction(4526794147, 8001504000)),
            ),
        }
        for metodo, esperado in casos.items():
            with self.subTest(metodo=metodo):
                resultado = resolver_iterativo(PRACTICA_A, PRACTICA_B, metodo, max_iteraciones=3)
                self.assertEqual(resultado.estado, "limite")
                for fila, vector in zip(resultado.iteraciones[1:], esperado, strict=True):
                    self.assertVector(fila.x, vector)

    def test_parada_por_los_dos_criterios_y_aproximacion_a_la_solucion(self):
        for a, b, metodo, k, exacta in (
            (CLASE_A, CLASE_B, "jacobi", 15, (1, 2, -1, 1)),
            (CLASE_A, CLASE_B, "gauss_seidel", 6, (1, 2, -1, 1)),
            (PRACTICA_A, PRACTICA_B, "jacobi", 11, (5188/4591, 3147/4591, -1629/4591, 2597/4591)),
            (PRACTICA_A, PRACTICA_B, "gauss_seidel", 5, (5188/4591, 3147/4591, -1629/4591, 2597/4591)),
        ):
            with self.subTest(metodo=metodo, k=k):
                resultado = resolver_iterativo(a, b, metodo)
                self.assertEqual(resultado.estado, "convergio")
                self.assertEqual(resultado.final.k, k)
                self.assertEqual(resultado.filas_no_dominantes, ())
                self.assertTrue(all(abs(x - y) < 0.0001 for x, y in zip(resultado.final.x, exacta)))
                self.assertLess(resultado.final.cambio, 0.0001)
                self.assertLess(resultado.final.norma_residuo, 0.0001)
                anterior = resultado.iteraciones[-2]
                self.assertGreaterEqual(max(anterior.cambio, anterior.norma_residuo), 0.0001)

        jacobi = resolver_iterativo(CLASE_A, CLASE_B, "jacobi")
        self.assertLess(jacobi.iteraciones[13].cambio, 0.0001)
        self.assertGreater(jacobi.iteraciones[13].norma_residuo, 0.0001)

    def test_ambos_criterios_son_estrictos(self):
        solo_cambio = resolver_iterativo([[2]], [2], "jacobi", tolerancia=1, max_iteraciones=1)
        self.assertEqual((solo_cambio.final.cambio, solo_cambio.final.norma_residuo), (1, 0))
        self.assertEqual(solo_cambio.estado, "limite")
        solo_residuo = resolver_iterativo([[4, 2], [2, 4]], [2, 2], "jacobi",
                                         tolerancia=1, max_iteraciones=1)
        self.assertEqual((solo_residuo.final.cambio, solo_residuo.final.norma_residuo), (0.5, 1))
        self.assertEqual(solo_residuo.estado, "limite")

    def test_tabla_despejes_y_residuo_comparten_el_mismo_estado(self):
        for metodo in ("jacobi", "gauss_seidel"):
            with self.subTest(metodo=metodo):
                resultado = resolver_iterativo(CLASE_A, CLASE_B, metodo, inicial=(1, -1, 2, -2))
                self.assertEqual(resultado.iteraciones[0].x, (1, -1, 2, -2))
                self.assertIsNone(resultado.iteraciones[0].cambio)
                for anterior, actual in zip(resultado.iteraciones, resultado.iteraciones[1:]):
                    for i, despeje in enumerate(resultado.despejes):
                        total = 0
                        for termino in despeje.terminos:
                            j = termino.columna
                            self.assertEqual(termino.usa_nuevo, metodo == "gauss_seidel" and j < i)
                            origen = actual if termino.usa_nuevo else anterior
                            total += termino.coeficiente * origen.x[j]
                        self.assertAlmostEqual((despeje.independiente - total) / despeje.diagonal, actual.x[i])
                    self.assertVector(actual.residuo, [
                        bi - sum(c * x for c, x in zip(fila, actual.x))
                        for fila, bi in zip(CLASE_A, CLASE_B)
                    ])
                    self.assertEqual(actual.norma_residuo, max(map(abs, actual.residuo)))
                    self.assertEqual(actual.cambio, max(abs(x - y) for x, y in zip(actual.x, anterior.x)))
                self.assertIs(resultado.final, resultado.iteraciones[-1])

    def test_no_dominante_puede_converger_o_agotar_el_limite(self):
        for metodo in ("jacobi", "gauss_seidel"):
            con_solucion = resolver_iterativo([[1, 2], [1, 4]], [3, 5], metodo)
            self.assertEqual(con_solucion.filas_no_dominantes, (1,))
            self.assertEqual(con_solucion.clasificacion, SOLUCION_UNICA)
            self.assertEqual(con_solucion.estado, "convergio")
            agota = resolver_iterativo([[1, 2], [2, 1]], [3, 3], metodo, max_iteraciones=12)
            self.assertEqual(agota.filas_no_dominantes, (1, 2))
            self.assertEqual(agota.clasificacion, SOLUCION_UNICA)
            self.assertEqual(agota.estado, "limite")
            self.assertEqual(agota.final.k, 12)

    def test_desbordamiento_preserva_la_ultima_fila_finita(self):
        resultado = resolver_iterativo([[1e-250, 1], [1, 1e-250]], [1, 1], "jacobi")
        self.assertEqual(resultado.estado, "rango")
        self.assertEqual(resultado.final.k, 1)
        self.assertEqual(resultado.final.x, (1e250, 1e250))

    def test_residuo_y_dominancia_respetan_los_coeficientes_ingresados(self):
        entero = 10_000_000_000_000_000
        resultado = resolver_iterativo([[1]], [entero + 1], "jacobi", max_iteraciones=3)
        self.assertEqual(resultado.final.x, (entero,))
        self.assertEqual(resultado.final.cambio, 0)
        self.assertEqual(resultado.final.norma_residuo, 1)
        self.assertEqual(resultado.estado, "limite")
        dominante = resolver_iterativo([[entero + 1, entero], [0, 1]], [0, 1], "jacobi")
        self.assertEqual(dominante.filas_no_dominantes, ())

    def test_residuo_arbitrariamente_pequeno_no_oculta_una_contradiccion(self):
        a = [[1, 1], [1, 1]]
        for metodo, _ in METODOS:
            for criterio in ("absoluto", "relativo", "porcentual"):
                for exponente in (6, 17, 100):
                    diferencia = Fraction(1, 10**exponente)
                    b = (1, 1 + diferencia)
                    # Restar dos ecuaciones deja 0 = diferencia, aun si b coincide en float.
                    with self.subTest(metodo=metodo, criterio=criterio, exponente=exponente):
                        resultado = resolver_iterativo(a, b, metodo, criterio=criterio, inicial=(1, 0))
                        self.assertEqual(resultado.estado, "incompatible")
                        self.assertEqual(resultado.clasificacion, INCONSISTENTE)
                        self.assertEqual((resultado.rango_a, resultado.rango_aumentada), (1, 2))
                        self.assertIsNone(resultado.final)

    def test_los_rangos_coinciden_con_menores_exactos_de_la_matriz_original(self):
        generador = Random(210306)
        for i in range(120):
            p, q, r = (Fraction(generador.choice((-3, -2, 1, 2, 3)), generador.randint(1, 5))
                       for _ in range(3))
            # Cada tercer caso es de rango completo, los otros tienen la segunda fila proporcional.
            s = q * r / p + (1 if i % 3 == 0 else 0)
            if s == 0:
                s = q * r / p + 2
            a = [[p, q], [r, s]]
            conocida = tuple(Fraction(generador.randint(-10, 10), 7) for _ in range(2))
            b = [sum(c * x for c, x in zip(fila, conocida)) for fila in a]
            if i % 3 == 2:
                b[1] += Fraction(1, 10**20)
            rango_a = 2 if p * s - r * q else 1
            rango_aumentada = 2 if rango_a == 2 or p * b[1] - r * b[0] else 1
            clasificacion = (INCONSISTENTE if rango_a != rango_aumentada else
                             SOLUCION_UNICA if rango_a == 2 else SOLUCIONES_INFINITAS)
            for metodo, _ in METODOS:
                with self.subTest(i=i, metodo=metodo):
                    resultado = resolver_iterativo(a, b, metodo, inicial=(1, -2), max_iteraciones=3)
                    self.assertEqual((resultado.rango_a, resultado.rango_aumentada), (rango_a, rango_aumentada))
                    self.assertEqual(resultado.clasificacion, clasificacion)
                    if clasificacion == INCONSISTENTE:
                        self.assertEqual(resultado.estado, "incompatible")
                        self.assertEqual(resultado.iteraciones, ())
                        continue
                    for fila in resultado.iteraciones:
                        x = tuple(map(Fraction, fila.x))
                        residuo = tuple(bi - c1 * x[0] - c2 * x[1] for (c1, c2), bi in zip(a, b))
                        self.assertEqual(fila.residuo, residuo)
                        self.assertEqual(fila.norma_residuo, max(map(abs, residuo)))

    def test_distintas_aproximaciones_pueden_satisfacer_un_sistema_indeterminado(self):
        a, b = [[2, 1], [4, 2]], [1, 2]
        vectores = ((Fraction(1, 2), 0), (Fraction(-1, 4), Fraction(3, 2)))
        for metodo, _ in METODOS:
            for inicial in vectores:
                with self.subTest(metodo=metodo, inicial=inicial):
                    resultado = resolver_iterativo(a, b, metodo, inicial=inicial)
                    self.assertEqual(resultado.clasificacion, SOLUCIONES_INFINITAS)
                    self.assertEqual((resultado.rango_a, resultado.rango_aumentada), (1, 1))
                    self.assertEqual(resultado.estado, "convergio")
                    self.assertEqual(resultado.final.x, inicial)
                    self.assertEqual(resultado.final.residuo, (0, 0))

    def test_un_residuo_pequeno_puede_coexistir_con_un_error_grande(self):
        epsilon = Fraction(1, 10**7)
        a, b = [[1, 1], [1, 1 + epsilon]], [2, 2 + epsilon]
        # Restar las filas da epsilon * x2 = epsilon. Por tanto x1 = x2 = 1.
        for metodo, _ in METODOS:
            with self.subTest(metodo=metodo):
                resultado = resolver_iterativo(a, b, metodo, inicial=(2, 0))
                self.assertEqual(resultado.clasificacion, SOLUCION_UNICA)
                self.assertEqual(resultado.estado, "convergio")
                self.assertLess(resultado.final.norma_residuo, resultado.tolerancia_residuo)
                self.assertGreater(max(abs(x - 1) for x in resultado.final.x), Fraction(9, 10))

    def test_la_clasificacion_no_redondea_un_determinante_casi_nulo_a_cero(self):
        m = 10**16
        a, b = [[m, m - 1], [m + 1, m]], [1, 1]
        # det(A) = 1 y la solución es (1, -1), aun cuando todas las celdas coinciden en float.
        self.assertEqual(len({float(c) for f in a for c in f}), 1)
        for metodo, _ in METODOS:
            with self.subTest(metodo=metodo):
                resultado = resolver_iterativo(a, b, metodo, inicial=(1, -1))
                self.assertEqual(resultado.clasificacion, SOLUCION_UNICA)
                self.assertEqual((resultado.rango_a, resultado.rango_aumentada), (2, 2))
                self.assertEqual(resultado.final.x, (1, -1))
                self.assertEqual(resultado.final.residuo, (0, 0))

    def test_umbrales_relativos_en_una_solucion_no_nula_cerca_de_cero(self):
        diminuto = Fraction(1, 2**40)
        a, b = [[Fraction(1, 2**200), 0], [0, 2**200]], [Fraction(1, 2**240), 2**160]
        for metodo, _ in METODOS:
            for criterio, k in (("absoluto", 1), ("relativo", 2), ("porcentual", 2)):
                with self.subTest(metodo=metodo, criterio=criterio):
                    resultado = resolver_iterativo(a, b, metodo, criterio=criterio)
                    self.assertEqual(resultado.clasificacion, SOLUCION_UNICA)
                    self.assertEqual(resultado.estado, "convergio")
                    self.assertEqual(resultado.final.k, k)
                    self.assertEqual(resultado.final.x, (diminuto, diminuto))
                    self.assertEqual(resultado.final.residuo, (0, 0))

    def test_sistema_homogeneo_con_escala_relativa_indefinida(self):
        for metodo, _ in METODOS:
            for criterio in ("absoluto", "relativo", "porcentual"):
                with self.subTest(metodo=metodo, criterio=criterio):
                    resultado = resolver_iterativo([[3, 1], [1, 3]], [0, 0], metodo, criterio=criterio,
                                                   max_iteraciones=3)
                    self.assertEqual(resultado.clasificacion, SOLUCION_UNICA)
                    self.assertEqual(resultado.final.x, (0, 0))
                    self.assertEqual(resultado.final.residuo, (0, 0))
                    self.assertEqual(resultado.estado, "convergio" if criterio == "absoluto" else "criterio_indefinido")

    def test_la_contradiccion_tiene_prioridad_sobre_el_despeje_con_diagonal_nula(self):
        for metodo, _ in METODOS:
            with self.subTest(metodo=metodo):
                resultado = resolver_iterativo([[0, 0], [0, 0]], [1, 0], metodo)
                self.assertEqual((resultado.rango_a, resultado.rango_aumentada), (0, 1))
                self.assertEqual(resultado.clasificacion, INCONSISTENTE)
                self.assertEqual(resultado.estado, "incompatible")
                self.assertIsNone(resultado.final)

    def test_entradas_invalidas(self):
        casos = (
            ([], [], "jacobi", {}),
            ([[1, 2]], [1], "jacobi", {}),
            ([[1, 2], [1]], [1, 2], "jacobi", {}),
            ([[0, 1], [1, 1]], [2, 2], "jacobi", {}),
            ([[1]], [1, 2], "jacobi", {}),
            ([[1]], [2], "gauss", {}),
            ([[nan]], [2], "jacobi", {}),
            ([[1]], [inf], "jacobi", {}),
            ([[10**500]], [2], "jacobi", {}),
            ([[1e308]], [1], "jacobi", {"inicial": [2]}),
            ([[1]], [2], "jacobi", {"inicial": [1, 2]}),
            ([[1]], [2], "jacobi", {"inicial": ["0"]}),
            ([[1]], [2], "jacobi", {"tolerancia": 0}),
            ([[1]], [2], "jacobi", {"tolerancia": inf}),
            ([[1]], [2], "jacobi", {"max_iteraciones": ITERACIONES_MAXIMAS + 1}),
            ([[1]], [2], "jacobi", {"max_iteraciones": 1.5}),
            ([[1] * 11] * 11, [1] * 11, "jacobi", {}),
        )
        for a, b, metodo, opciones in casos:
            with self.subTest(metodo=metodo, opciones=opciones):
                with self.assertRaises(ValueError):
                    resolver_iterativo(a, b, metodo, **opciones)
        with self.assertRaisesRegex(ValueError, "diagonal de la fila 2 es cero"):
            resolver_iterativo([[1, 2], [1, 0]], [2, 2], "gauss_seidel")
