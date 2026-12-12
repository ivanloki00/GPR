# SCRUM-52 · Análisis de residuos y supuestos del modelo

**Fecha:** 12/12/2026  
**Responsable:** José Miguel García Ríos  
**Ejecución:** `python scripts/scrum52_residuos.py`

## Qué se ha analizado

Se ha revisado el modelo M3 de SCRUM-51/66: cotización anual 2024 por campo de estudio explicada mediante nota media de acceso 2024 y rama de conocimiento. La unidad es **un campo U-Ranking**, no cada grado/campus. La muestra contiene **57 campos**.

El script distingue dos cosas:
- **Residuos OLS dentro de la muestra:** sirven para revisar supuestos del ajuste.
- **Residuos leave-one-out (LOO):** comparan cada valor real con la predicción de un modelo que no ha utilizado ese campo. Son los más adecuados para describir el error fuera de muestra.

## Resultados principales

| Indicador | Resultado |
|---|---:|
| R² de ajuste dentro de muestra | 0.494 |
| RMSE OLS dentro de muestra | 3,024 €/año |
| MAE OLS dentro de muestra | 2,308 €/año |
| R² leave-one-out | 0.356 |
| RMSE leave-one-out | 3,413 €/año |
| MAE leave-one-out | 2,590 €/año |

El R² de ajuste (**0.494**) no debe confundirse con el R² LOO (**0.356**). El segundo es la medida de validación fuera de muestra y coincide aproximadamente con la referencia de SCRUM-51.

## Comprobación de supuestos

- **Normalidad:** Shapiro-Wilk p = 0.113. Con el umbral habitual de 0,05 no hay evidencia suficiente para rechazar normalidad, pero esto no demuestra que los residuos sean normales.
- **Varianza constante:** Breusch-Pagan p = 0.0098. El resultado sugiere posible heterocedasticidad; por tanto, la precisión de los errores estándar y las inferencias clásicas debe interpretarse con cautela.
- **Influencia:** 5 campos superan la regla orientativa Cook > 4/n. Se señalan para revisión, no se eliminan automáticamente.
- **Leverage:** 2 campos superan la regla orientativa 2p/n.
- **Independencia:** no se puede certificar solo con estos residuos. Los datos son agregados por campo y algunas variables se construyen a partir de titulaciones relacionadas; esta limitación debe mencionarse.

## Campos que conviene revisar

| Campo | Residuo estandarizado OLS | Cook | Residuo LOO |
|---|---:|---:|---:|
| Medicina | 3.64 | 0.286 | 12,369 € |
| Traducción e interpretación | -1.69 | 0.159 | -6,246 € |
| Matemáticas | 1.86 | 0.106 | 6,468 € |
| Bioquímica | -1.95 | 0.077 | -6,604 € |
| Lenguas y dialectos españoles | 1.59 | 0.074 | 5,518 € |
| Ciencias ambientales | 0.10 | 0.000 | 350 € |

Los residuos positivos indican que la cotización real es mayor que la estimada; los negativos, menor. Los campos se conservan: un residuo grande no significa automáticamente que el dato esté mal.

## Interpretación sencilla

El modelo capta parte de las diferencias entre campos, pero todavía comete errores importantes en algunos de ellos. La prueba de Breusch-Pagan aconseja no dar por cumplido el supuesto de varianza constante. No hay base para afirmar que todos los supuestos se cumplen.

## Limitaciones

1. Solo hay 57 observaciones independientes a nivel de campo.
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
