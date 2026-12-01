"""Gráficas didácticas de los métodos de raíces, en SVG, con los datos guardados (docs/exportacion.md).

Cada método muestra su construcción, la que el motor registró en sus iteraciones:

- Bisección: el intervalo inicial y una escalera con los intervalos [a, b] de iteraciones representativas,
  su punto medio c y el intervalo certificado final.
- Regla falsa: la cuerda entre (a, f(a)) y (b, f(b)) del intervalo de cada iteración y su corte xr.
- Newton-Raphson: la tangente en (xₙ, f(xₙ)) con la pendiente f′(xₙ) registrada y su corte xₙ₊₁.
- Secante: la recta por las dos últimas aproximaciones (xₙ₋₁, xₙ), sin intervalo, y su corte xₙ₊₁.

Nada se vuelve a evaluar: la curva son las 801 muestras guardadas (los huecos, puntos fuera del dominio o
evaluaciones inconclusas, se respetan) y las construcciones salen de los puntos, ordenadas y pendientes
registrados. Si falta un dato, se dibuja menos y el pie lo dice. Cuando las iteraciones se concentran en
una zona pequeña del encuadre, se añade un detalle ampliado; lo que sale del encuadre se señala en el borde.
Todo se distingue también en gris: trazo continuo, discontinuo o punteado y formas de los marcadores.
"""

import math
from xml.sax.saxutils import escape

from .graficas import ACENTO, FUENTE, TENUE, TINTA, _marcas, _numero

ANCHO = 560
TAM_TEXTO, TAM_EJE, TAM_ROTULO = 13, 12, 12.5
_SUBINDICES = str.maketrans("0123456789+−-", "₀₁₂₃₄₅₆₇₈₉₊₋₋")
PUNTOS = {"biseccion": "c", "regla_falsa": "xr", "newton_raphson": "siguiente", "secante": "siguiente"}
ABIERTOS = ("newton_raphson", "secante")


def _finito(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)


_SUPER = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _corto(valor):
    """Tres cifras y potencia de diez con superíndice: 9.54·10⁻⁷ (una etiqueta, no un dato de la tabla)."""
    if valor == 0 or 1e-3 <= abs(valor) < 1e5:
        return f"{valor:.4g}".replace("-", "−")
    mantisa, exponente = f"{valor:.2e}".split("e")
    return f"{mantisa}·10{str(int(exponente)).translate(_SUPER)}".replace("-", "−")


def _x(n):
    return "x" + str(n).translate(_SUBINDICES)


