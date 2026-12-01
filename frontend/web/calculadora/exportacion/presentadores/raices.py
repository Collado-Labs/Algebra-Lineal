"""Bisección, Regla falsa, Newton-Raphson y Secante (esquema 4, docs/fiabilidad-raices.md).

El resultado separa lo que el motor guardó por separado y nunca lo deduce de ``convergio``:

- la clasificación matemática (``clasificacion``) y su veredicto;
- el motivo de parada (``estado`` y ``mensaje``) y el cumplimiento de los criterios numéricos;
- la evidencia de existencia (``evidencia_raiz``) y el intervalo certificado;
- la cota de distancia certificada (``cota``), que es otra cosa que el cambio o el residuo.

Una aproximación que cumple sus tolerancias no es por eso una raíz demostrada. Los esquemas 1 y 2
llegan marcados con ``certificacion_historica``: su veredicto y sus cotas se citan como del cálculo
histórico, sin recalcularlos ni presentarlos como certificados por el motor actual.

La gráfica se dibuja solo con la serie que ``contrato.grafica_archivada`` acepta (esquema 4: el encuadre
inicial visible); sin ella, el documento lo dice en lugar de volver a evaluar f.
"""

from fractions import Fraction

from ...resoluciones import contrato
from .. import graficas_raices
from .. import matematica as m
from ..matematica import M
from ..modelo import (COMPLETO, RESPUESTAS, aviso, etiqueta, formula, grafica, nota, p, recortar_filas, resultado,
                      sistema, tabla)

_X = ("var", "x", None)
_F = ("var", "f", None)


def _sub(letra, indice):
    return ("sub", ("var", letra, None), m.lineal(indice))


def _f_de(argumento):
    return M(_F, ("paren", argumento, "(", ")"))


# clave del valor final y columnas de la tabla: (campo, encabezado, formato, solo en Completo).
# Formatos: «x» posición (8 decimales), «f» valor de f, «medida» longitud o cambio (sin anterior: «no aplica»),
# «extremo» el extremo que xr sustituye. Completo tiene las columnas de la app; Esencial, las que siguen el método.
_A, _B, _C, _XR = ("var", "a", None), ("var", "b", None), ("var", "c", None), _sub("x", "r")
METODOS = {
    "biseccion": ("c", [("a", _A, "x", False), ("b", _B, "x", False), ("c", _C, "x", False),
                        ("fa", _f_de(_A), "f", True), ("fb", _f_de(_B), "f", True), ("fc", _f_de(_C), "f", False),
                        # El motor guarda la longitud tras el recorte (nuevo_b − nuevo_a): la del [a, b] de la fila
                        # siguiente, no la de los extremos de esta fila (RPDF-03).
                        ("longitud", M(_sub("b", "i+1"), ("op", "−"), _sub("a", "i+1")), "medida", True),
                        ("error_absoluto", ("abs", M(_sub("c", "i"), ("op", "−"), _sub("c", "i−1"))), "medida", True)]),
    "regla_falsa": ("xr", [("a", _A, "x", False), ("b", _B, "x", False), ("xr", _XR, "x", False),
                           ("fa", _f_de(_A), "f", True), ("fb", _f_de(_B), "f", True), ("fxr", _f_de(_XR), "f", False),
                           ("error_absoluto", ("abs", M(_sub("x", "r,i"), ("op", "−"), _sub("x", "r,i−1"))), "medida", True),
                           ("sustituido", M(_XR, ("txt", " sustituye a")), "extremo", True)]),
    "newton_raphson": ("x", [("xn", _sub("x", "n"), "x", False), ("fxn", _f_de(_sub("x", "n")), "f", False),
                             ("dfxn", M(("var", "f′", None), ("paren", _sub("x", "n"), "(", ")")), "x", False),
                             ("siguiente", _sub("x", "n+1"), "x", False)]),
    "secante": ("x", [("anterior", _sub("x", "n−1"), "x", False), ("actual", _sub("x", "n"), "x", False),
                      ("siguiente", _sub("x", "n+1"), "x", False), ("fsiguiente", _f_de(_sub("x", "n+1")), "f", False)]),
}
# En Completo, con criterio absoluto, la medida del criterio ya es una columna (la app la rotula igual).
_CRITERIO_ABSOLUTO = {"biseccion": "longitud", "regla_falsa": "error_absoluto"}
ABIERTOS = ("newton_raphson", "secante")
_CRITERIOS = {"absoluto": "", "relativo": " relativo", "porcentual": " porcentual"}
_ESTRICTOS = {"biseccion"}  # backend/biseccion.py para con medida < precisión; los demás métodos, con ≤
_EPSILON = ("var", "ε", None)
# Columnas que son abscisas (las evaluaciones de su fila se refieren a ellas); f′(xₙ) no lo es.
_ABSCISAS = {"a", "b", "c", "xr", "xn", "siguiente", "anterior", "actual"}

