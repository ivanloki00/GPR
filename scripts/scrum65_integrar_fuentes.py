"""SCRUM-65: integra las fuentes laborales disponibles en el dataset del proyecto.

Ejecutar desde la raíz del repositorio:
    python scripts/scrum65_integrar_fuentes.py

La tabla principal mantiene una fila por universidad × grado × campus (109 filas).
Las fuentes laborales se conservan separadas por definición, cohorte y territorio.
La inserción UPV T3 se incorpora solo mediante las equivalencias del fichero de
revisión entregado por Lianghao: 12 registros con centro/campus identificado y
22 coincidencias nominales pendientes de confirmar. No se asignan valores a
dobles grados ni a títulos sin correspondencia directa.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DOCS = ROOT / "docs" / "entregables"
UPV_RAW = RAW / "upv_empleo_t3_2026"
CSV_OUT = {"sep": ";", "index": False, "encoding": "utf-8-sig", "decimal": "."}

NOTES = "notas_upv_uv_unificado_CONTRASTADAS.csv"
MAPPING = "propuesta_mapeo_grado_a_campo_sin_salarios.csv"
ENRICH = "enriquecimiento_ramas_insercion_2024.csv"
SALARY = "bases_cotizacion_unificadas_2021_2024_SIN_CRUCE.csv"
EILU_SUMMARY = "salidas_profesionales_eilu2019_resumen.csv"
EILU_LONG = "salidas_profesionales_eilu2019_largo.csv"

KEY = ["Universidad", "Grado", "Campus"]
T3_NUMERIC = [
    "n_respuestas_situacion", "n_empleado", "n_estudia_y_trabaja",
    "n_desempleado", "n_estudiante", "n_practicas", "n_ocupados",
    "empleo_entre_respondientes_pct",
    "relacion_empleo_titulacion_media_0_10",
    "tiempo_primer_empleo_meses",
]
T3_SOURCE_FIELDS = [
    "nivel_desglose", "centro_upv", "campus_upv", "cohorte_egreso",
    "anio_encuesta", "oleada", *T3_NUMERIC, "estado_situacion",
    "fuente_situacion", "fuente_adecuacion", "consulta",
    "fuente_centro_campus",
]


def read_csv(path: Path, sep=";") -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"No se encuentra el archivo requerido: {path.relative_to(ROOT)}")
    return pd.read_csv(path, sep=sep, encoding="utf-8-sig")


def create_portal_snapshot() -> pd.DataFrame:
    """Instantánea documental de SCRUM-27; no son salarios representativos por grado."""
    rows = [
        {
            "fuente": "InfoJobs", "fecha_consulta": "2026-10-25",
            "ubicacion": "Torrent/Valencia; municipios de la provincia",
            "experiencia": "Junior", "ocupacion": "Técnico/a Junior de Tratamiento y Control de Agua",
            "tipo_observacion": "Oferta", "salario_min_eur_anual": 18000,
            "salario_max_eur_anual": 20000, "salario_estimado_eur_anual": np.nan,
            "bruto_neto": "Bruto", "unidad": "EUR/año", "salario_publicado": "Sí",
            "decision": "Contexto separado",
            "motivo": "Una oferta concreta; no representa una media por grado ni todo Valencia ciudad.",
            "url": "https://infojobs.net/ofertas-trabajo/valencia-junior",
        },
        {
            "fuente": "InfoJobs", "fecha_consulta": "2026-10-25",
            "ubicacion": "Valencia", "experiencia": "Junior",
            "ocupacion": "Comercial junior (sector energético)", "tipo_observacion": "Oferta",
            "salario_min_eur_anual": np.nan, "salario_max_eur_anual": np.nan,
            "salario_estimado_eur_anual": np.nan, "bruto_neto": "No indicado",
            "unidad": "No indicada", "salario_publicado": "No",
            "decision": "Contexto separado; sin importe",
            "motivo": "La oferta consultada no mostraba salario en el resumen.",
            "url": "https://infojobs.net/ofertas-trabajo/valencia-junior",
        },
        {
            "fuente": "LinkedIn", "fecha_consulta": "2026-10-25",
            "ubicacion": "Valencia y municipios próximos", "experiencia": "Junior",
            "ocupacion": "Junior Pega Developer", "tipo_observacion": "Oferta",
            "salario_min_eur_anual": np.nan, "salario_max_eur_anual": np.nan,
            "salario_estimado_eur_anual": np.nan, "bruto_neto": "No indicado",
            "unidad": "No indicada", "salario_publicado": "No",
            "decision": "Contexto separado; sin importe",
            "motivo": "El listado público consultado no mostraba salario.",
            "url": "https://www.linkedin.com/jobs/search/?keywords=junior&location=Valencia%2C%20Valencian%20Community%2C%20Spain",
        },
        {
            "fuente": "LinkedIn", "fecha_consulta": "2026-10-25",
            "ubicacion": "Valencia y municipios próximos", "experiencia": "Junior",
            "ocupacion": "Junior Data & BI Analyst", "tipo_observacion": "Oferta",
            "salario_min_eur_anual": np.nan, "salario_max_eur_anual": np.nan,
            "salario_estimado_eur_anual": np.nan, "bruto_neto": "No indicado",
            "unidad": "No indicada", "salario_publicado": "No",
            "decision": "Contexto separado; sin importe",
            "motivo": "El listado público consultado no mostraba salario.",
            "url": "https://www.linkedin.com/jobs/search/?keywords=junior&location=Valencia%2C%20Valencian%20Community%2C%20Spain",
        },
        {
            "fuente": "Indeed", "fecha_consulta": "2026-10-25",
            "ubicacion": "Valencia provincia", "experiencia": "Junior incluido en la ocupación",
            "ocupacion": "Comercial junior", "tipo_observacion": "Estimación del portal",
            "salario_min_eur_anual": np.nan, "salario_max_eur_anual": np.nan,
            "salario_estimado_eur_anual": 20860, "bruto_neto": "Bruto (según página)",
            "unidad": "EUR/año", "salario_publicado": "Sí",
            "decision": "Contexto separado",
            "motivo": "Estimación agregada; la consulta no muestra tamaño de muestra ni periodo de referencia.",
            "url": "https://es.indeed.com/career/comercial-junior/salaries/Valencia-provincia",
        },
    ]
    return pd.DataFrame(rows)


def create_professional_source_register() -> pd.DataFrame:
    rows = [
        ["COIICV industrial (2023)", "Comunitat Valenciana", "Rangos junior (<3 años) por puesto",
         "No explicita bruto/neto ni periodicidad en la tabla consultada.",
         "Contexto cualitativo; no convertir rango en salario anual ni asignarlo a un grado."],
        ["Observatorio de la Ingeniería de España (2022)", "España", "Promedio global del sector",
         "No es un salario junior por grado en Valencia.",
         "Contexto general; no usar como variable por titulación."],
        ["COIICV informática (2012)", "No usar para ventana 2018–2024", "Estudio antiguo",
         "Fuera del periodo temporal definido para la comparación.",
         "Descartado de la matriz principal."],
        ["COIT/AEIT/IDC (2017)", "España", "Mapa/estudio sectorial",
         "Fuera del periodo 2018–2024.",
         "Contexto histórico, no integrar como salario actual."],
        ["COGITI (2023)", "España", "Barómetro laboral",
         "No aporta la variable salarial junior requerida.",
         "Contexto laboral; no imputar salario."],
    ]
    return pd.DataFrame(rows, columns=[
        "fuente", "territorio", "tipo_informacion",
        "limitacion_comparabilidad", "decision"
    ])


def load_upv_t3_matches() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Devuelve los registros T3 integrables, auditoría de las 51 fichas y títulos no incluidos."""
    review = read_csv(UPV_RAW / "datos" / "revision_catalogo_upv.csv")
    grade = read_csv(UPV_RAW / "datos" / "insercion_upv_t3_por_grado.csv")
    center = read_csv(UPV_RAW / "datos" / "insercion_upv_t3_por_centro.csv")

    if review.duplicated(["universidad", "grado_catalogo", "campus_catalogo"]).any():
        raise ValueError("La revisión del catálogo UPV contiene claves duplicadas.")
    if grade["titulacion_upv"].duplicated().any():
        raise ValueError("El CSV T3 por titulación contiene títulos duplicados.")
    if center.duplicated(["titulacion_upv", "campus_upv"]).any():
        raise ValueError("El CSV T3 por centro contiene títulos/campus duplicados.")
    if len(grade) != 35 or int(grade["n_respuestas_situacion"].gt(0).sum()) != 33:
        raise ValueError("La tabla T3 por titulación no coincide con los 35 títulos / 33 con respuestas del informe.")
    if len(center) != 12 or center["titulacion_upv"].nunique() != 6:
        raise ValueError("La tabla T3 por centro debe contener 12 fichas de seis titulaciones.")

    # Comprueba que las tasas publicadas se pueden reproducir a partir de los recuentos.
    for frame_name, frame in [("titulación", grade), ("centro", center)]:
        valid = frame["n_respuestas_situacion"].gt(0)
        expected_pct = (
            (frame.loc[valid, "n_empleado"] + frame.loc[valid, "n_estudia_y_trabaja"])
            / frame.loc[valid, "n_respuestas_situacion"] * 100
        )
        if not np.allclose(
            expected_pct.to_numpy(),
            frame.loc[valid, "empleo_entre_respondientes_pct"].to_numpy(),
            atol=0.02,
        ):
            raise ValueError(f"La tasa de empleo de T3 por {frame_name} no cuadra con los recuentos.")
        if not (
            frame.loc[valid, "n_ocupados"]
            == frame.loc[valid, "n_empleado"] + frame.loc[valid, "n_estudia_y_trabaja"]
        ).all():
            raise ValueError(f"El número de ocupados de T3 por {frame_name} no cuadra con los recuentos.")

    # Para las seis titulaciones desglosadas, los recuentos de los centros deben sumar el total.
    count_fields = [
        "n_respuestas_situacion", "n_empleado", "n_estudia_y_trabaja",
        "n_desempleado", "n_estudiante", "n_practicas", "n_ocupados",
    ]
    for title, group in center.groupby("titulacion_upv"):
        total = grade.loc[grade["titulacion_upv"].eq(title)]
        if len(total) != 1:
            raise ValueError(f"No hay un único total T3 por titulación para {title}.")
        sums = group[count_fields].sum()
        if not all(int(sums[c]) == int(total.iloc[0][c]) for c in count_fields):
            raise ValueError(f"Los centros no suman el total publicado para {title}.")

    grade_by_title = grade.set_index("titulacion_upv", drop=False)
    center_by_key = center.set_index(["titulacion_upv", "campus_upv"], drop=False)

    records = []
    for row in review.to_dict("records"):
        state = row["estado"]
        match = None
        match_type = "SIN_MATCH"
        final_state = state
        warning = "No se asigna indicador UPV T3 porque la ficha no tiene equivalencia directa en el catálogo del informe."

        title = row.get("titulacion_upv")
        campus = row.get("campus_catalogo")

        if state == "DESGLOSE_CENTRO_CONFIRMADO":
            key = (title, campus)
            if key not in center_by_key.index:
                raise ValueError(f"No se encuentra el desglose T3 por centro para {key}.")
            match = center_by_key.loc[key]
            match_type = "CENTRO_Y_CAMPUS"
            final_state = "DESGLOSE_CENTRO_CONFIRMADO"
            warning = "Centro y campus identificados en el CSV de desglose por centro."
        elif state == "COINCIDENCIA_NOMINAL":
            if title not in grade_by_title.index:
                raise ValueError(f"No se encuentra la titulación T3 para la coincidencia nominal: {title}.")
            match = grade_by_title.loc[title]
            match_type = "TITULACION_AGREGADA"
            final_state = "COINCIDENCIA_NOMINAL_PENDIENTE_CONFIRMACION"
            warning = (
                "Coincidencia literal de título, pero el informe SCRUM-64 indica que hay que confirmar "
                "título y campus antes de integrar. Los valores quedan solo en el CSV de auditoría."
            )

        record = {
            "Universidad": row["universidad"],
            "Grado": row["grado_catalogo"],
            "Campus": row["campus_catalogo"],
            "upv_t3_titulacion_fuente": title,
            "upv_t3_centro_catalogo": row.get("centro_upv"),
            "upv_t3_estado_catalogo": state,
            "upv_t3_tipo_match": match_type,
            "upv_t3_estado_integracion": final_state,
            "upv_t3_nota_revision": warning,
            "upv_t3_integrado_dataset_principal": bool(match_type == "CENTRO_Y_CAMPUS"),
        }
        if match is not None:
            for field in T3_SOURCE_FIELDS:
                record[f"upv_t3_{field}"] = match.get(field, np.nan)
        else:
            for field in T3_SOURCE_FIELDS:
                record[f"upv_t3_{field}"] = np.nan

        n = record.get("upv_t3_n_respuestas_situacion")
        if pd.notna(n) and n < 5:
            record["upv_t3_alerta_muestra"] = "MUESTRA_MUY_PEQUENA (<5 respuestas)"
        elif pd.notna(n):
            record["upv_t3_alerta_muestra"] = "Sin alerta por regla n<5; interpretar con cautela"
        else:
            record["upv_t3_alerta_muestra"] = "Sin dato T3"
        records.append(record)

    control = pd.DataFrame(records)
    if len(control) != 51:
        raise ValueError(f"Se esperaban 51 fichas UPV; se encontraron {len(control)}.")
    if control.duplicated(["Universidad", "Grado", "Campus"]).any():
        raise ValueError("El control T3 contiene claves de grado/campus duplicadas.")

    # Títulos del informe T3 que no aparecen en el catálogo GPR revisado.
    known_titles = set(review["titulacion_upv"].dropna())
    outside = grade[~grade["titulacion_upv"].isin(known_titles)].copy()
    outside["motivo"] = "Título del selector T3 que no figura como equivalencia directa en el catálogo UPV del proyecto."
    return control, grade, outside


