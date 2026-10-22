# Validación local de integración — 21/10/2026

Entorno aislado: `/home/pepo/.venvs/lidia-paa-dashboard`, Python 3.13.16. La instalación no utiliza system-site-packages. Versiones completas en `requirements-dashboard.lock.txt`.

## Resultado

`python -m pytest tests/test_unified_dashboard.py -q -ra`: **10 aprobadas, 5 omitidas**.

Aprobado:

- Contrato AST del dashboard EC3: permanece íntegro al excluir exclusivamente las adiciones de estado, timeout y sesión SQL de lectura. Incluye consultas, parámetros, cinco secciones y código de gráficos.
- Navegación real mediante `st.Page`/`st.navigation` en `AppTest`.
- Conservación de modo, países, período y sección LIDIA al visitar PAA y volver.
- Conservación de modo manual, departamento, mes y temperatura PAA al visitar LIDIA y volver.
- Carga diferida: abrir LIDIA no carga el modelo; abrir PAA sí.
- Cada una de las cinco secciones maneja un fallo SQL deliberado de prueba sin impedir navegar a PAA. No se simula una conexión exitosa.
- Las 1.189 clases predichas son idénticas a las de los módulos independientes PAA. Las probabilidades coinciden con tolerancia absoluta 1e-15 debido al orden de sumas en paralelo; con ambas instancias en un hilo son idénticas bit a bit. Ese ajuste ocurre sólo en memoria durante la prueba y no modifica el artefacto.
- Las 1.189 etiquetas, claves y variables recuperadas coinciden exactamente con el módulo independiente.
- Casos reales de acierto exacto, falso positivo, falso negativo, subestimación y sobreestimación visibles en la interfaz.
- Probabilidades en un gráfico con la paleta original de cuatro clases.
- Modo manual sin evaluación de acierto al carecer de etiqueta real.
- `pip check`: sin dependencias rotas.
- Arranque local en `127.0.0.1:8503`: health check y rutas `/lidia` y `/paa` responden HTTP 200. Estos HTTP 200 comprueban servicio/rutas; no sustituyen las pruebas funcionales de `AppTest` ni acreditan disponibilidad SQL.

## Pendiente por falta de PostgreSQL

La conexión PostgreSQL configurada no estuvo disponible. Se omiten las cinco pruebas de datos/gráficas reales, una por sección:

1. A. Resumen.
2. B-C. Temporal y región.
3. D-H. Ambiente.
4. I. Zonas Uruguay.
5. F-J. Calidad y ETL.

No se verificaron vistas existentes, resultados SQL reales, permisos efectivos ni tiempos de consultas. No se arrancó PostgreSQL, no se restauraron datasets y no se alteraron bases para completar estas pruebas.

No se verificó visualmente en navegador real: la revisión visual final queda para el usuario. La interfaz se ejecutó y comprobó mediante `AppTest`.

## Integridad

`estado_previo.json` registra los estados Git y hashes de los archivos preexistentes antes de implementar. La comparación posterior está en `integridad.json`:

- Proyecto PAA original: ningún archivo preexistente cambió ni desapareció.
- LIDIA: sólo `dashboard/streamlit_app.py` cambió entre los archivos preexistentes. Todas las demás modificaciones de esta tarea son archivos nuevos.
- Modelo, metadata, datasets, particiones, notebooks, configuraciones y archivos con cambios anteriores conservan sus hashes.
- Los nueve Parquet que ya estaban eliminados continúan eliminados.
- No se ejecutó commit, push, pull, fetch, staging, restauración, DDL, DML, ETL ni comandos de despliegue.

El control general `git diff --check` señala espacios finales en dos logs modificados antes de esta tarea. Se conservaron intactos. El control del archivo de código modificado y el de los archivos nuevos de la integración pasa.

## Diferencias históricas y riesgos pendientes

Ver `COMPARACION_JUPYTER.md`: ninguna función histórica se restauró automáticamente.

Antes de desplegar se necesita validar el entorno actual de Jupyter, el acceso al proceso Streamlit y sus WebSockets, la raíz de recursos PAA, la memoria disponible, las consultas reales y el permiso de lectura de `staging.rechazos_etl`. La adaptación PAA es una instantánea de código con recursos originales compartidos: cambios futuros requieren revisión y nuevas pruebas. No se hizo ningún cambio de servidor.

## Preparación de publicación — 22/10/2026

Este documento conserva el registro inicial del 21/10. La corrección documental posterior del notebook PAA actualiza interpretaciones desde las tablas existentes, sin modificar los recursos del modelo. Por ello, las pruebas de integridad publicables fijan únicamente los hashes de los artefactos/datos/particiones originales en `tests/fixtures/paa_artifact_hashes.json`; no los hashes de todo el código ni archivos privados de la máquina.

Los registros `estado_previo.json` e `integridad.json` citados arriba se conservaron localmente y se excluyeron de GitHub. La suite funciona sin esos registros. La verificación real de PostgreSQL posterior está documentada en `POSTGRES_LOCAL.md`.

Para la publicación del 22/10 se repitieron las 15 pruebas de integración y las 2 de filtros SQL reales: 17 aprobadas, sin omisiones ni fallos. Se conservaron las advertencias de obsolescencia de Plotly. La auditoría de los archivos seleccionados no detectó credenciales ni tokens; los registros privados y las eliminaciones previas quedaron fuera.
