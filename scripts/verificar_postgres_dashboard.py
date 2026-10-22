"""Inspección SQL de sólo lectura de la configuración que usa Streamlit."""
from pathlib import Path
import json
import re
import sys

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config.settings import PG_CONFIG


def verify():
    report = {}
    connection = psycopg2.connect(**PG_CONFIG, connect_timeout=5)
    connection.set_session(readonly=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout='60000ms'")
            cursor.execute('SELECT current_database(),current_user,current_setting(\'transaction_read_only\'),version()')
            report['connection'] = dict(zip(['database', 'user', 'read_only', 'server_version'], cursor.fetchone()))
            cursor.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name IN ('public','dw','staging','audit') ORDER BY 1")
            report['schemas'] = [row[0] for row in cursor.fetchall()]
            cursor.execute('SELECT rolsuper FROM pg_roles WHERE rolname=current_user')
            report['user_is_superuser'] = cursor.fetchone()[0]
            objects = sorted(set(re.findall(r'\b(?:dw|staging)\.[a-zA-Z_0-9]+', (ROOT / 'dashboard/streamlit_app.py').read_text())))
            report['objects'] = {}
            for obj in objects:
                cursor.execute("SELECT to_regclass(%s),has_table_privilege(current_user,to_regclass(%s),'SELECT')", (obj, obj))
                name, privilege = cursor.fetchone()
                report['objects'][obj] = {'exists': name is not None, 'select': privilege}
            report['counts'] = {}
            for obj in ['dw.fact_incendio', 'dw.dim_fecha', 'dw.dim_ubicacion', 'dw.dim_calidad_aire', 'dw.mv_dashboard_focos_pais_periodo', 'dw.mv_dashboard_incendios_precipitacion', 'staging.rechazos_etl']:
                cursor.execute('SELECT count(*) FROM ' + obj)
                report['counts'][obj] = cursor.fetchone()[0]
            cursor.execute('SELECT min(fecha),max(fecha) FROM dw.dim_fecha')
            report['date_bounds'] = [str(v) for v in cursor.fetchone()]
            cursor.execute('SELECT pais_codigo,min(anio),max(anio),sum(focos)::bigint FROM dw.mv_dashboard_focos_pais_periodo GROUP BY pais_codigo ORDER BY pais_codigo')
            report['countries'] = [dict(zip(['country', 'first_year', 'last_year', 'detections'], row)) for row in cursor.fetchall()]
            cursor.execute("SELECT count(*) FROM dw.dim_ubicacion WHERE pais_codigo='URY' AND region IS NOT NULL AND trim(region)<>''")
            report['uruguay_locations_with_region'] = cursor.fetchone()[0]
            cursor.execute('SELECT count(*),count(pm25),count(pm10) FROM dw.v_calidad_aire_alta_actividad')
            report['air_coverage'] = dict(zip(['rows', 'non_null_pm25', 'non_null_pm10'], cursor.fetchone()))
            cursor.execute('SELECT datcollversion,pg_database_collation_actual_version(oid) FROM pg_database WHERE datname=current_database()')
            report['collation'] = dict(zip(['stored', 'runtime'], cursor.fetchone()))
    finally:
        connection.rollback()
        connection.close()
    return report


if __name__ == '__main__':
    try:
        print(json.dumps(verify(), ensure_ascii=False, indent=2))
    except psycopg2.Error as exc:
        raise SystemExit(f'No se pudo completar la verificación SQL: {type(exc).__name__}, SQLSTATE={exc.pgcode}. No se muestran credenciales.') from None
