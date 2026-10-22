# Proyecto LIDIA

Implementacion reproducible para analizar incendios forestales y sus
condiciones ambientales en **Uruguay, Argentina y Brasil** durante
**2018-2025**. El aporte utiliza exclusivamente las fuentes declaradas del
proyecto: **NASA FIRMS, Open-Meteo historico, CAMS/Open-Meteo Air Quality,
CHIRPS, MODIS e INUMET**.

No se versionan datasets crudos, shapefiles, parquets, claves ni contrasenas.
La dimension de calidad del aire integra CAMS/Open-Meteo Air Quality cuando
existe archivo o API validada con PM2.5/PM10; sigue siendo nullable para los
incendios sin dato ambiental cercano y no se inventan valores cuando no hay
carga real disponible. La base
PostgreSQL recomendada para una instalacion limpia es `proyecto_lidia`.
En servidores que inyectan una base compartida, `LIDIA_POSTGRES_DB` selecciona
explicitamente el Data Warehouse de este proyecto.

## Contenido Implementado

- `sql/ddl/`: esquemas `staging`, `dw`, `audit`, roles, modelo
  estrella, indices, vistas, migracion legacy segura.
- `etl/`: extractores por fuente, validacion, rechazos,
  promociones al DW y CDC mediante clave natural mas hash SHA-256.
- `nosql/`: schemas y consultas MongoDB para raw payloads, metadata, logs,
  rechazos y snapshots; PostgreSQL sigue siendo el Data Warehouse.
- `dashboard/streamlit_app.py`: dashboard conectado a vistas SQL.
- `tests/`: calidad, idempotencia y CDC con resultados numericos.
- `evidencia/`: procedimientos y resultados verificables generados en esta rama.

## Configuracion

En Jupyter/remoto se trabaja desde `/app/Proyecto-LIDIA` con `config/.env`
ya configurado por el entorno. No es obligatorio copiar `config/.env.example`
encima del archivo real.

```bash
cd /app/Proyecto-LIDIA
set -a
. config/.env
set +a
python -m pip install -r requirements-utec.txt
```

Las variables `*_FILE` apuntan a archivos locales CSV/Parquet de las fuentes
reales. `METEO` es la etiqueta tecnica interna de Open-Meteo historico e
`INUMET` se valida solo para Uruguay. En FIRMS, `brillo_termico`
representa brillo termico satelital, nunca temperatura del aire.
Para calidad del aire, `CAMS_FILE` o `AIR_QUALITY_FILE` apuntan a datos
CAMS/Open-Meteo Air Quality procesados; el ETL normaliza `pm2_5`/`pm2_5_media`
y `pm10`/`pm10_media`.

## Base De Datos

Con PostgreSQL disponible en Jupyter/remoto, cargar primero las variables del
`config/.env` ya configurado:

```bash
cd /app/Proyecto-LIDIA
set -a
. config/.env
set +a
```

Luego ejecutar los DDL en orden usando host, puerto, usuario y base definidos
en el entorno, sin depender de `DATABASE_URL`:

```bash
PGPASSWORD="$POSTGRES_PASSWORD" psql \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -f sql/ddl/00_schemas.sql
PGPASSWORD="$POSTGRES_PASSWORD" psql \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -f sql/ddl/01_roles.sql
PGPASSWORD="$POSTGRES_PASSWORD" psql \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -f sql/ddl/02_Schema.sql
PGPASSWORD="$POSTGRES_PASSWORD" psql \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -f sql/ddl/03_indices.sql
PGPASSWORD="$POSTGRES_PASSWORD" psql \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -f sql/ddl/04_vistas.sql

# Opcionales segun ambiente:
PGPASSWORD="$POSTGRES_PASSWORD" psql \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -f sql/ddl/05_migracion_Sa.sql

# Opcional si PostgreSQL tiene PostGIS y existe una capa real de departamentos:
PGPASSWORD="$POSTGRES_PASSWORD" psql \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  -f sql/ddl/06_regiones_administrativas.sql
```

