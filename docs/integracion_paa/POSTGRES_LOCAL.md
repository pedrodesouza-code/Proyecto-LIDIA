# PostgreSQL y dashboard unificado — verificación real del 21/10/2026

## Diagnóstico y acción realizada

El contenedor `proyecto-lidia-ec3-pedro-postgres-1` estaba detenido, con salida 0 y apagado limpio el 26/06/2026. No había servicio escuchando en 15432. Docker se encuentra en el host; desde la terminal Flatpak del editor se accede con `flatpak-spawn --host docker`.

Se inspeccionaron los Compose, el contenedor, los montajes, el volumen y el archivo PG_VERSION antes de iniciar. El contenedor conserva PostgreSQL/PostGIS 16, volumen nombrado `proyecto-lidia-ec3-pedro_lidia_postgres_data`, y enlace del puerto 15432 del host al 5432 interno. El clúster existente tiene PG_VERSION=16.

Se ejecutó exclusivamente `docker start proyecto-lidia-ec3-pedro-postgres-1` mediante el acceso al host. No se ejecutó compose up/down, recreación, restauración, initdb, migración ni ETL. El log confirmó `Skipping initialization` y `ready to accept connections`. Estado final: healthy.

La política de reinicio continúa siendo `no`: no se configuró arranque automático permanente. El contenedor conserva los montajes y configuración originales, incluidas sus rutas de scripts init de la ubicación anterior. No se modificaron para este arranque de un clúster ya inicializado.

## Uso después de reiniciar la computadora

Iniciar Docker por el mecanismo habitual del equipo si no está activo. Luego, desde una terminal normal:

```sh
cd '/home/pepo/Datos completos/Proyecto-LIDIA-ec3-pedro'
sh scripts/run_dashboard_unificado.sh --start-postgres
```

El comando verifica e inicia sólo el contenedor existente y luego abre el proceso Streamlit en esa terminal. Abrir http://127.0.0.1:8503. No iniciar otra instancia si el dashboard ya está activo.

Desde otra terminal en la misma carpeta se puede comprobar estado y lectura:

```sh
sh scripts/run_dashboard_unificado.sh --postgres-status
sh scripts/run_dashboard_unificado.sh --verify-postgres
```

El helper exige el contenedor, volumen, puerto y PG_VERSION verificados. Si no existen o no coinciden, termina sin crear ni recrear recursos. La verificación SQL utiliza las credenciales existentes sin mostrarlas y mantiene una transacción de sólo lectura.

## Detener sin perder datos

Detener Streamlit con Ctrl+C en su terminal. Si también se quiere detener PostgreSQL:

```sh
sh scripts/run_dashboard_unificado.sh --postgres-stop
```

El helper usa `docker stop --time 60` sobre el contenedor existente; el volumen se conserva. No usar eliminación de volúmenes ni reconstrucción de bases como procedimiento de arranque.

Sólo PostgreSQL y el proceso Streamlit del entorno aislado necesitan funcionar para las dos páginas actuales. MongoDB pertenece al ETL, pero ninguna de estas dos pantallas lo consulta directamente. MongoDB, ETL y el Streamlit Docker anterior permanecieron detenidos: no son necesarios para esta validación. PAA puede usarse aun con PostgreSQL apagado.

## Verificación de datos y permisos

Conexión efectiva: PostgreSQL 16.4, base `proyecto_lidia`, puerto local 15432, usuario `lidia`. Todas las consultas de inspección se ejecutaron con `transaction_read_only=on`; las consultas del dashboard también mantienen sesiones de lectura.

Esquemas presentes: public, dw, staging y audit.

Se verificaron existencia y SELECT efectivo de los 12 objetos referidos por el dashboard: `dw.fact_incendio`, `dw.dim_fecha`, `dw.dim_ubicacion`, `dw.dim_calidad_aire`, `dw.mv_dashboard_focos_pais_periodo`, `dw.mv_dashboard_incendios_precipitacion`, `dw.v_calidad_aire_alta_actividad`, `dw.v_focos_zona_espacial_ury`, `dw.v_incendios_clima`, `dw.v_incendios_cobertura`, `dw.v_resumen_calidad_pipeline` y `staging.rechazos_etl`.

| Objeto | Filas exactas |
|---|---:|
| dw.fact_incendio | 2.871.496 |
| dw.dim_fecha | 2.922 |
| dw.dim_ubicacion | 2.870.255 |
| dw.dim_calidad_aire | 22.912 |
| Cada vista materializada del dashboard | 288 |
| staging.rechazos_etl | 2 |

