"""Pruebas con PostgreSQL real, filtros y navegación; sin datos simulados."""
from pathlib import Path
import sys

import numpy as np
import psycopg2
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config.settings import PG_CONFIG


@pytest.fixture
def readonly_connection():
    try:
        connection = psycopg2.connect(**PG_CONFIG, connect_timeout=5)
    except psycopg2.Error:
        pytest.skip("PostgreSQL real no disponible")
    connection.set_session(readonly=True)
    yield connection
    connection.close()


@pytest.mark.parametrize('countries,period', [(['ARG'], (2019, 2021)), (['URY', 'BRA'], (2022, 2024))])
def test_real_regional_filters_and_navigation(readonly_connection, countries, period):
    ui = AppTest.from_file(str(ROOT / 'dashboard/main.py')).run(timeout=90)
    ui.radio(key='_lidia_mode').set_value('Comparativo regional')
    ui.multiselect(key='_lidia_countries').set_value(countries)
    ui.slider(key='_lidia_period').set_value(period)
    ui.radio(key='_lidia_section').set_value('B-C. Temporal y región').run(timeout=90)
    assert not ui.exception and not ui.error
    assert len(ui.get('plotly_chart')) >= 2
    displayed = ui.dataframe[0].value.set_index('pais_codigo')
    with readonly_connection.cursor() as cursor:
        cursor.execute('''SELECT pais_codigo, SUM(focos)::bigint
                          FROM dw.mv_dashboard_focos_pais_periodo
                          WHERE pais_codigo=ANY(%s) AND anio BETWEEN %s AND %s
                          GROUP BY pais_codigo''', (countries, *period))
        expected = dict(cursor.fetchall())
    assert set(displayed.index) == set(expected)
    for country, total in expected.items():
        assert int(displayed.loc[country, 'focos']) == total
    ui.switch_page('pages/paa.py').run(timeout=90)
    ui.button[0].click().run(timeout=90)
    assert not ui.exception and not ui.error
    assert any('Acierto exacto' in m.value for m in ui.markdown)
    assert len(ui.get('vega_lite_chart')) == 1
    ui.switch_page('pages/lidia.py').run(timeout=90)
    assert not ui.exception and not ui.error
    assert ui.radio(key='_lidia_mode').value == 'Comparativo regional'
    assert ui.multiselect(key='_lidia_countries').value == countries
    assert ui.slider(key='_lidia_period').value == period
    assert ui.radio(key='_lidia_section').value == 'B-C. Temporal y región'
