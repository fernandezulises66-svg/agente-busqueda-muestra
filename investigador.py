"""
SUBAGENTES - Un agente investigador por empresa, corriendo en paralelo.

Cada investigador:
  - es un Agent independiente, con SUS PROPIAS tools y SU PROPIO presupuesto
    (por eso se crean dentro de una función: cada uno tiene sus contadores);
  - devuelve un PerfilEmpresa (salida estructurada con output_type).

El paralelismo lo maneja el CÓDIGO (asyncio.gather), no el modelo: sabemos de
antemano qué empresas investigar, así que no hace falta que un LLM lo decida.
"""
import asyncio
import os

from agents import Agent, Runner, function_tool
from dotenv import load_dotenv

import herramientas
import traza
from modelos import PerfilEmpresa

load_dotenv()
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")

MAX_BUSQUEDAS = 3
MAX_LECTURAS = 3
MAX_TURNOS = 10
EN_PARALELO = 3   # cuántos investigadores a la vez (cuida los rate limits)

INSTRUCCIONES = """Investigás una empresa que publicó una oferta laboral, para que el candidato sepa dónde se está metiendo.

- Usá buscar_web y leer_pagina. Fuentes útiles: sitio oficial, LinkedIn de la empresa, Crunchbase, noticias, Glassdoor.
- Detectá si quien publica es una agencia de staffing/reclutamiento o una plataforma de empleo (p. ej. Jobgether) y, si se puede, quién es el cliente final.
- No inventes: si un dato no aparece en lo que leíste, poné "no encontrado".
- Alertas: solo hechos concretos con su fuente (reseñas negativas, despidos, quejas de pagos), no suposiciones.
- En fuentes, poné las URLs que realmente usaste.
- Si una tool responde "LÍMITE", respondé con lo que tengas."""


def _crear_investigador(empresa: str = "") -> Agent:
    uso = {"busquedas": 0, "lecturas": 0}

    @function_tool
    async def buscar_web(consulta: str) -> list[dict] | str:
        """Busca información general en la web.

        Args:
            consulta: Consulta corta, p. ej. 'Acme AI company' o 'Acme Glassdoor reviews'.
        """
        if uso["busquedas"] >= MAX_BUSQUEDAS:
            return "LÍMITE de búsquedas: respondé con lo que tenés."
        uso["busquedas"] += 1
        traza.registrar("investigador_busqueda", empresa=empresa, consulta=consulta)
        # to_thread: Tavily es bloqueante; así no frena a los otros investigadores
        return await asyncio.to_thread(herramientas.buscar_web, consulta, 5)

    @function_tool
    async def leer_pagina(url: str) -> str:
        """Lee el texto de una página web.

        Args:
            url: URL a leer (de un resultado de buscar_web).
        """
        if uso["lecturas"] >= MAX_LECTURAS:
            return "LÍMITE de lecturas: respondé con lo que tenés."
        uso["lecturas"] += 1
        traza.registrar("investigador_lectura", empresa=empresa, url=url)
        return await asyncio.to_thread(herramientas.leer_publicacion, url)

    return Agent(
        name="Investigador de empresa",
        model=MODELO,
        instructions=INSTRUCCIONES,
        tools=[buscar_web, leer_pagina],
        output_type=PerfilEmpresa,   # <- el subagente devuelve un objeto, no texto
    )


async def _investigar(empresa: str, puesto: str, url_oferta: str, semaforo: asyncio.Semaphore) -> PerfilEmpresa | None:
    async with semaforo:
        print(f"  🏢 investigando {empresa}...")
        traza.registrar("investigacion_inicio", empresa=empresa)
        try:
            r = await Runner.run(
                _crear_investigador(empresa),
                f"Empresa: {empresa}\nPuesto publicado: {puesto}\nURL de la oferta: {url_oferta}",
                max_turns=MAX_TURNOS,
            )
            print(f"     ✓ {empresa}")
            traza.registrar("investigacion_fin", empresa=empresa, perfil=r.final_output.model_dump())
            return r.final_output
        except Exception as e:  # incluye MaxTurnsExceeded: un investigador que falla no frena a los demás
            print(f"     ✗ {empresa}: {type(e).__name__}")
            traza.registrar("investigacion_fin", empresa=empresa, perfil=None, error=type(e).__name__)
            return None


async def investigar_empresas(items: list[tuple[str, str, str]]) -> dict[str, PerfilEmpresa | None]:
    """items: [(empresa, puesto, url_oferta)]. Devuelve {empresa: PerfilEmpresa | None}.
    Cada empresa se investiga una sola vez aunque tenga varias ofertas."""
    unicas = {}
    for empresa, puesto, url in items:
        unicas.setdefault(empresa.strip().lower(), (empresa, puesto, url))
    semaforo = asyncio.Semaphore(EN_PARALELO)
    perfiles = await asyncio.gather(*[_investigar(e, p, u, semaforo) for e, p, u in unicas.values()])
    return {e: perfil for (e, _, _), perfil in zip(unicas.values(), perfiles)}


def resumen_empresa(perfil: PerfilEmpresa | None) -> str:
    if perfil is None:
        return "no se pudo investigar"
    tamanio = perfil.tamanio if perfil.tamanio == "no encontrado" or "emplead" in perfil.tamanio.lower() else f"{perfil.tamanio} empleados"
    partes = [perfil.que_hace, tamanio, perfil.sede]
    if perfil.es_intermediario:
        partes.insert(0, f"INTERMEDIARIO (cliente: {perfil.cliente_final})")
    texto = " · ".join(p for p in partes if p and p != "no encontrado")
    if perfil.alertas:
        texto += " · ⚠ " + "; ".join(perfil.alertas)
    return texto


if __name__ == "__main__":
    # Prueba suelta: python investigador.py "Vertu Agent" "AI Automation Specialist"
    import sys
    empresa = sys.argv[1] if len(sys.argv) > 1 else "Sezzle"
    puesto = sys.argv[2] if len(sys.argv) > 2 else "Junior Software Engineer"
    res = asyncio.run(investigar_empresas([(empresa, puesto, "")]))
    perfil = res[empresa]
    print(perfil.model_dump_json(indent=2) if perfil else "sin resultado")
