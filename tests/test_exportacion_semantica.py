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


class PruebasLiterales(SimpleTestCase):
    """La expresión del PDF es la que interpretó PyGebra: sus literales, no los floats redondeados (MAT-05)."""

    @staticmethod
    def ecuacion(texto):
        from frontend.web.calculadora.exportacion import matematica as m
        return limpio(escritura.mat(m.ecuacion(texto)))

    def test_exponente_casi_entero_no_se_convierte_en_entero(self):
        # x^2.0000000000000001 no es x²: con base negativa, su dominio real es otro.
        self.assertEqual(self.ecuacion("x^2.0000000000000001 - 4"), "x^(2.0000000000000001) - 4 = 0")

    def test_decimales_extensos_ceros_y_notacion_cientifica_como_se_escribieron(self):
        self.assertEqual(self.ecuacion("0.12345678901234567891x - 1"), "0.12345678901234567891 x - 1 = 0")
        self.assertEqual(self.ecuacion("3.50x - 1.0"), "3.50 x - 1.0 = 0")
        self.assertEqual(self.ecuacion("1e-3x + 2"), "1 times 10^(-3) x + 2 = 0")

    def test_fracciones_radicales_signos_y_exponentes_compuestos(self):
        self.assertEqual(self.ecuacion("√(2x^3/(x − 3))"), "sqrt(frac(2 x^(3), x - 3)) = 0")
        self.assertEqual(self.ecuacion("x^(1/3)"), "x^(frac(1, 3)) = 0")
        self.assertEqual(self.ecuacion("x^(x+1) - 2"), "x^(x + 1) - 2 = 0")
        self.assertEqual(self.ecuacion("(−2)^x"), "(- 2)^(x) = 0")
        self.assertEqual(self.ecuacion("−(x − 1)^2 + 4"), "- (x - 1)^(2) + 4 = 0")

    def test_multiplicacion_implicita_y_ambos_miembros(self):
        self.assertEqual(self.ecuacion("10^-3 x - 1"), "10^(- 3) x - 1 = 0")
        self.assertEqual(self.ecuacion("x/(2x+1) = 3/4"), "frac(x, 2 x + 1) = frac(3, 4)")
        self.assertEqual(self.ecuacion("e^(−x) + cos(x) = 0.5"), 'e^(- x) + op("cos")(x) = 0.5')
        self.assertEqual(self.ecuacion("2·3x - 1"), "2 dot.op 3 x - 1 = 0")  # dos números nunca se yuxtaponen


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




def junto(texto):
    """Sin espacios: las fórmulas de la fuente Typst se comparan sin depender de cómo se espacian."""
    return texto.replace(" ", "")


def resultados(documento):
    """Los recuadros de resultado del documento: [(rótulo, estado, texto del recuadro)]."""
    salida = []
    for b in documento["bloques"]:
        if b["tipo"] == "resultado":
            texto = limpio("\n".join(escritura.bloque(x) for x in b["bloques"]))
            salida.append((b["rotulo"], b["estado"], texto))
    return salida


