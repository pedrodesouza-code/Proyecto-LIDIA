"""Conserva la pantalla EC3; una falla SQL queda limitada a esta página."""
from pathlib import Path
import runpy

import psycopg2
import streamlit as st

try:
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "streamlit_app.py"))
except psycopg2.Error:
    st.error("No se pudo consultar PostgreSQL. Esta sección no puede mostrar datos reales ahora.")
    st.info("Podés cambiar a PAA — Aprendizaje automático desde la navegación. "
            "Su predicción no requiere PostgreSQL.")
