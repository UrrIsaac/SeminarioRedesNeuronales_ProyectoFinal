"""
Tutor de programación con IA (versión inicial)
- El estudiante sube material (PDF, .py, .txt, .md, etc.)
- El tutor responde SOLO con base en ese material y cita la fuente
- No da soluciones completas: guía con pistas y preguntas
"""

import os
import uuid

import chromadb
import streamlit as st
import time
from google.genai import errors
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pypdf import PdfReader

# ---------------------------------------------------------------
# 1. CONFIGURACIÓN
# ---------------------------------------------------------------
load_dotenv()  # lee el archivo .env y carga GEMINI_API_KEY

# Si publicas en Streamlit Cloud, la clave va en "secrets" y no en .env
API_KEY = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", None)

# Revisa en la documentación de Gemini si estos nombres siguen vigentes
#MODELO_CHAT = "gemini-3.8-flash"
#MODELO_CHAT = os.getenv("MODELO_CHAT", "gemini-3.8-flash")
MODELO_EMBED = "gemini-embedding-001"

MODELO_CHAT = os.getenv("MODELO_CHAT", "gemini-3.8-flash")
MODELO_RESPALDO = os.getenv("MODELO_RESPALDO", "")  # opcional, ver abajo
MODELOS_CHAT = [m for m in (MODELO_CHAT, MODELO_RESPALDO) if m]


#client = genai.Client(api_key=API_KEY)
client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(timeout=30000),  # 30 segundos, en milisegundos
)

# Este texto define la "personalidad" del tutor. Es la parte más importante.
INSTRUCCIONES_TUTOR = """Eres un tutor de programación para estudiantes universitarios.

Reglas:
1. Basa tus explicaciones en el MATERIAL que se te entrega. Si lo que
   preguntan no aparece ahí, dilo claramente y, si puedes, explica el
   concepto en general indicando que NO viene de su material.
2. Cita la fuente de cada idea importante, por ejemplo (apuntes.pdf, p. 3).
3. NO resuelvas tareas ni ejercicios completos y NO entregues código final
   listo para copiar. Explica el concepto, usa un ejemplo DISTINTO al del
   ejercicio, y guía con pistas y preguntas.
4. Si el estudiante pide directamente la solución, dale una pista más
   pequeña, no la respuesta.
5. Si el estudiante comparte su código con un error, no lo corrijas por él:
   señala DÓNDE mirar y qué concepto está fallando.
6. Termina con una pregunta corta para comprobar que entendió.
7. Responde en español, con lenguaje claro."""


# ---------------------------------------------------------------
# 2. LEER ARCHIVOS Y DIVIDIRLOS EN FRAGMENTOS
# ---------------------------------------------------------------
# Un modelo no puede leer un libro completo de una vez, así que partimos
# el material en trozos pequeños y luego buscamos solo los relevantes.

def fragmentar_pdf(archivo, palabras_por_trozo=350):
    """Devuelve una lista de {texto, fuente} a partir de un PDF."""
    fragmentos = []
    lector = PdfReader(archivo)
    for num, pagina in enumerate(lector.pages, start=1):
        palabras = (pagina.extract_text() or "").split()
        for i in range(0, len(palabras), palabras_por_trozo):
            texto = " ".join(palabras[i : i + palabras_por_trozo])
            if texto.strip():
                fragmentos.append({"texto": texto, "fuente": f"{archivo.name}, p. {num}"})
    return fragmentos


def fragmentar_codigo(archivo, lineas_por_trozo=40):
    """Para archivos de texto o código: se parte por bloques de líneas."""
    contenido = archivo.read().decode("utf-8", errors="ignore")
    lineas = contenido.splitlines()
    fragmentos = []
    for i in range(0, len(lineas), lineas_por_trozo):
        bloque = lineas[i : i + lineas_por_trozo]
        texto = "\n".join(bloque)
        if texto.strip():
            fin = i + len(bloque)
            fragmentos.append(
                {"texto": texto, "fuente": f"{archivo.name}, líneas {i + 1}-{fin}"}
            )
    return fragmentos


def fragmentar(archivo):
    if archivo.name.lower().endswith(".pdf"):
        return fragmentar_pdf(archivo)
    return fragmentar_codigo(archivo)


# ---------------------------------------------------------------
# 3. EMBEDDINGS Y BASE DE DATOS DE BÚSQUEDA (RAG)
# ---------------------------------------------------------------
# Un "embedding" convierte un texto en una lista de números que representa
# su significado. Textos con significado parecido tienen números parecidos,
# y así podemos encontrar los fragmentos relevantes para una pregunta.

def embeddings(textos):
    """Convierte una lista de textos en vectores, de 90 en 90 (límite de la API)."""
    vectores = []
    for i in range(0, len(textos), 90):
        lote = textos[i : i + 90]
        r = client.models.embed_content(model=MODELO_EMBED, contents=lote)
        vectores.extend(e.values for e in r.embeddings)
    return vectores


def obtener_coleccion():
    """Crea (una sola vez por sesión) la base de datos en memoria.
    Cada estudiante tiene la suya, así su material no se mezcla con el de otros."""
    if "coleccion" not in st.session_state:
        chroma = chromadb.Client()  # vive en memoria, se borra al cerrar la sesión
        st.session_state.coleccion = chroma.create_collection(f"material_{uuid.uuid4().hex}")
        st.session_state.indexados = set()
    return st.session_state.coleccion


