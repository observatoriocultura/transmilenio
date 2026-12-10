"""Descarga y agrega, día por día, las validaciones del troncal y los conteos por torniquete
que TransMilenio publica en https://validaciones.datosabiertos.transmilenio.gov.co/.

Por qué agrega y borra:
  - El archivo de validaciones trae una fila por validación con el código de la tarjeta
    (SHA-256) y su saldo: son datos personales seudonimizados. Aquí solo se guardan
    conteos; el código de la tarjeta se usa para contar tarjetas distintas y no se escribe.
  - Un día del troncal pesa unos 128 MB comprimido; febrero a noviembre son unos 39 GB.
    Se baja un día, se agrega y se borra el crudo antes de pasar al siguiente.

Tablas que produce (una por día en `agregados/<tabla>/AAAAMMDD.parquet`):
  val_estacion_hora_perfil  fecha, estación, hora y perfil → validaciones y cuántas con valor 0
  val_dispositivo_hora      fecha, estación, acceso, torniquete y hora → validaciones
  val_estacion_dia          fecha y estación → validaciones, tarjetas distintas, con valor 0
  tor_dispositivo_15min     fecha, estación, acceso, torniquete e intervalo de 15 min →
                            giros de entrada y de salida (el archivo de torniquetes tal cual,
                            con el código de estación separado)

Uso (desde la raíz del proyecto):
  python3 scripts/validaciones/descargar_agregar.py --desde 2026-02-01 --hasta 2026-11-30
  python3 scripts/validaciones/descargar_agregar.py --desde 2026-12-02 --hasta 2026-12-02 \
      --crudos ruta/a/crudos --conservar-crudos        # prueba con lo ya descargado
  python3 scripts/validaciones/descargar_agregar.py --solo torniquetes --desde ...
  python3 scripts/validaciones/descargar_agregar.py --consolidar   # une los días por tabla

Es reanudable: un día cuyas tablas ya existen se salta.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

PORTAL = "https://validaciones.datosabiertos.transmilenio.gov.co"
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
# Los agregados y los crudos viven fuera de git (datos-locales/ está en .gitignore).
# TM_AGREGADOS y TM_CRUDOS permiten apuntar a otra carpeta.
AGREGADOS = Path(os.environ.get("TM_AGREGADOS", RAIZ / "datos-locales" / "agregados"))
CRUDOS_DEFECTO = Path(os.environ.get("TM_CRUDOS", RAIZ / "datos-locales" / "crudos"))  # nunca se comparte
REGISTRO = AGREGADOS / "registro.csv"

TABLAS_VAL = ("val_estacion_hora_perfil", "val_dispositivo_hora", "val_estacion_dia")
TABLAS_TOR = ("tor_dispositivo_15min",)

COLS_VAL = ["Fecha_Transaccion", "Linea", "Estacion_Parada", "Acceso_Estacion",
            "Dispositivo", "Nombre_Perfil", "Valor", "Numero_Tarjeta"]
COLS_TOR = ["Fecha_Transaccion", "Tiempo", "Linea", "Estacion", "Acceso_Estacion",
            "Dispositivo", "Entradas_E", "Salidas_S"]

RE_COD = re.compile(r"^\s*\((\d+)\)\s*(.*)$")


# ---------------------------------------------------------------- utilidades

def dias(desde: date, hasta: date):
    d = desde
    while d <= hasta:
        yield d
        d += timedelta(days=1)


def separar_codigo(serie: pd.Series) -> tuple[pd.Series, pd.Series]:
    """«(05100) Banderas P. Central» → ("05100", "Banderas P. Central").

    Los dos archivos escriben distinto el mismo nombre (con y sin espacio después del
    paréntesis); el código es la llave para cruzarlos."""
    partes = serie.fillna("").str.extract(RE_COD)
    return partes[0], partes[1].str.strip()


class PortalFrena(RuntimeError):
    """El portal sigue respondiendo 403 o 429 después de esperar: se para todo."""


# Se identifica igual que la descarga del 3 de diciembre (fuentes/muestra_fuentes.py), que
# el portal aceptó; con el agente por defecto de requests respondió 403.
AGENTE = "Mozilla/5.0 (datos abiertos para el Observatorio de Cultura SCRD; Python requests)"
# El portal limita fuerte: el 9 de diciembre dejó bajar 3 archivos seguidos (con 15 s de
# pausa) y después respondió 429 por más de 10 minutos. Por eso la pausa entre archivos es
# larga y, si frena, se espera cada vez más antes de volver a pedir.
PAUSA_S = 180
ESPERAS_FRENO_S = (600, 1200, 2400)    # 10, 20 y 40 min; después, la corrida se detiene


def bajar(url: str, destino: Path, intentos: int = 3) -> tuple[str, int]:
    """Devuelve (estado, bytes). estado: ok | no_publicado | error.

    Con 403 o 429 no se reintenta en seguida: se espera lo que diga Retry-After o lo que
    toque en ESPERAS_FRENO_S; si el portal sigue frenando, se lanza PortalFrena."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".part")
    frenos = 0
    i = 0
    while i < intentos:
        try:
            with requests.get(url, stream=True, timeout=120,
                              headers={"User-Agent": AGENTE}) as r:
                if r.status_code == 404:
                    return "no_publicado", 0
                if r.status_code in (403, 429):
                    if frenos >= len(ESPERAS_FRENO_S):
                        raise PortalFrena(f"{r.status_code} en {url}")
                    pide = r.headers.get("Retry-After", "")
                    espera = max(ESPERAS_FRENO_S[frenos], int(pide) if pide.isdigit() else 0)
                    frenos += 1
                    print(f"   {r.status_code}: el portal frena; espero {espera // 60} min "
                          f"({datetime.now():%H:%M})")
                    time.sleep(espera)
                    continue
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for trozo in r.iter_content(chunk_size=1 << 20):
                        f.write(trozo)
            tmp.rename(destino)
            return "ok", destino.stat().st_size
        except PortalFrena:
            tmp.unlink(missing_ok=True)
            raise
        except Exception as e:  # red inestable: reintenta con espera
            i += 1
            print(f"   reintento {i}/{intentos} · {type(e).__name__}: {str(e)[:80]}")
            time.sleep(30 * i)
    tmp.unlink(missing_ok=True)
    return "error", 0


