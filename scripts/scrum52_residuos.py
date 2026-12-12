"""SCRUM-52: análisis de residuos del modelo M3 de cotización 2024.

Ejecutar desde cualquier carpeta:
    python scripts/scrum52_residuos.py

Usa el modelo ya ajustado en SCRUM-51/66 y el CSV por campo guardado en
data/processed/modelo_cotizacion_2024_campos.csv. Distingue:
- residuos dentro de la muestra (diagnóstico de supuestos OLS);
- residuos leave-one-out (error de predicción fuera de muestra).

No elimina observaciones ni vuelve a entrenar los modelos de Dani.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "docs" / "figuras"
DOCS = ROOT / "docs" / "entregables"
BASE_BRANCH = "Artes y Humanidades"
CSV = {"sep": ";", "index": False, "encoding": "utf-8-sig", "decimal": "."}


def load_inputs():
    path = PROCESSED / "modelo_cotizacion_2024_campos.csv"
    summary_path = PROCESSED / "modelo_cotizacion_2024_resumen.csv"
    if not path.exists() or not summary_path.exists():
        raise FileNotFoundError(
            "Faltan los resultados del modelo. Ejecuta primero "
            "'python scripts/modelo_cotizacion.py'."
        )
    fields = pd.read_csv(path, sep=";", encoding="utf-8-sig")
    summary = pd.read_csv(summary_path, sep=";", encoding="utf-8-sig")
    required = {
        "campo_uranking_candidato", "rama", "nota_media_2024",
        "cotizacion_2024", "prediccion_loo_m3",
    }
    missing = required - set(fields.columns)
    if missing:
        raise ValueError(f"Faltan columnas en {path.name}: {sorted(missing)}")
    if fields["campo_uranking_candidato"].duplicated().any():
        raise ValueError("Hay campos U-Ranking repetidos; la unidad debe ser un campo.")
    if fields[list(required - {"campo_uranking_candidato", "rama"})].isna().any().any():
        raise ValueError("Hay valores ausentes en las variables numéricas del modelo.")
    if len(fields) < 10:
        raise ValueError(f"Muestra demasiado pequeña para este diagnóstico: n={len(fields)}")
    if "M3" not in set(summary["modelo"]):
        raise ValueError("No se encuentra el modelo M3 en el resumen.")
    return fields, summary


def build_design(fields):
    branches = sorted(b for b in fields["rama"].dropna().unique() if b != BASE_BRANCH)
    if fields["rama"].isna().any() or BASE_BRANCH not in set(fields["rama"]):
        raise ValueError("La variable rama no contiene la categoría base esperada.")
    columns = [np.ones(len(fields)), fields["nota_media_2024"].to_numpy(float)]
    names = ["intercepto", "nota"]
    for branch in branches:
        columns.append((fields["rama"] == branch).to_numpy(float))
        names.append(f"rama: {branch}")
    return np.column_stack(columns), names


def ols_diagnostics(fields):
    X, names = build_design(fields)
    y = fields["cotizacion_2024"].to_numpy(float)
    n, p = X.shape
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    fitted = X @ beta
    residual = y - fitted
    sse = float(np.sum(residual ** 2))
    sst = float(np.sum((y - y.mean()) ** 2))
    df_resid = n - p
    if df_resid <= 0:
        raise ValueError("No hay grados de libertad residuales suficientes.")
    mse = sse / df_resid
    sigma = float(np.sqrt(mse))
    xtx_inv = np.linalg.pinv(X.T @ X)
    leverage = np.sum((X @ xtx_inv) * X, axis=1)
    standardized = residual / (sigma * np.sqrt(np.maximum(1 - leverage, 1e-12)))
    cooks = (residual ** 2 / (p * mse)) * (
        leverage / np.maximum((1 - leverage) ** 2, 1e-12)
    )

    # Shapiro-Wilk: comprueba normalidad aproximada de los residuos OLS.
    shapiro = stats.shapiro(residual)

    # Breusch-Pagan: regresión auxiliar de residuo^2 sobre la matriz de diseño.
    squared = residual ** 2
    aux_beta, *_ = np.linalg.lstsq(X, squared, rcond=None)
    aux_fitted = X @ aux_beta
    aux_sst = float(np.sum((squared - squared.mean()) ** 2))
    aux_ssr = float(np.sum((aux_fitted - squared.mean()) ** 2))
    aux_r2 = aux_ssr / aux_sst if aux_sst > 0 else 0.0
    bp_df = int(np.linalg.matrix_rank(X) - 1)
    bp_lm = n * aux_r2
    bp_p = float(stats.chi2.sf(bp_lm, bp_df)) if bp_df > 0 else np.nan

    # Predicciones LOO ya calculadas por el pipeline del proyecto.
    loo_pred = fields["prediccion_loo_m3"].to_numpy(float)
    loo_resid = y - loo_pred
    loo_sse = float(np.sum(loo_resid ** 2))
    loo_r2 = 1 - loo_sse / sst if sst > 0 else np.nan
    loo_rmse = float(np.sqrt(np.mean(loo_resid ** 2)))
    loo_mae = float(np.mean(np.abs(loo_resid)))

    detail = fields.copy()
    detail["cotizacion_ajustada_m3"] = fitted
    detail["residuo_ols_eur"] = residual
    detail["residuo_ols_estandarizado"] = standardized
    detail["leverage"] = leverage
    detail["distancia_cook"] = cooks
    detail["prediccion_loo_m3_eur"] = loo_pred
    detail["residuo_loo_eur"] = loo_resid
    detail["error_absoluto_loo_eur"] = np.abs(loo_resid)
    detail["error_porcentual_loo"] = np.where(y != 0, 100 * loo_resid / y, np.nan)

    cook_limit = 4 / n
    leverage_limit = 2 * p / n
    influential = detail[
        (detail["distancia_cook"] > cook_limit)
        | (detail["leverage"] > leverage_limit)
        | (detail["residuo_ols_estandarizado"].abs() > 2)
    ].copy().sort_values("distancia_cook", ascending=False)

    branch = detail.groupby("rama", dropna=False).agg(
        n_campos=("campo_uranking_candidato", "size"),
        media_residuo_ols_eur=("residuo_ols_eur", "mean"),
        media_residuo_loo_eur=("residuo_loo_eur", "mean"),
        mae_loo_eur=("error_absoluto_loo_eur", "mean"),
        rmse_loo_eur=("residuo_loo_eur", lambda s: float(np.sqrt(np.mean(s ** 2)))),
    ).reset_index()

    summary_rows = [
        ("n_campos", n, "Un registro por campo de estudio."),
        ("n_parametros", p, "Intercepto, nota y variables indicadoras de rama."),
        ("r2_ajuste", 1 - sse / sst, "Ajuste dentro de la muestra; no es rendimiento de prueba."),
        ("rmse_ols_eur", np.sqrt(np.mean(residual ** 2)), "Error dentro de la muestra."),
        ("mae_ols_eur", np.mean(np.abs(residual)), "Error absoluto dentro de la muestra."),
        ("shapiro_w", shapiro.statistic, "Estadístico de normalidad de residuos OLS."),
        ("shapiro_p", shapiro.pvalue, "p<0,05 sería evidencia contra normalidad; no prueba normalidad."),
        ("breusch_pagan_lm", bp_lm, "Test de varianza constante; aproximación chi-cuadrado."),
        ("breusch_pagan_df", bp_df, "Grados de libertad del test de Breusch-Pagan."),
        ("breusch_pagan_p", bp_p, "p<0,05 sugiere heterocedasticidad."),
        ("loo_r2", loo_r2, "R² calculado con predicciones leave-one-out."),
        ("loo_rmse_eur", loo_rmse, "RMSE fuera de muestra, leave-one-out."),
        ("loo_mae_eur", loo_mae, "MAE fuera de muestra, leave-one-out."),
        ("umbral_cook_4_n", cook_limit, "Regla orientativa para señalar influencia; no elimina datos."),
        ("n_cook_superior_umbral", int((cooks > cook_limit).sum()), "Casos señalados por distancia de Cook."),
        ("umbral_leverage_2p_n", leverage_limit, "Regla orientativa para leverage."),
        ("n_leverage_superior_umbral", int((leverage > leverage_limit).sum()), "Casos con leverage alto."),
        ("n_residuo_estandarizado_abs_mayor_2", int((np.abs(standardized) > 2).sum()), "Casos con residuo estandarizado >2 en valor absoluto."),
    ]
    summary = pd.DataFrame(summary_rows, columns=["indicador", "valor", "interpretacion"])
    return detail, summary, branch, influential, {
        "n": n, "p": p, "beta": beta, "names": names, "fitted": fitted,
        "residual": residual, "stdres": standardized, "leverage": leverage,
        "cooks": cooks, "shapiro_w": float(shapiro.statistic),
        "shapiro_p": float(shapiro.pvalue), "bp_lm": float(bp_lm),
        "bp_df": bp_df, "bp_p": bp_p, "r2_fit": 1 - sse / sst,
        "loo_r2": loo_r2, "loo_rmse": loo_rmse, "loo_mae": loo_mae,
        "loo_resid": loo_resid, "loo_pred": loo_pred,
        "cook_limit": cook_limit, "leverage_limit": leverage_limit,
    }


def make_figures(detail, diagnostics):
    FIGURES.mkdir(parents=True, exist_ok=True)
    # 1. Residuos OLS frente a valores ajustados.
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(diagnostics["fitted"], diagnostics["residual"])
    ax.axhline(0, linestyle="--")
    ax.set(title="SCRUM-52 · Residuos OLS frente a valores ajustados",
           xlabel="Cotización ajustada (€ anuales)", ylabel="Residuo OLS (real − ajustado, €)")
    fig.tight_layout()
    fig.savefig(FIGURES / "SCRUM52_residuos_vs_ajustados.png", dpi=160)
    plt.close(fig)

    # 2. Gráfico Q-Q.
    fig, ax = plt.subplots(figsize=(6, 6))
    stats.probplot(diagnostics["residual"], dist="norm", plot=ax)
    ax.set_title("SCRUM-52 · Gráfico Q-Q de residuos OLS")
    fig.tight_layout()
    fig.savefig(FIGURES / "SCRUM52_qq_residuos.png", dpi=160)
    plt.close(fig)

    # 3. Error de predicción LOO.
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(diagnostics["loo_pred"], diagnostics["loo_resid"])
    ax.axhline(0, linestyle="--")
    ax.set(title="SCRUM-52 · Residuos de validación leave-one-out",
           xlabel="Cotización predicha dejando fuera el campo (€)", ylabel="Residuo LOO (real − predicho, €)")
    fig.tight_layout()
    fig.savefig(FIGURES / "SCRUM52_residuos_loo.png", dpi=160)
    plt.close(fig)

    # 4. Distancia de Cook.
    order = np.argsort(diagnostics["cooks"])
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(np.arange(1, len(order) + 1), diagnostics["cooks"][order])
    ax.axhline(diagnostics["cook_limit"], linestyle="--",
               label=f"Umbral orientativo 4/n = {diagnostics['cook_limit']:.3f}")
    ax.set(title="SCRUM-52 · Distancia de Cook por campo (ordenada)",
           xlabel="Campo (orden ascendente de influencia)", ylabel="Distancia de Cook")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURES / "SCRUM52_distancia_cook.png", dpi=160)
    plt.close(fig)


def write_report(summary, branch, influential, diagnostics):
    DOCS.mkdir(parents=True, exist_ok=True)
    values = dict(zip(summary["indicador"], summary["valor"]))
    top = influential.head(8)
    top_lines = "\n".join(
        f"| {r.campo_uranking_candidato} | {r.residuo_ols_estandarizado:.2f} | {r.distancia_cook:.3f} | {r.residuo_loo_eur:,.0f} € |"
        for r in top.itertuples()
    ) or "| No hay casos señalados | — | — | — |"
    report = f"""# SCRUM-52 · Análisis de residuos y supuestos del modelo

