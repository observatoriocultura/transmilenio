# Diccionario de datos: validaciones por estación

Archivos de `public/datos/validaciones/`, que genera `scripts/validaciones/exportar_sitio.py`.

- **Fuente:** [portal de validaciones de TransMilenio](https://validaciones.datosabiertos.transmilenio.gov.co/), archivos diarios del componente troncal (una fila por validación).
- **Transformación:** cada día se agrega por estación, hora y perfil de tarjeta, y se descarta el archivo original. No se publica ningún código de tarjeta, torniquete ni saldo.
- **Tipo de día:** `habil` (lunes a viernes no festivos), `sabado` y `domingo_festivo` (domingos y festivos de Colombia, según el paquete `holidays`). Los festivos que se usaron están en `meta.json`.
- **Periodo y días faltantes:** en `meta.json`.

## `estaciones.csv`

Una fila por código de estación.

| Columna | Tipo | Descripción |
|---|---|---|
| `estacion_cod` | texto | Código de la estación en los archivos de TransMilenio (por ejemplo, `02000`). Se lee como texto para conservar los ceros. |
| `estacion` | texto | Nombre de la estación, tal como lo trae el archivo. |
| `linea` | texto | Troncal (zona) en la que el archivo ubica la estación, sin el número entre paréntesis. |
| `dias_con_datos` | entero | Días del periodo en los que la estación tiene al menos una validación. |
| `val_promedio_habil` | entero | Validaciones promedio en día hábil. |
| `tarjetas_promedio_habil` | entero | Tarjetas distintas promedio en día hábil: tarjetas que validaron al menos una vez en la estación ese día. |
| `val_por_tarjeta_habil` | decimal | `val_promedio_habil / tarjetas_promedio_habil`. |

## `estacion_dia.csv`

Una fila por fecha y estación.

| Columna | Tipo | Descripción |
|---|---|---|
| `fecha` | fecha (AAAA-MM-DD) | Día de las validaciones. |
| `estacion_cod` | texto | Código de la estación. |
| `tipo_dia` | texto | `habil`, `sabado` o `domingo_festivo`. |
| `validaciones` | entero | Validaciones del día. |
| `tarjetas_distintas` | entero | Tarjetas distintas que validaron en la estación ese día. |
| `con_valor_cero` | entero | Validaciones que el archivo registra con valor 0. Qué casos incluye está por validar con TransMilenio. |

## `perfil_hora.csv`

Una fila por estación, tipo de día y hora. Solo filas con promedio mayor que 0.

| Columna | Tipo | Descripción |
|---|---|---|
| `estacion_cod` | texto | Código de la estación. |
| `tipo_dia` | texto | `habil`, `sabado` o `domingo_festivo`. |
| `hora` | entero (0–23) | Hora de inicio de la franja de 60 minutos. |
| `validaciones_promedio` | decimal | Promedio de validaciones en esa hora entre los días de ese tipo con datos de la estación; una hora sin validaciones cuenta como 0. |

## `perfil_tarjeta.csv`

Una fila por estación y perfil de tarjeta, con el total del periodo.

| Columna | Tipo | Descripción |
|---|---|---|
| `estacion_cod` | texto | Código de la estación. |
| `perfil` | texto | Perfil de la tarjeta según el archivo, sin el código entre paréntesis. `Anonymous` se publica como `Anónima`. |
| `validaciones` | entero | Validaciones del periodo con ese perfil. |
| `porcentaje` | decimal | Porcentaje de las validaciones de la estación en el periodo. |

## `meta.json`

`fuente`, `componente`, `desde`, `hasta`, `dias_incluidos`, `dias_faltantes` (lista de fechas sin archivo), `festivos`, `estaciones`, `validaciones_total` y `generado` (fecha y hora UTC de la exportación).
