"""Matriz inversa, Determinantes (sus cinco métodos) y Operaciones con matrices."""

import re

from .. import matematica as m
from ..matematica import M
from ..modelo import (ANCHO_UTIL, COMPLETO, RESPUESTAS, anidado, aviso, cm, etiqueta, formula, juntas, nota, p, partir_matriz,
                      pasos, resultado, sistema)

_A = ("var", "A", None)
_A_INVERSA = ("sup", _A, ("num", "−1"))
_DET_A = ("fn", "det", _A)


def _letras(filas):
    """La matriz de letras de la regla 2×2 («d», «−b»…), como matemática."""
    return ("mat", [[m.lineal(c) for c in fila] for fila in filas], None)


def _inversa_2x2(r, ctx):
    """La regla directa de las matrices 2×2, como en la app: letras, ad − bc, intercambio y factor."""
    bloques = [p(f"Se aplica el {r['titulo_metodo'][:1].lower()}{r['titulo_metodo'][1:]}:"),
               formula(_A, ("op", "="), _letras(r["simbolica"]), ("op", "="), m.matriz(r["matriz"]))]
    if ctx.nivel == RESPUESTAS:
        return bloques
    ad_bc = M(("var", "a", None), ("var", "d", None), ("op", "−"), ("var", "b", None), ("var", "c", None))
    bloques += [p(f"Con {r['entradas']}, si ad − bc no es 0 la inversa es:"),
                formula(_A_INVERSA, ("op", "="), ("frac", ("num", "1"), ad_bc), ("op", "·"), _letras(r["simbolica_intercambiada"])),
                formula(m.lineal(r["ad_menos_bc"]))]
    if not r["invertible"]:
        return bloques  # la explicación guardada («Como ad − bc = 0, …») la añade inversa()
    bloques += [p("Se intercambian a y d y se cambia el signo de b y c:"),
                formula(_letras(r["simbolica_intercambiada"]), ("op", "="), m.matriz(r["intercambiada"])),
                formula(m.lineal(r["factor"]))]
    if ctx.nivel == COMPLETO:
        bloques.append(formula(m.numero(r["factor_operando"]), ("op", "·"), m.matriz(r["intercambiada"]), ("op", "="),
                               _letras(r["desarrollo"])))
    return bloques


def _inversa_gauss_jordan(r, ctx):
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
    return bloques


def _regla_adicional(sub, ctx, nombre):
    """La regla directa 2×2 en una inversión adicional, como la muestra la app (_inversion_adicional.html)."""
    bloques = [p("Se aplica la misma regla 2×2 a ", M(nombre), ":"), formula(nombre, ("op", "="), m.matriz(sub["matriz"])),
               formula(m.lineal(sub["ad_menos_bc"]))]
    if not sub.get("invertible"):
        return bloques + [p("Como ad − bc = 0, esta matriz no tiene inversa.")]
    bloques.append(formula(m.lineal(sub["factor"])))
    if ctx.nivel == COMPLETO:
        bloques.append(formula(m.numero(sub["factor_operando"]), ("op", "·"), m.matriz(sub["intercambiada"]), ("op", "="),
                               _letras(sub["desarrollo"])))
    return bloques + partir_matriz(m.matriz(sub["inversa"]), ("sup", nombre, ("num", "−1")))


def _inversion(sub, ctx):
    """Una inversión más de una aplicación ((A⁻¹)⁻¹, (Aᵀ)⁻¹, B⁻¹, (AB)⁻¹) con el método con que se archivó: la regla
    directa 2×2 o [M | I] con sus pasos y la matriz final (RPDF-05: nunca [M | I] para una regla directa)."""
    nombre, barra = m.lineal(sub["nombre"]), sub.get("columnas_izquierda")
    if sub.get("metodo") == "directo_2x2":
        return _regla_adicional(sub, ctx, nombre)
    bloques = [p("Se invierte ", M(nombre), " con ", M(("op", "["), nombre, ("op", "|"), ("var", "I", None), ("op", "]")), ":")]
    if sub.get("aumentada"):
        bloques += partir_matriz(m.matriz(sub["aumentada"], barra))
    bloques += pasos(sub.get("pasos") or [], barra, ctx)
    if sub.get("final"):
        bloques += [p("Matriz final:"), *partir_matriz(m.matriz(sub["final"], barra))]
    if sub.get("lectura"):
        bloques.append(p(m.prosa(sub["lectura"])))
    return bloques