class PruebasRaices(Semantica):
    """El veredicto sale de clasificacion, evidencia_raiz y cota (esquema 3), nunca solo de convergio."""

    claves = ("g30", "g41", "g42", "g46", "g47", "l6b")

    def unico(self, clave, nivel=modelo.COMPLETO):
        _, documento = self.fuente_de(clave, nivel)
        (rotulo, estado, texto), = resultados(documento)
        return rotulo, estado, texto, documento

    def test_biseccion_certificada_con_intervalo_y_cota_por_exceso(self):
        rotulo, estado, texto, _ = self.unico("g30")
        self.assertEqual((rotulo, estado), ("Raíz aproximada", "aproximado"))
        self.assertIn("Existencia: hay una raíz en", texto)
        self.assertIn("Cota de error certificada", texto)
        self.assertIn("9.54 times 10^(-7)", texto)        # 9.5367…·10⁻⁷ redondeada hacia arriba, nunca 9.53
        self.assertIn('ε=10^("−6")', junto(texto))         # la tolerancia como se escribió, no 1.00·10⁻⁶
        self.assertIn(": cumplido.", texto)

    def test_newton_que_cumple_tolerancias_no_es_raiz_certificada(self):
        for clave in ("g42", "g47"):
            with self.subTest(clave=clave):
                rotulo, estado, texto, documento = self.unico(clave)
                self.assertEqual((rotulo, estado), ("Aproximación sin raíz certificada", "sin_certificar"))
                self.assertIn(": cumplido.", texto)  # los criterios numéricos se cumplieron…
                self.assertIn("Existencia: no certificada", texto)  # …y eso no prueba que haya raíz
                self.assertIn("Cota de error: no se ofrece", texto)
                self.assertNotIn("Raíz aproximada", texto)
                self.assertIn("una aproximación de raíz no está certificada", " ".join(documento["avisos"]))

    def test_secante_con_cambio_de_signo_certificado_pero_sin_cota(self):
        rotulo, estado, texto, _ = self.unico("g41")
        self.assertEqual(rotulo, "Raíz aproximada")
        self.assertIn("Existencia: hay una raíz en", texto)
        self.assertIn(r"[1.3322254507283848\,1.3323909650247538]", junto(texto))
        self.assertIn("Cota de error: no se ofrece. En un método abierto", texto)

    def test_cero_verificado_en_un_extremo_sin_iteraciones_inventadas(self):
        rotulo, estado, texto, documento = self.unico("g46")
        self.assertEqual((rotulo, estado), ("Cero verificado", "exacto"))
        self.assertIn("x = 0", texto)
        self.assertIn('abs(x-"raíz")=0', junto(texto))
        fuente_typ, _ = self.fuente_de("g46")
        self.assertNotIn("Iteraciones", fuente_typ)
        self.assertIn("f(a)approx0.70710678", junto(fuente_typ))  # redondeado: ≈, no =
        self.assertIn("f(b)=0", junto(fuente_typ))
        pies = [b["pie"] for b in documento["bloques"] if b["tipo"] == "grafica"]
        self.assertTrue(any("no necesitó iterar" in pie for pie in pies), pies)

    def test_sin_convergencia_por_dominio(self):
        rotulo, estado, texto, _ = self.unico("l6b")
        self.assertEqual((rotulo, estado), ("Sin convergencia", "sin_convergencia"))
        self.assertIn("no es una raíz confirmada", texto)
        self.assertIn(": no cumplido.", texto)

    def test_respuestas_conserva_el_significado_del_veredicto(self):
        for clave, esperado in (("g42", "Aproximación sin raíz certificada"), ("g30", "Raíz aproximada"), ("g46", "Cero verificado")):
            with self.subTest(clave=clave):
                rotulo, _, texto, _ = self.unico(clave, modelo.RESPUESTAS)
                self.assertEqual(rotulo, esperado)
                self.assertIn("Existencia", texto)
                self.assertIn("Cota de error", texto)

    def test_igualdad_solo_si_el_valor_no_esta_redondeado(self):
        texto, _ = self.fuente_de("g30")
        self.assertIn("f(a)=-9", junto(texto))
        self.assertIn("f(b)=6", junto(texto))
        self.assertIn("xapprox2.706528663635254", junto(texto))  # la aproximación se escribe completa, con ≈

    def test_las_graficas_dibujan_la_construccion_de_cada_metodo(self):
        def svgs(clave):
            _, documento = self.fuente_de(clave)
            return list(documento["recursos"].values())
        biseccion, = svgs("g30")
        self.assertIn("b − a =", biseccion)                    # la escalera de intervalos
        newton, = svgs("g42")       # esquema 4 (#171): el encuadre archivado ya es el de la primera tangente
        self.assertNotIn("zona ampliada", newton)
        self.assertEqual(newton.count("stroke-dasharray=\"6 3\""), 3 + 1)  # tres tangentes (+ la muestra de la leyenda)
        self.assertIn("x₀", newton)
        secante = "".join(svgs("g41"))
        self.assertIn("recta secante", secante)
        self.assertIn("x₁", secante)
        cero, = svgs("g46")
        self.assertIn("cero verificado", cero)
        self.assertNotIn("stroke-dasharray=\"6 3\"", cero.split("<text")[0])

    def test_un_encuadre_ancho_se_amplia_en_un_detalle(self):
        """Los esquemas ≤ 3 archivaban encuadres amplios: si las iteraciones caben en una franja, se amplían."""
        import math

        from frontend.web.calculadora.exportacion import graficas_raices
        from frontend.web.calculadora.resoluciones import contrato

        _, texto = self.cuaderno.obtener(self.ids["g42"])
        r = contrato.leer(texto)["resultado"]["resultado"]
        xs = [-1.5 + 0.05 * i for i in range(241)]
        ancha = {"tipo": "funcion", "intervalo": [xs[0], xs[-1]], "x": xs,
                 "y": [x * x - 3 * math.sin(x) - math.log(x + 2) for x in xs]}
        general, detalle = (svg for svg, _ in graficas_raices.raices("newton_raphson", ancha, r))
        self.assertIn("zona ampliada", general)
        self.assertNotIn("stroke-dasharray=\"6 3\"", general)  # sin tangentes ilegibles en la vista general
        self.assertEqual(detalle.count("stroke-dasharray=\"6 3\""), 3 + 1)

    def test_sin_muestras_utilizables_no_hay_grafica_ni_reevaluacion(self):
        """Lo que contrato.grafica_archivada rechaza, o una serie sin ningún punto evaluable, no se dibuja."""
        import sqlite3
        from contextlib import closing

        from frontend.web.calculadora.resoluciones import contrato

        identificador = self.ids["g42"]
        _, texto = self.cuaderno.obtener(identificador)
        for nombre, cambio in (("rechazada", lambda g: g.update(x=list(reversed(g["x"])))),
                               ("sin puntos", lambda g: g.update(y=[None] * len(g["y"])))):
            with self.subTest(nombre):
                doc = contrato.leer(texto)
                cambio(doc["grafica"])
                with closing(sqlite3.connect(self.archivo)) as db, db:
                    db.execute("UPDATE resoluciones SET documento = ? WHERE id = ?", (contrato.serializar(doc), identificador))
                modulo_almacen._ALMACENES.clear()
                self.cuaderno = modulo_almacen.almacen()
                fuente_typ, documento = self.fuente_de("g42")
                self.assertFalse(documento["recursos"])
                self.assertIn("no conserva muestras de f utilizables", fuente_typ)


