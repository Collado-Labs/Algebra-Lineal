"""Une las capas: alcance + opciones → modelo → fuente Typst → trabajo (docs/exportacion.md)."""

from dataclasses import dataclass

from . import escritura, fuente, modelo, trabajos


@dataclass
class Preparado:
    fuente: str
    recursos: dict
    avisos: list
    titulo: str
    meta: dict


def arbol(alcance, identificador=None, ids=()):
    """El árbol de un alcance: «proyecto», «seleccion» o «resolucion». ``fuente.SinContenido`` si no hay nada."""
    if alcance == "proyecto":
        return fuente.proyecto(identificador)
    if alcance == "resolucion":
        return fuente.resolucion(identificador)
    return fuente.seleccion(ids)


def preparar(datos_arbol, opciones):
    """El documento listo para componer. No toca el cuaderno ni el disco."""
    documento = modelo.documento(datos_arbol, opciones)
    return Preparado(escritura.fuente(documento, opciones), documento["recursos"], documento["avisos"],
                     documento["meta"]["titulo"], documento["meta"])


def exportar(canal, datos_arbol, opciones):
    preparado = preparar(datos_arbol, opciones)
    return trabajos.iniciar(canal, preparado.fuente, preparado.recursos, preparado.titulo, preparado.avisos), preparado
