"""Valores de máquina para lectura; los datos matemáticos nunca se modifican."""

from decimal import Context, Decimal, ROUND_CEILING
from xml.etree.ElementTree import ParseError, fromstring, tostring
from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def numero_raices(valor, tipo=""):
    """Decimal llano del valor almacenado (sin notación científica).

    `tipo` agrupa magnitudes comparables (x, f, error…): en el navegador, las protecciones contra
    valores distintos que parecen iguales solo comparan números del mismo tipo y grupo.
    """
    completo = repr(float(valor))
    texto = format(Decimal(completo), "f")
    if tipo:
        return format_html('<span data-raices-numero="{}" data-raices-tipo="{}" title="Valor almacenado: {}">{}</span>',
                           completo, tipo, texto, texto)
    return format_html('<span data-raices-numero="{}" title="Valor almacenado: {}">{}</span>', completo, texto, texto)


@register.filter
def valor_criterio(valor, criterio):
    if valor is None:
        return "No evaluable"
    if criterio == "porcentual":
        escala = float(Decimal(str(valor)) * 100)
        if escala == float("inf"):
            return format_html("{}%", f"{Decimal(str(valor)) * 100:.6E}")
        return format_html("{}%", numero_raices(escala, "criterio"))
    return numero_raices(valor, "criterio")


@register.filter
def cota_raices(valor, criterio="absoluto"):
    if valor is None:
        return "No evaluable"
    # Mantener la cota por exceso incluso en la lectura corta y en porcentaje.
    contexto = Context(prec=9, rounding=ROUND_CEILING)
    cota = contexto.create_decimal_from_float(float(valor))
    if criterio == "porcentual":
        cota = contexto.scaleb(cota, 2)
    return format(cota, "f") + ("%" if criterio == "porcentual" else "")


_NAMESPACE_MATHML = "http://www.w3.org/1998/Math/MathML"
_ETIQUETAS = {"math", "mi", "mn", "mo", "mrow", "mfrac", "msqrt", "msup"}


@register.filter
def vista_funcion(datos):
    anotacion = datos.get("mathml") if isinstance(datos, dict) else None
    if not isinstance(anotacion, str) or len(anotacion) > 24000:
        return ""
    try:
        raiz = fromstring(anotacion)
    except ParseError:
        return ""
    prefijo = "{" + _NAMESPACE_MATHML + "}"
    if raiz.tag != prefijo + "math":
        return ""
    for nodo in raiz.iter():
        nombre = nodo.tag.removeprefix(prefijo)
        if nodo.tag != prefijo + nombre or nombre not in _ETIQUETAS:
            return ""
        if nodo.attrib and nodo.attrib != {"mathvariant": "normal"}:
            return ""
        nodo.tag = nombre
    raiz.set("xmlns", _NAMESPACE_MATHML)
    return mark_safe(tostring(raiz, encoding="unicode"))
