"""Reducción por filas, Sistemas lineales (Ax = b) e Independencia lineal."""

from .. import matematica as m
from ..matematica import M
from ..modelo import RESPUESTAS, COMPLETO, aviso, etiqueta, formula, juntas, p, partir_matriz, pasos, resultado, sistema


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


def ecuaciones_matriciales(datos, doc, ctx):
    r = datos["resultado"]
    incognitas = [m.lineal(x) for x in r["incognitas"]]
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
