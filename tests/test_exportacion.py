"""Exportación a PDF: modelo, presentadores, escritura segura, motor, trabajos y vistas (docs/exportacion.md).

Las pruebas que componen un PDF necesitan el compilador fijado (``scripts/obtener_typst.py``). Sin él se
omiten, salvo con ``PYGEBRA_REQUIERE_TYPST=1`` (CI), donde su ausencia es un fallo.
"""

import ast
import re
import hashlib
import json
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock, skipUnless

from django.test import Client, SimpleTestCase

from frontend.web.calculadora.exportacion import (escritorio, escritura, fuente, matematica as m, modelo, motor,
                                                  servicio, trabajos)
from frontend.web.calculadora.exportacion.presentadores import PRESENTADORES
from frontend.web.calculadora.resoluciones import almacen as modulo_almacen, registro
from tests import exportacion_casos as casos
from tests.test_resoluciones import CuadernoTemporal

RAIZ = Path(__file__).resolve().parents[1]
PAQUETE = RAIZ / "frontend" / "web" / "calculadora" / "exportacion"
HOSTIL = '#panic("x") $y$ "comillas" \\barra ] [ @etiqueta <a> *negrita* #read("/etc/passwd") #{1+1}\nlínea'


def _motor_disponible():
    try:
        motor.ejecutable()
        return True
    except motor.MotorNoDisponible:
        if os.environ.get("PYGEBRA_REQUIERE_TYPST") == "1":
            raise
        return False


CON_MOTOR = skipUnless(_motor_disponible(), "Sin el compilador fijado: uv run python scripts/obtener_typst.py")


def opciones(**cambios):
    return modelo.Opciones(**{"titulo": "Prueba", "fecha": "29/11/2026", **cambios})


def componer(arbol, carpeta, **cambios):
    """Compila en ``carpeta`` (sin la caché de trabajos) y devuelve (preparado, ruta del PDF)."""
    preparado = servicio.preparar(arbol, opciones(**cambios))
    trabajos._preparar_carpeta(carpeta, preparado.fuente, preparado.recursos)
    motor.compilar(carpeta, threading.Event())
    return preparado, carpeta / "documento.pdf"


class PruebasEstructura(SimpleTestCase):
    def test_un_presentador_por_ruta_registrada(self):
        self.assertEqual(set(PRESENTADORES), set(registro.ADAPTADORES))

    def test_el_exportador_no_importa_motores_matematicos(self):
        # Solo lectores de texto validados: el de funciones (funciones y derivadas guardadas como texto) y el de
        # tolerancias (el literal se lee exactamente como lo leyó la app, para compararlo con el umbral; R5-02).
        permitidos = {"backend.funciones_reales", "backend.tolerancias"}
        for archivo in PAQUETE.rglob("*.py"):
            arbol = ast.parse(archivo.read_text(encoding="utf-8"))
            for nodo in ast.walk(arbol):
                nombres = [nodo.module or ""] if isinstance(nodo, ast.ImportFrom) else \
                    [a.name for a in nodo.names] if isinstance(nodo, ast.Import) else []
                for nombre in nombres:
                    if nombre.startswith("backend"):
                        with self.subTest(archivo=archivo.name, modulo=nombre):
                            self.assertIn(nombre, permitidos)

    def test_la_marca_del_pdf_es_la_canonica(self):
        self.assertEqual((PAQUETE / "recursos" / "marca.svg").read_bytes().replace(b"\r\n", b"\n"),
                         (RAIZ / "assets" / "brand" / "svg" / "pygebra-mark-black.svg").read_bytes().replace(b"\r\n", b"\n"))

    def test_fuentes_con_licencia(self):
        fuentes = sorted(p.name for p in (PAQUETE / "recursos" / "fuentes").glob("*.otf"))
        self.assertTrue(any(f.startswith("Libertinus") for f in fuentes) and any(f.startswith("SourceSans3") for f in fuentes))
        licencias = {p.name for p in (PAQUETE / "recursos" / "licencias").iterdir()}
        self.assertEqual(licencias, {"OFL-Libertinus.txt", "OFL-SourceSans3.md"})

    def test_el_obtenedor_fija_la_version_del_motor(self):
        texto = (RAIZ / "scripts" / "obtener_typst.py").read_text(encoding="utf-8")
        self.assertIn("from frontend.web.calculadora.exportacion.motor import VERSION", texto)
        huellas = re.findall(r'"([0-9a-f]{64})"', texto)
        self.assertEqual(len(huellas), 2)  # Windows y Linux, publicadas por la release


