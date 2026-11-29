"""Gráficas del PDF en SVG, desde los datos guardados: nunca se vuelve a muestrear ni a calcular.

- ``raiz``: la curva de las 801 muestras del encuadre inicial (``documento["grafica"]``), el eje, las
  aproximaciones registradas y la raíz.
- ``venn``: 1 a 3 conjuntos con las regiones del resultado sombreadas (rayado + tinte, legible en gris).
- ``recta``: intervalos de la recta real, una fila por operando y el resultado.

Los textos usan las fuentes del documento (Typst compone el SVG con ellas). Todo texto que llega de la
persona se escapa como XML.
"""

import math
from xml.sax.saxutils import escape

TINTA, ACENTO, TENUE, TINTE = "#1b1f1e", "#1A6560", "#6b6b6b", "#d7e8e5"
FUENTE = "font-family=\"Source Sans 3\""


def _numero(valor):
    """Una marca de eje legible: 2.5, −0.25, 1e+06 → 1·10⁶ se evita con pasos «bonitos»."""
    texto = f"{valor:.6g}"
    if "e" in texto:
        mantisa, exponente = texto.split("e")
        texto = f"{mantisa}·10^{int(exponente)}"
    return texto.replace("-", "−")


def _marcas(inferior, superior, cuantas=6):
    if superior <= inferior:
        return [inferior]
    crudo = (superior - inferior) / cuantas
    potencia = 10 ** math.floor(math.log10(crudo))
    paso = min((p * potencia for p in (1, 2, 2.5, 5, 10)), key=lambda p: abs(p - crudo))
    inicio = math.ceil(inferior / paso) * paso
    return [round(inicio + i * paso, 12) for i in range(int((superior - inicio) / paso) + 1)]


def _encuadre(ys):
    """Rango vertical robusto: ignora polos (valores enormes) y conserva el eje x."""
    finitos = sorted(y for y in ys if isinstance(y, (int, float)) and math.isfinite(y))
    if not finitos:
        return -1.0, 1.0
    bajo, alto = finitos[int(0.06 * (len(finitos) - 1))], finitos[int(0.94 * (len(finitos) - 1))]
    bajo, alto = min(bajo, 0.0), max(alto, 0.0)
    margen = 0.12 * ((alto - bajo) or 1.0)
    return bajo - margen, alto + margen


