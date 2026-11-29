"""
PASO 4 - Cerrar el loop (a mano, sin SDK).

El ciclo de un agente:
    1. Llamamos al modelo con la conversación + las tools.
    2. Si pide tools -> las ejecutamos y AGREGAMOS los resultados a la conversación.
    3. Volvemos a 1. El modelo ve los resultados y decide: otra búsqueda,
       leer otra página, o responder.
    4. Si responde sin pedir tools -> terminamos.

Uso:
    python paso4.py
    python paso4.py "buscá roles de Forward Deployed Engineer remotos"
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from herramientas import FUNCIONES, TOOLS

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")
MAX_TURNOS = 12  # freno de seguridad (en el paso 5 lo vemos en detalle)


def leer(ruta: str) -> str:
    return (BASE / ruta).read_text(encoding="utf-8")


# Instrucciones = procedimiento del agente + reglas de evaluación del paso 2
instrucciones = leer("prompts/agente.md") + "\n" + leer("prompts/instrucciones.md")

contexto = f"""<cv>
{leer("datos/cv.md")}
</cv>

<perfil_y_preferencias>
{leer("datos/perfil.md")}
</perfil_y_preferencias>"""

pedido = sys.argv[1] if len(sys.argv) > 1 else "Buscá ofertas actuales que encajen con mi perfil."

# La "conversación" es una lista que va creciendo en cada vuelta del loop
conversacion = [{"role": "user", "content": contexto + "\n\n" + pedido}]
cliente = OpenAI()

for turno in range(1, MAX_TURNOS + 1):
    # 1) Llamar al modelo con TODO lo acumulado
    respuesta = cliente.responses.create(
        model=MODELO,
        instructions=instrucciones,
        input=conversacion,
        tools=TOOLS,
    )
    # Guardamos lo que devolvió (incluye sus pedidos de tools) para el próximo turno
    conversacion += respuesta.output

    llamadas = [item for item in respuesta.output if item.type == "function_call"]

    # 4) Sin pedidos de tools = respuesta final
    if not llamadas:
        print(f"\n✅ Respuesta final (turno {turno}):\n")
        print(respuesta.output_text)
        break

    # 2) Ejecutar cada tool y devolver el resultado al modelo
    for llamada in llamadas:
        args = json.loads(llamada.arguments)
        print(f"[turno {turno}] 🔧 {llamada.name}({args})")
        try:
            resultado = FUNCIONES[llamada.name](**args)
        except Exception as e:  # si una tool falla, el modelo se entera y puede reintentar otra cosa
            resultado = f"ERROR al ejecutar {llamada.name}: {e}"

        conversacion.append({
            "type": "function_call_output",
            "call_id": llamada.call_id,  # así el modelo sabe a qué pedido corresponde
            "output": json.dumps(resultado, ensure_ascii=False),
        })
else:
    print(f"\n⛔ Se alcanzó el límite de {MAX_TURNOS} turnos sin respuesta final.")

# Guardar la salida para revisarla después
if respuesta.output_text:
    marca = datetime.now().strftime("%Y%m%d_%H%M")
    salida = BASE / "casos" / "salidas" / f"paso4_{marca}.md"
    salida.write_text(respuesta.output_text, encoding="utf-8")
    print(f"\n[guardado en {salida.relative_to(BASE)}]")