# Veredicto (rótulo del recuadro, estado visual) por clasificación del motor. La evidencia matiza el rótulo.
VEREDICTOS = {
    "raiz_aproximada": ("Raíz aproximada", "aproximado"),
    "aproximacion_sin_certificar": ("Aproximación sin raíz certificada", "sin_certificar"),
    "sin_convergencia": ("Sin convergencia", "sin_convergencia"),
    "sin_raices_demostrado": ("Ausencia de raíces demostrada", "exacto"),
    "no_aplicable": ("Método no aplicable", "sin_convergencia"),
    "exploracion_no_concluyente": ("Exploración no concluyente", "sin_certificar"),
    "indicios_numericos": ("Indicios numéricos", "sin_certificar"),
}
DOMINIO = {
    "continuo": "f es continua en el intervalo inicial (dominio y continuidad verificados).",
    "fuera_dominio": "El intervalo inicial sale del dominio de f.",
    "incierto": "No se pudo certificar la continuidad de f en el intervalo inicial.",
}


def _criterio_columna(r):
    criterio = r.get("criterio") or "absoluto"
    return f"Criterio{_CRITERIOS.get(criterio, '')}"


def _umbral(r):
    """La tolerancia archivada con la que el motor comparó la medida (en proporción si el criterio es relativo)."""
    return r.get("tolerancia", r.get("precision"))


def _valor_criterio(valor, criterio, umbral=None):
    """La medida del criterio; con ``umbral``, con las cifras que hagan falta para no invertir ni igualar la
    comparación con la tolerancia escrita (RPDF-07). El porcentaje se escala en Decimal (RPDF-06)."""
    if valor is None:
        return ("txt", "no evaluable")
    if criterio == "porcentual":
        return M(m.magnitud(valor, frente_a=umbral, escala=100), ("txt", " %"))
    return m.magnitud(valor, frente_a=umbral)


def _igual(nombre, valor, decimales=8):
    """«f(a) = −9» si el valor se escribe completo; «f(a) ≈ 0.70710678» si la presentación lo redondea."""
    return M(nombre, m.relacion(valor, decimales), m.flotante(valor, decimales))


def _intervalo(a, b):
    """Un intervalo certificado, con sus extremos hacia fuera: (nodo, exacto). Ver ``matematica.extremo``."""
    (inferior, exacto_a), (superior, exacto_b) = m.extremo(a, False), m.extremo(b, True)
    return ("paren", M(inferior, ("op", ","), superior), "[", "]"), exacto_a and exacto_b


def _intervalo_inicial(i):
    """El intervalo introducido con f evaluada en sus extremos (R5-01). Si algún decimal introducido no es el número
    de máquina en que el motor evaluó f (0.1 no es 0.1000000000000000055…), se nombran las dos abscisas exactas: cada
    signo publicado es el de la abscisa a la que se atribuye, no el de un decimal cercano."""
    (a, exacta_a), (b, exacta_b) = m.abscisa(i["a"]), m.abscisa(i["b"])
    introducido = ("paren", M(a, ("op", ","), b), "[", "]")
    if exacta_a is None and exacta_b is None:
        return [p("Intervalo inicial ", introducido, " con ", _igual(_f_de(_A), i["fa"]), " y ",
                  _igual(_f_de(_B), i["fb"]), ".")]
    # En display, una abscisa y su evaluación por línea: el valor exacto (hasta 60 cifras) no se corta en un párrafo.
    filas = [M(letra, ("op", "="), exacta or escrita, ("txt", "   con   "), _igual(_f_de(letra), valor))
             for letra, escrita, exacta, valor in ((_A, a, exacta_a, i["fa"]), (_B, b, exacta_b, i["fb"]))]
    return [p("Intervalo inicial ", introducido, ". El motor evaluó f en sus números de máquina:"), sistema(filas)]


