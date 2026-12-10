# Scripts de validaciones

Bajan los datos abiertos del [portal de validaciones de TransMilenio](https://validaciones.datosabiertos.transmilenio.gov.co/) y los dejan en tablas agregadas, sin datos personales.

| Script | Qué hace |
|---|---|
| `descargar_agregar.py` | Baja un día a la vez las validaciones del troncal (unos 128 MB comprimidos por día) y el archivo de torniquetes (unos 2 MB), los agrega y borra el crudo. Es reanudable y deja un registro de cada día en `registro.csv`. El portal no tiene API y responde 429 si se baja seguido: el script espera 3 minutos entre archivos. |
| `resumenes_mensuales.py` | Baja los resúmenes mensuales en Excel (estación × acceso × 15 min × día, desde 2012), sin perfil ni torniquete. Sirve para series largas. |
| `exportar_sitio.py` | Lee los agregados y escribe los CSV y el JSON del tablero en `public/datos/validaciones/`. |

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