class PruebasMatematica(SimpleTestCase):
    def test_notacion_de_los_servicios(self):
        casos_ = {
            "F2 = F2 - (3/2)F1": 'F_(2) arrow.l F_(2) - frac(3, 2) F_(1)',
            "F2 <-> F3": "F_(2) ↔ F_(3)",
            "x1 + 30/77x5 = 171/77": "x_(1) + frac(30, 77) x_(5) = frac(171, 77)",
            "x5 es libre": 'x_(5) " es libre "',
            "a[1,2]": "a_(12)",
        }
        for texto, esperado in casos_.items():
            with self.subTest(texto=texto):
                fila = m.operacion_fila(texto) if texto.startswith("F2 =") else m.lineal(texto)
                self.assertEqual(escritura.mat(fila), esperado)

    def test_flotantes_como_la_app(self):
        self.assertEqual(m.flotante(-0.0), ("num", "0"))
        self.assertEqual(m.magnitud(8.433416849307207e-07), ("sci", ("num", "8.43"), "-7"))
        self.assertEqual(m.tolerancia("10^-6"), ("sup", ("num", "10"), ("num", "−6")))
        self.assertEqual(m.tolerancia("0.01%"), ("row", [("num", "0.01"), ("txt", " %")]))

    def test_funciones_desde_el_arbol_validado(self):
        self.assertEqual(escritura.mat(m.ecuacion("√(2x^3/(x − 3))")), "sqrt(frac(2 x^(3), x - 3)) = 0")
        self.assertEqual(escritura.mat(m.funcion("e^(1/x) + 2x/tan(x) = 2")),
                         'e^(frac(1, x)) + frac(2 x, op("tan")(x)) - 2')

    def test_texto_del_usuario_siempre_es_literal(self):
        self.assertEqual(escritura.texto('a"b\\c#d'), '#"a\\"b\\\\c#d";')
        self.assertEqual(escritura.mat(("txt", "#x")), '"#x"')
        self.assertEqual(escritura.mat(("var", "#panic", None)), '"#panic"')

    def test_textos_del_motor_con_la_notacion_del_resultado(self):
        from frontend.web.calculadora.exportacion.presentadores import sistemas
        partes = sistemas._conclusion({"clasificacion": "Consistente de soluciones infinitas",
                                       "justificacion": ["Las variables x7, x8 y x9 no tienen pivote, por lo que son libres."]})
        self.assertEqual(partes[1]["partes"], ["Las variables x₇, x₈ y x₉ no tienen pivote, por lo que son libres."])

    def test_tabla_larga_se_mide_por_sus_celdas_mas_anchas(self):
        # Medir una tabla de cientos de filas duplicaba tiempo y memoria: Typst mide solo esta muestra.
        filas = [[("num", str(i)), ("num", "7" * (3 + i % 5))] for i in range(1, 40)]
        larga = escritura.bloque({"tipo": "tabla", "encabezado": ["n", "x"], "filas": filas, "ancha": True})
        muestra = larga.split("muestra: (", 1)[1]
        self.assertEqual(muestra.count("$"), 2 * 2 * 2)  # dos filas sintéticas de dos celdas
        self.assertRegex(muestra, r"^\$\d\d\$")  # una n de dos cifras, no «1»
        self.assertIn("$7777777$", muestra)
        corta = escritura.bloque({"tipo": "tabla", "encabezado": ["n", "x"], "filas": filas[:5], "ancha": True})
        self.assertNotIn("muestra:", corta)