def representativas(total, maximo=4):
    """Índices de las iteraciones que se dibujan: las primeras, una intermedia y la última, en orden."""
    if total <= maximo:
        return list(range(total))
    elegidas = {0, 1, total - 1}
    if maximo > 3:
        elegidas.add(total // 2 if total > 4 else 2)
    return sorted(elegidas)


class Lienzo:
    """Un plano con ejes, recorte y conversión de coordenadas; acumula el SVG."""

    def __init__(self, xs, ys, alto=250, izq=58, der=14, arriba=14, abajo=34):
        self.x0, self.x1 = xs
        self.y0, self.y1 = ys
        self.ancho, self.alto = ANCHO, alto
        self.izq, self.der, self.arriba, self.abajo = izq, der, arriba, abajo
        self.partes, self.ocupadas = [], []

    def sx(self, x):
        return self.izq + (x - self.x0) / (self.x1 - self.x0) * (self.ancho - self.izq - self.der)

    def sy(self, y):
        return self.arriba + (self.y1 - y) / (self.y1 - self.y0) * (self.alto - self.arriba - self.abajo)

    @property
    def base(self):
        """La altura del eje horizontal y = 0 (o el borde inferior si 0 queda fuera)."""
        return self.sy(0) if self.y0 <= 0 <= self.y1 else self.alto - self.abajo

    def dentro_x(self, x):
        return self.x0 <= x <= self.x1

    def ejes(self, id_recorte):
        abajo = self.alto - self.abajo
        self.partes.append(f'<defs><clipPath id="{id_recorte}"><rect x="{self.izq}" y="{self.arriba}" '
                           f'width="{self.ancho - self.izq - self.der}" height="{abajo - self.arriba}"/></clipPath></defs>')
        for marca in _marcas(self.y0, self.y1, 5):
            y = self.sy(marca)
            self.partes.append(f'<line x1="{self.izq}" y1="{y:.2f}" x2="{self.ancho - self.der}" y2="{y:.2f}" stroke="#e4e4e4" stroke-width="0.6"/>')
            self.partes.append(f'<text x="{self.izq - 6}" y="{y + 4:.2f}" text-anchor="end" font-size="{TAM_EJE}" fill="{TENUE}" {FUENTE}>{_numero(marca)}</text>')
        for marca in _marcas(self.x0, self.x1, 6):
            x = self.sx(marca)
            self.partes.append(f'<line x1="{x:.2f}" y1="{abajo}" x2="{x:.2f}" y2="{abajo + 4}" stroke="{TINTA}" stroke-width="0.7"/>')
            self.partes.append(f'<text x="{x:.2f}" y="{abajo + 17}" text-anchor="middle" font-size="{TAM_EJE}" fill="{TENUE}" {FUENTE}>{_numero(marca)}</text>')
        self.partes.append(f'<rect x="{self.izq}" y="{self.arriba}" width="{self.ancho - self.izq - self.der}" height="{abajo - self.arriba}" '
                           f'fill="none" stroke="{TINTA}" stroke-width="0.7"/>')
        if self.y0 < 0 < self.y1:
            self.partes.append(f'<line x1="{self.izq}" y1="{self.sy(0):.2f}" x2="{self.ancho - self.der}" y2="{self.sy(0):.2f}" '
                               f'stroke="{TINTA}" stroke-width="0.9"/>')

    def curva(self, xs, ys):
        """Las muestras guardadas: un tramo por rama continua; se corta en huecos y en saltos que no caben.
        Devuelve las abscisas donde la curva sale por arriba o por abajo del encuadre."""
        rango = self.y1 - self.y0
        trazos, actual, fuera, previo = [], [], [], None
        for x, y in zip(xs, ys):
            if not (_finito(x) and self.dentro_x(x)):
                continue
            valido = _finito(y)
            salto = valido and previo is not None and abs(y - previo) > 3 * rango and (y > self.y1 or previo > self.y1 or
                                                                                      y < self.y0 or previo < self.y0)
            if not valido or salto:
                if len(actual) > 1:
                    trazos.append(actual)
                actual = []
            if valido:
                if (y > self.y1 or y < self.y0) and not (actual and (actual[-1][2] > self.y1 or actual[-1][2] < self.y0)):
                    fuera.append((x, 1 if y > self.y1 else -1))
                actual.append((self.sx(x), self.sy(max(min(y, self.y1 + 2 * rango), self.y0 - 2 * rango)), y))
            previo = y if valido else None
        if len(actual) > 1:
            trazos.append(actual)
        for trazo in trazos:
            # Puntos a menos de 0,75 px del anterior no cambian el dibujo y ensucian el rasterizado.
            simplificado = [trazo[0]]
            for punto in trazo[1:-1]:
                if abs(punto[0] - simplificado[-1][0]) >= 0.75 or abs(punto[1] - simplificado[-1][1]) >= 0.75:
                    simplificado.append(punto)
            simplificado.append(trazo[-1])
            puntos = " ".join(f"{x:.2f},{y:.2f}" for x, y, _ in simplificado)
            self.partes.append(f'<polyline points="{puntos}" fill="none" stroke="{TINTA}" stroke-width="1.8" stroke-linejoin="round"/>')
        return fuera

    def flechas_fuera(self, fuera):
        """Triángulos en el borde donde la curva sale del encuadre: no se oculta lo que no cabe."""
        vistos = []
        for x, sentido in fuera:
            px = self.sx(x)
            if any(abs(px - v) < 14 for v in vistos):
                continue
            vistos.append(px)
            if sentido > 0:
                y = self.arriba
                self.partes.append(f'<path d="M{px:.2f} {y + 1:.2f} l-4.5 7 h9 z" fill="{TENUE}"/>')
            else:
                y = self.alto - self.abajo
                self.partes.append(f'<path d="M{px:.2f} {y - 1:.2f} l-4.5 -7 h9 z" fill="{TENUE}"/>')
        return bool(vistos)

    def banda(self, x1, x2):
        """La zona que se amplía en la gráfica siguiente: franja gris con bordes discontinuos."""
        xa, xb = self.sx(max(x1, self.x0)), self.sx(min(x2, self.x1))
        if xb - xa < 3:
            xa, xb = (xa + xb) / 2 - 1.5, (xa + xb) / 2 + 1.5
        abajo = self.alto - self.abajo
        self.partes.append(f'<rect x="{xa:.2f}" y="{self.arriba}" width="{xb - xa:.2f}" height="{abajo - self.arriba}" fill="#ececec"/>')
        for x in (xa, xb):
            self.partes.append(f'<line x1="{x:.2f}" y1="{self.arriba}" x2="{x:.2f}" y2="{abajo}" stroke="{TENUE}" stroke-width="0.8" stroke-dasharray="3 2"/>')

    def linea(self, x1, y1, x2, y2, color=ACENTO, ancho=1.2, guiones="6 3"):
        estilo = f' stroke-dasharray="{guiones}"' if guiones else ""
        self.partes.append(f'<line x1="{self.sx(x1):.2f}" y1="{self.sy(y1):.2f}" x2="{self.sx(x2):.2f}" y2="{self.sy(y2):.2f}" '
                           f'stroke="{color}" stroke-width="{ancho}"{estilo}/>')

    def guia(self, x, y):
        """Del eje a la curva: el punto de la curva que usa la iteración siguiente."""
        if _finito(y):
            self.partes.append(f'<line x1="{self.sx(x):.2f}" y1="{self.base:.2f}" x2="{self.sx(x):.2f}" y2="{self.sy(y):.2f}" '
                               f'stroke="{TENUE}" stroke-width="0.9" stroke-dasharray="1.5 2.5"/>')

    def punto_curva(self, x, y):
        if _finito(y):
            self.partes.append(f'<circle cx="{self.sx(x):.2f}" cy="{self.sy(y):.2f}" r="2.6" fill="white" stroke="{TINTA}" stroke-width="1.1"/>')

    def punto_eje(self, x, rotulo=None, arriba=True):
        """Una aproximación sobre el eje: punto lleno; el rótulo se omite si chocaría con otro."""
        px, py = self.sx(x), self.base
        self.partes.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2.8" fill="{ACENTO}"/>')
        if rotulo and not any(abs(px - o) < 7 * len(rotulo) + 6 for o in self.ocupadas):
            self.ocupadas.append(px)
            dy = -8 if arriba else 18
            self.partes.append(f'<text x="{px:.2f}" y="{py + dy:.2f}" text-anchor="middle" font-size="{TAM_ROTULO}" '
                               f'fill="{ACENTO}" {FUENTE}>{escape(rotulo)}</text>')

    def final(self, x, verificado=False):
        px, py = self.sx(x), self.base
        if verificado:
            self.partes.append(f'<path d="M{px:.2f} {py - 6:.2f} l6 6 l-6 6 l-6 -6 z" fill="{TINTA}"/>')
        else:
            self.partes.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5" fill="none" stroke="{TINTA}" stroke-width="1.8"/>')

    def intervalo_eje(self, a, b, etiqueta=None):
        """Un intervalo sobre el eje: barra gruesa con topes (si es diminuto, dos topes que lo encierran)."""
        xa, xb, y = self.sx(a), self.sx(b), self.base
        if xb - xa < 6:
            medio = (xa + xb) / 2
            xa, xb = medio - 5, medio + 5
        self.partes.append(f'<line x1="{xa:.2f}" y1="{y:.2f}" x2="{xb:.2f}" y2="{y:.2f}" stroke="{ACENTO}" stroke-width="4" opacity="0.55"/>')
        for x in (xa, xb):
            self.partes.append(f'<line x1="{x:.2f}" y1="{y - 6:.2f}" x2="{x:.2f}" y2="{y + 6:.2f}" stroke="{ACENTO}" stroke-width="1.6"/>')

    def extremos(self, a, b):
        for x, nombre in ((a, "a"), (b, "b")):
            if self.dentro_x(x):
                px = self.sx(x)
                self.partes.append(f'<line x1="{px:.2f}" y1="{self.arriba}" x2="{px:.2f}" y2="{self.alto - self.abajo}" '
                                   f'stroke="{TENUE}" stroke-width="0.9" stroke-dasharray="4 3"/>')
                ancla = "start" if x == a else "end"
                dx = 4 if x == a else -4
                self.partes.append(f'<text x="{px + dx:.2f}" y="{self.arriba + 14}" text-anchor="{ancla}" font-size="{TAM_ROTULO}" '
                                   f'font-style="italic" fill="{TENUE}" {FUENTE}>{nombre}</text>')

    def fuera_x(self, x, rotulo):
        """Una aproximación fuera del encuadre horizontal: flecha en el borde con su nombre."""
        izquierda = x < self.x0
        px = self.izq + 2 if izquierda else self.ancho - self.der - 2
        y = self.base
        d = f"M{px:.2f} {y:.2f} l8 -5 v10 z" if izquierda else f"M{px:.2f} {y:.2f} l-8 -5 v10 z"
        self.partes.append(f'<path d="{d}" fill="{ACENTO}"/>')
        self.partes.append(f'<text x="{px + (12 if izquierda else -12):.2f}" y="{y - 8:.2f}" text-anchor="{"start" if izquierda else "end"}" '
                           f'font-size="{TAM_ROTULO}" fill="{ACENTO}" {FUENTE}>{escape(rotulo)} fuera</text>')


def _leyenda(elementos, ancho_util, y_inicial):
    """Una leyenda en filas bajo la gráfica: nunca tapa la curva. Devuelve (svg, altura usada)."""
    partes, x, y = [], 58, y_inicial
    for tipo, texto in elementos:
        largo = 30 + 6.4 * len(texto)
        if x + largo > ancho_util and x > 58:
            x, y = 58, y + 20
        cy = y - 4
        if tipo == "curva":
            partes.append(f'<line x1="{x}" y1="{cy}" x2="{x + 18}" y2="{cy}" stroke="{TINTA}" stroke-width="1.8"/>')
        elif tipo == "construccion":
            partes.append(f'<line x1="{x}" y1="{cy}" x2="{x + 18}" y2="{cy}" stroke="{ACENTO}" stroke-width="1.2" stroke-dasharray="6 3"/>')
        elif tipo == "aproximacion":
            partes.append(f'<circle cx="{x + 9}" cy="{cy}" r="2.8" fill="{ACENTO}"/>')
        elif tipo == "final":
            partes.append(f'<circle cx="{x + 9}" cy="{cy}" r="5" fill="none" stroke="{TINTA}" stroke-width="1.8"/>')
        elif tipo == "cero":
            partes.append(f'<path d="M{x + 9} {cy - 6} l6 6 l-6 6 l-6 -6 z" fill="{TINTA}"/>')
        elif tipo == "intervalo":
            partes.append(f'<line x1="{x}" y1="{cy}" x2="{x + 18}" y2="{cy}" stroke="{ACENTO}" stroke-width="4" opacity="0.55"/>')
            partes += [f'<line x1="{px}" y1="{cy - 6}" x2="{px}" y2="{cy + 6}" stroke="{ACENTO}" stroke-width="1.6"/>' for px in (x, x + 18)]
        elif tipo == "guia":
            partes.append(f'<line x1="{x + 9}" y1="{cy - 7}" x2="{x + 9}" y2="{cy + 5}" stroke="{TENUE}" stroke-width="0.9" stroke-dasharray="1.5 2.5"/>')
        elif tipo == "zona":
            partes.append(f'<rect x="{x + 3}" y="{cy - 6}" width="12" height="12" fill="#ececec" stroke="{TENUE}" stroke-width="0.8" stroke-dasharray="3 2"/>')
        elif tipo == "fuera":
            partes.append(f'<path d="M{x + 9} {cy - 5} l-4.5 7 h9 z" fill="{TENUE}"/>')
        partes.append(f'<text x="{x + 24}" y="{y}" font-size="{TAM_TEXTO}" fill="{TINTA}" {FUENTE}>{escape(texto)}</text>')
        x += largo + 10
    return "\n".join(partes), y - y_inicial + 20


def _encuadre_y(valores, extra=()):
    """Rango vertical: el grueso de las muestras (sin dejar que un polo aplaste la escala) y los puntos de la
    construcción, con el eje y = 0 siempre visible."""
    finitos = sorted(v for v in valores if _finito(v))
    if finitos:
        bajo, alto = finitos[int(0.08 * (len(finitos) - 1))], finitos[int(0.92 * (len(finitos) - 1))]
        # Sin polos, la curva entera cabe: el recorte robusto solo actúa si unos pocos valores enormes
        # (cerca de una singularidad) aplastarían todo lo demás.
        if finitos[-1] - finitos[0] <= 3 * ((alto - bajo) or 1.0):
            bajo, alto = finitos[0], finitos[-1]
    else:
        bajo, alto = -1.0, 1.0
    for v in extra:
        if _finito(v):
            bajo, alto = min(bajo, v), max(alto, v)
    bajo, alto = min(bajo, 0.0), max(alto, 0.0)
    if alto == bajo:
        alto, bajo = alto + 1, bajo - 1
    margen = 0.1 * (alto - bajo)
    return bajo - margen, alto + margen


def _svg(lienzo, extra_alto, cuerpo_extra=""):
    alto = lienzo.alto + extra_alto
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ANCHO} {alto:.0f}" width="{ANCHO}" height="{alto:.0f}">',
                      *lienzo.partes, cuerpo_extra, "</svg>"])


