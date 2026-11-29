"""
Agente buscador como FUNCIÓN reutilizable (misma lógica que paso6_agente.py,
pero sin variables globales: cada llamada tiene su propio estado y presupuesto).
"""
import os
import re

from agents import Agent, Runner, function_tool
from agents.exceptions import MaxTurnsExceeded
from dotenv import load_dotenv
from pathlib import Path

import herramientas
import traza
from dataclasses import asdict
from evaluador import evaluar_oferta

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")

MAX_TURNOS = 15
MAX_BUSQUEDAS = 6
MAX_EVALUACIONES = 8


def _guardar_texto(url: str, texto: str) -> None:
    carpeta = BASE / "casos" / "salidas" / "textos"
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = re.sub(r"[^a-zA-Z0-9]+", "_", url.split("//")[-1])[:120]
    (carpeta / f"{nombre}.txt").write_text(f"{url}\n{len(texto)} caracteres\n\n{texto}", encoding="utf-8")


def buscar(pedido: str | None = None) -> list[dict]:
    """Devuelve [{"url", "ev", "dec"}] o [{"url", "error"}] por cada publicación evaluada."""
    uso = {"busquedas": 0, "evaluaciones": 0}
    resultados: dict[str, dict] = {}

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
        res = herramientas.buscar_ofertas(consulta, max_resultados)
        traza.registrar("busqueda", consulta=consulta, resultados=[{"titulo": r["titulo"], "url": r["url"]} for r in res])
        return res

    @function_tool
    def evaluar_publicacion(url: str) -> str:
        """Lee una publicación de empleo y la evalúa contra el perfil del candidato. Devuelve la prioridad (A/B/C/DESCARTAR) y el motivo.

        Args:
            url: URL de la publicación (de un resultado de buscar_ofertas).
        """
        if url in resultados:
            return "Ya evaluada: elegí otra URL."
        if not url.startswith(("http://", "https://")):
            return "ERROR: URL inválida."
        if uso["evaluaciones"] >= MAX_EVALUACIONES:
            return f"LÍMITE: ya evaluaste {MAX_EVALUACIONES} publicaciones."
        uso["evaluaciones"] += 1
        print(f"  📋 evaluar_publicacion({url[:90]})")
        texto = herramientas.leer_publicacion(url)
        _guardar_texto(url, texto)   # para revisar después qué leyó realmente
        if texto.startswith("No se pudo leer"):
            traza.registrar("evaluacion", url=url, error="no se pudo leer la página")
            resultados[url] = {"url": url, "error": "no se pudo leer la página"}
            return "No se pudo leer la página."
        try:
            ev, dec = evaluar_oferta(texto)
        except Exception as e:   # una evaluación que falla no corta la búsqueda
            resultados[url] = {"url": url, "error": f"error al evaluar: {type(e).__name__}"}
            return "Error al evaluar esta publicación: elegí otra."
        resultados[url] = {"url": url, "ev": ev, "dec": dec}
        traza.registrar("evaluacion", url=url, caracteres=len(texto), ev=ev.model_dump(), dec=asdict(dec))
        print(f"     -> {dec.prioridad}: {ev.puesto} — {ev.empresa}")
        return f"PRIORIDAD {dec.prioridad}: {ev.puesto} — {ev.empresa}. {ev.motivo}"

    agente = Agent(
        name="Buscador de empleo",
        model=MODELO,
        instructions=(BASE / "prompts" / "agente_v2.md").read_text(encoding="utf-8"),
        tools=[buscar_ofertas, evaluar_publicacion],   # solo lectura
    )
    perfil = (BASE / os.getenv("DATOS_DIR", "datos") / "perfil.md").read_text(encoding="utf-8")
    entrada = f"<perfil_y_preferencias>\n{perfil}\n</perfil_y_preferencias>\n\n{pedido or 'Buscá ofertas actuales que encajen con mi perfil.'}"

    try:
        r = Runner.run_sync(agente, entrada, max_turns=MAX_TURNOS)
        print(f"\n🤖 {r.final_output}")
        traza.registrar("respuesta_agente", texto=r.final_output)
    except MaxTurnsExceeded:
        print(f"\n⛔ El agente superó {MAX_TURNOS} turnos. Sigo con lo evaluado hasta ahora.")

    print(f"({uso['busquedas']} búsquedas, {uso['evaluaciones']} evaluaciones)")
    return list(resultados.values())
