"""Operaciones con conjuntos y Cardinalidad e inclusión-exclusión: pasos, Venn y recta real guardados."""

from .. import graficas
from .. import matematica as m
from ..matematica import M
from ..modelo import COMPLETO, RESPUESTAS, aviso, etiqueta, formula, grafica, p, resultado, tabla

_MAX_EN_REGION = 4


def _definiciones(entrada, notaciones):
    """Los conjuntos tal como se escribieron; un intervalo, con la notación que la app guardó («[0, 5)»)."""
    cantidad = int((entrada.get("cantidad") or ["0"])[0] or 0)
    filas = []
    for i in range(cantidad):
        nombre, contenido = (entrada.get(f"nombre_{i}") or [""])[0], (entrada.get(f"contenido_{i}") or [""])[0]
        if nombre:
            filas.append(formula(m.lineal(nombre), ("op", "="), m.lineal(notaciones.get(nombre, contenido))))
    return filas


def _venn_bloques(venn, ctx, contenido, titulo_columna):
    if not venn or not ctx.graficas or ctx.nivel == RESPUESTAS:
        return []
    svg = graficas.venn(venn["nombres"], venn.get("universo"), venn["regiones"], contenido)
    resalta = venn.get("resalta", True)
    bloques = [grafica(ctx.recurso(svg), "Regiones sombreadas: las que forman el resultado." if resalta
                       else "Distribución de los conjuntos definidos.", ancho=62)]
    if ctx.nivel == COMPLETO:
        # La tabla tiene sitio para todos los elementos; el diagrama abrevia los suyos y remite aquí.
        filas = [[m.lineal(r["etiqueta"]), r.get("descripcion") or "", titulo_columna(r), "Sí" if r.get("seleccionada") else "No"]
                 for r in venn["regiones"] if r.get("exterior_conocido", True)]
        bloques += tabla(["Región", "Descripción", "Contenido", "En el resultado"], filas)
    return bloques


def _todos(region):
    etiquetas = region.get("etiquetas") or []
    return ", ".join(etiquetas) if etiquetas else ("∅" if region.get("exterior_conocido", True) else "")


def _elementos(region):
    etiquetas = region.get("etiquetas") or []
    if not etiquetas:
        return "∅" if region.get("exterior_conocido", True) else ""
    texto = ", ".join(etiquetas[:_MAX_EN_REGION])
    return texto + (f" (+{len(etiquetas) - _MAX_EN_REGION})" if len(etiquetas) > _MAX_EN_REGION else "")


def _grupos(paso):
    """Las marcas de cada elemento (queda, común, se descarta…) agrupadas por su explicación."""
    lineas = []
    for grupo in paso.get("grupos") or ():
        por_aviso = {}
        for elemento in grupo.get("elementos") or ():
            por_aviso.setdefault(elemento.get("aviso") or "", []).append(elemento["texto"])
        partes = [f"{aviso}: {', '.join(textos)}" if aviso else ", ".join(textos) for aviso, textos in por_aviso.items()]
        resto = f" (y {grupo['resto']} más)" if grupo.get("resto") else ""
        lineas.append(p(f"{grupo['etiqueta']} — " + "; ".join(partes) + resto + "."))
    return lineas


def relaciones(datos, doc, ctx):
    r = datos["resultado"]
    recta = (r.get("datos") or {}).get("recta") or {}
    notaciones = {f["etiqueta"]: f["notacion"] for f in recta.get("filas") or () if f.get("notacion")}
    bloques = [p("Conjuntos definidos:"), *_definiciones(doc.get("entrada") or {}, notaciones),
               p("Expresión: ", m.lineal(r["expresion"]), ".")]
    if ctx.nivel != RESPUESTAS:
        for paso in r.get("pasos_vista") or ():
            bloques.append(etiqueta(f"Paso {paso['numero']}: {paso['titulo']}"))
            if paso.get("formula"):
                bloques.append(formula(m.lineal(paso["formula"])))
            if paso.get("frase"):
                bloques.append(p(m.prosa(paso["frase"], incognitas=False)))
            if ctx.nivel == COMPLETO:
                bloques += _grupos(paso)
            if paso.get("conclusion"):
                bloques.append(p(m.prosa(paso["conclusion"], incognitas=False)))
    if r.get("venn_aviso"):
        bloques.append(aviso(r["venn_aviso"]))
    bloques += _venn_bloques(r.get("venn"), ctx, _elementos, _todos)
    recta = (r.get("datos") or {}).get("recta")
    if recta and ctx.graficas and ctx.nivel != RESPUESTAS:
        filas = [(f["etiqueta"], f["tramos"], False) for f in recta.get("filas") or ()]
        if recta.get("tramos") or recta.get("notacion"):
            filas.append(("Resultado", recta.get("tramos") or (), True))
        bloques.append(grafica(ctx.recurso(graficas.recta(filas)), "Intervalos sobre la recta real: punto lleno, extremo incluido; "
                                                                    "punto vacío, extremo excluido.", ancho=80))
    if r.get("tipo") == "booleano":
        final = [p(M(m.lineal(r["expresion"])), f" es {r['respuesta'].lower()}.")]
    else:
        final = [formula(m.lineal(r["expresion"]), ("op", "="), m.lineal(r["respuesta"]))]
    if r.get("cantidad") is not None:
        final.append(p(f"Tiene {r['cantidad']} elemento{'s' if r['cantidad'] != 1 else ''}."))
    if r.get("motivo") and r.get("tipo") == "booleano":
        final.append(p(m.prosa(r["motivo"], incognitas=False)))
    bloques.append(resultado(*final))
    return bloques


