"""Predicción de la nota de corte 2027 por grado × campus y probabilidad de acceso.

Ejecutar desde la raíz del repositorio:

    python scripts/prediccion_notas_2027.py

Solo se usan las series CONTRASTADAS (fuente secundaria, última adjudicación).
Las series «originales» no se usan: presentan pasos idénticos entre años
(p. ej. −0,05 en 75 de 109 filas de 2024 a 2025), incompatibles con datos reales.

Métodos candidatos (cada uno solo ve los años anteriores al que predice):
    ultimo       nota del último año
    media3       media de los tres últimos años
    tendencia    recta de mínimos cuadrados extrapolada un año
    amortiguada  último año + mitad de la pendiente de la recta

Backtest: se predicen 2025 (con 2022–2024) y 2026 (con 2022–2025) y se elige el
método con menor error absoluto medio. Su RMSE en 2026 (posterior al cambio de
nivel general de 2025) se usa como incertidumbre para
estimar P(nota de corte 2027 ≤ nota del estudiante) con una distribución normal.
Una nota de 5,000 significa que se admitió a todo el que tenía el acceso (no hubo corte).

Entradas (no se modifican):
    data/processed/notas_upv_uv_unificado_CONTRASTADAS.csv
    data/processed/propuesta_mapeo_grado_a_campo_sin_salarios.csv
    data/processed/enriquecimiento_ramas_insercion_2024.csv

Salidas:
    data/processed/prediccion_notas_2027.csv
    data/processed/prediccion_notas_2027_backtest.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
YEARS = [2022, 2023, 2024, 2025, 2026]
NOTA_MIN, NOTA_MAX = 5.0, 14.0
CSV = {"sep": ";", "index": False, "encoding": "utf-8-sig"}
KEY = ["Universidad", "Grado", "Campus"]


def slope_intercept(years: np.ndarray, values: np.ndarray) -> tuple[float, float]:
    slope, intercept = np.polyfit(years, values, 1)
    return slope, intercept


def predict(method: str, years: np.ndarray, values: np.ndarray, target: int) -> float:
    if method == "ultimo":
        value = values[-1]
    elif method == "media3":
        value = values[-3:].mean()
    elif method == "tendencia":
        slope, intercept = slope_intercept(years, values)
        value = intercept + slope * target
    elif method == "amortiguada":
        slope, _ = slope_intercept(years, values)
        value = values[-1] + 0.5 * slope * (target - years[-1])
    else:
        raise ValueError(method)
    return float(np.clip(value, NOTA_MIN, NOTA_MAX))


METHODS = ["ultimo", "media3", "tendencia", "amortiguada"]


def series(row: pd.Series, until: int) -> tuple[np.ndarray, np.ndarray]:
    years = np.array([y for y in YEARS if y < until and pd.notna(row[str(y)])])
    values = np.array([row[str(y)] for y in years], dtype=float)
    return years, values


def main() -> None:
    notes = pd.read_csv(PROCESSED / "notas_upv_uv_unificado_CONTRASTADAS.csv", sep=";", encoding="utf-8-sig")
    notes = notes[notes["Estado_revision"].eq("CONTRASTADO_SECUNDARIA")].copy()
    notes[[str(y) for y in YEARS]] = notes[[str(y) for y in YEARS]].apply(pd.to_numeric, errors="coerce")

    # ---------------- Backtest ----------------
    errors = []
    for _, row in notes.iterrows():
        for target in (2025, 2026):
            years, values = series(row, target)
            actual = row[str(target)]
            if len(values) < 3 or pd.isna(actual):
                continue
            for method in METHODS:
                errors.append({"metodo": method, "anio_objetivo": target,
                               "error": predict(method, years, values, target) - actual})
    errors = pd.DataFrame(errors)
    backtest = (errors.groupby("metodo")["error"]
                .agg(n="size", mae=lambda e: e.abs().mean(), rmse=lambda e: np.sqrt((e ** 2).mean()),
                     sesgo="mean")
                .round(3).reset_index().sort_values("mae"))
    by_year = (errors.assign(abs_error=errors["error"].abs())
               .pivot_table(index="metodo", columns="anio_objetivo", values="abs_error", aggfunc="mean")
               .round(3).add_prefix("mae_").reset_index())
    rmse_2026 = (errors[errors["anio_objetivo"].eq(2026)].groupby("metodo")["error"]
                 .agg(lambda e: np.sqrt((e ** 2).mean())).round(3).rename("rmse_2026").reset_index())
    backtest = backtest.merge(by_year, on="metodo").merge(rmse_2026, on="metodo")
    best = backtest.iloc[0]
    backtest["elegido"] = backtest["metodo"].eq(best["metodo"])
    backtest.to_csv(PROCESSED / "prediccion_notas_2027_backtest.csv", **CSV)
    # 2025 muestra un cambio de nivel general (≈ −1,3 puntos en todas las series):
    # el error de 2026, ya posterior a ese cambio, representa mejor la incertidumbre de 2027.
    sigma = float(backtest.iloc[0]["rmse_2026"])

    # ---------------- Predicción 2027 ----------------
    mapping = pd.read_csv(PROCESSED / "propuesta_mapeo_grado_a_campo_sin_salarios.csv", sep=";", encoding="utf-8-sig")
    mapping = mapping.rename(columns={"Grado_original": "Grado"})[KEY + ["Campo_U_Ranking_candidato", "Estado_mapeo"]]
    enrich = pd.read_csv(PROCESSED / "enriquecimiento_ramas_insercion_2024.csv", sep=";", encoding="utf-8-sig")
    enrich = enrich[KEY + ["Rama_conocimiento"]]

    rows = []
    for _, row in notes.iterrows():
        years, values = series(row, 2027)
        if len(values) < 3:
            continue
        prediction = predict(best["metodo"], years, values, 2027)
        slope, _ = slope_intercept(years, values)
        rows.append({**{k: row[k] for k in KEY},
                     **{str(y): row[str(y)] for y in YEARS},
                     "prediccion_2027": round(prediction, 2),
                     "intervalo80_inf": round(max(NOTA_MIN, prediction - 1.2816 * sigma), 2),
                     "intervalo80_sup": round(min(NOTA_MAX, prediction + 1.2816 * sigma), 2),
                     "tendencia_anual": round(float(slope), 3),
                     "metodo": best["metodo"],
                     "sigma_backtest": round(sigma, 3),
                     "fuente_nota": row["Fuente_nota"]})
    result = (pd.DataFrame(rows)
              .merge(mapping, on=KEY, how="left", validate="one_to_one")
              .merge(enrich, on=KEY, how="left", validate="one_to_one"))
    result["advertencia"] = ("Estimación por tendencia con 5 años de fuente secundaria; "
                             "no es la nota oficial. 5,00 = sin nota de corte (admitidos todos).")
    result.to_csv(PROCESSED / "prediccion_notas_2027.csv", **CSV)

    print(backtest.to_string(index=False))
    print(f"\nMétodo elegido: {best['metodo']} · sigma = {sigma:.3f} · {len(result)} grados×campus")


if __name__ == "__main__":
    main()
