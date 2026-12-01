# PDF de muestra de la exportación

[Exportar a PDF](../../exportacion.md) · [Índice de documentación](../../README.md)

Documentos para revisar la presentación editorial. Los genera
`scripts/ejemplos_exportacion.py --destino docs/ejemplos/exportacion` con un cuaderno
temporal y resoluciones **calculadas por la app** en el momento (nada se escribió a mano),
con Typst 0.15.1. `mediciones.json` guarda tiempos, memoria, páginas y desbordes de cada
exportación.

| Archivo | Proyecto | Diseño · detalle · papel | Páginas |
| --- | --- | --- | --- |
| [editorial-completo-carta.pdf](editorial-completo-carta.pdf) | Banco de ejercicios | Editorial · Completo · Carta | 35 |
| [editorial-esencial-carta.pdf](editorial-esencial-carta.pdf) | Banco de ejercicios | Editorial · Esencial · Carta | 19 |
| [editorial-respuestas-carta.pdf](editorial-respuestas-carta.pdf) | Banco de ejercicios | Editorial · Respuestas · Carta | 12 |
| [compacto-completo-carta.pdf](compacto-completo-carta.pdf) | Banco de ejercicios | Compacto · Completo · Carta | 25 |
| [limite-editorial-completo-carta.pdf](limite-editorial-completo-carta.pdf) | Casos límite (sintéticos) | Editorial · Completo · Carta | 117 |
| [limite-compacto-completo-a4.pdf](limite-compacto-completo-a4.pdf) | Casos límite (sintéticos) | Compacto · Completo · A4 | 91 |

Ninguno tiene desbordes. Los casos límite reducen 5 piezas en Editorial y 4 en Compacto
A4, nunca por debajo del 81 % y del 92 % de su tamaño. El script también compone la guía
en Editorial A4 y, con `--grande 3`, un proyecto extenso de 433 páginas solo para medir;
esos dos no se guardan aquí.

## Qué contiene cada proyecto

- **Banco de ejercicios · muestra de exportación:** ejercicios de la guía del curso con
  su número, sección y enunciado **originales**. Única modificación: en el ejercicio 59 se
  añadió la expresión `AB` (no está en la guía) para mostrar un error parcial real, y su
  título lo dice. Las ecuaciones 46 y 47 se resolvieron como se acordó (46 igualada a cero,
  47 con su segundo miembro 2). El ejercicio 15 no tiene resolución a propósito.
- **Casos límite de la exportación:** casos **sintéticos**, numerados `L1`–`L22`, que no
  pertenecen a la guía: inversa 7×7 (aumentadas de 14 columnas), sistema 6×9 con fracciones,
  Jacobi y Gauss-Seidel con 10 incógnitas, operaciones 6×6, una función extensa con
  radicales anidados, criterio porcentual y Newton sin convergencia, Ax = b en sus tres
  casos, cuatro métodos de determinantes, conjuntos con Venn, cardinalidad, bases,
  números romanos; en L13, los contraejemplos de certificación del #168 (tolerancias
  cumplidas sin raíz, signo sin certificar, cero de máquina sin verificar) y, en L14, la
  compatibilidad exacta de Jacobi y Gauss-Seidel del #170 (un sistema incompatible, uno
  indeterminado y uno con residuo exacto cero cuyo criterio relativo queda indefinido).
  En L15 están las modalidades de Operaciones del #172 (MAT-09): igualdades entre vectores
  constantes iguales, distintos, el vector cero y cancelaciones, en un lote con una
  expresión incompleta; igualdades numéricas, una incomparable, la determinación de A, una
  combinación lineal sin solución y una subexpresión. L16 resuelve Ax = b por LU y por la
  Regla de Cramer, también cuando no se aplican. L17 contiene la inversa 2×2 por la regla
  directa y las aplicaciones de la inversa. L18–L21 reúnen los contraejemplos de la
  reauditoría del PDF: raíces a menos de un ulp de un extremo binario (intervalos hacia fuera
  y un cero escrito con su valor exacto), potencias de base compuesta, una medida a ambos lados
  de la tolerancia y en la igualdad, tablas de Bisección relativa y porcentual enteras, Newton
  en la cúspide de √(x²) con su diagnóstico, la regla directa en las aplicaciones de la inversa,
  la determinación de X en ambos órdenes y un porcentaje de 5 × 10³⁰⁸ % junto a casos ordinarios.
  L22 reúne los de la revalidación de la ronda 5: tolerancias escritas que el motor convierte
  al mismo umbral binario (el PDF nombra el umbral efectivo) y abscisas cuyo decimal no es el
  número de máquina evaluado, en los cuatro métodos, con una abscisa diminuta y dos números de
  máquina contiguos (el planteamiento nombra las abscisas exactas y las tablas lo advierten).

Los estados que muestran (por ejemplo, «Gauss-Seidel no cumple las tolerancias en 150
iteraciones» en el ejercicio 13 o «Aproximación sin raíz certificada» en el 42 y el 47) son
los que guardaron los motores de esta versión, con el #168, el #170, el #171 y el #172 integrados; el
exportador no los recalcula. Las gráficas de raíces usan el encuadre inicial archivado
(esquema 4 del #171).
