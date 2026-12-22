"""
Interfaz web del tutor de programación (Streamlit).
La lógica está en tutor.py, visualizaciones.py y visual_html.py.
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
import visual_html  # noqa: E402
import visualizaciones as vis  # noqa: E402

VISTAS = ["💬 Tutor", "🎬 Visualizar", "🔍 Ejecutar código"]
st.set_page_config(page_title="Tutor de programación", page_icon="💻")

# --- Estado de la sesión ---
for clave, valor in {"mensajes": [], "nivel": 1, "uploader_key": 0,
                     "vista": VISTAS[0], "codigo": "", "entrada": ""}.items():
    st.session_state.setdefault(clave, valor)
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
    st.session_state.uploader_key += 1


def abrir_animacion(clave):
    st.session_state.algoritmo = clave
    st.session_state.vista = VISTAS[1]


def abrir_codigo(codigo):
    st.session_state.codigo = codigo
    st.session_state.vista = VISTAS[2]


def mostrar_fuentes(fuentes):
    if not fuentes:
        return
    with st.expander(f"📎 Fuentes consultadas ({len(fuentes)})"):
        for f in fuentes:
            st.markdown(f"**{f['fuente']}**")
            st.caption(f["texto"][:300] + ("…" if len(f["texto"]) > 300 else ""))


AVATARES = {"user": "🧑‍🎓", "assistant": "💻"}


def elegir_modo(modo, pregunta=None):
    st.session_state.modo = modo
    if pregunta:
        st.session_state.auto_pregunta = pregunta


def bienvenida():
    st.subheader("¿Cómo quieres empezar?")
    opciones = [
        ("Explicar", "Ver qué es BFS", "¿Qué es BFS y cuándo lo uso?"),
        ("Pistas", "Usar pistas", None),
        ("Depurar", "Depurar mi código", None),
    ]
    for columna, (modo, boton, pregunta) in zip(st.columns(3), opciones):
        with columna.container(border=True):
            st.markdown(f"### {tutor.MODOS[modo]['icono']} {modo}")
            st.write(tutor.MODOS[modo]["descripcion"])
            st.button(boton, key=f"inicio_{modo}", on_click=elegir_modo,
                      args=(modo, pregunta), use_container_width=True)


def vista_chat(modo):
    for i, m in enumerate(st.session_state.mensajes):
        with st.chat_message(m["rol"], avatar=AVATARES[m["rol"]]):
            st.markdown(m["texto"])
            mostrar_fuentes(m.get("fuentes"))
            for clave in m.get("sugerencias", []):
                st.button(f"🎬 Ver: {vis.CATALOGO[clave]['titulo']}", key=f"v{i}_{clave}",
                          on_click=abrir_animacion, args=(clave,))
            if m.get("codigo"):
                st.button("🔍 Ejecutar paso a paso", key=f"c{i}",
                          on_click=abrir_codigo, args=(m["codigo"],))

    pregunta = st.chat_input("Escribe tu pregunta, pega tu código o describe tu problema...")
    pregunta = pregunta or st.session_state.pop("auto_pregunta", None)
    if not pregunta:
        if not st.session_state.mensajes:
            bienvenida()
        return

    with st.chat_message("user", avatar=AVATARES["user"]):
        st.markdown(pregunta)
    fuentes = []
    with st.chat_message("assistant", avatar=AVATARES["assistant"]):
        try:
            with st.spinner("Buscando en tu material..."):
                prompt, config, fuentes = tutor.preparar(
                    pregunta, st.session_state.mensajes, modo,
                    st.session_state.nivel, st.session_state.material)
            respuesta = st.write_stream(tutor.generar_stream(prompt, config))
        except Exception as e:
            fuentes = []
            respuesta = ("No pude obtener respuesta del modelo en este momento "
                         "(puede estar saturado). Intenta de nuevo en un minuto.\n\n"
                         f"Detalle: {e}")

    # En Pistas nivel 1 no se sugiere nada: el título delataría la técnica.
    ocultar = modo == "Pistas" and st.session_state.nivel == 1
    codigo, lenguaje = vis.extraer_codigo(pregunta)
    st.session_state.mensajes.append({"rol": "user", "texto": pregunta})
    st.session_state.mensajes.append({
        "rol": "assistant", "texto": respuesta, "fuentes": fuentes,
        "sugerencias": [] if ocultar else vis.sugerir(pregunta),
        "codigo": codigo if lenguaje == "python" else None,
    })
    st.rerun()


def vista_animaciones():
    claves = list(vis.CATALOGO)
    clave = st.selectbox("Algoritmo", claves, key="algoritmo",
                         format_func=lambda c: vis.CATALOGO[c]["titulo"])
    valores = {}
    for p in vis.CATALOGO[clave]["params"]:
        k = f"{clave}_{p['clave']}"
        if p["tipo"] == "opcion":
            valores[p["clave"]] = st.selectbox(p["etiqueta"], p["opciones"],
                                               index=p["opciones"].index(p["defecto"]), key=k)
        else:
            campo = st.text_area if p["tipo"] == "area" else st.text_input
            valores[p["clave"]] = campo(p["etiqueta"], p["defecto"], help=p.get("ayuda"), key=k)
    try:
        datos = vis.generar(clave, valores)
    except ValueError as e:
        st.error(str(e))
        return
    st.caption(datos["complejidad"])
    visual_html.mostrar_animacion(datos)


def cargar_ejemplo():
    st.session_state.editor = vis.EJEMPLOS_CODIGO.get(st.session_state.ejemplo, "")


def vista_codigo():
    # Streamlit olvida los widgets ocultos: guardamos una copia en codigo y entrada.
    st.session_state.setdefault("editor", st.session_state.codigo)
    st.session_state.setdefault("editor_entrada", st.session_state.entrada)
    st.selectbox("Ejemplo", ["(ninguno)", *vis.EJEMPLOS_CODIGO], key="ejemplo",
                 on_change=cargar_ejemplo)
    codigo = st.text_area("Tu código en Python", key="editor", height=220)
    entrada = st.text_area("Entrada (para input())", key="editor_entrada")
    st.session_state.codigo, st.session_state.entrada = codigo, entrada
    if codigo.strip():
        visual_html.mostrar_traza(codigo, entrada)


# --- Interfaz ---
st.markdown("""
<div style="background:#3D3BB3;color:#fff;padding:1.4rem 1.6rem;border-radius:14px;margin-bottom:1rem">
  <div style="font-size:1.9rem;font-weight:700">💻 Tutor de programación</div>
  <div>Sube tu material y pregunta. Te explico y te guío, pero no te hago la tarea.</div>