# ---- Construcciones por método ----

def _construir(lienzo, metodo, filas, indices, r):
    """Dibuja la construcción de las iteraciones elegidas. Devuelve los elementos de la leyenda que usó."""
    usados = set()
    for orden, i in enumerate(indices):
        f = filas[i]
        n = f.get("i", i + 1)
        if metodo == "regla_falsa" and all(_finito(f.get(k)) for k in ("a", "b", "fa", "fb", "xr")):
            lienzo.linea(f["a"], f["fa"], f["b"], f["fb"])
            lienzo.punto_curva(f["a"], f["fa"]), lienzo.punto_curva(f["b"], f["fb"])
            lienzo.guia(f["xr"], f.get("fxr"))
            usados |= {"construccion", "guia"}
        elif metodo == "newton_raphson" and all(_finito(f.get(k)) for k in ("xn", "fxn", "siguiente")):
            lienzo.punto_curva(f["xn"], f["fxn"])
            lienzo.linea(f["xn"], f["fxn"], f["siguiente"], 0)
            lienzo.guia(f["siguiente"], f.get("fsiguiente"))
            usados |= {"construccion", "guia"}
        elif metodo == "secante" and all(_finito(f.get(k)) for k in ("anterior", "fanterior", "actual", "factual", "siguiente")):
            # La recta pasa por los dos puntos y sigue hasta su corte con el eje: se dibuja de punta a punta.
            xs = [f["anterior"], f["actual"], f["siguiente"]]
            pendiente = (f["factual"] - f["fanterior"]) / (f["actual"] - f["anterior"]) if f["actual"] != f["anterior"] else None
            if pendiente is not None:
                recta = lambda x: f["factual"] + pendiente * (x - f["actual"])  # noqa: E731
                lienzo.linea(min(xs), recta(min(xs)), max(xs), recta(max(xs)))
            lienzo.punto_curva(f["anterior"], f["fanterior"]), lienzo.punto_curva(f["actual"], f["factual"])
            lienzo.guia(f["siguiente"], f.get("fsiguiente"))
            usados |= {"construccion", "guia"}
        punto = f.get(PUNTOS[metodo])
        if _finito(punto):
            # Newton: la fila n da xₙ₊₁ desde xₙ (x₀ es el inicial); Secante: la fila n da xₙ₊₁ desde xₙ₋₁ y xₙ (x₀, x₁).
            nombre = _x(n) if metodo == "newton_raphson" else _x(n + 1) if metodo == "secante" else str(n)
            rotulo = nombre if orden < 3 or i == indices[-1] else None
            if lienzo.dentro_x(punto):
                lienzo.punto_eje(punto, rotulo)
            elif rotulo:
                lienzo.fuera_x(punto, rotulo)
            usados.add("aproximacion")
    # Los puntos iniciales se rotulan bajo el eje (no compiten con los de las iteraciones) y se unen a la curva.
    iniciales = {"newton_raphson": (("xn", "fxn"),), "secante": (("anterior", "fanterior"), ("actual", "factual"))}
    if filas and metodo in iniciales:
        for k, (campo, ordenada) in enumerate(iniciales[metodo]):
            x0 = filas[0].get(campo)
            if _finito(x0) and lienzo.dentro_x(x0):
                lienzo.guia(x0, filas[0].get(ordenada))
                lienzo.punto_eje(x0, _x(k), arriba=False)
    return usados


