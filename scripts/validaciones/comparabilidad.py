"""Comparabilidad de las estaciones priorizadas y de los pares del convenio.

Lee los agregados diarios de `agregados/` (los que deja `descargar_agregar.py`)
y calcula, para cada estación priorizada, indicadores de volumen, ritmo semanal,
perfil horario, perfil de usuario y carga por torniquete. Después pone lado a
lado las dos estaciones de cada par y revisa tres cosas más:

  - tendencia semanal: si las dos estaciones del par se mueven juntas semana a semana
    (la razón entre ellas debería mantenerse para un diseño de diferencias en diferencias);
  - estabilidad mensual: si las diferencias del par se sostienen mes a mes;
  - similitud: entre todas las estaciones del troncal, en qué puesto queda el control
    de cada par frente a su estación de tratamiento, y cuáles son las más parecidas.

Solo usa agregados: ninguna salida trae códigos de tarjeta.

    TM_AGREGADOS=<agregados> python scripts/validaciones/comparabilidad.py --desde 2026-08-01 --hasta 2026-11-30
"""

from __future__ import annotations

import argparse
import os
from datetime import date
from pathlib import Path

import holidays
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
AGREGADOS = Path(os.environ.get("TM_AGREGADOS", RAIZ / "datos-locales" / "agregados"))
SALIDAS = Path(os.environ.get("TM_SALIDAS", RAIZ / "datos-locales" / "salidas"))
# Capa de estaciones troncales de TransMilenio (datos abiertos), con vagones, accesos, largo y ancho.
CAPA_ESTACIONES = Path(os.environ.get("TM_CAPA_ESTACIONES", RAIZ / "datos-locales" / "estaciones_troncales.csv"))

# Código de estación en los datos de validaciones → nombre del glosario.
# Los códigos se confirmaron contra la capa de estaciones troncales (num_est).
PRIORIZADAS = {
    "02200": "Alcalá",
    "10002": "Av. 1 de Mayo",
    "05100": "Banderas",
    "05002": "Biblioteca Tintal",
    "02300": "Calle 100",
    "07102": "Calle 75 Zona M",
    "09005": "Danubio",
    "09001": "Molinos",
    "04108": "Polo",
    "10000": "Portal 20 de Julio",
    "04000": "Portal 80",
    "05000": "Portal Américas",
    "06000": "Portal El Dorado",
    "02000": "Portal Norte",
    "03000": "Portal Suba",
    "07000": "Portal Sur",
    "08000": "Portal Tunal",
    "09000": "Portal Usme",
    "10006": "San Victorino",
    "07504": "Terreros",
    # fuera de las 20; se compara consigo misma en la segunda etapa
    "06111": "Universidades",
}

# (etapa, comportamiento o uso, tratamiento, control). Correo de Paula, 2026-12-09.
# Solo los de la segunda etapa: los de la primera (Pepe Sierra – Calle 146 y
# Molinos – Terreros) salen del ejercicio (correo de David Gómez, 2026-12-10).
PARES = [
    ("Segunda etapa", "por asignar", "02200", "02300"),
    ("Segunda etapa", "por asignar", "09005", "09001"),
    ("Segunda etapa", "por asignar", "04000", "09000"),
]

# Festivos de Colombia (paquete `holidays`, el mismo del tablero de transmilenio/).
# Una lista fija anterior no traía el 13 de julio de 2026 (Virgen de Chiquinquirá), que en
# los datos tiene volumen de festivo: 495 mil validaciones frente a 1,7 millones de un lunes.
FESTIVOS = set(holidays.Colombia(years=[2026, 2027]))

# Prefijos de código que no son estaciones de pasajeros (corrales de buses).
NO_ESTACION = ("50", "57")
# Mínimo de validaciones por día hábil para entrar en la comparación de similitud.
MIN_VAL_SIMILITUD = 2000

PERFILES = {
    "(001) Adulto": "adulto",
    "(001) Anonymous": "anonima",
    "(002) Adulto Mayor": "adulto_mayor",
    "(006) Apoyo Ciudadano": "apoyo_ciudadano",
    "(009) Apoyo Ciudadano Reexpedición": "apoyo_ciudadano",
    "(101) Adulto PV": "adulto_pv",
    "(005) Discapacidad": "discapacidad",
}


