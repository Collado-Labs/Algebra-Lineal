"""Jacobi, Gauss-Seidel y su comparación: despejes, tabla de iteraciones, residuos y convergencia."""

from .. import matematica as m
from ..matematica import M
from ..modelo import COMPLETO, RESPUESTAS, aviso, etiqueta, formula, juntas, p, recortar_filas, resultado, sistema, tabla

_K = ("paren", ("var", "k", None), "(", ")")


def _aproximacion(variable, k):
    return ("sup", variable, ("paren", k, "(", ")"))


def _despeje(d):
    terminos = [m.numero(d["independiente"])]
    for t in d["terminos"]:
        origen = ("var", "k", None) if t["origen"] == "actual" else M(("var", "k", None), ("op", "−"), ("num", "1"))
        terminos += [("op", t["signo"]), m.lineal(t["factor"]), _aproximacion(m.lineal(t["variable"]), origen)]
    return M(_aproximacion(m.lineal(d["variable"]), ("var", "k", None)), ("op", "="),
             ("frac", M(*terminos), m.numero(d["diagonal"])))


def presentar(datos, doc, ctx):
    r = datos["iterativos"]
    originales = datos.get("datos_iterativos") or {}
    variables = [m.lineal(v) for v in r["variables"]]
    bloques = [p("Se resuelve ", M(("var", "A", None), ("var", "x", None), ("op", "="), ("var", "b", None)), " con:")]
    bloques += juntas((("var", "A", None), m.matriz(r["a_exacta"])), (("var", "b", None), m.vector(r["b_exacto"])))
    tolerancia = m.tolerancia(originales.get("tolerancia_original"), r["tolerancia"])
    inicial = m.tupla([m.flotante(v) for v in r["inicial"]], convertir=lambda x: x)
    bloques.append(p("Tolerancia ", M(("var", "ε", None), ("op", "="), tolerancia),
                     f" ({r['magnitud'].lower()} y residuo); máximo {r['limite']} iteraciones; ",
                     M(_aproximacion(("var", "x", None), ("num", "0")), ("op", "="), inicial), "."))
    if r.get("tolerancia_residuo") is not None and r.get("criterio") != "absoluto":
        bloques.append(p("El residuo conserva el umbral absoluto ", m.magnitud(r["tolerancia_residuo"]), "."))
    if r.get("filas_no_dominantes") and ctx.nivel != RESPUESTAS:
        filas = ", ".join(map(str, r["filas_no_dominantes"]))
        bloques.append(aviso(f"A no es diagonalmente dominante por filas (filas {filas}): la convergencia no está garantizada de antemano."))
    for metodo in r["metodos"]:
        if len(r["metodos"]) > 1:
            bloques.append(etiqueta(metodo["metodo"]))
        if ctx.nivel != RESPUESTAS:
            bloques += [p("Despejes:"), sistema(_despeje(d) for d in metodo["despejes"])]
            encabezado = ["k", *variables, r["magnitud"], M(("txt", "Residuo "), ("norma", M(("var", "b", None), ("op", "−"), ("var", "A", None), ("var", "x", None))))]
            cuerpo = [[("num", str(f["k"])), *(m.flotante(v, 8) for v in f["x"]),
                       m.magnitud(f.get("medida_visible", f.get("cambio"))), m.magnitud(f.get("norma"))] for f in metodo["filas"]]
            cuerpo, nota = recortar_filas(cuerpo, ctx)
            bloques += tabla(encabezado, cuerpo)
            if nota:
                bloques.append(nota)
        final = metodo["final"]
        x = M(_aproximacion(("var", "x", None), ("num", str(final["k"]))), ("op", "≈"),
              m.tupla([m.flotante(v, 8) for v in final["x"]], convertir=lambda v: v))
        if metodo["convergio"]:
            bloques.append(resultado(p(metodo["mensaje"]), formula(x)))
        else:
            bloques.append(resultado(aviso(f"{metodo['metodo']} no converge: {metodo['mensaje']}", "error"),
                                     p("Última aproximación registrada (no es una solución):"), formula(x)))
            ctx.avisar(f"{metodo['metodo']} no converge")
        if ctx.nivel == COMPLETO and metodo.get("verificacion"):
            bloques.append(p("Residuos de la última aproximación:"))
            ax = ("sub", ("paren", M(("var", "A", None), ("var", "x", None)), "(", ")"), ("var", "i", None))
            bi, ri = ("sub", ("var", "b", None), ("var", "i", None)), ("sub", ("var", "r", None), ("var", "i", None))
            bloques += tabla(["Ecuación", ax, bi, M(ri, ("op", "="), bi, ("op", "−"), ax)],
                             [[m.lineal(v["variable"]), m.flotante(v["ax"], 8), m.numero(v["b"]), m.magnitud(v["r"])]
                              for v in metodo["verificacion"]])
    return bloques