def _escalera(lienzo, filas, indices, y_inicial):
    """Bisección: un renglón por iteración elegida con [a, b] y su punto medio c, en la escala del eje x."""
    partes, y = [], y_inicial
    partes.append(f'<text x="{lienzo.izq - 6}" y="{y - 10}" text-anchor="end" font-size="{TAM_EJE}" fill="{TENUE}" {FUENTE}>n</text>')
    for i in indices:
        f = filas[i]
        if not all(_finito(f.get(k)) for k in ("a", "b", "c")):
            continue
        xa, xb, xc = lienzo.sx(f["a"]), lienzo.sx(f["b"]), lienzo.sx(f["c"])
        partes.append(f'<text x="{lienzo.izq - 6}" y="{y + 4}" text-anchor="end" font-size="{TAM_EJE}" fill="{TINTA}" {FUENTE}>{f.get("i", i + 1)}</text>')
        if xb - xa >= 4:
            partes.append(f'<line x1="{xa:.2f}" y1="{y}" x2="{xb:.2f}" y2="{y}" stroke="{TINTA}" stroke-width="1.6"/>')
            partes += [f'<line x1="{x:.2f}" y1="{y - 5}" x2="{x:.2f}" y2="{y + 5}" stroke="{TINTA}" stroke-width="1.2"/>' for x in (xa, xb)]
            partes.append(f'<circle cx="{xc:.2f}" cy="{y}" r="2.8" fill="{ACENTO}"/>')
        else:
            longitud = f["b"] - f["a"]
            partes.append(f'<path d="M{xc - 7:.2f} {y - 5} h-3 v10 h3 M{xc + 7:.2f} {y - 5} h3 v10 h-3" fill="none" stroke="{TINTA}" stroke-width="1.2"/>')
            partes.append(f'<circle cx="{xc:.2f}" cy="{y}" r="2.8" fill="{ACENTO}"/>')
            partes.append(f'<text x="{xc + 16:.2f}" y="{y + 4}" font-size="{TAM_EJE}" fill="{TENUE}" {FUENTE}>b − a = {escape(_corto(longitud))}</text>')
        y += 18
    return "\n".join(partes), y - y_inicial


