"""Banco independiente y recorrido de la herramienta de EDO."""

from fractions import Fraction
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import Client, SimpleTestCase
from django.urls import reverse

from backend.ecuaciones_diferenciales import resolver
from frontend.web.calculadora.exportacion import servicio
from frontend.web.calculadora.servicios_edo import presentar_edo
from tests.test_exportacion import CON_MOTOR, componer
from tests.test_resoluciones import CuadernoTemporal

BANCO = Path(__file__).parent / "referencias" / "edo.json"
POST = {"metodo": "auto", "expresion": "y′ = y^2", "inicial": "0; 1"}


class EcuacionesDiferencialesTests(SimpleTestCase):
    def test_banco_independiente(self):
        for caso in json.loads(BANCO.read_text(encoding="utf-8")):
            with self.subTest(caso=caso["nombre"]):
                candidata = caso.get("candidata", "")
                inicial = tuple(map(Fraction, caso["inicial"].split(";"))) if caso.get("inicial") else ()
                datos = {"expresion": caso["ecuacion"], "metodo": "verificar" if candidata else "auto",
                         "inicial": inicial, "candidata": candidata}
                esperado = caso["esperado"]
                if esperado == "invalida":
                    with self.assertRaisesRegex(ValueError, "división entre cero"):
                        presentar_edo(datos)
                    continue
                resultado = presentar_edo(datos)
                observado = resultado["respuesta"] if " = " in esperado else resultado.get("caso")
                self.assertEqual(observado.replace(" ", ""), esperado.replace(" ", ""))
                self.assertTrue(caso["razon"])

    def test_recta_de_pendientes_y_rama_sin_cruzar_singularidad(self):
        resultado = presentar_edo(POST | {"inicial": (0, 1), "candidata": ""})
        self.assertIn("(−∞, 1)", " ".join(resultado["restricciones"]))
        campo, curva, punto = resultado["grafica"]["series"]
        a, b = next((a, b) for a, b in zip(campo["puntos"][::3], campo["puntos"][1::3])
                    if all(math.isclose((u + v) / 2, esperada) for u, v, esperada in zip(a, b, (0, 1))))
        self.assertAlmostEqual((b[1] - a[1]) / (b[0] - a[0]), 1)
        self.assertIn([0.5, 2.0], curva["puntos"])
        self.assertTrue(all(p is None or p[0] < 1 for p in curva["puntos"]))
        self.assertEqual(punto["puntos"], [[0.0, 1.0]])

    def test_separacion_conserva_exacto_un_recíproco_no_binario(self):
        solucion, muestra, _ = resolver("y′ = y^2", "separable", (0, 3))
        self.assertEqual(solucion["respuesta"], "1/y = −x + 1/3")
        self.assertEqual(muestra(Fraction(1, 6)), 6)

    def test_caracteristica_irracional_con_desplazamiento(self):
        resultado, muestra, _ = resolver("y″ = 2y", "caracteristica", (1, 0, 1))
        self.assertIn("√(2)", resultado["respuesta"])
        self.assertEqual(muestra(1), 0)
        self.assertAlmostEqual(muestra(2), math.sinh(math.sqrt(2)) / math.sqrt(2))

    def test_forma_diferente_clasifica_y_limita_metodo(self):
        salida, _, _ = resolver("x*y″ + (y′)^2 = 4", "clasificar")
        self.assertEqual(salida["respuesta"], "EDO no lineal de orden 2.")
        salida, _, _ = resolver("y′ = x", "caracteristica")
        self.assertEqual(salida["caso"], "fuera_alcance")
        with self.assertRaisesRegex(ValueError, "indica x₀; y₀; y′₀"):
            resolver("y″ = y", "auto", (0, 1))


class EcuacionesDiferencialesWebTests(CuadernoTemporal, SimpleTestCase):
    def setUp(self):
        super().setUp()
        self.cliente = Client()
        self.ruta = reverse("calculadora:ecuaciones-ordinarias")

    def test_catalogo_y_entrada_invalida(self):
        area = self.cliente.get(reverse("calculadora:area", kwargs={"area": "ecuaciones-diferenciales"}))
        self.assertContains(area, self.ruta)
        self.assertIn("edo", self.cliente.get(self.ruta).context_data["perfiles_teclado"])
        respuesta = self.cliente.post(self.ruta, POST | {"expresion": "y′ = 1/0"})
        self.assertContains(respuesta, "división entre cero")
        self.assertIsNone(respuesta.context_data["resolucion_cuaderno"])

    @CON_MOTOR
    def test_reapertura_y_pdf_tres_niveles(self):
        pagina = self.cliente.post(self.ruta, POST)
        aviso = pagina.context_data["resolucion_cuaderno"]
        self.assertEqual(aviso["estado"], "guardada")
        with patch("frontend.web.calculadora.views_edo.presentar_edo", side_effect=AssertionError("recalculó")):
            reabierta = self.cliente.get(aviso["url"])
        self.assertEqual(reabierta.context_data["resultado"], pagina.context_data["resultado"])
        documento = servicio.arbol("resolucion", aviso["id"])
        for nivel in ("completo", "esencial", "respuestas"):
            with self.subTest(nivel=nivel), TemporaryDirectory() as tmp:
                preparado, pdf = componer(documento, Path(tmp), nivel=nivel)
                self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
                self.assertEqual(bool(preparado.recursos), nivel == "completo")
                self.assertEqual("Separa e integra" in preparado.fuente, nivel != "respuestas")
                self.assertIn("Intervalo maximal", preparado.fuente)
