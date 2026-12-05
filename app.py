import csv
import gzip
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data" / "processed"
STATIC = ROOT / "dashboard"


def read_csv(filename, delimiter=";"):
    with (PROCESSED / filename).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file, delimiter=delimiter))


def number(value):
    if value in ("", None):
        return None
    return float(value.replace(",", "."))


def build_payload():
    notes = read_csv("notas_upv_uv_unificado_CONTRASTADAS.csv")
    reference_notes = read_csv("grados_upv_uv_unificado.csv", delimiter=",")
    salaries = read_csv("bases_cotizacion_unificadas_2021_2024_SIN_CRUCE.csv")
    coverage = read_csv("cobertura_notas_anio.csv", delimiter=",")
    mapping = read_csv("propuesta_mapeo_grado_a_campo_sin_salarios.csv")
    enrichment = read_csv("enriquecimiento_ramas_insercion_2024.csv")
    sensitivity = read_csv("SCRUM45_sensibilidad.csv")
    model_summary = read_csv("modelo_cotizacion_2024_resumen.csv")
    model_coefficients = read_csv("modelo_cotizacion_2024_coeficientes.csv")
    model_fields = read_csv("modelo_cotizacion_2024_campos.csv")
    forecast = read_csv("prediccion_notas_2027.csv")
    backtest = read_csv("prediccion_notas_2027_backtest.csv")
    careers_summary = read_csv("salidas_profesionales_eilu2019_resumen.csv")
    careers_long = read_csv("salidas_profesionales_eilu2019_largo.csv")
    ai_groups = read_csv("exposicion_ia_grupos_cno11.csv")
    ai_fields = read_csv("exposicion_ia_por_campo.csv")
    ai_top = read_csv("exposicion_ia_ocupaciones_extremos.csv")
    salary_by_field = {
        row["campo_estudio"]: number(row["valor_eur_anual"])
        for row in salaries
        if row["nivel_desglose"] == "campo_detallado"
    }
    mapping_by_degree = {
        (row["Universidad"], row["Grado_original"], row["Campus"]): row
        for row in mapping
    }
    enrichment_by_degree = {
        (row["Universidad"], row["Grado"], row["Campus"]): row
        for row in enrichment
    }
    reference_by_degree = {
        (row["Universidad"], row["Grado"], row["Campus"]): row
        for row in reference_notes
    }
    note_rows = []
    for row in notes:
        years = {year: number(row[year]) for year in ("2022", "2023", "2024", "2025", "2026")}
        enriched = enrichment_by_degree.get(
            (row["Universidad"], row["Grado"], row["Campus"]),
            {},
        )
        reference = reference_by_degree.get(
            (row["Universidad"], row["Grado"], row["Campus"]),
            {},
        )
        verified_average = number(row["Media_verificada_2022_2026"])
        reference_average = number(
            reference.get("Media_2022_2026_Final")
            or reference.get("Media_2022_2026")
        )
        average = verified_average if verified_average is not None else reference_average
        field = mapping_by_degree.get(
            (row["Universidad"], row["Grado"], row["Campus"]),
            {},
        ).get("Campo_U_Ranking_candidato")
        note_rows.append(
            {
                "university": row["Universidad"],
                "degree": row["Grado"],
                "campus": row["Campus"],
                "years": years,
                "average": average,
                "averageType": "verified" if verified_average is not None else "reference_unverified",
                "referenceAverage": reference_average,
                "yearsWithData": int(row["Anos_con_dato"] or 0),
                "status": row["Estado_revision"],
                "source": row["Fuente_nota"],
                "mapping": field,
                "fieldSalary": salary_by_field.get(field),
                "mappingStatus": mapping_by_degree.get(
                    (row["Universidad"], row["Grado"], row["Campus"]),
                    {},
                ).get("Estado_mapeo"),
                "branch": enriched.get("Rama_conocimiento"),
                "affiliationRate": number(enriched.get("tasa_afiliacion_2024")),
                "adequacyRate": number(enriched.get("tasa_adecuacion_2024")),
                "firstYearCotization": number(enriched.get("cotizacion_anio1_eur")),
            }
        )

    salary_rows = [
        {
            "level": row["nivel_desglose"],
            "field": row["campo_estudio"],
            "year": int(row["anio_observacion"]),
            "value": number(row["valor_eur_anual"]),
            "source": row["fuente_id"],
        }
        for row in salaries
    ]
    careers = {}
    for row in careers_summary:
        if not row["titulacion_eilu"]:
            continue
        careers[row["campo_uranking"]] = {
            "eiluTitle": row["titulacion_eilu"],
            "equivalence": row["tipo_equivalencia"],
            "employment": number(row["tasa_empleo"]),
            "unemployment": number(row["tasa_paro"]),
            "highSalary": number(row["pct_sueldo_neto_2000_o_mas"]),
            "universityLevel": number(row["pct_puesto_nivel_universitario"]),
            "fastFirstJob": number(row["pct_primer_empleo_antes_6_meses"]),
            "distributions": {},
        }
    for row in careers_long:
        career = careers.get(row["campo_uranking"])
        value = number(row["porcentaje"])
        if career is None or value is None or row["dimension"] == "tasas":
            continue
        career["distributions"].setdefault(row["dimension"], []).append(
            {"category": row["categoria"], "pct": value}
        )
    chosen = next(row for row in backtest if row["elegido"] == "True")

    return {
        "notes": note_rows,
        "careers": careers,
        "aiExposure": {
            "groups": [
                {
                    "group": row["grupo"],
                    "occupations": int(row["n_ocupaciones"]),
                    "mean": number(row["exposicion_media"]),
                    "min": number(row["exposicion_min"]),
                    "max": number(row["exposicion_max"]),
                    "exposedShare": number(row["pct_ocupaciones_expuestas"]),
                }
                for row in ai_groups
            ],
            "fields": {
                row["campo_uranking"]: {
                    "index": number(row["exposicion_ia"]),
                    "exposedShare": number(row["pct_empleo_en_ocupaciones_expuestas"]),
                    "rank": int(row["ranking"]),
                    "total": int(row["n_campos"]),
                }
                for row in ai_fields
            },
            "topOccupations": [
                {"name": row["ocupacion_es"], "group": row["grupo"], "score": number(row["media_exposicion"])}
                for row in ai_top
            ],
        },
        "forecast": {
            "method": chosen["metodo"],
            "sigma": number(chosen["rmse_2026"]),
            "maeLastYear": number(chosen["mae_2026"]),
            "backtest": [
                {"method": row["metodo"], "mae": number(row["mae"]), "mae2026": number(row["mae_2026"])}
                for row in backtest
            ],
            "rows": [
                {
                    "university": row["Universidad"],
                    "degree": row["Grado"],
                    "campus": row["Campus"],
                    "years": {year: number(row[year]) for year in ("2022", "2023", "2024", "2025", "2026")},
                    "prediction": number(row["prediccion_2027"]),
                    "low": number(row["intervalo80_inf"]),
                    "high": number(row["intervalo80_sup"]),
                    "field": row["Campo_U_Ranking_candidato"] or None,
                    "branch": row["Rama_conocimiento"],
                    "fieldSalary": salary_by_field.get(row["Campo_U_Ranking_candidato"]),
                }
                for row in forecast
            ],
        },
        "salaries": salary_rows,
        "coverage": [
            {
                "university": row["Universidad"],
                "campus": row["Campus"],
                "year": int(row["Anio"]),
                "expected": int(row["n_esperadas"]),
                "available": int(row["n_disponibles"]),
                "coverage": number(row["porcentaje_cobertura"]),
            }
            for row in coverage
        ],
        "correlation": [
            {
                "unit": row["escenario"],
                "observations": int(row["n_campos"]),
                "pearson": number(row["pearson_r"]),
                "spearman": number(row["spearman_rho"]),
                "warning": row["advertencia"],
            }
            for row in sensitivity
        ],
        "model": {
            "summary": [
                {
                    "code": row["modelo"],
                    "label": row["descripcion"],
                    "n": int(row["n_campos"]),
                    "r2": number(row["r2_ajuste"]),
                    "mae": number(row["mae_loo_eur"]),
                }
                for row in model_summary
            ],
            "baseBranch": model_summary[0]["rama_referencia"],
            "coefficients": [
                {
                    "model": row["modelo"],
                    "term": row["termino"],
                    "value": number(row["coeficiente"]),
                }
                for row in model_coefficients
            ],
            "fields": [
                {
                    "field": row["campo_uranking_candidato"],
                    "branch": row["rama"],
                    "note": number(row["nota_media_2024"]),
                    "degrees": row["grados"],
                    "salary": number(row["cotizacion_2024"]),
                    "prediction": number(row["prediccion_loo_m3"]),
                }
                for row in model_fields
            ],
        },
        "sources": [
            {
                "name": "Notas contrastadas",
                "detail": "UPV / UV · última adjudicación recopilada",
                "url": "https://apren.ai/selectividad-pau-3/pau-valencia-235/notas-de-corte/",
            },
            {
                "name": "Afiliación SIIU",
                "detail": "Ámbitos amplios · 2021–2024 · España",
                "url": "https://www.ciencia.gob.es/Ministerio/Estadisticas/SIIU/Afiliacion.html",
            },
            {
                "name": "OIT · IA generativa",
                "detail": "Exposición de 426 ocupaciones ISCO-08 · Working Paper 140 · 2025",
                "url": "https://webapps.ilo.org/static/english/intserv/working-papers/wp140/index.html",
            },
            {
                "name": "INE · EILU-2019",
                "detail": "Empleo, ocupación, sector y sueldo por titulación · graduados 2013-14",
                "url": "https://ine.es/jaxi/Tabla.htm?L=0&tpx=38217",
            },
            {
                "name": "U-Ranking",
                "detail": "111 campos · afiliación y adecuación · 2024 · España",
                "url": "https://www.u-ranking.es/insercion-SUE",
            },
        ],
    }