def anotar(fila: dict) -> None:
    AGREGADOS.mkdir(parents=True, exist_ok=True)
    nuevo = not REGISTRO.exists()
    with REGISTRO.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["registrado", "fecha", "fuente", "url", "estado",
                                          "bytes", "filas", "segundos"])
        if nuevo:
            w.writeheader()
        w.writerow({"registrado": datetime.now().isoformat(timespec="seconds"), **fila})


def ya_hecho(tablas: tuple[str, ...], d: date) -> bool:
    return all((AGREGADOS / t / f"{d:%Y%m%d}.parquet").exists() for t in tablas)


def guardar(df: pd.DataFrame, tabla: str, d: date) -> None:
    carpeta = AGREGADOS / tabla
    carpeta.mkdir(parents=True, exist_ok=True)
    df.to_parquet(carpeta / f"{d:%Y%m%d}.parquet", index=False)


# ---------------------------------------------------------------- validaciones

def agregar_validaciones(zip_path: Path, d: date) -> int:
    df = pd.read_csv(zip_path, compression="zip", usecols=COLS_VAL, dtype=str,
                     keep_default_na=False)
    n = len(df)
    df["fecha"] = d.isoformat()
    df["hora"] = df["Fecha_Transaccion"].str.slice(11, 13).astype("int8")
    df["estacion_cod"], df["estacion"] = separar_codigo(df["Estacion_Parada"])
    df["valor_cero"] = pd.to_numeric(df["Valor"], errors="coerce").fillna(0).eq(0)

    a = (df.groupby(["fecha", "Linea", "estacion_cod", "estacion", "hora", "Nombre_Perfil"],
                    observed=True)
           .agg(validaciones=("valor_cero", "size"), con_valor_cero=("valor_cero", "sum"))
           .reset_index()
           .rename(columns={"Linea": "linea", "Nombre_Perfil": "perfil"}))
    guardar(a, "val_estacion_hora_perfil", d)

    b = (df.groupby(["fecha", "estacion_cod", "estacion", "Acceso_Estacion", "Dispositivo",
                     "hora"], observed=True)
           .size().rename("validaciones").reset_index()
           .rename(columns={"Acceso_Estacion": "acceso", "Dispositivo": "dispositivo"}))
    guardar(b, "val_dispositivo_hora", d)

    # El código de tarjeta solo se usa aquí, para contar; no sale en ninguna tabla.
    c = (df.groupby(["fecha", "estacion_cod", "estacion"], observed=True)
           .agg(validaciones=("valor_cero", "size"),
                tarjetas_distintas=("Numero_Tarjeta", "nunique"),
                con_valor_cero=("valor_cero", "sum"))
           .reset_index())
    guardar(c, "val_estacion_dia", d)
    return n


# ---------------------------------------------------------------- torniquetes

