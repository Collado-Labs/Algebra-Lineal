"""Regresiones semánticas del PDF: lo que el documento afirma, no solo que compone (docs/exportacion.md).

Un PDF puede generarse sin desbordes y decir algo falso (el despeje de Gauss-Seidel con todas las
componentes en k − 1 lo demostró). Estas pruebas leen la fuente Typst que produce cada presentador para
resoluciones reales calculadas por la app y comprueban fórmulas, veredictos y garantías.
"""

import tempfile
from pathlib import Path

from django.test import Client, SimpleTestCase

from frontend.web.calculadora.exportacion import escritura, fuente, modelo, trabajos
from frontend.web.calculadora.resoluciones import almacen as modulo_almacen
from tests import exportacion_casos as casos
from tests.test_resoluciones import CuadernoTemporal


def opciones(**cambios):
    return modelo.Opciones(**{"titulo": "Prueba", "fecha": "29/11/2026", **cambios})


def plan(*claves):
    """Los ejercicios del corpus que contienen alguna de las claves (originales de la guía o sintéticos L…)."""
    return [g for g in casos.GUIA + casos.LIMITE if any(c in claves for c, _, _ in g[4])]


class Semantica(CuadernoTemporal, SimpleTestCase):
    claves = ()

    def setUp(self):
        super().setUp()
        self.cuaderno = modulo_almacen.almacen()
        self.proyecto, self.ids, fallidos = casos.poblar(Client(), self.cuaderno, plan(*self.claves), "Semántica")
        self.assertEqual(fallidos, [])
        self.addCleanup(trabajos.limpiar)

    def fuente_de(self, clave, nivel=modelo.COMPLETO, **cambios):
        """La fuente Typst de una sola resolución, como la compone el documento."""
        arbol = fuente.resolucion(self.ids[clave])
        documento = modelo.documento(arbol, opciones(nivel=nivel, portada=False, indice=False, **cambios))
        return limpio(escritura.fuente(documento, opciones(nivel=nivel, **cambios))), documento


def limpio(texto):
    """La fuente Typst sin los delimitadores escalables: «x_(1)^(lr(\\( k \\)))» → «x_(1)^((k))»."""
    return texto.replace("lr(\\( ", "(").replace(" \\))", ")").replace("lr(\\[ ", "[").replace(" \\])", "]")


class PruebasIterativos(Semantica):
    claves = ("g17",)

    def metodos(self):
        texto, _ = self.fuente_de("g17")
        jacobi = texto[texto.index('#etiqueta("Jacobi")'):texto.index('#etiqueta("Gauss-Seidel")')]
        gauss = texto[texto.index('#etiqueta("Gauss-Seidel")'):]
        return jacobi, gauss

    @staticmethod
    def despejes(parte):
        """Las líneas de los despejes (una por incógnita) de un método."""
        bloque = parte[parte.index("Despejes"):]
        bloque = bloque[bloque.index("$") + 1:]
        return [linea.strip(" \\\n") for linea in bloque[:bloque.index("$")].split("\\\n")]

    def test_jacobi_usa_solo_la_iteracion_anterior(self):
        jacobi, _ = self.metodos()
        despejes = self.despejes(jacobi)
        self.assertEqual(len(despejes), 4)
        self.assertTrue(despejes[1].startswith("x_(2)^((k)) &= 1 - frac(3, 4) x_(1)^((k - 1))"), despejes[1])
        for linea in despejes:
            # A la derecha de «=» nada usa k: x⁽ᵏ⁾ solo aparece como la incógnita despejada.
            self.assertNotIn("^((k))", linea.split("&=", 1)[1], linea)
        self.assertIn("simultánea", jacobi)

    def test_gauss_seidel_usa_las_componentes_recien_calculadas(self):
        _, gauss = self.metodos()
        x1, x2, x3, x4 = self.despejes(gauss)
        # x₁ aún no tiene componentes nuevas; cada xᵢ usa x⁽ᵏ⁾ para j < i y x⁽ᵏ⁻¹⁾ para j > i.
        self.assertNotIn("^((k))", x1.split("&=", 1)[1])
        self.assertEqual(x2, "x_(2)^((k)) &= 1 - frac(3, 4) x_(1)^((k)) - frac(2, 5) x_(3)^((k - 1)) + x_(4)^((k - 1))")
        self.assertIn("5 - x_(1)^((k)) + frac(1, 3) x_(2)^((k)) - frac(1, 2) x_(4)^((k - 1))", x3)
        self.assertEqual(x4, "x_(4)^((k)) &= frac(6 - 2 x_(1)^((k)) - x_(2)^((k)) - frac(1, 4) x_(3)^((k)), frac(3, 2))")
        self.assertIn("secuencial", gauss)

    def test_factores_unitarios_y_diagonal_uno_sin_ruido(self):
        for parte in self.metodos():
            for linea in self.despejes(parte):
                self.assertNotIn("frac(1, 1)", linea)
                self.assertNotRegex(linea, r"(?<![\d.])1 x_\(")  # el coeficiente 1 no se escribe
                self.assertNotIn("(2)", linea.split("&=", 1)[1].replace("x_(2)", ""))  # ni «(2/3)» entre paréntesis
                self.assertFalse(linea.endswith(", 1)"), linea)  # ni una división entre 1