def _aplicacion(r, ad, doc, ctx):
    """El procedimiento de «Aplicaciones y propiedades» con lo que guardó la app (sin invertir nada aquí)."""
    funcion = ad["funcion"]
    bloques = [etiqueta(r.get("titulo") or "Aplicación")]
    if funcion == "traspuesta" and ad.get("traspuesta_a"):
        bloques += partir_matriz(m.matriz(ad["traspuesta_a"]), m.lineal("Aᵀ"))
    if funcion == "producto":
        entrada = doc.get("entrada") or {}
        orden = int((entrada.get("orden") or ["0"])[0] or 0)
        celdas = [[(entrada.get(f"celda_B_{i}_{j}") or [""])[0] for j in range(orden)] for i in range(orden)]
        if orden and all(c for fila in celdas for c in fila):
            bloques += partir_matriz(m.matriz(celdas), ("var", "B", None))
    if funcion == "vector" and ad.get("b"):
        bloques += partir_matriz(m.matriz(ad["b"]), ("var", "b", None))
    for clave in ("pasos_inversa_de_inversa", "pasos_inversa_traspuesta", "pasos_inversa_b"):
        if ad.get(clave):
            bloques += _inversion(ad[clave], ctx)
    if funcion == "producto" and ad.get("producto_ab"):
        bloques += partir_matriz(m.matriz(ad["producto_ab"]), m.lineal("AB"))
        if ad.get("pasos_inversa_producto"):
            bloques += _inversion(ad["pasos_inversa_producto"], ctx)
    for clave, nombre in (("traspuesta_inversa", "(A⁻¹)ᵀ"), ("producto_inversas", "B⁻¹A⁻¹")):
        if ad.get(clave):
            bloques += partir_matriz(m.matriz(ad[clave]), m.lineal(nombre))
    if ctx.nivel == COMPLETO:
        bloques += [formula(m.lineal(linea)) for linea in ad.get("desarrollo_vector") or ()]
    return bloques


def inversa(datos, doc, ctx):
    r = datos["resultado"]
    bloques = (_inversa_2x2 if r.get("metodo") == "directo_2x2" else _inversa_gauss_jordan)(r, ctx)
    if r.get("explicacion") and ctx.nivel != RESPUESTAS:
        bloques.append(p(m.prosa(r["explicacion"])))
    if r["invertible"]:
        final = [p(M(_DET_A, ("op", "="), m.numero(r["determinante"]), ("op", "≠"), ("num", "0")), ": A es invertible."),
                 *partir_matriz(m.matriz(r["inversa"]), _A_INVERSA)]
    else:
        final = [p(M(_DET_A, ("op", "="), m.numero(r["determinante"])), ": A no es invertible.")]
    adicional = r.get("adicional") or {}
    if adicional.get("funcion") not in (None, "ninguna"):
        if ctx.nivel != RESPUESTAS:
            bloques += _aplicacion(r, adicional, doc, ctx)
        if adicional.get("resultado") and r.get("expresion_final"):
            final += partir_matriz(m.matriz(adicional["resultado"]), m.lineal(r["expresion_final"]))
        if adicional.get("funcion") == "vector" and adicional.get("a_por_x"):
            final.append(p("Comprobación: ", M(m.lineal("Ax"), ("op", "="), m.matriz(adicional["a_por_x"]),
                                                ("op", "=" if adicional.get("coincide_con_b") else "≠"), ("var", "b", None)), "."))
        if not adicional.get("aplicable", True) and adicional.get("motivo"):
            # Lo pedido no se pudo aplicar (B o A sin inversa): se dice, no se omite.
            final.append(nota("error", m.prosa(adicional["motivo"])))
            ctx.avisar(adicional["motivo"][:1].lower() + adicional["motivo"][1:].rstrip("."))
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
    if ctx.nivel != RESPUESTAS:
        bloques += procedimiento_determinante(r, ctx)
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


def procedimiento_determinante(r, ctx):
    """El cálculo de un determinante con su método, tal como lo guardó presentar_determinante (también el de
    cada D y Dᵢ de Cramer en Ax = b)."""
    return {"reduccion": _reduccion, "directo_2x2": _directo, "sarrus": _sarrus, "cofactores": _cofactores_raiz,
            "lu": _lu}.get(r["metodo"], lambda r, ctx: [])(r, ctx)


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
#
# Cuatro modalidades guardadas por servicios_expresiones: una expresión (sin «modo»), una igualdad
# («igualdad»: veredicto, mensaje y los dos lados con sus pasos), la determinación de una matriz
# desconocida («determinacion») y una combinación lineal («combinacion»). Cada una dice lo que la app dice.

