"""Integración local: preservación EC3, recursos PAA e independencia de SQL."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import types

import numpy as np
import psycopg2
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dashboard.paa_module import inference, historical_evaluation as history
from dashboard.paa_module.paths import PAA_ROOT

SECTIONS = ["A. Resumen", "B-C. Temporal y región", "D-H. Ambiente", "I. Zonas Uruguay", "F-J. Calidad y ETL"]


class IntegrationOnly(ast.NodeTransformer):
    def visit_ImportFrom(self, node):
        return None if node.module == "dashboard.widget_state" else node

    def visit_Expr(self, node):
        if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == "set_session":
            return None
        return self.generic_visit(node)

    def visit_Call(self, node):
        self.generic_visit(node)
        node.keywords = [k for k in node.keywords if not (
            k.arg is None and isinstance(k.value, ast.Call) and isinstance(k.value.func, ast.Name)
            and k.value.func.id == "persistent_widget")]
        if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "psycopg2" and node.func.attr == "connect":
            node.keywords = [k for k in node.keywords if k.arg != "connect_timeout"]
        return node


def test_ec3_analytical_code_is_unchanged():
    tree = IntegrationOnly().visit(ast.parse((ROOT / "dashboard/streamlit_app.py").read_text()))
    digest = hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()
    assert digest == json.loads((ROOT / "docs/integracion_paa/contrato_ec3.json").read_text())["ast_sha256"]


def test_original_paa_artifacts_are_unchanged():
    # Sólo recursos inmutables: no publicar inventarios privados de la máquina
    # ni congelar textos/código que pueden recibir correcciones aprobadas.
    baseline = json.loads((ROOT / "tests/fixtures/paa_artifact_hashes.json").read_text())
    for name, expected in baseline.items():
        assert hashlib.sha256((PAA_ROOT / name).read_bytes()).hexdigest() == expected, name


def original_modules():
    # Namespace independiente; no instala ni sustituye el paquete genérico src.
    package = "_paa_independent_for_test"
    module = types.ModuleType(package)
    module.__path__ = [str(PAA_ROOT / "src")]
    sys.modules[package] = module
    result = {}
    for name in ("visual_style", "inference", "historical_evaluation"):
        source = (PAA_ROOT / "src" / f"{name}.py").read_text().replace("from src.visual_style", f"from {package}.visual_style")
        mod = types.ModuleType(f"{package}.{name}")
        mod.__file__ = str(PAA_ROOT / "src" / f"{name}.py")
        sys.modules[mod.__name__] = mod
        exec(compile(source, mod.__file__, "exec"), mod.__dict__)
        result[name] = mod
    return result


@pytest.fixture(scope="module")
def model_data():
    metadata = inference.load_metadata()
    model = inference.load_model()
    examples = history.load_test_examples(metadata["variables"])
    return metadata, model, examples


def test_original_and_integrated_inference_match(model_data):
    metadata, model, examples = model_data
    original = original_modules()
    original_model = original["inference"].load_model()
    x = examples[metadata["variables"]]
    np.testing.assert_array_equal(inference.predict(x, model, metadata), original["inference"].predict(x, original_model, metadata))
    np.testing.assert_allclose(inference.predict_proba(x, model, metadata), original["inference"].predict_proba(x, original_model, metadata), rtol=0, atol=1e-15)
    # Diagnóstico determinista, sólo sobre instancias de prueba en memoria.
    model.set_params(model__n_jobs=1)
    original_model.set_params(model__n_jobs=1)
    np.testing.assert_array_equal(inference.predict_proba(x, model, metadata), original["inference"].predict_proba(x, original_model, metadata))
    model.set_params(model__n_jobs=-1)
    import pandas as pd
    pd.testing.assert_frame_equal(examples, original["historical_evaluation"].load_test_examples(metadata["variables"]))
    assert len(examples) == 1189
    assert history.TARGET not in x


@pytest.fixture
def no_postgres(monkeypatch):
    calls = []
    def fail(*args, **kwargs):
        calls.append(kwargs)
        raise psycopg2.OperationalError("SQL intentionally unavailable in failure test")
    monkeypatch.setattr(psycopg2, "connect", fail)
    return calls


def app():
    return AppTest.from_file(str(ROOT / "dashboard/main.py")).run(timeout=40)


@pytest.mark.parametrize("section", SECTIONS)
def test_each_lidia_section_handles_sql_failure(section, no_postgres):
    ui = app()
    assert not ui.exception
    ui.radio(key="_lidia_section").set_value(section).run(timeout=40)
    assert not ui.exception
    assert no_postgres
    assert ui.error or ui.info


def test_navigation_filters_and_lazy_model(no_postgres, monkeypatch):
    import dashboard.paa_module.ui as paa_ui
    original = paa_ui.load_model
    calls = []
    def tracked():
        calls.append(True)
        return original()
    paa_ui.resources.clear()
    monkeypatch.setattr(paa_ui, "load_model", tracked)
    ui = app()
    assert not calls
    ui.radio(key="_lidia_mode").set_value("Comparativo regional")
    ui.multiselect(key="_lidia_countries").set_value(["URY", "BRA"])
    ui.slider(key="_lidia_period").set_value((2020, 2024))
    ui.radio(key="_lidia_section").set_value("I. Zonas Uruguay").run(timeout=40)
    ui.switch_page("pages/paa.py").run(timeout=40)
    assert not ui.exception
    assert calls
    ui.radio(key="_paa_mode").set_value("Ingreso manual").run(timeout=40)
    ui.selectbox(key="_paa_departamento").set_value("Rocha")
    ui.number_input(key="_paa_mes").set_value(7)
    ui.number_input(key="_paa_temperature_2m_max_mean_weekly").set_value(24.5).run(timeout=40)
    ui.button[0].click().run(timeout=40)
    assert not ui.exception
    assert not any("Clase real" in m.value or "Evaluación multiclase" in m.value for m in ui.markdown)
    assert len(ui.get("vega_lite_chart")) == 1
    ui.switch_page("pages/lidia.py").run(timeout=40)
    assert ui.radio(key="_lidia_mode").value == "Comparativo regional"
    assert ui.multiselect(key="_lidia_countries").value == ["URY", "BRA"]
    assert ui.slider(key="_lidia_period").value == (2020, 2024)
    assert ui.radio(key="_lidia_section").value == "I. Zonas Uruguay"
    ui.switch_page("pages/paa.py").run(timeout=40)
    assert ui.radio(key="_paa_mode").value == "Ingreso manual"
    assert ui.selectbox(key="_paa_departamento").value == "Rocha"
    assert ui.number_input(key="_paa_mes").value == 7
    assert ui.number_input(key="_paa_temperature_2m_max_mean_weekly").value == 24.5
    assert not ui.exception


def test_five_real_error_types_in_ui(model_data, no_postgres):
    metadata, model, examples = model_data
    predictions = inference.predict(examples[metadata["variables"]], model, metadata)
    cases = {}
    for i, (actual, predicted) in enumerate(zip(examples[history.TARGET], predictions)):
        cases.setdefault(history.evaluate_prediction(actual, predicted)["kind"], i)
    assert len(cases) == 5
    ui = app().switch_page("pages/paa.py").run(timeout=40)
    for kind, index in cases.items():
        ui.selectbox(key="_paa_example").set_value(index).run(timeout=40)
        ui.button[0].click().run(timeout=40)
        assert not ui.exception
        text = " ".join(m.value for m in ui.markdown)
        assert kind in text
        from dashboard.paa_module.class_labels import display_label
        assert not any(old in text for old in ("Sin actividad", "Bajo", "Moderado", "Alto"))
        assert display_label(predictions[index]) in text
        assert display_label(examples.iloc[index][history.TARGET]) in text
        assert "Evaluación binaria de presencia" in text
        chart = ui.get("vega_lite_chart")[0]
        specification = json.loads(chart.proto.spec)
        from dashboard.paa_module.visual_style import COLORS
        assert specification["encoding"]["color"]["scale"] == {"domain": list(COLORS), "range": list(COLORS.values())}



def test_manual_rejects_invalid_humidity(no_postgres):
    ui = app().switch_page("pages/paa.py").run(timeout=40)
    ui.radio(key="_paa_mode").set_value("Ingreso manual").run(timeout=40)
    ui.number_input(key="_paa_relative_humidity_2m_min_mean_weekly").set_value(101.0)
    ui.button[0].click().run(timeout=40)
    assert not ui.exception
    assert any("humedad relativa" in message.value for message in ui.error)
    assert not ui.get("vega_lite_chart")


def test_missing_model_shows_error(monkeypatch, no_postgres):
    from dashboard.paa_module import ui as paa_ui

    def missing():
        raise FileNotFoundError("modelo_final.joblib")

    paa_ui.resources.clear()
    monkeypatch.setattr(paa_ui, "load_model", missing)
    ui = app().switch_page("pages/paa.py").run(timeout=40)
    assert not ui.exception
    assert any("modelo_final.joblib" in message.value for message in ui.error)


@pytest.mark.parametrize("configured", [False, True])
def test_invalid_paa_root_is_explained(monkeypatch, tmp_path, no_postgres, configured):
    if configured:
        monkeypatch.setenv("PAA_ROOT", str(tmp_path))
    else:
        monkeypatch.delenv("PAA_ROOT")
    ui = app().switch_page("pages/paa.py").run(timeout=40)
    assert not ui.exception
    assert any("PAA_ROOT" in message.value for message in ui.error)


@pytest.mark.parametrize("section", SECTIONS)
def test_live_lidia_section_readonly(section):
    from config.settings import PG_CONFIG
    try:
        conn = psycopg2.connect(**PG_CONFIG, connect_timeout=3)
    except psycopg2.Error:
        pytest.skip("PostgreSQL configurado no disponible; no se validan datos ni gráficas SQL reales")
    conn.set_session(readonly=True)
    conn.close()
    ui = app()
    ui.radio(key="_lidia_section").set_value(section).run(timeout=40)
    assert not ui.exception
    assert not ui.error
    assert not any("No se pudo consultar" in info.value for info in ui.info)