def leer(tabla: str, desde: str, hasta: str, columnas=None, todas: bool = False) -> pd.DataFrame:
    """Días de una tabla entre dos fechas. Por defecto, solo las estaciones priorizadas;
    con todas=True, todas las estaciones del troncal (sin bicicleteros ni corrales)."""
    d0, d1 = desde.replace("-", ""), hasta.replace("-", "")
    archivos = sorted(p for p in (AGREGADOS / tabla).glob("*.parquet") if d0 <= p.stem <= d1)
    if not archivos:
        raise SystemExit(f"No hay archivos de {tabla} entre {desde} y {hasta}")
    df = pd.concat((pd.read_parquet(p, columns=columnas) for p in archivos), ignore_index=True)
    if not todas:
        return df[df.estacion_cod.isin(PRIORIZADAS)]
    no_estacion = df.estacion_cod.str[:2].isin(NO_ESTACION) | df.estacion.str.contains("Bicicletero", case=False)
    return df[~no_estacion]


def tipo_dia(fechas: pd.Series) -> pd.Series:
    f = pd.to_datetime(fechas)
    tipo = pd.Series("habil", index=fechas.index)
    tipo[f.dt.day_of_week == 5] = "sabado"
    tipo[(f.dt.day_of_week == 6) | f.dt.date.isin(FESTIVOS)] = "domingo_festivo"
    return tipo