def _tolerancias(r, d):
    """(tolerancia introducida, umbral efectivo si no se escribe igual, ε de las comparaciones, umbral del residuo).

    El motor compara con el float de la tolerancia (una proporción si el criterio es relativo o porcentual). Si el
    literal no vale lo que escribe el decimal más corto de ese float (0.000061035156250000000001 frente a
    0.00006103515625), ε es el umbral efectivo y el literal se cita aparte (R5-02); si vale lo mismo, el literal."""
    umbral = _umbral(r)
    criterio = r.get("criterio") or "absoluto"
    texto = d.get("tolerancia_original")
    introducida = m.tolerancia(texto, umbral) if (texto or "").strip() else None
    if umbral is None:
        return introducida, None, introducida or m.tolerancia(texto, umbral), None
    efectivo = M(m.umbral(umbral, 100), ("txt", " %")) if criterio == "porcentual" else m.umbral(umbral)
    igual = m.tolerancia_es_umbral(texto, umbral, criterio)
    epsilon = introducida if igual else efectivo
    residuo = r.get("tolerancia_residuo")
    if residuo is not None:
        residuo = epsilon if criterio == "absoluto" and float(residuo) == float(umbral) else m.umbral(residuo)
    return introducida, None if igual or introducida is None else efectivo, epsilon, residuo


def _archivada(convertir, texto, literales):
    """Una fórmula guardada como texto. Si el analizador no la acepta, se escribe literal (nunca como código) y se
    anota en ``literales``: el resto de la resolución se compone igual (RPDF-04)."""
    try:
        return convertir(texto)
    except ValueError:
        literales.append(texto)
        return ("txt", texto)


def _planteamiento(r, d, metodo, historico, ctx):
    original = d.get("funcion_original") or d["funcion"]
    literales = []
    bloques = [p("Se busca una raíz de la ecuación:"), formula(_archivada(m.ecuacion, original, literales))]
    funciones = [M(_F, ("paren", _X, "(", ")"), ("op", "="), _archivada(m.funcion, original, literales))]
    if r.get("derivada"):
        # La derivada se guarda en notación de lectura («x/|x| − 2»): se lee, no se vuelve a derivar.
        funciones.append(M(("var", "f′", None), ("paren", _X, "(", ")"), ("op", "="),
                           _archivada(m.derivada, r["derivada"], literales)))
    bloques += [p("con la función" + (" y su derivada calculada:" if r.get("derivada") else ":")), sistema(funciones)]
    if literales:
        bloques.append(aviso("Una fórmula se escribe tal como se archivó: esta versión no la reconoce como expresión "
                             "matemática.", "advertencia"))
        ctx.avisar("una fórmula se escribe tal como se archivó")
    if isinstance(r.get("inicial"), dict):
        i = r["inicial"]
        bloques += _intervalo_inicial(i)
        dominio = DOMINIO.get(i.get("dominio"))
        if dominio and not historico:
            bloques.append(p(dominio))
    elif metodo == "secante":
        # Lo introducido: sin evaluación al lado, el decimal más corto basta (la tabla nombra la abscisa evaluada).
        bloques.append(p("Aproximaciones iniciales ", M(_sub("x", "0"), ("op", "="), _introducida(r.get("x0"))), " y ",
                         M(_sub("x", "1"), ("op", "="), _introducida(r.get("x1"))), "."))
    elif "x0" in r:
        bloques.append(p("Aproximación inicial ", M(_sub("x", "0"), ("op", "="), _introducida(r["x0"])), "."))
    criterio = r.get("criterio") or "absoluto"
    nombre = d.get("criterio_nombre") or criterio
    nombre = nombre.lower() if nombre[:1].isupper() and nombre[1:2].islower() else nombre
    introducida, efectiva, epsilon, tolerancia_residuo = _tolerancias(r, d)
    if efectiva is None:
        bloques.append(p(f"Criterio de parada: {nombre} con tolerancia ", M(_EPSILON, ("op", "="), epsilon), "."))
    else:
        proporcion = (" (la proporción ", m.umbral(_umbral(r)), ")") if criterio == "porcentual" else ()
        bloques.append(p(f"Criterio de parada: {nombre} con tolerancia introducida ", introducida,
                         "; como número de máquina, ", M(_EPSILON, ("op", "="), efectiva), *proporcion,
                         ", el umbral con que compara el motor."))
    if r.get("tolerancia_residuo") is not None and metodo in ABIERTOS:
        bloques.append(p("El residuo debe cumplir además ", M(("abs", _f_de(_X)), ("op", "≤"), tolerancia_residuo), "."))
    return bloques


