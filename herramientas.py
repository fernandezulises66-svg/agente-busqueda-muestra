"""
Tools del agente: funciones Python comunes + su descripción para el modelo.

El modelo NUNCA ejecuta código: solo ve el nombre, la descripción y los
parámetros (el "schema") y decide si pedir una llamada. Nosotros la ejecutamos.

Probar las funciones sin modelo:
    python herramientas.py
"""
import os
import re

from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()
_tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

MAX_CARACTERES = 12000  # recorta publicaciones largas para no gastar tokens (después de limpiar)

# Resultados que NO son ofertas: perfiles de personas, fichas de empresas, redes sociales.
# Esto lo decide el CÓDIGO, no el modelo: es una regla fija y barata.
URLS_DESCARTADAS = [
    "tavily.com/knowledge",   # fichas de empresas de Tavily
    "linkedin.com/in/",       # perfiles de personas
    "facebook.com", "instagram.com", "x.com/", "twitter.com",
    "/blog",                  # artículos
]


def _es_oferta_posible(url: str) -> bool:
    u = url.lower()
    if any(patron in u for patron in URLS_DESCARTADAS):
        return False
    if "linkedin.com/jobs/" in u and "/view/" not in u:  # listados de búsqueda, no una oferta
        return False
    return True


# ---------- 1) Las funciones ----------

def buscar_ofertas(consulta: str, max_resultados: int) -> list[dict]:
    """Busca en la web y devuelve una lista corta de resultados."""
    max_resultados = max(1, min(max_resultados, 10))
    r = _tavily.search(
        query=consulta,
        max_results=max_resultados * 2,  # pedimos de más porque después filtramos
        time_range="month",   # solo resultados del último mes: queremos ofertas actuales
    )
    resultados = [
        {"titulo": x["title"], "url": x["url"], "resumen": x["content"][:400]}
        for x in r.get("results", [])
        if _es_oferta_posible(x["url"])
    ]
    return resultados[:max_resultados]


def buscar_web(consulta: str, max_resultados: int = 5) -> list[dict]:
    """Búsqueda general (para investigar empresas): sin filtro de fecha ni de URLs."""
    r = _tavily.search(query=consulta, max_results=max(1, min(max_resultados, 10)))
    return [
        {"titulo": x["title"], "url": x["url"], "resumen": x["content"][:500]}
        for x in r.get("results", [])
    ]


def limpiar_texto(texto: str) -> str:
    """Saca ruido de las páginas (imágenes y URLs de links en markdown, líneas vacías repetidas).
    En LinkedIn ese ruido ocupaba miles de caracteres y empujaba los requisitos fuera del recorte."""
    texto = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", texto)          # imágenes ![..](..)
    texto = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texto)       # [texto](url) -> texto
    texto = re.sub(r"\n\s*\n+", "\n\n", texto)                    # líneas vacías repetidas
    return texto.strip()


def leer_publicacion(url: str) -> str:
    """Descarga una página y devuelve su texto limpio."""
    r = _tavily.extract(urls=[url])
    if not r.get("results"):
        # Reintento con extracción "advanced": más lenta, pero lee mejor sitios como LinkedIn
        r = _tavily.extract(urls=[url], extract_depth="advanced")
    if not r.get("results"):
        return f"No se pudo leer la página: {url}"
    texto = limpiar_texto(r["results"][0].get("raw_content") or "")
    return texto[:MAX_CARACTERES]


# ---------- 2) Cómo se las describimos al modelo ----------
# La descripción es parte del prompt: el modelo decide en base a esto.

TOOLS = [
    {
        "type": "function",
        "name": "buscar_ofertas",
        "description": (
            "Busca ofertas laborales publicadas en la web durante el último mes. "
            "Devuelve título, URL y un resumen corto de cada resultado. "
            "Los resúmenes son incompletos: para evaluar una oferta, leela con leer_publicacion."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "consulta": {
                    "type": "string",
                    "description": (
                        "Consulta CORTA (3 a 7 palabras): rol + 'job'/'empleo' + ubicación o modalidad. "
                        "Ej: 'AI Automation Specialist remote LatAm job'. "
                        "NO listes el stack del candidato: el buscador devuelve perfiles y empresas en vez de ofertas."
                    ),
                },
                "max_resultados": {
                    "type": "integer",
                    "description": "Cantidad de resultados (1 a 10). Usá 5 si no hay motivo para otro valor.",
                },
            },
            "required": ["consulta", "max_resultados"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "leer_publicacion",
        "description": "Lee el texto completo de una publicación de empleo a partir de su URL.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL de la publicación (de un resultado de buscar_ofertas)."},
            },
            "required": ["url"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

# Mapa nombre -> función, para ejecutar lo que pida el modelo
FUNCIONES = {"buscar_ofertas": buscar_ofertas, "leer_publicacion": leer_publicacion}


if __name__ == "__main__":
    # Prueba manual, sin modelo
    resultados = buscar_ofertas("AI Automation Engineer remoto Argentina", 3)
    for r in resultados:
        print(f"- {r['titulo']}\n  {r['url']}")
    if resultados:
        print("\n--- Primeros 500 caracteres de la primera publicación ---")
        print(leer_publicacion(resultados[0]["url"])[:500])
