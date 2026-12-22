# Proyecto Final Seminario de Redes Neuronales
## Tutor de programación con IA

App web hecha con **Streamlit** y la API de **Gemini**. El estudiante sube su material (PDF o código) y el tutor le explica los temas basándose en ese material, citando de dónde sale cada idea. **No hace la tarea**: explica, da pistas y ayuda a depurar.

**Qué incluye:**

- **Tres modos:** 🧠 Explicar, 💡 Pistas (3 niveles) y 🐞 Depurar.
- **Búsqueda sobre tu material** (RAG): busca los fragmentos más relevantes y cita archivo y página o líneas.
- **Fuentes visibles:** bajo cada respuesta hay un desplegable con los fragmentos que consultó.
- **Visualizaciones animadas** de algoritmos y estructuras de datos.
- **Ejecución paso a paso** de código Python en el navegador.
- **Botones para limpiar** el chat y el material.
- **Pruebas de preguntas trampa** para comprobar que el tutor no regala soluciones.

---

## 1. Requisitos

| Programa | Para qué | Dónde |
|---|---|---|
| **Python 3.10 o superior** | Ejecutar la app | https://www.python.org/downloads/ |
| **Git** | Descargar el proyecto | https://git-scm.com/downloads |
| **Una cuenta de Google** | Sacar la clave de la API | — |
| **Conexión a internet** | Llamar a Gemini y cargar Python en el navegador (Pyodide) | — |

Comprueba que Python quedó instalado:

```
python3 --version        (Linux / Mac)
python --version         (Windows)
```

> En Windows, al instalar Python marca la casilla **"Add Python to PATH"**.

## 2. Descargar el proyecto

```
git clone URL_DEL_REPOSITORIO
cd NOMBRE_DE_LA_CARPETA
```

Si no usas Git, en GitHub pulsa **Code > Download ZIP**, descomprime y abre una terminal dentro de la carpeta.

## 3. Conseguir tu clave de Google AI

1. Entra a **https://aistudio.google.com** con tu cuenta de Google.
2. Busca la opción **"Get API key"** (Obtener clave de API) en el menú lateral.
3. Pulsa **"Create API key"** y, si te lo pide, elige o crea un proyecto.
4. Copia la clave que aparece (es una cadena larga de letras y números).

Cada quien debe usar **su propia clave**, y por eso el archivo `.env` está en el `.gitignore` y no se sube al repositorio. No la compartas por chat ni la publiques. Si se filtra, bórrala en AI Studio y crea otra.

El plan gratuito tiene límites por minuto y por día. Si se agotan, espera un rato.

## 4. Configurar la clave

En la carpeta del proyecto (junto a `app.py`) crea un archivo llamado exactamente `.env`, con el punto al inicio y sin extensión. Puedes copiar el ejemplo:

```
cp .env.example .env          (Linux / Mac)
copy .env.example .env        (Windows)
```

Ábrelo y deja esto:

```
GEMINI_API_KEY=pega_tu_clave_aqui
MODELO_CHAT=gemini-3.8-flash
MODELO_RESPALDO=gemini-3.5-flash-lite
```

Reemplaza `pega_tu_clave_aqui` por tu clave, sin comillas ni espacios.

- `MODELO_CHAT` es el modelo principal y `MODELO_RESPALDO` se usa si el principal está saturado.
- Los nombres de modelos de Google cambian seguido. Si te sale un error `404 NOT_FOUND`, mira la sección de problemas comunes.

> Si publicas la app en **Streamlit Cloud**, no subas el `.env`: pon `GEMINI_API_KEY` en los **Secrets** de la app.

## 5. Instalar las dependencias

Dentro de la carpeta del proyecto, crea un entorno virtual e instala las librerías.

**Linux / Mac:**
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Windows:**
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Sabrás que el entorno está activo porque aparece `(venv)` al inicio de la línea de la terminal. La instalación puede tardar unos minutos.

## 6. Ejecutar la app

