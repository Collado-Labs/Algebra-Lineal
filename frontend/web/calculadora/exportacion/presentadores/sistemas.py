"""Reducción por filas, Sistemas lineales (Ax = b) e Independencia lineal."""

from .. import matematica as m
from ..matematica import M
from ..modelo import RESPUESTAS, COMPLETO, anidado, aviso, etiqueta, formula, juntas, p, partir_matriz, pasos, resultado, sistema
from .matrices import procedimiento_determinante


def _dicho(texto):
    """Un texto del motor («Las variables x7 y x8 son libres») con la notación del resultado en la app: x₇, x₈."""
    return p(m.prosa(texto))


def _metodo_reduccion(r, ctx, titulo=True):
    """Un método (Gauss o Gauss-Jordan) de una matriz aumentada ya guardada."""
    barra = len(r["matriz_inicial"][0]) - 1
    bloques = [etiqueta(r["metodo"])] if titulo else []
    if r.get("reescritas") and ctx.nivel != RESPUESTAS:
        bloques += [p("Escrito en la forma estándar:"), sistema(m.lineal(e["estandar"]) for e in r["reescritas"])]
    bloques.append(p("Matriz aumentada del sistema:"))
    bloques += partir_matriz(m.matriz(r["matriz_inicial"], barra))
    bloques += pasos(r["pasos"], barra, ctx)
    if ctx.nivel != RESPUESTAS:
        bloques.append(p(f"{r['etiqueta_matriz']}:"))
        bloques += partir_matriz(m.matriz(r["matriz_final"], barra))
        pivotes = ", ".join(str(c) for c in r["columnas_pivote"]) or "ninguna"
        bloques.append(p(f"Columnas pivote: {pivotes}."))
        if r.get("mostrar_sistema_resultante") and r.get("ecuaciones_resultantes"):
            bloques += [p("Sistema resultante:"), sistema(m.lineal(e) for e in r["ecuaciones_resultantes"])]
    return bloques


def _conclusion(r):
    partes = [_dicho(r["clasificacion"] + "."), *(_dicho(j) for j in r.get("justificacion") or () if str(j).strip())]
    if r.get("solucion_general"):
        partes.append(sistema(m.lineal(e) for e in r["solucion_general"]))
    return partes


def reduccion_filas(datos, doc, ctx):
    resultados = datos["resultados"]
    bloques = []
    for r in resultados:
        bloques += _metodo_reduccion(r, ctx, titulo=len(resultados) > 1)
    # Comparar ambos: un solo resultado, porque los dos métodos coinciden siempre en la solución.
    bloques.append(resultado(*_conclusion(resultados[-1])))
    return bloques


def _notacion(texto):
    """«[L | b]» como matemática; «Forma reducida de [U | y]», como texto."""
    return M(m.lineal(texto)) if str(texto).startswith("[") else m.prosa(str(texto)[:1].lower() + str(texto)[1:])


def _lu(r, ctx):
    """Ax = b por LU: A = LU, Ly = b y Ux = y; si LU no se puede, hasta dónde llegó la reducción."""
    lu = r["lu"]
    bloques = [etiqueta("Factorización A = LU"), p("La factorización usa únicamente reemplazos de filas, sin intercambios.")]
    if lu.get("aplicable"):
        bloques += [p("Se obtiene A = LU con:"),
                    *juntas((("var", "L", None), m.matriz(lu["l"])), (("var", "U", None), m.matriz(lu["u"])))]
        for etapa in lu.get("etapas") or ():
            barra = etapa.get("columnas_izquierda")
            bloques += [etiqueta(etapa["titulo"]), p("Matriz inicial ", _notacion(etapa["inicial"]), ":"),
                        *partir_matriz(m.matriz(etapa["matriz_inicial"], barra)), *pasos(etapa.get("pasos") or [], barra, ctx),
                        p("Matriz final: ", _notacion(etapa["final"]), f". {etapa['lectura']}"),
                        *partir_matriz(m.matriz(etapa["matriz_final"], barra))]
    else:
        bloques += [*pasos(lu.get("pasos") or [], None, ctx), p("La reducción se detiene aquí:"),
                    *partir_matriz(m.matriz(lu["u"]))]
    if lu.get("mensaje") and lu["mensaje"] != " ".join(r.get("justificacion") or ()):  # la justificación va en el resultado
        bloques.append(_dicho(lu["mensaje"]))
    return bloques


def _cramer(r, ctx):
    """Ax = b por Cramer: D = det(A), cada Dᵢ = det(Aᵢ) con su cálculo (el de Determinantes) y xᵢ = Dᵢ/D."""
    cramer = r["cramer"]
    bloques = [etiqueta("Regla de Cramer"),
               p("Se calcula D = det(A); cada Dᵢ = det(Aᵢ), donde Aᵢ es A con su columna i reemplazada por b; "
                 "y xᵢ = Dᵢ/D.")]

    def determinante(nombre, matriz, calculo, nota_matriz=None):
        valor = (("op", "="), m.numero(calculo["determinante"])) if calculo.get("aplicable", True) else ()
        partes = [formula(m.lineal(nombre), ("op", "="), ("fn", "det", m.lineal(matriz)), *valor)]
        if ctx.nivel == COMPLETO:
            dentro = [etiqueta(f"Cálculo de {nombre}"), *([p(nota_matriz)] if nota_matriz else []),
                      *procedimiento_determinante(calculo, ctx)]
            if not calculo.get("aplicable", True) and calculo.get("motivo"):
                dentro.append(_dicho(calculo["motivo"]))
            partes.append(anidado(*dentro))
        return partes

    bloques += determinante("D", "A", cramer["principal"])
    for etapa in cramer.get("reemplazos") or ():
        calculo, matriz = etapa["determinante"], etapa["nombre_matriz"]
        bloques += [p(f"Se reemplaza la columna {etapa['columna']} de A por b; ", M(m.lineal(matriz)),
                      " conserva las demás columnas de A:"), *partir_matriz(m.matriz(calculo["matriz"]), m.lineal(matriz)),
                    *determinante(etapa["nombre"], matriz, calculo, f"En este desarrollo, A representa {matriz}.")]
        if etapa.get("cociente"):
            bloques.append(formula(m.lineal(etapa["cociente"])))
    return bloques  # cramer["mensaje"] es la justificación, que da el recuadro del resultado