# Esquema 1 (antes del #172, MAT-09): con dos vectores lineales constantes el motor guardaba una de estas
# explicaciones, que no distinguen el vector cero de otro vector constante.
_MENSAJES_MAT09 = frozenset({"Ambos lados representan la expresión lineal 0.",
                             "Los lados no representan la misma expresión lineal."})
# Una componente constante tal como la escribe texto_forma: entero o fracción exacta.
_CONSTANTE = re.compile(r"-?\d+(?:/\d+)?")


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
    """El valor guardado de una expresión, un paso o un lado: matriz o vector (en columna), escalar o None
    (Ax con A desconocida «queda por determinar»: no tiene valor)."""
    if res.get("matriz") is not None:
        return m.matriz(res["matriz"])
    if res.get("escalar") is not None:
        return m.numero(res["escalar"])
    return None


def _igual_a(texto, res):
    """«texto = valor», partido si no cabe; sin valor, la igualdad que guardó la app («Ax queda por determinar»)."""
    valor = _valor(res)
    if valor is None:
        igualdad = res.get("igualdad") or texto
        if igualdad == f"{texto} queda por determinar":
            return [p(M(m.lineal(texto)), " queda por determinar.")]
        return [formula(m.lineal(igualdad))]
    if valor[0] == "mat":
        return partir_matriz(valor, m.lineal(texto))
    return [formula(m.lineal(texto), ("op", "="), valor)]


def _desarrollo(matricial):
    """Las celdas del desarrollo entrada a entrada: el de suma, resta, escalar y traspuesta, o el de fila por
    columna de un producto."""
    if matricial.get("desarrollo"):
        return matricial["desarrollo"]
    return next((metodo["desarrollo"] for metodo in matricial.get("metodos") or () if metodo.get("desarrollo")), None)


def _paso_expresion(paso, ctx, con_valor=True):
    """Un paso de la expresión. En el paso final (``con_valor=False``) el desarrollo no repite el resultado:
    lo da el recuadro que sigue."""
    bloques = []
    texto = m.lineal(paso["texto"])
    matricial = paso.get("matricial") or {}
    desarrollo = _desarrollo(matricial) if ctx.nivel == COMPLETO else None
    columnas = None
    if ctx.nivel == COMPLETO and not desarrollo:
        columnas = next((metodo for metodo in matricial.get("metodos") or () if metodo.get("clave") == "columnas"), None)
    if desarrollo:
        celdas = ("mat", [[m.lineal(c) for c in fila] for fila in desarrollo], None)
        # «texto =», no la igualdad guardada: la de un vector ya trae su valor («Au = [3, 11]»).
        junto = M(texto, ("op", "="), celdas, *((("op", "="), _valor(paso)) if con_valor else ()))
        if cm(junto) <= ANCHO_UTIL:
            bloques.append(formula(junto))
        else:
            # Desarrollo entrada a entrada y resultado por separado; el desarrollo, partido si no cabe.
            bloques += [p("Entrada a entrada:"), *partir_matriz(celdas, texto),
                        *(partir_matriz(_valor(paso), texto) if con_valor else ())]
    elif columnas:
        # Producto por columnas: cada columna del resultado como combinación de las columnas de la izquierda.
        bloques.append(p(f"{columnas['titulo']}:"))
        bloques += [formula(m.lineal(grupo["simbolica"]), ("op", "="), m.matriz(grupo["resultado"]))
                    for grupo in columnas.get("grupos") or ()]
        if con_valor:
            bloques += _igual_a(paso["texto"], paso)
    elif con_valor:
        bloques += _igual_a(paso["texto"], paso)
    if ctx.nivel == COMPLETO:
        bloques += [formula(m.lineal(linea)) for linea in paso.get("lineas") or () if isinstance(linea, str)]
    return bloques


def _procedimiento(res, ctx):
    """Los pasos guardados en el orden en que se calcularon; en Completo, cada uno con su desarrollo."""
    if ctx.nivel != COMPLETO:
        return []
    bloques = []
    for paso in res.get("pasos") or ():
        bloques += _paso_expresion(paso, ctx, con_valor=not paso.get("final"))
    return bloques


def _expresion(fila, res, ctx, esquema):
    bloques = _procedimiento(res, ctx)
    if res.get("parcial"):
        # Se pidió calcular solo una parte («Calcular solo esta parte»): el valor es el de esa subexpresión.
        bloques.append(aviso(f"Se calculó solo la subexpresión {res['texto']} de {fila['expresion']}: el resultado es "
                             "el de esa parte, no el de la expresión completa."))
    bloques.append(resultado(*_igual_a(res.get("texto") or fila["expresion"], res)))
    return bloques