def _introducida(valor):
    return ("txt", "—") if valor is None else m.abscisa(valor)[0]


def _celda(fila, campo, formato, umbral=None):
    if formato == "extremo":
        # La app escribe «Ninguno: f(xr) = 0» cuando ningún extremo se sustituye.
        return ("var", fila[campo], None) if fila.get(campo) in ("a", "b") else ("txt", "ninguno")
    if formato == "medida" and campo in fila and fila[campo] is None:
        return ("txt", "no aplica")  # la primera iteración no tiene anterior
    return m.magnitud(fila.get(campo), frente_a=umbral) if formato in ("f", "medida") else m.tabular(fila.get(campo))


def _tabla(r, metodo, columnas, ctx):
    filas = r.get("iteraciones") or []
    if not filas or ctx.nivel == RESPUESTAS:
        return []
    criterio = r.get("criterio") or "absoluto"
    columnas = [c for c in columnas if ctx.nivel == COMPLETO or not c[3]]
    en_columna = _CRITERIO_ABSOLUTO.get(metodo) if ctx.nivel == COMPLETO and criterio == "absoluto" else None
    encabezado = ["n", *(M(c[1], ("txt", " (criterio)")) if c[0] == en_columna else c[1] for c in columnas)]
    if not en_columna:
        encabezado.append(_criterio_columna(r))
    umbral = _umbral(r)
    cuerpo = [[("num", str(f.get("i", ""))),
               *(_celda(f, campo, formato, umbral if campo == en_columna else None) for campo, _, formato, _ in columnas),
               *(() if en_columna else (_valor_criterio(f.get("valor_criterio"), criterio, umbral),))] for f in filas]
    cuerpo, recorte = recortar_filas(cuerpo, ctx)
    # Entera o partida lo decide la medida real de Typst (mínimo legible 78 %), no la estimación (RPDF-08); si se
    # parte, cada grupo repite n y la aproximación de la fila junto a sus medidas y su criterio.
    campos = [c[0] for c in columnas]
    aproximacion = {"biseccion": "c", "regla_falsa": "xr"}.get(metodo, "siguiente")
    contexto = (0, 1 + campos.index(aproximacion)) if aproximacion in campos else (0,)
    bloques = [etiqueta("Iteraciones"), *tabla(encabezado, cuerpo, contexto=contexto)]
    if any(m.valor_escrito(m.tabular(f[c])) != Fraction(f[c]) for f in filas for c in campos
           if c in _ABSCISAS and isinstance(f.get(c), (int, float))):
        bloques.append(p("Las abscisas de la tabla se escriben redondeadas. Cada evaluación y su signo son los de la "
                         "abscisa de máquina que evaluó el motor, no los del decimal escrito: cerca de la raíz pueden "
                         "diferir."))
    if any(c[0] == "longitud" for c in columnas):
        bloques.append(p(M(_sub("b", "i+1"), ("op", "−"), _sub("a", "i+1")), " es la longitud del subintervalo que "
                         "conserva el cambio de signo al terminar la iteración i: el [a, b] de la fila siguiente "
                         "(0 si f(c) = 0)."))
    return bloques + ([recorte] if recorte else [])