class Corpus(CuadernoTemporal, SimpleTestCase):
    """Un cuaderno con resoluciones reales: parte de la guía y casos límite."""

    plan = casos.GUIA

    def setUp(self):
        super().setUp()
        self.cliente = Client()
        self.cuaderno = modulo_almacen.almacen()
        self.proyecto, self.ids, fallidos = casos.poblar(self.cliente, self.cuaderno, self.plan, "Corpus")
        self.assertEqual(fallidos, [])
        self.addCleanup(trabajos.limpiar)
        self.carpeta = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))


class PruebasModelo(Corpus):
    def test_los_tres_niveles_sin_fallos_de_presentacion(self):
        arbol = fuente.proyecto(self.proyecto)
        for nivel in modelo.NIVELES:
            with self.subTest(nivel=nivel):
                documento = modelo.documento(arbol, opciones(nivel=nivel))
                textos = json.dumps(documento["bloques"], ensure_ascii=False, default=str)
                self.assertNotIn("no se pudo componer", textos)
                self.assertNotIn("aún no tiene presentación", textos)

    def test_avisos_antes_de_guardar(self):
        avisos = modelo.documento(fuente.proyecto(self.proyecto), opciones())["avisos"]
        self.assertIn("Ejercicio 13: Gauss-Seidel no cumple las tolerancias en 150 iteraciones", avisos)
        self.assertIn("Ejercicio 15: no tiene resoluciones incluidas", avisos)
        self.assertTrue(any("Ejercicio 59" in a and "error" in a for a in avisos))

    def test_valores_exactos_guardados_llegan_a_la_fuente(self):
        preparado = servicio.preparar(fuente.proyecto(self.proyecto), opciones())
        # Ej. 12: x₁ = 162683/104610 tal como lo guardó Reducción por filas; Ej. 20: det(A) = −146.
        self.assertIn("frac(162683, 104610)", preparado.fuente)
        self.assertIn("146", preparado.fuente)

    def test_no_se_recalcula_nada(self):
        objetivos = ["backend.gauss_jordan.aplicar_gauss_jordan", "backend.sistemas_iterativos.resolver_iterativo",
                     "backend.biseccion.biseccion", "backend.matriz_inversa.calcular_inversa"]
        parches = []
        for objetivo in objetivos:
            try:
                parches.append(mock.patch(objetivo, side_effect=AssertionError(f"recalculó con {objetivo}")))
            except (AttributeError, ModuleNotFoundError):
                continue
        for parche in parches:
            try:
                parche.start()
            except AttributeError:
                continue
            self.addCleanup(parche.stop)
        servicio.preparar(fuente.proyecto(self.proyecto), opciones())

    def test_orden_e_inclusion_efectiva(self):
        cuaderno = self.cuaderno
        secciones = cuaderno.secciones(self.proyecto)
        ejercicios = cuaderno.ejercicios(self.proyecto)
        # Fuera: la sección II entera, el ejercicio 30 y una referencia del 13; el 52 pasa delante del 51.
        cuaderno.incluir("secciones", [secciones[1]["id"]], False)
        cuaderno.incluir("ejercicios", [next(e["id"] for e in ejercicios if e["numero"] == "30")], False)
        ref13 = [r for r in cuaderno.referencias(proyecto=self.proyecto) if r["id"] == self.ids["g13gs"]][0]
        cuaderno.incluir("referencias", [ref13["ref"]], False)
        e52 = next(e["id"] for e in ejercicios if e["numero"] == "52")
        cuaderno.colocar("ejercicios", e52, antes=next(e["id"] for e in ejercicios if e["numero"] == "51"))
        documento = modelo.documento(fuente.proyecto(self.proyecto), opciones())
        numeros = [b["numero"] for b in documento["bloques"] if b["tipo"] == "ejercicio"]
        self.assertNotIn("20", numeros)
        self.assertNotIn("30", numeros)
        self.assertLess(numeros.index("52"), numeros.index("51"))
        rotulos = [b["herramienta"] for b in documento["bloques"] if b["tipo"] == "resolucion"]
        self.assertEqual(sum("Gauss-Seidel" in r and "Jacobi" not in r for r in rotulos), 0)
        # Volver a incluir la sección conserva las preferencias propias de sus ejercicios.
        cuaderno.incluir("secciones", [secciones[1]["id"]], True)
        numeros = [b["numero"] for b in modelo.documento(fuente.proyecto(self.proyecto), opciones())["bloques"] if b["tipo"] == "ejercicio"]
        self.assertIn("20", numeros)

    def test_referencia_reutilizada_con_inclusion_independiente(self):
        otro = self.cuaderno.crear_proyecto("Otro")
        ejercicio = self.cuaderno.crear_ejercicio("Inversa", proyecto=otro, numero="1")
        self.cuaderno.anadir([self.ids["g20i"]], ejercicio)
        ref = self.cuaderno.referencias(proyecto=otro)[0]
        self.cuaderno.incluir("referencias", [ref["ref"]], False)
        aqui = modelo.documento(fuente.proyecto(self.proyecto), opciones())
        alla = modelo.documento(fuente.proyecto(otro), opciones())
        self.assertTrue(any(b["tipo"] == "resolucion" and "inversa" in b["herramienta"].lower() for b in aqui["bloques"]))
        self.assertFalse(any(b["tipo"] == "resolucion" for b in alla["bloques"]))

    def test_registros_danados_futuros_y_antiguos_se_senalan(self):
        with self.cuaderno.conexion() as db:
            db.execute("UPDATE resoluciones SET documento = '{roto' WHERE id = ?", (self.ids["g30"],))
            futuro = json.dumps({"contrato": "pygebra.resolucion", "version": 99})
            db.execute("UPDATE resoluciones SET documento = ? WHERE id = ?", (futuro, self.ids["g42"]))
        documento = modelo.documento(fuente.proyecto(self.proyecto), opciones())
        textos = [b["texto"] for b in documento["bloques"] if b["tipo"] == "aviso"]
        self.assertTrue(any("registro dañado" in t for t in textos))
        self.assertTrue(any("versión más reciente" in t for t in textos))

    def test_raices_del_esquema_1_se_leen_como_absolutas(self):
        texto = self.cuaderno.obtener(self.ids["g30"])[1]
        doc = json.loads(texto)
        doc["herramienta"]["esquema"] = 1
        for clave in ("criterio", "valor_criterio"):
            doc["resultado"]["resultado"].pop(clave, None)
        with self.cuaderno.conexion() as db:
            db.execute("UPDATE resoluciones SET documento = ? WHERE id = ?", (json.dumps(doc, ensure_ascii=False), self.ids["g30"]))
        documento = modelo.documento(fuente.proyecto(self.proyecto), opciones())
        self.assertNotIn("no se pudo componer", json.dumps(documento["bloques"], ensure_ascii=False, default=str))

    def test_advertencias_guardadas_se_muestran_sin_interpretar(self):
        ctx = modelo.Contexto()
        bloques = modelo.advertencias({"resultado": {"advertencias": ["La cota no está certificada."]},
                                       "metodos": [{"advertencia": "Sistema incompatible."}]}, ctx)
        self.assertEqual([b["texto"] for b in bloques], ["La cota no está certificada.", "Sistema incompatible."])
        self.assertEqual(len(ctx.avisos), 2)

    def test_un_fallo_de_presentacion_se_indica_con_el_resumen_de_lectura(self):
        def roto(datos, doc, ctx):
            raise KeyError("forma inesperada")

        with mock.patch.dict(PRESENTADORES, {"metodos-iterativos": roto}), self.assertLogs(modelo.LOG, "ERROR"):
            documento = modelo.documento(fuente.resolucion(self.ids["g13gs"]), opciones())
        textos = json.dumps(documento["bloques"], ensure_ascii=False, default=str)
        self.assertIn("no se pudo componer", textos)
        self.assertIn("Gauss-Seidel no cumple las tolerancias en 150 iteraciones", textos)  # registro.resumen_lectura

    def test_seleccion_y_resolucion_suelta(self):
        suelta = modelo.documento(fuente.resolucion(self.ids["g20d"]), opciones())
        self.assertEqual(suelta["meta"]["resoluciones"], 1)
        varias = modelo.documento(fuente.seleccion([self.ids["g12"], self.ids["g30"]]), opciones())
        self.assertEqual(varias["meta"]["resoluciones"], 2)
        with self.assertRaises(fuente.SinContenido):
            fuente.seleccion([999999])


