"""Valida y regenera los entregables Sprint 2 de José Miguel.

Desde la raíz del repositorio:
    python scripts/validar_sprint2_josemiguel.py
"""
from pathlib import Path
import subprocess
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def run(script: str) -> None:
    path = ROOT / "scripts" / script
    result = subprocess.run([PYTHON, str(path)], cwd=ROOT, text=True, capture_output=True)
    if result.stdout:
        print(result.stdout.strip())
    if result.returncode:
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        raise SystemExit(result.returncode)


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "processed" / name, sep=";", encoding="utf-8-sig")


def main() -> None:
    run("scrum52_residuos.py")
    run("scrum65_integrar_fuentes.py")

    residuals = read("SCRUM52_residuos_detalle.csv")
    summary = read("SCRUM52_resumen_diagnosticos.csv")
    dataset = read("SCRUM65_dataset_enriquecido_grado_campus.csv")
    t3_audit = read("SCRUM65_upv_t3_control_coincidencias.csv")

    values = dict(zip(summary["indicador"], summary["valor"]))
    assert len(residuals) == 57, "SCRUM-52 debe tener 57 campos."
    assert round(float(values["loo_r2"]), 3) == 0.356
    assert round(float(values["loo_rmse_eur"])) == 3413
    assert len(dataset) == 109
    assert not dataset.duplicated(["Universidad", "Grado", "Campus"]).any()
    assert int(dataset["upv_t3_n_respuestas_situacion"].notna().sum()) == 12
    assert len(t3_audit) == 51
    assert int(t3_audit["upv_t3_estado_integracion"].eq(
        "COINCIDENCIA_NOMINAL_PENDIENTE_CONFIRMACION").sum()) == 22

    print("VALIDACIÓN CONJUNTA CORRECTA")
    print("SCRUM-52: 57 campos, R² LOO 0.356, RMSE LOO 3.413 €/año.")
    print("SCRUM-65: 109 filas únicas, 12 registros UPV T3 integrados y 22 candidatos en auditoría.")
    print("No se han imputado datos ausentes ni aprobado automáticamente equivalencias nominales.")


if __name__ == "__main__":
    main()
