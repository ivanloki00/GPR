# GPR — Notas de corte y salarios en Valencia

## Objetivo

Estudiar la posible asociación entre las notas de corte de grados de la UPV y la UV y los indicadores salariales vinculados a sus titulaciones o ámbitos profesionales. La correlación no implica causalidad.

## Estructura

- `data/raw/`: datos de entrada originales (`.csv` y `.txt`); no modificar sus valores.
- `data/processed/`: resultados de limpieza y unificación.
- `notebooks/`: notebooks de Python para preparar y analizar los datos.
- `scripts/`: scripts reutilizables, cuando se incorporen.
- `docs/fuentes/`: fichas de fuentes, cobertura y limitaciones.
- `docs/figuras/`: gráficos exportados.
- `docs/entregables/`: documentación y presentaciones finales.

## Reproducir el archivo de notas unificado

1. Preparar Python e instalar dependencias: `python -m pip install -r requirements.txt`.
2. Arrancar Jupyter desde la raíz: `jupyter lab`.
3. Abrir `notebooks/analisis_unificacion_upv_uv.ipynb` y ejecutar todas sus celdas.
4. Comprobar el resultado en `data/processed/grados_upv_uv_unificado.csv`.

El notebook también genera:

- `data/processed/resumen_notas_grado_anio.csv`: número de notas disponibles, media,
  mediana, desviación estándar muestral e intervalo intercuartílico por universidad,
  campus, grado y año.
- `data/processed/cobertura_notas_anio.csv`: observaciones esperadas, disponibles,
  ausentes y con valor cero, además del porcentaje de cobertura por universidad,
  campus y año.

La unidad de observación del resumen es una nota de corte de un grado en un campus,
universidad y año. Los valores ausentes se mantienen como ausentes y no se
recodifican como cero.

## Datos y procedencia

- Notas de corte UPV y UV de 2022 a 2026: CSV en `data/raw/`.
- Los TXT de origen se conservan en `data/raw/`.
- Las fuentes salariales se investigan y documentan en `docs/fuentes/`.
- **Pendiente:** registrar las URL oficiales exactas y fechas de extracción originales de los CSV de notas; el ZIP inicial no las proporciona.

## Limitaciones

Los salarios y las notas de corte pueden pertenecer a cohortes y periodos distintos. Debe documentarse la correspondencia entre titulaciones, instituciones, años, unidades y medidas salariales antes de realizar comparaciones.

## Gestión del proyecto

Tareas y planificación en Jira. Primer MVP: **10 de noviembre de 2026**.

## Demo local

La demo visual se puede arrancar sin instalar dependencias adicionales:

```powershell
python app.py
```

Después abre `http://127.0.0.1:8000`. La interfaz lee los CSV revisados de
`data/processed/` en cada arranque y muestra las notas contrastadas, la serie
2021–2024 de ámbitos amplios, una comparación exploratoria de campos 2024,
la cobertura por campus/año, el mapeo de grados y las correlaciones descriptivas.
La organización de las capas y sus precauciones está documentada en
[`docs/demo_dashboard.md`](docs/demo_dashboard.md).
El enriquecimiento de ramas y la lista de fuentes pendientes está documentado en
[`docs/enriquecimiento_ramas_insercion_2024.md`](docs/enriquecimiento_ramas_insercion_2024.md).
Para detenerla, pulsa `Ctrl+C`.

## Modelo predictivo simple (entrega final)

`python scripts/modelo_cotizacion.py` ajusta regresiones lineales con **un punto por
campo U-Ranking** (57 campos del subconjunto SCRUM-45) y las valida con *leave-one-out*:

| Modelo | R² | Error medio LOO |
|---|---:|---:|
| M0 · media | 0,00 | 3.720 € |
| M1 · nota | 0,13 | 3.594 € |
| M2 · rama | 0,39 | 2.881 € |
| M3 · nota + rama | 0,49 | 2.590 € |

Lectura: la nota de corte tiene una asociación positiva pero débil con la base de
cotización (≈ +650 €/punto, controlando la rama). La rama de conocimiento explica más
diferencias. La app muestra la dispersión, la comparación y un simulador del modelo M3.
Es un modelo exploratorio, no causal, y no predice el salario de una persona.

Las ramas se corrigieron en dic. 2026 (`BRANCH_OVERRIDES` en
`generar_enriquecimiento_ramas_insercion_2024.py`): Física y Matemáticas figuraban como
Ingeniería, y Magisterio, Pedagogía o Periodismo como Artes y Humanidades.

## Predicción de notas de corte 2027