def ecuaciones_matriciales(datos, doc, ctx):
    r = datos["resultado"]
    # La columna de incógnitas se guarda como la dibuja la app: [["x1"], ["x2"], …].
    incognitas = [m.lineal(x[0] if isinstance(x, (list, tuple)) else x) for x in r["incognitas"]]
    bloques = [p("Se resuelve ", M(("var", "A", None), ("var", "x", None), ("op", "="), ("var", "b", None)),
                 f" con A de {r['filas']}×{r['columnas']}:"),
               *juntas((("var", "A", None), m.matriz(r["a"])), (("var", "b", None), m.vector(r["b"])))]
    if ctx.nivel != RESPUESTAS:
        bloques += [p("Como sistema de ecuaciones:"), sistema(m.lineal(e) for e in r["ecuaciones"])]
        if ctx.nivel == COMPLETO and r.get("ecuacion_vectorial"):
            bloques += [p("Como combinación lineal de las columnas de A:"),
                        formula(m.lineal(r["ecuacion_vectorial"]["simbolica"]))]
    for metodo in r["metodos"]:
        bloques += _metodo_reduccion(metodo, ctx, titulo=len(r["metodos"]) > 1)
    if ctx.nivel != RESPUESTAS:
        bloques += (_lu(r, ctx) if r.get("lu") else []) + (_cramer(r, ctx) if r.get("cramer") else [])
    final = [_dicho(r["enunciado"]), *(_dicho(j) for j in r.get("justificacion") or () if str(j).strip())]
    if r.get("solucion_general"):
        final.append(sistema(m.lineal(e) for e in r["solucion_general"]))
    if r.get("x") and r.get("clasificacion_clave") == "unica":
        final.append(formula(("var", "x", None), ("op", "="), ("mat", [[x] for x in incognitas], None), ("op", "="), m.vector(r["x"])))
    elif r.get("x") and r.get("clasificacion_clave") != "inconsistente" and ctx.nivel == COMPLETO:
        final.append(p("Una solución particular: ", M(("var", "x", None), ("op", "="), m.vector(r["x"])), "."))
    interpretacion = r.get("interpretacion") or {}
    if interpretacion.get("texto"):
        final.append(_dicho(interpretacion["texto"]))
    if interpretacion.get("igualdad"):
        final.append(formula(m.lineal(interpretacion["igualdad"])))
    if r.get("clasificacion_clave") == "no_aplicable":
        # Cramer con D = 0 (o un determinante que no se pudo completar): el método no clasifica el sistema.
        ctx.avisar(r["enunciado"][:1].lower() + r["enunciado"][1:].rstrip("."))  # «LU», «D = 0» conservan su forma
        bloques.append(resultado(*final, estado="sin_convergencia", rotulo="Método no aplicable"))
    else:
        bloques.append(resultado(*final))
    comprobacion = r.get("comprobacion")
    if comprobacion and ctx.nivel == COMPLETO:
        bloques += [etiqueta("Comprobación"),
                    formula(m.matriz(comprobacion["a"]), m.vector(comprobacion["x"]), ("op", "="), m.vector(comprobacion["producto"]),
                            ("op", "=" if comprobacion["coincide"] else "≠"), m.vector(comprobacion["b"]))]
        if not comprobacion["coincide"]:
            bloques.append(aviso("El producto Ax no coincide con b.", "error"))
    return bloques


def independencia(datos, doc, ctx):
    r = datos["resultado"]
    bloques = [p("Se plantea ", m.lineal(r["planteamiento"]), " y se reduce la matriz de coeficientes aumentada:")]
    bloques += partir_matriz(m.matriz(r["matriz_aumentada"], r["cantidad"]))
    bloques += pasos(r["pasos"], r["cantidad"], ctx)
    if ctx.nivel != RESPUESTAS:
        bloques.append(p("Matriz reducida:"))
        bloques += partir_matriz(m.matriz(r["matriz_reducida"], r["cantidad"]))
        libres = m.lineal(r["variables_libres"]) if r.get("variables_libres") else ("txt", "ninguna")
        bloques += [p(f"Rango {r['rango']}; columnas pivote {r['pivotes'] or 'ninguna'}; variables libres: ", libres, "."),
                    sistema(m.lineal(e) for e in r["solucion"])]
    conclusion = "linealmente independientes" if r["es_independiente"] else "linealmente dependientes"
    final = [p(f"Los vectores son {conclusion} (rango {r['rango']} de {r['cantidad']}).")]
    relacion = r.get("relacion")
    if relacion:
        final += [p("Relación de dependencia con ", m.lineal(relacion["asignacion"]), ":"),
                  formula(m.lineal(relacion["igualdad"])), formula(m.lineal(relacion["despeje"]))]
        if ctx.nivel == COMPLETO and relacion.get("verificacion"):
            final += [p("Verificación:"), formula(m.lineal(relacion["verificacion"]))]
    bloques.append(resultado(*final))
    return bloques
