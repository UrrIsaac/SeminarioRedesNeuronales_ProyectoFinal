import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("1) Probando embeddings...")
r = client.models.embed_content(model="gemini-embedding-001", contents=["hola"])
print("   OK, tamaño del vector:", len(r.embeddings[0].values))

print("2) Probando chat...")
#r = client.models.generate_content(model="gemini-2.5-flash", contents="Di hola")
r = client.models.generate_content(model="gemini-3.8-flash", contents="Di hola")
print("   OK:", r.text)