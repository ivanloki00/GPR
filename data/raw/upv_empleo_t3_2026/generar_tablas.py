"""Genera tablas de SCRUM-64 a partir de las dos visualizaciones públicas del informe T3."""
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "fuentes"
DATA = ROOT / "datos"
SOURCE = "https://www.upv.es/contenidos/sieobs/datos-hoy/"
CATALOG = BASE / "catalogo_gpr.csv"
CATALOG_BLOB = "b4da20601b760bb796dae0620a55f58ff38ff176"
CATALOG_COMMIT = "c3759b3ae184428086a5fb216f3022b68913007f"
CATEGORIES = {
    "Empleado": "n_empleado",
    "Estudiando y trabajando": "n_estudia_y_trabaja",
    "Desempleado": "n_desempleado",
    "Estudiando": "n_estudiante",
    "Prácticas en empresa": "n_practicas",
}
CENTERS = "https://www.upv.es/estudios/grado/index-es.html"

def write_csv(name, rows):
    with (DATA / name).open("w", encoding="utf-8-sig", newline="") as file:
        csv_file = csv.DictWriter(file, fieldnames=list(rows[0]), delimiter=";")
        csv_file.writeheader()
        csv_file.writerows(rows)

def key(title):
    title = re.sub(r"^Grado en | \(ADE\)$", "", title, flags=re.IGNORECASE)
    title = unicodedata.normalize("NFKD", title.casefold())
    title = "".join(c for c in title if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", title).strip()

def metric_title(item, powerbi):
    counts, n, fit = item["counts"], item["n"], item["fit"]
    if set(counts) - set(CATEGORIES) or any(type(v) != int or v < 1 for v in counts.values()):
        raise ValueError(f"Categorías inesperadas en {item['title']}")
    if n < 0 or n != sum(counts.values()):
        raise ValueError(f"El total no cuadra en {item['title']}")
    if fit is not None and not 0 <= fit <= 10:
        raise ValueError(f"Escala incorrecta en {item['title']}")
    employed = counts.get("Empleado", 0) + counts.get("Estudiando y trabajando", 0)
    rate = (Decimal(100 * employed) / Decimal(n)).quantize(Decimal("0.01")) if n else ""
    return {
        "universidad": "UPV",
        "nivel": "Grado",
        "titulacion_upv": item["title"],
        "nivel_desglose": "titulacion_centro" if item.get("center") else "titulacion_todos_los_centros",
        "centro_upv": item.get("center", ""),
        "campus_upv": item.get("campus", ""),
        "cohorte_egreso": "2021-2022",
        "anio_encuesta": 2026,
        "oleada": "T3",
        "n_respuestas_situacion": n,
        **{column: counts.get(label, 0) if n else "" for label, column in CATEGORIES.items()},
        "n_ocupados": employed if n else "",
        "empleo_entre_respondientes_pct": rate,
        "relacion_empleo_titulacion_media_0_10": f"{fit:.4f}" if fit is not None else "",
        "tiempo_primer_empleo_meses": "",
        "estado_situacion": "SIN_RESPUESTAS_EN_GRAFICO" if n == 0 else ("MUESTRA_MUY_PEQUENA" if n < 5 else "DATO_DISPONIBLE"),
        "fuente_situacion": powerbi + "&pageName=ReportSection",
        "fuente_adecuacion": powerbi + "&pageName=ReportSection055eb8b0a01fc8bdc8b1",
        "consulta": "2026-12-01",
        "fuente_centro_campus": CENTERS if item.get("center") else "",
    }

def main():
    report = json.loads((BASE / "agregados_t3.json").read_text(encoding="utf-8"))
    catalog_bytes = CATALOG.read_bytes()
    blob = hashlib.sha1(f"blob {len(catalog_bytes)}\0".encode() + catalog_bytes).hexdigest()
    if blob != CATALOG_BLOB:
        raise ValueError("El catálogo no coincide con la versión cotejada")
    with CATALOG.open(encoding="utf-8-sig", newline="") as file:
        catalog = [r for r in csv.DictReader(file) if r["Universidad"] == "UPV"]
    titles = [metric_title(item, report["url_powerbi"]) for item in report["grados"]]
    centers = [metric_title(item, report["url_powerbi"]) for item in report["centros"]]
    center_map = {(key(r["titulacion_upv"]), r["campus_upv"]): r for r in centers}
    title_map = {key(r["titulacion_upv"]): r for r in titles}
    if len(title_map) != len(titles):
        raise ValueError("Hay títulos ambiguos tras normalizar")
    if len(center_map) != len(centers):
        raise ValueError("Hay claves repetidas en la tabla de centros")
    for degree_key in {k for k, _ in center_map}:
        split = [r for (k, _), r in center_map.items() if k == degree_key]
        for column in ("n_respuestas_situacion", *CATEGORIES.values()):
            if sum(int(r[column] or 0) for r in split) != title_map[degree_key][column]:
                raise ValueError(f"El desglose por centro no cuadra para {degree_key}: {column}")
    counts = Counter(key(r["Grado"]) for r in catalog)
    review = []
    for row in catalog:
        name = row["Grado"]
        degree_key = key(name)
        match = title_map.get(degree_key)
        center = center_map.get((degree_key, row["Campus"]))
        if name.startswith(("Doble Grado ", "PARS ")):
            state = "ITINERARIO_SIN_EQUIVALENCIA_DIRECTA"
            match = None
        elif not match:
            state = "SIN_COINCIDENCIA_NOMINAL"
        elif not match["n_respuestas_situacion"]:
            state = "TITULO_SIN_RESPUESTAS"
        elif center:
            state = "DESGLOSE_CENTRO_CONFIRMADO"
        elif counts[degree_key] > 1:
            state = "AGREGADO_MULTICAMPUS"
        else:
            state = "COINCIDENCIA_NOMINAL"
        review.append({
            "universidad": row["Universidad"],
            "grado_catalogo": name,
            "campus_catalogo": row["Campus"],
            "titulacion_upv": match["titulacion_upv"] if match else "",
            "centro_upv": center["centro_upv"] if center else "",
            "estado": state,
        })
    DATA.mkdir(exist_ok=True)
    write_csv("insercion_upv_t3_por_grado.csv", titles)
    write_csv("insercion_upv_t3_por_centro.csv", centers)
    write_csv("revision_catalogo_upv.csv", review)
    summary = {
        "fuente": SOURCE,
        "catalogo_commit": CATALOG_COMMIT,
        "catalogo_git_blob": CATALOG_BLOB,
        "catalogo_sha256": hashlib.sha256(catalog_bytes).hexdigest(),
        "titulos_en_selector": len(titles),
        "titulos_con_respuestas": sum(r["n_respuestas_situacion"] > 0 for r in titles),
        "titulos_con_adecuacion": sum(r["relacion_empleo_titulacion_media_0_10"] != "" for r in titles),
        "respuestas_validas_situacion": sum(r["n_respuestas_situacion"] for r in titles),
        "fichas_centro_extraidas": len(centers),
        "grados_desglosados_por_centro": len({k for k, _ in center_map}),
        "fichas_upv_en_catalogo": len(review),
        "revision_catalogo": dict(Counter(r["estado"] for r in review)),
    }
    (DATA / "resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True))

if __name__ == "__main__":
    main()

