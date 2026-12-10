"""Exporta, desde los agregados locales, los archivos livianos que lee el tablero de validaciones.

Lee `val_estacion_dia` y `val_estacion_hora_perfil` (salidas de `descargar_agregar.py`) y
escribe en `public/datos/validaciones/`:

    estaciones.csv       una fila por estación: promedios en día hábil y días con datos
    estacion_dia.csv     fecha × estación: validaciones, tarjetas distintas y con valor 0
    perfil_hora.csv      estación × tipo de día × hora: validaciones promedio por día
    perfil_tarjeta.csv   estación × perfil de tarjeta: validaciones y porcentaje
    meta.json            periodo, días incluidos y faltantes, festivos y fecha de generación

Todo son conteos por estación: no sale ningún código de tarjeta, torniquete ni saldo.
El diccionario de estos archivos está en `docs/validaciones-diccionario.md`.

    python3 scripts/validaciones/exportar_sitio.py --desde 2026-07-01 --hasta 2026-11-30
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

import holidays
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
AGREGADOS = Path(os.environ.get("TM_AGREGADOS", RAIZ / "datos-locales" / "agregados"))
SALIDA = RAIZ / "public" / "datos" / "validaciones"
FUENTE = "https://validaciones.datosabiertos.transmilenio.gov.co/"

NOMBRES_PERFIL = {"Anonymous": "Anónima"}


def leer(tabla: str, desde: str, hasta: str) -> pd.DataFrame:
    archivos = sorted((AGREGADOS / tabla).glob("*.parquet"))
    archivos = [a for a in archivos if desde.replace("-", "") <= a.stem <= hasta.replace("-", "")]
    if not archivos:
        raise SystemExit(f"No hay archivos de {tabla} entre {desde} y {hasta} en {AGREGADOS}")
    return pd.concat((pd.read_parquet(a) for a in archivos), ignore_index=True)


def tipo_de_dia(fechas: pd.Series, festivos: set[date]) -> pd.Series:
    f = pd.to_datetime(fechas)
    es_festivo = f.dt.date.isin(festivos)
    return pd.Series(
        ["domingo_festivo" if (fe or d == 6) else "sabado" if d == 5 else "habil"
         for fe, d in zip(es_festivo, f.dt.day_of_week)],
        index=fechas.index,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desde", required=True, help="AAAA-MM-DD")
    ap.add_argument("--hasta", required=True, help="AAAA-MM-DD")
    args = ap.parse_args()

    d0, d1 = date.fromisoformat(args.desde), date.fromisoformat(args.hasta)
    festivos = {d for d in holidays.Colombia(years=range(d0.year, d1.year + 1)) if d0 <= d <= d1}

    dia = leer("val_estacion_dia", args.desde, args.hasta)
    dia["tipo_dia"] = tipo_de_dia(dia.fecha, festivos)

    hora = leer("val_estacion_hora_perfil", args.desde, args.hasta)
    hora["tipo_dia"] = tipo_de_dia(hora.fecha, festivos)

    SALIDA.mkdir(parents=True, exist_ok=True)

    # estacion_dia.csv
    cols = ["fecha", "estacion_cod", "tipo_dia", "validaciones", "tarjetas_distintas", "con_valor_cero"]
    dia.sort_values(["estacion_cod", "fecha"])[cols].to_csv(SALIDA / "estacion_dia.csv", index=False)

    # estaciones.csv: nombre y línea más frecuentes de cada código
    nombres = (hora.groupby(["estacion_cod", "estacion", "linea"]).validaciones.sum().reset_index()
               .sort_values("validaciones", ascending=False).drop_duplicates("estacion_cod"))
    habil = dia[dia.tipo_dia == "habil"]
    resumen = (habil.groupby("estacion_cod")
               .agg(val_promedio_habil=("validaciones", "mean"),
                    tarjetas_promedio_habil=("tarjetas_distintas", "mean"))
               .reset_index())
    dias_datos = dia.groupby("estacion_cod").fecha.nunique().rename("dias_con_datos").reset_index()
    est = (nombres[["estacion_cod", "estacion", "linea"]]
           .merge(dias_datos, on="estacion_cod", how="left")
           .merge(resumen, on="estacion_cod", how="left"))
    est["linea"] = est.linea.str.replace(r"^\(\d+\)\s*", "", regex=True)
    est["val_por_tarjeta_habil"] = (est.val_promedio_habil / est.tarjetas_promedio_habil).round(2)
    est["val_promedio_habil"] = est.val_promedio_habil.round(0).astype("Int64")
    est["tarjetas_promedio_habil"] = est.tarjetas_promedio_habil.round(0).astype("Int64")
    est.sort_values("val_promedio_habil", ascending=False).to_csv(SALIDA / "estaciones.csv", index=False)

    # perfil_hora.csv: promedio por día del tipo, contando como 0 las horas sin validaciones
    por_hora = hora.groupby(["estacion_cod", "fecha", "tipo_dia", "hora"]).validaciones.sum()
    tabla = por_hora.unstack("hora", fill_value=0)
    prom = tabla.groupby(["estacion_cod", "tipo_dia"]).mean()
    perfil_hora = (prom.stack().rename("validaciones_promedio").round(1).reset_index()
                   .query("validaciones_promedio > 0"))
    perfil_hora.to_csv(SALIDA / "perfil_hora.csv", index=False)

    # perfil_tarjeta.csv
    hora["perfil"] = hora.perfil.str.replace(r"^\(\d+\)\s*", "", regex=True).replace(NOMBRES_PERFIL)
    pt = hora.groupby(["estacion_cod", "perfil"]).validaciones.sum().reset_index()
    pt["porcentaje"] = (100 * pt.validaciones / pt.groupby("estacion_cod").validaciones.transform("sum")).round(2)
    pt.sort_values(["estacion_cod", "validaciones"], ascending=[True, False]).to_csv(
        SALIDA / "perfil_tarjeta.csv", index=False)

    # meta.json
    todos = pd.date_range(d0, d1).strftime("%Y-%m-%d")
    presentes = set(dia.fecha.unique())
    meta = {
        "fuente": FUENTE,
        "componente": "troncal",
        "desde": args.desde,
        "hasta": args.hasta,
        "dias_incluidos": len(presentes),
        "dias_faltantes": [d for d in todos if d not in presentes],
        "festivos": sorted(d.isoformat() for d in festivos),
        "estaciones": int(est.estacion_cod.nunique()),
        "validaciones_total": int(dia.validaciones.sum()),
        "generado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
    }
    (SALIDA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")

    for f in sorted(SALIDA.iterdir()):
        print(f"{f.name:22} {f.stat().st_size / 1024:8.0f} KB")
    print(f"{meta['dias_incluidos']} días, {meta['estaciones']} estaciones; faltan {len(meta['dias_faltantes'])} días")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