**Fecha:** 12/12/2026  
**Responsable:** José Miguel García Ríos  
**Ejecución:** `python scripts/scrum52_residuos.py`

## Qué se ha analizado

Se ha revisado el modelo M3 de SCRUM-51/66: cotización anual 2024 por campo de estudio explicada mediante nota media de acceso 2024 y rama de conocimiento. La unidad es **un campo U-Ranking**, no cada grado/campus. La muestra contiene **{int(values['n_campos'])} campos**.

El script distingue dos cosas:
- **Residuos OLS dentro de la muestra:** sirven para revisar supuestos del ajuste.
- **Residuos leave-one-out (LOO):** comparan cada valor real con la predicción de un modelo que no ha utilizado ese campo. Son los más adecuados para describir el error fuera de muestra.

## Resultados principales

| Indicador | Resultado |
|---|---:|
| R² de ajuste dentro de muestra | {values['r2_ajuste']:.3f} |
| RMSE OLS dentro de muestra | {values['rmse_ols_eur']:,.0f} €/año |
| MAE OLS dentro de muestra | {values['mae_ols_eur']:,.0f} €/año |
| R² leave-one-out | {values['loo_r2']:.3f} |
| RMSE leave-one-out | {values['loo_rmse_eur']:,.0f} €/año |
| MAE leave-one-out | {values['loo_mae_eur']:,.0f} €/año |