`python scripts/prediccion_notas_2027.py` usa solo las 40 series **contrastadas**. Las series
originales no se usan porque presentan pasos idénticos entre años (−0,05 en 75 de 109 filas de
2024 a 2025; +0,15 en 50 de 2025 a 2026), un patrón que no es propio de datos reales.

El *backtest* (predecir 2025 y 2026 con los años anteriores) compara último valor, media de 3 años,
tendencia lineal y tendencia amortiguada. Gana **el último valor** (MAE 2026 = 0,47 puntos): ninguna
tendencia lo mejora. La app calcula P(entrar) con un error normal de σ = RMSE de 2026 (0,87).

## Salidas profesionales (INE EILU-2019)

`python scripts/preparar_salidas_profesionales.py` procesa seis tablas por titulación de la
[Encuesta de Inserción Laboral de Titulados Universitarios 2019](https://ine.es/jaxi/Tabla.htm?L=0&tpx=38217),
guardadas en `data/raw/ine_eilu_2019/` (IDs 38191, 38217, 38224, 38231, 38245, 38268): empleo y paro,
ocupación, sector, nivel de formación requerido, sueldo neto y tiempo hasta el primer empleo.
Se enlazan con 105 de los 111 campos U-Ranking (86 por nombre exacto, 19 agrupados por el INE).
Cohorte 2013-14 y ámbito España: es contexto, no la misma población que U-Ranking.

Orden de regeneración:
`generar_enriquecimiento_ramas_insercion_2024.py` → `scrum45_atipicos.py` → `modelo_cotizacion.py`
→ `prediccion_notas_2027.py` → `preparar_salidas_profesionales.py` → `python app.py`.

> **Obsoleto:** `cruce_notas_salarios.py`, `analizar_correlacion_notas_salarios.py` y sus
> salidas (`cruce_notas_*`, `correlaciones_notas_salarios_2024.csv`) usan
> `mapeo_carreras_cno11_final.csv`, que asigna 31 grados al campo «Derecho». Esos
> resultados no se usan. Se conservan por trazabilidad.

## Exposición a la IA generativa (OIT 2025)

`python scripts/preparar_exposicion_ia.py` usa la Tabla A1 del
[OIT Working Paper 140](https://webapps.ilo.org/static/english/intserv/working-papers/wp140/index.html)
(426 ocupaciones ISCO-08 con su puntuación media de automatización de tareas), extraída a
`data/raw/oit_ia/`. Se agrega por gran grupo de ocupación (ISCO-08 a 1 dígito, equivalente a CNO-11)
y se pondera con el reparto de ocupaciones de cada campo en la EILU-2019. Rango: 0,33 (Ciencias del mar)
a 0,45 (Finanzas y contabilidad). La agregación por gran grupo oculta la variación interna (entre los
profesionales va de 0,1 a 0,6). Es exposición potencial, no destrucción de empleo.
Se ejecuta después de `preparar_salidas_profesionales.py`.


## Sprint 2 · Diagnóstico e integración de inserción laboral (12/12/2026)

Para reproducir las tareas SCRUM-52 y SCRUM-65 de José Miguel, ejecutar desde la raíz:

```bash
python scripts/validar_sprint2_josemiguel.py
```

El validador ejecuta:
- `scripts/scrum52_residuos.py`: diagnósticos de residuos OLS y leave-one-out del modelo M3, usando los 57 campos ya preparados en `modelo_cotizacion_2024_campos.csv`.
- `scripts/scrum65_integrar_fuentes.py`: dataset de 109 filas universidad-grado-campus con U-Ranking 2024, INE EILU-2019 y la fuente UPV T3 adjunta a SCRUM-64.

La fuente T3 original se conserva en `data/raw/upv_empleo_t3_2026/`. Corresponde a egresados UPV 2021–2022 encuestados en 2026:
- 12 fichas con centro/campus identificado se integran en el dataset principal.
- 22 coincidencias nominales se conservan solo en `SCRUM65_upv_t3_control_coincidencias.csv` hasta confirmar título y campus.
- 15 dobles grados/itinerarios y 2 títulos sin coincidencia nominal permanecen sin indicador.

Los indicadores T3 son tasas entre respondientes y adecuación 0–10; no son salarios. El tiempo al primer empleo no está disponible por titulación y se mantiene vacío. Los estados de equivalencia U-Ranking siguen visibles; los candidatos no se consideran aprobados automáticamente.

Informe detallado: `docs/entregables/SCRUM65_integracion_fuentes.md`. Guía del responsable: `docs/entregables/LEER_SPRINT2_JOSE_MIGUEL.md`.
