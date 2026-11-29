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


# Esquema 2 (#170, docs/sistemas-iterativos.md#contrato-para-el-cuaderno-y-el-pdf): la clasificación algebraica
# exacta, con sus rangos, decide si hubo iteraciones; cumplir las tolerancias no es «converger» ni verificar.
CLASIFICACIONES = {
    "incompatible": "El sistema carece de solución.",
    "compatible_indeterminado": "Sistema compatible indeterminado. Hay infinitas soluciones. "
                                "El vector obtenido puede depender del punto inicial.",
    "compatible_determinado": "Sistema compatible determinado. Hay una solución única.",
}
# Lo que muestra la app (numeros.residuo_iterativo) para un residuo no nulo que en float sería 0.
_RESIDUO_DIMINUTO = M(("num", "0"), ("op", "<"), ("txt", "magnitud"), ("op", "<"), ("sci", ("num", "5"), "-324"))
HISTORICO = ("Se guardó antes de verificar la compatibilidad algebraica: la conclusión describe la parada de "
             "aquel cálculo, sin comprobar el sistema.")


def _residuo(valor):
    """Un residuo de lectura; ``None`` es uno no nulo que redondearía a cero en float (contrato del #170)."""
    return _RESIDUO_DIMINUTO if valor is None else m.magnitud(valor)


def _rangos(r):
    rango = ("fn", "rango", ("var", "A", None))
    aumentada = ("fn", "rango", M(("var", "A", None), ("op", "|"), ("var", "b", None)))
    return M(rango, ("op", "="), ("num", str(r["rango_a"])), ("txt", " y "), aumentada, ("op", "="),
             ("num", str(r["rango_aumentada"])))


def _resultado_metodo(r, metodo, ctx, historico):
    final = metodo["final"]
    # x⁽ᵏ⁾ es la iteración k: «=» si sus componentes se escriben completas, «≈» si alguna se redondea.
    relacion = ("op", "≈") if ("op", "≈") in (m.relacion(v, 8) for v in final["x"]) else ("op", "=")
    x = M(_aproximacion(("var", "x", None), ("num", str(final["k"]))), relacion,
          m.tupla([m.flotante(v, 8) for v in final["x"]], convertir=lambda v: v))
    mensaje = p(m.prosa(metodo["mensaje"]))
    cita = nota("historico", HISTORICO) if historico else None
    infinitas = (nota("info", "Hay infinitas soluciones: este vector depende de ",
                      M(_aproximacion(("var", "x", None), ("num", "0"))), ".")
                 if r.get("clasificacion") == "compatible_indeterminado" else None)
    # Antes que las tolerancias: un residuo exacto cero es solución aunque el criterio relativo quede indefinido.
    if metodo.get("solucion_verificada"):
        return resultado(mensaje, formula(x), p("El residuo exacto es cero. El vector calculado satisface el sistema."),
                         infinitas, estado="exacto", rotulo="Solución verificada")
    if not metodo["convergio"]:
        # El título guardado nombra la parada: «no cumple las tolerancias en 100 iteraciones», «supera el rango…».
        titulo = metodo.get("titulo") or f"{metodo['metodo']} no converge"
        ctx.avisar(titulo)
        return resultado(mensaje, formula(x), nota("error", "Es la última aproximación registrada, no una solución del sistema."),
                         cita, estado="sin_convergencia", rotulo=titulo)
    if historico:
        ctx.avisar(f"{metodo['metodo']}: cálculo histórico")
        return resultado(mensaje, formula(x), cita, estado="historico", rotulo="Aproximación del cálculo histórico")
    return resultado(mensaje, formula(x),
                     p("El residuo mide el cumplimiento de las ecuaciones. Una cota del error requiere información adicional."),
                     infinitas, estado="aproximado", rotulo="Aproximación numérica")


