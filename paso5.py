"""
PASO 5 - Agents SDK + límites.

Lo mismo que paso4.py, pero el loop lo maneja el SDK (Runner) y los límites
están en CÓDIGO, no en el prompt (el modelo puede ignorar un prompt; no puede
ignorar un if):
    - max_turns: cantidad máxima de vueltas del loop.
    - presupuesto por tool: máximo de búsquedas y de lecturas por ejecución.
    - acciones disponibles: SOLO buscar y leer. No existe ninguna tool para
      postularse, mandar mails o subir el CV: el agente no puede hacerlo aunque quiera.

Uso:
    python paso5.py
    python paso5.py "buscá roles de Forward Deployed Engineer remotos"
"""
import os
import sys
from datetime import datetime
from pathlib import Path

from agents import Agent, Runner, function_tool
from agents.exceptions import MaxTurnsExceeded
from dotenv import load_dotenv

import herramientas

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")

MAX_TURNOS = 10
MAX_BUSQUEDAS = 6
MAX_LECTURAS = 8
uso = {"busquedas": 0, "lecturas": 0}


# El decorador @function_tool arma el schema solo, a partir de los type hints y el docstring.
@function_tool
def buscar_ofertas(consulta: str, max_resultados: int) -> list[dict] | str:
    """Busca ofertas laborales publicadas en la web durante el último mes.
    Devuelve título, URL y un resumen corto (incompleto: leé la oferta antes de evaluarla).

    Args:
        consulta: Consulta CORTA (3 a 7 palabras): rol + 'job'/'empleo' + ubicación o modalidad. No listes el stack del candidato.
        max_resultados: Cantidad de resultados, de 1 a 10. Usá 5 si no hay motivo para otro valor.
    """
    if uso["busquedas"] >= MAX_BUSQUEDAS:
        return f"LÍMITE: ya hiciste {MAX_BUSQUEDAS} búsquedas. Respondé con lo que tenés."
    uso["busquedas"] += 1
    print(f"  🔎 buscar_ofertas({consulta!r})")
    return herramientas.buscar_ofertas(consulta, max_resultados)


@function_tool
def leer_publicacion(url: str) -> str:
    """Lee el texto completo de una publicación de empleo a partir de su URL.

    Args:
        url: URL de la publicación (de un resultado de buscar_ofertas).
    """
    if not url.startswith(("http://", "https://")):
        return "ERROR: la URL tiene que empezar con http:// o https://"
    if uso["lecturas"] >= MAX_LECTURAS:
        return f"LÍMITE: ya leíste {MAX_LECTURAS} publicaciones. Respondé con lo que tenés."
    uso["lecturas"] += 1
    print(f"  📄 leer_publicacion({url[:90]})")
    return herramientas.leer_publicacion(url)


def leer(ruta: str) -> str:
    return (BASE / ruta).read_text(encoding="utf-8")


agente = Agent(
    name="Buscador de empleo",
    model=MODELO,
    instructions=leer("prompts/agente.md") + "\n" + leer("prompts/instrucciones.md"),
    tools=[buscar_ofertas, leer_publicacion],  # <- estas son TODAS las acciones posibles
)

contexto = f"""<cv>
{leer("datos/cv.md")}
</cv>

<perfil_y_preferencias>
{leer("datos/perfil.md")}
</perfil_y_preferencias>"""

pedido = sys.argv[1] if len(sys.argv) > 1 else "Buscá ofertas actuales que encajen con mi perfil."

try:
    resultado = Runner.run_sync(agente, contexto + "\n\n" + pedido, max_turns=MAX_TURNOS)
except MaxTurnsExceeded:
    print(f"\n⛔ El agente superó {MAX_TURNOS} turnos sin responder.")
    sys.exit(1)

print(f"\n✅ Respuesta final ({uso['busquedas']} búsquedas, {uso['lecturas']} lecturas):\n")
print(resultado.final_output)

marca = datetime.now().strftime("%Y%m%d_%H%M")
salida = BASE / "casos" / "salidas" / f"paso5_{marca}.md"
salida.write_text(resultado.final_output, encoding="utf-8")
print(f"\n[guardado en {salida.relative_to(BASE)}]")