</div>
""", unsafe_allow_html=True)

if not tutor.API_KEY:
    st.error("Falta la clave GEMINI_API_KEY. Créala en .env (mira .env.example).")
    st.stop()

material = st.session_state.material

with st.sidebar:
    st.header("🎛️ Modo")
    modo = st.radio("¿Qué necesitas?", list(tutor.MODOS), key="modo",
                    format_func=lambda m: f"{tutor.MODOS[m]['icono']} {m}")
    st.caption(tutor.MODOS[modo]["descripcion"])
    if modo == "Pistas":
        st.write(f"**Nivel de pista:** {st.session_state.nivel} de 3")
        st.button("💡 Dame otra pista", on_click=subir_nivel,
                  disabled=st.session_state.nivel >= 3 or st.session_state.vista != VISTAS[0])
        st.button("🔄 Problema nuevo", on_click=reiniciar_nivel)

    st.divider()
    st.header("📚 Tu material")
    subidos = st.file_uploader(
        "PDF, código o apuntes",
        type=["pdf", "py", "js", "java", "c", "cpp", "txt", "md"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.uploader_key}")
    for archivo in subidos or []:
        if archivo.name not in material.indexados:
            with st.spinner(f"Procesando {archivo.name}..."):
                try:
                    n = material.indexar(archivo.name, archivo.getvalue())
                    if n:
                        st.success(f"{archivo.name}: {n} fragmentos")
                    else:
                        st.warning(f"{archivo.name}: no se encontró texto (¿PDF escaneado?).")
                except Exception as e:
                    st.error(f"No pude procesar {archivo.name}: {e}")
    if material.indexados:
        st.write("Archivos activos:", ", ".join(sorted(material.indexados)))
    st.info("🔒 Tu material solo vive en esta sesión: se borra al cerrar o recargar la página.")

    st.divider()
    st.header("🧹 Limpiar")
    st.button("🗑️ Limpiar chat", on_click=limpiar_chat)
    st.button("🗑️ Borrar material", on_click=borrar_material)

vista = st.radio("Vista", VISTAS, key="vista", horizontal=True, label_visibility="collapsed")
if vista == VISTAS[0]:
    vista_chat(modo)
elif vista == VISTAS[1]:
    vista_animaciones()
else:
    vista_codigo()
"""
Interfaz web del tutor de programación (Streamlit).
La lógica está en tutor.py, visualizaciones.py y visual_html.py.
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
import visual_html  # noqa: E402
import visualizaciones as vis  # noqa: E402

