"""Contenido compartido del manual en la pantalla pública y las vistas privadas."""
from pathlib import Path
import re
import streamlit as st

from utils.estilos import encabezado

DIRECTORIO = Path(__file__).resolve().parent.parent / "assets" / "manual"


def _secciones():
    contenido = (DIRECTORIO / "manual.md").read_text(encoding="utf-8")
    return dict(parte.partition("\n")[::2] for parte in re.split(r"(?m)^## ", contenido) if parte.strip())


def mostrar_manual():
    encabezado("Manual de Usuario", "Guía de la plataforma de cursos de idiomas de Internacional UCN")
    st.write("Consulta las instrucciones de acceso, inscripción y uso de la plataforma según tu rol.")
    pdf = (DIRECTORIO / "manual_usuario.pdf").read_bytes()
    st.download_button("Descargar manual en PDF", pdf, file_name="manual_usuario_internacional_ucn.pdf", mime="application/pdf", key="descargar_manual")
    st.header("Índice")
    st.caption("Selecciona un tema para consultar sus instrucciones.")
    for titulo, texto in _secciones().items():
        if titulo in {"Índice", "Preguntas frecuentes", "Solución de errores"}:
            continue
        with st.expander(titulo):
            st.markdown(texto)


def mostrar_ayuda():
    encabezado("Preguntas frecuentes y solución de errores", "Respuestas y ayuda para usar la plataforma")
    secciones = _secciones()
    for titulo in ("Preguntas frecuentes", "Solución de errores"):
        with st.expander(titulo):
            st.markdown(secciones[titulo])