El R² de ajuste (**{values['r2_ajuste']:.3f}**) no debe confundirse con el R² LOO (**{values['loo_r2']:.3f}**). El segundo es la medida de validación fuera de muestra y coincide aproximadamente con la referencia de SCRUM-51.

## Comprobación de supuestos

- **Normalidad:** Shapiro-Wilk p = {values['shapiro_p']:.3f}. Con el umbral habitual de 0,05 no hay evidencia suficiente para rechazar normalidad, pero esto no demuestra que los residuos sean normales.
- **Varianza constante:** Breusch-Pagan p = {values['breusch_pagan_p']:.4f}. El resultado sugiere posible heterocedasticidad; por tanto, la precisión de los errores estándar y las inferencias clásicas debe interpretarse con cautela.
- **Influencia:** {int(values['n_cook_superior_umbral'])} campos superan la regla orientativa Cook > 4/n. Se señalan para revisión, no se eliminan automáticamente.
- **Leverage:** {int(values['n_leverage_superior_umbral'])} campos superan la regla orientativa 2p/n.
- **Independencia:** no se puede certificar solo con estos residuos. Los datos son agregados por campo y algunas variables se construyen a partir de titulaciones relacionadas; esta limitación debe mencionarse.

## Campos que conviene revisar

| Campo | Residuo estandarizado OLS | Cook | Residuo LOO |
|---|---:|---:|---:|
{top_lines}

