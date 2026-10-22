# Comparación previa: EC3 y copia Jupyter de mayo de 2026

La base elegida es `/home/pepo/Datos completos/Proyecto-LIDIA-ec3-pedro`.
Se inspeccionó la copia `/home/pepo/Datos completos/Proyecto-LIDIA-jupyter-20260526` antes de adaptar la aplicación. No se copió ni restauró ninguna funcionalidad histórica.

## Dashboard utilizado por el runbook Jupyter: dashboard/utec_dashboard.py

| Funcionalidad histórica | EC3 actual | Decisión en esta integración |
|---|---|---|
| Filtro por fechas exactas y límites derivados del DW | Rango de años 2018–2025 | Mantener EC3 |
| Países obtenidos de la BD, opción todos | URY/ARG/BRA y modos de lectura | Mantener EC3 |
| Mapas de focos individuales, límite 250–5.000 y estilo de mapa | Celdas espaciales agregadas y departamentos reales disponibles | Mantener EC3 |
| Distribuciones de FRP y detalle tabular de puntos | FRP agregado y visualizaciones ambientales | No añadir distribuciones ni puntos históricos |
| KPI de confianza, detecciones diurnas/nocturnas y satélite/instrumento | KPI de focos, FRP, meses y cobertura PM2.5 | No restaurar KPI diferentes |
| Índice de riesgo de public.v_riesgo_historico y riesgo actual | Comparaciones descriptivas de variables observadas | No equiparar riesgo histórico con las clases FIRMS del PAA |
| Conteos de colecciones MongoDB en pantalla | MongoDB pertenece al ETL; no hay consultas desde esta pantalla | Documentar para decidir posteriormente |
| Inventario de archivos Jupyter y tamaño visible | No hay inventario de archivos en pantalla | Documentar |
| Cobertura de tablas públicas y enlaces ambientales del hecho | Cobertura PM y vistas ambientales específicas | Mantener las vistas EC3 |
| Últimas 30 ejecuciones de audit.etl_runs y gráfico por estado | Resumen CDC, rechazos y calidad ETL | Documentar diferencia, sin reemplazar EC3 |
| Cinco pestañas que ejecutan sus bloques | Cinco secciones seleccionables que limitan consultas | Mantener selector y consultas EC3 |

## Otra aplicación existente en la copia: dashboard/app.py y dashboard/db.py

La copia también contiene una interfaz anterior, diferente de la indicada por el runbook Jupyter. Sus opciones incluyen Resumen General, Focos de Calor, Índice de Riesgo, Calidad del Aire, Análisis de Riesgo, Comparativo por País, Tiempo Real y Fuentes/Datos Crudos.

Incluye fallback PostgreSQL→Parquet, auto-refresh, pronóstico a siete días, focos NRT, ranking/estacionalidad/anomalías/correlaciones del índice de riesgo y presentación de datos crudos. No existen equivalentes completos en EC3. Estos componentes no se activan ni se trasladan: requieren decidir fuentes, disponibilidad y validez metodológica por separado. En particular, no son el Random Forest ni las categorías del PAA.

## Compatibilidad histórica con Jupyter

Los logs locales de mayo registran Python 3.11.15 y respuestas HTTP de Streamlit en 8501. No demuestran que todas las consultas y gráficas se renderizaran correctamente, ni describen el servidor actual. Esta integración usa un entorno local independiente Python 3.13.16. No se modificó el servidor ni su configuración.