def build_dataset():
    notes = read_csv(PROCESSED / NOTES)
    mapping = read_csv(PROCESSED / MAPPING).rename(columns={"Grado_original": "Grado"})
    enrich = read_csv(PROCESSED / ENRICH)
    salary = read_csv(PROCESSED / SALARY)
    eilu = read_csv(PROCESSED / EILU_SUMMARY)
    eilu_long = read_csv(PROCESSED / EILU_LONG)

    for name, frame in [("notas", notes), ("mapeo", mapping), ("enriquecimiento", enrich)]:
        if frame.duplicated(KEY).any():
            raise ValueError(f"{name}: hay claves universidad-grado-campus duplicadas.")
    if not (len(notes) == len(mapping) == len(enrich) == 109):
        raise ValueError("Se esperaban 109 filas en notas, mapeo y enriquecimiento.")

    base = notes.merge(
        mapping[KEY + [
            "Campo_U_Ranking_candidato", "Estado_mapeo", "Justificacion",
            "Anos_nota_contrastados", "Notas_validadas",
        ]],
        on=KEY, how="left", validate="one_to_one"
    )
    enrich_cols = [
        "Universidad", "Grado", "Campus", "Rama_conocimiento",
        "Plazas_ofertadas_2024", "tasa_afiliacion_2024",
        "tasa_adecuacion_2024", "cotizacion_anio1_eur",
    ]
    base = base.merge(
        enrich[enrich_cols], on=KEY, how="left", validate="one_to_one"
    )

    # Cotización nacional U-Ranking 2024: se conserva por campo y no se presenta como salario local/junior.
    salary_detail = salary[
        salary["nivel_desglose"].eq("campo_detallado")
        & pd.to_numeric(salary["anio_observacion"], errors="coerce").eq(2024)
    ].copy()
    if salary_detail["campo_estudio"].duplicated().any():
        raise ValueError("La fuente de cotización 2024 contiene campos duplicados.")
    salary_cols = [
        "campo_estudio", "valor_eur_anual", "cohorte_egreso",
        "anos_despues_egreso", "ambito_geografico", "tipo_indicador",
        "poblacion", "fuente_url",
    ]
    base = base.merge(
        salary_detail[salary_cols],
        left_on="Campo_U_Ranking_candidato", right_on="campo_estudio",
        how="left", validate="many_to_one"
    )

    # EILU-2019 es otra cohorte y otro tipo de medida; se deja en columnas separadas.
    if eilu["campo_uranking"].duplicated().any():
        raise ValueError("EILU resumen contiene campos U-Ranking duplicados.")
    eilu_cols = [
        "campo_uranking", "titulacion_eilu", "tipo_equivalencia",
        "tasa_empleo", "tasa_paro", "pct_sueldo_neto_2000_o_mas",
        "pct_puesto_nivel_universitario", "pct_primer_empleo_antes_6_meses",
        "ocupacion_principal", "pct_ocupacion_principal",
        "sector_principal", "pct_sector_principal",
    ]
    base = base.merge(
        eilu[eilu_cols],
        left_on="Campo_U_Ranking_candidato", right_on="campo_uranking",
        how="left", validate="many_to_one"
    )

    # UPV T3 2026: 12 filas con centro/campus identificado y 22 coincidencias
    # nominales provisionales. La UV y los títulos sin equivalencia quedan vacíos.
    t3_control, t3_grade, t3_outside = load_upv_t3_matches()
    # En la tabla principal solo se integran los 12 registros con centro y campus
    # identificados. Los 22 valores agregados por titulación se conservan en el
    # CSV de auditoría hasta que el equipo confirme el campus, tal como pide SCRUM-64.
    t3_meta_cols = KEY + [
        "upv_t3_titulacion_fuente", "upv_t3_centro_catalogo",
        "upv_t3_estado_catalogo", "upv_t3_tipo_match",
        "upv_t3_estado_integracion", "upv_t3_nota_revision",
        "upv_t3_integrado_dataset_principal",
    ]
    base = base.merge(
        t3_control[t3_meta_cols],
        on=KEY, how="left", validate="one_to_one"
    )
    t3_main = t3_control[
        t3_control["upv_t3_integrado_dataset_principal"]
    ][KEY + [c for c in t3_control.columns if c.startswith("upv_t3_") and c not in t3_meta_cols]]
    base = base.merge(t3_main, on=KEY, how="left", validate="one_to_one")
    uv_mask = base["Universidad"].eq("UV")
    base.loc[uv_mask, "upv_t3_estado_integracion"] = "NO_APLICA_UV"
    base.loc[uv_mask, "upv_t3_nota_revision"] = "La fuente T3 aportada corresponde exclusivamente a titulaciones UPV."
    base.loc[uv_mask, "upv_t3_integrado_dataset_principal"] = False

    # Metadatos de fuentes y significado de variables.
    base = base.rename(columns={
        "Campo_U_Ranking_candidato": "campo_uranking_candidato",
        "Justificacion": "justificacion_mapeo",
        "Anos_nota_contrastados": "anos_nota_contrastados",
        "Notas_validadas": "estado_fuente_nota",
        "tasa_afiliacion_2024": "tasa_afiliacion_uranking_2024_pct",
        "tasa_adecuacion_2024": "tasa_adecuacion_uranking_2024_pct",
        "cotizacion_anio1_eur": "cotizacion_primer_anio_uranking_eur",
        "valor_eur_anual": "base_media_cotizacion_uranking_2024_eur_anual",
        "cohorte_egreso": "cohorte_cotizacion_uranking",
        "anos_despues_egreso": "anos_despues_egreso_uranking",
        "ambito_geografico": "territorio_cotizacion_uranking",
        "tipo_indicador": "tipo_indicador_cotizacion_uranking",
        "poblacion": "poblacion_cotizacion_uranking",
        "fuente_url": "url_cotizacion_uranking",
        "tasa_empleo": "tasa_empleo_eilu2019_pct",
        "tasa_paro": "tasa_paro_eilu2019_pct",
        "pct_sueldo_neto_2000_o_mas": "pct_sueldo_neto_mas_2000_eilu2019",
        "pct_puesto_nivel_universitario": "pct_puesto_nivel_universitario_eilu2019",
        "pct_primer_empleo_antes_6_meses": "pct_primer_empleo_hasta_6m_o_continuidad_eilu2019",
        "ocupacion_principal": "ocupacion_principal_eilu2019",
        "pct_ocupacion_principal": "pct_ocupacion_principal_eilu2019",
        "sector_principal": "sector_principal_eilu2019",
        "pct_sector_principal": "pct_sector_principal_eilu2019",
        "tipo_equivalencia": "tipo_equivalencia_eilu2019",
        "titulacion_eilu": "titulacion_eilu2019",
    })
    base["cohorte_eilu2019"] = "2013-2014"
    base["ano_encuesta_eilu2019"] = 2019
    base["territorio_eilu2019"] = "España"
    base["sexo_eilu2019"] = "Ambos sexos"
    base["fuente_eilu2019"] = "INE · Encuesta de Inserción Laboral de Titulados Universitarios 2019"
    base["url_indicadores_insercion_uranking"] = "https://www.u-ranking.es/insercion-SUE"
    base["url_insercion_upv_t3"] = "https://www.upv.es/contenidos/sieobs/datos-hoy/"
    base["nota_interpretacion_eilu2019"] = (
        "Graduados 2013-14 entrevistados en 2019; no es la misma cohorte que U-Ranking 2024. "
        "El indicador de primer empleo incluye continuidad de empleo durante los estudios."
    )
    base["nota_interpretacion_upv_t3"] = (
        "Egresados UPV 2021-22 encuestados en 2026. Empleo entre respondientes y adecuación 0-10; "
        "no es salario ni tasa de inserción de toda la población. La vista por titulación es agregada; "
        "los 22 casos nominales requieren confirmar el campus. La medida de primer empleo no está disponible."
    )
    base["estado_integracion_mapeo"] = np.select(
        [
            base["campo_uranking_candidato"].isna() | base["campo_uranking_candidato"].eq(""),
            base["Estado_mapeo"].eq("REVISION_MANUAL"),
            base["Estado_mapeo"].eq("SINONIMO_PROPUESTO"),
            base["Estado_mapeo"].eq("COINCIDENCIA_NOMBRE"),
            base["Estado_mapeo"].eq("DOBLE_GRADO_SIN_EQUIVALENTE"),
            base["Estado_mapeo"].eq("PENDIENTE_HOMOLOGACION"),
        ],
        [
            "SIN_CAMPO_CANDIDATO",
            "REVISION_MANUAL",
            "SINONIMO_PENDIENTE_VALIDACION",
            "COINCIDENCIA_LITERAL_PENDIENTE_CONFIRMACION",
            "DOBLE_GRADO_SIN_EQUIVALENTE",
            "PENDIENTE_HOMOLOGACION",
        ],
        default="PENDIENTE_REVISION",
    )
    base["nota_sobre_repeticion"] = (
        "Las medidas U-Ranking/EILU son nacionales por campo; varios grados/campus pueden compartir el valor. "
        "No contar esas filas como salarios independientes."
    )

    # Orden principal: primero las claves y notas, después fuentes laborales separadas.
    preferred = [
        *KEY, "2022", "2023", "2024", "2025", "2026",
        "Media_verificada_2022_2026", "Anos_con_dato", "Estado_revision",
        "Fuente_nota", "Criterio_lista", "Observaciones",
        "campo_uranking_candidato", "Estado_mapeo", "estado_integracion_mapeo",
        "justificacion_mapeo", "anos_nota_contrastados", "estado_fuente_nota",
        "Rama_conocimiento", "cotizacion_primer_anio_uranking_eur",
        "base_media_cotizacion_uranking_2024_eur_anual",
        "cohorte_cotizacion_uranking", "anos_despues_egreso_uranking",
        "territorio_cotizacion_uranking", "tipo_indicador_cotizacion_uranking",
        "poblacion_cotizacion_uranking", "url_cotizacion_uranking",
        "tasa_afiliacion_uranking_2024_pct", "tasa_adecuacion_uranking_2024_pct",
        "tasa_empleo_eilu2019_pct", "tasa_paro_eilu2019_pct",
        "pct_sueldo_neto_mas_2000_eilu2019", "pct_puesto_nivel_universitario_eilu2019",
        "pct_primer_empleo_hasta_6m_o_continuidad_eilu2019",
        "ocupacion_principal_eilu2019", "pct_ocupacion_principal_eilu2019",
        "sector_principal_eilu2019", "pct_sector_principal_eilu2019",
        "titulacion_eilu2019", "tipo_equivalencia_eilu2019",
        "cohorte_eilu2019", "ano_encuesta_eilu2019", "territorio_eilu2019",
        "sexo_eilu2019", "fuente_eilu2019", "url_indicadores_insercion_uranking",
        "nota_interpretacion_eilu2019",
        "upv_t3_estado_integracion", "upv_t3_tipo_match", "upv_t3_estado_catalogo",
        "upv_t3_titulacion_fuente", "upv_t3_centro_catalogo",
        "upv_t3_nivel_desglose", "upv_t3_centro_upv", "upv_t3_campus_upv",
        "upv_t3_cohorte_egreso", "upv_t3_anio_encuesta", "upv_t3_oleada",
        "upv_t3_n_respuestas_situacion", "upv_t3_n_empleado",
        "upv_t3_n_estudia_y_trabaja", "upv_t3_n_desempleado",
        "upv_t3_n_estudiante", "upv_t3_n_practicas", "upv_t3_n_ocupados",
        "upv_t3_empleo_entre_respondientes_pct",
        "upv_t3_relacion_empleo_titulacion_media_0_10",
        "upv_t3_tiempo_primer_empleo_meses", "upv_t3_estado_situacion",
        "upv_t3_fuente_situacion", "upv_t3_fuente_adecuacion",
        "upv_t3_consulta", "upv_t3_fuente_centro_campus",
        "upv_t3_alerta_muestra", "upv_t3_nota_revision",
        "url_insercion_upv_t3", "nota_interpretacion_upv_t3",
        "nota_sobre_repeticion",
    ]
    base = base[[c for c in preferred if c in base.columns]]

    # Exportables complementarios y resumen.
    eilu_export = eilu.copy()
    eilu_export["cohorte_graduacion"] = "2013-2014"
    eilu_export["ano_encuesta"] = 2019
    eilu_export["territorio"] = "España"
    eilu_export["sexo"] = "Ambos sexos"
    eilu_export["fuente"] = "INE EILU-2019"

    portal = create_portal_snapshot()
    professionals = create_professional_source_register()
    pending_mappings = base[
        base["Estado_mapeo"].isin([
            "REVISION_MANUAL", "DOBLE_GRADO_SIN_EQUIVALENTE", "PENDIENTE_HOMOLOGACION"
        ])
    ].copy()

    t3_control = t3_control.sort_values(["Grado", "Campus"]).reset_index(drop=True)
    t3_outside = t3_outside.sort_values("titulacion_upv").reset_index(drop=True)

    # Métricas que distinguen coincidencias confirmadas y nominales provisionales.
    counts = {
        "filas_grado_campus": len(base),
        "claves_grado_campus_duplicadas": int(base.duplicated(KEY).sum()),
        "filas_upv": int(base["Universidad"].eq("UPV").sum()),
        "filas_uv": int(base["Universidad"].eq("UV").sum()),
        "filas_con_campo_uranking_candidato": int(base["campo_uranking_candidato"].notna().sum()),
        "filas_sin_campo_uranking_candidato": int(base["campo_uranking_candidato"].isna().sum()),
        "campos_uranking_candidatos_unicos": int(base["campo_uranking_candidato"].nunique()),
        "filas_con_cotizacion_uranking_2024": int(base["base_media_cotizacion_uranking_2024_eur_anual"].notna().sum()),
        "filas_con_eilu2019": int(base["tasa_empleo_eilu2019_pct"].notna().sum()),
        "upv_t3_registros_centro_confirmado": int(base["upv_t3_estado_integracion"].eq("DESGLOSE_CENTRO_CONFIRMADO").sum()),
        "upv_t3_coincidencia_nominal_pendiente": int(base["upv_t3_estado_integracion"].eq("COINCIDENCIA_NOMINAL_PENDIENTE_CONFIRMACION").sum()),
        "upv_t3_registros_integrados_dataset_principal": int(base["upv_t3_n_respuestas_situacion"].notna().sum()),
        "upv_t3_registros_candidatos_en_auditoria": int(t3_control["upv_t3_tipo_match"].isin(["CENTRO_Y_CAMPUS", "TITULACION_AGREGADA"]).sum()),
        "upv_t3_muestra_muy_pequena_integrada": int(base["upv_t3_alerta_muestra"].eq("MUESTRA_MUY_PEQUENA (<5 respuestas)").sum()),
        "upv_t3_sin_equivalencia_directa": int(base["upv_t3_estado_integracion"].eq("ITINERARIO_SIN_EQUIVALENCIA_DIRECTA").sum()),
        "upv_t3_sin_coincidencia_nominal": int(base["upv_t3_estado_integracion"].eq("SIN_COINCIDENCIA_NOMINAL").sum()),
        "upv_t3_uv_no_aplica": int(base["upv_t3_estado_integracion"].eq("NO_APLICA_UV").sum()),
        "upv_t3_titulos_selector": len(t3_grade),
        "upv_t3_titulos_con_respuestas": int(t3_grade["n_respuestas_situacion"].gt(0).sum()),
        "upv_t3_respuestas_titulacion_total": int(t3_grade["n_respuestas_situacion"].sum()),
        "upv_t3_fichas_centro": int(len(read_csv(UPV_RAW / "datos" / "insercion_upv_t3_por_centro.csv"))),
        "upv_t3_titulos_fuera_catalogo": int(len(t3_outside)),
        "upv_t3_tiempo_primer_empleo_con_dato": int(base["upv_t3_tiempo_primer_empleo_meses"].notna().sum()),
        "mapeos_revision_manual": int(base["Estado_mapeo"].eq("REVISION_MANUAL").sum()),
        "mapeos_sinonimo_pendiente": int(base["Estado_mapeo"].eq("SINONIMO_PROPUESTO").sum()),
        "mapeos_literal_pendiente": int(base["Estado_mapeo"].eq("COINCIDENCIA_NOMBRE").sum()),
        "dobles_grados_sin_equivalencia": int(base["Estado_mapeo"].eq("DOBLE_GRADO_SIN_EQUIVALENTE").sum()),
        "pendientes_homologacion": int(base["Estado_mapeo"].eq("PENDIENTE_HOMOLOGACION").sum()),
    }
    summary = pd.DataFrame([{"indicador": k, "valor": v} for k, v in counts.items()])

    return base, summary, eilu_export, portal, professionals, pending_mappings, t3_control, t3_outside


