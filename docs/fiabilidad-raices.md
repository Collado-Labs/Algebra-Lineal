# Fiabilidad de los métodos de raíces

Los métodos distinguen una aproximación numérica, la evidencia de existencia y una cota de distancia. Un cambio y un residuo pequeños pueden ocurrir cerca de un mínimo positivo. Newton y Secante muestran «Aproximación sin raíz certificada» cuando esos umbrales se cumplen y la existencia sigue abierta.

## Signos, dominio y cotas

Bisección y Regla Falsa reducen el intervalo usando signos certificados. La verificación usa el valor binario exacto de cada abscisa de máquina y el valor original de los literales.

- Para operaciones racionales y casos exactos de funciones admitidas se usa `Fraction`, con un presupuesto de 4.096 bits para numeradores y denominadores.
- Cuando se necesita una envolvente, se usa `Decimal` con redondeo hacia fuera a 40 cifras. Si un punto sigue indeterminado, se intenta a 100 cifras. Se afirma el signo únicamente si el intervalo lo implica. La ordenada se usa cuando ambos límites redondean al mismo float. El valor exacto cero o la envolvente [0,0] permiten certificar un cero.
- Para funciones monótonas se redondean los extremos hacia fuera. Seno y coseno usan un intervalo para π, una serie de Taylor con resto acotado y la desigualdad |f′|≤1. Para la tangente se exige excluir cero en la cota del coseno. La prueba de los extremos de π usa la identidad de Machin y el resto alternante de arctan. [Aritmética Decimal de Python](https://docs.python.org/3.13/library/decimal.html)
- Se permiten hasta cuatro niveles de subdivisión para verificar el dominio y la continuidad en un intervalo. La dependencia entre términos puede ensanchar una envolvente e impedir una prueba. «No pudimos certificar» expresa incertidumbre y permite al estudiante probar otra expresión o intervalo.
- Bisección usa la longitud del intervalo certificado como cota absoluta. Para una cota relativa, exige que el intervalo excluya cero y usa la menor magnitud de sus extremos como límite inferior del denominador. Regla Falsa evalúa el punto de prueba con el mismo verificador de signos. Su campo `cota` siempre es una distancia absoluta, incluso con cambio relativo o porcentual. Las cotas publicadas y su lectura decimal se redondean por exceso.
- La gráfica usa una ruta rápida en doble precisión. La cancelación intensa puede activar evaluación racional, con el mismo presupuesto. Cada curva de 801 muestras admite hasta 24 refinamientos decimales. Una evaluación inconclusa deja un hueco. La gráfica aporta indicios y la certificación del motor es la fuente de las garantías.

La cota corresponde a alguna raíz del tramo probado. En un problema con varias raíces, no describe la distancia a todas ellas. Los métodos abiertos pueden ofrecer evidencia de existencia en el último tramo. Sus criterios de parada carecen de una cota de distancia, salvo para un cero verificado. Si la aproximación es cero o subnormal, puede verificarse el cero aunque el criterio relativo quede indefinido.

## Potencias reales y derivadas

La vista MathML conserva el literal original. Una potencia de base negativa exige un exponente exactamente entero verificable. Se comprueban los exponentes compuestos sin decidir su integridad por redondeo y se usa la paridad exacta. En un intervalo con posible base negativa se requiere un exponente entero constante demostrable. Si la integridad no se puede decidir dentro del presupuesto, el método explica la limitación.

Newton usa la identidad √(v²ᵏ)=|v|ᵏ. Para k par usa vᵏ y para k impar mayor que uno obtiene una fórmula sin división por v. El caso √(x²)=|x| conserva la cúspide en cero. Se evalúa la función original antes de la derivada para respetar el dominio. El diagnóstico de Newton indica si la fórmula derivada no se pudo evaluar, que puede ser una limitación de las simplificaciones disponibles.

## Datos para el cuaderno y el futuro exportador

Las cuatro herramientas de raíces usan **esquema 3**. El sobre JSON y la versión de SQLite conservan sus versiones. Se reabren los esquemas 1 y 2 con un aviso histórico y se conservan sus datos, iteraciones, cotas y MathML disponible. El esquema 1 se interpreta con criterio absoluto. La exploración interactiva se muestrea con el evaluador actual, como indica el aviso. Al resolver con la misma entrada usando el nuevo motor se guarda otro documento y se conserva el anterior.

| Campo, estado o clasificación | Interpretación en esquema 3 |
|---|---|
| `estado` y `convergio` | Motivo de parada y criterio operativo del método. En los abiertos, `tolerancia` expresa los umbrales y puede coexistir con existencia sin certificar. |
| `evidencia_raiz` | `cero_verificado`, `continuidad_y_signos` o `sin_certificar`. Un intervalo válido puede existir aunque todavía se incumpla la tolerancia. |
| `intervalo_certificado` | Tramo con evidencia de raíz, o `null`. Dos extremos iguales identifican un cero verificado. |
| `cota` | Distancia absoluta por exceso a una raíz certificada. `0` indica coincidencia con un cero verificado. `null` significa que no se ofrece cota de distancia. |
| `valor_criterio` | Medida seleccionada, en proporción en los modos relativo y porcentual. En Bisección relativa es una cota relativa cuando el intervalo lo permite. |
| `inicial.dominio` | Estado del intervalo cerrado, `continuo`, `fuera_dominio` o `incierto`. |
| `signo_incierto` | No se obtuvo una ordenada utilizable con signo certificado. Se conserva el último intervalo demostrado si existía. |
| `cero_no_verificado` | Un método abierto obtuvo cero numérico, pero no pudo verificar la igualdad real. |
| `aproximacion_sin_certificar` | Veredicto de método abierto sin evidencia de existencia. |

El exportador debe consumir por separado `clasificacion`, `evidencia_raiz` y `cota`. Puede usar `funcion_original`, el criterio, la tolerancia original y las muestras guardadas en `grafica`. Para los esquemas 1 y 2 debe indicar que las cotas o conclusiones pertenecen al cálculo histórico. Un gráfico regenerado se identifica como exploración actual.
