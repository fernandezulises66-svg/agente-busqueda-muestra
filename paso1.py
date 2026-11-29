"""
PASO 1 - Una sola llamada al modelo.

Objetivo: probar si el modelo resuelve la parte central del problema
(comparar una oferta con tu CV) ANTES de agregar tools, loop, etc.

Todavía mezclamos todo en un único prompt a propósito: en el paso 2
vamos a separar instrucciones (cómo trabajar) de contexto (quién sos).

Uso:
    python paso1.py                                  # usa la oferta de Loop3
    python paso1.py ofertas/otra_oferta.txt          # cualquier otra
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # lee OPENAI_API_KEY y OPENAI_MODEL del archivo .env

BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")

# 1) Cargar los dos insumos: tu CV y la oferta
cv = (BASE / "datos" / "cv.md").read_text(encoding="utf-8")
ruta_oferta = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "ofertas" / "loop3_data_platform.txt"
oferta = ruta_oferta.read_text(encoding="utf-8")

# 2) Armar el prompt: todo junto en un solo mensaje de usuario
prompt = f"""Este es mi CV:

<cv>
{cv}
</cv>

Esta es una oferta laboral:

<oferta>
{oferta}
</oferta>

Compará los requisitos de la oferta con mi experiencia y explicame si encajo."""

# 3) Una única llamada al modelo (Responses API de OpenAI)
cliente = OpenAI()  # toma la key de la variable de entorno OPENAI_API_KEY
respuesta = cliente.responses.create(model=MODELO, input=prompt)

# 4) Mostrar el resultado
print(f"Modelo: {MODELO} | Oferta: {ruta_oferta.name}\n")
print(respuesta.output_text)