def _criterios(r, metodo, d):
    """La medida archivada frente al umbral efectivo, con el operador del motor (Bisección para con «<», los demás
    con «≤»): lo publicado reproduce la comparación. El veredicto sigue siendo ``convergio``; si la comparación y el
    veredicto no coinciden (un método que se estanca con el criterio cumplido), se dice y no se contradice."""
    criterio = r.get("criterio") or "absoluto"
    umbral, valor = _umbral(r), r.get("valor_criterio")
    _, _, epsilon, tolerancia_residuo = _tolerancias(r, d)
    estricto = metodo in _ESTRICTOS
    partes = ["Criterio de parada: ", _valor_criterio(valor, criterio, umbral), " frente a ",
              M(_EPSILON, ("op", "="), epsilon), " (se exige medida ", M(("op", "<" if estricto else "≤"), _EPSILON), ")"]
    cumple = None if valor is None or umbral is None else (valor < umbral if estricto else valor <= umbral)
    if metodo in ABIERTOS and tolerancia_residuo is not None and r.get("residuo") is not None:
        residuo = m.magnitud(abs(r["residuo"]), frente_a=r.get("tolerancia_residuo"))
        partes += ["; residuo ", M(("abs", _f_de(_X)), ("op", "≈"), residuo), " frente a ", tolerancia_residuo]
        cumple = cumple and abs(r["residuo"]) <= r["tolerancia_residuo"]
    convergio = bool(r.get("convergio"))
    if cumple is None or cumple == convergio:
        partes.append(": cumplido." if convergio else ": no cumplido.")
    elif cumple:
        partes.append(": se cumple, pero el método no declaró convergencia (véase el motivo de parada).")
    else:
        partes.append(": no se cumple; el método se detuvo por el motivo de parada indicado.")
    return p(*partes)


def _evidencia(r, metodo):
    evidencia = r.get("evidencia_raiz")
    intervalo = r.get("intervalo_certificado")
    if evidencia == "cero_verificado":
        return p("Existencia: cero verificado; ", M(_f_de(_X), ("op", "="), ("num", "0")), " se comprobó en la aproximación.")
    if evidencia == "continuidad_y_signos" and intervalo:
        escrito, exacto = _intervalo(*intervalo)
        if exacto:
            return p("Existencia: hay una raíz en ", escrito, ", donde f es continua y cambia de signo "
                     "(verificado con signos certificados).")
        # Hacia fuera, lo escrito contiene la raíz; la continuidad y los signos solo se verificaron en lo archivado.
        return p("Existencia: hay una raíz en ", escrito, ": f es continua y cambia de signo entre los extremos "
                 "archivados, que este intervalo contiene al redondearlos hacia fuera (verificado con signos certificados).")
    if evidencia == "sin_certificar":
        return p("Existencia: no certificada. Ningún cambio de signo ni cero verificado demuestra que haya una raíz "
                 "cerca de esta aproximación.")
    return None


def _cota(r, metodo):
    cota = r.get("cota")
    if cota is None:
        if metodo in ABIERTOS:
            return p("Cota de error: no se ofrece. En un método abierto, el cambio y el residuo no acotan ",
                     M(("abs", M(_X, ("op", "−"), ("txt", "raíz")))), ".")
        return p("Cota de error: no se ofrece.")
    if float(cota) == 0:
        return p("Cota de error: ", M(("abs", M(_X, ("op", "−"), ("txt", "raíz"))), ("op", "="), ("num", "0")),
                 ", la aproximación es el cero verificado.")
    return p("Cota de error certificada: ", M(("abs", M(_X, ("op", "−"), ("txt", "raíz"))), ("op", "≤"), m.cota(cota)),
             " (redondeada por exceso).")


