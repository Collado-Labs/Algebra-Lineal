# Exportar a PDF

[Índice de documentación](README.md) · [Portada](../README.md)

PyGebra compone un PDF con lo que ya está guardado en el
[cuaderno de resoluciones](resoluciones.md): un proyecto entero (con el orden y la
selección de su borrador), varias resoluciones marcadas o una sola. **No vuelve a
calcular nada**: usa la entrada, el resultado, los pasos y las muestras de gráfica que
cada herramienta guardó. Funciona sin Internet; el compilador y las fuentes viajan con
la aplicación.

## Exportar

Se llega a **Exportar PDF** desde cuatro sitios:

- el borrador de un proyecto («Exportar PDF…», junto a su índice: el PDF usa exactamente
  ese índice);
- la barra de selección del cuaderno («Exportar PDF…» con las resoluciones marcadas);
- el menú **Más** de una resolución;
- el aviso que aparece en una herramienta al guardar su resultado.

La página deja a la vista solo lo esencial:

| Opción | Qué decide |
| --- | --- |
| **Título** | Portada, cabecera y nombre propuesto del archivo. Por defecto, el del proyecto. |
| **Detalle** | *Completo*, *Esencial* o *Respuestas* (ver [contenido](#qué-contiene-el-documento)). |
| **Más opciones** (plegado) | Autor, institución o curso, diseño (*Editorial* o *Compacto*), papel (*Carta* o *A4*) y qué partes incluir: portada, índice y gráficas. Su resumen («Editorial · Carta») dice qué hay dentro sin abrirlo. |

Una resolución suelta propone un documento sin portada ni índice. El autor y la
institución se recuerdan mientras la app sigue abierta; no se escriben en disco.

### Vista previa

La vista previa **es el PDF real**, mostrado por el visor del sistema (WebView2 o el
navegador), que carga las páginas a medida que se recorren. Cada cambio de opciones
recompone el documento en segundo plano; la vista anterior queda atenuada hasta que el
nuevo está listo, y entonces se sustituye. Si se encadenan varios cambios, solo cuenta
el último: las composiciones que ya no corresponden se cancelan.

**Cancelar** termina el proceso que compone y borra sus archivos. Si ya había una vista
previa, sigue visible marcada «de las opciones anteriores» y *Guardar* y *Descargar*
quedan desactivados: nunca se guarda un documento distinto del que se ve.

Sobre el visor, **Antes de guardar** resume lo que el documento señala en su lugar: un
método que no declaró convergencia, una resolución ilegible o de otra versión, un
ejercicio sin resoluciones o las advertencias que guardó una herramienta. Son avisos
para revisar, no errores de la exportación.

### Guardar

- **Escritorio:** «Guardar PDF…» abre el diálogo de Windows con el nombre propuesto. Se
  escriben los mismos bytes de la vista previa (a un temporal junto al destino y luego
  un reemplazo atómico: un fallo no deja un PDF a medias). Después, *Abrir* lo abre con
  la aplicación predeterminada y *Mostrar en la carpeta* lo señala en el Explorador.
  Cerrar el diálogo sin elegir no cambia nada.
- **Navegador:** «Descargar PDF» descarga ese mismo archivo.

Sin JavaScript, «Ver vista previa» vuelve a cargar la página con el PDF compuesto.

## Qué contiene el documento

| Detalle | Contenido |
| --- | --- |
| **Completo** | Todo lo guardado: planteamiento, cada operación con su matriz, tablas de iteraciones completas, desarrollos, verificaciones, gráficas y resultado. En *Editorial*, cada sección empieza página. |
| **Esencial** | Planteamiento, operaciones, primeras y últimas iteraciones (con la cuenta de las omitidas) y resultado. |
| **Respuestas** | Planteamiento y resultado de cada ejercicio. |

El documento sigue el árbol del borrador: secciones → ejercicios con número, título y
enunciado → resoluciones incluidas. Portada, índice, numeración de páginas y marcadores
del PDF (secciones y ejercicios) se generan solos.

- **Editorial:** pensado para leer e imprimir. Libertinus Serif y Libertinus Math para
  el texto y la matemática, Source Sans 3 para la estructura; márgenes amplios, portada
  e índice en página propia. El verde de PyGebra marca solo estructura y resultados;
  cada estado se distingue también sin color (rótulo, grosor y trazo).
- **Compacto:** para entregar o repasar con menos papel. Márgenes menores, secciones
  seguidas y pasos de eliminación en más columnas cuando caben.

### Fidelidad matemática

- Fracciones, radicales, matrices, vectores, sistemas, conjuntos y números en otras
  bases se escriben como matemática, con la notación de la app (`x₁, x₂, …`, `a₁₂`,
  `↔` para intercambios de filas).
- Los métodos numéricos muestran lo que el motor registró: tabla de iteraciones,
  criterio de parada y su medida, y el mensaje guardado. Cumplir la tolerancia **no** se
  presenta como garantía de que exista una raíz o de que el método converja: la
  aproximación se da como resultado, con el mensaje del motor, solo si la resolución
  guardada declaró convergencia (`convergio`); si no, el documento lo avisa y muestra la
  última aproximación registrada como tal («no es una raíz confirmada»). En la gráfica,
  el punto final se rotula «aproximación final», no «raíz».
- Las advertencias que una herramienta guarde con su resultado (claves `advertencias` o
  `advertencia`, en el resultado o en cada método o fila) aparecen tal cual en su lugar
  y en *Antes de guardar*. Es el contrato para que un motor informe al PDF de dominios,
  cotas o convergencia sin que el exportador conozca el algoritmo.
- Una resolución que no se puede leer, guardada por una versión posterior, de un formato
  que esta versión no sabe mostrar, o cuya herramienta ya no existe, deja un aviso en su
  lugar; el resto del documento sigue completo. Las resoluciones antiguas se leen con los
  mismos adaptadores con los que se reabren en su herramienta; nada se recalcula ni se
  reescribe en el cuaderno.

### Contenido ancho

Nada se recorta. Antes de componer, el modelo estima el ancho de cada pieza:

- las matrices anchas se parten en tramos de columnas rotulados («Columnas 1 a 6 de
  12»), y la barra de una aumentada queda en el tramo que la contiene;
- las fórmulas largas se apilan en varias líneas alineadas en su relación;
- las tablas de iteraciones con muchas incógnitas se dividen en tablas consecutivas que
  repiten la columna `n`;
- los pasos de eliminación caben en una, dos o más columnas según su ancho.

Si una pieza sigue sin caber, la plantilla la reduce midiendo su ancho real, nunca por
debajo del 78 % del tamaño de texto. Lo que aun así desbordara queda marcado en el PDF
con `<desborde>`, que las pruebas consultan con `typst query`; en los casos límite de las
pruebas no hay ninguno.

## Arquitectura

```text
página Exportar ── POST componer ──► servicio.preparar(árbol, opciones)
                                        │ fuente: proyecto / selección / resolución (servicio.leer del cuaderno)
                                        │ modelo + presentadores: bloques editoriales neutros
                                        │ escritura: documento.typ (datos como cadenas) + SVG de gráficas
                                        ▼
                                   trabajos.iniciar ── proceso aparte: typst compile ──► documento.pdf
                                        ▲                                              │
            GET estado / documento.pdf ─┘    guardar (diálogo nativo) · abrir · carpeta ◄┘
```

Todo vive en `frontend/web/calculadora/exportacion/`:

| Módulo | Responsabilidad |
| --- | --- |
| `fuente.py` | Lee el árbol del borrador (`organizacion.documento`), una selección o una resolución, con `resoluciones.servicio.leer`: el mismo estado de lectura (abierta, antigua, futura, dañada, sin herramienta) con que se reabre. |
| `modelo.py` | Bloques editoriales neutros (párrafo, fórmula, sistema, matriz, tabla, pasos, gráfica, resultado, aviso), niveles de detalle, anchos estimados, partición de matrices y tablas, avisos y advertencias guardadas. |
| `presentadores/` | Uno por herramienta registrada: las 15 rutas del cuaderno (`PRESENTADORES`). Traducen `datos` y `documento` guardados a bloques; no importan motores matemáticos. Una prueba exige paridad con `resoluciones.registro.ADAPTADORES`. |
| `matematica.py` | Nodos matemáticos (fracciones, raíces, subíndices, matrices, conjuntos) desde la notación guardada. |
| `graficas.py` | SVG vectoriales de raíces, recta real y Venn desde las muestras guardadas. |
| `escritura.py` | Escribe `documento.typ`: importa la plantilla y le pasa los textos del usuario como literales de cadena escapados, nunca como marcado. |
| `recursos/plantilla.typ` | Diseño Editorial y Compacto, ajuste de contenido ancho, marcas `<desborde>`/`<escalado>`. |
| `motor.py` | Versión fijada de Typst, línea de órdenes aislada, compilación cancelable, pico de memoria del proceso auxiliar y `typst query`. |
| `trabajos.py` | Trabajos por huella, canal por página, cancelación, guardado atómico y limpieza de temporales. |
| `servicio.py`, `escritorio.py` | Orquestación para las vistas y puente con pywebview (diálogo Guardar, abrir, mostrar en la carpeta). |

Las vistas están en `views_exportacion.py`, el formulario en `forms_exportacion.py`, la
página en `templates/calculadora/pages/exportar.html` y su comportamiento en
`static/calculadora/exportar.js`.

### Por qué Typst, y por qué su CLI

Typst compone en milisegundos, con matemática de calidad editorial, PDF con marcadores y
fuentes incrustadas, en un único ejecutable sin dependencias. Se usa **el ejecutable
oficial como proceso aparte**, no un binding de Python: es un solo archivo verificable por
SHA-256; cancelar es terminar el proceso; su memoria vuelve al sistema al acabar (el
proceso principal no la acumula entre exportaciones); y un fallo del compilador no puede
tumbar la app. Las alternativas evaluadas (LaTeX/Tectonic, imprimir HTML con
WebView2/Chromium, `typst-py`) y sus mediciones están en el informe de la investigación
previa a la versión 0.21.0.

### Trabajos, vista previa y temporales

- **Huella:** SHA-256 de la versión del motor, la plantilla, el documento escrito y sus
  gráficas. Las mismas opciones sobre el mismo contenido reutilizan el PDF ya compuesto:
  volver a una opción anterior es inmediato.
- **Un canal por página:** iniciar una composición cancela la anterior de esa misma
  página si todavía no terminó.
- **Mismos bytes:** vista previa, descarga y *Guardar* sirven el mismo `documento.pdf`.
- **Temporales:** cada proceso usa `%TEMP%\PyGebra-exportar\<pid>\<huella>\`. Se conservan
  los últimos 6 documentos; los demás se borran. Al cerrar la app se borra la carpeta del
  proceso, y la primera exportación de una sesión retira las carpetas de otros procesos
  que llevan más de 6 horas sin cambios (lo que deja un cierre forzado).
- Typst se ejecuta con un límite de 180 s y sin ventana de consola.

### Seguridad

- Los textos del usuario (títulos, enunciados, nombres) llegan a Typst como **datos**:
  literales de cadena escapados. Ninguno se interpreta como marcado o código; las pruebas
  lo comprueban con contenido hostil (`#panic`, `#read("/etc/passwd")`, `#{…}`, `$`,
  `[`, `]`, `\`, `@`, `<a>`, `*`, comillas y saltos de línea).
- Typst ve solo la carpeta del trabajo (`--root`), solo las fuentes de PyGebra
  (`--ignore-system-fonts`, `--ignore-embedded-fonts`, `--font-path`), sin paquetes ni
  caché de paquetes, y sin las variables `TYPST_*` del sistema.
- El documento se sirve con `X-Frame-Options: SAMEORIGIN` solo para que lo enmarque la
  propia página; abrir y mostrar en la carpeta solo aceptan archivos guardados en esta
  sesión.

## Rendimiento y tamaño

Medido el 2026-11-29 en el equipo de desarrollo (Windows 11, 8 hilos) con
`scripts/ejemplos_exportacion.py --grande 3`; los detalles están en
[`ejemplos/exportacion/mediciones.json`](ejemplos/exportacion/mediciones.json).

| Documento | Páginas | Typst | Pico de Typst | Pico del proceso principal |
| --- | ---: | ---: | ---: | ---: |
| Guía, Editorial · Completo | 33 | 0,7 s | 122 MB | 76 MB |
| Guía, Editorial · Esencial | 18 | 0,3 s | 59 MB | 76 MB |
| Guía, Editorial · Respuestas | 11 | 0,2 s | 30 MB | 76 MB |
| Guía, Compacto · Completo | 23 | 0,9 s | 135 MB | 76 MB |
| Casos límite, Editorial · Completo | 46 | 0,8 s | 123 MB | 76 MB |
| Proyecto extenso (guía y casos límite ×3) | 216 | 2,6 s | 589 MB | 92 MB |

- El tiempo de Typst incluye arrancar el proceso. Preparar el documento en el proceso
  principal (leer el cuaderno, presentar y escribir) tarda menos de 0,3 s; 0,8 s el extenso.
- La memoria de Typst vuelve al sistema al terminar; el proceso principal (todo Python
  con Django) apenas cambia entre exportaciones. Typst necesita entre 2,5 y 4 MB por página
  completa. Las tablas largas se miden solo por su encabezado y sus celdas más anchas:
  medirlas enteras duplicaba tiempo y memoria (1214 MB en el documento extenso).
- El PDF lleva etiquetas de accesibilidad (PDF etiquetado), que ocupan la mayor parte de
  su tamaño: 1,2 MB las 33 páginas de la guía. Sin ellas serían unas cuatro veces menos,
  pero un lector de pantalla no podría seguir el documento.
- **Instalador:** de 34 588 343 bytes (v0.20.3 publicada) a 51 394 810 (+16,8 MB,
  +49 %). Instalada, la exportación ocupa 55,6 MB más: `typst.exe` 52,5 MB y plantilla,
  fuentes y licencias 3,1 MB.

## Distribución

| Componente | Versión | Licencia | Dónde |
| --- | --- | --- | --- |
| Typst CLI | 0.15.1 (`x86_64-pc-windows-msvc`), SHA-256 fijado en `scripts/obtener_typst.py` | Apache-2.0 (`LICENSE` y `NOTICE` junto al ejecutable) | `_internal/typst/` |
| Libertinus Serif y Math | 7.051 | SIL OFL 1.1 | `exportacion/recursos/fuentes/` |
| Source Sans 3 | 3.052R | SIL OFL 1.1 | `exportacion/recursos/fuentes/` |

El ejecutable **no está en el repositorio**: `scripts/obtener_typst.py` lo descarga de la
release oficial, comprueba su SHA-256 y lo deja en `build/typst/<versión>/<plataforma>/`.
Lo usan el desarrollo, CI y el build (`build_windows.ps1` lo ejecuta antes de
PyInstaller; `AlgebraLineal.spec` se detiene si falta). La app instalada nunca descarga
nada. No se añadió ninguna dependencia Python a `uv.lock`.

Para desarrollar:

```bash
uv run --locked python scripts/obtener_typst.py
uv run --locked python manage.py runserver
```

`PYGEBRA_TYPST` puede apuntar a otro ejecutable de la misma versión. Sin compilador, la
página Exportar dice cómo obtenerlo y el resto de la app funciona igual.

## Incorporar una herramienta

1. Su adaptador del cuaderno (`resoluciones/registro.py`) guarda lo necesario en `datos`.
2. Añade su presentador en `exportacion/presentadores/` y regístralo en `PRESENTADORES`
   con la misma ruta. Usa los bloques de `modelo.py` y los nodos de `matematica.py`; no
   importes el motor ni recalcules.
3. Si el motor tiene algo que advertir, que lo guarde en `advertencias`: el PDF lo
   mostrará sin más cambios.
4. Añade un caso a `tests/exportacion_casos.py` (original de la guía o sintético marcado
   `L…`) y comprueba que compone sin desbordes.

## Verificación

- `tests/test_exportacion.py`: estructura (paridad con el registro, plantilla, fuentes y
  licencias), notación matemática, composición de las 15 rutas en los tres niveles y los
  dos diseños, contenido hostil, casos límite sin desbordes, huella y reutilización,
  cancelación, guardado atómico, limpieza de temporales y vistas. Con
  `PYGEBRA_REQUIERE_TYPST=1` (CI) falla si falta el compilador en lugar de omitir.
- `tests/exportacion_browser.py`/`.js` (9 casos, en la selección de CI): accesos desde el
  borrador y la selección, composición automática con el PDF real, *Más opciones*
  plegado, recomposición al cambiar el detalle, cambios rápidos, cancelación, proyecto
  vacío y resolución suelta.
- `scripts/test_windows_distribution.ps1` exporta, desde la app instalada, la resolución
  recién guardada con el `typst.exe` empaquetado y compara los bytes descargados con el
  documento compuesto (en CI y, sin red, en Windows Sandbox).
- `scripts/ejemplos_exportacion.py` genera los PDF de revisión y `mediciones.json` con un
  cuaderno temporal: ejercicios de la guía con su enunciado original y casos sintéticos
  marcados como tales. Los de esta versión están en
  [ejemplos/exportacion](ejemplos/exportacion/README.md).
