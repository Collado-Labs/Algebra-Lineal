"""Matriz inversa, Determinantes (sus cinco métodos) y Operaciones con matrices."""

from .. import matematica as m
from ..matematica import M
from ..modelo import (ANCHO_UTIL, COMPLETO, RESPUESTAS, anidado, aviso, cm, etiqueta, formula, nota, p, partir_matriz, pasos,
                      resultado)

_A = ("var", "A", None)
_A_INVERSA = ("sup", _A, ("num", "−1"))
_DET_A = ("fn", "det", _A)


def inversa(datos, doc, ctx):
    r = datos["resultado"]
    barra = r["columnas_izquierda"]
    bloques = [p(f"Se aplica {r['titulo_metodo']} a la matriz aumentada ", M(("op", "["), _A, ("op", "|"), ("var", "I", None),
                                                                           ("op", "]")), ":")]
    if r.get("aumentada"):
        bloques += partir_matriz(m.matriz(r["aumentada"], barra))
    bloques += pasos(r.get("pasos") or [], barra, ctx)
    if ctx.nivel != RESPUESTAS and r.get("final"):
        bloques.append(p("Matriz final:"))
        bloques += partir_matriz(m.matriz(r["final"], barra))
        if r.get("lectura"):
            bloques.append(p(m.prosa(r["lectura"])))
    if r.get("explicacion") and ctx.nivel != RESPUESTAS:
        bloques.append(p(m.prosa(r["explicacion"])))
    if r["invertible"]:
        final = [p(M(_DET_A, ("op", "="), m.numero(r["determinante"]), ("op", "≠"), ("num", "0")), ": A es invertible."),
                 *partir_matriz(m.matriz(r["inversa"]), _A_INVERSA)]
    else:
        final = [p(M(_DET_A, ("op", "="), m.numero(r["determinante"])), ": A no es invertible.")]
    adicional = r.get("adicional") or {}
    if adicional.get("funcion") not in (None, "ninguna") and adicional.get("resultado") and r.get("expresion_final"):
        final += partir_matriz(m.matriz(adicional["resultado"]), m.lineal(r["expresion_final"]))
    bloques.append(resultado(*final))
    verificacion = r.get("verificacion") or {}
    if ctx.nivel == COMPLETO and verificacion.get("productos"):
        bloques += [etiqueta("Comprobación"), p("Ambos productos son la identidad:" if verificacion.get("verificada")
                                                 else "Algún producto no es la identidad:")]
        for producto in verificacion["productos"]:
            bloques += partir_matriz(m.matriz(producto["matriz"]), m.lineal(producto["expresion"]))
            if producto.get("distintas"):
                bloques.append(aviso(f"{producto['expresion']} difiere de la identidad en {len(producto['distintas'])} entradas.", "error"))
    return bloques


# ---- Determinantes ----

def determinantes(datos, doc, ctx):
    r = datos["resultado"]
    nombre = r.get("nombre_determinante", "det(A)")
    bloques = partir_matriz(m.matriz(r["matriz"]), _A)
    metodo = r["metodo"]
    if ctx.nivel != RESPUESTAS:
        bloques += {"reduccion": _reduccion, "directo_2x2": _directo, "sarrus": _sarrus, "cofactores": _cofactores_raiz,
                    "lu": _lu}.get(metodo, lambda r, ctx: [])(r, ctx)
    if not r.get("aplicable", True):
        bloques.append(resultado(nota("error", m.prosa(r.get("motivo") or "El método elegido no se puede aplicar a esta matriz.")),
                                 estado="sin_convergencia", rotulo="Método no aplicable"))
        ctx.avisar("el método de determinante elegido no se pudo aplicar")
        return bloques
    final = [formula(m.lineal(f"{nombre} = {r['determinante']}"))]
    if "invertible" in r:
        final.append(p("A es invertible." if r["invertible"] else "A no es invertible: su determinante es 0."))
    bloques.append(resultado(*final))
    return bloques


def _reduccion(r, ctx):
    bloques = pasos(r.get("pasos") or [], None, ctx)
    bloques += [p(m.prosa(c)) for c in r.get("cambios_signo") or ()]
    bloques.append(p("Matriz triangular:"))
    bloques += partir_matriz(m.matriz(r["u"]), ("var", "U", None))
    return bloques + [formula(m.lineal(r["diagonal"])), formula(m.lineal(r["ajuste"]))]


