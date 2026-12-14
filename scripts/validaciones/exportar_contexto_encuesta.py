"""Contexto de validaciones para la página de la encuesta 2025 (/validaciones/encuesta).

Para cada una de las 20 estaciones priorizadas:
  - validaciones promedio por hora en día hábil, de junio a septiembre de 2025 (resúmenes
    mensuales del portal de validaciones, el periodo de campo de la encuesta);
  - encuestas que empezaron en cada hora (hora de inicio de Kobo; la jornada de la tarde
    está digitada en 12 h: «2:xx» es 14:xx);
  - validaciones promedio en día hábil, % en hora pico y, de julio a noviembre de 2026,
    % de tarjetas anónimas y con subsidio (los resúmenes mensuales no traen perfil).

Solo salen agregados: nada de encuestadores, barrios ni registros individuales.

Uso, desde la raíz del repo:
  TM_AGREGADOS=../validaciones/agregados \\
  TM_ENCUESTA_KOBO=../diccionarios/insumos/2025/depurada_2025.xlsx \\
  TM_ENCUESTA_2025=../diccionarios/insumos/2025/datos_encuestas_2025.xlsx \\
  ../.venv/bin/python scripts/validaciones/exportar_contexto_encuesta.py
Salida: public/datos/explorador/encuesta_contexto.json
"""
import json
import os
from pathlib import Path

import holidays
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
AGREGADOS = Path(os.environ.get("TM_AGREGADOS", RAIZ / "datos-locales" / "agregados"))
KOBO = Path(os.environ.get("TM_ENCUESTA_KOBO", RAIZ / "datos-locales" / "depurada_2025.xlsx"))
PUBLICA = Path(os.environ.get("TM_ENCUESTA_2025", RAIZ / "datos-locales" / "datos_encuestas_2025.xlsx"))
DATOS = RAIZ / "public" / "datos"
SALIDA = DATOS / "explorador" / "encuesta_contexto.json"

MESES = ["202506", "202507", "202508", "202509"]
JORNADAS = [{"nombre": "Jornada de la mañana", "desde": 9, "hasta": 12},
            {"nombre": "Jornada de la tarde", "desde": 14, "hasta": 17}]
PICO = set(range(5, 9)) | set(range(16, 19))  # mismas franjas de src/lib/segmentos.js
SUBSIDIO = {"Apoyo Ciudadano", "Apoyo Ciudadano Reexpedición", "Adulto Mayor", "Discapacidad"}
NOMBRE_2025 = {"Av. 1 de Mayo": "Av 1 de Mayo"}


def main():
    est = pd.read_csv(DATOS / "explorador" / "estaciones.csv", dtype={"estacion_cod": str})
    prio = est[est.priorizada == 1]
    idx = dict(zip(prio.estacion_cod, prio.i))
    cod = {NOMBRE_2025.get(n, n): c for n, c in zip(prio.nombre_corto, prio.estacion_cod)}

    # ------------------------------------------------ validaciones por hora, día hábil, jun–sep 2025
    v = pd.concat([pd.read_parquet(AGREGADOS / "res_acceso_15min" / f"{m}.parquet",
                                   columns=["fecha", "estacion_cod", "hora", "validaciones"]) for m in MESES])
    v = v[v.estacion_cod.isin(idx)]
    v["fecha"] = pd.to_datetime(v.fecha)
    festivos = set(holidays.Colombia(years=[2025]).keys())
    habil = (v.fecha.dt.day_of_week < 5) & ~v.fecha.dt.date.isin(festivos)
    v = v[habil]
    dias = v.groupby("estacion_cod").fecha.nunique()
    hora = v.groupby(["estacion_cod", "hora"]).validaciones.sum().unstack(fill_value=0).reindex(columns=range(24), fill_value=0)
    prom_hora = hora.div(dias, axis=0)

    # ------------------------------------------------ hora de inicio de las encuestas (Kobo)
    k = pd.read_excel(KOBO)
    est_col = [c for c in k.columns if str(c).strip().startswith("Estación")][0]
    hi_col = [c for c in k.columns if str(c).strip() == "Hora Inicio"][0]
    pub = pd.read_excel(PUBLICA, sheet_name="encuestas")
    corto = dict(pub[["estacion", "Nombre estación"]].drop_duplicates().values)
    h = pd.to_numeric(k[hi_col].astype(str).str[:2], errors="coerce")
    tarde_12h = (k["Horario"] == "2 pm") & h.between(1, 6)
    h = h.where(~tarde_12h, h + 12)
    enc = pd.DataFrame({"cod": k[est_col].map(corto).map(cod), "h": h}).dropna()
    if enc.empty:
        raise SystemExit("No se pudo leer la hora de inicio de las encuestas")
    enc_hora = enc.groupby(["cod", "h"]).size().unstack(fill_value=0).reindex(columns=range(24), fill_value=0)

    # ------------------------------------------------ perfil de tarjeta 2026
    perf = pd.read_csv(DATOS / "validaciones" / "perfil_tarjeta.csv", dtype={"estacion_cod": str})
    anon = perf[perf.perfil == "Anónima"].set_index("estacion_cod").porcentaje
    sub = perf[perf.perfil.isin(SUBSIDIO)].groupby("estacion_cod").porcentaje.sum()

    estaciones = {}
    for c, i in idx.items():
        vh = prom_hora.loc[c]
        total = vh.sum()
        estaciones[str(int(i))] = {
            "val_hora": [round(x, 1) for x in vh],
            "enc_hora": [int(x) for x in enc_hora.loc[c]] if c in enc_hora.index else [0] * 24,
            "val_dia": round(total),
            "pct_pico": round(100 * vh[list(PICO)].sum() / total, 1),
            "pct_anonima": round(float(anon.get(c, float("nan"))), 1),
            "pct_subsidio": round(float(sub.get(c, float("nan"))), 1),
        }

    salida = {
        "periodo_validaciones": "días hábiles de junio a septiembre de 2025",
        "periodo_perfil": "julio a noviembre de 2026",
        "jornadas": JORNADAS,
        "encuestas_con_hora": int(len(enc)),
        "estaciones": estaciones,
    }
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")))

    # Control: cobertura de las jornadas en las 20 estaciones juntas.
    tot = prom_hora.sum()
    horas_j = [h for j in JORNADAS for h in range(j["desde"], j["hasta"])]
    en_jornada = tot.loc[horas_j].sum()
    enc_tot = enc_hora.sum()
    print(f"{SALIDA.relative_to(RAIZ)}: {len(estaciones)} estaciones, {len(enc)} encuestas con hora")
    print(f"validaciones en las jornadas: {100 * en_jornada / tot.sum():.1f} %; de 5 a 9: {100 * tot.loc[range(5, 9)].sum() / tot.sum():.1f} %")
    print(f"encuestas antes de las 9: {int(enc_tot.loc[range(9)].sum())}; en las jornadas: "
          f"{100 * enc_tot.loc[horas_j].sum() / enc_tot.sum():.1f} %")


if __name__ == "__main__":
    main()
