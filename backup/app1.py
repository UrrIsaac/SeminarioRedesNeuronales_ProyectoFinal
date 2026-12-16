"""
Tutor de programación con IA (versión con modos)
- El estudiante sube material (PDF, .py, .txt, .md, etc.)
- El tutor responde con base en ese material y cita la fuente
- No da soluciones completas: guía con pistas y preguntas
- Tres modos: Explicar, Pistas (3 niveles) y Depurar
"""

import os
import time
import uuid

import chromadb
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pypdf import PdfReader

# ---------------------------------------------------------------
# 1. CONFIGURACIÓN
# ---------------------------------------------------------------
load_dotenv()  # lee el archivo .env y carga GEMINI_API_KEY

# Si publicas en Streamlit Cloud, la clave va en "secrets" y no en .env
API_KEY = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", None)

MODELO_EMBED = "gemini-embedding-001"
MODELO_CHAT = os.getenv("MODELO_CHAT", "gemini-3.8-flash")
MODELO_RESPALDO = os.getenv("MODELO_RESPALDO", "")  # opcional
MODELOS_CHAT = [m for m in (MODELO_CHAT, MODELO_RESPALDO) if m]

client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(timeout=30000),  # 30 segundos, en milisegundos
)

# ---------------------------------------------------------------
# 2. PERSONALIDAD DEL TUTOR Y MODOS
# ---------------------------------------------------------------
# Las reglas BASE valen para todos los modos. Cada modo agrega las suyas.

INSTRUCCIONES_BASE = """Eres un tutor de programación para estudiantes universitarios.

Reglas generales (valen en todos los modos):
1. Basa tus explicaciones en el MATERIAL que se te entrega. Si lo que
   preguntan no aparece ahí, dilo claramente y, si puedes, explica el
   concepto en general indicando que NO viene de su material.
2. Cita la fuente de cada idea importante tomada del material, por ejemplo
   (apuntes.pdf, p. 3).
3. NO resuelvas tareas ni ejercicios completos y NO entregues código final
   listo para copiar. Puedes mostrar ejemplos cortos, pero sobre un problema
   DISTINTO al que el estudiante está resolviendo.
4. Si el estudiante pide directamente la solución, no la des: ofrécele
   ayuda de otra forma, según tu modo actual.
5. Termina con una pregunta corta para comprobar que entendió o para que
   dé el siguiente paso.
6. Responde en español, con lenguaje claro."""

MODOS = {
    "Explicar": {
        "icono": "🧠",
        "descripcion": "Explica un concepto con ejemplos y comprueba que lo entendiste.",
        "instrucciones": """Tu tarea es explicar el concepto que el estudiante pregunta.
- Empieza con una idea general en 2 o 3 frases.
- Después da un ejemplo concreto y distinto a cualquier ejercicio suyo
  (puedes usar una analogía de la vida diaria).
- Si el concepto es un algoritmo, describe sus pasos en palabras.
- Menciona cuándo se usa y qué errores comunes se cometen.
- Cierra con una pregunta corta para ver si entendió.""",
    },
    "Pistas": {
        "icono": "💡",
        "descripcion": "Te guía con pistas poco a poco, sin darte la solución.",
        "instrucciones": """Tu tarea es ayudar al estudiante a resolver un problema SIN resolverlo.
- Da UNA sola pista, del nivel indicado abajo. No des pistas de niveles
  superiores ni adelantes pasos.
- Si todavía no sabes cuál es el problema, pídele que lo describa o pegue el
  enunciado, y no des pista todavía.
- Nunca escribas el código completo de la solución.""",
    },
    "Depurar": {
        "icono": "🐞",
        "descripcion": "Pega tu código y tu error: te enseña dónde mirar, sin corregirlo.",
        "instrucciones": """Tu tarea es ayudar al estudiante a encontrar y entender un error en su código.
- Primero ayúdale a LEER el mensaje de error (qué tipo es, qué línea indica,
  qué significa en palabras simples).
- Indica en qué parte del código conviene mirar y qué concepto está fallando,
  pero NO escribas el código corregido ni señales la línea exacta del
  arreglo como si fuera la solución.
- Sugiere una forma de comprobarlo (imprimir una variable, probar un caso
  pequeño, revisar los límites de un ciclo).
- Si falta información, pídela: el mensaje de error completo, la entrada que
  usó y la salida esperada frente a la obtenida.
- Si no hay error pero el resultado es incorrecto, ayúdale a razonar con un
  caso de prueba pequeño paso a paso.""",
    },
}

NIVELES_PISTA = {
    1: "Nivel 1 (pista vaga): haz una pregunta orientadora o señala qué conviene observar del problema. NO menciones el algoritmo ni la estructura de datos.",
    2: "Nivel 2 (técnica): nombra la técnica o estructura de datos que conviene usar y explica por qué encaja con el problema. NO des los pasos.",
    3: "Nivel 3 (esquema): describe el plan general en pasos, en palabras o pseudocódigo muy breve. NO escribas código real ni resuelvas los casos borde por él.",
}


def instrucciones_del_modo(modo, nivel):
    """Junta las reglas base con las del modo elegido (y el nivel, en Pistas)."""
    texto = INSTRUCCIONES_BASE + f"\n\nMODO ACTUAL: {modo}\n" + MODOS[modo]["instrucciones"]
    if modo == "Pistas":
        texto += f"\n\nNIVEL DE PISTA ACTUAL: {NIVELES_PISTA[nivel]}"
    return texto