def indicadores(desde: str, hasta: str, todas: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    dia = leer("val_estacion_dia", desde, hasta, todas=todas)
    nombres = dia.groupby("estacion_cod").estacion.first().to_dict() | PRIORIZADAS
    dia["tipo"] = tipo_dia(dia.fecha)
    hab = dia[dia.tipo == "habil"]

    g = hab.groupby("estacion_cod")
    out = pd.DataFrame({
        "dias_habiles": g.fecha.nunique(),
        "val_habil_media": g.validaciones.mean(),
        "cv_habil": g.validaciones.std() / g.validaciones.mean(),
        "tarjetas_habil_media": g.tarjetas_distintas.mean(),
        "pct_valor_cero": g.con_valor_cero.sum() / g.validaciones.sum() * 100,
    })
    out["val_por_tarjeta"] = out.val_habil_media / out.tarjetas_habil_media
    for t in ("sabado", "domingo_festivo"):
        out[f"razon_{t}"] = dia[dia.tipo == t].groupby("estacion_cod").validaciones.mean() / out.val_habil_media

    # Perfil horario y perfil de usuario (días hábiles)
    hp = leer("val_estacion_hora_perfil", desde, hasta, todas=todas)
    hp = hp[tipo_dia(hp.fecha) == "habil"]
    hora = hp.groupby(["estacion_cod", "hora"]).validaciones.sum().unstack(fill_value=0)
    perfil_horario = hora.div(hora.sum(axis=1), axis=0) * 100
    out["hora_pico"] = perfil_horario.idxmax(axis=1)
    out["pct_hora_pico"] = perfil_horario.max(axis=1)
    out["pct_5a9"] = perfil_horario[[h for h in range(5, 9) if h in perfil_horario]].sum(axis=1)
    out["pct_16a20"] = perfil_horario[[h for h in range(16, 20) if h in perfil_horario]].sum(axis=1)

    hp["grupo"] = hp.perfil.map(PERFILES).fillna("otro")
    per = hp.groupby(["estacion_cod", "grupo"]).validaciones.sum().unstack(fill_value=0)
    per = per.div(per.sum(axis=1), axis=0) * 100
    out = out.join(per.add_prefix("pct_"))

    # Torniquetes y carga en la hora pico de cada estación (días hábiles)
    dh = leer("val_dispositivo_hora", desde, hasta, todas=todas)
    dh = dh[tipo_dia(dh.fecha) == "habil"]
    out["torniquetes"] = dh.groupby(["estacion_cod", "fecha"]).dispositivo.nunique().groupby("estacion_cod").median()
    por_hora = dh.groupby(["estacion_cod", "fecha", "hora"]).agg(
        val=("validaciones", "sum"), torn=("dispositivo", "nunique")).reset_index()
    por_hora = por_hora.merge(out.hora_pico.rename("hp"), left_on="estacion_cod", right_index=True)
    pico = por_hora[por_hora.hora == por_hora.hp]
    out["val_por_torniquete_hora_pico"] = (pico.val / pico.torn).groupby(pico.estacion_cod).mean()

    # Infraestructura (capa de estaciones troncales de TransMilenio)
    if CAPA_ESTACIONES.exists():
        capa = pd.read_csv(CAPA_ESTACIONES, dtype={"num_est": str})
        capa = capa.set_index("num_est")[["long_est", "ancho_est", "area_est", "num_vag", "num_acc"]]
        out = out.join(capa)

    out.insert(0, "estacion", out.index.map(nombres))
    return out.sort_values("val_habil_media", ascending=False), perfil_horario


def pares(ind: pd.DataFrame, perfil_horario: pd.DataFrame, desde: str, hasta: str) -> pd.DataFrame:
    dia = leer("val_estacion_dia", desde, hasta)
    dia = dia[tipo_dia(dia.fecha) == "habil"]
    serie = dia.pivot_table(index="fecha", columns="estacion_cod", values="validaciones")

    filas = []
    for etapa, uso, a, b in PARES:
        ia, ib = ind.loc[a], ind.loc[b]
        filas.append({
            "etapa": etapa,
            "comportamiento": uso,
            "tratamiento": PRIORIZADAS[a],
            "control": PRIORIZADAS[b],
            "val_habil_trat": ia.val_habil_media,
            "val_habil_ctrl": ib.val_habil_media,
            "razon_volumen": ia.val_habil_media / ib.val_habil_media,
            # Puntos porcentuales de validaciones que tendrían que cambiar de hora
            # para que los dos perfiles horarios fueran iguales (0 = idénticos).
            "dif_perfil_horario_pp": (perfil_horario.loc[a] - perfil_horario.loc[b]).abs().sum() / 2,
            "hora_pico_trat": ia.hora_pico,
            "hora_pico_ctrl": ib.hora_pico,
            "corr_diaria_habil": serie[a].corr(serie[b]),
            "razon_sabado_trat": ia.razon_sabado,
            "razon_sabado_ctrl": ib.razon_sabado,
            "pct_adulto_mayor_trat": ia.get("pct_adulto_mayor"),
            "pct_adulto_mayor_ctrl": ib.get("pct_adulto_mayor"),
            "pct_apoyo_trat": ia.get("pct_apoyo_ciudadano"),
            "pct_apoyo_ctrl": ib.get("pct_apoyo_ciudadano"),
            "pct_valor_cero_trat": ia.pct_valor_cero,
            "pct_valor_cero_ctrl": ib.pct_valor_cero,
            "torniquetes_trat": ia.torniquetes,
            "torniquetes_ctrl": ib.torniquetes,
            "val_torn_pico_trat": ia.val_por_torniquete_hora_pico,
            "val_torn_pico_ctrl": ib.val_por_torniquete_hora_pico,
        })
    return pd.DataFrame(filas)


# ---------------------------------------------------------------- tendencia semanal

def pendiente_mensual(serie: pd.Series) -> float:
    """Pendiente de una serie semanal positiva, en % por mes (regresión del logaritmo
    contra el número de semana; un mes = 4,35 semanas)."""
    y = np.log(serie.dropna())
    if len(y) < 4:
        return np.nan
    x = np.arange(len(serie))[serie.notna().to_numpy()]
    b = np.polyfit(x, y.to_numpy(), 1)[0]
    return (np.exp(b * 4.35) - 1) * 100


def tendencia(desde: str, hasta: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Promedio de validaciones de los días hábiles de cada semana (lunes a viernes, sin
    festivos), por estación, y para cada par la razón tratamiento / control semana a semana.

    Para diferencias en diferencias importa que esa razón se mantenga: si una estación
    crece y la otra no antes de intervenir, la diferencia posterior no se puede atribuir
    a la intervención."""
    dia = leer("val_estacion_dia", desde, hasta)
    dia = dia[tipo_dia(dia.fecha) == "habil"].copy()
    f = pd.to_datetime(dia.fecha)
    dia["semana"] = (f - pd.to_timedelta(f.dt.day_of_week, unit="D")).dt.date
    sem = dia.groupby(["semana", "estacion_cod"]).agg(val=("validaciones", "mean"), dias=("fecha", "nunique"))
    sem = sem[sem.dias >= 3].val.unstack()          # semanas con al menos 3 días hábiles
    indice = sem / sem.mean() * 100                  # 100 = promedio del periodo

    filas = []
    for etapa, uso, a, b in PARES:
        razon = sem[a] / sem[b]
        filas.append({
            "tratamiento": PRIORIZADAS[a],
            "control": PRIORIZADAS[b],
            "semanas": int(razon.notna().sum()),
            "corr_semanal": sem[a].corr(sem[b]),
            "tendencia_trat_pct_mes": pendiente_mensual(sem[a]),
            "tendencia_ctrl_pct_mes": pendiente_mensual(sem[b]),
            # Cuánto se mueve la razón entre las dos de una semana a otra (coef. de variación)
            "cv_razon_semanal_pct": razon.std() / razon.mean() * 100,
            # Si la razón crece o baja en el periodo (0 = tendencias paralelas)
            "tendencia_razon_pct_mes": pendiente_mensual(razon),
        })
    indice.insert(0, "n_estaciones", indice.notna().sum(axis=1))
    indice.columns = ["n_estaciones"] + [PRIORIZADAS[c] for c in indice.columns[1:]]
    return indice, pd.DataFrame(filas)


# ---------------------------------------------------------------- estabilidad mensual

def estabilidad(desde: str, hasta: str) -> pd.DataFrame:
    """Los indicadores de cada par calculados mes a mes, para ver si las diferencias se
    sostienen o dependen de un mes en particular."""
    filas = []
    for inicio in pd.date_range(desde, hasta, freq="MS"):
        fin = min(inicio + pd.offsets.MonthEnd(0), pd.Timestamp(hasta))
        d0, d1 = f"{inicio:%Y-%m-%d}", f"{fin:%Y-%m-%d}"
        try:
            ind, ph = indicadores(d0, d1)
        except SystemExit:
            continue
        if ind.dias_habiles.min() < 10:
            continue
        par = pares(ind, ph, d0, d1)
        par.insert(0, "mes", f"{inicio:%Y-%m}")
        filas.append(par)
    return pd.concat(filas, ignore_index=True) if filas else pd.DataFrame()


# ---------------------------------------------------------------- similitud

BLOQUES = ("volumen", "horario", "fin_de_semana", "perfiles", "carga_torniquete")


def similitud(desde: str, hasta: str, usar: tuple[str, ...] = BLOQUES) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Distancia entre todas las estaciones del troncal en cinco bloques:

      volumen            diferencia de logaritmos de las validaciones de un día hábil
      horario            puntos porcentuales de validaciones que cambiarían de hora
      fin_de_semana      distancia entre las razones sábado/hábil y domingo-festivo/hábil
      perfiles           puntos porcentuales de validaciones que cambiarían de perfil
      carga_torniquete   diferencia de logaritmos de las validaciones por torniquete en
                         la hora pico de cada estación

    Cada bloque se divide por su mediana entre todos los pares de estaciones, para que
    pesen igual, y la distancia total es el promedio de los cinco. 0 = idénticas; 1 = tan
    distintas como dos estaciones cualquiera del troncal. `usar` deja solo algunos bloques
    (por ejemplo, sin carga_torniquete para comparar solo el flujo de pasajeros)."""
    ind, ph = indicadores(desde, hasta, todas=True)
    ind = ind[ind.val_habil_media >= MIN_VAL_SIMILITUD]
    ph = ph.loc[ind.index]
    per = ind[[c for c in ind.columns if c.startswith("pct_") and c[4:] in set(PERFILES.values()) | {"otro"}]]
    per = per.fillna(0)
    cods = ind.index

    def l1(m: pd.DataFrame) -> np.ndarray:
        v = m.to_numpy()
        return np.abs(v[:, None, :] - v[None, :, :]).sum(axis=2) / 2

    def absdif(s: pd.Series) -> np.ndarray:
        v = s.to_numpy()
        return np.abs(v[:, None] - v[None, :])

    finde = ind[["razon_sabado", "razon_domingo_festivo"]].to_numpy()
    bloques = {
        "volumen": absdif(np.log(ind.val_habil_media)),
        "horario": l1(ph.fillna(0)),
        "fin_de_semana": np.sqrt(((finde[:, None, :] - finde[None, :, :]) ** 2).sum(axis=2)),
        "perfiles": l1(per),
        "carga_torniquete": absdif(np.log(ind.val_por_torniquete_hora_pico)),
    }
    triu = np.triu_indices(len(cods), 1)
    norm = {k: v / np.median(v[triu]) for k, v in bloques.items() if k in usar}
    total = sum(norm.values()) / len(norm)
    dist = pd.DataFrame(total, index=cods, columns=cods)
    nombre = ind.estacion

    def puesto(matriz: np.ndarray, a: str, b: str) -> int:
        fila = pd.Series(matriz[cods.get_loc(a)], index=cods).drop(a).sort_values()
        return int(fila.index.get_loc(b)) + 1

    # Puesto del control de cada par entre las estaciones más parecidas al tratamiento.
    # Sensibilidad: el puesto quitando un bloque a la vez (si cambia mucho, el parecido
    # depende de ese bloque).
    filas = []
    for etapa, uso, a, b in PARES:
        orden = dist.loc[a].drop(a).sort_values()
        top = orden.head(3)
        i, j = cods.get_loc(a), cods.get_loc(b)
        sin_uno = {k: puesto(sum(v for kk, v in norm.items() if kk != k) / (len(norm) - 1), a, b)
                   for k in usar}
        filas.append({
            "tratamiento": PRIORIZADAS[a],
            "control": PRIORIZADAS[b],
            "estaciones_comparadas": len(orden),
            "puesto_control": int(orden.index.get_loc(b)) + 1,
            "puesto_min_sin_un_bloque": min(sin_uno.values()),
            "puesto_max_sin_un_bloque": max(sin_uno.values()),
            "bloque_que_mas_pesa": max(sin_uno, key=lambda k: abs(sin_uno[k] - (orden.index.get_loc(b) + 1))),
            "distancia_control": orden[b],
            **{f"dist_{k}": norm[k][i, j] for k in usar},
            "mas_parecidas": "; ".join(f"{nombre[c]} ({d:.2f})" for c, d in top.items()),
        })
    puestos = pd.DataFrame(filas)

    # Las 5 más parecidas a cada estación priorizada
    vecinos = []
    for a in [c for c in PRIORIZADAS if c in cods]:
        orden = dist.loc[a].drop(a).sort_values().head(5)
        for k, (c, d) in enumerate(orden.items(), 1):
            vecinos.append({"estacion_cod": a, "estacion": PRIORIZADAS[a], "puesto": k,
                            "parecida_cod": c, "parecida": nombre[c],
                            "es_priorizada": c in PRIORIZADAS, "distancia": d})
    return puestos, pd.DataFrame(vecinos), dist.rename(index=nombre, columns=nombre)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--desde", required=True)
    ap.add_argument("--hasta", required=True)
    a = ap.parse_args()

    ind, perfil_horario = indicadores(a.desde, a.hasta)
    par = pares(ind, perfil_horario, a.desde, a.hasta)
    indice_semanal, tend = tendencia(a.desde, a.hasta)
    mensual = estabilidad(a.desde, a.hasta)
    puestos, vecinos, dist = similitud(a.desde, a.hasta)
    par = par.merge(tend, on=["tratamiento", "control"]).merge(puestos, on=["tratamiento", "control"])

    SALIDAS.mkdir(exist_ok=True)
    sufijo = f"{a.desde}_{a.hasta}"
    ind.round(3).to_csv(SALIDAS / f"comparabilidad_estaciones_{sufijo}.csv", index_label="estacion_cod")
    par.round(3).to_csv(SALIDAS / f"comparabilidad_pares_{sufijo}.csv", index=False)
    ph = perfil_horario.round(3)
    ph.insert(0, "estacion", ph.index.map(PRIORIZADAS))
    ph.to_csv(SALIDAS / f"perfil_horario_{sufijo}.csv", index_label="estacion_cod")
    indice_semanal.round(2).to_csv(SALIDAS / f"tendencia_semanal_{sufijo}.csv", index_label="semana")
    mensual.round(3).to_csv(SALIDAS / f"estabilidad_mensual_{sufijo}.csv", index=False)
    vecinos.round(3).to_csv(SALIDAS / f"similitud_vecinas_{sufijo}.csv", index=False)
    dist.round(3).to_csv(SALIDAS / f"similitud_distancias_{sufijo}.csv", index_label="estacion")

    pd.set_option("display.width", 250)
    cols = ["estacion", "dias_habiles", "val_habil_media", "cv_habil", "razon_sabado", "razon_domingo_festivo",
            "hora_pico", "pct_hora_pico", "pct_adulto_mayor", "pct_apoyo_ciudadano", "pct_valor_cero",
            "val_por_tarjeta", "torniquetes", "val_por_torniquete_hora_pico"]
    print(ind[[c for c in cols if c in ind]].round(2).to_string())
    print()
    print(par.round(2).T.to_string())
    if not mensual.empty:
        print()
        print(mensual.pivot_table(index=["tratamiento", "control"], columns="mes",
                                  values=["razon_volumen", "dif_perfil_horario_pp"]).round(2).to_string())


if __name__ == "__main__":
    main()
