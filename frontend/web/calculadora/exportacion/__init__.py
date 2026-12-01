"""Exportación a PDF del cuaderno de resoluciones (docs/exportacion.md).

Capas, de los datos al archivo: ``fuente`` (árbol del documento y lectura histórica), ``modelo`` y
``presentadores`` (bloques editoriales neutrales, sin motor), ``escritura`` (fuente Typst con los datos
del usuario como literales), ``motor`` (el compilador Typst fijado, en un proceso aparte) y
``trabajos`` (caché, cancelación y temporales). Nada aquí recalcula una resolución.
"""
