"""
PASO 3 - Tools.

El modelo recibe la lista de tools y decide cuál pedir y con qué argumentos.
En este paso ejecutamos lo que pide UNA vez y mostramos el resultado,
pero NO se lo devolvemos al modelo: eso es cerrar el loop (paso 4).

Uso:
    python paso3.py
    python paso3.py "buscá roles de Forward Deployed Engineer remotos"
"""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from herramientas import FUNCIONES, TOOLS

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")

instrucciones = (
    "Buscás ofertas laborales para el candidato usando las tools disponibles. "
    "Armá consultas de búsqueda concretas según su perfil (roles, seniority, ubicación)."
)
perfil = (BASE / "datos" / "perfil.md").read_text(encoding="utf-8")
pedido = sys.argv[1] if len(sys.argv) > 1 else "Buscá ofertas actuales que encajen con mi perfil."

cliente = OpenAI()
respuesta = cliente.responses.create(
    model=MODELO,
    instructions=instrucciones,
    input=f"<perfil>\n{perfil}\n</perfil>\n\n{pedido}",
    tools=TOOLS,  # <- acá el modelo se entera de qué puede pedir
)

# La respuesta puede traer texto o pedidos de llamada a tools ("function_call")
llamadas = [item for item in respuesta.output if item.type == "function_call"]

if not llamadas:
    print("El modelo respondió sin usar tools:\n")
    print(respuesta.output_text)

for llamada in llamadas:
    args = json.loads(llamada.arguments)
    print(f"🔧 El modelo pidió: {llamada.name}({args})\n")

    resultado = FUNCIONES[llamada.name](**args)  # <- la ejecutamos NOSOTROS

    print("Resultado de la tool:")
    print(json.dumps(resultado, ensure_ascii=False, indent=2)[:3000])
    print("\n(El modelo todavía no ve este resultado: eso es el paso 4.)\n")
