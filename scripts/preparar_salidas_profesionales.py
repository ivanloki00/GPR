"""Salidas profesionales por campo de estudio a partir de la EILU-2019 del INE.

Ejecutar desde la raíz del repositorio:

    python scripts/preparar_salidas_profesionales.py

Fuente: INE, Encuesta de Inserción Laboral de Titulados Universitarios 2019
(graduados del curso 2013-2014 entrevistados en 2019, ámbito España). Tablas por
titulación (clasificación CNED-2014, casi idéntica a los campos de U-Ranking),
descargadas en data/raw/ine_eilu_2019/ desde https://www.ine.es/jaxi/Tabla.htm?tpx=<id>:

    38191  tasas de actividad, empleo y paro
    38217  ocupación en 2019 (grandes grupos CNO-11)
    38224  actividad económica de la empresa
    38231  nivel de formación más apropiado para el trabajo
    38245  sueldo mensual neto en 2019 (tramos)
    38268  tiempo desde el fin de la carrera hasta el primer empleo

Se usa solo «Ambos sexos». Cada campo U-Ranking se une a su titulación EILU por
nombre exacto (normalizado) o mediante EQUIVALENCIAS, que agrupan campos que la EILU
publica juntos. Cohorte y año distintos de U-Ranking: es contexto, no la misma población.

Salidas:
    data/processed/salidas_profesionales_eilu2019_largo.csv    campo × dimensión × categoría (%)
    data/processed/salidas_profesionales_eilu2019_resumen.csv  indicadores clave por campo
"""

from pathlib import Path
import unicodedata

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
EILU = RAW / "ine_eilu_2019"
PROCESSED = ROOT / "data" / "processed"
CSV = {"sep": ";", "index": False, "encoding": "utf-8-sig"}

TABLES = {
    "tasas": "eilu2019_t38191_tasas_actividad_empleo_paro.csv",
    "ocupacion": "eilu2019_t38217_ocupacion_2019.csv",
    "sector": "eilu2019_t38224_actividad_empresa.csv",
    "nivel_formacion": "eilu2019_t38231_nivel_formacion_apropiado.csv",
    "sueldo": "eilu2019_t38245_sueldo_neto_tramos.csv",
    "primer_empleo": "eilu2019_t38268_tiempo_primer_empleo.csv",
}

# Campo U-Ranking -> titulación EILU cuando la EILU los publica agrupados.
EQUIVALENCIAS = {
    "Ingeniería de organización industrial": "Ingeniería de organización industrial y Nanotecnología",
    "Nanotecnología": "Ingeniería de organización industrial y Nanotecnología",
    "Desarrollo de software y de aplicaciones": "Desarrollo de software y de aplicaciones e Ingeniería multimedia",
    "Ingeniería multimedia": "Desarrollo de software y de aplicaciones e Ingeniería multimedia",
    "Desarrollo de videojuegos": "Desarrollo de software y de aplicaciones e Ingeniería multimedia",
    "Ingeniería medioambiental": "Ingeniería química industrial e Ingeniería medioambiental",
    "Ingeniería química industrial": "Ingeniería química industrial e Ingeniería medioambiental",
    "Ingeniería de materiales": "Ingeniería de materiales e Ingeniería textil",
    "Arquitectura": "Arquitectura y Urbanismo y paisajismo",
    "Ingeniería alimentaria": "Ciencia y tecnología de los alimentos e Ingeniería alimentaria",
    "Ciencia y tecnología de los alimentos": "Ciencia y tecnología de los alimentos e Ingeniería alimentaria",
    "Música": "Música y Artes escénicas",
    "Artes escénicas": "Música y Artes escénicas",
    "Sociología": "Sociología e Igualdad de género",
    "Antropología social y cultural": "Antropología social y cultural y Estudios y gestión de la cultura",
    "Estudios y gestión de la cultura": "Antropología social y cultural y Estudios y gestión de la cultura",
    "Servicio de transporte terrestre": "Servicio de transporte terrestre y Servicio de transporte aéreo",
    "Servicios de transporte aéreo": "Servicio de transporte terrestre y Servicio de transporte aéreo",
    "Relaciones laborales y recursos humanos": "Ciencias del trabajo",
}

OCUPACION_CORTA = {
    "Directores y gerentes": "Directivos y gerentes",
    "Técnicos y profesionales científicos e intelectuales": "Profesionales científicos e intelectuales",
    "Técnicos profesionales de apoyo": "Técnicos de apoyo",
    "Empleados contables, administrativos y otros empleados de oficina": "Administrativos y oficina",
    "Trabajadores de los servicios de restauración, personales, protección y vendedores": "Servicios, comercio y restauración",
    "Trabajadores cualificados en el sector agrícola, ganadero, forestal y pesquero": "Agricultura y pesca cualificada",
    "Artesanos y trabajadores cualificados de las industrias manufactureras y la construcción (excepto operadores de instalaciones y maquinaria)": "Industria y construcción cualificada",
    "Operadores de instalaciones y maquinaria, y montadores": "Operadores de maquinaria",
    "Ocupaciones elementales": "Ocupaciones elementales",
    "Ocupaciones militares": "Militares",
}