VISTAS = ["💬 Tutor", "🎬 Visualizar", "🔍 Ejecutar código"]
st.set_page_config(page_title="Tutor de programación", page_icon="💻")

# --- Estado de la sesión ---
for clave, valor in {"mensajes": [], "nivel": 1, "uploader_key": 0,
                     "vista": VISTAS[0], "codigo": "", "entrada": ""}.items():
    st.session_state.setdefault(clave, valor)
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
    st.session_state.uploader_key += 1


def abrir_animacion(clave):
    st.session_state.algoritmo = clave
    st.session_state.vista = VISTAS[1]


def abrir_codigo(codigo):
    st.session_state.codigo = codigo
    st.session_state.vista = VISTAS[2]


def mostrar_fuentes(fuentes):
    if not fuentes:
        return
    with st.expander(f"📎 Fuentes consultadas ({len(fuentes)})"):
        for f in fuentes:
            st.markdown(f"**{f['fuente']}**")
            st.caption(f["texto"][:300] + ("…" if len(f["texto"]) > 300 else ""))

AVATARES = {"user": "🧑‍🎓", "assistant": "💻"}


def elegir_modo(modo, pregunta=None):
    st.session_state.modo = modo
    if pregunta:
        st.session_state.auto_pregunta = pregunta


def bienvenida():
    st.subheader("¿Cómo quieres empezar?")
    opciones = [
        ("Explicar", "Ver qué es BFS", "¿Qué es BFS y cuándo lo uso?"),
        ("Pistas", "Usar pistas", None),
        ("Depurar", "Depurar mi código", None),
    ]
    for columna, (modo, boton, pregunta) in zip(st.columns(3), opciones):
        with columna.container(border=True):
            st.markdown(f"### {tutor.MODOS[modo]['icono']} {modo}")
            st.write(tutor.MODOS[modo]["descripcion"])
            st.button(boton, key=f"inicio_{modo}", on_click=elegir_modo,
                      args=(modo, pregunta), width="stretch")

def vista_chat(modo):
    for i, m in enumerate(st.session_state.mensajes):
        with st.chat_message(m["rol"], avatar=AVATARES[m["rol"]]):
            st.markdown(m["texto"])
            mostrar_fuentes(m.get("fuentes"))
            for clave in m.get("sugerencias", []):
                st.button(f"🎬 Ver: {vis.CATALOGO[clave]['titulo']}", key=f"v{i}_{clave}",
                          on_click=abrir_animacion, args=(clave,))
            if m.get("codigo"):
                st.button("🔍 Ejecutar paso a paso", key=f"c{i}",
                          on_click=abrir_codigo, args=(m["codigo"],))

    pregunta = st.chat_input("Escribe tu pregunta, pega tu código o describe tu problema...")
    pregunta = pregunta or st.session_state.pop("auto_pregunta", None)
    if not pregunta:
        if not st.session_state.mensajes:
            bienvenida()
        return

    with st.chat_message("user", avatar=AVATARES["user"]):
        st.markdown(pregunta)
    fuentes = []
    with st.chat_message("assistant", avatar=AVATARES["assistant"]):
        try:
            with st.spinner("Buscando en tu material..."):
                prompt, config, fuentes = tutor.preparar(
                    pregunta, st.session_state.mensajes, modo,
                    st.session_state.nivel, st.session_state.material)
            respuesta = st.write_stream(tutor.generar_stream(prompt, config))
        except Exception as e:
            fuentes = []
            respuesta = ("No pude obtener respuesta del modelo en este momento "
                         "(puede estar saturado). Intenta de nuevo en un minuto.\n\n"
                         f"Detalle: {e}")

    # En Pistas nivel 1 no se sugiere nada: el título delataría la técnica.
    ocultar = modo == "Pistas" and st.session_state.nivel == 1
    codigo, lenguaje = vis.extraer_codigo(pregunta)
    st.session_state.mensajes.append({"rol": "user", "texto": pregunta})
    st.session_state.mensajes.append({
        "rol": "assistant", "texto": respuesta, "fuentes": fuentes,
        "sugerencias": [] if ocultar else vis.sugerir(pregunta),
        "codigo": codigo if lenguaje == "python" else None,
    })
    st.rerun()


