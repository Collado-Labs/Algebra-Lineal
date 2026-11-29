"""Bisección, Regla falsa, Newton-Raphson y Secante (esquema 2; el 1 llega leído como absoluto).

Se distinguen siempre: la aproximación (≈), el residuo |f(x)|, la medida del criterio de parada
(cambio, longitud o su versión relativa/porcentual) y la tolerancia escrita por la persona.
"""

from .. import graficas
from .. import matematica as m
from ..matematica import M
from ..modelo import COMPLETO, RESPUESTAS, aviso, etiqueta, formula, grafica, p, recortar_filas, resultado, sistema, tabla

_X = ("var", "x", None)
_F = ("var", "f", None)


def _sub(letra, indice):
    return ("sub", ("var", letra, None), m.lineal(indice))


def _f_de(argumento):
    return M(_F, ("paren", argumento, "(", ")"))


# clave del valor final, columnas de la tabla (campo, encabezado, es magnitud)
METODOS = {
    "biseccion": ("c", [("a", ("var", "a", None), False), ("b", ("var", "b", None), False), ("c", ("var", "c", None), False),
                        ("fc", _f_de(("var", "c", None)), True)]),
    "regla_falsa": ("xr", [("a", ("var", "a", None), False), ("b", ("var", "b", None), False), ("xr", _sub("x", "r"), False),
                           ("fxr", _f_de(_sub("x", "r")), True)]),
    "newton_raphson": ("x", [("xn", _sub("x", "n"), False), ("fxn", _f_de(_sub("x", "n")), True),
                             ("dfxn", M(("var", "f′", None), ("paren", _sub("x", "n"), "(", ")")), False),
                             ("siguiente", _sub("x", "n+1"), False)]),
    "secante": ("x", [("anterior", _sub("x", "n−1"), False), ("actual", _sub("x", "n"), False),
                      ("siguiente", _sub("x", "n+1"), False), ("fsiguiente", _f_de(_sub("x", "n+1")), True)]),
}
PUNTOS = {"biseccion": "c", "regla_falsa": "xr", "newton_raphson": "xn", "secante": "actual"}
_CRITERIOS = {"absoluto": "", "relativo": " relativo", "porcentual": " porcentual"}


def _criterio_columna(r):
    criterio = r.get("criterio") or "absoluto"
    return f"Criterio{_CRITERIOS.get(criterio, '')}"


def _valor_criterio(valor, criterio):
    if valor is None:
        return ("txt", "—")
    if criterio == "porcentual":
        return M(m.magnitud(float(valor) * 100), ("txt", " %"))
    return m.magnitud(valor)


def presentar(datos, doc, ctx):
    r, d = datos["resultado"], datos["datos_raices"]
    metodo = d["metodo"]
    clave, columnas = METODOS[metodo]
    bloques = [p("Se busca una raíz de la ecuación:"), formula(m.ecuacion(d.get("funcion_original") or d["funcion"]))]
    funciones = [M(_F, ("paren", _X, "(", ")"), ("op", "="), m.funcion(d.get("funcion_original") or d["funcion"]))]
    if r.get("derivada"):
        funciones.append(M(("var", "f′", None), ("paren", _X, "(", ")"), ("op", "="), m.funcion(r["derivada"])))
    bloques += [p("con la función" + (" y su derivada calculada:" if r.get("derivada") else ":")), sistema(funciones)]
    if isinstance(r.get("inicial"), dict):
        i = r["inicial"]
        bloques.append(p("Intervalo inicial ", ("paren", M(m.flotante(i["a"]), ("op", ","), m.flotante(i["b"])), "[", "]"),
                         " con ", M(_f_de(("var", "a", None)), ("op", "="), m.flotante(i["fa"])), " y ",
                         M(_f_de(("var", "b", None)), ("op", "="), m.flotante(i["fb"])), "."))
    elif metodo == "secante":
        bloques.append(p("Aproximaciones iniciales ", M(_sub("x", "0"), ("op", "="), m.flotante(r.get("x0"))), " y ",
                         M(_sub("x", "1"), ("op", "="), m.flotante(r.get("x1"))), "."))
    elif "x0" in r:
        bloques.append(p("Aproximación inicial ", M(_sub("x", "0"), ("op", "="), m.flotante(r["x0"])), "."))
    criterio = r.get("criterio") or "absoluto"
    nombre = d.get("criterio_nombre") or criterio
    tolerancia = m.tolerancia(d.get("tolerancia_original"), r.get("tolerancia", r.get("precision")))
    bloques.append(p(f"Criterio de parada: {nombre.lower() if nombre[:1].isupper() and nombre[1:2].islower() else nombre} "
                     "con tolerancia ", M(("var", "ε", None), ("op", "="), tolerancia), "."))
    if r.get("tolerancia_residuo") is not None and metodo in ("newton_raphson", "secante"):
        bloques.append(p("El residuo debe cumplir además ", M(("abs", _f_de(_X)), ("op", "≤"), m.magnitud(r["tolerancia_residuo"])), "."))
    filas = r.get("iteraciones") or []
    puntos = [f.get(PUNTOS[metodo]) for f in filas if f.get(PUNTOS[metodo]) is not None]
    raiz = r.get(clave) if r.get("convergio") else None
    if ctx.graficas and ctx.nivel == COMPLETO and doc.get("grafica") and doc["grafica"].get("x"):
        svg = graficas.raiz(doc["grafica"], puntos, raiz)
        ruta = ctx.recurso(svg)
        bloques.append(grafica(ruta, "f(x) en el encuadre guardado; las marcas son las aproximaciones registradas."))
    if filas and ctx.nivel != RESPUESTAS:
        encabezado = ["n", *(c[1] for c in columnas), _criterio_columna(r)]
        cuerpo = [[("num", str(f.get("i", "")))]
                  + [m.magnitud(f.get(campo)) if es_magnitud else m.flotante(f.get(campo), 8) for campo, _, es_magnitud in columnas]
                  + [_valor_criterio(f.get("valor_criterio"), criterio)] for f in filas]
        cuerpo, nota = recortar_filas(cuerpo, ctx)
        bloques += [etiqueta("Iteraciones"), *tabla(encabezado, cuerpo)]
        if nota:
            bloques.append(nota)
    valor = r.get(clave)
    if r.get("convergio") and valor is not None:
        residuo = r.get("residuo") if r.get("residuo") is not None else r.get("fx")
        final = [formula(_X, ("op", "≈"), m.flotante(valor, 10), ("txt", "   con   "), ("abs", _f_de(_X)), ("op", "≈"),
                         m.magnitud(abs(residuo) if residuo is not None else None))]
        if r.get("valor_criterio") is not None:
            final.append(p("Medida del criterio en la última iteración: ", _valor_criterio(r["valor_criterio"], criterio), "."))
        final.append(p(r["mensaje"]))
    else:
        final = [aviso(f"El método no declaró convergencia: {r.get('mensaje', '')}", "error")]
        if valor is not None:
            final += [p("Última aproximación registrada (no es una raíz confirmada):"), formula(_X, ("op", "≈"), m.flotante(valor, 10))]
        ctx.avisar("el método de raíces no declaró convergencia")
    bloques.append(resultado(*final))
    return bloques
