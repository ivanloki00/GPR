# SCRUM-64 · Inserción laboral por grado en la UPV

Avance de Lianghao Zhan, 1 de diciembre de 2026.

El informe público T3 del Observatorio de Empleo de la UPV muestra la situación laboral y la relación entre el puesto y los estudios por titulación. Corresponde a egresados de 2021–2022, encuestados entre mayo y julio de 2026. La extracción contiene 35 grados del selector. En 33 hay datos en ambos gráficos, con 1.067 respuestas de situación laboral sumadas entre las titulaciones. También se han extraído seis grados por separado para Vera y Alcoy. En los seis, los recuentos por centro suman exactamente los recuentos por titulación, categoría por categoría.

## Cómo leer las cifras

- **Empleo entre respondientes (%)**. Suma de quienes eligieron «Empleado» y «Estudiando y trabajando», dividida por las respuestas válidas al gráfico de situación laboral. Las prácticas en empresa figuran en su propia categoría y quedan fuera del numerador. La cifra describe a quienes respondieron. Se incluyen los recuentos de cada categoría.
- **Relación empleo–titulación (0–10)**. Valor medio publicado en el gráfico sobre la relación del puesto con la titulación, en la sección de personas empleadas. El gráfico no muestra el número de respuestas de esta pregunta. La columna `n_respuestas_situacion` corresponde al indicador de empleo.
- **Tiempo al primer empleo (meses)**. Pendiente de una fuente reciente por titulación. Las vistas públicas T0, T1, T3 y T5 de 2026 consultadas muestran otras preguntas, como el tiempo que llevan buscando empleo quienes están desempleados. Se conserva la celda vacía.
- **Tamaño de la muestra**. Se marcan los grados con menos de cinco respuestas de situación para facilitar la revisión. Los dos títulos sin respuestas en el gráfico conservan vacíos los indicadores.

**Ejemplo comprobado en el informe.** ADE tiene 73 respuestas de situación laboral. Hay 64 personas empleadas y cinco que estudian y trabajan. Son 69 de 73 (94,52 %). El gráfico de adecuación muestra 7,1 sobre 10 tras redondear. Al filtrar el centro de Alcoy, se obtienen 16 personas ocupadas de 17 respuestas (94,12 %). El centro de Vera aporta las 56 respuestas restantes.

## Archivos y uso en SCRUM-65

- `datos/insercion_upv_t3_por_grado.csv` contiene las medidas y las URL de los gráficos. Está en UTF-8 con BOM, delimitado por punto y coma y con punto decimal.
- `datos/insercion_upv_t3_por_centro.csv` contiene 12 fichas por centro de Vera y Alcoy. Son seis titulaciones que el catálogo del equipo recoge en ambos campus. Incluye la sigla de centro de la encuesta y la fuente de la correspondencia centro–campus.
- `datos/revision_catalogo_upv.csv` recorre las 51 fichas UPV del catálogo del proyecto. Hay 22 coincidencias nominales con un único campus listado, 12 fichas con filtro de centro y campus identificado, 15 itinerarios sin equivalencia directa y dos nombres sin correspondencia nominal. Las 22 coincidencias nominales requieren revisar la equivalencia del título y el campus antes de integrar.
- `datos/resumen.json` registra los recuentos y la versión del catálogo.
- `fuentes/agregados_t3.json` conserva la salida de los gráficos por titulación usada para producir el CSV. `generar_tablas.py` regenera las tablas de forma local con Python 3 y su biblioteca estándar.

Para un análisis por grado, revisar primero el nombre de la titulación y mantener una sola fila por universidad, titulación y cohorte. Para Vera y Alcoy se puede usar el desglose de centro donde está disponible. Cada ficha debe recibir como máximo un valor por indicador y cohorte. Conservar los huecos de la UV y de los itinerarios sin equivalencia al integrar esta fuente UPV. Las variables de inserción pueden describir la cohorte encuestada. Su uso como predictores depende de la fecha desde la que el modelo pretende predecir y de si estas cifras estarían disponibles en ese momento.

## Procedencia

- [Portal de Transparencia de la UPV · Informes y encuestas](https://www.upv.es/contenidos/PORTRANSV4/info/1086402normalc.html)
- [Observatorio de Empleo de la UPV · Grado y Máster](https://www.upv.es/contenidos/sieobs/datos-hoy/)
- [Publicación de los informes de 2026](https://www.upv.es/contenidos/sieobs/2026/10/28/quieres-conocer-los-datos-de-empleabilidad-de-nuestras-titulaciones/)
- [Oferta de grados y centros de la UPV](https://www.upv.es/estudios/grado/index-es.html)
- [Catálogo de GPR, versión c3759b3](https://github.com/ivanloki00/GPR/blob/c3759b3ae184428086a5fb216f3022b68913007f/data/processed/grados_upv_uv_unificado.csv)