class PruebasRaicesHistoricas(Semantica):
    """Esquemas 1 y 2: el veredicto y la cota del cálculo histórico, sin certificarlos con el motor actual."""

    claves = ("g30",)

    def test_esquema_2_se_cita_como_calculo_historico(self):
        import sqlite3
        from contextlib import closing

        from frontend.web.calculadora.resoluciones import contrato

        identificador = self.ids["g30"]
        _, texto = self.cuaderno.obtener(identificador)
        historica = contrato.leer(texto)
        historica["herramienta"]["esquema"] = 2
        for campo in ("evidencia_raiz", "intervalo_certificado"):
            historica["resultado"]["resultado"].pop(campo, None)
        historica["resultado"]["resultado"]["c"] = 123.25
        with closing(sqlite3.connect(self.archivo)) as db, db:
            db.execute("UPDATE resoluciones SET huella = ?, documento = ? WHERE id = ?",
                       (contrato.huella("metodos-cerrados", 2, historica["entrada"]), contrato.serializar(historica), identificador))
        modulo_almacen._ALMACENES.clear()
        self.cuaderno = modulo_almacen.almacen()
        _, documento = self.fuente_de("g30")
        (rotulo, estado, texto), = resultados(documento)
        self.assertEqual((rotulo, estado), ("Raíz aproximada (cálculo histórico)", "historico"))
        self.assertIn("123.25", texto)                      # el valor guardado, sin recalcular
        self.assertIn("no los recalcula ni los certifica", texto)
        self.assertNotIn("Existencia", texto)
        self.assertNotIn("certificada", texto.replace("no los recalcula ni los certifica", ""))
        pies = " ".join(b["pie"] for b in documento["bloques"] if b["tipo"] == "grafica")
        self.assertIn("cálculo histórico", pies)


