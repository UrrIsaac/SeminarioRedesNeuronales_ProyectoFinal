# Proyecto Final Seminario de Redes Neuronales

Aquí están os pasos para iniciar : 

## 1. Conseguir tu clave de Google AI

1. Entra a **https://aistudio.google.com** con tu cuenta de Google.
2. Busca la opción **"Get API key"** (Obtener clave de API) en el menú lateral.
3. Pulsa **"Create API key"** y, si te lo pide, elige o crea un proyecto.
4. Copia la clave que aparece (es una cadena larga de letras y números).

Cada uno debe de tener su llave, por eso en el gitignore no subo el archivo .env

## 2. Configurar la clave

En la carpeta del proyecto crea un archivo llamado exactamente `.env` (con el punto al inicio y sin extensión). Pega esto dentro:

```
GEMINI_API_KEY=pega_tu_clave_aqui
MODELO_CHAT=gemini-3.8-flash
MODELO_RESPALDO=gemini-3.5-flash-lite
```

Reemplaza `pega_tu_clave_aqui` por tu clave, sin comillas ni espacios.

- `MODELO_CHAT` es el modelo principal y `MODELO_RESPALDO` se usa si el principal está saturado.
- Los nombres de modelos de Google cambian seguido. Si te sale un error `404 NOT_FOUND`, mira la sección de problemas más abajo.


## 3. Instalar las dependencias

Dentro de la carpeta del proyecto, crea un entorno virtual e instala las librerías.

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Sabrás que el entorno está activo porque aparece `(venv)` al inicio de la línea de la terminal.

## 4. Ejecutar la app

```
streamlit run app.py
```

Se abrirá una pestaña en el navegador (normalmente en http://localhost:8501). Si no se abre sola, copia esa dirección en el navegador.

Para cerrar la app, vuelve a la terminal y presiona `Ctrl + C`. La próxima vez que quieras usarla, solo necesitas activar el entorno (`venv\Scripts\activate` o `source venv/bin/activate`) y ejecutar `streamlit run app.py`.

## 5. Cómo probarla

1. En la barra lateral, sube un PDF de apuntes o un archivo de código (`.py`, `.c`, `.cpp`, `.java`, `.js`, `.txt`, `.md`).
2. Espera a que aparezca el mensaje verde con el número de fragmentos.
3. Escribe una pregunta, por ejemplo: *"¿Qué es BFS y cuándo lo uso?"*
4. Prueba también:
   - Una pregunta cuya respuesta **no** esté en tu material (debe avisarlo).
   - Pedirle directamente el código de una tarea (debe darte pistas, no la solución).

El material que subes solo vive durante la sesión: al cerrar o recargar la página se borra.

## 8. Problemas comunes

| Mensaje o síntoma | Qué hacer |
|---|---|
| `Falta la clave GEMINI_API_KEY` | El archivo `.env` no existe, está en otra carpeta o tiene mal el nombre. Debe estar junto a `app.py`. |
| `404 NOT_FOUND` / modelo no disponible | El nombre del modelo cambió. Ejecuta el script de abajo para ver los disponibles y actualiza `MODELO_CHAT` en `.env`. |
| `503 UNAVAILABLE` | El modelo está saturado. Espera un minuto; la app ya reintenta sola y usa el modelo de respaldo. |
| `429` / `RESOURCE_EXHAUSTED` | Se acabó el límite gratuito. Espera unos minutos o al día siguiente. |
| `ModuleNotFoundError` | No activaste el entorno virtual o no corriste `pip install -r requirements.txt`. |
| `'streamlit' is not recognized` | Igual que arriba: activa el entorno virtual primero. |
| Tarda en responder | Es normal unos segundos: busca en tu material y luego genera la respuesta. |
| El PDF no da fragmentos | Probablemente es un PDF escaneado (imagen). Esta versión no hace OCR; usa un PDF con texto seleccionable. |

**Ver qué modelos tiene disponibles tu cuenta:** ejecuta el archivo `modelos.py`.

Copia el nombre sin el prefijo `models/` en tu `.env`