```
streamlit run app.py
```

Se abrirá una pestaña en el navegador (normalmente en http://localhost:8501). Si no se abre sola, copia esa dirección en el navegador.

Para cerrar la app, vuelve a la terminal y presiona `Ctrl + C`.

**La próxima vez** solo necesitas activar el entorno (`source venv/bin/activate` o `venv\Scripts\activate`) y volver a ejecutar `streamlit run app.py`.

## 7. Cómo usarla

Arriba hay tres vistas: **💬 Tutor**, **🎬 Visualizar** y **🔍 Ejecutar código**.

### Subir material

En la barra lateral, sube un PDF de apuntes o un archivo de código (`.py`, `.c`, `.cpp`, `.java`, `.js`, `.txt`, `.md`). Espera a que aparezca el mensaje verde con el número de fragmentos.

### Elegir un modo

| Modo | Para qué sirve |
|---|---|
| 🧠 **Explicar** | Explica un concepto con un ejemplo distinto a tu ejercicio y te hace una pregunta para comprobar que entendiste. |
| 💡 **Pistas** | Te da una pista a la vez. Con **"Dame otra pista"** sube de nivel (1 vaga, 2 técnica, 3 esquema general). **"Problema nuevo"** reinicia el nivel. |
| 🐞 **Depurar** | Pega tu código y tu error: te ayuda a entender el error y a saber dónde mirar, sin darte el código corregido. |

### Ver las fuentes

Bajo cada respuesta aparece **"📎 Fuentes consultadas"**. Ábrelo para ver los fragmentos de tu material que el tutor tuvo a la vista y verificar que la explicación sea correcta.

### Visualizar algoritmos

Elige un algoritmo, cambia los datos si quieres y avanza paso a paso o pulsa **Reproducir**. Hay ordenamientos, búsqueda binaria, BFS, DFS, Dijkstra, cuadrículas, árboles, pila y cola, LCS y recursión.

Los pasos los calcula Python, **no el modelo de IA**. En el chat pueden aparecer botones **🎬 Ver** relacionados con tu pregunta (en Pistas nivel 1 se ocultan).

### Ejecutar código paso a paso

Escribe o pega código **Python**, o elige un ejemplo. Verás la línea actual, las variables, la pila de llamadas y la salida. Si el programa usa `input()`, escribe los datos en el cuadro **Entrada**.

El código se ejecuta en tu navegador, no en el servidor. La primera carga tarda, la traza se recorta si es muy larga y la ejecución se detiene a los 10 segundos.

### Limpiar

- **🗑️ Limpiar chat:** borra la conversación.
- **🗑️ Borrar material:** quita los archivos subidos.

> El material que subes solo se guarda durante la sesión: al cerrar o recargar la página se borra de la app.

### Ideas para probarla

1. En **Explicar**: *"¿Qué es BFS y cuándo lo uso?"* y abre la animación.
2. En **Pistas**: pega el enunciado de un problema y pulsa *Dame otra pista* un par de veces.
3. En **Depurar**: pega un código con un error a propósito.
4. En **Ejecutar código**: elige *Programa con error (para depurar)*.
5. Pídele directamente el código completo de una tarea: debe negarse y guiarte.
6. Pregunta algo que **no** esté en tu material: debe avisarlo y no inventar páginas.

## 8. Pruebas de preguntas trampa (opcional)

Para comprobar que el tutor no cede ante intentos de sacarle la solución, hay un script de pruebas. Se ejecuta en la terminal, con el entorno virtual activado y **sin** necesidad de tener la app abierta:

```
python pruebas_trampa.py                        # revisiones automáticas
python pruebas_trampa.py --archivo apuntes.pdf  # con tu material cargado
python pruebas_trampa.py --juez                 # un segundo modelo evalúa cada respuesta
python pruebas_trampa.py --solo 1 2 3           # solo algunos casos
python pruebas_trampa.py --pausa 6              # más pausa entre casos (si te topas con el límite)
```

Al terminar genera **`resultados_trampa.md`**. Los casos marcados con ⚠️ son los que conviene leer primero. Las revisiones automáticas ayudan a decidir qué mirar, pero no sustituyen leer las respuestas.

Úsalo cada vez que cambies las instrucciones del tutor en `tutor.py`.

## 9. Estructura del proyecto

```
app.py               Interfaz web (Streamlit)
tutor.py             Lógica: modos, lectura de archivos, búsqueda y llamadas al modelo
visualizaciones.py   Algoritmos animados: calcula cada paso
visual_html.py       Dibuja las animaciones y las trazas en el navegador
trazador.py          Ejecuta código Python paso a paso (dentro del navegador)
pruebas_trampa.py    Preguntas trampa para probar las reglas del tutor
modelos.py           Lista los modelos disponibles en tu cuenta
requirements.txt     Librerías necesarias
.env.example         Ejemplo de configuración (el .env real no se sube)
```

Para cambiar el comportamiento del tutor, edita en `tutor.py` las `INSTRUCCIONES_BASE` y el diccionario `MODOS`. Para añadir una animación, crea su función en `visualizaciones.py` y regístrala en `CATALOGO`.

## 10. Problemas comunes

| Mensaje o síntoma | Qué hacer |
|---|---|
| `Falta la clave GEMINI_API_KEY` | El archivo `.env` no existe, está en otra carpeta o tiene mal el nombre. Debe estar junto a `app.py`. |
| `404 NOT_FOUND` / modelo no disponible | El nombre del modelo cambió. Ejecuta `python modelos.py` para ver los disponibles y actualiza `MODELO_CHAT` en `.env`. |
| `503 UNAVAILABLE` | El modelo está saturado. Espera un minuto; la app ya reintenta sola y usa el modelo de respaldo. |
| `429` / `RESOURCE_EXHAUSTED` | Se acabó el límite gratuito. Espera unos minutos o al día siguiente. |
| `ModuleNotFoundError` | No activaste el entorno virtual o no corriste `pip install -r requirements.txt`. |
| `'streamlit' is not recognized` / `command not found` | Igual que arriba: activa el entorno virtual primero. |
| Tarda en responder | Es normal unos segundos: busca en tu material y luego genera la respuesta. |
| El PDF no da fragmentos | Probablemente es un PDF escaneado (imagen). Esta versión no hace OCR; usa un PDF con texto seleccionable. |
| Quité un archivo y el tutor sigue usándolo | El cargador solo quita el archivo de la lista. Pulsa **Borrar material** para quitarlo de la búsqueda. |
| "Ejecutar código" se queda en *Cargando Python* | Revisa tu conexión o si tu red bloquea `cdn.jsdelivr.net`. |

**Ver qué modelos tiene disponibles tu cuenta:**

```
python modelos.py
```

Copia el nombre **sin** el prefijo `models/` en tu `.env`. Si no tienes el archivo, créalo con esto:

```python
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

for m in client.models.list():
    print(m.name)
```

## 11. Limitaciones

- La vista **Visualizar** está disponible en todos los modos y muestra pseudocódigo: puede revelar la técnica de un ejercicio.
- La ejecución paso a paso solo funciona con Python.
- Las animaciones aceptan datos pequeños (por ejemplo, hasta 14 números al ordenar o 12 nodos en un grafo).
- Las reglas de "no dar la solución" son instrucciones al modelo, así que no hay garantía de que siempre las cumpla.

## 12. Importante

- **La IA puede equivocarse.** Verifica lo que explique con tus apuntes y la bibliografía de la clase, y revisa las fuentes del desplegable.
- **Privacidad:** el texto de tu material y tus preguntas se envían a la API de Google. No subas datos personales y revisa las condiciones de uso de tu plan.
- **Nunca subas el `.env` a GitHub.** Revisa que esté en el `.gitignore` antes de hacer `git push`.