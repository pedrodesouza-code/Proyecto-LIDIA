# Dashboard local unificado LIDIA + PAA

## Inicio rápido

```sh
PAA_ROOT=/ruta/al/repositorio/PAA sh scripts/run_dashboard_unificado.sh --start-postgres
```

Abrir http://127.0.0.1:8503. Las rutas de página son `/lidia` y `/paa`; LIDIA es la página inicial. El proceso permanece en la terminal y se detiene con Ctrl+C. Para otro puerto: `DASHBOARD_PORT=8504 sh scripts/run_dashboard_unificado.sh` desde la raíz del proyecto.

Entorno de referencia del dashboard: Python 3.13.16 y un entorno virtual dedicado. No modifica el entorno ni los requisitos del ETL.

Comando equivalente dentro del entorno Python 3.13 del editor (desde una terminal normal usar el script anterior):

```sh
# Desde la raíz de LIDIA.
export PAA_ROOT=/ruta/al/repositorio/PAA
"$HOME/.venvs/lidia-paa-dashboard/bin/python" -m streamlit run dashboard/main.py --server.address=127.0.0.1 --server.port=8503 --server.enableCORS=true
```

## Recrear el entorno

```sh
python3.13 -m venv "$HOME/.venvs/lidia-paa-dashboard"
"$HOME/.venvs/lidia-paa-dashboard/bin/python" -m pip install -r requirements-dashboard.lock.txt
"$HOME/.venvs/lidia-paa-dashboard/bin/python" -m pip check
```

`requirements-dashboard.txt` declara dependencias directas fijadas. El lock registra todas las versiones instaladas y comprobadas en Linux/Python 3.13. No reemplaza `requirements.txt` ni `requirements-utec.txt`. APScheduler, GeoPandas y JupyterLab no se necesitan para estas dos pantallas; el ETL mantiene su entorno propio.

## Estructura y recursos

- `dashboard/main.py`: navegación nativa con `st.Page` y `st.navigation`.
- `dashboard/pages/lidia.py`: ejecuta EC3 y limita los errores SQL a esa página.
- `dashboard/streamlit_app.py`: conserva cinco secciones, SQL, gráficas y filtros. Sólo se agregan claves persistentes, timeout de conexión de cinco segundos y sesiones SQL de lectura.
- `dashboard/pages/paa.py`: importa la interfaz PAA al abrir esa página.
- `dashboard/paa_module/`: adaptación de los módulos PAA con imports relativos y raíz explícita. Las funciones de inferencia, clasificación de errores y variables se conservan; no hay reentrenamiento ni nuevas métricas.
- `dashboard/widget_state.py`: separa estado duradero `lidia_*`/`paa_*` de claves temporales de widgets. Conserva filtros y entradas al navegar, sin mezclarlos entre proyectos.

`PAA_ROOT` apunta a la raíz del repositorio independiente, con el contrato de inferencia vigente en `src/inference.py`. Definirlo antes de iniciar el dashboard y reiniciar Streamlit si cambia la raíz o se reemplazan recursos. Si la variable falta, la ruta es inválida o faltan artefactos, la página PAA muestra un mensaje de configuración o carga. La página LIDIA conserva su propio flujo. Los archivos siguientes se leen directamente, sin copiar ni modificar:

- `artifacts/modelo_final.joblib` y `artifacts/metadata_modelo.json`.
- `data/processed/modelado/dataset_modelado_nivel_actividad_firms.parquet`.
- `data/processed/modelado/splits/{train,validation,test}_keys.parquet`.

El modelo se carga sólo al abrir PAA, y se conserva en su caché de recursos. Los ejemplos históricos se cargan en su modo y los rangos train+validation en el modo manual. No se depende de SQL/MongoDB para PAA. La clase real y la fecha nunca se envían como predictores.

