"""
Evaluación de una oferta: el LLM extrae (salida estructurada) y el código decide.
"""
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from decidir import Decision, calcular_prioridad
from modelos import Evaluacion

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")
DATOS = os.getenv("DATOS_DIR", "datos")   # carpeta con cv.md y perfil.md (por defecto, el candidato ficticio de datos/)
_cliente: OpenAI | None = None


def _leer(ruta: str) -> str:
    return (BASE / ruta).read_text(encoding="utf-8")


def _perfil_para_modelo() -> str:
    # La sección "Prioridad" la aplica el código: no se la mostramos al modelo para que no la mezcle.
    return re.sub(r"## Prioridad.*?(?=\n## |\Z)", "", _leer(f"{DATOS}/perfil.md"), flags=re.S)


def extraer(oferta: str) -> Evaluacion:
    global _cliente
    _cliente = _cliente or OpenAI()
    contexto = f"<cv>\n{_leer(f'{DATOS}/cv.md')}\n</cv>\n\n<perfil_y_preferencias>\n{_perfil_para_modelo()}\n</perfil_y_preferencias>"
    respuesta = _cliente.responses.parse(
        model=MODELO,
        instructions=_leer("prompts/extraccion.md"),
        input=f"{contexto}\n\n<oferta>\n{oferta}\n</oferta>",
        text_format=Evaluacion,   # <- la API devuelve un objeto Evaluacion válido
    )
    return respuesta.output_parsed


def evaluar_oferta(oferta: str) -> tuple[Evaluacion, Decision]:
    ev = extraer(oferta)
    return ev, calcular_prioridad(ev)


def formatear(ev: Evaluacion, dec: Decision, url: str | None = None) -> str:
    obl_no = [r.descripcion for r in ev.requisitos if r.tipo == "obligatorio" and r.origen == "requisitos" and r.clase != "habilidad blanda" and r.estado == "No cumple"]
    obl_parcial = [r.descripcion for r in ev.requisitos if r.tipo == "obligatorio" and r.origen == "requisitos" and r.clase != "habilidad blanda" and r.estado == "Parcial"]
    lineas = [f"### {ev.puesto} — {ev.empresa}"]
    if url:
        lineas.append(f"- URL: {url}")
    lineas += [
        f"- PRIORIDAD: {dec.prioridad}  (base {dec.base}; {dec.ajuste})",
        f"- Trabajo principal: {ev.trabajo_principal}",
        f"- Categoría: {ev.categoria}",
        f"- Ubicación: {ev.ubicacion_cita} -> {ev.ubicacion_valida}",
        f"- Seniority: {ev.seniority}; años pedidos: {ev.anios_minimos_pedidos or 'no especifica'} vs. míos: {ev.anios_relevantes}",
        f"- Contratación: {ev.tipo_contratacion} | Sueldo: {ev.sueldo_texto} | Publicado: {ev.fecha_publicacion}",
        f"- Motivo: {ev.motivo}",
        f"- Obligatorios que NO cumplo: {', '.join(obl_no) or 'ninguno'}",
        f"- Obligatorios parciales: {', '.join(obl_parcial) or 'ninguno'}",
    ]
    if dec.deal_breakers:
        lineas.append(f"- Deal-breakers: {'; '.join(dec.deal_breakers)}")
    if dec.explicacion:
        lineas.append(f"- Cálculo: {'; '.join(dec.explicacion)}")
    return "\n".join(lineas)