def raiz(grafica, puntos, raiz_x):
    """``grafica``: {"x", "y", "intervalo"} guardados; ``puntos``: aproximaciones en orden; ``raiz_x``: la aproximación final declarada (o None), que el gráfico no certifica como raíz."""
    ancho, alto, izq, der, arriba, abajo = 560, 272, 48, 12, 12, 56
    a, b = grafica["intervalo"]
    bajo, alto_y = _encuadre(grafica["y"])
    sx = lambda x: izq + (x - a) / (b - a) * (ancho - izq - der)  # noqa: E731
    sy = lambda y: arriba + (alto_y - y) / (alto_y - bajo) * (alto - arriba - abajo)  # noqa: E731
    trazos, actual, previo = [], [], None
    for x, y in zip(grafica["x"], grafica["y"]):
        valido = isinstance(y, (int, float)) and math.isfinite(y) and abs(y) < 50 * (alto_y - bajo)
        salto = valido and previo is not None and abs(y - previo) > (alto_y - bajo)
        if not valido or salto:
            if len(actual) > 1:
                trazos.append(actual)
            actual = []
        if valido:
            actual.append((sx(x), sy(min(max(y, bajo - (alto_y - bajo)), alto_y + (alto_y - bajo)))))
        previo = y if valido else None
    if len(actual) > 1:
        trazos.append(actual)
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}">',
              f'<defs><clipPath id="area"><rect x="{izq}" y="{arriba}" width="{ancho - izq - der}" height="{alto - arriba - abajo}"/></clipPath></defs>']
    for marca in _marcas(bajo, alto_y, 5):
        y = sy(marca)
        partes.append(f'<line x1="{izq}" y1="{y:.2f}" x2="{ancho - der}" y2="{y:.2f}" stroke="#e6e6e6" stroke-width="0.6"/>')
        partes.append(f'<text x="{izq - 6}" y="{y + 3.5:.2f}" text-anchor="end" font-size="10" fill="{TENUE}" {FUENTE}>{_numero(marca)}</text>')
    for marca in _marcas(a, b, 7):
        x = sx(marca)
        partes.append(f'<line x1="{x:.2f}" y1="{alto - abajo}" x2="{x:.2f}" y2="{alto - abajo + 4}" stroke="{TINTA}" stroke-width="0.6"/>')
        partes.append(f'<text x="{x:.2f}" y="{alto - abajo + 15}" text-anchor="middle" font-size="10" fill="{TENUE}" {FUENTE}>{_numero(marca)}</text>')
    partes.append(f'<line x1="{izq}" y1="{alto - abajo}" x2="{ancho - der}" y2="{alto - abajo}" stroke="{TINTA}" stroke-width="0.7"/>')
    partes.append(f'<line x1="{izq}" y1="{arriba}" x2="{izq}" y2="{alto - abajo}" stroke="{TINTA}" stroke-width="0.7"/>')
    if bajo < 0 < alto_y:
        partes.append(f'<line x1="{izq}" y1="{sy(0):.2f}" x2="{ancho - der}" y2="{sy(0):.2f}" stroke="{TENUE}" stroke-width="0.7"/>')
    partes.append('<g clip-path="url(#area)">')
    for trazo in trazos:
        puntos_svg = " ".join(f"{x:.2f},{y:.2f}" for x, y in trazo)
        partes.append(f'<polyline points="{puntos_svg}" fill="none" stroke="{TINTA}" stroke-width="1.5" stroke-linejoin="round"/>')
    y0 = sy(0) if bajo < 0 < alto_y else alto - abajo
    for n, x in enumerate(puntos, 1):
        if a <= x <= b:
            partes.append(f'<line x1="{sx(x):.2f}" y1="{y0 - 6:.2f}" x2="{sx(x):.2f}" y2="{y0 + 6:.2f}" stroke="{ACENTO}" stroke-width="1.4"/>')
            if n <= 4:
                partes.append(f'<text x="{sx(x):.2f}" y="{y0 - 9:.2f}" text-anchor="middle" font-size="9" fill="{ACENTO}" {FUENTE}>{n}</text>')
    if raiz_x is not None and a <= raiz_x <= b:
        partes.append(f'<circle cx="{sx(raiz_x):.2f}" cy="{y0:.2f}" r="3.6" fill="white" stroke="{TINTA}" stroke-width="1.3"/>')
    partes.append("</g>")
    leyenda = [("linea", TINTA, "f(x)"), ("marca", ACENTO, "aproximaciones (numeradas las primeras)")]
    if raiz_x is not None:
        # La última aproximación registrada: el gráfico no certifica que sea una raíz.
        leyenda.append(("punto", TINTA, f"aproximación final ≈ {raiz_x:.8g}".replace("-", "−")))
    # La leyenda va debajo del eje, en una fila: nunca tapa la curva.
    x = izq
    for tipo, color, texto in leyenda:
        y = alto - 8
        if tipo == "linea":
            partes.append(f'<line x1="{x}" y1="{y - 3}" x2="{x + 16}" y2="{y - 3}" stroke="{color}" stroke-width="1.5"/>')
        elif tipo == "marca":
            partes.append(f'<line x1="{x + 8}" y1="{y - 8}" x2="{x + 8}" y2="{y + 2}" stroke="{color}" stroke-width="1.4"/>')
        else:
            partes.append(f'<circle cx="{x + 8}" cy="{y - 3}" r="3.4" fill="white" stroke="{color}" stroke-width="1.3"/>')
        partes.append(f'<text x="{x + 22}" y="{y}" font-size="10" fill="{TINTA}" {FUENTE}>{escape(texto)}</text>')
        x += 34 + 5.2 * len(texto)
    partes.append(f'<text x="{ancho - der}" y="{alto - abajo + 28}" text-anchor="end" font-size="10" fill="{TENUE}" {FUENTE} font-style="italic">x</text>')
    partes.append("</svg>")
    return "\n".join(partes)


# ---- Venn ----

_CENTROS = {1: [(200, 125)], 2: [(165, 125), (255, 125)], 3: [(170, 105), (250, 105), (210, 172)]}
_RADIO = {1: 78, 2: 78, 3: 70}
# Dónde escribir el contenido de cada región (máscara → punto), para 1, 2 y 3 conjuntos.
_ANCLAS = {
    1: {0: (52, 40), 1: (200, 125)},
    2: {0: (52, 40), 1: (130, 125), 2: (290, 125), 3: (210, 125)},
    3: {0: (52, 40), 1: (140, 90), 2: (280, 90), 4: (210, 205), 3: (210, 85), 5: (172, 150), 6: (248, 150), 7: (210, 128)},
}
_ROTULOS = {1: [(130, 50)], 2: [(105, 55), (315, 55)], 3: [(110, 38), (310, 38), (210, 254)]}