def vista_animaciones():
    claves = list(vis.CATALOGO)
    clave = st.selectbox("Algoritmo", claves, key="algoritmo",
                         format_func=lambda c: vis.CATALOGO[c]["titulo"])
    valores = {}
    for p in vis.CATALOGO[clave]["params"]:
        k = f"{clave}_{p['clave']}"
        if p["tipo"] == "opcion":
            valores[p["clave"]] = st.selectbox(p["etiqueta"], p["opciones"],
                                               index=p["opciones"].index(p["defecto"]), key=k)
        else:
            campo = st.text_area if p["tipo"] == "area" else st.text_input
            valores[p["clave"]] = campo(p["etiqueta"], p["defecto"], help=p.get("ayuda"), key=k)
    try:
        datos = vis.generar(clave, valores)
    except ValueError as e:
        st.error(str(e))
        return
    st.caption(datos["complejidad"])
    visual_html.mostrar_animacion(datos)


def cargar_ejemplo():
    st.session_state.editor = vis.EJEMPLOS_CODIGO.get(st.session_state.ejemplo, "")


def vista_codigo():
    # Streamlit olvida los widgets ocultos: guardamos una copia en codigo y entrada.
    st.session_state.setdefault("editor", st.session_state.codigo)
    st.session_state.setdefault("editor_entrada", st.session_state.entrada)
    st.selectbox("Ejemplo", ["(ninguno)", *vis.EJEMPLOS_CODIGO], key="ejemplo",
                 on_change=cargar_ejemplo)
    codigo = st.text_area("Tu código en Python", key="editor", height=220)
    entrada = st.text_area("Entrada (para input())", key="editor_entrada")
    st.session_state.codigo, st.session_state.entrada = codigo, entrada
    if codigo.strip():
        visual_html.mostrar_traza(codigo, entrada)


# --- Interfaz ---
st.markdown("""
<div style="background:#3D3BB3;color:#fff;padding:1.4rem 1.6rem;border-radius:14px;margin-bottom:1rem">
  <div style="font-size:1.9rem;font-weight:700">💻 Tutor de programación</div>
  <div>Sube tu material y pregunta. Te explico y te guío, pero no te hago la tarea.</div>
</div>
""", unsafe_allow_html=True)

if not tutor.API_KEY:
    st.error("Falta la clave GEMINI_API_KEY. Créala en .env (mira .env.example).")
    st.stop()

material = st.session_state.material

with st.sidebar:
    st.header("🎛️ Modo")
    modo = st.radio("¿Qué necesitas?", list(tutor.MODOS), key="modo",
                    format_func=lambda m: f"{tutor.MODOS[m]['icono']} {m}")
    st.caption(tutor.MODOS[modo]["descripcion"])
    if modo == "Pistas":
        st.write(f"**Nivel de pista:** {st.session_state.nivel} de 3")
        st.button("💡 Dame otra pista", on_click=subir_nivel,
                  disabled=st.session_state.nivel >= 3 or st.session_state.vista != VISTAS[0])
        st.button("🔄 Problema nuevo", on_click=reiniciar_nivel)

    st.divider()
    st.header("📚 Tu material")
    subidos = st.file_uploader(
        "PDF, código o apuntes",
        type=["pdf", "py", "js", "java", "c", "cpp", "txt", "md"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.uploader_key}")
    for archivo in subidos or []:
        if archivo.name not in material.indexados:
            with st.spinner(f"Procesando {archivo.name}..."):
                try:
                    n = material.indexar(archivo.name, archivo.getvalue())
                    if n:
                        st.success(f"{archivo.name}: {n} fragmentos")
                    else:
                        st.warning(f"{archivo.name}: no se encontró texto (¿PDF escaneado?).")
                except Exception as e:
                    st.error(f"No pude procesar {archivo.name}: {e}")
    if material.indexados:
        st.write("Archivos activos:", ", ".join(sorted(material.indexados)))
    st.info("🔒 Tu material solo vive en esta sesión: se borra al cerrar o recargar la página.")

    st.divider()
    st.header("🧹 Limpiar")
    st.button("🗑️ Limpiar chat", on_click=limpiar_chat)
    st.button("🗑️ Borrar material", on_click=borrar_material)

vista = st.radio("Vista", VISTAS, key="vista", horizontal=True, label_visibility="collapsed")
if vista == VISTAS[0]:
    vista_chat(modo)
elif vista == VISTAS[1]:
    vista_animaciones()
else:
    vista_codigo()
