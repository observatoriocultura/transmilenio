# Scripts de validaciones

Bajan los datos abiertos del [portal de validaciones de TransMilenio](https://validaciones.datosabiertos.transmilenio.gov.co/) y los dejan en tablas agregadas, sin datos personales.

| Script | Qué hace |
|---|---|
| `descargar_agregar.py` | Baja un día a la vez las validaciones del troncal (unos 128 MB comprimidos por día) y el archivo de torniquetes (unos 2 MB), los agrega y borra el crudo. Es reanudable y deja un registro de cada día en `registro.csv`. El portal no tiene API y responde 429 si se baja seguido: el script espera 3 minutos entre archivos. |
| `resumenes_mensuales.py` | Baja los resúmenes mensuales en Excel (estación × acceso × 15 min × día, desde 2012), sin perfil ni torniquete. Sirve para series largas. |
| `exportar_sitio.py` | Lee los agregados y escribe los CSV y el JSON del tablero en `public/datos/validaciones/`. |
| `comparabilidad.py` | Indicadores por estación y por par (volumen, ritmo semanal, perfil horario, perfil de usuario, carga por torniquete) y la proporción semanal entre las dos estaciones de cada par. |
| `exportar_comparabilidad.py` | Escribe `public/datos/comparabilidad/comparabilidad.json`, que lee la página `/comparabilidad`: variación semanal y tendencia de la proporción de cada par, en todo el día y por franja (hora pico y resto del día). |
| `exportar_explorador.py` | Escribe en `public/datos/explorador/` los datos del tablero de validaciones (`/validaciones/resumen`, `/comparar` y `/encuesta`): validaciones por estación, mes, día de la semana, hora y perfil, y la base publicada de la encuesta 2025 de las 20 estaciones priorizadas. Con `--extras` escribe también tarjetas-día y entradas y salidas por torniquete. Diccionario en `docs/explorador-diccionario.md`. |
| `exportar_por_fecha.py` | Escribe `public/datos/explorador/por_fecha/`: un archivo por estación con las validaciones de cada fecha y hora, para el «Día específico» de `/validaciones/comparar`. Corre después de `exportar_explorador.py`, porque usa su índice de estaciones. |
| `exportar_contexto_encuesta.py` | Escribe `public/datos/explorador/encuesta_contexto.json` para `/validaciones/encuesta`: en las 20 estaciones priorizadas, validaciones promedio por hora en día hábil de junio a septiembre de 2025 (resúmenes mensuales), encuestas por hora de inicio (Kobo; solo conteos), % en hora pico y, de 2026, % de tarjetas anónimas y con subsidio. Pide `TM_AGREGADOS`, `TM_ENCUESTA_KOBO` y `TM_ENCUESTA_2025`. |
| `verificar_hash.py` | Revisa sobre los archivos diarios originales si el código de la tarjeta se mantiene entre estaciones y entre días. Solo imprime conteos y proporciones: ningún código sale del script. |

## Tablas agregadas (`datos-locales/agregados/<tabla>/AAAAMMDD.parquet`)

| Tabla | Llave | Medidas |
|---|---|---|
| `val_estacion_hora_perfil` | fecha, línea, código y nombre de estación, hora, perfil | validaciones, validaciones con valor 0 |
| `val_dispositivo_hora` | fecha, estación, acceso, torniquete, hora | validaciones |
| `val_estacion_dia` | fecha, estación | validaciones, tarjetas distintas, validaciones con valor 0 |
| `tor_dispositivo_15min` | fecha, intervalo de 15 min, estación, acceso, torniquete | giros de entrada y de salida |

La llave para cruzar validaciones y torniquetes es el código de estación (`estacion_cod`, por ejemplo `05100`): los dos archivos escriben distinto el mismo nombre.

## Variables de entorno

| Variable | Por defecto | Para qué |
|---|---|---|
| `TM_AGREGADOS` | `datos-locales/agregados` | Carpeta de los parquet agregados |
| `TM_CRUDOS` | `datos-locales/crudos` | Carpeta temporal de los archivos descargados |
| `TM_SALIDAS` | `datos-locales/salidas` | CSV intermedios de `comparabilidad.py` |
| `TM_CAPA_ESTACIONES` | `datos-locales/estaciones_troncales.csv` | Capa de estaciones troncales de TransMilenio (vagones, accesos, largo y ancho) |