def _mensaje_igualdad(res, esquema, ctx):
    """El mensaje que guardó la app. En el esquema 1, si es la explicación de MAT-09, se escribe la que
    corresponde a los lados y al veredicto archivados, y se dice de dónde sale."""
    mensaje = res.get("mensaje") or ""
    if esquema >= 2 or res.get("alcance") != "simbolica" or mensaje not in _MENSAJES_MAT09:
        return [p(m.prosa(mensaje))] if mensaje else []
    archivado = (f"La versión anterior de PyGebra guardó «{mensaje}», una explicación que no distingue el vector cero de "
                 "otro vector constante (MAT-09)")
    ctx.avisar(f"la explicación histórica de {res['texto']} no distingue vectores constantes (MAT-09)")
    lados = [[fila[0] for fila in (res[lado].get("matriz") or ())] for lado in ("izquierda", "derecha")]
    if not all(lado and all(isinstance(c, str) and _CONSTANTE.fullmatch(c) for c in lado) for lado in lados):
        return [p(m.prosa(mensaje)), nota("historico", f"Explicación del cálculo histórico. {archivado}.")]
    izquierda, derecha = ("[" + ", ".join(lado) + "]" for lado in lados)
    if res.get("coincide"):
        corregido = ("Ambos lados representan el vector cero." if all(c == "0" for c in lados[0])
                     else f"Ambos lados representan el mismo vector constante {izquierda}.")
    else:
        corregido = f"Los lados representan vectores constantes distintos. El izquierdo es {izquierda} y el derecho es {derecha}."
    return [p(m.prosa(corregido)),
            nota("historico", f"Explicación escrita por el exportador con los lados y el veredicto archivados. {archivado}; "
                              "el veredicto y los valores son los del cálculo.")]


def _igualdad(fila, res, ctx, esquema):
    """Una igualdad: los dos lados evaluados, el veredicto con su explicación y, en Completo, los pasos de cada lado."""
    izquierda, derecha = res["izquierda"], res["derecha"]
    clase = "Igualdad simbólica" if res.get("alcance") == "simbolica" else "Igualdad"
    bloques = [p(f"{clase}{' (' + res['dimensiones'] + ')' if res.get('dimensiones') else ''}: se comparan los dos "
                 "lados de ", M(m.lineal(res["texto"])), ".")]
    if ctx.nivel == COMPLETO:
        for titulo, lado in (("Lado izquierdo", izquierda), ("Lado derecho", derecha)):
            pasos_lado = _procedimiento(lado, ctx)
            if pasos_lado:
                bloques += [etiqueta(M(("txt", f"{titulo}: "), m.lineal(lado["texto"]))), *pasos_lado]
    valores = (_valor(izquierda), _valor(derecha))
    if None in valores:
        lados = _igual_a(izquierda["texto"], izquierda) + _igual_a(derecha["texto"], derecha)
    else:
        lados = juntas((m.lineal(izquierda["texto"]), valores[0]), (m.lineal(derecha["texto"]), valores[1]))
    if res.get("veredicto") == "incomparable":
        ctx.avisar(f"los lados de {res['texto']} no se pueden comparar")
        estado = "sin_convergencia"
    else:
        estado = "exacto"
    bloques.append(resultado(*lados, *_mensaje_igualdad(res, esquema, ctx), estado=estado,
                             rotulo=res.get("titulo") or "Resultado"))
    return bloques


def _transpuesta(texto):
    """«[3, 1]^T» de los textos de la determinación, con la ᵀ que la notación lineal reconoce."""
    return m.lineal(str(texto).replace("^T", "ᵀ"))


def _componente(linea):
    """«componente 1: 3x1 - 2x2 coincide» con la forma lineal como matemática."""
    partes = re.fullmatch(r"(componente \d+): (.+) (coincide|no coincide)", str(linea))
    if not partes:
        return p(m.prosa(linea))
    return p(partes[1].capitalize() + ": ", M(m.lineal(partes[2])), f" {partes[3]}.")


