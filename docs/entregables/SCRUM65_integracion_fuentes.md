# SCRUM-65 · Integración de fuentes laborales y de inserción

**Responsable:** José Miguel García Ríos  
**Fecha de ejecución:** 12/12/2026  
**Script reproducible:** `python scripts/scrum65_integrar_fuentes.py`

## Qué contiene el dataset

`data/processed/SCRUM65_dataset_enriquecido_grado_campus.csv` conserva una fila por universidad, grado y campus (**109 filas; 51 UPV y 58 UV**). Se han integrado columnas separadas para no confundir fuentes con cohortes o unidades distintas:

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

En el dataset principal se integran **12 filas T3**, todas con centro/campus identificado. Las **22 coincidencias nominales** tienen valores candidatos en el CSV de auditoría, pero no se incorporan al dataset principal hasta confirmar título y campus. En total hay 34 registros candidatos con valores disponibles en la auditoría. No se ha rellenado el tiempo hasta el primer empleo porque el informe T3 no aporta esa medida por titulación.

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

Hay 84 filas con un campo U-Ranking candidato y 25 sin candidato; aparecen 63 campos nacionales distintos. El mapeo conserva sus estados: 24 coincidencias literales, 47 sinónimos propuestos, 13 revisiones manuales, 21 dobles grados sin equivalente y 4 pendientes de homologación. Ningún sinónimo ni caso manual se convierte automáticamente en una equivalencia aprobada.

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
