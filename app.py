"""Interfaz web del asistente (Streamlit)."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from rag.asistente import AREAS, Asistente, crear_indice  # noqa: E402

st.set_page_config(page_title="Asistente Andina Logística", page_icon="📦")


@st.cache_resource
def indice():
    return crear_indice()  # se construye una sola vez por servidor


with st.sidebar:
    perfil = st.radio("Perfil", ["interno", "clientes"])
    opciones = [None] + (list(AREAS) if perfil == "interno" else ["clientes"])
    area = st.selectbox(
        "Área", opciones, format_func=lambda a: "Todas" if a is None else AREAS[a]
    )

st.title("📦 Asistente Andina Logística")

if pregunta := st.chat_input("Escriba su pregunta"):
    with st.chat_message("user"):
        st.markdown(pregunta)
    respuesta = Asistente(indice(), perfil=perfil).responder(pregunta, area=area)
    with st.chat_message("assistant"):
        st.markdown(respuesta.texto)
        if respuesta.fuentes:
            st.markdown("**Fuentes:** " + ", ".join(f"`{f}`" for f in respuesta.fuentes))
            with st.expander("Ver fragmentos recuperados"):
                for r in respuesta.resultados:
                    st.markdown(f"**{r.score:.2f}** · `{r.id}`\n\n{r.texto}")