class PruebasPresentadores(Semantica):
    """Revisión transversal: lo que cada presentador afirma, en los tres niveles de detalle."""

    claves = ("g13gs", "g20i", "g51", "g59", "g63", "l8a", "l9a", "l10")

    def test_independencia_relacion_y_verificacion(self):
        texto, documento = self.fuente_de("g63")
        (rotulo, estado, recuadro), = resultados(documento)
        self.assertEqual(estado, "exacto")
        self.assertIn("linealmente dependientes (rango 3 de 4)", recuadro)
        self.assertIn("-v_(1)-v_(2)+v_(4)=𝟎", junto(recuadro))  # α = (−1, −1, 0, 1)
        self.assertIn(r"-(1\,2\,0\,1)-(0\,1\,1\,-1)+(1\,3\,1\,0)=(0\,0\,0\,0)", junto(recuadro))
        self.assertIn("v_(4)=v_(1)+v_(2)", junto(recuadro))

    def test_inconsistente_con_el_signo_menos_tipografico(self):
        _, documento = self.fuente_de("g51")
        (_, estado, recuadro), = resultados(documento)
        self.assertEqual(estado, "exacto")
        self.assertIn("Inconsistente", recuadro)
        self.assertIn("0 = −20/7", recuadro)       # «−» de signo, no el guion «-20/7» del texto guardado
        self.assertNotIn("#\"\";", recuadro)        # ni párrafos vacíos

    def test_inversa_con_el_determinante_como_matematica(self):
        _, documento = self.fuente_de("g20i")
        (_, _, recuadro), = resultados(documento)
        self.assertIn('op("det")(A)=-146!=0', junto(recuadro).replace("≠", "!="))

    def test_operaciones_no_repite_el_resultado_al_final_del_desarrollo(self):
        texto, documento = self.fuente_de("g59")
        expresion1 = texto[texto.index('#etiqueta("Expresión 1")'):texto.index('#etiqueta("Expresión 2")')]
        desarrollo, recuadro = expresion1.split("#resultado(", 1)
        self.assertIn("1 + (- 1)", desarrollo)        # la suma entrada a entrada…
        self.assertNotIn("= mat(", desarrollo.split("mat(", 1)[1])  # …sin «= [resultado]» detrás
        self.assertIn("A + B = mat(", recuadro)        # el resultado, una sola vez
        error = texto[texto.index('#etiqueta("Expresión 4")'):]
        self.assertIn("No se puede calcular AB", error)

    def test_cofactores_anidados_con_su_propio_ambito(self):
        texto, _ = self.fuente_de("l8a")
        self.assertIn("#anidado[", texto)
        dentro = texto[texto.index("#anidado["):]
        self.assertIn("se cuentan dentro de", dentro[:600])
        self.assertIn("#etiqueta[$a_(11) = - 4$]", texto)  # cada término dice su entrada, como la app

    def test_conjuntos_tabla_completa_y_cardinales(self):
        texto, _ = self.fuente_de("l9a")
        self.assertIn('"2, 7, 8, 9, 10"', texto)        # la tabla no abrevia; el diagrama sí («(+1)»)
        texto10, _ = self.fuente_de("l10")
        self.assertIn("abs(A ∪ B ∪ C) = abs(A) + abs(B)", texto10)

    def test_los_niveles_reducidos_conservan_veredictos_y_advertencias(self):
        for nivel in (modelo.ESENCIAL, modelo.RESPUESTAS):
            with self.subTest(nivel=nivel):
                _, documento = self.fuente_de("g13gs", nivel)
                (rotulo, estado, recuadro), = resultados(documento)
                # El título que guardó la app (#170): cumplir o no las tolerancias, no «converger».
                titulo = "Gauss-Seidel no cumple las tolerancias en 150 iteraciones"
                self.assertEqual((rotulo, estado), (titulo, "sin_convergencia"))
                self.assertIn("no una solución del sistema", recuadro)
                self.assertIn(titulo, " ".join(documento["avisos"]))
                _, documento = self.fuente_de("g59", nivel)
                self.assertIn("No se puede calcular AB", escritura.fuente(documento, opciones(nivel=nivel)))


class PruebasContraejemplos168(Semantica):
    """Los contraejemplos de tests/test_fiabilidad_raices.py, tal como los guarda la app y los compone el PDF."""

    claves = ("l13a",)  # el ejercicio L13 entra completo: l13a … l13e

    def veredictos(self):
        arbol = fuente.proyecto(self.proyecto)
        documento = modelo.documento(arbol, opciones(portada=False, indice=False))
        return resultados(documento)

    def test_cada_contraejemplo_con_su_veredicto(self):
        rotulos = [(rotulo, estado) for rotulo, estado, _ in self.veredictos()]
        self.assertEqual(rotulos, [
            ("Sin convergencia", "sin_convergencia"),                    # Newton cerca del mínimo: agota iteraciones
            ("Aproximación sin raíz certificada", "sin_certificar"),  # secante: tolerancias cumplidas cerca de un mínimo > 0
            ("Método no aplicable", "sin_convergencia"),                 # bisección: signo sin certificar
            ("Aproximación sin raíz certificada", "sin_certificar"),  # Newton: cero de máquina sin verificar
            ("Cero verificado", "exacto"),                               # cancelación con raíz racional exacta
        ])

    def test_un_cero_de_maquina_sin_verificar_no_se_escribe_como_igualdad(self):
        _, _, texto = self.veredictos()[3]
        self.assertIn("abs(f(x))approx0", junto(texto))
        self.assertNotIn("f(x)=0", junto(texto))
        self.assertIn("Existencia: no certificada", texto)


