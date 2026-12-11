# Convenio TransMilenio: productos de datos

Productos de datos del **Convenio Interadministrativo 625 de 2026** entre la Secretaría Distrital de Cultura, Recreación y Deporte (SCRD), TRANSMILENIO S. A. e IDIPRON, a cargo de la Dirección Observatorio y Gestión del Conocimiento Cultural.

Sitio: https://observatoriocultura.github.io/transmilenio/ (se publica solo con cada push a `master`).

## Qué hay

| Producto | Ruta del sitio | Datos | Scripts |
|---|---|---|---|
| Validaciones por estación | `/validaciones` | `public/datos/validaciones/` | `scripts/validaciones/` |
| Tablero de validaciones: resumen con filtros, comparar estaciones y encuesta 2025 | `/validaciones/resumen` | `public/datos/explorador/` | `scripts/validaciones/exportar_explorador.py` |

## Estructura

```
src/                 sitio (Vue 3 + Vite, Highcharts, PapaParse)
  views/             una vista por producto
  components/        piezas comunes (Grafica.vue)
  lib/datos.js       lectura de CSV y JSON de public/datos/
public/datos/        archivos livianos que lee el sitio: solo agregados
scripts/             descarga, agregación y exportación (Python)
docs/                diccionarios de datos y documentación de cada producto
.github/workflows/   build y publicación en GitHub Pages
```

## Reglas de los datos

El repositorio es **público**. Aquí solo van conteos y promedios agregados:

- nada de archivos crudos (las validaciones traen el código de la tarjeta, en SHA-256, y el saldo);
- nada de datos personales ni de información que TransMilenio entregue al convenio sin publicarla;
- los agregados intermedios (parquet) viven en `datos-locales/`, que está en `.gitignore`.

## Sitio en local

Requiere Node 24 (la misma versión que usa GitHub Actions).

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # genera dist/
```

## Actualizar los datos de validaciones

Requiere Python 3.11 o más reciente.

```bash
python3 -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt

# 1. Bajar y agregar los días (reanudable; el portal limita las descargas, así que va lento)
.venv/bin/python scripts/validaciones/descargar_agregar.py --desde 2026-07-01 --hasta 2026-11-30

# 2. Exportar los archivos del sitio
.venv/bin/python scripts/validaciones/exportar_sitio.py --desde 2026-07-01 --hasta 2026-11-30

# 3. Exportar los cubos del tablero (pide además la capa de estaciones y la base de la encuesta 2025)
TM_CAPA_ESTACIONES=datos-locales/estaciones_troncales.csv TM_ENCUESTA_2025=datos-locales/datos_encuestas_2025.xlsx \
  .venv/bin/python scripts/validaciones/exportar_explorador.py --desde 2026-07-01 --hasta 2026-11-30
```

Los agregados quedan en `datos-locales/agregados/` (o donde indique `TM_AGREGADOS`). Detalle de los scripts en `scripts/validaciones/README.md` y de los archivos publicados en `docs/validaciones-diccionario.md` y `docs/explorador-diccionario.md`.

## Publicación

`.github/workflows/deploy.yml` construye el sitio y lo publica en GitHub Pages con cada push a `master`. En la configuración del repositorio, **Settings → Pages → Source** debe estar en **GitHub Actions**.

El workflow instala las dependencias con `npm ci`, ejecuta `npm run build` y publica `dist/` únicamente si la compilación termina correctamente. Usa el `GITHUB_TOKEN` automático de GitHub; no requiere crear secrets ni un token personal. Incluye `404.html` para que Vue Router pueda cargar las rutas internas al abrirlas directamente.

Para publicar los cambios:

```bash
git add .github/workflows/deploy.yml README.md
git commit -m "Configurar deploy automático a GitHub Pages"
git push origin master
```

Puedes seguir la ejecución en la pestaña **Actions → Publicar en GitHub Pages**. También puedes ejecutarlo desde **Run workflow**, seleccionando `master`. El sitio se publica en https://observatoriocultura.github.io/transmilenio/.