def _estado_final(r):
    """(aproximación final, ¿cero verificado?, intervalo certificado o None) según el motor."""
    clave = "c" if "c" in r else "xr" if "xr" in r else "x"
    valor = r.get(clave)
    verificado = r.get("evidencia_raiz") == "cero_verificado"
    intervalo = r.get("intervalo_certificado") if r.get("evidencia_raiz") == "continuidad_y_signos" else None
    return (valor if _finito(valor) else None), verificado, intervalo


def _textos(metodo, filas, indices, historico, r, huecos, fuera, detalle=False, zona=False):
    numeros = ", ".join(str(filas[i].get("i", i + 1)) for i in indices)
    construccion = {
        "biseccion": "Bisección: cada iteración parte [a, b] en su punto medio c y conserva la mitad donde f cambia de signo. "
                     "Debajo, los intervalos de las iteraciones " + numeros + ".",
        "regla_falsa": "Regla falsa: la cuerda que une (a, f(a)) y (b, f(b)) del intervalo actual corta el eje en xr; "
                       "el intervalo siguiente conserva el cambio de signo. Cuerdas de las iteraciones " + numeros + ".",
        "newton_raphson": "Newton-Raphson: la tangente en (xₙ, f(xₙ)), con la pendiente f′(xₙ) registrada, corta el eje en "
                          "xₙ₊₁. Tangentes de las iteraciones " + numeros + ".",
        "secante": "Secante: la recta por las dos últimas aproximaciones (xₙ₋₁ y xₙ, sin exigir un cambio de signo) corta el "
                   "eje en xₙ₊₁. Rectas de las iteraciones " + numeros + ".",
    }[metodo] if indices else ""
    valor, verificado, intervalo = _estado_final(r)
    if not filas and verificado:
        construccion = ("El extremo del intervalo inicial ya es un cero verificado: el método no necesitó iterar, "
                        "por eso no hay construcciones.")
    elif not filas:
        construccion = "No hay iteraciones registradas que dibujar."
    if historico:
        estado = "Construcción y muestras del cálculo histórico; su veredicto no se certifica con el motor actual."
    elif verificado:
        estado = "El rombo es un cero verificado (f = 0 comprobado)."
    elif intervalo:
        estado = "La barra marca el intervalo donde se certificó una raíz; el círculo, la aproximación final."
    elif valor is not None and r.get("clasificacion") in ("sin_convergencia", "no_aplicable"):
        estado = "El círculo es la última aproximación válida registrada; el método no convergió."
    elif valor is not None:
        estado = ("El círculo es la aproximación final: no se certificó que haya una raíz allí."
                  if r.get("evidencia_raiz") == "sin_certificar" else "El círculo es la última aproximación registrada.")
    else:
        estado = ""
    extras = []
    if zona:
        extras.append("Las iteraciones ocupan la franja gris: sus construcciones se ven en la ampliación siguiente.")
    if detalle:
        extras.append("Ampliación de la franja gris; la curva es la de las muestras guardadas en ese tramo.")
    if fuera:
        extras.append("Los triángulos marcan dónde la curva sale del encuadre vertical.")
    if huecos:
        extras.append("Los huecos son puntos fuera del dominio o evaluaciones sin resultado.")
    return " ".join(t for t in (construccion, estado, *extras) if t)


