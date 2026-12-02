"""Reutiliza la API de inferencia desde la copia de PAA configurada."""
from importlib.util import module_from_spec, spec_from_file_location

from .paths import PAA_ROOT

# El nombre privado evita colisiones con otros paquetes llamados src.
_spec = spec_from_file_location("_paa_dashboard_inference", PAA_ROOT / "src/inference.py")
_api = module_from_spec(_spec)
_spec.loader.exec_module(_api)

if not hasattr(_api, "outside_training_ranges"):
    raise ValueError("La copia en PAA_ROOT es anterior al contrato de inferencia requerido.")

DEPARTAMENTOS = _api.DEPARTAMENTOS
load_metadata = _api.load_metadata
load_model = _api.load_model
validate_input = _api.validate_input
predict = _api.predict
predict_proba = _api.predict_proba
outside_training_ranges = _api.outside_training_ranges
