"""Estado duradero por área, separado de las claves temporales de widgets."""
import streamlit as st


def _save(name):
    st.session_state[name] = st.session_state[f"_{name}"]


def persistent_widget(name):
    key = f"_{name}"
    if name in st.session_state:
        st.session_state[key] = st.session_state[name]
    return {"key": key, "on_change": _save, "args": (name,)}