def raices(metodo, grafica, r, historico=False):
    """Lista de (svg, pie): la vista general y, si hace falta, un detalle de la zona de las iteraciones."""
    filas = [f for f in (r.get("iteraciones") or []) if isinstance(f, dict)]
    if not (isinstance(grafica, dict) and grafica.get("x") and grafica.get("y") and grafica.get("intervalo")):
        return []
    xs, ys = grafica["x"], grafica["y"]
    a, b = (float(v) for v in grafica["intervalo"])
    if not (a < b) or not any(_finito(y) for y in ys):  # sin un punto evaluable no hay curva que mostrar
        return []
    indices = representativas(len(filas))
    valor, verificado, intervalo = _estado_final(r)
    huecos = any(not _finito(y) for y in ys)
    construidos = [v for i in indices for v in _ordenadas(metodo, filas[i])]
    ventana = _ventana_detalle(metodo, filas, xs, (a, b))
    salida = [_vista(metodo, filas, indices, r, xs, ys, (a, b), construidos, valor, verificado, intervalo, historico, huecos,
                     zona=ventana)]
    if ventana:
        salida.append(_vista(metodo, filas, indices, r, xs, ys, ventana, construidos, valor, verificado, intervalo, historico,
                             huecos, detalle=True))
    return salida


def _ordenadas(metodo, f):
    campos = {"biseccion": ("fa", "fb"), "regla_falsa": ("fa", "fb", "fxr"), "newton_raphson": ("fxn", "fsiguiente"),
              "secante": ("fanterior", "factual", "fsiguiente")}[metodo]
    return [f.get(c) for c in campos]


