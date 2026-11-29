"""
PASO 6 (agente) - El agente busca y elige; la evaluación es una tool determinística.

- buscar_ofertas: igual que antes (con presupuesto).
- evaluar_publicacion: lee la URL, extrae con salida estructurada y calcula la prioridad en código.
  Guarda cada resultado en RESULTADOS.
- El reporte final lo arma el CÓDIGO desde RESULTADOS: no se pierden ofertas
  ni se "redondean" prioridades al redactar. Aunque el agente se pase de turnos,
  lo ya evaluado se muestra igual.

Uso:
    python paso6_agente.py
    python paso6_agente.py "buscá roles de Forward Deployed Engineer"
"""
import os
import sys
from datetime import datetime
from pathlib import Path

from agents import Agent, Runner, function_tool
from agents.exceptions import MaxTurnsExceeded
from dotenv import load_dotenv

import herramientas
from evaluador import evaluar_oferta, formatear

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")

MAX_TURNOS = 15
MAX_BUSQUEDAS = 6
MAX_EVALUACIONES = 8

uso = {"busquedas": 0, "evaluaciones": 0}
RESULTADOS: dict[str, tuple] = {}   # url -> (Evaluacion, Decision) o (None, motivo)


@function_tool
def buscar_ofertas(consulta: str, max_resultados: int) -> list[dict] | str:
    """Busca ofertas laborales publicadas en la web durante el último mes. Devuelve título, URL y resumen corto.

    Args:
        consulta: Consulta CORTA (3 a 7 palabras): rol + 'job'/'empleo' + ubicación o modalidad.
        max_resultados: Cantidad de resultados, de 1 a 10. Usá 5 si no hay motivo para otro valor.
    """
    if uso["busquedas"] >= MAX_BUSQUEDAS:
        return f"LÍMITE: ya hiciste {MAX_BUSQUEDAS} búsquedas."
    uso["busquedas"] += 1
    print(f"  🔎 buscar_ofertas({consulta!r})")
    return herramientas.buscar_ofertas(consulta, max_resultados)


@function_tool
def evaluar_publicacion(url: str) -> str:
    """Lee una publicación de empleo y la evalúa contra el perfil del candidato. Devuelve la prioridad (A/B/C/DESCARTAR) y el motivo.

    Args:
        url: URL de la publicación (de un resultado de buscar_ofertas).
    """
    if url in RESULTADOS:
        return "Ya evaluada: elegí otra URL."
    if not url.startswith(("http://", "https://")):
        return "ERROR: URL inválida."
    if uso["evaluaciones"] >= MAX_EVALUACIONES:
        return f"LÍMITE: ya evaluaste {MAX_EVALUACIONES} publicaciones."
    uso["evaluaciones"] += 1
    print(f"  📋 evaluar_publicacion({url[:90]})")

    texto = herramientas.leer_publicacion(url)
    if texto.startswith("No se pudo leer"):
        RESULTADOS[url] = (None, "no se pudo leer la página")
        return "No se pudo leer la página."

    ev, dec = evaluar_oferta(texto)
    RESULTADOS[url] = (ev, dec)
    print(f"     -> {dec.prioridad}: {ev.puesto} — {ev.empresa}")
    return f"PRIORIDAD {dec.prioridad}: {ev.puesto} — {ev.empresa}. {ev.motivo}"


def leer(ruta: str) -> str:
    return (BASE / ruta).read_text(encoding="utf-8")


def reporte() -> str:
    orden = {"A": 0, "B": 1, "C": 2}
    validas = sorted(
        [(u, ev, dec) for u, (ev, dec) in RESULTADOS.items() if ev and dec.prioridad in orden],
        key=lambda x: orden[x[2].prioridad],
    )
    partes = [f"# Ofertas encontradas ({datetime.now():%Y-%m-%d %H:%M})\n"]
    partes += [formatear(ev, dec, url) + "\n" for url, ev, dec in validas] or ["Ninguna oferta válida.\n"]
    partes.append("## Descartadas")
    for url, (ev, dec) in RESULTADOS.items():
        if ev is None:
            partes.append(f"- {url}: {dec}")
        elif dec.prioridad == "DESCARTAR":
            motivo = "; ".join(dec.deal_breakers or dec.explicacion[1:]) or ev.motivo
            partes.append(f"- {ev.puesto} — {ev.empresa}: {motivo}\n  {url}")
    return "\n".join(partes)


agente = Agent(
    name="Buscador de empleo v2",
    model=MODELO,
    instructions=leer("prompts/agente_v2.md"),
    tools=[buscar_ofertas, evaluar_publicacion],   # siguen siendo SOLO acciones de lectura
)

contexto = f"<perfil_y_preferencias>\n{leer('datos/perfil.md')}\n</perfil_y_preferencias>"
pedido = sys.argv[1] if len(sys.argv) > 1 else "Buscá ofertas actuales que encajen con mi perfil."

try:
    resultado = Runner.run_sync(agente, contexto + "\n\n" + pedido, max_turns=MAX_TURNOS)
    print(f"\n🤖 {resultado.final_output}")
except MaxTurnsExceeded:
    print(f"\n⛔ El agente superó {MAX_TURNOS} turnos. Muestro lo evaluado hasta ahora.")

texto = reporte()
print(f"\n({uso['busquedas']} búsquedas, {uso['evaluaciones']} evaluaciones)\n")
print(texto)
salida = BASE / "casos" / "salidas" / f"paso6_{datetime.now():%Y%m%d_%H%M}.md"
salida.write_text(texto, encoding="utf-8")
print(f"\n[guardado en {salida.relative_to(BASE)}]")
