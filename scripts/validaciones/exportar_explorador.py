"""Exporta los cubos de datos del explorador de validaciones (vistas con filtros cruzados).

Lee los agregados locales de `descargar_agregar.py` (validaciones por estación, hora y perfil;
tarjetas distintas por estación y día; entradas y salidas por torniquete cada 15 minutos), la
capa de estaciones troncales de TransMilenio y la base publicada de la encuesta 2025 (ficha 137),
y escribe en `public/datos/explorador/`:

    estaciones.csv        una fila por estación: troncal, tipo, ubicación, priorizada
    cubo_validaciones.csv estación × mes × día de la semana × hora × perfil: validaciones y con valor 0
    cubo_tarjetas.csv     estación × mes × día de la semana: validaciones, tarjetas-día y días con datos
    cubo_torniquetes.csv  estación × mes × día de la semana × hora: entradas y salidas
    encuesta_2025.csv     una fila por encuesta, sin barrio ni índice; edad en rangos
    meta.json             dimensiones (meses, días, perfiles), días por mes y día, fuentes

Los cubos usan índices enteros para que pesen poco; `meta.json` y `estaciones.csv` los traducen.
El día de la semana va de 0 (lunes) a 6 (domingo); 7 es festivo, cualquiera que sea su día.
No sale ningún código de tarjeta, torniquete ni saldo. Diccionario: `docs/explorador-diccionario.md`.

    TM_AGREGADOS=../validaciones/agregados \\
    TM_CAPA_ESTACIONES=../fuentes/salidas/muestras/2026-12-03/estaciones_troncales.csv \\
    TM_ENCUESTA_2025=../diccionarios/insumos/2025/datos_encuestas_2025.xlsx \\
    ../.venv/bin/python scripts/validaciones/exportar_explorador.py --desde 2026-07-01 --hasta 2026-11-30
"""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

import holidays
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
AGREGADOS = Path(os.environ.get("TM_AGREGADOS", RAIZ / "datos-locales" / "agregados"))
CAPA = Path(os.environ.get("TM_CAPA_ESTACIONES", RAIZ / "datos-locales" / "estaciones_troncales.csv"))
ENCUESTA = Path(os.environ.get("TM_ENCUESTA_2025", RAIZ / "datos-locales" / "datos_encuestas_2025.xlsx"))
SALIDA = RAIZ / "public" / "datos" / "explorador"

MINIMO = 200  # validaciones promedio en día hábil para contar un punto como estación (igual que el tablero)
TIPOS = {1: "Portal", 2: "Intermedia", 3: "Intercambio", 4: "Sencilla"}  # tipo_esta de la capa
NOMBRES_PERFIL = {"Anonymous": "Anónima"}
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo", "Festivo"]

# Las 20 estaciones priorizadas del convenio (glosario; correo de Paula Aristizábal, 2026-12-09).
PRIORIZADAS = {
    "02200": "Alcalá", "10002": "Av. 1 de Mayo", "05100": "Banderas", "05002": "Biblioteca Tintal",
    "02300": "Calle 100", "07102": "Calle 75 Zona M", "09005": "Danubio", "09001": "Molinos",
    "04108": "Polo", "10000": "Portal 20 de Julio", "04000": "Portal 80", "05000": "Portal Américas",
    "06000": "Portal El Dorado", "02000": "Portal Norte", "03000": "Portal Suba", "07000": "Portal Sur",
    "08000": "Portal Tunal", "09000": "Portal Usme", "10006": "San Victorino", "07504": "Terreros",
}
# «Nombre estación» de la encuesta 2025 → código de los datos de validaciones
ENCUESTA_COD = {
    "Alcalá": "02200", "Av 1 de Mayo": "10002", "Banderas": "05100", "Biblioteca Tintal": "05002",
    "Calle 100": "02300", "Calle 75 Zona M": "07102", "Danubio": "09005", "Molinos": "09001",
    "Polo": "04108", "Portal 20 de Julio": "10000", "Portal 80": "04000", "Portal Américas": "05000",
    "Portal El Dorado": "06000", "Portal Norte": "02000", "Portal Suba": "03000", "Portal Sur": "07000",
    "Portal Tunal": "08000", "Portal Usme": "09000", "San Victorino": "10006", "Terreros": "07504",
}

