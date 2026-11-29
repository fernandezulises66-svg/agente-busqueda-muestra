"""
Escritura en Google Sheets: pestaña "Bandeja agente".

Reglas (en código):
  - Escribe SOLO en la pestaña "Bandeja agente" (la crea si no existe). Nunca toca tus otras pestañas.
  - Mismas 13 columnas que tus pestañas, así podés copiar/mover filas tal cual.
  - No duplica: saltea ofertas cuyo link, o puesto+empresa, ya esté en CUALQUIER pestaña.
  - Estado = "Pendiente de revisión": la aprobación la hacés vos en la planilla.

Credenciales (service account):
  - Local: archivo JSON en GOOGLE_SERVICE_ACCOUNT_FILE (por defecto credenciales/service_account.json).
  - GitHub Actions: el contenido del JSON en el secret GOOGLE_SERVICE_ACCOUNT_JSON.
"""
import json
import os
import re
import unicodedata
from datetime import datetime

import gspread
from dotenv import load_dotenv

load_dotenv()

PESTANA = "Bandeja agente"
ESTADO_INICIAL = "Pendiente de revisión"
COLUMNAS = [
    "#", "Prioridad", "Puesto", "Empresa", "Modalidad / Ubicación", "Seniority pedido", "Salario",
    "Requisitos / stack clave", "Por qué encaja", "Publicado", "Link", "Estado", "Notas",
]


def _cliente() -> gspread.Client:
    contenido = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    if contenido:
        return gspread.service_account_from_dict(json.loads(contenido))
    return gspread.service_account(filename=os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "credenciales/service_account.json"))


def _norm(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", texto.lower())


PALABRAS_IGNORADAS = {"remote", "remoto", "latam", "latin", "america", "argentina", "the", "de", "del", "y", "and", "en", "a", "of", "for", "con", "track"}


def _tokens_puesto(titulo: str) -> frozenset[str]:
    sin_tildes = unicodedata.normalize("NFKD", titulo.lower()).encode("ascii", "ignore").decode()
    return frozenset(re.findall(r"[a-z0-9]+", sin_tildes)) - PALABRAS_IGNORADAS


def mismo_puesto(a: frozenset[str], b: frozenset[str]) -> bool:
    """'Forward Deployed Engineer' y 'Junior Forward Deployed AI Engineer - Remote LatAm' -> True."""
    if not a or not b:
        return False
    chico, grande = sorted([a, b], key=len)
    return chico <= grande or len(a & b) / len(a | b) >= 0.6


def _norm_link(url: str) -> str:
    return url.split("?")[0].split("#")[0].rstrip("/").lower()


def _recortar(texto: str, largo: int) -> str:
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


def armar_fila(numero: int, ev, dec, url: str, resumen_empresa: str = "") -> list[str]:
    requisitos = [r.descripcion for r in ev.requisitos if r.origen == "requisitos" and r.tipo == "obligatorio"]
    no_cumplo = [r.descripcion for r in ev.requisitos
                 if r.origen == "requisitos" and r.tipo == "obligatorio" and r.clase != "habilidad blanda" and r.estado == "No cumple"]
    anios = f" · {ev.anios_minimos_pedidos}+ años" if ev.anios_minimos_pedidos else ""
    notas = f"🤖 Agente {datetime.now():%d/%m} · {ev.categoria} · base {dec.base}, {dec.ajuste}"
    if no_cumplo:
        notas += f" · No cumplo: {'; '.join(no_cumplo)}"
    if resumen_empresa:
        notas += f" | Empresa: {resumen_empresa}"
    return [
        str(numero),
        dec.prioridad,
        ev.puesto,
        ev.empresa,
        f"{ev.ubicacion_cita} · {ev.tipo_contratacion}",
        f"{ev.seniority}{anios}",
        ev.sueldo_texto,
        _recortar("; ".join(requisitos), 400),
        ev.motivo,
        ev.fecha_publicacion,
        url,
        ESTADO_INICIAL,
        _recortar(notas, 900),
    ]


def _existentes(libro: gspread.Spreadsheet) -> tuple[set[str], dict[str, list[frozenset[str]]]]:
    """Links y puestos por empresa ya cargados en TODAS las pestañas."""
    links, puestos = set(), {}
    for hoja in libro.worksheets():
        filas = hoja.get_all_values()
        if not filas:
            continue
        enc = filas[0]
        i_link = enc.index("Link") if "Link" in enc else None
        i_puesto = enc.index("Puesto") if "Puesto" in enc else None
        i_empresa = enc.index("Empresa") if "Empresa" in enc else None
        for f in filas[1:]:
            if i_link is not None and i_link < len(f) and f[i_link]:
                links.add(_norm_link(f[i_link]))
            if i_puesto is not None and i_empresa is not None and max(i_puesto, i_empresa) < len(f):
                puestos.setdefault(_norm(f[i_empresa]), []).append(_tokens_puesto(f[i_puesto]))
    return links, puestos


def guardar_en_bandeja(items: list[dict], resumenes: dict[str, str] | None = None) -> tuple[int, list[str]]:
    """items: [{"url", "ev", "dec"}] (solo A/B/C). Devuelve (cantidad agregada, lista de repetidas)."""
    resumenes = resumenes or {}
    libro = _cliente().open_by_key(os.environ["GOOGLE_SHEET_ID"])
    try:
        hoja = libro.worksheet(PESTANA)
    except gspread.WorksheetNotFound:
        hoja = libro.add_worksheet(title=PESTANA, rows=1000, cols=len(COLUMNAS))
        hoja.append_row(COLUMNAS)

    links, puestos = _existentes(libro)
    siguiente = len(hoja.get_all_values())   # el encabezado ocupa la fila 1 -> próximo # = cantidad de filas
    nuevas, repetidas = [], []
    for it in items:
        ev, dec, url = it["ev"], it["dec"], it["url"]
        empresa, tokens = _norm(ev.empresa), _tokens_puesto(ev.puesto)
        repetido = any(mismo_puesto(tokens, otro) for otro in puestos.get(empresa, []))
        if _norm_link(url) in links or repetido:
            repetidas.append(f"{ev.puesto} — {ev.empresa}")
            continue
        nuevas.append(armar_fila(siguiente, ev, dec, url, resumenes.get(ev.empresa, "")))
        links.add(_norm_link(url))
        puestos.setdefault(empresa, []).append(tokens)
        siguiente += 1

    if nuevas:
        # RAW: se guarda el texto tal cual (un "+3 años" no se interpreta como fórmula)
        hoja.append_rows(nuevas, value_input_option="RAW")
    return len(nuevas), repetidas