def presentar(datos, doc, ctx):
    r = datos["iterativos"]
    originales = datos.get("datos_iterativos") or {}
    historico = bool(r.get("clasificacion_historica"))
    variables = [m.lineal(v) for v in r["variables"]]
    bloques = [p("Se resuelve ", M(("var", "A", None), ("var", "x", None), ("op", "="), ("var", "b", None)), " con:")]
    bloques += juntas((("var", "A", None), m.matriz(r["a_exacta"])), (("var", "b", None), m.vector(r["b_exacto"])))
    if r.get("ecuaciones_normalizadas") and ctx.nivel == COMPLETO:
        bloques += [p("En forma estándar:"), sistema(m.lineal(e) for e in r["ecuaciones_normalizadas"])]
    tolerancia = m.tolerancia(originales.get("tolerancia_original"), r["tolerancia"])
    partes = ["Tolerancia ", M(("var", "ε", None), ("op", "="), tolerancia),
              f" ({r['magnitud'].lower()} y residuo); máximo {r['limite']} iteraciones"]
    if r.get("inicial") is not None:
        partes += ["; ", M(_aproximacion(("var", "x", None), ("num", "0")), ("op", "="),
                           m.tupla([m.flotante(v) for v in r["inicial"]], convertir=lambda x: x))]
    bloques.append(p(*partes, "."))
    if r.get("tolerancia_residuo") is not None and r.get("criterio") != "absoluto":
        bloques.append(p("El residuo conserva el umbral absoluto ", m.magnitud(r["tolerancia_residuo"]), "."))
    clasificacion = r.get("clasificacion")
    if clasificacion == "incompatible":
        # El motor verificó los rangos con los coeficientes exactos y no iteró: no hay despejes ni tabla.
        ctx.avisar("el sistema es incompatible")
        bloques.append(resultado(p(CLASIFICACIONES["incompatible"], " Con los coeficientes exactos, ", _rangos(r), "."),
                                 p("El cálculo se detuvo antes de iterar."), estado="exacto", rotulo="Sistema incompatible"))
        return bloques
    if clasificacion in CLASIFICACIONES:
        bloques.append(p(CLASIFICACIONES[clasificacion], " ", _rangos(r), "."))
    if r.get("filas_no_dominantes") and ctx.nivel != RESPUESTAS:
        filas = ", ".join(map(str, r["filas_no_dominantes"]))
        bloques.append(aviso(f"A no es diagonalmente dominante por filas (filas {filas}): la convergencia no está garantizada de antemano."))
    for metodo in r["metodos"]:
        if len(r["metodos"]) > 1:
            bloques.append(etiqueta(metodo["metodo"]))
        if not metodo.get("final"):
            bloques.append(resultado(p(m.prosa(metodo.get("mensaje") or "Sin iteraciones registradas.")),
                                     estado="sin_convergencia", rotulo=metodo.get("titulo") or metodo["metodo"]))
            continue
        if ctx.nivel != RESPUESTAS:
            regla = _regla(metodo.get("clave"))
            if metodo.get("despejes"):
                bloques += [p("Despejes:"), sistema(_despeje(d) for d in metodo["despejes"]), *([regla] if regla else [])]
            encabezado = ["k", *variables, r["magnitud"], M(("txt", "Residuo "), ("norma", M(("var", "b", None), ("op", "−"), ("var", "A", None), ("var", "x", None))))]
            cuerpo = [[("num", str(f["k"])), *(m.tabular(v) for v in f["x"]),
                       m.magnitud(f.get("medida_visible", f.get("cambio"))), _residuo(f.get("norma"))] for f in metodo["filas"]]
            cuerpo, recorte = recortar_filas(cuerpo, ctx)
            bloques += tabla(encabezado, cuerpo)
            if recorte:
                bloques.append(recorte)
        bloques.append(_resultado_metodo(r, metodo, ctx, historico))
        if ctx.nivel == COMPLETO and metodo.get("verificacion"):
            bloques.append(p("Residuos de la última aproximación:"))
            ax = ("sub", ("paren", M(("var", "A", None), ("var", "x", None)), "(", ")"), ("var", "i", None))
            bi, ri = ("sub", ("var", "b", None), ("var", "i", None)), ("sub", ("var", "r", None), ("var", "i", None))
            bloques += tabla(["Ecuación", ax, bi, M(ri, ("op", "="), bi, ("op", "−"), ax)],
                             [[m.lineal(v["variable"]), m.flotante(v["ax"], 8), m.numero(v["b"]),
                               ("num", "0") if v.get("r_exacto") == "0" else _residuo(v.get("r"))]
                              for v in metodo["verificacion"]])
    return bloques
