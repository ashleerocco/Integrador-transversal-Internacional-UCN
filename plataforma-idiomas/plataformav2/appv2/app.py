import streamlit as st

from utils.estilos import FAVICON, LOGO, aplicar_estilos, banner_convocatoria, encabezado, panel_login, portada_inscripcion
from utils.formulario_inscripcion import _fecha_larga, render_formulario_inscripcion
from utils.supabase_client import (activar_con_codigo, cambiar_contrasena, docente_sigue_activo, enviar_codigo,
                                   get_client, login, logout)

st.set_page_config(page_title="Idiomas · DRI UCN", page_icon=str(FAVICON), layout="wide")
aplicar_estilos()


def convocatorias_abiertas(sb):
    """Banners de las convocatorias ABIERTAS. Devuelve False si no hay ninguna."""
    try:
        convs = sb.rpc("convocatorias_publicas").execute().data or []
    except Exception:
        st.error("No pudimos cargar las convocatorias. Inténtalo en unos minutos.")
        return False
    for c in convs:
        banner_convocatoria(
            c["nombre"],
            f"Inscripciones del {_fecha_larga(c['fecha_apertura'])} al {_fecha_larga(c['fecha_cierre'])} · "
            f"Confirmación de cursos: {_fecha_larga(c.get('fecha_confirmacion'))} · "
            f"Clases: {_fecha_larga(c.get('fecha_inicio_curso'))} al {_fecha_larga(c.get('fecha_fin_curso'))}",
            ["Convocatoria abierta", f"Período {c['periodo']}"],
        )
    if not convs:
        prox = sb.rpc("proxima_convocatoria").execute().data or []
        if prox:
            st.info(f"Por ahora no hay inscripciones abiertas. Próxima convocatoria: **{prox[0]['nombre']}**, "
                    f"desde el {_fecha_larga(prox[0]['fecha_apertura'])}.")
        else:
            st.info("Por ahora no hay inscripciones abiertas. Te esperamos en la próxima convocatoria; "
                    "revisa idiomaspie.ucn.cl o escribe a idiomas.pie@ucn.cl.")
    return bool(convs)


def pantalla_inicio():
    """Pantalla pública (layout de v1): inscripción sin cuenta y acceso con login."""
    sb = get_client()
    izq, der = st.columns([0.55, 1.95], gap="large")
    with izq:
        panel_login()
        st.markdown("""<style>
        [class*="st-key-enlace_publico_"] {
            padding-left: clamp(1.25rem, 8%, 2.5rem);
        }
        [class*="st-key-enlace_publico_"] button {
            border: 0 !important; background: transparent !important;
            padding: .25rem 0 !important; min-height: 0;
            color: #421668 !important; text-align: left; font-size: 1rem;
            width: 100%; justify-content: flex-start; white-space: normal;
        }
        [class*="st-key-enlace_publico_"] button p {
            font-size: 1rem; text-align: left; white-space: normal; overflow-wrap: anywhere;
        }
        [class*="st-key-enlace_publico_"] button:hover {
            color: #6D5CE8 !important; text-decoration: underline;
        }
        </style>""", unsafe_allow_html=True)
        if st.button("• Manual de Usuario", key="enlace_publico_manual"):
            st.session_state.seccion_publica = "manual"
        if st.button("• Preguntas frecuentes y solución de errores", key="enlace_publico_ayuda"):
            st.session_state.seccion_publica = "ayuda"
        if st.session_state.get("seccion_publica"):
            if st.button("• Volver al inicio", key="enlace_publico_inicio"):
                st.session_state.seccion_publica = ""
    with der:
        seccion = st.session_state.get("seccion_publica")
        if seccion in ("manual", "ayuda"):
            st.markdown("""<style>
            @media (min-width: 641px) {
                .st-key-contenido_ayuda_publica { padding-top: 68px; }
            }
            </style>""", unsafe_allow_html=True)
            with st.container(key="contenido_ayuda_publica"):
                if seccion == "manual":
                    from utils.manual_usuario import mostrar_manual
                    mostrar_manual()
                else:
                    from utils.manual_usuario import mostrar_ayuda
                    mostrar_ayuda()
        else:
            tab_insc, tab_login = st.tabs(["Inscripción a cursos", "Iniciar sesión"], key="pestanas_inicio")
            with tab_insc:
                portada_inscripcion()
                if convocatorias_abiertas(sb):
                    render_formulario_inscripcion(sb, modo="publico")
            with tab_login:
                st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
                acceso()


