"""Ubicación explícita del proyecto PAA independiente."""
import os
from pathlib import Path

PAA_ROOT = Path(os.environ.get("PAA_ROOT", "/home/pepo/Materias/PAA")).expanduser().resolve()
