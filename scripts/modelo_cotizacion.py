"""Modelo predictivo simple: base de cotización 2024 a partir de nota de corte y rama.

Ejecutar desde la raíz del repositorio (después de scrum45_atipicos.py):

    python scripts/modelo_cotizacion.py

Unidad de observación: campo de estudio U-Ranking del subconjunto SCRUM-45
(un punto por campo, para no repetir la misma cotización varias veces).

Entradas (no se modifican):
    data/processed/SCRUM45_campos_subconjunto.csv
    data/processed/enriquecimiento_ramas_insercion_2024.csv

Salidas:
    data/processed/modelo_cotizacion_2024_resumen.csv        comparación de modelos (R², MAE leave-one-out)
    data/processed/modelo_cotizacion_2024_coeficientes.csv   coeficientes de cada modelo
    data/processed/modelo_cotizacion_2024_campos.csv         dataset por campo con predicción LOO y residuo

Modelos (mínimos cuadrados ordinarios):
    M0  media                 referencia: predecir siempre la media
    M1  nota                  cotización ~ nota
    M2  rama                  cotización ~ rama de conocimiento
    M3  nota + rama           cotización ~ nota + rama   (modelo del simulador)

Se valida con leave-one-out porque solo hay ~57 campos. Es un modelo descriptivo
y exploratorio: el mapeo grado→campo sigue pendiente de validar y no implica causalidad.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CSV = {"sep": ";", "index": False, "encoding": "utf-8-sig"}
RAMA_BASE = "Artes y Humanidades"  # categoría de referencia de las variables ficticias


def load() -> pd.DataFrame:
    campos = pd.read_csv(PROCESSED / "SCRUM45_campos_subconjunto.csv", sep=";", encoding="utf-8-sig")
    enrich = pd.read_csv(PROCESSED / "enriquecimiento_ramas_insercion_2024.csv", sep=";", encoding="utf-8-sig")
    ramas = (enrich.dropna(subset=["campo_uranking_candidato", "Rama_conocimiento"])
             .groupby("campo_uranking_candidato")["Rama_conocimiento"]
             .agg(lambda s: s.mode().iloc[0])
             .rename("rama"))
    data = campos.merge(ramas, left_on="campo_uranking_candidato", right_index=True, how="left")
    if data["rama"].isna().any():
        missing = data.loc[data["rama"].isna(), "campo_uranking_candidato"].tolist()
        raise ValueError(f"Campos sin rama asignada: {missing}")
    return data


def design(data: pd.DataFrame, use_note: bool, use_branch: bool, branches: list[str]) -> np.ndarray:
    columns = [np.ones(len(data))]
    if use_note:
        columns.append(data["nota_media_2024"].to_numpy(float))
    if use_branch:
        columns += [(data["rama"] == b).to_numpy(float) for b in branches]
    return np.column_stack(columns)


def ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta


def loo_predictions(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    preds = np.empty_like(y)
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        preds[i] = X[i] @ ols(X[keep], y[keep])
    return preds


def main() -> None:
    data = load()
    y = data["cotizacion_2024"].to_numpy(float)
    branches = sorted(b for b in data["rama"].unique() if b != RAMA_BASE)

    specs = [("M0", "media", False, False), ("M1", "nota", True, False),
             ("M2", "rama", False, True), ("M3", "nota + rama", True, True)]
    summary, coefficients = [], []
    for code, label, use_note, use_branch in specs:
        X = design(data, use_note, use_branch, branches)
        beta = ols(X, y)
        fitted = X @ beta
        loo = loo_predictions(X, y)
        r2 = 1 - np.sum((y - fitted) ** 2) / np.sum((y - y.mean()) ** 2)
        summary.append({"modelo": code, "descripcion": label, "n_campos": len(y),
                        "r2_ajuste": round(float(r2), 3),
                        "mae_loo_eur": round(float(np.mean(np.abs(y - loo)))),
                        "rmse_loo_eur": round(float(np.sqrt(np.mean((y - loo) ** 2))))})
        names = ["intercepto"] + (["nota"] if use_note else []) + ([f"rama: {b}" for b in branches] if use_branch else [])
        coefficients += [{"modelo": code, "termino": n, "coeficiente": round(float(b), 2)} for n, b in zip(names, beta)]
        if code == "M3":
            data["prediccion_loo_m3"] = loo.round(0)
            data["residuo_loo_m3"] = (y - loo).round(0)

    summary = pd.DataFrame(summary)
    summary["rama_referencia"] = RAMA_BASE
    summary["advertencia"] = "Exploratorio; un punto por campo U-Ranking; mapeo pendiente de validar; no implica causalidad"
    summary.to_csv(PROCESSED / "modelo_cotizacion_2024_resumen.csv", **CSV)
    pd.DataFrame(coefficients).to_csv(PROCESSED / "modelo_cotizacion_2024_coeficientes.csv", **CSV)
    data[["campo_uranking_candidato", "rama", "nota_media_2024", "n_filas", "grados", "cotizacion_2024",
          "prediccion_loo_m3", "residuo_loo_m3"]].to_csv(PROCESSED / "modelo_cotizacion_2024_campos.csv", **CSV)

    print(summary[["modelo", "descripcion", "n_campos", "r2_ajuste", "mae_loo_eur"]].to_string(index=False))


if __name__ == "__main__":
    main()
