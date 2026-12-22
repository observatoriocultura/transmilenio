# Diccionario de datos: tablero de validaciones

Archivos de `public/datos/explorador/`, que genera `scripts/validaciones/exportar_explorador.py`. Los leen las páginas `/validaciones/resumen`, `/validaciones/comparar` y `/validaciones/encuesta`. `cubo_tarjetas.csv` y `cubo_torniquetes.csv` solo salen con la opción `--extras`, porque hoy ninguna página los usa.

- **Fuentes:**
  - [portal de validaciones de TransMilenio](https://validaciones.datosabiertos.transmilenio.gov.co/): validaciones diarias del componente troncal (una fila por validación) y entradas y salidas por torniquete cada 15 minutos, ya agregadas por `descargar_agregar.py`;
  - capa de estaciones troncales de TransMilenio (datos abiertos): tipo de estación, ubicación, vagones y accesos;
  - base publicada de la encuesta 2025 del Observatorio (ficha 137, «Datos de encuestas»).
- **Qué no sale:** ningún código de tarjeta, torniquete ni saldo. De la encuesta no salen el barrio ni el índice, y la edad va en rangos.
- **Estaciones:** se cuentan como estación los puntos con al menos 200 validaciones en un día hábil promedio, igual que en el tablero de validaciones. Los puntos que no están en la capa (por ejemplo, estaciones temporales) quedan con tipo «Sin dato en la capa» y sin ubicación.
- **Día de la semana:** 0 es lunes y 6 domingo; 7 es festivo, caiga el día que caiga. El tablero los junta en tipos de día (hábil, sábado, domingo o festivo) y las horas en franjas (`src/lib/segmentos.js`). Los festivos son los de Colombia según el paquete `holidays` y van en `meta.json`.
- **Cubos con índices:** para que pesen poco, los cubos usan enteros. `e` es la fila de `estaciones.csv` (columna `i`); `m`, la posición del mes en `meta.meses`; `p`, la del perfil en `meta.perfiles`.

## Descarga en Excel

El botón «Descargar datos (Excel)» de las tres páginas arma el libro en el navegador (`src/lib/excel.js` y `src/lib/hojas.js`) solo con lo que pasa los filtros de la vista. La hoja `Filtros` dice con qué filtros se bajó y trae el enlace a la vista; las demás siguen las gráficas de cada página. En Resumen y Comparar, `Detalle` trae una fila por estación, mes, tipo de día, hora y perfil de tarjeta. Con «Día específico», el libro trae ese día por estación y por hora, y todos los días de su mes. En Encuesta 2025, `Respuestas` trae la pregunta escogida con sexo, edad y nivel socioeconómico.

## `estaciones.csv`

Una fila por estación, ordenadas de más a menos validaciones en día hábil.

| Columna | Tipo | Descripción |
|---|---|---|
| `i` | entero | Índice de la estación en los cubos. |
| `estacion_cod` | texto | Código de la estación en los archivos de TransMilenio. Se lee como texto para conservar los ceros. |
| `estacion` | texto | Nombre con el que el archivo de validaciones registra más validaciones de ese código. |
| `nombre_corto` | texto | Nombre del glosario del convenio para las 20 estaciones priorizadas; para las demás, el mismo `estacion`. |
| `troncal` | texto | Troncal en la que el archivo de validaciones ubica la estación. |
| `tipo` | texto | Portal, Intermedia, Intercambio o Sencilla, según la capa; «Sin dato en la capa» si no está. |
| `priorizada` | 0/1 | 1 si es una de las 20 estaciones priorizadas del convenio. |
| `latitud`, `longitud` | decimal | Ubicación según la capa. |
| `num_vag`, `num_acc` | entero | Vagones y accesos según la capa. |

## `cubo_validaciones.csv`

Una fila por estación, mes, día de la semana, hora y perfil de tarjeta, solo con validaciones mayores que 0.

| Columna | Tipo | Descripción |
|---|---|---|
| `e`, `m`, `d` | entero | Estación, mes y día de la semana. |
| `h` | entero | Hora de inicio (0 a 23). |
| `p` | entero | Perfil de tarjeta. |
| `v` | entero | Validaciones (suma de todos los días de esa combinación). |
| `z` | entero | Validaciones que el archivo registra con valor 0. Qué casos incluye está por validar con TransMilenio. |

## `por_fecha/<i>.csv` y `por_fecha/fechas.json`

Los genera `scripts/validaciones/exportar_por_fecha.py`, que corre después de `exportar_explorador.py` porque usa su índice de estaciones. Los lee `/validaciones/comparar` cuando se escoge un «Día específico», y solo baja los archivos de las estaciones que se comparan (unos 30 KB cada uno). Hay un archivo por estación, nombrado con su `i` de `estaciones.csv`, con una fila por fecha y hora con validaciones mayores que 0. No trae perfil de tarjeta: suma todos los perfiles.

| Columna | Tipo | Descripción |
|---|---|---|
| `f` | entero | Día, contado desde `desde` de `fechas.json` (0 es el primer día). |
| `h` | entero | Hora de inicio (0 a 23). |
| `v` | entero | Validaciones de esa hora ese día. |

`fechas.json` trae `desde`, `hasta` y `fechas`, la lista de fechas con datos. La suma de todos los archivos da las mismas validaciones que `cubo_validaciones.csv` (230.499.995 de julio a noviembre de 2026).

## `cubo_tarjetas.csv` (solo con `--extras`)

Una fila por estación, mes y día de la semana.

| Columna | Tipo | Descripción |
|---|---|---|
| `e`, `m`, `d` | entero | Estación, mes y día de la semana. |
| `v` | entero | Validaciones. |
| `t` | entero | Tarjetas-día: suma, día por día, de las tarjetas distintas que validaron en la estación. Una tarjeta cuenta una vez por estación y día. |
| `n` | entero | Días con datos. |

## `cubo_torniquetes.csv` (solo con `--extras`)

Una fila por estación, mes, día de la semana y hora, con entradas o salidas mayores que 0.

| Columna | Tipo | Descripción |
|---|---|---|
| `e`, `m`, `d`, `h` | entero | Estación, mes, día de la semana y hora. |
| `en` | entero | Entradas por los torniquetes de la estación. |
| `sa` | entero | Salidas por los torniquetes de la estación. |

## `encuesta_2025.csv`

Una fila por encuesta de la base publicada (4.249). La columna `e` es la estación donde se hizo; las demás son las variables que lista `meta.encuesta.variables`, con su etiqueta, su bloque (Confianza, Orgullo, Apropiación, Comportamientos, Sociodemográficas), su tipo (`escala` de 1 a 10, `binaria` 0/1 o `categoria`) y el orden de sus categorías. Las respuestas vacías de las preguntas de categoría van como «Ns/Nr».

## `meta.json`

| Campo | Descripción |
|---|---|
| `desde`, `hasta` | Periodo de las validaciones. |
| `meses`, `dias_semana`, `perfiles` | Traducción de los índices `m`, `d` y `p`. |
| `dias` | Días con datos de validaciones por mes y día de la semana: `[m, d, n]`. Son el denominador de los promedios por día. |
| `dias_tor` | Lo mismo para los torniquetes, que pueden tener días distintos (solo con `--extras`). |
| `dias_torniquetes` | Total de días con datos de torniquetes (solo con `--extras`). |
| `festivos` | Festivos del periodo. |
| `minimo_habil` | Umbral de validaciones en día hábil para contar un punto como estación. |
| `estaciones` | Número de estaciones. |
| `encuesta` | Fuente, fechas de campo (hora de inicio en Kobo de la base depurada), número de encuestas y variables. |
| `fuentes` | Enlaces a las fuentes. |
| `generado` | Fecha y hora (UTC) en que se generaron los archivos. |
