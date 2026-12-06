"""Etiquetas de plantilla de los componentes compartidos de la calculadora."""

import re

from django import template
from django.template.loader import render_to_string
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

_ELEVADOS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
_POTENCIA = re.compile(r"\^(-?\d+)")
# 3·x, 2·(x + 1) y «2 x» del motor se escriben juntos, como en el cuaderno; x·sen(x) conserva su punto.
_PRODUCTO = re.compile(r"(?<=[\d)])\s?·\s?(?=[a-zA-Z(√])|(?<=\d) (?=[xyzt](?![a-zA-Z]))")
_RAIZ = re.compile(r"√\(([^()]*)\)")


@register.simple_block_tag
def disclosure(content, titulo, id=None, clase="", nivel=3, abierto=False, detalle="", icono=""):
    """Bloque plegable nativo: {% disclosure titulo="Ver procedimiento" %}…{% enddisclosure %}.

    Renderiza details/summary reales, así que funciona sin JavaScript y con
    teclado. El título va dentro del summary como h3 (h4, h5 o h6 con nivel=4,
    5 o 6) para conservar la jerarquía de encabezados; `clase` añade clases al
    details, `detalle` un resumen secundario e `icono="opciones"` marca las
    opciones de configuración. El chevrón va siempre primero.
    """
    return render_to_string("calculadora/components/disclosure.html", {
        "contenido": content, "titulo": titulo, "id": id, "clase": clase,
        "nivel": nivel, "abierto": abierto, "detalle": detalle, "icono": icono,
    })


def notacion_texto(texto):
    """x^2 → x², 3·x → 3x y 2 x → 2x. Solo presentación: lo archivado y el PDF conservan su texto."""
    return _PRODUCTO.sub("", _POTENCIA.sub(lambda m: m[1].translate(_ELEVADOS), str(texto)))


@register.filter
def notacion(texto):
    """Notación de la hoja: la de notacion_texto y, además, √(5) → √5 con su vínculo."""
    partes = _RAIZ.split(notacion_texto(texto))
    return mark_safe("".join(escape(p) if i % 2 == 0 else f'√<span class="radicando">{escape(p)}</span>'
                             for i, p in enumerate(partes)))
