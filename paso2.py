"""
PASO 2 - Separar instrucciones y contexto.

- instrucciones (prompts/instrucciones.md): CÓMO trabajar. Van en el parámetro
  `instructions` de la API, que el modelo trata con más prioridad que el input.
- contexto (datos/cv.md + datos/perfil.md): QUÉ necesita saber de vos.
- tarea (la oferta): lo que cambia en cada ejecución.

Uso:
    python paso2.py                              # oferta de Loop3
    python paso2.py ofertas/otra_oferta.txt
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")


def leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


# 1) Instrucciones: reglas fijas, no dependen de quién sos ni de la oferta
instrucciones = leer(BASE / "prompts" / "instrucciones.md")

# 2) Contexto: tu información (cambia poco)
contexto = f"""<cv>
{leer(BASE / "datos" / "cv.md")}
</cv>

<perfil_y_preferencias>
{leer(BASE / "datos" / "perfil.md")}
</perfil_y_preferencias>"""

# 3) Tarea: la oferta concreta (cambia en cada ejecución)
ruta_oferta = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "ofertas" / "loop3_data_platform.txt"
tarea = f"""<oferta>
{leer(ruta_oferta)}
</oferta>

Evaluá si esta oferta encaja con mi perfil."""

cliente = OpenAI()
respuesta = cliente.responses.create(
    model=MODELO,
    instructions=instrucciones,        # <- CÓMO trabajar
    input=contexto + "\n\n" + tarea,   # <- QUÉ saber + QUÉ hacer
)

print(f"Modelo: {MODELO} | Oferta: {ruta_oferta.name}\n")
print(respuesta.output_text)

# Guardamos la salida para comparar entre versiones
salida = BASE / "casos" / "salidas" / f"paso2_{ruta_oferta.stem}.md"
salida.write_text(respuesta.output_text, encoding="utf-8")
print(f"\n[guardado en {salida.relative_to(BASE)}]")
