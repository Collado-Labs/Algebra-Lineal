"""Jacobi, Gauss-Seidel y su comparación: despejes, tabla de iteraciones, residuos y convergencia."""

from .. import matematica as m
from ..matematica import M
from ..modelo import COMPLETO, RESPUESTAS, aviso, etiqueta, formula, juntas, nota, p, recortar_filas, resultado, sistema, tabla

_K = ("paren", ("var", "k", None), "(", ")")


def _aproximacion(variable, k):
    return ("sup", variable, ("paren", k, "(", ")"))


_ACTUAL = ("var", "k", None)
_ANTERIOR = M(("var", "k", None), ("op", "−"), ("num", "1"))
# servicios_iterativos marca cada término: «nuevo» es la componente ya calculada en esta iteración (k),
# «anterior» la de la iteración previa (k − 1). Jacobi solo usa «anterior»; Gauss-Seidel usa «nuevo» para j < i.
_ORIGENES = {"nuevo": _ACTUAL, "anterior": _ANTERIOR}
REGLAS = {
    "jacobi": "Actualización simultánea: cada componente nueva usa solo las de la iteración anterior, ",
    "gauss_seidel": "Actualización secuencial: cada componente usa las ya calculadas en esta iteración ",
}


def _coeficiente(factor):
    """El factor que guarda el servicio: «» (1), «2» o «(2/3)»; los paréntesis solo agrupaban el número."""
    factor = (factor or "").strip()
    if factor.startswith("(") and factor.endswith(")"):
        factor = factor[1:-1]
    return m.numero(factor) if factor else None


def _despeje(d):
    terminos = [m.numero(d["independiente"])]
    for t in d["terminos"]:
        # Un origen desconocido no se adivina: se deja ver como texto en lugar de suponer k − 1.
        origen = _ORIGENES.get(t["origen"]) or ("txt", f"?{t['origen']}")
        terminos += [("op", t["signo"]), _coeficiente(t["factor"]), _aproximacion(m.lineal(t["variable"]), origen)]
    numerador = M(*terminos)
    derecha = numerador if str(d["diagonal"]).strip() == "1" else ("frac", numerador, m.numero(d["diagonal"]))
    return M(_aproximacion(m.lineal(d["variable"]), _ACTUAL), ("op", "="), derecha)


def _regla(clave):
    """Qué componentes usa cada despeje: lo que distingue a Jacobi de Gauss-Seidel."""
    x_anterior = _aproximacion(("sub", ("var", "x", None), ("var", "j", None)), _ANTERIOR)
    x_nuevo = _aproximacion(("sub", ("var", "x", None), ("var", "j", None)), _ACTUAL)
    if clave == "jacobi":
        return p(REGLAS["jacobi"], x_anterior, ".")
    if clave == "gauss_seidel":
        return p(REGLAS["gauss_seidel"], "(", x_nuevo, M(("op", ","), ("var", "j", None), ("op", "<"), ("var", "i", None)),
                 ") y las anteriores para las demás (", x_anterior, M(("op", ","), ("var", "j", None), ("op", ">"),
                                                                    ("var", "i", None)), ").")
    return None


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
            regla = _regla(metodo.get("clave"))
            bloques += [p("Despejes:"), sistema(_despeje(d) for d in metodo["despejes"]), *([regla] if regla else [])]
            encabezado = ["k", *variables, r["magnitud"], M(("txt", "Residuo "), ("norma", M(("var", "b", None), ("op", "−"), ("var", "A", None), ("var", "x", None))))]
            cuerpo = [[("num", str(f["k"])), *(m.flotante(v, 8) for v in f["x"]),
                       m.magnitud(f.get("medida_visible", f.get("cambio"))), m.magnitud(f.get("norma"))] for f in metodo["filas"]]
            cuerpo, recorte = recortar_filas(cuerpo, ctx)
            bloques += tabla(encabezado, cuerpo)
            if recorte:
                bloques.append(recorte)
        final = metodo["final"]
        x = M(_aproximacion(("var", "x", None), ("num", str(final["k"]))), ("op", "≈"),
              m.tupla([m.flotante(v, 8) for v in final["x"]], convertir=lambda v: v))
        if metodo["convergio"]:
            bloques.append(resultado(p(m.prosa(metodo["mensaje"])), formula(x), estado="aproximado",
                                     rotulo="Aproximación numérica"))
        else:
            bloques.append(resultado(p(m.prosa(metodo["mensaje"])), formula(x),
                                     nota("error", "Es la última aproximación registrada, no una solución del sistema."),
                                     estado="sin_convergencia", rotulo=f"{metodo['metodo']} no converge"))
            ctx.avisar(f"{metodo['metodo']} no converge")
        if ctx.nivel == COMPLETO and metodo.get("verificacion"):
            bloques.append(p("Residuos de la última aproximación:"))
            ax = ("sub", ("paren", M(("var", "A", None), ("var", "x", None)), "(", ")"), ("var", "i", None))
            bi, ri = ("sub", ("var", "b", None), ("var", "i", None)), ("sub", ("var", "r", None), ("var", "i", None))
            bloques += tabla(["Ecuación", ax, bi, M(ri, ("op", "="), bi, ("op", "−"), ax)],
                             [[m.lineal(v["variable"]), m.flotante(v["ax"], 8), m.numero(v["b"]), m.magnitud(v["r"])]
                              for v in metodo["verificacion"]])
    return bloques