`staging` conserva metadata, registros normalizados y rechazos. `dw` aplica
esquema estrella con `fact_incendio` FIRMS y dimensiones de fecha, ubicacion,
clima, precipitacion, cobertura, calidad del aire nullable y estaciones
INUMET. `audit` registra corridas y eventos CDC.

La asignacion de departamentos por coordenadas queda preparada mediante
`dw.ref_region_administrativa` y PostGIS, pero solo debe ejecutarse con una
capa cartografica real de departamentos. El proyecto no inventa regiones por
bounding boxes ni por estacion INUMET cercana.

Para cargar departamentos de Uruguay por coordenadas se requiere una capa
poligonal real (`Polygon` o `MultiPolygon`) con los 19 departamentos. La capa
local `data/reference/departamentos.geojson`, cuando existe, corresponde a
limites lineales SALB (`MultiLineString`) y se conserva como referencia, pero no
se usa para `point-in-polygon`. Una carga valida se ejecuta asi:

```bash
PYTHONPATH=. python3 scripts/cargar_regiones_administrativas.py \
  --file data/reference/uruguay_departamentos/departamentos_uruguay.geojson \
  --pais URY \
  --nivel departamento \
  --region-column NOMBRE \
  --fuente-cartografica "IDE Uruguay / Servicio Geografico Militar"
```

Si el servicio oficial IDE/ArcGIS esta disponible, el mismo script puede intentar
descargar la capa poligonal oficial antes de cargarla:

```bash
PYTHONPATH=. python3 scripts/cargar_regiones_administrativas.py \
  --download-ide-uy \
  --pais URY \
  --nivel departamento \
  --fuente-cartografica "IDE Uruguay / Servicio Geografico Militar"
```

Si PostgreSQL local se levanta con Docker, la imagen configurada es PostGIS. En
un volumen PostgreSQL ya existente puede ser necesario ejecutar manualmente
`sql/ddl/06_regiones_administrativas.sql`; no se deben borrar volumenes de datos
solo para activar esta evidencia.

Pregunta espacial defendible del EC3: **Que zonas geograficas de Uruguay
presentan mayor concentracion de focos de calor y, cuando exista una capa
administrativa valida, como se distribuyen por departamento?** Mientras no haya
poligonos administrativos, el dashboard usa `dw.v_focos_zona_espacial`, una
grilla construida desde latitud/longitud FIRMS. Esa grilla no representa
departamentos.

## ETL Y CDC

```bash
python -m etl.main --source FIRMS
python -m etl.main --source METEO
python -m etl.main --source CAMS
python -m etl.load.real_integrated
python -m etl.main --source ALL
```

Cada registro invalido se guarda como rechazo sin impedir la carga de las
filas validas. Para cada clave natural, el hash de contenido permite contar:
`alta`, `modificacion` y `sin_cambio`. Los conteos, duracion y ultima fecha
procesada quedan en `audit.etl_runs`.

## MongoDB

MongoDB complementa al DW con raw payloads por fuente, metadata de ejecucion,
logs, rechazos y snapshots FIRMS. El contrato esta en `nosql/mongo_schema.json`; no
reemplaza hechos ni dimensiones PostgreSQL.

## Estado De Datos

La carga reproducible local usa los archivos reales disponibles en
`data/processed/`. En el estado local preparado se cargan FIRMS,
METEO/Open-Meteo historico, CAMS/Open-Meteo Air Quality, CHIRPS, MODIS e
INUMET. Para INUMET, los CSV reales de temperatura y humedad se unifican en
`data/processed/inumet_procesado.parquet` mediante
`scripts/preparar_inumet_file_local.py`, dejando `INUMET_FILE` configurado en
`config/.env` local.