La revisión mínima de PAA es `7c5ec46edb6bd184385de3d2bf0364529840a7b3` (cierre técnico de inferencia). También sirve una revisión descendiente compatible. LIDIA carga la API de inferencia directamente desde la copia indicada por `PAA_ROOT`. Verificar la paridad antes de cambiar esa revisión. Los hashes de los recursos originales se conservan en `tests/fixtures/paa_artifact_hashes.json`, con rutas relativas y sin datos de configuración privados. Los inventarios completos de la máquina quedan únicamente como evidencia local no publicada.

## Datos y bases

La configuración SQL original se conserva en `config/settings.py` y sus archivos de entorno anteriores. La aplicación no ejecuta ETL, DDL, refrescos, cargas ni cambios de MongoDB/PostgreSQL. No se restauran los nueve Parquet eliminados. La pantalla EC3 no necesita esos Parquet para consultar el DW ya cargado, pero no se puede reconstruir su ETL local desde una carpeta vacía.

Si falla PostgreSQL, se informa sin mostrar datos simulados y sigue disponible la navegación a PAA. No se incorporan automáticamente funciones de la copia Jupyter; ver `COMPARACION_JUPYTER.md`.

## Pruebas

```sh
"$HOME/.venvs/lidia-paa-dashboard/bin/python" -m pytest tests/test_unified_dashboard.py -q -ra
```

Las pruebas sin BD fuerzan fallos de conexión explícitos; nunca simulan una conexión exitosa. Las cinco pruebas de gráficas SQL reales se omiten si no responde la conexión configurada. Los resultados de la ejecución inicial se registran en `VALIDACION.md`.

## Pendientes antes de un despliegue en Jupyter

Comprobar el Python y los permisos actuales, instalar el entorno separado autorizado, disponer de los recursos PAA con `PAA_ROOT` correcto, validar lectura de vistas/tablas SQL y probar navegación/WebSocket detrás del acceso real del servidor. Los roles documentados de dashboard requieren revisar lectura de `staging.rechazos_etl`.

La configuración anterior combina `enableCORS=false` con protección XSRF activa. El comando local pasa `enableCORS=true` para evitar la advertencia; no desactiva XSRF ni modifica `.streamlit/config.toml`. No se ha configurado proxy ni acceso remoto. El script enlaza exclusivamente a localhost.

## PostgreSQL local verificado

El 21/10/2026 se inició el contenedor PostgreSQL existente y pasaron las cinco pruebas SQL antes pendientes. Ver [POSTGRES_LOCAL.md](POSTGRES_LOCAL.md) para arranque/parada sin recreación, resultados reales y limitaciones de datos/collation.

El script detecta la terminal normal del host y usa el runtime Flatpak si el intérprete del entorno no está disponible allí. Ver la corrección de arranque en `POSTGRES_LOCAL.md`.

## Recursos en otra máquina y publicación

Obtener también `kateringonzalez-glitch/Proyecto-AA` y definir `PAA_ROOT` con la raíz de esa copia. El modelo, la metadata, el dataset y las particiones están en ese repositorio; no se duplican en LIDIA.

Para un entorno sin Flatpak, crear el venv con Python 3.13, instalar `requirements-dashboard.lock.txt` y definir `DASHBOARD_PYTHON` con su intérprete. Los scripts de PostgreSQL están limitados al contenedor/volumen local existente que describen; no crean la infraestructura de otro servidor.

Las pruebas publicables usan `tests/fixtures/paa_artifact_hashes.json` y `contrato_ec3.json`. `estado_previo.json`, `ESTADO_PREVIO.md`, `integridad.json` y `postgres_verificacion.json` son registros de auditoría locales y no forman parte de la publicación. La comprobación SQL puede repetirse con `--verify-postgres` sin guardar su salida en el repositorio.

### Validación compartida y trazabilidad

El módulo PAA de LIDIA reutiliza la API de la copia indicada por `PAA_ROOT`.
La presentación traduce las clases mediante sus identificadores internos.
El fixture actual usa el SHA-256 de la metadata vigente. El anterior
(`86d8c31b9b68e962f28aefcae8871a81fb0a963b17a6f426041bad6b5ba1f1c9`)
queda registrado en el fixture de LIDIA en el commit `03b03c6`.