def _aproximacion(r, clave):
    valor = r.get(clave)
    if valor is None:
        return None
    residuo = r.get("residuo") if r.get("residuo") is not None else r.get("fx")
    if r.get("evidencia_raiz") == "cero_verificado":
        # «=» con el valor binario exacto: el decimal corto (0.1) no es el cero verificado (RPDF-01).
        return formula(_X, ("op", "="), m.exacto(valor), ("txt", "   con   "), _f_de(_X), ("op", "="), ("num", "0"))
    return formula(_X, ("op", "≈"), m.flotante(valor, 17), ("txt", "   con   "), ("abs", _f_de(_X)), ("op", "≈"),
                   m.magnitud(abs(residuo) if residuo is not None else None))


def _resultado(r, d, metodo, clave, ctx):
    rotulo, estado = VEREDICTOS.get(r.get("clasificacion"), (None, None))
    if rotulo is None:
        # Un esquema sin clasificación: lo que el motor declaró, sin interpretarlo como garantía.
        rotulo, estado = ("Raíz aproximada", "aproximado") if r.get("convergio") else ("Sin convergencia", "sin_convergencia")
    if r.get("evidencia_raiz") == "cero_verificado":
        rotulo, estado = "Cero verificado", "exacto"
    bloques = [_aproximacion(r, clave), p("Motivo de parada: ", r.get("mensaje") or "—")]
    if estado != "exacto" or r.get("valor_criterio") is not None:
        bloques.append(_criterios(r, metodo, d))
    bloques += [_evidencia(r, metodo), _cota(r, metodo)]
    if estado == "sin_certificar":
        bloques.append(nota("advertencia", "Las tolerancias cumplidas describen la aproximación, no demuestran que exista "
                                           "una raíz."))
        ctx.avisar("una aproximación de raíz no está certificada")
    elif estado == "sin_convergencia":
        if r.get(clave) is not None:
            bloques.append(nota("error", "La última aproximación registrada no es una raíz confirmada."))
        ctx.avisar("el método de raíces no convergió")
    return resultado(*bloques, estado=estado, rotulo=rotulo)


def _resultado_historico(r, clave, ctx):
    """Esquemas 1 y 2: el veredicto y las cotas tal como se guardaron, citados como del cálculo histórico."""
    valor = r.get(clave)
    rotulo = "Raíz aproximada (cálculo histórico)" if r.get("convergio") else "Sin convergencia (cálculo histórico)"
    bloques = []
    if valor is not None:
        residuo = r.get("residuo") if r.get("residuo") is not None else r.get("fx")
        bloques.append(formula(_X, ("op", "≈"), m.flotante(valor, 17), ("txt", "   con   "), ("abs", _f_de(_X)), ("op", "≈"),
                               m.magnitud(abs(residuo) if residuo is not None else None)))
    bloques.append(p("Mensaje registrado: ", r.get("mensaje") or "—"))
    if r.get("cota") is not None:
        bloques.append(p("Cota registrada: ", m.cota(r["cota"]), "."))
    bloques.append(nota("historico", "Este resultado se guardó con un evaluador anterior. Su veredicto y sus cotas se "
                                     "conservan como entonces; el documento no los recalcula ni los certifica con el motor actual."))
    ctx.avisar("una resolución de raíces es del cálculo histórico")
    return resultado(*bloques, estado="historico", rotulo=rotulo)


def presentar(datos, doc, ctx):
    r, d = datos["resultado"], datos["datos_raices"]
    metodo = d["metodo"]
    historico = bool(d.get("certificacion_historica"))
    clave, columnas = METODOS[metodo]
    bloques = _planteamiento(r, d, metodo, historico, ctx)
    if ctx.graficas and ctx.nivel == COMPLETO:
        archivada = contrato.grafica_archivada(doc)
        graficas = graficas_raices.raices(metodo, archivada, r, historico=historico) if archivada else []
        for svg, pie in graficas:
            bloques.append(grafica(ctx.recurso(svg), pie))
        if not graficas:
            bloques.append(p("Sin gráfica: la resolución no conserva muestras de f utilizables y el documento no "
                             "vuelve a evaluar la función."))
    bloques += _tabla(r, metodo, columnas, ctx)
    bloques.append(_resultado_historico(r, clave, ctx) if historico else _resultado(r, d, metodo, clave, ctx))
    return bloques
