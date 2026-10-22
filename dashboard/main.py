"""Punto de entrada local del dashboard unificado. No inicia el ETL."""
from pathlib import Path
import sys

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(page_title="LIDIA + PAA", layout="wide", initial_sidebar_state="expanded")
page = st.navigation([
    st.Page("pages/lidia.py", title="LIDIA — Análisis ambiental", url_path="lidia", default=True),
    st.Page("pages/paa.py", title="PAA — Aprendizaje automático", url_path="paa"),
])
page.run()
