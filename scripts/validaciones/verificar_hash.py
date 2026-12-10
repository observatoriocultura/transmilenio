"""¿El código de tarjeta (SHA-256) del archivo de validaciones es el mismo entre estaciones?

Si una tarjeta conserva su código en todas las estaciones, se puede seguir su recorrido
(por ejemplo, la estación donde entra en la mañana y la de la tarde). Si el código cambiara
por estación o por validación, cada fila sería una tarjeta distinta.

La prueba, sobre un día del troncal:
  - cuántas validaciones hace cada tarjeta;
  - cuántas tarjetas aparecen en dos o más estaciones distintas ese día;
  - si se pasa un segundo día (--otro), cuántas tarjetas del primero vuelven a aparecer.

Solo imprime conteos y proporciones: ningún código de tarjeta sale del script.

Uso:
  python scripts/validaciones/verificar_hash.py <crudos>/validacionTroncal20261202.zip
  python scripts/validaciones/verificar_hash.py <dia1.zip> --otro <dia2.zip>
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def leer(zip_path: Path) -> pd.DataFrame:
    return pd.read_csv(zip_path, compression="zip", dtype=str, keep_default_na=False,
                       usecols=["Numero_Tarjeta", "Estacion_Parada", "Fecha_Transaccion"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dia", type=Path)
    ap.add_argument("--otro", type=Path, help="Segundo día, para ver si los códigos se repiten")
    a = ap.parse_args()

    df = leer(a.dia)
    df = df[df["Numero_Tarjeta"].str.len() > 0]
    n_val, n_tar = len(df), df["Numero_Tarjeta"].nunique()
    print(f"{a.dia.name}: {n_val:,} validaciones con código · {n_tar:,} tarjetas distintas")
    print(f"  largo del código: {sorted(df['Numero_Tarjeta'].str.len().unique().tolist())} caracteres")

    por_tarjeta = df.groupby("Numero_Tarjeta").agg(
        validaciones=("Estacion_Parada", "size"), estaciones=("Estacion_Parada", "nunique"))
    dist_v = por_tarjeta["validaciones"].clip(upper=5).value_counts().sort_index()
    print("\n  validaciones por tarjeta (5 = 5 o más):")
    for k, v in dist_v.items():
        print(f"    {k}: {v:,} tarjetas ({v / n_tar:.1%})")

    dos_o_mas = (por_tarjeta["estaciones"] >= 2).sum()
    con_2val = (por_tarjeta["validaciones"] >= 2).sum()
    print(f"\n  tarjetas en 2 o más estaciones distintas: {dos_o_mas:,} "
          f"({dos_o_mas / n_tar:.1%} del total; {dos_o_mas / con_2val:.1%} de las que validan 2+ veces)")

    # Patrón esperable si el código es estable: primera validación de la mañana y última
    # de la tarde en estaciones distintas (ida y vuelta).
    df["hora"] = df["Fecha_Transaccion"].str.slice(11, 13).astype(int)
    ida = df[df["hora"].between(5, 9)].groupby("Numero_Tarjeta")["Estacion_Parada"].first()
    vuelta = df[df["hora"].between(16, 20)].groupby("Numero_Tarjeta")["Estacion_Parada"].last()
    ambas = ida.to_frame("am").join(vuelta.to_frame("pm"), how="inner")
    if len(ambas):
        distinta = (ambas["am"] != ambas["pm"]).mean()
        print(f"  tarjetas con validación entre 5 y 9 a. m. y entre 4 y 8 p. m.: {len(ambas):,}; "
              f"en el {distinta:.1%} la estación de la tarde es otra")

    if a.otro:
        df2 = leer(a.otro)
        t1 = set(df["Numero_Tarjeta"])
        t2 = set(df2.loc[df2["Numero_Tarjeta"].str.len() > 0, "Numero_Tarjeta"])
        comunes = len(t1 & t2)
        print(f"\n  {a.otro.name}: {len(t2):,} tarjetas; {comunes:,} también aparecen en "
              f"{a.dia.name} ({comunes / len(t1):.1%} de las del primer día)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