# Variables de la encuesta que se publican: nombre en la base → (etiqueta, bloque, tipo, orden de categorías)
ESCALA_12 = ["Le incomoda", "Le da igual", "Lo entiende, es justificable", "No responde"]
ORGULLO = ["Muy orgulloso", "Orgulloso", "Poco orgulloso", "Nada orgulloso", "Ns/Nr"]
SI_NO = ["Sí", "No", "Ns/Nr"]
VARIABLES = {
    "p01_escala_confianza": ("Confianza de la ciudadanía en los demás (1 a 10)", "Confianza", "escala", None),
    "p02_confianza_demas": ("Por lo general, confía en los demás", "Confianza", "categoria", SI_NO),
    "p03_confianza_trabajadores_tm": ("Confianza en los trabajadores de las estaciones (1 a 10)", "Confianza", "escala", None),
    "p04_confianza_usuarios_tm": ("Confianza en los demás usuarios (1 a 10)", "Confianza", "escala", None),
    "p05_confianza_empresa_tm": ("Confianza en TRANSMILENIO S. A. (1 a 10)", "Confianza", "escala", None),
    "p06_emocion_alegria": ("Emoción al usar TM: alegría", "Apropiación", "binaria", None),
    "p06_emocion_agrado": ("Emoción al usar TM: agrado", "Apropiación", "binaria", None),
    "p06_emocion_tranquilidad": ("Emoción al usar TM: tranquilidad", "Apropiación", "binaria", None),
    "p06_emocion_tristeza": ("Emoción al usar TM: tristeza", "Apropiación", "binaria", None),
    "p06_emocion_enojo": ("Emoción al usar TM: enojo", "Apropiación", "binaria", None),
    "p06_emocion_angustia": ("Emoción al usar TM: angustia", "Apropiación", "binaria", None),
    "p07_experiencia_viaje": ("Experiencia de viaje del día", "Apropiación", "categoria", ["Excelente", "Buena", "Mala", "Ns/Nr"]),
    "p08_justifica_evasion": ("Se justifica evadir el pago si el servicio no es satisfactorio", "Apropiación", "categoria", ["De acuerdo", "En desacuerdo", "Ns/Nr"]),
    "p09_orgullo_tm_medio_transporte": ("Orgullo de usar TM como medio de transporte", "Orgullo", "categoria", ORGULLO),
    "p10_orgullo_tm_patrimonio": ("Orgullo de TM como patrimonio de Bogotá", "Orgullo", "categoria", ORGULLO),
    "p11_tm_es_cultura_bogota": ("TM hace parte importante de la cultura de Bogotá", "Orgullo", "categoria", SI_NO),
    "12a_colados": ("Sensación: presenciar colados", "Comportamientos", "categoria", ESCALA_12),
    "12b_entran_rapido": ("Sensación: no dejan salir por entrar rápido", "Comportamientos", "categoria", ESCALA_12),
    "12c_danan_infraestructura": ("Sensación: dañar la infraestructura o los buses", "Comportamientos", "categoria", ESCALA_12),
    "12d_ventas": ("Sensación: ventas en estaciones o buses", "Comportamientos", "categoria", ESCALA_12),
    "12e_elementos_grandes": ("Sensación: llevar elementos demasiado grandes", "Comportamientos", "categoria", ESCALA_12),
    "edad": ("Edad (rangos)", "Sociodemográficas", "categoria", ["13 a 17", "18 a 24", "25 a 34", "35 a 44", "45 a 59", "60 o más", "No responde"]),
    "d2_sexo": ("Sexo", "Sociodemográficas", "categoria", ["Mujer", "Hombre", "Intersexual", "No responde"]),
    "d3_nivel_socioeconomico": ("Nivel socioeconómico", "Sociodemográficas", "categoria", ["Bajo (estrato 1 o 2)", "Medio (estrato 3)", "Alto (estrato 4, 5 o 6)", "No responde"]),
    "d4_localidad_residencia": ("Localidad de residencia", "Sociodemográficas", "categoria", None),
}