def _directo(r, ctx):
    simbolica = r["simbolica"]
    if isinstance(simbolica, list):
        # La regla guardada es la matriz de símbolos [[a, b], [c, d]]: det = ad − bc.
        simbolos = ("mat", [[("var", s, None) for s in fila] for fila in simbolica], None)
        a, b, c, d = (("var", s, None) for fila in simbolica for s in fila)
        return [formula(("fnombre", "det"), simbolos, ("op", "="), a, d, ("op", "−"), b, c), formula(m.lineal(r["desarrollo"]))]
    return [formula(m.lineal(simbolica)), formula(m.lineal(r["desarrollo"]))]


def _sarrus(r, ctx):
    extendida = [[m.numero(c["valor"]) for c in fila] for fila in r["extendida"]["filas"]]
    bloques = [p("Se repiten las dos primeras columnas a la derecha:"), formula(("mat", extendida, 3))]
    if ctx.nivel == COMPLETO:
        bloques += [etiqueta("Diagonales que suman"), *(formula(m.lineal(d["texto"])) for d in r["positivas"]),
                    etiqueta("Diagonales que restan"), *(formula(m.lineal(d["texto"])) for d in r["negativas"])]
    return bloques + [formula(m.lineal(r["suma_positivas"])), formula(m.lineal(r["suma_negativas"])),
                      formula(m.lineal(r["resta"]))]


def _cofactores_raiz(r, ctx):
    return _cofactores(r, ctx, profundidad=0)


def _cofactores(r, ctx, profundidad):
    if not r.get("terminos"):
        return [p(f"Valor: {r.get('valor', '')}.")]
    bloques = [p(m.prosa(r["eleccion"])), formula(m.lineal(r["formula"]))]
    for t in r["terminos"]:
        if t.get("elemento") is not None and ctx.nivel == COMPLETO:
            bloques.append(etiqueta(M(m.lineal(t["entrada"]), ("op", "="), m.numero(t["elemento"]))))
        if t.get("cofactor") is None:
            bloques.append(p(m.lineal(f"{t['entrada']} = 0"), ": su término no aporta."))
            continue
        bloques += partir_matriz(m.matriz(t["menor"]), m.lineal(f"M{t['posicion']}"))
        submenor = t.get("calculo_menor") or {}
        if ctx.nivel == COMPLETO and submenor.get("tipo") == "2x2":
            bloques.append(formula(m.lineal(f"M{t['posicion']} = {submenor['desarrollo']}")))
        elif ctx.nivel == COMPLETO and submenor.get("tipo") == "cofactores" and profundidad < 2:
            # Como en el desplegable anidado de la app: dentro, mᵢⱼ y Mᵢⱼ son las entradas y los menores de este menor.
            bloques.append(anidado(etiqueta(f"Cómo se obtiene M{t['posicion']}"),
                                   p("Aquí las posiciones ", M(("sub", ("var", "m", None), ("txt", "ij"))), " y los menores ",
                                     M(("sub", ("var", "M", None), ("txt", "ij"))), " se cuentan dentro de ",
                                     m.lineal(f"M{t['posicion']}"), "."),
                                   *_cofactores(submenor, ctx, profundidad + 1)))
        bloques += [formula(m.lineal(t["menor_valor"])), formula(m.lineal(t["cofactor"])), formula(m.lineal(t["contribucion"]))]
    return bloques + [formula(m.lineal(r["suma"]))]


def _lu(r, ctx):
    bloques = []
    if ctx.nivel == COMPLETO:
        for etapa in r.get("etapas") or ():
            bloques += [etiqueta(etapa["titulo"]), p(m.prosa(etapa["pivote"]))]
            bloques += [formula(m.lineal(d)) for d in etapa["divisiones"]]
            if etapa["operaciones"]:
                bloques.append({"tipo": "operaciones", "lista": [m.operacion_fila(o) for o in etapa["operaciones"]]})
    elif ctx.nivel != RESPUESTAS:
        bloques += pasos(r.get("pasos") or [], None, ctx)
    if r.get("motivo"):
        return bloques + [aviso(r["motivo"], "error")]
    bloques += [p("Factorización A = LU:"), *partir_matriz(m.matriz(r["l"]), ("var", "L", None)),
                *partir_matriz(m.matriz(r["u"]), ("var", "U", None)), formula(m.lineal(r["diagonal"]))]
    verificacion = r.get("verificacion")
    if verificacion and ctx.nivel == COMPLETO:
        bloques += [p(m.prosa(verificacion["texto"])), *partir_matriz(m.matriz(verificacion["l_reducida"]))]
    return bloques


# ---- Operaciones con matrices ----

