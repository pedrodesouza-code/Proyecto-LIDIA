"""Ubicación explícita del proyecto PAA independiente."""
import os
from pathlib import Path


def resolve_paa_root():
    configured = os.environ.get("PAA_ROOT", "").strip()
    if not configured:
        raise ValueError("Definí PAA_ROOT con la ruta a la raíz del repositorio PAA.")
    root = Path(configured).expanduser().resolve()
    if not (root / "src/inference.py").is_file():
        raise FileNotFoundError(f"PAA_ROOT no apunta a una copia compatible del PAA: {root}")
    return root


PAA_ROOT = resolve_paa_root()