def leer(tabla: str, desde: str, hasta: str, columnas: list[str] | None = None) -> pd.DataFrame:
    archivos = sorted((AGREGADOS / tabla).glob("*.parquet"))
    archivos = [a for a in archivos if desde.replace("-", "") <= a.stem <= hasta.replace("-", "")]
    if not archivos:
        raise SystemExit(f"No hay archivos de {tabla} entre {desde} y {hasta} en {AGREGADOS}")
    return pd.concat((pd.read_parquet(a, columns=columnas) for a in archivos), ignore_index=True)


def calendario(fechas: pd.Series, festivos: set[date], meses: list[str]) -> tuple[pd.Series, pd.Series]:
    f = pd.to_datetime(fechas)
    dia = f.dt.day_of_week.where(~f.dt.date.isin(festivos), 7)
    mes = f.dt.strftime("%Y-%m").map({m: i for i, m in enumerate(meses)})
    return mes.astype("int8"), dia.astype("int8")


def limpiar_categoria(v) -> str:
    if pd.isna(v):
        return "Ns/Nr"
    s = str(v).strip()
    s = re.sub(r"^[a-e]\.\s*", "", s).replace("_", " ").strip()
    s = {"Si": "Sí", "Lo entiende es justificable": "Lo entiende, es justificable",
         "Bajo (Estrato 1 o Estrato 2)": "Bajo (estrato 1 o 2)", "Medio (Estrato 3)": "Medio (estrato 3)",
         "Alto (Estrato 4, 5 o 6)": "Alto (estrato 4, 5 o 6)"}.get(s, s)
    return s


def rango_edad(v) -> str:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return "No responde"
    for tope, nombre in [(17, "13 a 17"), (24, "18 a 24"), (34, "25 a 34"), (44, "35 a 44"), (59, "45 a 59")]:
        if n <= tope:
            return nombre
    return "60 o más"