def agregar_torniquetes(zip_path: Path, d: date) -> int:
    df = pd.read_csv(zip_path, compression="zip", usecols=COLS_TOR, dtype=str,
                     keep_default_na=False)
    n = len(df)
    df["estacion_cod"], df["estacion"] = separar_codigo(df["Estacion"])
    out = pd.DataFrame({
        "fecha": d.isoformat(),
        "intervalo": df["Tiempo"].str.slice(0, 5),
        "hora": df["Tiempo"].str.slice(0, 2).astype("int8"),
        "linea": df["Linea"],
        "estacion_cod": df["estacion_cod"],
        "estacion": df["estacion"],
        "acceso": df["Acceso_Estacion"],
        "dispositivo": df["Dispositivo"],
        "entradas": pd.to_numeric(df["Entradas_E"], errors="coerce").fillna(0).astype("int32"),
        "salidas": pd.to_numeric(df["Salidas_S"], errors="coerce").fillna(0).astype("int32"),
    })
    guardar(out, "tor_dispositivo_15min", d)
    return n


# ---------------------------------------------------------------- un día

FUENTES = {
    "validaciones": {"nombre": "validacionTroncal{f}.zip", "ruta": "ValidacionTroncal",
                     "tablas": TABLAS_VAL, "agregar": agregar_validaciones},
    "torniquetes": {"nombre": "salidas{f}.zip", "ruta": "Salidas",
                    "tablas": TABLAS_TOR, "agregar": agregar_torniquetes},
}


def procesar_dia(d: date, fuente: str, crudos: Path, conservar: bool) -> None:
    cfg = FUENTES[fuente]
    if ya_hecho(cfg["tablas"], d):
        print(f"{d} {fuente:12} · ya está, se salta")
        return
    nombre = cfg["nombre"].format(f=f"{d:%Y%m%d}")
    url = f"{PORTAL}/{cfg['ruta']}/{nombre}"
    ruta = crudos / nombre
    t0 = time.time()
    if ruta.exists():
        estado, peso = "ok", ruta.stat().st_size
    else:
        estado, peso = bajar(url, ruta)
        time.sleep(PAUSA_S)
    if estado != "ok":
        print(f"{d} {fuente:12} · {estado}")
        anotar({"fecha": d, "fuente": fuente, "url": url, "estado": estado, "bytes": 0,
                "filas": 0, "segundos": round(time.time() - t0, 1)})
        return
    try:
        filas = cfg["agregar"](ruta, d)
        estado = "ok"
    except Exception as e:
        filas, estado = 0, f"error_agregando: {type(e).__name__}: {str(e)[:120]}"
    finally:
        if not conservar:
            ruta.unlink(missing_ok=True)
    seg = round(time.time() - t0, 1)
    print(f"{d} {fuente:12} · {estado} · {filas:,} filas · {peso / 1e6:.0f} MB · {seg} s")
    anotar({"fecha": d, "fuente": fuente, "url": url, "estado": estado, "bytes": peso,
            "filas": filas, "segundos": seg})


# ---------------------------------------------------------------- consolidar

def consolidar() -> None:
    """Une los archivos diarios de cada tabla en uno solo (`agregados/<tabla>.parquet`)."""
    for tabla in TABLAS_VAL + TABLAS_TOR:
        archivos = sorted((AGREGADOS / tabla).glob("*.parquet"))
        if not archivos:
            continue
        df = pd.concat((pd.read_parquet(a) for a in archivos), ignore_index=True)
        df.to_parquet(AGREGADOS / f"{tabla}.parquet", index=False)
        print(f"{tabla}: {len(archivos)} días · {len(df):,} filas")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--desde", type=date.fromisoformat)
    ap.add_argument("--hasta", type=date.fromisoformat)
    ap.add_argument("--solo", choices=list(FUENTES), help="Solo una de las dos fuentes")
    ap.add_argument("--crudos", type=Path, default=CRUDOS_DEFECTO,
                    help="Carpeta de los zip (si el zip ya está ahí, no se descarga)")
    ap.add_argument("--conservar-crudos", action="store_true",
                    help="No borrar el zip después de agregarlo")
    ap.add_argument("--consolidar", action="store_true", help="Unir los días por tabla")
    ap.add_argument("--pausa", type=int, default=PAUSA_S,
                    help=f"Segundos entre descargas (por defecto {PAUSA_S})")
    args = ap.parse_args()
    globals()["PAUSA_S"] = args.pausa

    if args.consolidar:
        consolidar()
        return 0
    if not (args.desde and args.hasta):
        ap.error("faltan --desde y --hasta")
    fuentes = [args.solo] if args.solo else list(FUENTES)
    total = (args.hasta - args.desde).days + 1
    print(f"{total} días × {len(fuentes)} fuentes · crudos en {args.crudos}"
          f"{' (se conservan)' if args.conservar_crudos else ' (se borran al agregar)'}")
    try:
        for d in dias(args.desde, args.hasta):
            for fuente in fuentes:
                procesar_dia(d, fuente, args.crudos, args.conservar_crudos)
    except PortalFrena as e:
        print(f"\n⛔ Detenido: el portal respondió {e}.\n"
              "   No se insiste. El mismo comando sigue donde quedó cuando el portal responda.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