def _determinacion(fila, res, ctx, esquema):
    """Ax = b con A desconocida: la A que hace la igualdad cierta para todos los valores de x, como en la app."""
    nombre, producto = res["nombre"], res["producto"]
    bloques = [p(f"Se determina la matriz {nombre} ({res['filas']}×{res['columnas']}) para que ", M(m.lineal(res["texto"])),
                 " se cumpla para todos los valores de ", m.prosa(res["variables_texto"]), ".")]
    if ctx.nivel == COMPLETO:
        # «A = [a1 a2]»: las columnas de A como una fila de nombres (en texto se escribían pegadas, a₁a₂).
        columnas = re.search(r"\[(.+)\]", res["por_columnas"])
        por_columnas = (M(m.lineal(nombre), ("op", "="), ("mat", [[m.lineal(c) for c in columnas[1].split()]], None))
                        if columnas else M(m.lineal(res["por_columnas"])))
        bloques += [p(f"Se escribe {nombre} por columnas: ", por_columnas, "."),
                    p("Se desarrolla ", M(m.lineal(producto)), ":"), formula(m.lineal(res["desarrollo"])),
                    # Se agrupa el lado conocido, a la izquierda o a la derecha según el orden (RPDF-09): se nombra.
                    p("Se agrupa ", M(m.lineal(res.get("etiqueta") or res["agrupacion"].split(" = ")[0])),
                      " por variables:"), formula(_transpuesta(res["agrupacion"]))]
    if ctx.nivel != RESPUESTAS:
        bloques += [p("Se comparan los coeficientes; la igualdad debe cumplirse para cualquier ",
                      m.prosa(res["variables_texto"]), ":"),
                    *(formula(_transpuesta(linea)) for linea in res.get("comparaciones") or ())]
    if ctx.nivel == COMPLETO and res.get("comprobacion"):
        bloques += [p("Comprobación simbólica: se reconstruye ", M(m.lineal(producto)), " y se comparan los coeficientes "
                      "exactos, sin sustituir valores de prueba."),
                    *(_componente(linea) for linea in res["comprobacion"])]
    final = partir_matriz(m.matriz(res["matriz"]), m.lineal(nombre))
    if res.get("verificada"):
        final.append(p("Esta matriz hace que la igualdad se cumpla para todos los valores de ",
                       m.prosa(res["variables_texto"]), ", no solo para unos valores de prueba."))
    else:
        final.append(nota("error", "La comprobación simbólica de ", M(m.lineal(producto)),
                          " no coincidió en todas las componentes."))
        ctx.avisar(f"la comprobación de {res['texto']} no coincidió")
    bloques.append(resultado(*final, rotulo=f"Matriz {nombre} determinada"))
    return bloques


def _combinacion(fila, res, ctx, esquema):
    """x₁u + x₂v = b: planteamiento, sistema equivalente, Gauss-Jordan y la lectura, como en la app."""
    barra = len(res.get("generadores") or ()) or None
    bloques = [p("Se buscan ", m.prosa(res["incognitas"]), " tales que:"), formula(m.lineal(res["planteamiento"]))]
    if ctx.nivel != RESPUESTAS:
        bloques += [p(f"Igualando componente a componente se obtiene una ecuación por cada una de las {res['dimension']} "
                      "componentes:"),
                    sistema(m.lineal(e) for e in res.get("ecuaciones") or ()),
                    p("Matriz aumentada (los generadores en columnas y ", M(m.lineal(res["objetivo"]["nombre"])),
                      " como columna aumentada):"),
                    *partir_matriz(m.matriz(res["matriz_aumentada"], barra))]
        bloques += pasos(res.get("pasos") or [], barra, ctx)
        bloques += [p("Matriz reducida:"), *partir_matriz(m.matriz(res["matriz_reducida"], barra)),
                    p(f"El sistema es {str(res['clasificacion']).lower()}."),
                    *(p(m.prosa(j)) for j in res.get("justificacion") or () if str(j).strip())]
    final = [p(m.prosa(res["conclusion"])), p(m.prosa(res["detalle"]))]
    if res.get("coeficientes"):
        final.append(sistema(M(m.lineal(incognita), ("op", "="), m.numero(valor)) for incognita, valor in res["coeficientes"]))
    elif res.get("clasificacion_clave") == "infinitas" and res.get("solucion_general"):
        final += [p("Solución general:"), sistema(m.lineal(e) for e in res["solucion_general"])]
    if res.get("igualdad"):
        if res.get("ejemplo"):
            final.append(p(m.prosa(res["ejemplo"])))
        final.append(formula(m.lineal(res["igualdad"])))
    bloques.append(resultado(*final))
    return bloques


_MODALIDADES = {"igualdad": _igualdad, "determinacion": _determinacion, "combinacion": _combinacion}


def operaciones(datos, doc, ctx):
    bloques = [p("Datos:"), *_operandos(doc.get("entrada") or {})]
    esquema = (doc.get("herramienta") or {}).get("esquema") or 1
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
        bloques += _MODALIDADES.get(res.get("modo"), _expresion)(fila, res, ctx, esquema)
    return bloques
