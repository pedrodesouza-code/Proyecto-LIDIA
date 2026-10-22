#!/bin/sh
set -eu
PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
DASHBOARD_PYTHON=${DASHBOARD_PYTHON:-"$HOME/.venvs/lidia-paa-dashboard/bin/python"}
export PAA_ROOT=${PAA_ROOT:-/home/pepo/Materias/PAA}
if [ ! -x "$DASHBOARD_PYTHON" ] && command -v flatpak >/dev/null 2>&1 && flatpak info com.visualstudio.code >/dev/null 2>&1; then
    # El entorno Python 3.13 pertenece al runtime del editor, no al host Python 3.10.
    exec flatpak run --command=sh --env="PAA_ROOT=$PAA_ROOT" \
        --env="DASHBOARD_PORT=${DASHBOARD_PORT:-8503}" com.visualstudio.code \
        "$PROJECT_DIR/scripts/run_dashboard_unificado.sh" "$@"
fi
if [ ! -x "$DASHBOARD_PYTHON" ]; then
    echo "No existe el entorno del dashboard: $DASHBOARD_PYTHON" >&2
    echo "Consultá docs/integracion_paa/README.md para crearlo." >&2
    exit 1
fi
cd "$PROJECT_DIR"
case "${1:-}" in
    --postgres-status) exec "$DASHBOARD_PYTHON" scripts/postgres_existente.py status ;;
    --postgres-stop) exec "$DASHBOARD_PYTHON" scripts/postgres_existente.py stop ;;
    --verify-postgres) exec "$DASHBOARD_PYTHON" scripts/verificar_postgres_dashboard.py ;;
esac
if [ "${1:-}" = "--start-postgres" ]; then
    shift
    "$DASHBOARD_PYTHON" scripts/postgres_existente.py start
fi
exec "$DASHBOARD_PYTHON" -m streamlit run dashboard/main.py \
    --server.address=127.0.0.1 --server.port="${DASHBOARD_PORT:-8503}" \
    --server.enableCORS=true "$@"