SUELDO_ALTO = ["De 2.000 a 2.499 euros", "De 2.500 a 2.999 euros", "De 3.000 euros en adelante"]
NIVEL_UNIVERSITARIO = ["Doctorado", "Máster", "Título universitario (excepto doctorado o máster)"]
PRIMER_EMPLEO_RAPIDO = ["Continuó al menos 6 meses más en el trabajo que tenía mientras estudiaba",
                        "Menos de tres meses", "De 3 a 6 meses"]


def plain(text: str) -> str:
    return unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower().strip()


def load_table(dimension: str) -> pd.DataFrame:
    frame = pd.read_csv(EILU / TABLES[dimension], sep=";", encoding="utf-8-sig", dtype=str)
    frame.columns = ["sexo", "titulacion_eilu", "categoria", "valor"]
    frame = frame[frame["sexo"].eq("Ambos sexos")].copy()
    frame["porcentaje"] = pd.to_numeric(frame["valor"].str.replace(".", "", regex=False)
                                        .str.replace(",", ".", regex=False), errors="coerce")
    frame = frame[~frame["categoria"].str.startswith("Total")]
    frame["dimension"] = dimension
    if dimension == "ocupacion":
        frame["categoria"] = frame["categoria"].map(OCUPACION_CORTA).fillna(frame["categoria"])
    return frame[["titulacion_eilu", "dimension", "categoria", "porcentaje"]]


def field_equivalences(eilu_titles: set[str]) -> pd.DataFrame:
    fields = pd.read_csv(RAW / "uranking_2026_111_campos_2024_ESPAÑA.csv", sep=";", encoding="utf-8-sig")
    by_plain = {plain(t): t for t in eilu_titles}
    rows = []
    for field in fields["campo_estudio"].drop_duplicates():
        if plain(field) in by_plain:
            rows.append((field, by_plain[plain(field)], "EXACTA"))
        elif field in EQUIVALENCIAS and EQUIVALENCIAS[field] in eilu_titles:
            rows.append((field, EQUIVALENCIAS[field], "AGRUPADA_EN_EILU"))
        else:
            rows.append((field, None, "SIN_EQUIVALENCIA"))
    return pd.DataFrame(rows, columns=["campo_uranking", "titulacion_eilu", "tipo_equivalencia"])


def share(frame: pd.DataFrame, dimension: str, categories: list[str]) -> pd.Series:
    part = frame[frame["dimension"].eq(dimension) & frame["categoria"].isin(categories)]
    return part.groupby("titulacion_eilu")["porcentaje"].sum(min_count=1)


def top(frame: pd.DataFrame, dimension: str) -> pd.DataFrame:
    part = frame[frame["dimension"].eq(dimension)].dropna(subset=["porcentaje"])
    best = part.sort_values("porcentaje", ascending=False).drop_duplicates("titulacion_eilu")
    return best.set_index("titulacion_eilu")[["categoria", "porcentaje"]]


def main() -> None:
    eilu = pd.concat([load_table(d) for d in TABLES], ignore_index=True)
    eilu = eilu[~eilu["titulacion_eilu"].str.match(r"^\d{2} - |^TOTAL$")]
    equivalences = field_equivalences(set(eilu["titulacion_eilu"]))

    long = equivalences.dropna(subset=["titulacion_eilu"]).merge(eilu, on="titulacion_eilu", how="inner")
    long["fuente"] = "INE EILU-2019 (graduados 2013-2014, España, ambos sexos)"
    long.to_csv(PROCESSED / "salidas_profesionales_eilu2019_largo.csv", **CSV)

    rates = eilu[eilu["dimension"].eq("tasas")].pivot_table(
        index="titulacion_eilu", columns="categoria", values="porcentaje", aggfunc="first")
    occupation, sector = top(eilu, "ocupacion"), top(eilu, "sector")
    summary = equivalences.copy()
    t = summary["titulacion_eilu"]
    summary["tasa_empleo"] = t.map(rates.get("Tasa de empleo"))
    summary["tasa_paro"] = t.map(rates.get("Tasa de paro"))
    summary["pct_sueldo_neto_2000_o_mas"] = t.map(share(eilu, "sueldo", SUELDO_ALTO)).round(1)
    summary["pct_puesto_nivel_universitario"] = t.map(share(eilu, "nivel_formacion", NIVEL_UNIVERSITARIO)).round(1)
    summary["pct_primer_empleo_antes_6_meses"] = t.map(share(eilu, "primer_empleo", PRIMER_EMPLEO_RAPIDO)).round(1)
    summary["ocupacion_principal"] = t.map(occupation["categoria"])
    summary["pct_ocupacion_principal"] = t.map(occupation["porcentaje"])
    summary["sector_principal"] = t.map(sector["categoria"])
    summary["pct_sector_principal"] = t.map(sector["porcentaje"])
    summary.to_csv(PROCESSED / "salidas_profesionales_eilu2019_resumen.csv", **CSV)

    print(summary["tipo_equivalencia"].value_counts().to_string())
    print(f"Filas largas: {len(long)} · campos con datos: {summary['tasa_empleo'].notna().sum()}")
    print(summary.dropna(subset=["tasa_empleo"]).head(5).to_string(index=False))


if __name__ == "__main__":
    main()