def _vista(metodo, filas, indices, r, xs, ys, xrango, construidos, valor, verificado, intervalo, historico, huecos, detalle=False,
          zona=None):
    """Una gráfica. Con ``zona``, la vista general marca la franja ampliada y deja las construcciones al detalle."""
    a, b = xrango
    visibles = [y for x, y in zip(xs, ys) if _finito(x) and a <= x <= b]
    # Las ordenadas de la construcción cuentan solo si son moderadas: un f(a) enorme no debe aplastar el resto.
    escala = _encuadre_y(visibles)
    moderadas = [v for v in construidos if _finito(v) and abs(v) <= 4 * (escala[1] - escala[0])]
    # Si un detalle ampliado sigue, la vista general solo da contexto: más baja, para no ocupar media página.
    lienzo = Lienzo((a, b), _encuadre_y(visibles, moderadas), alto=170 if zona else 250)
    lienzo.ejes(f"recorte-{metodo}-{'detalle' if detalle else 'general'}")
    if metodo in ("biseccion", "regla_falsa") and isinstance(r.get("inicial"), dict) and not detalle:
        lienzo.extremos(r["inicial"].get("a"), r["inicial"].get("b"))
    lienzo.partes.append(f'<g clip-path="url(#recorte-{metodo}-{"detalle" if detalle else "general"})">')
    if zona:
        lienzo.banda(*zona)
    fuera = lienzo.curva(xs, ys)
    usados = _construir(lienzo, metodo, filas, indices, r) if metodo != "biseccion" and not zona else set()
    if zona:
        usados.add("zona")
    if metodo == "biseccion":
        for i in indices:
            c = filas[i].get("c")
            if _finito(c) and lienzo.dentro_x(c):
                lienzo.punto_eje(c, str(filas[i].get("i", i + 1)))
                usados.add("aproximacion")
    if intervalo and not historico:
        lienzo.intervalo_eje(*intervalo)
        usados.add("intervalo")
    if valor is not None and lienzo.dentro_x(valor):
        lienzo.final(valor, verificado and not historico)
        usados.add("cero" if verificado and not historico else "final")
    lienzo.partes.append("</g>")
    hay_fuera = lienzo.flechas_fuera(fuera)
    extra, alto_extra = "", 0
    if metodo == "biseccion" and indices and not detalle:
        extra, alto_extra = _escalera(lienzo, filas, indices, lienzo.alto + 14)
        alto_extra += 10
    elementos = [("curva", "f(x), muestras guardadas")]
    nombres = {"construccion": {"regla_falsa": "cuerda de cada iteración", "newton_raphson": "tangente",
                                "secante": "recta secante"}.get(metodo, "construcción"),
               "guia": "nuevo punto de la curva", "aproximacion": {"biseccion": "punto medio c",
                                                                   "regla_falsa": "corte xr"}.get(metodo, "aproximaciones"),
               "intervalo": "intervalo certificado", "final": "aproximación final", "cero": "cero verificado"}
    nombres["zona"] = "zona ampliada en la gráfica siguiente"
    for clave in ("zona", "construccion", "guia", "aproximacion", "intervalo", "final", "cero"):
        if clave in usados:
            elementos.append((clave, nombres[clave]))
    if hay_fuera:
        elementos.append(("fuera", "sale del encuadre"))
    leyenda, alto_leyenda = _leyenda(elementos, ANCHO - 10, lienzo.alto + alto_extra + 22)
    svg = _svg(lienzo, alto_extra + alto_leyenda + 8, extra + "\n" + leyenda)
    return svg, _textos(metodo, filas, indices, historico, r, huecos, hay_fuera, detalle, zona=bool(zona))


def _ventana_detalle(metodo, filas, xs, xrango):
    """La ventana de un detalle ampliado, si las iteraciones de un método abierto ocupan una franja pequeña."""
    if metodo not in ABIERTOS or len(filas) < 2:
        return None
    a, b = xrango
    campo = "xn" if metodo == "newton_raphson" else "anterior"
    puntos = [f.get(campo) for f in filas] + [f.get(PUNTOS[metodo]) for f in filas]
    puntos = [x for x in puntos if _finito(x) and a <= x <= b]
    if len(puntos) < 2:
        return None
    izquierda, derecha = min(puntos), max(puntos)
    if derecha - izquierda > 0.12 * (b - a):
        return None
    paso = (b - a) / max(len(xs) - 1, 1)
    margen = max(0.35 * (derecha - izquierda), 4 * paso)
    return max(a, izquierda - margen), min(b, derecha + margen)