En evidencia previa de Jupyter/UTEC se registraron las seis fuentes del
proyecto: FIRMS, METEO/Open-Meteo historico, CAMS/Open-Meteo Air Quality,
CHIRPS, MODIS e INUMET. Los conteos verificables estan en
`evidencia/logs/metricas_carga_fuentes_final.md` y en los logs de carga local
`evidencia/logs/carga_completa_postgres_conteos.log`.

## Dashboard unificado LIDIA + PAA — inicio local

La aplicación reúne **LIDIA — Análisis ambiental** (sus cinco secciones SQL) y
**PAA — Aprendizaje automático** (predicción, ejemplos históricos y evaluación).

Con Docker activo, ejecutar desde una terminal normal:

```sh
cd '/home/pepo/Datos completos/Proyecto-LIDIA-ec3-pedro'
sh scripts/run_dashboard_unificado.sh --start-postgres
```

Abrir **http://127.0.0.1:8503**. El comando inicia únicamente el PostgreSQL
existente, conservando su volumen, y luego Streamlit. Mantener abierta esa
terminal mientras se usa la aplicación. No ejecuta ETL ni recrea bases.

El entorno aislado está en `~/.venvs/lidia-paa-dashboard`. En esta máquina,
el script utiliza el runtime Flatpak del editor cuando el intérprete Python
no está disponible directamente en el host. PAA lee sus recursos originales
desde `/home/pepo/Materias/PAA` (configurable mediante `PAA_ROOT`).

Si aparece **`Port 8503 is not available`**, puede haber una instancia activa:
abrir primero la URL anterior. Para iniciar otra en un puerto diferente:

```sh
DASHBOARD_PORT=8504 sh scripts/run_dashboard_unificado.sh --start-postgres
```

En ese caso abrir **http://127.0.0.1:8504**.

Comprobar PostgreSQL desde otra terminal en la raíz del proyecto:

```sh
sh scripts/run_dashboard_unificado.sh --postgres-status
sh scripts/run_dashboard_unificado.sh --verify-postgres
```

Para detener Streamlit, usar **Ctrl+C** en la terminal que lo inició. PostgreSQL
permanece activo; para detenerlo de forma ordenada, conservando el volumen:

```sh
sh scripts/run_dashboard_unificado.sh --postgres-stop
```

Después de reiniciar la computadora, activar Docker y repetir el comando de
inicio. No se configuró arranque automático permanente. MongoDB y el ETL no
son necesarios para estas dos pantallas; PAA también funciona sin PostgreSQL.

Ver [la guía de integración](docs/integracion_paa/README.md) y
[la operación de PostgreSQL y sus pendientes](docs/integracion_paa/POSTGRES_LOCAL.md).
La validación local de integración y filtros reales registra **17 pruebas
aprobadas**; este resultado es independiente del registro histórico de tests
EC3 mencionado más abajo.

## Tests, Dashboard Y Trazabilidad Analitica

```bash
python3 -m compileall -q .
python3 -m pytest -q tests
sh scripts/run_dashboard_unificado.sh --start-postgres
```

La evidencia vigente del repositorio registra **43 tests aprobados**. Los tests
verifican normalizacion, calidad de datos, restricciones de pais, INUMET solo
Uruguay, tratamiento de `brillo_termico`, CDC, idempotencia, asociacion
Haversine, preparacion de datasets y coherencia del dashboard.

El área LIDIA del dashboard consulta exclusivamente PostgreSQL y organiza la lectura en torno
a diez preguntas analiticas. Uruguay queda como foco principal; Argentina y
Brasil se mantienen como contexto comparativo. Las secciones consultan vistas
del esquema `dw`, incluyendo:

- `dw.mv_dashboard_focos_pais_periodo`, resumen materializado para focos por
  pais, anio y mes.
- `dw.mv_dashboard_incendios_precipitacion`, resumen materializado para
  precipitación CHIRPS y focos.
- `dw.v_incendios_clima`, para temperatura y humedad meteorologica real.
- `dw.v_incendios_cobertura`, para cobertura vegetal MODIS.
- `dw.v_calidad_aire_alta_actividad`, para PM2.5/PM10 cuando hay cobertura
  valida.