def exportar_extras(args, festivos: set[date], meses: list[str], idx: dict) -> dict:
    """Tarjetas-día y entradas y salidas por torniquete (solo con --extras)."""
    vd = leer("val_estacion_dia", args.desde, args.hasta,
              ["fecha", "estacion_cod", "validaciones", "tarjetas_distintas"])
    vd = vd[vd.estacion_cod.isin(idx)]
    vd["m"], vd["d"] = calendario(vd.fecha, festivos, meses)
    tj = vd.groupby(["estacion_cod", "m", "d"]).agg(v=("validaciones", "sum"), t=("tarjetas_distintas", "sum"),
                                                     n=("fecha", "nunique")).reset_index()
    tj.insert(0, "e", tj.estacion_cod.map(idx))
    tj.drop(columns="estacion_cod").sort_values(["e", "m", "d"]).to_csv(SALIDA / "cubo_tarjetas.csv", index=False)

    # ------------------------------------------------------------ entradas y salidas por torniquete
    partes = []
    for a in sorted((AGREGADOS / "tor_dispositivo_15min").glob("*.parquet")):
        if not (args.desde.replace("-", "") <= a.stem <= args.hasta.replace("-", "")):
            continue
        t = pd.read_parquet(a, columns=["fecha", "estacion_cod", "hora", "entradas", "salidas"])
        partes.append(t.groupby(["fecha", "estacion_cod", "hora"])[["entradas", "salidas"]].sum().reset_index())
    tor = pd.concat(partes, ignore_index=True)
    dias_tor = tor.fecha.nunique()
    # días con datos de torniquetes por mes y día de la semana (pueden faltar días que sí tienen validaciones)
    ft = pd.Series(sorted(tor.fecha.astype(str).unique()))
    mt, dt = calendario(ft, festivos, meses)
    dias_tor_md = pd.DataFrame({"m": mt, "d": dt}).groupby(["m", "d"]).size().reset_index(name="n")
    tor = tor[tor.estacion_cod.isin(idx)]
    tor["m"], tor["d"] = calendario(tor.fecha, festivos, meses)
    ct = tor.groupby(["estacion_cod", "m", "d", "hora"])[["entradas", "salidas"]].sum().reset_index()
    ct = ct[(ct.entradas > 0) | (ct.salidas > 0)]
    pd.DataFrame({"e": ct.estacion_cod.map(idx), "m": ct.m, "d": ct.d, "h": ct.hora,
                  "en": ct.entradas, "sa": ct.salidas}).sort_values(["e", "m", "d", "h"]).to_csv(
        SALIDA / "cubo_torniquetes.csv", index=False)
    return {"dias_torniquetes": int(dias_tor), "dias_tor": dias_tor_md.values.tolist()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desde", required=True, help="AAAA-MM-DD")
    ap.add_argument("--hasta", required=True, help="AAAA-MM-DD")
    ap.add_argument("--extras", action="store_true",
                    help="escribe también cubo_tarjetas.csv y cubo_torniquetes.csv (hoy ninguna página los usa)")
    args = ap.parse_args()

    d0, d1 = date.fromisoformat(args.desde), date.fromisoformat(args.hasta)
    festivos = {d for d in holidays.Colombia(years=range(d0.year, d1.year + 1)) if d0 <= d <= d1}
    meses = list(pd.period_range(d0, d1, freq="M").strftime("%Y-%m"))
    SALIDA.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ validaciones por hora y perfil
    vh = leer("val_estacion_hora_perfil", args.desde, args.hasta,
              ["fecha", "linea", "estacion_cod", "estacion", "hora", "perfil", "validaciones", "con_valor_cero"])
    vh["perfil"] = vh.perfil.str.replace(r"^\(\d+\)\s*", "", regex=True).replace(NOMBRES_PERFIL)
    vh["m"], vh["d"] = calendario(vh.fecha, festivos, meses)

    # estaciones: nombre y troncal más frecuentes; se descartan puntos con menos de MINIMO en día hábil
    nombres = (vh.groupby(["estacion_cod", "estacion", "linea"]).validaciones.sum().reset_index()
               .sort_values("validaciones", ascending=False).drop_duplicates("estacion_cod"))
    por_dia = vh.groupby(["estacion_cod", "fecha", "d"]).validaciones.sum().reset_index()
    habil = por_dia[por_dia.d <= 4].groupby("estacion_cod").validaciones.mean().rename("val_habil")
    est = nombres[["estacion_cod", "estacion", "linea"]].join(habil, on="estacion_cod")
    est = est[est.val_habil >= MINIMO].copy()
    est["troncal"] = est.linea.str.replace(r"^\(\d+\)\s*", "", regex=True).str.replace(r"^Zona [A-Z] ", "", regex=True)

    capa = pd.read_csv(CAPA, dtype={"num_est": str})
    capa["num_est"] = capa.num_est.str.zfill(5)
    capa = capa.drop_duplicates("num_est").set_index("num_est")
    est = est.join(capa[["latitud", "longitud", "tipo_esta", "num_vag", "num_acc"]], on="estacion_cod")
    est["tipo"] = est.tipo_esta.map(TIPOS).fillna("Sin dato en la capa")
    est["priorizada"] = est.estacion_cod.isin(PRIORIZADAS).astype(int)
    est["nombre_corto"] = est.estacion_cod.map(PRIORIZADAS).fillna(est.estacion)
    est = est.sort_values("val_habil", ascending=False).reset_index(drop=True)
    est["i"] = est.index
    idx = dict(zip(est.estacion_cod, est.i))
    salida_est = est[["i", "estacion_cod", "estacion", "nombre_corto", "troncal", "tipo", "priorizada",
                      "latitud", "longitud", "num_vag", "num_acc"]].copy()
    salida_est["latitud"] = salida_est.latitud.round(6)
    salida_est["longitud"] = salida_est.longitud.round(6)
    salida_est["num_vag"] = salida_est.num_vag.astype("Int64")
    salida_est["num_acc"] = salida_est.num_acc.astype("Int64")
    salida_est.to_csv(SALIDA / "estaciones.csv", index=False)

    perfiles = list(vh.groupby("perfil").validaciones.sum().sort_values(ascending=False).index)
    pidx = {p: i for i, p in enumerate(perfiles)}

    vh = vh[vh.estacion_cod.isin(idx)]
    cubo = (vh.groupby(["estacion_cod", "m", "d", "hora", "perfil"], observed=True)
            [["validaciones", "con_valor_cero"]].sum().reset_index())
    cubo = cubo[cubo.validaciones > 0]
    out = pd.DataFrame({"e": cubo.estacion_cod.map(idx), "m": cubo.m, "d": cubo.d, "h": cubo.hora,
                        "p": cubo.perfil.map(pidx), "v": cubo.validaciones, "z": cubo.con_valor_cero})
    out.sort_values(["e", "m", "d", "h", "p"]).to_csv(SALIDA / "cubo_validaciones.csv", index=False)

    # días con datos de validaciones (denominador de los promedios por día)
    presentes = set(pd.to_datetime(vh.fecha).dt.strftime("%Y-%m-%d").unique())
    extras = {}
    if args.extras:
        extras = exportar_extras(args, festivos, meses, idx)

    # ------------------------------------------------------------ encuesta 2025 (ficha 137)
    enc = pd.read_excel(ENCUESTA, sheet_name="encuestas")
    enc["edad"] = enc.d1_edad.map(rango_edad)
    filas = pd.DataFrame({"e": enc["Nombre estación"].map(ENCUESTA_COD).map(idx)})
    variables_meta = []
    for col, (etiqueta, bloque, tipo, orden) in VARIABLES.items():
        if tipo == "escala":
            filas[col] = pd.to_numeric(enc[col], errors="coerce").astype("Int64")
        elif tipo == "binaria":
            filas[col] = enc[col].astype(int)
        else:
            valores = enc[col] if col == "edad" else enc[col].map(limpiar_categoria)
            if col == "d4_localidad_residencia":
                valores = valores.replace({"Ns/Nr": "No responde"})
                orden = list(valores.value_counts().index)
            faltan = set(valores.unique()) - set(orden)
            if faltan:
                raise SystemExit(f"{col}: categorías sin orden: {faltan}")
            filas[col] = valores
        variables_meta.append({"id": col, "etiqueta": etiqueta, "bloque": bloque, "tipo": tipo, "categorias": orden})
    if filas.e.isna().any():
        raise SystemExit("Hay encuestas sin estación asignada")
    filas.to_csv(SALIDA / "encuesta_2025.csv", index=False)

    # ------------------------------------------------------------ meta.json
    fechas = pd.Series(pd.date_range(d0, d1).strftime("%Y-%m-%d"))
    m, d = calendario(fechas, festivos, meses)
    dias = (pd.DataFrame({"m": m, "d": d, "f": fechas})[fechas.isin(presentes).values]
            .groupby(["m", "d"]).size().reset_index(name="n"))
    meta = {
        "desde": args.desde,
        "hasta": args.hasta,
        "meses": meses,
        "dias_semana": DIAS,
        "perfiles": perfiles,
        "dias": dias.values.tolist(),
        **extras,
        "festivos": sorted(x.isoformat() for x in festivos),
        "minimo_habil": MINIMO,
        "estaciones": len(est),
        "encuesta": {
            "fuente": "Ficha 137 del repositorio del Observatorio (base publicada «Datos de encuestas»)",
            # Hora de inicio de Kobo en la base depurada (`start`): 2025-08-21 a 2025-09-19.
            "campo": "21 de agosto al 19 de septiembre de 2025",
            "encuestas": len(filas),
            "variables": variables_meta,
        },
        "fuentes": {
            "validaciones": "https://validaciones.datosabiertos.transmilenio.gov.co/",
            "capa_estaciones": "Capa de estaciones troncales de TransMilenio (datos abiertos)",
        },
        "generado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
    }
    (SALIDA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")

    for f in sorted(SALIDA.iterdir()):
        print(f"{f.name:24} {f.stat().st_size / 1024:8.0f} KB")
    sin_capa = est[est.latitud.isna()].estacion.tolist()
    print(f"{len(est)} estaciones; {len(perfiles)} perfiles; {len(presentes)} días; sin ubicación: {sin_capa}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
