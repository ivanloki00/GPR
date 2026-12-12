# SCRUM-47 · Definición de la variable objetivo

**Responsable:** José Miguel García Ríos  
**Fecha:** 12/12/2026

## Variable que queremos explicar

La variable objetivo (`y`) es la **base media anual de cotización por campo de estudio observada en 2024**, expresada en euros anuales.

- **Fuente:** SIIU / U-Ranking 2024.
- **Territorio:** España.
- **Cohorte:** titulados del curso 2019–2020.
- **Momento de observación:** aproximadamente cuatro años después de finalizar los estudios.
- **Unidad de análisis:** campo de estudio U-Ranking, no cada grado o campus por separado.

## Qué significa y qué no significa

Es un indicador medio de cotización de personas tituladas afiliadas por cuenta ajena a jornada completa, según la definición de la fuente. No es salario neto, salario de entrada, salario específico de Valencia ni el sueldo que recibirán quienes acceden a una carrera en 2024.

Cuando varios grados o campus se relacionan con el mismo campo U-Ranking, comparten el mismo indicador nacional. No deben contarse como observaciones salariales independientes.

## Variables explicativas del modelo

- `nota_media_2024`: nota de acceso 2024 utilizada en el subconjunto de análisis.
- `rama`: rama de conocimiento asignada al campo.
- La selección y codificación final de predictores se documenta también en SCRUM-48.

Las tasas de inserción laboral de UPV y los indicadores de INE EILU se mantienen como variables complementarias, no se mezclan con la cotización anual.

## Evaluación

El objetivo del modelo es estudiar una **asociación exploratoria**, no demostrar causalidad. La evaluación principal se realiza dejando fuera un campo cada vez (leave-one-out), para no medir el error sobre los mismos datos usados para ajustar cada predicción.

En los resultados de SCRUM-51 se informa para M3 (nota + rama) un R² de ajuste de 0,494 y un R² leave-one-out de 0,356. Deben distinguirse ambos valores.

## Limitaciones

1. El dato laboral es nacional y por campo, no específico de UPV/UV.
2. La cohorte laboral y el año de nota no corresponden a los mismos individuos.
3. El mapeo entre grado y campo requiere conservar su estado de validación.
4. La muestra del modelo es de 57 campos, no los 111 campos completos.
5. La relación estadística no implica que subir la nota cause un aumento de ingresos.

## Fuentes

- [SIIU · Afiliación de egresados](https://www.ciencia.gob.es/Ministerio/Estadisticas/SIIU/Afiliacion.html)
- [U-Ranking · Inserción laboral por estudios](https://www.u-ranking.es/insercion-SUE)
