"""Qué entra en el documento y en qué orden: proyecto, selección del cuaderno o una resolución.

Un proyecto se lee con ``organizacion.documento`` (el mismo árbol que el índice del borrador: inclusión
efectiva, preferencia «solo con resoluciones» y orden guardado). Una selección o una resolución suelta
forman un árbol sin secciones con el mismo formato, así que los tres alcances comparten modelo,
plantilla y motor. Cada resolución se lee con ``servicio.leer``: sin recalcular y con un estado
explícito (abierta, antiguo, futuro, dañado, sin herramienta o inexistente).
"""

from datetime import datetime

from .. import catalogo
from ..resoluciones import organizacion
from ..resoluciones.almacen import almacen
from ..resoluciones.servicio import leer


class SinContenido(LookupError):
    """El proyecto o la selección pedidos no existen."""


def _leida(cuaderno, referencia):
    encontrado = cuaderno.obtener(referencia["id"])
    if encontrado is None:
        estado, doc, datos = "inexistente", None, None
    else:
        estado, doc, datos = leer(*encontrado)
    herramienta = catalogo.herramienta_por_id(referencia["herramienta"])
    fecha = organizacion.fecha(referencia["creado"])
    return referencia | {"estado_lectura": estado, "documento": doc, "datos": datos,
                         "herramienta_nombre": herramienta.nombre if herramienta else referencia["herramienta"],
                         "fecha_texto": fecha.strftime("%d/%m/%Y") if fecha else ""}


def proyecto(identificador):
    """El proyecto como lo muestra el índice del borrador, con cada resolución leída."""
    cuaderno = almacen()
    datos = next((p for p in cuaderno.proyectos() if p["id"] == identificador), None)
    if datos is None:
        raise SinContenido("No existe ese proyecto.")
    grupos = organizacion.documento(datos, cuaderno.ejercicios(identificador), cuaderno.secciones(identificador),
                                    cuaderno.referencias(proyecto=identificador))
    for grupo in grupos:
        for ejercicio in grupo["ejercicios"]:
            ejercicio["resoluciones"] = [_leida(cuaderno, r) for r in ejercicio["resoluciones"]]
    return {"alcance": "proyecto", "id": identificador, "titulo": datos["nombre"], "grupos": grupos}


def seleccion(identificadores):
    """Resoluciones sueltas o marcadas en el cuaderno, en el orden del cuaderno (lo usado más reciente
    primero). Cada una lleva el ejercicio donde se usa por primera vez, si tiene alguno."""
    cuaderno = almacen()
    pedidas = set(identificadores)
    fichas = [f for f in cuaderno.listar() if f["id"] in pedidas]
    if not fichas:
        raise SinContenido("No hay resoluciones que exportar.")
    referencias = {}
    for r in cuaderno.referencias(resoluciones=[f["id"] for f in fichas]):
        referencias.setdefault(r["id"], r)
    ejercicios = {e["id"]: e for e in cuaderno.ejercicios()} if referencias else {}
    filas = []
    for ficha in fichas:
        lugar = ejercicios.get(referencias.get(ficha["id"], {}).get("ejercicio"))
        resolucion = _leida(cuaderno, ficha)
        if lugar:
            filas.append({"numero": lugar.get("numero"), "nombre": lugar.get("nombre"), "enunciado": lugar.get("enunciado"),
                          "resoluciones": [resolucion]})
        else:
            # Sin ejercicio, la resolución no lleva un encabezado inventado: solo su propio rótulo.
            filas.append({"numero": None, "nombre": "", "enunciado": "", "sin_encabezado": True, "resoluciones": [resolucion]})
    titulo = fichas[0]["nombre"] if len(fichas) == 1 else f"{len(fichas)} resoluciones"
    return {"alcance": "seleccion", "ids": [f["id"] for f in fichas], "titulo": titulo,
            "grupos": [{"seccion": None, "ejercicios": filas}]}


def resolucion(identificador):
    return seleccion([identificador]) | {"alcance": "resolucion"}


def hoy():
    return datetime.now().strftime("%d/%m/%Y")