class PruebasCompatibilidadIterativos(Semantica):
    """Esquema 2 de Jacobi/Gauss-Seidel (#170): la clasificación exacta decide antes que las tolerancias."""

    claves = ("l14a",)  # el ejercicio L14 entra completo: l14a, l14b y l14c

    def test_incompatible_sin_iteraciones_ni_despejes(self):
        texto, documento = self.fuente_de("l14a")
        (rotulo, estado, recuadro), = resultados(documento)
        self.assertEqual((rotulo, estado), ("Sistema incompatible", "exacto"))
        self.assertIn("El sistema carece de solución.", recuadro)
        self.assertIn('op("rango")(A)=1', junto(recuadro))
        self.assertIn('op("rango")(Abar.vb)=2', junto(recuadro))  # [A | b]
        self.assertIn("antes de iterar", recuadro)
        for ausente in ("Despejes", "x^((0))", "Residuos de la última"):
            self.assertNotIn(ausente, texto)
        self.assertIn("el sistema es incompatible", " ".join(documento["avisos"]))

    def test_indeterminado_verificado_es_una_de_infinitas_soluciones(self):
        texto, documento = self.fuente_de("l14b")
        self.assertIn("Sistema compatible indeterminado. Hay infinitas soluciones.", texto)
        (rotulo, estado, recuadro), = resultados(documento)
        self.assertEqual((rotulo, estado), ("Solución verificada", "exacto"))
        self.assertIn("El residuo exacto es cero.", recuadro)
        self.assertIn('dependede";$x^((0))$', junto(recuadro))
        self.assertIn(r"$x^((2))=(2\,0)$", junto(recuadro))  # componentes completas: «=», no «≈»

    def test_residuo_exacto_cero_es_solucion_aunque_el_criterio_quede_indefinido(self):
        from frontend.web.calculadora.resoluciones import contrato

        _, texto = self.cuaderno.obtener(self.ids["l14c"])
        metodo, = contrato.leer(texto)["resultado"]["iterativos"]["metodos"]
        self.assertEqual((metodo["estado"], metodo["convergio"], metodo["solucion_verificada"]),
                         ("criterio_indefinido", False, True))  # la premisa del caso
        _, documento = self.fuente_de("l14c")
        (rotulo, estado, recuadro), = resultados(documento)
        self.assertEqual((rotulo, estado), ("Solución verificada", "exacto"))
        self.assertNotIn("no una solución", recuadro)
        self.assertFalse(documento["avisos"])

    def test_esquema_1_se_cita_como_calculo_historico(self):
        import sqlite3
        from contextlib import closing

        from frontend.web.calculadora.resoluciones import contrato

        identificador = self.ids["l14b"]
        _, texto = self.cuaderno.obtener(identificador)
        historica = contrato.leer(texto)
        historica["herramienta"]["esquema"] = 1
        r = historica["resultado"]["iterativos"]
        for campo in ("clasificacion", "rango_a", "rango_aumentada", "ecuaciones_normalizadas"):
            r.pop(campo, None)
        for metodo in r["metodos"]:
            metodo.pop("solucion_verificada", None)
        with closing(sqlite3.connect(self.archivo)) as db, db:
            db.execute("UPDATE resoluciones SET huella = ?, documento = ? WHERE id = ?",
                       (contrato.huella("metodos-iterativos", 1, historica["entrada"]), contrato.serializar(historica),
                        identificador))
        modulo_almacen._ALMACENES.clear()
        self.cuaderno = modulo_almacen.almacen()
        texto, documento = self.fuente_de("l14b")
        (rotulo, estado, recuadro), = resultados(documento)
        self.assertEqual((rotulo, estado), ("Aproximación del cálculo histórico", "historico"))
        self.assertIn("antes de verificar la compatibilidad algebraica", recuadro)
        self.assertNotIn("Solución verificada", texto)
        self.assertNotIn("compatible", texto.replace("compatibilidad", ""))

    def test_residuo_no_nulo_que_seria_cero_en_float(self):
        from frontend.web.calculadora.exportacion.presentadores import iterativos

        self.assertEqual(junto(escritura.mat(iterativos._residuo(None))), '0<"magnitud"<5times10^(-324)')