- `dw.v_focos_zona_espacial_ury`, grilla espacial FIRMS de Uruguay.
- `staging.rechazos_etl`, `audit.etl_runs` y `audit.cdc_eventos`, para calidad
  de pipeline, CDC y rechazos.

Las celdas espaciales del dashboard no representan departamentos
administrativos. El analisis departamental formal queda pendiente hasta cargar
una capa oficial `Polygon`/`MultiPolygon` valida y ejecutar la actualizacion
PostGIS documentada.

La optimizacion del dashboard se mide con:

```bash
python3 scripts/auditar_dashboard_performance.py
```

Las vistas materializadas evitan recalcular uniones sobre millones de focos en
cada interaccion. Si se recargan datos historicos, corresponde volver a ejecutar
`sql/ddl/04_vistas.sql` o refrescar/recrear dichas vistas antes de presentar
metricas finales.

## Docker Y Servidor UTEC

Para validacion local se provee `docker/docker-compose.yml`.
El servidor institucional debe usar servicios autorizados; este aporte no
asume Docker ni sharding disponibles. El procedimiento de backup/recuperacion
esta documentado en `docker/README.md`.

El sharding MongoDB incluido en `docker-compose.sharding.yml` y
`scripts/aplicar_sharding_mongo_compose.sh` es evidencia academica local para
D8. No se declara como despliegue productivo ni como componente obligatorio del
servidor UTEC/Jupyter.

## Ejecucion Local Equivalente A Jupyter

El flujo operativo local esta documentado en `docs/ejecucion_local.md`.
Comandos principales:

```bash
docker compose --env-file .env.docker.example up -d
CONFIRM_RESET=1 bash scripts/local_reset_and_load.sh
bash scripts/local_load_all.sh
bash scripts/local_validate_state.sh
bash scripts/export_state_from_jupyter.sh
CONFIRM_RESTORE=1 bash scripts/import_state_to_local.sh
```

Para MongoDB shardeado local, usar el compose complementario y validar siempre
contra el servicio `mongo` como router `mongos`, no contra los shards.

## 3.4 Procedimientos De Analisis De Datos

La integracion parte de FIRMS como hecho central y enlaza dimensiones mediante
nearest neighbor Haversine dentro del mismo pais: clima en la misma fecha y
hora disponible mas cercana, CHIRPS por anio/mes y MODIS por anio. Se aplican
umbrales documentados y el hecho queda sin enlace cuando no existe candidato
compatible. Las vistas responden preguntas de cantidad y FRP por periodo/pais,
actividad regional, relacion con temperatura/humedad, precipitacion CHIRPS y
cobertura MODIS. Las asociaciones describen co-ocurrencias observadas; no
prueban causalidad.

## 3.5 Etica, Seguridad Y Gobernanza

El aporte minimiza privilegios con roles de dashboard, ETL y administracion;
excluye secretos y datos pesados de Git; registra origen, fallos y CDC; y
delimita el alcance geografico. Las localizaciones FIRMS se usan para analisis
ambiental agregado, evitando atribuciones de causalidad o responsabilidad.

## 4.2 Implementacion

La implementacion incluye DDL ejecutable, pipeline Python modular, persistencia
documental complementaria, dashboard SQL y tests unitarios de reglas
criticas. Los focos FIRMS se trabajan con latitud y longitud.

## Pendientes Verificables

- Ejecutar DDL y ETL contra la instancia UTEC con variables locales validas.
- Registrar conteos reales de una segunda corrida y capturas del dashboard.
- Mantener actualizados los CSV locales de INUMET si se agregan nuevas
  observaciones fuera del entorno Jupyter/UTEC.
- Validar con el equipo los umbrales documentados del enlace nearest neighbor:
  100 km para Open-Meteo historico, CHIRPS, MODIS y calidad del aire, y 150 km para INUMET.
