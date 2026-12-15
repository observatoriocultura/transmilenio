"""Baja los resúmenes mensuales de validaciones troncales y los pasa a parquet.

El resumen mensual (un Excel por mes desde 2012) trae validaciones por estación,
acceso e intervalo de 15 minutos, con una columna por día. No trae perfil, torniquete
ni tarjeta. Para las estaciones priorizadas cuadra con los archivos diarios (prueba
del 1 al 21 de octubre de 2026), así que sirve para la serie larga con un archivo por
mes en vez de uno por día.

    python3 scripts/validaciones/resumenes_mensuales.py --desde 2026-02 --hasta 2026-06
    python3 scripts/validaciones/resumenes_mensuales.py --archivo ruta/al/resumen.xlsx

Salidas en agregados/:
    res_acceso_15min/AAAAMM.parquet   fecha, fase, linea, estacion_cod, estacion, acceso, intervalo, hora, validaciones
    res_estacion_dia/AAAAMM.parquet   fecha, estacion_cod, estacion, validaciones
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.parse
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import descargar_agregar as da  # noqa: E402

CRUDOS = da.CRUDOS_DEFECTO / "mensual"


def enlaces_del_anio(anio: int) -> dict[int, str]:
    """Mes → URL del Excel, leídos de la página del año."""
    r = requests.get(f"{da.PORTAL}/ValidacionTroncal/{anio}.html", timeout=60,
                     headers={"User-Agent": da.AGENTE})
    r.raise_for_status()
    out = {}
    for enlace in re.findall(r'href="([^"]+\.xlsx)"', r.text):
        nombre = urllib.parse.unquote(enlace.rsplit("/", 1)[-1])
        m = re.match(r"\s*(\d{1,2})\s", nombre)
        if m:
            out[int(m.group(1))] = urllib.parse.urljoin(da.PORTAL + "/", urllib.parse.quote(enlace.lstrip("/")))
    return out


def convertir(xlsx: Path) -> str:
    m = pd.read_excel(xlsx, sheet_name="Validaciones Tullave", header=6).iloc[:, 1:]
    m = m[m["Fase"].notna() & (m["Fase"] != "Total general")]
    dias = [c for c in m.columns if not isinstance(c, str)]
    # En los meses de menos de 31 días la plantilla trae también el día 1 del mes siguiente, en ceros.
    meses = pd.Series(pd.to_datetime(dias)).dt.to_period("M")
    dias = [d for d, p in zip(dias, meses) if p == meses.mode()[0]]
    m = m.rename(columns={"Fase": "fase", "Línea": "linea", "Estación": "estacion_txt",
                          "Acceso de Estación": "acceso", "Intervalo": "intervalo"})
    m["intervalo"] = m["intervalo"].astype(str).str[:5]
    largo = m.melt(id_vars=["fase", "linea", "estacion_txt", "acceso", "intervalo"],
                   value_vars=dias, var_name="fecha", value_name="validaciones")
    largo["fecha"] = pd.to_datetime(largo.fecha).dt.strftime("%Y-%m-%d")
    largo["validaciones"] = pd.to_numeric(largo.validaciones, errors="coerce").fillna(0).astype("int64")
    largo["estacion_cod"], largo["estacion"] = da.separar_codigo(largo.estacion_txt)
    largo["hora"] = largo.intervalo.str[:2].astype(int)
    largo = largo.drop(columns="estacion_txt")

    mes = largo.fecha.min()[:7].replace("-", "")
    for tabla in ("res_acceso_15min", "res_estacion_dia"):
        (da.AGREGADOS / tabla).mkdir(parents=True, exist_ok=True)
    cols = ["fecha", "fase", "linea", "estacion_cod", "estacion", "acceso", "intervalo", "hora", "validaciones"]
    largo[cols].to_parquet(da.AGREGADOS / "res_acceso_15min" / f"{mes}.parquet", index=False)
    (largo.groupby(["fecha", "estacion_cod", "estacion"], as_index=False).validaciones.sum()
     .to_parquet(da.AGREGADOS / "res_estacion_dia" / f"{mes}.parquet", index=False))
    return f"{mes} · {largo.validaciones.sum():,} validaciones · {largo.fecha.nunique()} días"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--desde", help="AAAA-MM")
    ap.add_argument("--hasta", help="AAAA-MM")
    ap.add_argument("--archivo", type=Path, help="convertir un Excel ya bajado")
    a = ap.parse_args()

    if a.archivo:
        print(convertir(a.archivo))
        return 0

    meses = pd.period_range(a.desde, a.hasta, freq="M")
    enlaces = {}
    for anio in sorted({p.year for p in meses}):
        enlaces[anio] = enlaces_del_anio(anio)
        time.sleep(30)
    try:
        for p in meses:
            url = enlaces[p.year].get(p.month)
            if not url:
                print(f"{p} · no publicado")
                continue
            destino = CRUDOS / urllib.parse.unquote(url.rsplit("/", 1)[-1])
            if not destino.exists():
                estado, tam = da.bajar(url, destino)
                print(f"{p} · {estado} · {tam / 1e6:.1f} MB", flush=True)
                if estado != "ok":
                    continue
                time.sleep(da.PAUSA_S)
            print("   " + convertir(destino), flush=True)
    except da.PortalFrena as e:
        print(f"⛔ Detenido: el portal sigue frenando ({e}).")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