Fechas disponibles: 01/01/2018–31/12/2025. Totales por país en la vista histórica: ARG 510.120; BRA 2.352.850; URY 8.526. El resultado se puede reproducir con `scripts/verificar_postgres_dashboard.py`; la copia `postgres_verificacion.json` se conserva sólo localmente.

## Pruebas aprobadas

- `tests/test_unified_dashboard.py`: **15 aprobadas**, sin omisiones. Incluye las cinco pruebas SQL reales que antes estaban pendientes, independencia de PAA ante fallo SQL, 1.189 predicciones/etiquetas, probabilidades y tipos de error, carga diferida y conservación de estado.
- `tests/test_dashboard_live_filters.py`: **2 aprobadas**, con PostgreSQL real. Filtros ARG/2019–2021 y URY+BRA/2022–2024: los totales presentados coinciden exactamente con SELECT directo. También se prueba navegar a PAA, predecir y volver conservando esos filtros.
- Las cinco secciones se ejecutaron con datos reales en AppTest: Resumen muestra KPI; Temporal/región genera 3 gráficos y una tabla; Ambiente 4 gráficos; Zonas 2 gráficos y una tabla; Calidad/ETL 2 gráficos y una tabla. Las consultas sin cobertura informan explícitamente su ausencia.
- `pip check`: sin conflictos de dependencias.
- Comprobación de integridad del PAA original incluida en las pruebas; no se cambió modelo, dataset, notebooks ni particiones. No se restauraron los nueve Parquet eliminados.

## Limitaciones y pendientes

- No hubo pruebas fallidas en los dos archivos anteriores. No se ejecutaron reparaciones de collation, cambios de permisos, ETL ni pruebas en el servidor Jupyter.
- No se realizó inspección visual en navegador real. AppTest verifica la ejecución y los datos enviados a la interfaz; la revisión final de aspecto y carga de teselas externas del mapa queda para el usuario.
- La sección Zonas informa que no hay focos asociados a departamentos válidos para mostrar ese agregado. Existen siete ubicaciones URY con región, pero eso no garantiza asociaciones a hechos. No se asignaron departamentos artificialmente.
- La vista de calidad del aire contiene 5.912 filas, todas sin valores PM2.5/PM10 válidos. Las dimensiones tienen registros, pero la cobertura de la vista sigue siendo cero. No se imputaron ni enlazaron datos para ocultarlo.
- Collation almacenada 2.41 frente a runtime 2.31: advertencia previa que exige una revisión independiente de compatibilidad e índices. Las pruebas de lectura pasan, pero no certifican que todos los órdenes/índices de texto sean correctos bajo esa diferencia. No se ejecutó REINDEX ni ALTER DATABASE.
- El usuario de Streamlit actual es superusuario. Tiene permisos efectivos para todas las vistas y rechazos, pero antes de desplegar conviene usar un usuario de lectura con permisos explícitos. No se cambió el usuario ni su contraseña.
- Plotly avisa de scatter_mapbox obsoleto y Streamlit de use_container_width. Funcionan en las versiones fijadas; no se reescribieron visualizaciones por estas advertencias.
- El puerto Docker conserva su publicación original en interfaces del host. El Streamlit local sólo escucha en 127.0.0.1. No se cambió exposición de red ni configuración del servidor.

La validación histórica anterior en `VALIDACION.md` documenta el estado antes de iniciar PostgreSQL; este informe la complementa y resuelve sus cinco pruebas pendientes.

## Corrección del arranque desde terminal normal

El host tiene Python 3.10 y el entorno aislado usa Python 3.13 del runtime Flatpak de VS Code. La ruta del intérprete no era ejecutable directamente en el host. El script ahora detecta esa situación y se ejecuta en el runtime correcto, conservando el mismo entorno y los recursos originales. No instala otro Python ni modifica el sistema.

El comando único recomendado es `sh scripts/run_dashboard_unificado.sh --start-postgres`: inicia sólo PostgreSQL existente y luego Streamlit. Permanece activo mientras esa terminal siga abierta; Ctrl+C detiene Streamlit. No ejecutar una segunda instancia si 8503 ya está ocupado. Los comandos de estado, verificación y parada anteriores también atraviesan el mismo wrapper y funcionan desde la terminal normal.

Se comprobó HTTP 200 en el healthcheck desde el host, no sólo desde el entorno del editor. Para esta revisión se dejó además un proceso desacoplado iniciado desde el host; su log se agrega a `~/.cache/lidia-paa/dashboard.log`. No se creó servicio permanente ni arranque automático.