def venn(nombres, universo, regiones, contenido):
    """``regiones``: dicts con ``mascara`` y ``seleccionada``; ``contenido(region) -> str`` lo que se escribe dentro."""
    n = len(nombres)
    ancho, alto = 420, 262
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}">', "<defs>",
              f'<pattern id="rayado" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
              f'<rect width="6" height="6" fill="{TINTE}"/><line x1="0" y1="0" x2="0" y2="6" stroke="{ACENTO}" stroke-width="1.2" opacity="0.55"/></pattern>']
    for i, (cx, cy) in enumerate(_CENTROS[n]):
        partes.append(f'<clipPath id="dentro{i}"><circle cx="{cx}" cy="{cy}" r="{_RADIO[n]}"/></clipPath>')
        partes.append(f'<mask id="fuera{i}"><rect width="{ancho}" height="{alto}" fill="white"/>'
                      f'<circle cx="{cx}" cy="{cy}" r="{_RADIO[n]}" fill="black"/></mask>')
    partes.append("</defs>")
    partes.append(f'<rect x="4" y="4" width="{ancho - 8}" height="{alto - 8}" fill="white" stroke="{TINTA}" stroke-width="1"/>')
    for region in regiones:
        if not region.get("seleccionada"):
            continue
        mascara = region["mascara"]
        figura = f'<rect width="{ancho}" height="{alto}" fill="url(#rayado)"/>'
        for i in range(n):
            if mascara & (1 << i):
                figura = f'<g clip-path="url(#dentro{i})">{figura}</g>'
            else:
                figura = f'<g mask="url(#fuera{i})">{figura}</g>'
        partes.append(figura)
    for i, (cx, cy) in enumerate(_CENTROS[n]):
        partes.append(f'<circle cx="{cx}" cy="{cy}" r="{_RADIO[n]}" fill="none" stroke="{TINTA}" stroke-width="1.3"/>')
        x, y = _ROTULOS[n][i]
        partes.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="15" font-weight="600" fill="{TINTA}" {FUENTE}>{escape(str(nombres[i]))}</text>')
    partes.append(f'<text x="14" y="22" font-size="13" font-style="italic" fill="{TENUE}" {FUENTE}>{escape(str(universo or "U"))}</text>')
    for region in regiones:
        texto = contenido(region)
        if not texto:
            continue
        x, y = _ANCLAS[n].get(region["mascara"], (52, 40))
        partes.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="11" fill="{TINTA}" {FUENTE}>{escape(texto)}</text>')
    partes.append("</svg>")
    return "\n".join(partes)


# ---- Recta real ----

def recta(filas):
    """``filas``: (rótulo, tramos guardados con x1/x2 en 0–100, extremos y cierres)."""
    ancho, fila_alto, izq, der = 560, 46, 70, 16
    alto = fila_alto * len(filas) + 12
    sx = lambda x: izq + float(x) / 100 * (ancho - izq - der)  # noqa: E731
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}">']
    for i, (rotulo, tramos, resaltar) in enumerate(filas):
        y = 22 + i * fila_alto
        color = ACENTO if resaltar else TINTA
        partes.append(f'<text x="{izq - 12}" y="{y + 4}" text-anchor="end" font-size="12" font-weight="{600 if resaltar else 400}" fill="{TINTA}" {FUENTE}>{escape(rotulo)}</text>')
        partes.append(f'<line x1="{izq}" y1="{y}" x2="{ancho - der}" y2="{y}" stroke="{TENUE}" stroke-width="0.8"/>')
        partes.append(f'<path d="M{ancho - der} {y} l-6 -3.5 v7 z" fill="{TENUE}"/>')
        for tramo in tramos:
            x1, x2 = sx(tramo["x1"]), sx(tramo["x2"])
            partes.append(f'<line x1="{x1:.2f}" y1="{y}" x2="{x2:.2f}" y2="{y}" stroke="{color}" stroke-width="3.2"/>')
            for x, valor, cerrado in ((x1, tramo.get("inferior"), tramo.get("cerrado_inferior")),
                                      (x2, tramo.get("superior"), tramo.get("cerrado_superior"))):
                if valor is None:
                    continue
                relleno = color if cerrado else "white"
                partes.append(f'<circle cx="{x:.2f}" cy="{y}" r="4" fill="{relleno}" stroke="{color}" stroke-width="1.4"/>')
                partes.append(f'<text x="{x:.2f}" y="{y + 17}" text-anchor="middle" font-size="10" fill="{TENUE}" {FUENTE}>{escape(str(valor).replace("-", "−"))}</text>')
    partes.append("</svg>")
    return "\n".join(partes)