@CON_MOTOR
class PruebasComposicion(Corpus):
    def test_compila_sin_desbordes_en_ambos_disenos(self):
        arbol = fuente.proyecto(self.proyecto)
        for diseno, papel in (("editorial", "carta"), ("compacto", "a4")):
            with self.subTest(diseno=diseno, papel=papel):
                carpeta = self.carpeta / diseno
                componer(arbol, carpeta, diseno=diseno, papel=papel)
                self.assertEqual(motor.consultar(carpeta, "<desborde>"), [])
                self.assertGreater(trabajos.contar_paginas(carpeta / "documento.pdf"), 10)

    def test_contenido_hostil_nunca_se_ejecuta(self):
        seccion = self.cuaderno.crear_seccion(self.proyecto, HOSTIL)
        self.cuaderno.crear_ejercicio(HOSTIL, proyecto=self.proyecto, seccion=seccion, numero='9"#', enunciado=HOSTIL)
        self.cuaderno.renombrar(self.ids["g12"], HOSTIL)
        arbol = fuente.proyecto(self.proyecto)
        # Si algo se interpretara como código, #panic o #read harían fallar la compilación.
        preparado, pdf = componer(arbol, self.carpeta / "hostil", titulo=HOSTIL, autor=HOSTIL, institucion=HOSTIL)
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))

    def test_mismo_contenido_mismos_bytes(self):
        arbol = fuente.proyecto(self.proyecto)
        _, uno = componer(arbol, self.carpeta / "uno", nivel="respuestas")
        _, dos = componer(arbol, self.carpeta / "dos", nivel="respuestas")
        self.assertEqual(hashlib.sha256(uno.read_bytes()).hexdigest(), hashlib.sha256(dos.read_bytes()).hexdigest())