def _cantidad(region):
    return "" if region.get("cantidad") in (None, "") else str(region["cantidad"])


def _suma(valores):
    """«a + b − c» desde pares (signo, valor)."""
    partes = []
    for i, (signo, valor) in enumerate(valores):
        if i or signo < 0:
            partes.append(("op", "−" if signo < 0 else "+"))
        partes.append(m.numero(str(valor)))
    return partes


def _paso_cardinalidad(paso, expresion):
    """Los tres pasos que guarda Cardinalidad: región exclusiva, suma de regiones e inclusión-exclusión."""
    regla, total = paso.get("regla"), m.numero(paso["resultado"])
    if regla == "region_exclusiva":
        restas = [(-1, s.get("cantidad") if isinstance(s, dict) else s) for s in paso.get("sustraendos") or ()]
        return [formula(("abs", m.lineal(paso["etiqueta"])), ("op", "="), *_suma([(1, paso["inicial"]), *restas]),
                        *(([("op", "="), total]) if restas else []))]
    if regla == "suma_regiones":
        sumandos = [(1, s["cantidad"]) for s in paso.get("sumandos") or () if s.get("cantidad") is not None]
        return [p("Se suman las regiones de la expresión:"),
                formula(("abs", m.lineal(expresion)), ("op", "="), *_suma(sumandos), ("op", "="), total)]
    if regla == "inclusion_exclusion":
        terminos = [(t.get("signo", 1), t["valor"]) for t in paso.get("terminos") or ()]
        return [p("Inclusión-exclusión con los totales:"), formula(*_suma(terminos), ("op", "="), total)]
    return [p("Resultado del paso: ", total, ".")]


def cardinalidades(datos, doc, ctx):
    r = datos["resultado"]
    venn = (r.get("datos") or {}).get("venn") or {}
    nombres = venn.get("nombres") or []
    bloques = [p(f"Conjuntos {', '.join(nombres)}; expresión: ", m.lineal(r["expresion"]), ".")]
    filas = r.get("filas") or ()
    if filas and ctx.nivel != RESPUESTAS:
        bloques.append(p("Cantidades por región" if r.get("modo") == "regiones" else "Datos y cantidades por región", ":"))
        bloques += tabla(["Región", "Descripción", "Cantidad", "En la expresión"],
                         [[m.lineal(f["etiqueta"]), f.get("descripcion") or "",
                           "desconocida" if f.get("cantidad") is None else str(f["cantidad"]),
                           "Sí" if f.get("seleccionada") else "No"] for f in filas])
    if ctx.nivel != RESPUESTAS:
        bloques += [b for paso in r.get("pasos_vista") or () for b in _paso_cardinalidad(paso, r["expresion"])]
    bloques += _venn_bloques(venn, ctx, _cantidad, _cantidad)
    panorama = r.get("panorama") or {}
    ie = panorama.get("inclusion_exclusion")
    if ie and ctx.nivel == COMPLETO:
        bloques += [etiqueta("Inclusión-exclusión"), formula(m.con_barras(ie["formula"])), formula(m.lineal(ie["valores"]))]
    final = [formula(("abs", m.lineal(r["expresion"])), ("op", "="), m.numero(r["resultado"]))]
    bloques.append(resultado(*final))
    return bloques