# ---------------------------------------------------------------------------
# Acceso: iniciar sesión, cambiar contraseña, olvidé mi contraseña y crear contraseña.
# Cada opción es una pantalla propia (sin desplegables); los enlaces cambian de pantalla.
# ---------------------------------------------------------------------------
ESTILO_ACCESO = """<style>
.st-key-tarjeta_acceso { background: rgba(255,255,255,.75); border: 1px solid #E6E1EE !important;
    border-radius: 18px !important; padding: 1.4rem 1.4rem .6rem 1.4rem; }
[class*="st-key-enlace_acceso_"] { display: flex; justify-content: flex-end; }
[class*="st-key-enlace_acceso_"].st-key-enlace_acceso_crear,
[class*="st-key-enlace_acceso_"].st-key-enlace_acceso_volver { justify-content: center; }
[class*="st-key-enlace_acceso_"] button { border: 0 !important; background: transparent !important;
    box-shadow: none !important; padding: .2rem 0 !important; min-height: 0; }
[class*="st-key-enlace_acceso_"] button p { color: #421668 !important; font-weight: 600; font-size: 1.05rem;
    text-decoration: underline; text-underline-offset: 4px; text-decoration-thickness: 1px; }
[class*="st-key-enlace_acceso_"] button:hover p { color: #6D5CE8 !important; }
.st-key-enlace_acceso_crear button p { font-weight: 400; text-decoration: none; color: #6B6577 !important; }
.st-key-enlace_acceso_crear button p strong { color: #421668; font-weight: 600; text-decoration: underline;
    text-underline-offset: 4px; text-decoration-thickness: 1px; }
.st-key-tarjeta_acceso [data-testid="stForm"] { border: 0 !important; padding: 0 !important; background: transparent !important;
    box-shadow: none !important; }
.st-key-tarjeta_acceso [data-testid="stWidgetLabel"] p { color: #8A8496; font-size: 1rem; }
.separador_acceso { color: #D5CFE0; text-align: center; font-size: 1.4rem; line-height: 1; }
</style>"""


def _ir(vista: str):
    st.session_state.vista_acceso = vista


def _volver():
    st.button("← Volver a iniciar sesión", key="enlace_acceso_volver", type="tertiary", width="stretch",
              on_click=_ir, args=("login",))


def acceso():
    st.markdown(ESTILO_ACCESO, unsafe_allow_html=True)
    vista = st.session_state.get("vista_acceso", "login")

    if vista == "login":
        encabezado("Iniciar sesión", "Para coordinación y docentes")
        with st.container(key="tarjeta_acceso"):
            with st.form("login", border=False):
                email = st.text_input("Correo")
                password = st.text_input("Contraseña", type="password")
                c1, _, c2, c3, c4 = st.columns([1.2, 2.2, 1.7, .25, 2], vertical_alignment="center")
                enviar = c1.form_submit_button("Ingresar", type="primary")
                c2.form_submit_button("Cambiar contraseña", key="enlace_acceso_cambiar", type="tertiary",
                                      on_click=_ir, args=("cambiar",))
                c3.markdown("<div class='separador_acceso'>|</div>", unsafe_allow_html=True)
                c4.form_submit_button("¿Olvidaste tu contraseña?", key="enlace_acceso_olvido", type="tertiary",
                                      on_click=_ir, args=("olvido",))
            if enviar:
                ok, msg = login(email.strip(), password)
                if ok:
                    st.rerun()
                else:
                    st.error(msg)
        st.button("¿Primera vez o tienes un código de acceso? **Crea tu contraseña**", key="enlace_acceso_crear",
                  type="tertiary", width="stretch", on_click=_ir, args=("codigo",))

    elif vista == "cambiar":
        encabezado("Cambiar contraseña", "Si recuerdas tu contraseña actual")
        with st.container(key="tarjeta_acceso"):
            with st.form("cambiar_contrasena", border=False):
                cc_email = st.text_input("Correo", key="cc_email")
                cc_actual = st.text_input("Contraseña actual", type="password", key="cc_actual")
                c1, c2 = st.columns(2)
                cc_nueva = c1.text_input("Nueva contraseña (mín. 8)", type="password", key="cc_nueva")
                cc_nueva2 = c2.text_input("Repite la nueva contraseña", type="password", key="cc_nueva2")
                cambiar = st.form_submit_button("Cambiar contraseña e ingresar", type="primary")
            if cambiar:
                if not (cc_email.strip() and cc_actual):
                    st.error("Completa tu correo y tu contraseña actual.")
                elif len(cc_nueva) < 8 or cc_nueva != cc_nueva2:
                    st.error("La nueva contraseña debe tener al menos 8 caracteres y coincidir en ambos campos.")
                elif cc_nueva == cc_actual:
                    st.error("La nueva contraseña debe ser distinta de la actual.")
                else:
                    ok, msg = cambiar_contrasena(cc_email.strip().lower(), cc_actual, cc_nueva)
                    if ok:
                        st.rerun()
                    else:
                        st.error(msg)
        _volver()

    elif vista == "olvido":
        encabezado("¿Olvidaste tu contraseña?", "Te enviaremos un código a tu correo")
        with st.container(key="tarjeta_acceso"):
            with st.form("pedir_codigo", border=False):
                o_email = st.text_input("Correo", key="o_email")
                pedir = st.form_submit_button("Enviarme un código", type="primary")
            if pedir:
                if o_email.strip():
                    st.session_state.c_email = o_email.strip().lower()  # se completa en «Crea tu contraseña»
                    st.info(enviar_codigo(o_email.strip().lower())[1])
                    st.button("Ya tengo el código", type="primary", on_click=_ir, args=("codigo",))
                else:
                    st.error("Escribe tu correo.")
        _volver()

    else:  # "codigo": primer ingreso (invitación) o recuperación
        encabezado("Crea tu contraseña", "Con el código que llegó a tu correo")
        with st.container(key="tarjeta_acceso"):
            st.caption("Usa el código que llegó a tu correo (no pulses el enlace del correo).")
            with st.form("codigo", border=False):
                c_email = st.text_input("Correo", key="c_email")
                c_codigo = st.text_input("Código del correo", max_chars=10)
                c1, c2 = st.columns(2)
                c_pw = c1.text_input("Nueva contraseña (mín. 8)", type="password")
                c_pw2 = c2.text_input("Repite la contraseña", type="password")
                activar = st.form_submit_button("Crear contraseña e ingresar", type="primary")
            if activar:
                if not (c_email.strip() and c_codigo.strip()):
                    st.error("Completa correo y código.")
                elif len(c_pw) < 8 or c_pw != c_pw2:
                    st.error("La contraseña debe tener al menos 8 caracteres y coincidir en ambos campos.")
                else:
                    ok, msg = activar_con_codigo(c_email.strip().lower(), c_codigo.strip(), c_pw)
                    if ok:
                        st.rerun()
                    else:
                        st.error(msg)
        st.button("¿No tienes código? **Pídelo aquí**", key="enlace_acceso_crear", type="tertiary", width="stretch",
                  on_click=_ir, args=("olvido",))
        _volver()


