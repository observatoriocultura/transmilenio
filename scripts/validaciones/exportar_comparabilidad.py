"""Exporta a un JSON lo que muestra el tablero local de comparabilidad de los pares.

Usa las funciones de `comparabilidad.py` sobre los agregados de julio a noviembre y escribe
`transmilenio/public/datos/comparabilidad/comparabilidad.json`. Alcance (correo de David
Gómez, 2026-12-10): los 3 pares de la segunda etapa más Universidades, y solo el flujo de
pasajeros (validaciones); por eso el ordenamiento de parecido deja por fuera la carga por
torniquete.

OJO: trae los pares del convenio. No se sube al repo público sin decisión del equipo.

    TM_AGREGADOS=<agregados> python scripts/validaciones/exportar_comparabilidad.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import comparabilidad as c  # noqa: E402

DESDE, HASTA = "2026-07-01", "2026-11-30"
SALIDA = AQUI.parents[1] / "public" / "datos" / "comparabilidad" / "comparabilidad.json"
BLOQUES_FLUJO = ("volumen", "horario", "fin_de_semana", "perfiles")
UNIVERSIDADES = "06111"

# Prueba del código de tarjeta (verificar_hash.py, 2026-12-10, archivos del 1 y 2 de diciembre).
HASH = {
    "dia_1": "2026-12-01", "dia_2": "2026-12-02",
    "tarjetas_dia_1": 1086860, "repiten_dia_2": 657458,
    "pct_cambian_estacion_mismo_dia": 95.4,
}


def r(x, n=2):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    return round(float(x), n)


def desde(sem: pd.DataFrame, a: str, b: str, inicio: str) -> dict:
    s = sem[sem.index >= inicio]
    razon = s[a] / s[b]
    return {"semanas": int(razon.notna().sum()), "corr_semanal": r(s[a].corr(s[b])),
            "cv_razon_semanal_pct": r(razon.std() / razon.mean() * 100, 1), "razon_media": r(razon.mean()),
            "tendencia_razon_pct_mes": r((np.exp(np.polyfit(np.arange(len(razon)), np.log(razon.to_numpy()), 1)[0] * 52 / 12) - 1) * 100, 1)}


PICO = {5, 6, 7, 8, 16, 17, 18, 19}  # de 5 a 9 a. m. y de 4 a 8 p. m.


def estabilidad(r: pd.Series) -> dict:
    r = r.dropna()
    b = np.polyfit(np.arange(len(r)), np.log(r.to_numpy()), 1)[0]
    return {"cv_razon_semanal_pct": round(float(r.std() / r.mean() * 100), 1),
            "tendencia_razon_pct_mes": round(float((np.exp(b * 52 / 12) - 1) * 100), 1)}


def franjas() -> tuple[dict, pd.Series]:
    """Proporción semanal por franja (hora pico / fuera de pico), en días hábiles."""
    h = c.leer("val_estacion_hora_perfil", DESDE, HASTA)
    h = h[c.tipo_dia(h.fecha) == "habil"]
    h = h.assign(franja=np.where(h.hora.isin(PICO), "pico", "fuera_pico"))
    d = h.groupby(["fecha", "estacion_cod", "franja"]).validaciones.sum().reset_index()
    f = pd.to_datetime(d.fecha)
    d["semana"] = (f - pd.to_timedelta(f.dt.day_of_week, unit="D")).dt.strftime("%Y-%m-%d")
    sem = d.groupby(["semana", "estacion_cod", "franja"]).agg(v=("validaciones", "mean"), n=("fecha", "nunique")).reset_index()
    sem = sem[sem.n >= 3]
    tot = d.groupby(["estacion_cod", "franja"]).validaciones.sum().unstack()
    pct_pico = tot.pico / tot.sum(axis=1) * 100
    por = {}
    for fr in ("pico", "fuera_pico"):
        por[fr] = sem[sem.franja == fr].pivot(index="semana", columns="estacion_cod", values="v")
    return por, pct_pico


VENTANA = 4  # semanas antes y después en la prueba placebo y en el efecto mínimo detectable


def placebo_y_mde(razon: pd.Series) -> dict:
    """Prueba placebo y efecto mínimo detectable sobre la proporción semanal (en logaritmo).

    Placebo: en cada semana posible se simula una intervención y se compara el promedio de las VENTANA
    semanas siguientes con el de las VENTANA anteriores. El «efecto» es significativo si supera
    1,96 × σ × √(2/VENTANA), con σ la desviación estándar de la proporción semanal en el periodo.
    Efecto mínimo detectable (80 % de potencia, 5 % de significancia): 2,80 × σ × √(2/VENTANA).
    """
    lr = np.log(razon.dropna())
    sd = lr.std()
    k = VENTANA
    lim = 1.96 * sd * np.sqrt(2 / k)
    fechas = []
    for t in range(k, len(lr) - k + 1):
        dif = lr.iloc[t:t + k].mean() - lr.iloc[t - k:t].mean()
        fechas.append({"semana": lr.index[t], "efecto_pct": round(float((np.exp(dif) - 1) * 100), 1),
                       "supera": bool(abs(dif) > lim)})
    return {
        "ventana_semanas": k,
        "limite_pct": round(float((np.exp(lim) - 1) * 100), 1),
        "fechas": fechas,
        "n_fechas": len(fechas),
        "n_supera": sum(f["supera"] for f in fechas),
        "max_efecto_pct": round(max(abs(f["efecto_pct"]) for f in fechas), 1),
        "mde_pct": round(float((np.exp(2.80 * sd * np.sqrt(2 / k)) - 1) * 100), 1),
    }


def main() -> None:
    ind, ph = c.indicadores(DESDE, HASTA)
    par = c.pares(ind, ph, DESDE, HASTA)
    sem_idx, tend = c.tendencia(DESDE, HASTA)
    mensual = c.estabilidad(DESDE, HASTA)
    puestos, _, _ = c.similitud(DESDE, HASTA, usar=BLOQUES_FLUJO)
    par = par.merge(tend, on=["tratamiento", "control"]).merge(puestos, on=["tratamiento", "control"])
    por_franja, pct_pico = franjas()
    # Las mismas medidas de volumen y horario desde el 17 de agosto
    ind17, ph17 = c.indicadores("2026-08-17", HASTA)
    par17 = c.pares(ind17, ph17, "2026-08-17", HASTA).set_index(["tratamiento", "control"])

    # Series semanales (promedio de días hábiles) en valores absolutos
    dia = c.leer("val_estacion_dia", DESDE, HASTA)
    dia = dia[c.tipo_dia(dia.fecha) == "habil"].copy()
    f = pd.to_datetime(dia.fecha)
    dia["semana"] = (f - pd.to_timedelta(f.dt.day_of_week, unit="D")).dt.strftime("%Y-%m-%d")
    sem = dia.groupby(["semana", "estacion_cod"]).agg(val=("validaciones", "mean"), n=("fecha", "nunique"))
    sem = sem[sem.n >= 3].val.unstack()

    codigos = {nombre: cod for cod, nombre in c.PRIORIZADAS.items()}
    estaciones = sorted({cod for _, _, a, b in c.PARES for cod in (a, b)} | {UNIVERSIDADES})

    def estacion(cod):
        i = ind.loc[cod]
        return {
            "nombre": c.PRIORIZADAS[cod],
            "dias_habiles": int(i.dias_habiles),
            "val_habil": r(i.val_habil_media, 0),
            "cv_habil_pct": r(i.cv_habil * 100, 1),
            "razon_sabado": r(i.razon_sabado),
            "razon_domingo": r(i.razon_domingo_festivo),
            "hora_pico": int(i.hora_pico),
            "pct_hora_pico": r(i.pct_hora_pico, 1),
            "pct_5a9": r(i.pct_5a9, 1),
            "pct_16a20": r(i.pct_16a20, 1),
            "perfiles": {k: r(i.get(f"pct_{k}"), 1) for k in
                         ("adulto", "anonima", "adulto_mayor", "apoyo_ciudadano", "discapacidad", "adulto_pv")},
            "horario": [r(ph.loc[cod].get(h, 0), 2) for h in range(24)],
            "semanal": [r(v, 0) for v in sem[cod].tolist()],
        }

    pares = []
    for _, p in par.iterrows():
        a, b = codigos[p.tratamiento], codigos[p.control]
        m = mensual[(mensual.tratamiento == p.tratamiento) & (mensual.control == p.control)]
        pares.append({
            "id": f"{a}-{b}",
            "tratamiento": a, "control": b,
            "razon_volumen": r(p.razon_volumen),
            "dif_horario_pp": r(p.dif_perfil_horario_pp, 1),
            "corr_semanal": r(p.corr_semanal),
            "cv_razon_semanal_pct": r(p.cv_razon_semanal_pct, 1),
            "tendencia_razon_pct_mes": r(p.tendencia_razon_pct_mes, 1),
            "tendencia_trat_pct_mes": r(p.tendencia_trat_pct_mes, 1),
            "tendencia_ctrl_pct_mes": r(p.tendencia_ctrl_pct_mes, 1),
            "razon_semanal": [r(x, 3) for x in (sem[a] / sem[b]).tolist()],
            # Las mismas medidas desde la semana del 17 de agosto (después del salto de Alcalá)
            "desde_17_ago": desde(sem, a, b, "2026-08-17") | {
                "razon_volumen": r(par17.loc[(p.tratamiento, p.control)].razon_volumen),
                "dif_horario_pp": r(par17.loc[(p.tratamiento, p.control)].dif_perfil_horario_pp, 1)},
            "placebo": {"todo": placebo_y_mde(sem[a] / sem[b]),
                        "desde_17_ago": placebo_y_mde((sem[a] / sem[b])[sem.index >= "2026-08-17"])},
            "franjas": {fr: {"todo": estabilidad(t[a] / t[b]),
                             "desde_17_ago": estabilidad((t[a] / t[b])[t.index >= "2026-08-17"])}
                        for fr, t in por_franja.items()},
            "pct_pico": [round(float(pct_pico[a]), 1), round(float(pct_pico[b]), 1)],
            "mensual": [{"mes": x.mes, "razon_volumen": r(x.razon_volumen), "dif_horario_pp": r(x.dif_perfil_horario_pp, 1)}
                        for x in m.itertuples()],
            "puesto_control": int(p.puesto_control),
            "estaciones_comparadas": int(p.estaciones_comparadas),
            "puesto_min": int(p.puesto_min_sin_un_bloque),
            "puesto_max": int(p.puesto_max_sin_un_bloque),
            "mas_parecidas": p.mas_parecidas,
        })

    # Universidades: por día de la semana, por mes y mañana/tarde
    u = dia[dia.estacion_cod == UNIVERSIDADES].copy()
    fu = pd.to_datetime(u.fecha)
    por_dia = u.groupby(fu.dt.day_of_week).validaciones.agg(["mean", "std", "count"])
    por_mes = u.groupby(fu.dt.strftime("%Y-%m")).validaciones.mean()
    universidades = {
        "por_dia_semana": [{"dia": int(k), "media": r(v["mean"], 0), "cv_pct": r(v["std"] / v["mean"] * 100, 1),
                            "dias": int(v["count"])} for k, v in por_dia.iterrows()],
        "por_mes": [{"mes": k, "media": r(v, 0)} for k, v in por_mes.items()],
    }

    datos = {
        "desde": DESDE, "hasta": HASTA,
        "semanas": sem.index.tolist(),
        "estaciones": {cod: estacion(cod) for cod in estaciones},
        "pares": pares,
        "universidades": universidades,
        "hash": HASH,
        "bloques_parecido": list(BLOQUES_FLUJO),
        "generado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
    }
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n")
    print(f"{SALIDA} · {SALIDA.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
