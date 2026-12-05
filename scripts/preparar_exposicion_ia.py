"""Exposición a la IA generativa por grupo de ocupación y por campo de estudio.

Ejecutar desde la raíz del repositorio (después de preparar_salidas_profesionales.py):

    python scripts/preparar_exposicion_ia.py

Fuente: OIT, Working Paper 140 (2025), «Generative AI and Jobs: A Refined Global
Index of Occupational Exposure», Tabla A1: media y desviación típica de la puntuación
de automatización de tareas (0–1) y gradiente de exposición de 426 ocupaciones
ISCO-08 a 4 dígitos. Extraída de la versión web del documento a
data/raw/oit_ia/oit_wp140_tablaA1_exposicion_isco08.csv.

Método:
1. Grupo de ocupación (ISCO-08 a 1 dígito = gran grupo CNO-11): media simple de las
   ocupaciones del grupo y % de ocupaciones en los gradientes 1–4 («expuestas»).
   No se pondera por empleo: la OIT no publica el empleo español por ocupación a 4 dígitos.
2. Campo de estudio: media de la exposición de los grupos, ponderada por el reparto de
   ocupaciones de sus titulados en la EILU-2019. Se excluyen las ocupaciones militares
   (sin dato en la OIT) y se reescala el resto al 100 %.

Limitación: dentro de un gran grupo la exposición varía mucho (p. ej. profesionales:
de médicos a desarrolladores web). El índice por campo refleja solo la mezcla de grandes
grupos en que trabajan sus titulados. Es exposición potencial, no destrucción de empleo.

Salidas:
    data/processed/exposicion_ia_grupos_cno11.csv
    data/processed/exposicion_ia_por_campo.csv
    data/processed/exposicion_ia_ocupaciones_extremos.csv
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
SOURCE = ROOT / "data" / "raw" / "oit_ia" / "oit_wp140_tablaA1_exposicion_isco08.csv"
CSV = {"sep": ";", "index": False, "encoding": "utf-8-sig"}

# ISCO-08 a 1 dígito -> etiqueta corta del gran grupo CNO-11 (la usada para la EILU).
GRUPOS = {
    "1": "Directivos y gerentes",
    "2": "Profesionales científicos e intelectuales",
    "3": "Técnicos de apoyo",
    "4": "Administrativos y oficina",
    "5": "Servicios, comercio y restauración",
    "6": "Agricultura y pesca cualificada",
    "7": "Industria y construcción cualificada",
    "8": "Operadores de maquinaria",
    "9": "Ocupaciones elementales",
}

# Traducción de las ocupaciones mostradas en la app (extremos de la Tabla A1).
TRADUCCION = {
    "Data Entry Clerks": "Grabadores de datos",
    "Typists and Word Processing Operators": "Mecanógrafos y operadores de tratamiento de textos",
    "Accounting and Bookkeeping Clerks": "Empleados de contabilidad",
    "Statistical, Finance and Insurance Clerks": "Empleados de estadística, finanzas y seguros",
    "Securities and Finance Dealers and Brokers": "Agentes y corredores de bolsa y finanzas",
    "Clerical Support Workers Not Elsewhere Classified": "Otros empleados administrativos",
    "Financial Analysts": "Analistas financieros",
    "Payroll Clerks": "Empleados de nóminas",
    "Contact Centre Salespersons": "Vendedores de centros de llamadas",
    "Web and Multimedia Developers": "Desarrolladores web y multimedia",
    "Credit and Loans Officers": "Analistas de créditos y préstamos",
    "General Office Clerks": "Empleados administrativos generales",
    "Personnel Clerks": "Empleados de personal",
}


def main() -> None:
    occupations = pd.read_csv(SOURCE, sep=";", encoding="utf-8-sig", dtype={"isco08_4d": str})
    occupations["grupo"] = occupations["isco08_4d"].str[0].map(GRUPOS)
    occupations["expuesta"] = occupations["gradiente"].str.startswith("Gradient")
    occupations["gradiente_alto"] = occupations["gradiente"].isin(["Gradient 3", "Gradient 4"])

    groups = (occupations.groupby("grupo")
              .agg(isco08_1d=("isco08_4d", lambda s: s.str[0].iloc[0]),
                   n_ocupaciones=("isco08_4d", "size"),
                   exposicion_media=("media_exposicion", "mean"),
                   exposicion_min=("media_exposicion", "min"),
                   exposicion_max=("media_exposicion", "max"),
                   pct_ocupaciones_expuestas=("expuesta", "mean"),
                   pct_gradiente_3_4=("gradiente_alto", "mean"))
              .reset_index().sort_values("isco08_1d"))
    groups[["pct_ocupaciones_expuestas", "pct_gradiente_3_4"]] *= 100
    groups = groups.round(3)
    groups["fuente"] = "OIT WP140 (2025), Tabla A1; media simple de ocupaciones ISCO-08 a 4 dígitos"
    groups.to_csv(PROCESSED / "exposicion_ia_grupos_cno11.csv", **CSV)

    careers = pd.read_csv(PROCESSED / "salidas_profesionales_eilu2019_largo.csv", sep=";", encoding="utf-8-sig")
    occ = careers[careers["dimension"].eq("ocupacion")].merge(
        groups[["grupo", "exposicion_media", "pct_ocupaciones_expuestas"]],
        left_on="categoria", right_on="grupo", how="inner")
    occ["w"] = occ["porcentaje"]
    fields = (occ.groupby("campo_uranking")
              .apply(lambda g: pd.Series({
                  "exposicion_ia": (g["w"] * g["exposicion_media"]).sum() / g["w"].sum(),
                  "pct_empleo_en_ocupaciones_expuestas": (g["w"] * g["pct_ocupaciones_expuestas"]).sum() / g["w"].sum(),
                  "pct_cubierto": g["w"].sum()}), include_groups=False)
              .reset_index())
    fields["ranking"] = fields["exposicion_ia"].rank(ascending=False, method="min").astype(int)
    fields["n_campos"] = len(fields)
    fields = fields.round(3).sort_values("exposicion_ia", ascending=False)
    fields.to_csv(PROCESSED / "exposicion_ia_por_campo.csv", **CSV)

    top = occupations.sort_values("media_exposicion", ascending=False).head(10).copy()
    top["ocupacion_es"] = top["ocupacion_en"].map(TRADUCCION)
    top[["gradiente", "isco08_4d", "ocupacion_en", "ocupacion_es", "media_exposicion", "grupo"]].to_csv(
        PROCESSED / "exposicion_ia_ocupaciones_extremos.csv", **CSV)

    print(groups[["grupo", "n_ocupaciones", "exposicion_media", "pct_ocupaciones_expuestas"]].to_string(index=False))
    print(fields["exposicion_ia"].describe().round(3).to_string())
    print(fields.head(5).to_string(index=False)); print(fields.tail(5).to_string(index=False))
    missing = top["ocupacion_es"].isna().sum()
    if missing:
        raise ValueError(f"Faltan {missing} traducciones en TRADUCCION")


if __name__ == "__main__":
    main()