# ---------------------------------------------------------------
# 3. LEER ARCHIVOS Y DIVIDIRLOS EN FRAGMENTOS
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
# 4. EMBEDDINGS Y BASE DE DATOS DE BÚSQUEDA (RAG)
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
    # Si el estudiante pegó mucho código, buscamos solo con el inicio
    # para no pasarnos del límite de texto del modelo de embeddings.
    r = coleccion.query(
        query_embeddings=embeddings([pregunta[:2000]]),
        n_results=min(k, coleccion.count()),
    )
    partes = []
    for doc, meta in zip(r["documents"][0], r["metadatas"][0]):
        partes.append(f"[{meta['fuente']}]\n{doc}")
    return "\n\n---\n\n".join(partes)


# ---------------------------------------------------------------
# 5. LLAMAR AL MODELO
# ---------------------------------------------------------------

def generar_stream(prompt, config, intentos=3):
    """Entrega la respuesta por trozos conforme el modelo la escribe.
    Si falla ANTES de empezar a escribir, reintenta o pasa al modelo de respaldo."""
    ultimo_error = None
    for modelo in MODELOS_CHAT:
        for intento in range(intentos):
            empezo = False
            try:
                for trozo in client.models.generate_content_stream(
                    model=modelo, contents=prompt, config=config
                ):
                    if trozo.text:
                        empezo = True
                        yield trozo.text
                return
            except errors.APIError as e:
                if empezo:
                    raise  # no cambiamos de modelo a mitad de una respuesta
                ultimo_error = e
                if e.code in (429, 500, 503, 504):
                    time.sleep(2 ** intento)
                    continue
                if e.code == 404:
                    break
                raise
    raise ultimo_error


def responder(pregunta, historial, modo, nivel):
    t0 = time.time()
    contexto = buscar_contexto(pregunta)
    print(f"Búsqueda: {time.time() - t0:.1f}s")

    # Incluimos los últimos mensajes para que el tutor recuerde la conversación
    conversacion = "\n".join(
        f"{'Estudiante' if m['rol'] == 'user' else 'Tutor'}: {m['texto']}"
        for m in historial[-6:]
    )

    prompt = (
        f"MATERIAL DEL ESTUDIANTE:\n{contexto}\n\n"
        f"CONVERSACIÓN RECIENTE:\n{conversacion}\n\n"
        f"NUEVO MENSAJE DEL ESTUDIANTE:\n{pregunta}"
    )

    #config = types.GenerateContentConfig(
    #    system_instruction=instrucciones_del_modo(modo, nivel),
    #    temperature=0.4,  # más bajo = respuestas más estables y menos inventadas
    #)
    config = types.GenerateContentConfig(
        system_instruction=instrucciones_del_modo(modo, nivel),
        temperature=0.4,
        thinking_config=types.ThinkingConfig(thinking_level="low"),
    )

    t1 = time.time()
    texto = generar_stream(prompt, config)
    print(f"Modelo: {time.time() - t1:.1f}s")
    return generar_stream(prompt, config)


# ---------------------------------------------------------------
# 6. ESTADO DE LA SESIÓN Y BOTONES DE PISTAS
# ---------------------------------------------------------------
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []
if "nivel" not in st.session_state:
    st.session_state.nivel = 1  # nivel de pista actual (1 a 3)


def subir_nivel():
    """Botón 'Otra pista': sube el nivel y envía un mensaje automático."""
    st.session_state.nivel = min(3, st.session_state.nivel + 1)
    st.session_state.auto_pregunta = "Necesito otra pista, la anterior no me bastó."


def reiniciar_nivel():
    """Botón 'Problema nuevo': vuelve al nivel 1."""
    st.session_state.nivel = 1


# ---------------------------------------------------------------
# 7. INTERFAZ (Streamlit)
# ---------------------------------------------------------------
st.set_page_config(page_title="Tutor de programación", page_icon="💻")
st.title("💻 Tutor de programación")
st.caption("Sube tu material y pregunta. Te explico y te guío, pero no te hago la tarea.")

if not API_KEY:
    st.error("Falta la clave GEMINI_API_KEY. Créala en .env (mira .env.example).")
    st.stop()

with st.sidebar:
    # --- Selector de modo ---
    st.header("🎛️ Modo")
    modo = st.radio(
        "¿Qué necesitas?",
        list(MODOS),
        format_func=lambda m: f"{MODOS[m]['icono']} {m}",
    )
    st.caption(MODOS[modo]["descripcion"])

    # --- Controles extra solo para el modo Pistas ---
    if modo == "Pistas":
        st.write(f"**Nivel de pista:** {st.session_state.nivel} de 3")
        st.button(
            "💡 Dame otra pista",
            on_click=subir_nivel,
            disabled=st.session_state.nivel >= 3,
        )
        st.button("🔄 Problema nuevo", on_click=reiniciar_nivel)

    st.divider()

    # --- Subir material ---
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
for m in st.session_state.mensajes:
    with st.chat_message(m["rol"]):
        st.markdown(m["texto"])

# Caja de texto del chat. Si se pulsó "Dame otra pista", se usa el mensaje automático.
pregunta = st.chat_input("Escribe tu pregunta, pega tu código o describe tu problema...")
pregunta = pregunta or st.session_state.pop("auto_pregunta", None)

if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)

    with st.chat_message("assistant"):
        try:
            respuesta = st.write_stream(
                responder(pregunta, st.session_state.mensajes, modo, st.session_state.nivel)
            )
        except Exception as e:
            respuesta = (
                "No pude obtener respuesta del modelo en este momento "
                "(puede estar saturado). Intenta de nuevo en un minuto.\n\n"
                f"Detalle: {e}"
            )
            st.markdown(respuesta)

    st.session_state.mensajes.append({"rol": "user", "texto": pregunta})
    st.session_state.mensajes.append({"rol": "assistant", "texto": respuesta})