def _operandos(entrada):
    """Los operandos tal como se escribieron (la entrada guardada), sin evaluar nada."""
    cantidad = int((entrada.get("cantidad") or ["0"])[0] or 0)
    bloques = []
    for i in range(cantidad):
        nombre, tipo = (entrada.get(f"nombre_{i}") or [""])[0], (entrada.get(f"tipo_{i}") or [""])[0]
        simbolo = m.lineal(nombre)
        if tipo == "escalar":
            bloques.append(formula(simbolo, ("op", "="), m.numero((entrada.get(f"celda_{i}_0_0") or ["0"])[0] or "0")))
        elif tipo in ("matriz", "vector", "vector_lineal"):
            filas = int((entrada.get(f"filas_{i}") or ["1"])[0] or 1)
            columnas = int((entrada.get(f"columnas_{i}") or ["1"])[0] or 1) if tipo == "matriz" else 1
            celdas = [[(entrada.get(f"celda_{i}_{f}_{c}") or ["0"])[0] or "0" for c in range(columnas)] for f in range(filas)]
            bloques += partir_matriz(m.matriz(celdas), simbolo)
        elif tipo in ("matriz_desconocida", "vector_simbolico"):
            filas = (entrada.get(f"filas_{i}") or ["?"])[0]
            columnas = (entrada.get(f"columnas_{i}") or ["1"])[0]
            bloques.append(p(M(simbolo), f": incógnita de {filas}×{columnas}."))
    return bloques


def _valor(res):
    if res.get("matriz") is not None:
        return m.matriz(res["matriz"])
    return m.numero(res.get("escalar") if res.get("escalar") is not None else res.get("texto", ""))


def _paso_expresion(paso, ctx, con_valor=True):
    """Un paso de la expresión. En el paso final (``con_valor=False``) el desarrollo no repite el resultado:
    lo da el recuadro que sigue."""
    bloques = []
    igualdad = m.lineal(paso.get("igualdad") or f"{paso['texto']} =")
    matricial = paso.get("matricial") or {}
    if ctx.nivel == COMPLETO and matricial.get("desarrollo"):
        desarrollo = ("mat", [[m.lineal(c) for c in fila] for fila in matricial["desarrollo"]], None)
        junto = M(igualdad, desarrollo, *((("op", "="), _valor(paso)) if con_valor else ()))
        if cm(junto) <= ANCHO_UTIL:
            bloques.append(formula(junto))
        else:
            # Desarrollo entrada a entrada y resultado por separado; el desarrollo, partido si no cabe.
            texto = m.lineal(paso["texto"])
            bloques += [p("Entrada a entrada:"), *partir_matriz(desarrollo, texto),
                        *(partir_matriz(_valor(paso), texto) if con_valor else ())]
    elif paso.get("matriz") is not None:
        bloques += partir_matriz(m.matriz(paso["matriz"]), m.lineal(paso["texto"]))
    if ctx.nivel == COMPLETO:
        bloques += [formula(m.lineal(linea)) for linea in paso.get("lineas") or () if isinstance(linea, str)]
    return bloques


def operaciones(datos, doc, ctx):
    bloques = [p("Datos:"), *_operandos(doc.get("entrada") or {})]
    filas = datos.get("resultados") or []
    errores = [f for f in filas if f.get("error")]
    if errores:
        bloques.append(aviso(f"{len(filas) - len(errores)} de {len(filas)} expresiones tienen resultado; "
                             f"{'la otra se registró' if len(errores) == 1 else 'las otras se registraron'} con su error."))
        ctx.avisar(f"{len(errores)} de {len(filas)} expresiones terminaron con error")
    for fila in filas:
        bloques.append(etiqueta(f"Expresión {fila['indice'] + 1}"))
        if fila.get("error"):
            bloques += [p(M(m.lineal(fila["expresion"]))), aviso(fila["error"], "error")]
            continue
        res = fila["resultado"]
        if ctx.nivel != RESPUESTAS:
            intermedios = [paso for paso in res.get("pasos") or () if not paso.get("final")]
            for paso in intermedios if ctx.nivel == COMPLETO else ():
                bloques += _paso_expresion(paso, ctx)
            finales = [paso for paso in res.get("pasos") or () if paso.get("final")]
            if ctx.nivel == COMPLETO:
                for paso in finales:
                    if (paso.get("matricial") or {}).get("desarrollo") or paso.get("lineas"):
                        bloques += _paso_expresion(paso, ctx, con_valor=False)
        if res.get("parcial"):
            bloques.append(aviso("El resultado es parcial: PyGebra resolvió solo una parte de la expresión."))
        valor = _valor(res)
        if valor[0] == "mat":
            final = partir_matriz(valor, m.lineal(fila["expresion"]))
        else:
            final = [formula(m.lineal(fila["expresion"]), ("op", "="), valor)]
        bloques.append(resultado(*final))
    return bloques
