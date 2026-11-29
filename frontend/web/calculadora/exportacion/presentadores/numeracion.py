"""Conversión de bases (expansión, divisiones, multiplicaciones y períodos) y números romanos."""

from .. import matematica as m
from ..matematica import M
from ..modelo import COMPLETO, RESPUESTAS, etiqueta, formula, p, recortar_filas, resultado, tabla


def _exacto(valor):
    return m.numero(str(valor))


def _expansion(etapa, ctx):
    filas = [[("num", str(paso["posicion"])), ("txt", str(paso["digito"])), ("num", str(paso["valor"])),
              ("sup", ("num", str(etapa["base_entrada"])), ("num", str(paso["posicion"]).replace("-", "−"))),
              _exacto(paso["contribucion"])] for paso in etapa["pasos"]]
    bloques = [etiqueta(etapa["titulo"]), *tabla(["Posición", "Dígito", "Valor", "Peso", "Aporte"], filas),
               p("Suma de los aportes: ", m.lineal(etapa["suma_parcial"]), " = ", m.numeral(etapa["destino"]), ".")]
    return bloques


def _division(etapa, ctx):
    bloques = [etiqueta(etapa["titulo"])]
    if etapa.get("mostrar_divisiones") and etapa.get("pasos"):
        filas = [[("num", str(paso["dividendo"])), ("num", str(paso["base"])), ("num", str(paso["cociente"])),
                  ("num", str(paso["residuo"])), ("txt", str(paso["simbolo_residuo"]))] for paso in etapa["pasos"]]
        filas, nota = recortar_filas(filas, ctx)
        bloques += tabla(["Dividendo", "Divisor", "Cociente", "Residuo", "Dígito"], filas)
        if nota:
            bloques.append(nota)
        bloques.append(p(etapa["lectura_residuos"]))
    if etapa.get("multiplicaciones"):
        filas = [[m.lineal(x["operacion"]), m.lineal(x["digito"]), _exacto(x["restante"])] for x in etapa["multiplicaciones"]]
        filas, nota = recortar_filas(filas, ctx)
        bloques += [p("Parte fraccionaria: se multiplica por la base y la parte entera es el dígito."),
                    *tabla(["Multiplicación", "Dígito", "Fracción restante"], filas)]
        if nota:
            bloques.append(nota)
        if etapa.get("periodo"):
            bloques.append(p(etapa["periodo"]))
        bloques.append(p(etapa["lectura_fraccion"]))
    return bloques


def bases(datos, doc, ctx):
    r = datos["resultado"]
    bloques = [p(f"{r['titulo']}: se convierte ", m.numeral(r["origen"]), ".")]
    if r.get("nota_signo"):
        bloques.append(p(m.prosa(r["nota_signo"])))
    if ctx.nivel != RESPUESTAS:
        for etapa in r.get("etapas") or ():
            bloques += (_expansion if etapa["tipo"] == "expansion" else _division)(etapa, ctx)
        if r.get("intermedio") and ctx.nivel == COMPLETO:
            bloques.append(p("Todas las conversiones pasan por el valor decimal ", m.numeral(r["intermedio"]), "."))
    igualdades = [m.numeral(r["origen"])]
    for destino in r["resultados"]:
        igualdades += [("op", "="), m.numeral(destino["destino"])]
    final = [formula(*igualdades)]
    periodicos = [d for d in r["resultados"] if d.get("periodo")]
    if periodicos:
        final.append(p("Los dígitos entre paréntesis se repiten indefinidamente."))
    bloques.append(resultado(*final))
    return bloques


def romanos(datos, doc, ctx):
    r = datos["resultado"]
    a_romano = r["direccion"] == "decimal_a_romano"
    bloques = [p(f"{r['titulo']}: ", ("txt", r["origen"]), ".")]
    if ctx.nivel != RESPUESTAS and r.get("filas"):
        encabezado = ["Valor", "Símbolos", "Cómo se forma"] if a_romano else ["Símbolos", "Valor", "Lectura"]
        filas = [[("num", str(f["valor"])), ("txt", f["simbolos"]), f.get("detalle") or ""] if a_romano
                 else [("txt", f["simbolos"]), ("num", str(f["valor"])), f.get("detalle") or ""] for f in r["filas"]]
        bloques += tabla(encabezado, filas)
        suma = r.get("descomposicion") or r.get("suma")
        if suma:
            bloques.append(formula(("txt", r["origen"]) if not a_romano else ("num", r["origen"]), ("op", "="), m.lineal(suma)))
    bloques.append(resultado(formula(("txt", r["origen"]) if not a_romano else ("num", r["origen"]), ("op", "="),
                                     ("txt", r["resultado"]) if a_romano else ("num", r["resultado"]))))
    return bloques
