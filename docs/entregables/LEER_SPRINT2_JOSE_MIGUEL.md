# Sprint 2 · Entregables de José Miguel

**Actualizado:** 12/12/2026  
**Responsable:** José Miguel García Ríos  
**Tareas:** SCRUM-47, SCRUM-52 y SCRUM-65.

## Resumen

- **SCRUM-47:** definición del target documentada y cerrada en Jira.
- **SCRUM-52:** análisis de residuos ejecutado sobre los 57 campos del modelo M3, con residuos OLS y leave-one-out, pruebas de normalidad/heterocedasticidad, influencia y gráficos.
- **SCRUM-65:** dataset de 109 filas universidad-grado-campus con notas, mapeo candidato, cotización U-Ranking 2024, EILU-2019 y la fuente UPV T3 de SCRUM-64. Solo se integran en la tabla principal los 12 registros UPV con centro/campus identificado. Los 22 valores con coincidencia nominal se guardan en auditoría hasta que se confirme el campus.

## SCRUM-52 · Archivos

- `scripts/scrum52_residuos.py`
- `data/processed/SCRUM52_residuos_detalle.csv`
- `data/processed/SCRUM52_resumen_diagnosticos.csv`
- `data/processed/SCRUM52_residuos_por_rama.csv`
- `data/processed/SCRUM52_campos_influyentes.csv`
- `docs/entregables/SCRUM52_analisis_residuos.md`
- `docs/figuras/SCRUM52_*.png`

Resultados reproducidos:
- 57 campos.
- R² de ajuste: 0,494.
- R² leave-one-out: 0,356.
- RMSE leave-one-out: 3.413 €/año.
- MAE leave-one-out: 2.590 €/año.
- Shapiro-Wilk p = 0,113: no se rechaza normalidad al 5%, pero no se demuestra.
- Breusch-Pagan p = 0,0098: indicio de heterocedasticidad.
- Cinco campos superan el umbral orientativo Cook > 4/n; se señalan, no se eliminan.

## SCRUM-65 · Archivos

- `scripts/scrum65_integrar_fuentes.py`
- `data/processed/SCRUM65_dataset_enriquecido_grado_campus.csv`
- `data/processed/SCRUM65_resumen_integracion.csv`
- `data/processed/SCRUM65_upv_t3_control_coincidencias.csv`
- `data/processed/SCRUM65_upv_t3_titulos_fuera_catalogo.csv`
- `data/processed/SCRUM65_eilu2019_campos.csv`
- `data/processed/SCRUM65_portales_empleo_contexto.csv`
- `data/processed/SCRUM65_informes_profesionales_decision.csv`
- `data/processed/SCRUM65_mapeos_para_revision.csv`
- `docs/entregables/SCRUM65_integracion_fuentes.md`
- `data/raw/upv_empleo_t3_2026/` conserva el informe y los CSV originales del adjunto SCRUM-64.

### Cómo se ha tratado la fuente UPV T3

- 12 fichas tienen centro y campus identificados: se integran en el dataset principal.
- 22 fichas tienen coincidencia nominal: los valores candidatos se conservan solo en el CSV de auditoría, pendientes de confirmar título/campus.
- 15 dobles grados/itinerarios no tienen equivalencia directa.
- 2 títulos no tienen coincidencia nominal.
- El informe T3 es de egresados 2021–2022 encuestados en 2026. Aporta empleo entre respondientes y adecuación 0–10, no salarios.
- El tiempo hasta el primer empleo queda vacío porque el informe no lo ofrece por titulación.
- Un registro candidato tiene menos de cinco respuestas; está marcado para cautela.

Los valores nacionales U-Ranking/EILU y los indicadores de inserción UPV no son medidas equivalentes y no se mezclan en una única variable.

## Cómo reproducirlo

Instalar dependencias (si aún no están instaladas):

```bash
python -m pip install -r requirements.txt
```

Desde la raíz del repositorio:

```bash
python scripts/validar_sprint2_josemiguel.py
```

Este comando ejecuta los dos scripts y comprueba que:
- SCRUM-52 conserva los 57 campos y las métricas LOO esperadas.
- SCRUM-65 conserva 109 claves únicas, 12 registros T3 integrados y 22 candidatos en auditoría.

## Pendientes de revisión del equipo

1. Confirmar las 22 coincidencias nominales UPV de T3 antes de integrarlas en el dataset principal.
2. Revisar los estados del mapeo grado–campo U-Ranking; los sinónimos y casos manuales siguen siendo candidatos.
3. Revisar la PR antes de fusionar a `main`.

No se han modificado los CSV originales ni se han imputado datos ausentes.
