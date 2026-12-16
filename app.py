"""
Interfaz web del tutor de programación (Streamlit).
La lógica está en tutor.py.
"""

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# En Streamlit Cloud la clave viene de "secrets": la pasamos al entorno
# ANTES de importar tutor, que la lee al cargarse.
if not os.getenv("GEMINI_API_KEY"):
    try:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass

import tutor  # noqa: E402

# ---------------------------------------------------------------
# ESTADO DE LA SESIÓN
# ---------------------------------------------------------------
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []  # cada uno: {rol, texto, fuentes}
if "nivel" not in st.session_state:
    st.session_state.nivel = 1  # nivel de pista actual (1 a 3)
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0  # cambiarlo "vacía" el cargador de archivos
if "material" not in st.session_state:
    st.session_state.material = tutor.Material()


def subir_nivel():
    st.session_state.nivel = min(3, st.session_state.nivel + 1)
    st.session_state.auto_pregunta = "Necesito otra pista, la anterior no me bastó."


def reiniciar_nivel():
    st.session_state.nivel = 1


def limpiar_chat():
    st.session_state.mensajes = []
    st.session_state.nivel = 1


def borrar_material():
    st.session_state.material.limpiar()
    st.session_state.uploader_key += 1  # fuerza un cargador de archivos nuevo y vacío


def mostrar_fuentes(fuentes):
    """Desplegable con los fragmentos que el tutor tuvo a la vista."""
    if not fuentes:
        return
    with st.expander(f"📎 Fuentes consultadas ({len(fuentes)})"):
        for f in fuentes:
            st.markdown(f"**{f['fuente']}**")
            resumen = f["texto"][:300] + ("…" if len(f["texto"]) > 300 else "")
            st.caption(resumen)


# ---------------------------------------------------------------
# INTERFAZ
# ---------------------------------------------------------------
st.set_page_config(page_title="Tutor de programación", page_icon="💻")
st.title("💻 Tutor de programación")
st.caption("Sube tu material y pregunta. Te explico y te guío, pero no te hago la tarea.")

if not tutor.API_KEY:
    st.error("Falta la clave GEMINI_API_KEY. Créala en .env (mira .env.example).")
    st.stop()

material = st.session_state.material

with st.sidebar:
    # --- Modo ---
    st.header("🎛️ Modo")
    modo = st.radio(
        "¿Qué necesitas?",
        list(tutor.MODOS),
        format_func=lambda m: f"{tutor.MODOS[m]['icono']} {m}",
    )
    st.caption(tutor.MODOS[modo]["descripcion"])

    if modo == "Pistas":
        st.write(f"**Nivel de pista:** {st.session_state.nivel} de 3")
        st.button(
            "💡 Dame otra pista",
            on_click=subir_nivel,
            disabled=st.session_state.nivel >= 3,
        )
        st.button("🔄 Problema nuevo", on_click=reiniciar_nivel)

    st.divider()

    # --- Material ---
    st.header("📚 Tu material")
    subidos = st.file_uploader(
        "PDF, código o apuntes",
        type=["pdf", "py", "js", "java", "c", "cpp", "txt", "md"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.uploader_key}",
    )
    for archivo in subidos or []:
        if archivo.name not in material.indexados:
            with st.spinner(f"Procesando {archivo.name}..."):
                try:
                    n = material.indexar(archivo.name, archivo.getvalue())
                    if n:
                        st.success(f"{archivo.name}: {n} fragmentos")
                    else:
                        st.warning(
                            f"{archivo.name}: no se encontró texto. "
                            "Si es un PDF escaneado (imagen), esta versión no puede leerlo."
                        )
                except Exception as e:
                    st.error(f"No pude procesar {archivo.name}: {e}")

    if material.indexados:
        st.write("Archivos activos:", ", ".join(sorted(material.indexados)))

    st.info("🔒 Tu material solo vive en esta sesión: se borra al cerrar o recargar la página.")

    st.divider()

    # --- Limpiar ---
    st.header("🧹 Limpiar")
    st.button("🗑️ Limpiar chat", on_click=limpiar_chat)
    st.button("🗑️ Borrar material", on_click=borrar_material)

# Historial del chat (con sus fuentes)
for m in st.session_state.mensajes:
    with st.chat_message(m["rol"]):
        st.markdown(m["texto"])
        mostrar_fuentes(m.get("fuentes"))

# Caja de texto. Si se pulsó "Dame otra pista", se usa el mensaje automático.
pregunta = st.chat_input("Escribe tu pregunta, pega tu código o describe tu problema...")
pregunta = pregunta or st.session_state.pop("auto_pregunta", None)

if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)

    fuentes = []
    with st.chat_message("assistant"):
        try:
            with st.spinner("Buscando en tu material..."):
                prompt, config, fuentes = tutor.preparar(
                    pregunta,
                    st.session_state.mensajes,
                    modo,
                    st.session_state.nivel,
                    material,
                )
            respuesta = st.write_stream(tutor.generar_stream(prompt, config))
            mostrar_fuentes(fuentes)
        except Exception as e:
            fuentes = []
            respuesta = (
                "No pude obtener respuesta del modelo en este momento "
                "(puede estar saturado). Intenta de nuevo en un minuto.\n\n"
                f"Detalle: {e}"
            )
            st.markdown(respuesta)

    st.session_state.mensajes.append({"rol": "user", "texto": pregunta, "fuentes": []})
    st.session_state.mensajes.append({"rol": "assistant", "texto": respuesta, "fuentes": fuentes})