def inicio_publico():
    """Portada sin sesión. Se registra como ÚNICA página (y oculta): si no se llama a
    st.navigation, Streamlit sigue mostrando el menú de la última sesión (p. ej. el de
    la coordinación después de cerrar sesión)."""
    st.navigation([st.Page(pantalla_inicio, title="Inicio", icon=":material/home:", default=True)],
                  position="hidden").run()
    st.stop()


perfil = st.session_state.get("perfil")
if not perfil:
    inicio_publico()

# Desmarcar «Activo» quita el acceso de inmediato (además, RLS ya no le entrega datos)
if not docente_sigue_activo():
    logout()
    st.warning("Tu acceso de docente fue desactivado. Contacta a la coordinación.")
    inicio_publico()

if st.session_state.pop("contrasena_cambiada", False):
    st.toast("Contraseña actualizada.", icon=":material/check_circle:")

# Menú según el rol. La seguridad real la aplica Supabase con RLS.
P = st.Page
PAGINAS = {
    "coordinacion": [
        P("vistas/coord_resumen.py", title="Resumen", icon=":material/dashboard:", default=True),
        P("vistas/coord_cursos.py", title="Cursos", icon=":material/menu_book:"),
        P("vistas/coord_solicitudes.py", title="Solicitudes", icon=":material/inbox:"),
        P("vistas/coord_estudiantes.py", title="Estudiantes", icon=":material/groups:"),
        P("vistas/coord_pagos.py", title="Pagos", icon=":material/payments:"),
        P("vistas/docente_asistencia.py", title="Asistencia", icon=":material/fact_check:"),
        P("vistas/docente_notas.py", title="Notas", icon=":material/edit_note:"),
        P("vistas/coord_certificados.py", title="Certificados", icon=":material/workspace_premium:"),
    ],
    "docente": [
        P("vistas/docente_cursos.py", title="Mis cursos", icon=":material/school:", default=True),
        P("vistas/docente_asistencia.py", title="Asistencia", icon=":material/fact_check:"),
        P("vistas/docente_notas.py", title="Notas", icon=":material/edit_note:"),
    ],
    "alumno": [
        P("vistas/alumno_notas.py", title="Mis notas y asistencia", icon=":material/edit_note:", default=True),
        P("vistas/alumno_certificado.py", title="Mi certificado", icon=":material/workspace_premium:"),
    ],
}

st.logo(str(LOGO))

with st.sidebar:
    st.divider()
    st.markdown(f"**{perfil['nombre']}**")
    st.caption({"coordinacion": "Coordinación", "docente": "Docente", "alumno": "Estudiante"}[perfil["rol"]])
    if st.button("Cerrar sesión"):
        logout()
        st.rerun()

manual = P("vistas/manual_usuario.py", title="Manual de Usuario", icon=":material/menu_book:")
ayuda = P("vistas/ayuda.py", title="Preguntas frecuentes y solución de errores", icon=":material/help:")
st.navigation(PAGINAS[perfil["rol"]] + [manual, ayuda]).run()