def write_report(summary: pd.DataFrame) -> None:
    values = dict(zip(summary["indicador"], summary["valor"]))
    report = f"""# SCRUM-65 · Integración de fuentes laborales y de inserción

**Responsable:** José Miguel García Ríos  
**Fecha de ejecución:** 12/12/2026  
**Script reproducible:** `python scripts/scrum65_integrar_fuentes.py`

## Qué contiene el dataset

`data/processed/SCRUM65_dataset_enriquecido_grado_campus.csv` conserva una fila por universidad, grado y campus (**{int(values['filas_grado_campus'])} filas; {int(values['filas_upv'])} UPV y {int(values['filas_uv'])} UV**). Se han integrado columnas separadas para no confundir fuentes con cohortes o unidades distintas:

1. Notas de corte UPV/UV 2022–2026 y trazabilidad de la fuente.
2. Campo U-Ranking candidato, estado de mapeo y rama de conocimiento.
3. Base media anual de cotización y tasas de afiliación/adecuación U-Ranking 2024.
4. Indicadores INE EILU-2019 por campo: empleo, paro, tramos de sueldo neto, adecuación, primer empleo, ocupación y sector.
5. Indicadores T3 del Observatorio de Empleo UPV 2026: empleo entre respondientes y relación empleo–titulación por grado o por centro cuando el desglose está disponible.

## Inserción laboral UPV T3 (SCRUM-64)

**Fuente:** Observatorio de Empleo de la UPV, informe T3 publicado en 2026. Población: egresados UPV del curso **2021–2022**, encuestados en **2026**. No son salarios ni tasas para todas las personas graduadas; son respuestas a la encuesta.

La revisión del catálogo del proyecto contiene 51 fichas UPV:
- **12** con desglose de centro y campus identificado; se usa el dato del centro correspondiente.
- **22** con coincidencia nominal de titulación; se incorpora el dato agregado por titulación, pero queda marcado como **pendiente de confirmar campus**.
- **15** itinerarios/dobles grados sin equivalencia directa; se dejan sin indicador.
- **2** títulos sin coincidencia nominal; se dejan sin indicador.

En el dataset principal se integran **{int(values['upv_t3_registros_integrados_dataset_principal'])} filas T3**, todas con centro/campus identificado. Las **{int(values['upv_t3_coincidencia_nominal_pendiente'])} coincidencias nominales** tienen valores candidatos en el CSV de auditoría, pero no se incorporan al dataset principal hasta confirmar título y campus. En total hay {int(values['upv_t3_registros_candidatos_en_auditoria'])} registros candidatos con valores disponibles en la auditoría. No se ha rellenado el tiempo hasta el primer empleo porque el informe T3 no aporta esa medida por titulación.

El informe T3 original indica 35 títulos en el selector, 33 con respuestas y 1.067 respuestas de situación laboral sumadas por titulación. El CSV por centro contiene 12 fichas de seis titulaciones. Para esas seis se usa el desglose por centro en lugar de repetir el total de titulación. Se han comprobado las sumas de categorías entre el total por titulación y sus dos centros.

**Interpretación del porcentaje de empleo:** (empleados + estudiantes que trabajan) / respuestas válidas. Las prácticas se muestran aparte y no entran en el numerador. La adecuación es una media de 0 a 10 entre personas empleadas; el informe no publica el número de respuestas de esa pregunta. No extrapolar estos resultados a la UV.

## Otras fuentes

### U-Ranking / SIIU 2024
Base media anual de cotización por campo, España, cohorte 2019–2020 observada en 2024. Es una base de cotización, no salario junior ni salario específico de Valencia. Los valores se repiten si varias titulaciones comparten el campo; no son observaciones independientes.

### INE EILU-2019
Graduados de 2013–2014 entrevistados en 2019, España. Sus tasas y tramos de sueldo neto se conservan separados de U-Ranking 2024. La variable de primer empleo incluye también continuidad en un empleo que ya tenían durante los estudios; no es una medida pura de tiempo hasta el primer empleo.

### Portales y colegios profesionales
Los portales de empleo y los informes profesionales se conservan en tablas separadas de contexto. No se mezclan ofertas, estimaciones, rangos junior y bases de cotización en una misma variable salarial.

## Estado de las equivalencias

Hay {int(values['filas_con_campo_uranking_candidato'])} filas con un campo U-Ranking candidato y {int(values['filas_sin_campo_uranking_candidato'])} sin candidato; aparecen {int(values['campos_uranking_candidatos_unicos'])} campos nacionales distintos. El mapeo conserva sus estados: {int(values['mapeos_literal_pendiente'])} coincidencias literales, {int(values['mapeos_sinonimo_pendiente'])} sinónimos propuestos, {int(values['mapeos_revision_manual'])} revisiones manuales, {int(values['dobles_grados_sin_equivalencia'])} dobles grados sin equivalente y {int(values['pendientes_homologacion'])} pendientes de homologación. Ningún sinónimo ni caso manual se convierte automáticamente en una equivalencia aprobada.

## Archivos generados

- `data/processed/SCRUM65_dataset_enriquecido_grado_campus.csv`
- `data/processed/SCRUM65_resumen_integracion.csv`
- `data/processed/SCRUM65_upv_t3_control_coincidencias.csv`
- `data/processed/SCRUM65_upv_t3_titulos_fuera_catalogo.csv`
- `data/processed/SCRUM65_eilu2019_campos.csv`
- `data/processed/SCRUM65_portales_empleo_contexto.csv`
- `data/processed/SCRUM65_informes_profesionales_decision.csv`
- `data/processed/SCRUM65_mapeos_para_revision.csv`

Los ficheros originales de SCRUM-64 se conservan en `data/raw/upv_empleo_t3_2026/`.

## Reproducción

Instalar dependencias si es necesario: `python -m pip install -r requirements.txt`.

Desde la raíz del repositorio:
```bash
python scripts/scrum65_integrar_fuentes.py
```
"""
    (DOCS / "SCRUM65_integracion_fuentes.md").write_text(report, encoding="utf-8")


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)

    (base, summary, eilu, portal, professionals, pending_mappings,
     t3_control, t3_outside) = build_dataset()

    base.to_csv(PROCESSED / "SCRUM65_dataset_enriquecido_grado_campus.csv", **CSV_OUT)
    summary.to_csv(PROCESSED / "SCRUM65_resumen_integracion.csv", **CSV_OUT)
    eilu.to_csv(PROCESSED / "SCRUM65_eilu2019_campos.csv", **CSV_OUT)
    portal.to_csv(PROCESSED / "SCRUM65_portales_empleo_contexto.csv", **CSV_OUT)
    professionals.to_csv(PROCESSED / "SCRUM65_informes_profesionales_decision.csv", **CSV_OUT)
    pending_mappings.to_csv(PROCESSED / "SCRUM65_mapeos_para_revision.csv", **CSV_OUT)
    t3_control.to_csv(PROCESSED / "SCRUM65_upv_t3_control_coincidencias.csv", **CSV_OUT)
    t3_outside.to_csv(PROCESSED / "SCRUM65_upv_t3_titulos_fuera_catalogo.csv", **CSV_OUT)
    write_report(summary)

    # Controles finales independientes del contenido del informe.
    if len(base) != 109 or base.duplicated(KEY).any():
        raise ValueError("El dataset final debe tener 109 claves únicas universidad-grado-campus.")
    if int(base["upv_t3_estado_integracion"].eq("DESGLOSE_CENTRO_CONFIRMADO").sum()) != 12:
        raise ValueError("El cruce T3 por centro debe contener 12 filas.")
    if int(base["upv_t3_estado_integracion"].eq("COINCIDENCIA_NOMINAL_PENDIENTE_CONFIRMACION").sum()) != 22:
        raise ValueError("El cruce T3 nominal debe contener 22 filas pendientes.")
    if int(base["upv_t3_n_respuestas_situacion"].notna().sum()) != 12:
        raise ValueError("El dataset principal solo debe integrar los 12 registros con centro/campus identificado.")
    if base.loc[base["Universidad"].eq("UV"), "upv_t3_n_respuestas_situacion"].notna().any():
        raise ValueError("No se deben asignar indicadores de la UPV a titulaciones UV.")

    print("SCRUM-65 VALIDADO")
    print(f"Dataset: {len(base)} filas grado-campus ({base['Universidad'].eq('UPV').sum()} UPV, {base['Universidad'].eq('UV').sum()} UV)")
    print("T3 UPV: 12 centro/campus identificados + 22 coincidencias nominales pendientes")
    print(f"Indicadores T3 integrados (centro/campus identificado): {base['upv_t3_n_respuestas_situacion'].notna().sum()}")
    print(f"Coincidencias nominales conservadas solo en auditoría: {base['upv_t3_estado_integracion'].eq('COINCIDENCIA_NOMINAL_PENDIENTE_CONFIRMACION').sum()}")
    print(f"Sin equivalencia directa: {base['upv_t3_estado_integracion'].eq('ITINERARIO_SIN_EQUIVALENCIA_DIRECTA').sum() + base['upv_t3_estado_integracion'].eq('SIN_COINCIDENCIA_NOMINAL').sum()}")
    print("El tiempo hasta el primer empleo se mantiene vacío; no se ha inventado.")
    print("Los mapeos U-Ranking siguen marcados como candidatos cuando no están validados.")


if __name__ == "__main__":
    main()