class PruebasLimite(Corpus):
    plan = casos.LIMITE

    def test_presentadores_de_las_rutas_restantes(self):
        documento = modelo.documento(fuente.proyecto(self.proyecto), opciones())
        textos = json.dumps(documento["bloques"], ensure_ascii=False, default=str)
        self.assertNotIn("no se pudo componer", textos)
        for herramienta in ("Sistemas lineales", "Determinantes", "Operaciones con conjuntos", "Cardinalidad",
                            "Conversión de bases", "Conversión de números romanos"):
            with self.subTest(herramienta=herramienta):
                self.assertIn(herramienta, textos)

    @CON_MOTOR
    def test_contenido_ancho_sin_desbordes(self):
        carpeta = self.carpeta / "limite"
        componer(fuente.proyecto(self.proyecto), carpeta)
        self.assertEqual(motor.consultar(carpeta, "<desborde>"), [])
        escalas = motor.consultar(carpeta, "<escalado>")
        self.assertTrue(all(e >= 0.78 for e in escalas))


@CON_MOTOR
class PruebasTrabajos(Corpus):
    plan = casos.GUIA[:5]

    def _preparado(self, **cambios):
        return servicio.preparar(fuente.proyecto(self.proyecto), opciones(**cambios))

    def test_reutiliza_el_pdf_mientras_no_cambia_nada(self):
        p = self._preparado()
        primero = trabajos.iniciar("canal", p.fuente, p.recursos, p.titulo)
        primero.terminado.wait(120)
        self.assertEqual(primero.estado, "listo")
        segundo = trabajos.iniciar("canal", p.fuente, p.recursos, p.titulo)
        self.assertIs(primero, segundo)
        otro = self._preparado(nivel="respuestas")
        self.assertIsNot(trabajos.iniciar("canal", otro.fuente, otro.recursos, otro.titulo), primero)

    def test_cancelar_termina_el_proceso_y_borra_la_carpeta(self):
        p = self._preparado()
        trabajo = trabajos.iniciar("cancelar", p.fuente, p.recursos, p.titulo)
        trabajos.cancelar(trabajo.huella)
        self.assertIn(trabajo.estado, ("cancelado", "listo"))
        if trabajo.estado == "cancelado":
            self.assertFalse(trabajo.carpeta.exists())
            self.assertIsNone(trabajos.obtener(trabajo.huella))

    def test_un_cambio_de_opciones_cancela_la_composicion_obsoleta(self):
        primero = self._preparado()
        segundo = self._preparado(nivel="esencial")
        viejo = trabajos.iniciar("rapido", primero.fuente, primero.recursos, primero.titulo)
        nuevo = trabajos.iniciar("rapido", segundo.fuente, segundo.recursos, segundo.titulo)
        viejo.terminado.wait(60)
        nuevo.terminado.wait(120)
        self.assertIn(viejo.estado, ("cancelado", "listo"))
        self.assertEqual(nuevo.estado, "listo")

    def test_guardar_copia_los_mismos_bytes(self):
        p = self._preparado(nivel="respuestas")
        trabajo = trabajos.iniciar("guardar", p.fuente, p.recursos, p.titulo)
        trabajo.terminado.wait(120)
        destino = trabajos.guardar(trabajo, self.carpeta / "copia.pdf")
        self.assertEqual(destino.read_bytes(), trabajo.pdf.read_bytes())
        self.assertEqual(list(self.carpeta.glob(".*parcial")), [])

    def test_limpiar_borra_los_temporales_del_proceso(self):
        p = self._preparado(nivel="respuestas")
        trabajo = trabajos.iniciar("limpiar", p.fuente, p.recursos, p.titulo)
        trabajo.terminado.wait(120)
        trabajos.limpiar()
        self.assertFalse(trabajos.carpeta_proceso().exists())


