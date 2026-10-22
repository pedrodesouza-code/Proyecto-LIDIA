"""Importa y carga PAA sólo al abrir su página."""
import streamlit as st

try:
    from dashboard.paa_module.ui import render
    render()
except (FileNotFoundError, ValueError, KeyError) as exc:
    st.error(f"No se pudo cargar un recurso de PAA: {exc}")
    st.info("Revisá PAA_ROOT y los archivos originales de modelo, dataset y particiones.")
