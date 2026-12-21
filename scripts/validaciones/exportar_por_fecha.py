"""Exporta las validaciones de cada estación por fecha y hora, para escoger un día en /validaciones/comparar.

El cubo del explorador (`exportar_explorador.py`) suma por mes y día de la semana, así que no deja ver
un día suelto. Este script escribe, para cada estación de `public/datos/explorador/estaciones.csv`,
un archivo `public/datos/explorador/por_fecha/<i>.csv` con las columnas

    f  día, contado desde `desde` (0 = el primer día)
    h  hora (0–23)
    v  validaciones de esa hora, sumando todos los perfiles

y `por_fecha/fechas.json` con el rango y las fechas que tienen datos. La página baja solo los archivos
de las estaciones que se comparan (unos 40 KB cada uno). No sale ningún código de tarjeta ni perfil.

Corre después de `exportar_explorador.py`, porque usa su índice de estaciones (`i`):

    TM_AGREGADOS=../validaciones/agregados \\
    ../.venv/bin/python scripts/validaciones/exportar_por_fecha.py --desde 2026-07-01 --hasta 2026-11-30
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
AGREGADOS = Path(os.environ.get("TM_AGREGADOS", RAIZ / "datos-locales" / "agregados"))
EXPLORADOR = RAIZ / "public" / "datos" / "explorador"
SALIDA = EXPLORADOR / "por_fecha"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desde", required=True, help="AAAA-MM-DD")
    ap.add_argument("--hasta", required=True, help="AAAA-MM-DD")
    args = ap.parse_args()
    d0 = date.fromisoformat(args.desde)

    est = pd.read_csv(EXPLORADOR / "estaciones.csv", dtype={"estacion_cod": str})
    idx = dict(zip(est.estacion_cod, est.i))

    archivos = [a for a in sorted((AGREGADOS / "val_estacion_hora_perfil").glob("*.parquet"))
                if args.desde.replace("-", "") <= a.stem <= args.hasta.replace("-", "")]
    if not archivos:
        raise SystemExit(f"No hay agregados entre {args.desde} y {args.hasta} en {AGREGADOS}")
    partes = []
    for a in archivos:
        t = pd.read_parquet(a, columns=["fecha", "estacion_cod", "hora", "validaciones"])
        t = t[t.estacion_cod.isin(idx)]
        partes.append(t.groupby(["fecha", "estacion_cod", "hora"]).validaciones.sum().reset_index())
    vh = pd.concat(partes, ignore_index=True)
    vh = vh[vh.validaciones > 0]
    vh["f"] = (pd.to_datetime(vh.fecha) - pd.Timestamp(d0)).dt.days.astype(int)
    vh["e"] = vh.estacion_cod.map(idx)

    SALIDA.mkdir(parents=True, exist_ok=True)
    for viejo in SALIDA.glob("*.csv"):
        viejo.unlink()
    for e, g in vh.groupby("e"):
        (g[["f", "hora", "validaciones"]].rename(columns={"hora": "h", "validaciones": "v"})
         .sort_values(["f", "h"]).to_csv(SALIDA / f"{e}.csv", index=False))

    fechas = sorted(vh.fecha.astype(str).unique())
    (SALIDA / "fechas.json").write_text(json.dumps(
        {"desde": args.desde, "hasta": args.hasta, "fechas": fechas}, ensure_ascii=False) + "\n")

    total = sum(f.stat().st_size for f in SALIDA.iterdir())
    print(f"{vh.e.nunique()} estaciones; {len(fechas)} fechas; {vh.validaciones.sum():,} validaciones; "
          f"{total / 1024:.0f} KB en {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