class PruebasTemporales(SimpleTestCase):
    def test_huerfanos_antiguos_se_borran_y_los_recientes_no(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with mock.patch.object(trabajos, "base", return_value=base):
            viejo, reciente = base / "111", base / "222"
            for carpeta in (viejo, reciente):
                (carpeta / "x").mkdir(parents=True)
                (carpeta / "x" / "documento.typ").write_text("x", encoding="utf-8")
            antes = time.time() - trabajos.HUERFANOS - 60
            os.utime(viejo / "x" / "documento.typ", (antes, antes))
            os.utime(viejo / "x", (antes, antes))
            os.utime(viejo, (antes, antes))
            self.assertEqual(trabajos.limpiar_huerfanos(), 1)
            self.assertFalse(viejo.exists())
            self.assertTrue(reciente.exists())

    def test_nombres_de_archivo_validos_en_windows(self):
        self.assertEqual(trabajos.nombre_archivo('Guía 2: matrices/"final"?'), "Guía 2 matrices final.pdf")
        self.assertEqual(trabajos.nombre_archivo("..."), "Documento PyGebra.pdf")


class PruebasVistas(Corpus):
    plan = casos.GUIA[:5]

    def _componer(self, **datos):
        base = {"proyecto": self.proyecto, "titulo": "", "nivel": "respuestas", "diseno": "editorial", "papel": "carta",
                "portada": "on", "indice": "on", "graficas": "on", "definidas": "True", "canal": "prueba"}
        return self.cliente.post("/resoluciones/exportar/componer/", base | datos)

    def _esperar(self, respuesta):
        datos = respuesta.json()
        while datos["estado"] == "componiendo":
            time.sleep(0.2)
            datos = self.cliente.get(datos["estado_url"]).json()
        return datos

    def test_pagina_con_lo_esencial_y_mas_opciones_plegadas(self):
        respuesta = self.cliente.get(f"/resoluciones/exportar/?proyecto={self.proyecto}")
        self.assertContains(respuesta, "Exportar PDF")
        html = respuesta.content.decode()
        self.assertIn('name="titulo"', html)
        self.assertIn("data-exportar-mas", html)
        self.assertNotRegex(html, r"<details[^>]*\bopen\b")
        self.assertContains(self.cliente.get(f"/resoluciones/proyectos/{self.proyecto}/"), f"/resoluciones/exportar/?proyecto={self.proyecto}")

    def test_alcance_inexistente_es_404_y_sin_alcance_explica_de_donde_exportar(self):
        self.assertEqual(self.cliente.get("/resoluciones/exportar/?proyecto=9999").status_code, 404)
        self.assertEqual(self.cliente.post("/resoluciones/exportar/componer/", {"nivel": "completo"}).status_code, 404)
        pagina = self.cliente.get("/resoluciones/exportar/")
        self.assertContains(pagina, "Elige primero qué exportar")
        self.assertNotContains(pagina, "data-exportar-form")

    @CON_MOTOR
    def test_componer_estado_documento_y_descarga(self):
        datos = self._esperar(self._componer())
        self.assertEqual(datos["estado"], "listo")
        pdf = self.cliente.get(datos["pdf"])
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertEqual(pdf["X-Frame-Options"], "SAMEORIGIN")
        self.assertTrue(b"".join(pdf.streaming_content).startswith(b"%PDF"))
        pdf.close()
        descarga = self.cliente.get(datos["descarga"])
        self.assertIn("attachment", descarga["Content-Disposition"])
        descarga.close()
        self.assertEqual(self.cliente.post(datos["guardar"]).status_code, 400)  # en la web se descarga

    @CON_MOTOR
    def test_sin_javascript_la_pagina_compone_y_muestra_el_pdf(self):
        respuesta = self.cliente.get(f"/resoluciones/exportar/?proyecto={self.proyecto}&componer=1&nivel=respuestas"
                                     "&diseno=compacto&papel=a4&definidas=True&titulo=T")
        self.assertContains(respuesta, "documento.pdf#view=FitH")

    @CON_MOTOR
    def test_guardar_como_en_escritorio(self):
        datos = self._esperar(self._componer())
        destino = Path(self.enterContext(tempfile.TemporaryDirectory())) / "elegido"
        with mock.patch.object(escritorio, "_ventana", object()), \
                mock.patch.object(escritorio, "elegir_destino", return_value=destino.with_suffix(".pdf")), \
                mock.patch.object(escritorio, "abrir") as abrir:
            guardado = self.cliente.post(datos["guardar"]).json()
            self.assertEqual(guardado["estado"], "guardado")
            self.assertTrue(destino.with_suffix(".pdf").read_bytes().startswith(b"%PDF"))
            self.cliente.post(datos["guardar"].replace("guardar/", "abrir/"), {"indice": guardado["indice"]})
            abrir.assert_called_once_with(destino.with_suffix(".pdf"))
            # Abrir solo acepta lo que esta sesión guardó.
            self.assertEqual(self.cliente.post(datos["guardar"].replace("guardar/", "abrir/"), {"indice": "7"}).status_code, 404)
        with mock.patch.object(escritorio, "_ventana", object()), \
                mock.patch.object(escritorio, "elegir_destino", return_value=None):
            self.assertEqual(self.cliente.post(datos["guardar"]).json()["estado"], "cancelado")
        with mock.patch.object(escritorio, "_ventana", object()), \
                mock.patch.object(escritorio, "elegir_destino", return_value=destino.with_suffix(".pdf")), \
                mock.patch.object(trabajos, "guardar", side_effect=PermissionError(13, "Permiso denegado")):
            error = self.cliente.post(datos["guardar"]).json()
            self.assertEqual(error["estado"], "error")
            self.assertIn("otra ubicación", error["error"])

    def test_proyecto_vacio_no_compone(self):
        vacio = self.cuaderno.crear_proyecto("Vacío")
        respuesta = self.cliente.get(f"/resoluciones/exportar/?proyecto={vacio}")
        self.assertContains(respuesta, "El documento está vacío")
        self.assertNotContains(respuesta, "data-exportar-pdf")