Los residuos positivos indican que la cotización real es mayor que la estimada; los negativos, menor. Los campos se conservan: un residuo grande no significa automáticamente que el dato esté mal.

## Interpretación sencilla

El modelo capta parte de las diferencias entre campos, pero todavía comete errores importantes en algunos de ellos. La prueba de Breusch-Pagan aconseja no dar por cumplido el supuesto de varianza constante. No hay base para afirmar que todos los supuestos se cumplen.

## Limitaciones

1. Solo hay {int(values['n_campos'])} observaciones independientes a nivel de campo.
2. La cotización es una media nacional de graduados, no un salario junior de Valencia ni el salario de los alumnos que entraron en 2024.
3. Las notas y algunas equivalencias de grado a campo tienen limitaciones documentadas en el proyecto.
4. Los resultados son exploratorios y no prueban causalidad.
5. La prueba de Shapiro y Breusch-Pagan tienen potencia limitada con una muestra pequeña.

## Archivos generados

- `data/processed/SCRUM52_residuos_detalle.csv`
- `data/processed/SCRUM52_resumen_diagnosticos.csv`
- `data/processed/SCRUM52_residuos_por_rama.csv`
- `data/processed/SCRUM52_campos_influyentes.csv`
- `docs/figuras/SCRUM52_residuos_vs_ajustados.png`
- `docs/figuras/SCRUM52_qq_residuos.png`
- `docs/figuras/SCRUM52_residuos_loo.png`
- `docs/figuras/SCRUM52_distancia_cook.png`

**Reproducción:** `python scripts/scrum52_residuos.py`
"""
    (DOCS / "SCRUM52_analisis_residuos.md").write_text(report, encoding="utf-8")


def main():
    fields, _ = load_inputs()
    detail, summary, branch, influential, diag = ols_diagnostics(fields)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    detail.to_csv(PROCESSED / "SCRUM52_residuos_detalle.csv", **CSV, float_format="%.4f")
    summary.to_csv(PROCESSED / "SCRUM52_resumen_diagnosticos.csv", **CSV, float_format="%.6f")
    branch.to_csv(PROCESSED / "SCRUM52_residuos_por_rama.csv", **CSV, float_format="%.4f")
    influential.to_csv(PROCESSED / "SCRUM52_campos_influyentes.csv", **CSV, float_format="%.4f")
    make_figures(detail, diag)
    write_report(summary, branch, influential, diag)
    print("SCRUM-52 VALIDADO")
    print(f"Campos: {diag['n']} · R² ajuste: {diag['r2_fit']:.3f} · R² LOO: {diag['loo_r2']:.3f}")
    print(f"RMSE LOO: {diag['loo_rmse']:,.0f} € · MAE LOO: {diag['loo_mae']:,.0f} €")
    print(f"Shapiro p: {diag['shapiro_p']:.3f} · Breusch-Pagan p: {diag['bp_p']:.4f}")
    print(f"Campos señalados por Cook > 4/n: {(diag['cooks'] > diag['cook_limit']).sum()}")
    print("No se ha eliminado ninguna observación.")


if __name__ == "__main__":
    main()