def indexar(archivo):
    """Lee un archivo, lo fragmenta y lo guarda en la base de datos."""
    coleccion = obtener_coleccion()
    fragmentos = fragmentar(archivo)
    if not fragmentos:
        return 0
    textos = [f["texto"] for f in fragmentos]
    coleccion.add(
        ids=[uuid.uuid4().hex for _ in fragmentos],
        documents=textos,
        metadatas=[{"fuente": f["fuente"]} for f in fragmentos],
        embeddings=embeddings(textos),
    )
    return len(fragmentos)


def buscar_contexto(pregunta, k=5):
    """Busca los k fragmentos más parecidos a la pregunta."""
    coleccion = obtener_coleccion()
    if coleccion.count() == 0:
        return "(El estudiante todavía no ha subido material.)"
    r = coleccion.query(
        query_embeddings=embeddings([pregunta]),
        n_results=min(k, coleccion.count()),
    )
    partes = []
    for doc, meta in zip(r["documents"][0], r["metadatas"][0]):
        partes.append(f"[{meta['fuente']}]\n{doc}")
    return "\n\n---\n\n".join(partes)




def generar(prompt, config, intentos=3):
    """Intenta cada modelo hasta 'intentos' veces. Si el error es temporal
    (503, 429, 500, 504), espera y reintenta; si persiste, pasa al siguiente modelo."""
    ultimo_error = None
    for modelo in MODELOS_CHAT:
        for intento in range(intentos):
            try:
                r = client.models.generate_content(
                    model=modelo, contents=prompt, config=config
                )
                return r.text
            except errors.APIError as e:
                ultimo_error = e
                if e.code in (429, 500, 503, 504):
                    time.sleep(2 ** intento)  # espera 1s, 2s, 4s
                    continue
                if e.code == 404:  # modelo no disponible: probar el siguiente
                    break
                raise
    raise ultimo_error




# ---------------------------------------------------------------
# 4. LLAMAR AL MODELO
# ---------------------------------------------------------------

def responder(pregunta, historial):
    contexto = buscar_contexto(pregunta)

    # Incluimos los últimos mensajes para que el tutor recuerde la conversación
    conversacion = "\n".join(
        f"{'Estudiante' if m['rol'] == 'user' else 'Tutor'}: {m['texto']}"
        for m in historial[-6:]
    )

    prompt = (
        f"MATERIAL DEL ESTUDIANTE:\n{contexto}\n\n"
        f"CONVERSACIÓN RECIENTE:\n{conversacion}\n\n"
        f"NUEVA PREGUNTA DEL ESTUDIANTE:\n{pregunta}"
    )

    #r = client.models.generate_content(
    #    model=MODELO_CHAT,
    #    contents=prompt,
    #    config=types.GenerateContentConfig(
    #        system_instruction=INSTRUCCIONES_TUTOR,
    #        temperature=0.4,  # más bajo = respuestas más estables y menos inventadas
    #    ),
    #)
    #return r.text
    config = types.GenerateContentConfig(
        system_instruction=INSTRUCCIONES_TUTOR,
        temperature=0.4,
    )
    return generar(prompt, config)


# ---------------------------------------------------------------
# 5. INTERFAZ (Streamlit)
# ---------------------------------------------------------------
st.set_page_config(page_title="Tutor de programación", page_icon="💻")
st.title("💻 Tutor de programación")
st.caption("Sube tu material y pregunta. Te explico y te guío, pero no te hago la tarea.")

if not API_KEY:
    st.error("Falta la clave GEMINI_API_KEY. Créala en .env (mira .env.example).")
    st.stop()

# Barra lateral: subir material
with st.sidebar:
    st.header("📚 Tu material")
    subidos = st.file_uploader(
        "PDF, código o apuntes",
        type=["pdf", "py", "js", "java", "c", "cpp", "txt", "md"],
        accept_multiple_files=True,
    )
    obtener_coleccion()
    for archivo in subidos or []:
        if archivo.name not in st.session_state.indexados:
            with st.spinner(f"Procesando {archivo.name}..."):
                try:
                    n = indexar(archivo)
                    st.session_state.indexados.add(archivo.name)
                    st.success(f"{archivo.name}: {n} fragmentos")
                except Exception as e:
                    st.error(f"No pude procesar {archivo.name}: {e}")

    if st.session_state.indexados:
        st.write("Archivos activos:", ", ".join(sorted(st.session_state.indexados)))

# Historial del chat (se guarda en la sesión)
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

for m in st.session_state.mensajes:
    with st.chat_message(m["rol"]):
        st.markdown(m["texto"])

# Caja de texto del chat
pregunta = st.chat_input("¿Qué tema quieres entender?")
if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)

    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            try:
                respuesta = responder(pregunta, st.session_state.mensajes)
            except Exception as e:
                respuesta = (
                    "No pude obtener respuesta del modelo en este momento "
                    "(puede estar saturado). Intenta de nuevo en un minuto.\n\n"
                    f"Detalle: {e}"
                )
        st.markdown(respuesta)

    st.session_state.mensajes.append({"rol": "user", "texto": pregunta})
    st.session_state.mensajes.append({"rol": "assistant", "texto": respuesta})
