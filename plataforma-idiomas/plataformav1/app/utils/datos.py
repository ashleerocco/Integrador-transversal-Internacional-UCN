"""Ayudas de datos (adaptado de v1: `nombre_completo` se recicla tal cual)."""
import hashlib
import json
import logging
import re
import time

import pandas as pd
import streamlit as st

DIAS = {1: "lunes", 2: "martes", 3: "miércoles", 4: "jueves", 5: "viernes", 6: "sábado", 7: "domingo"}

# ---------------------------------------------------------------------------
# Logging sin datos personales: se borran RUT, correos y enlaces de Drive
# ---------------------------------------------------------------------------
_PATRONES_SENSIBLES = [
    re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-?[\dkK]\b"),          # RUT
    re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+"),                       # correo
    re.compile(r"https://(drive|docs)\.google\.com/\S+"),          # enlaces de Drive
]


class FiltroDatosPersonales(logging.Filter):
    def filter(self, record):
        msg = str(record.getMessage())
        for p in _PATRONES_SENSIBLES:
            msg = p.sub("[oculto]", msg)
        record.msg, record.args = msg, ()
        return True


log = logging.getLogger("idiomas")
if not log.filters:
    log.addFilter(FiltroDatosPersonales())


# ---------------------------------------------------------------------------
def nombre_completo(e: dict) -> str:
    partes = [e.get("nombres"), e.get("apellido_paterno"), e.get("apellido_materno")]
    return " ".join(p for p in partes if p)


def clp(n) -> str:
    try:
        return f"${float(n):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def horario(o: dict) -> str:
    """'lunes y miércoles 19:45 - 21:15' a partir de los datos de la oferta."""
    if o.get("horario_texto"):
        return o["horario_texto"]
    dias = [DIAS[d] for d in (o.get("dias") or []) if d in DIAS]
    txt = " y ".join([", ".join(dias[:-1]), dias[-1]]) if len(dias) > 1 else "".join(dias)
    if o.get("hora_inicio") and o.get("hora_fin"):
        txt += f" {str(o['hora_inicio'])[:5]} - {str(o['hora_fin'])[:5]}"
    return txt.strip() or "horario por confirmar"


def leer_todo(consulta, tamano: int = 1000) -> list[dict]:
    """Lee todas las filas paginando (PostgREST limita a 1000 por defecto)."""
    filas, desde = [], 0
    while True:
        lote = consulta.range(desde, desde + tamano - 1).execute().data
        filas.extend(lote)
        if len(lote) < tamano:
            return filas
        desde += tamano


def tabla(sb, nombre: str, columnas: str = "*", orden: str | None = None, desc: bool = False, **filtros) -> pd.DataFrame:
    q = sb.table(nombre).select(columnas)
    for col, val in filtros.items():
        q = q.in_(col, val) if isinstance(val, (list, tuple)) else q.eq(col, val)
    if orden:
        q = q.order(orden, desc=desc)
    return pd.DataFrame(leer_todo(q))


def ofertas_opciones(sb, solo_activas: bool = False) -> dict[str, int]:
    """{'Inglés Básico A1 · Antofagasta (1-2026)': oferta_id} según lo que el RLS deja ver.

    El docente no tiene acceso a convocatorias (ni, por tanto, a v_oferta): sus cursos
    llegan por la función mis_cursos_docente(), que solo devuelve los suyos.
    """
    if (st.session_state.get("perfil") or {}).get("rol") == "docente":
        data = sb.rpc("mis_cursos_docente").execute().data or []
    else:
        q = sb.table("v_oferta").select("oferta_id, etiqueta, estado, estado_convocatoria").order("oferta_id", desc=True)
        data = q.execute().data
    if solo_activas:
        data = [o for o in data if o["estado"] in ("abierta", "confirmada")]
    return {o["etiqueta"]: o["oferta_id"] for o in data}


def elegir_curso(op: dict[str, int]) -> int:
    """Selector de curso; abre el que el docente eligió en «Mis cursos» (si hay)."""
    ids = list(op.values())
    previo = st.session_state.get("curso_docente")
    idx = ids.index(previo) if previo in ids else 0
    oferta_id = op[st.selectbox("Curso", list(op), index=idx)]
    st.session_state.curso_docente = oferta_id
    return oferta_id


def es_reenvio(clave: str, datos: dict, segundos: int = 30) -> bool:
    """True si exactamente los mismos datos ya se enviaron desde esta sesión hace menos de
    `segundos` (doble clic o recarga). Se llama justo ANTES de guardar; si el guardado
    falla, hay que llamar a `olvidar_envio(clave)` para permitir reintentar."""
    huella = hashlib.sha256(json.dumps(datos, sort_keys=True, default=str).encode()).hexdigest()
    previo = st.session_state.get(f"_envio_{clave}")
    ahora = time.time()
    if previo and previo[0] == huella and ahora - previo[1] < segundos:
        return True
    st.session_state[f"_envio_{clave}"] = (huella, ahora)
    return False


def olvidar_envio(clave: str):
    st.session_state.pop(f"_envio_{clave}", None)


def invalidar_cache():
    for k in [k for k in st.session_state if k.startswith("cache_")]:
        del st.session_state[k]