PAYLOAD = build_payload()


PAYLOAD_JSON = json.dumps(PAYLOAD, ensure_ascii=False)
# Los datos se incrustan en la página para no depender de una segunda petición
# (algunos túneles o redes móviles bloquean o alteran /api/data).
INLINE_DATA = "<script>window.__GPR_DATA__=" + PAYLOAD_JSON.replace("</", r"<\/") + ";</script>"


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/data":
            body = PAYLOAD_JSON.encode("utf-8")
            content_type = "application/json; charset=utf-8"
        else:
            relative = "index.html" if path == "/" else path.lstrip("/")
            target = (STATIC / relative).resolve()
            if STATIC not in target.parents or not target.is_file():
                self.send_error(404)
                return
            body = target.read_bytes()
            content_type = {
                ".html": "text/html; charset=utf-8",
                ".css": "text/css; charset=utf-8",
            }.get(target.suffix, "application/javascript; charset=utf-8")
            if target.suffix == ".html":
                body = body.decode("utf-8").replace("</head>", INLINE_DATA + "</head>", 1).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        if "gzip" in self.headers.get("Accept-Encoding", ""):
            body = gzip.compress(body)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    import sys

    # `python app.py --red` lo abre a la red local (p. ej. para verlo en el móvil).
    host = "0.0.0.0" if "--red" in sys.argv else "127.0.0.1"
    server = ThreadingHTTPServer((host, 8000), DashboardHandler)
    if host == "127.0.0.1":
        # También en ::1 (IPv6 local): «localhost» puede resolverse por IPv6, p. ej. al
        # reenviar el puerto desde VS Code. Sigue siendo accesible solo desde este equipo.
        import socket
        import threading

        class IPv6Server(ThreadingHTTPServer):
            address_family = socket.AF_INET6

        try:
            server6 = IPv6Server(("::1", 8000), DashboardHandler)
            threading.Thread(target=server6.serve_forever, daemon=True).start()
        except OSError:
            pass
    print("Dashboard disponible en http://127.0.0.1:8000")
    if host == "0.0.0.0":
        print("Modo red local: abre http://<IP de este ordenador>:8000 desde otro dispositivo de la misma wifi")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.server_close()
