"""
Tests de planilla.py con una planilla FALSA en memoria (no toca Google Sheets).

Uso:
    python test_planilla.py
"""
import os
from unittest import mock

import gspread

import planilla
from decidir import calcular_prioridad
from modelos import Evaluacion, Requisito


class HojaFalsa:
    def __init__(self, title, filas=None):
        self.title, self.filas = title, filas or []

    def get_all_values(self):
        return self.filas

    def append_row(self, fila):
        self.filas.append(fila)

    def append_rows(self, filas, value_input_option=None):
        self.filas.extend(filas)


class LibroFalso:
    def __init__(self, hojas):
        self.hojas = hojas

    def worksheets(self):
        return self.hojas

    def worksheet(self, title):
        for h in self.hojas:
            if h.title == title:
                return h
        raise gspread.WorksheetNotFound(title)

    def add_worksheet(self, title, rows, cols):
        h = HojaFalsa(title)
        self.hojas.append(h)
        return h


def ev(puesto, empresa):
    return Evaluacion(
        puesto=puesto, empresa=empresa, publicacion_activa=True, trabajo_principal="-",
        categoria="Automatización con IA / RPA", seniority="junior", anios_minimos_pedidos=2,
        exige_liderazgo=False, tipo_contratacion="full time contractor", ubicacion_cita="Remote LatAm",
        ubicacion_valida="sí", fecha_publicacion="2026-11-25", sueldo_texto="USD 2.000/mes",
        sueldo_usd_mensual_max=2000,
        requisitos=[Requisito(descripcion=f"req {i}", origen="requisitos", tipo="obligatorio",
                              clase="herramienta", estado="Cumple", evidencia="-") for i in range(3)],
        anios_relevantes=1.5, detalle_anios="-", motivo="Encaja por n8n + LLMs",
    )


# Tu pestaña real "Sem 27-11" ya tiene a Vertu Agent cargado (con otro link)
semana = HojaFalsa("Sem 27-11", [planilla.COLUMNAS, ["3", "A", "AI Automation Specialist", "Vertu Agent", "", "", "", "", "", "",
                                                    "https://www.remoterocketship.com/publicjobs/vertu", "Por postular", ""]])
libro = LibroFalso([semana])

items = []
for puesto, empresa, url in [
    ("AI Automation Specialist", "Vertu Agent", "https://jobgether.com/offer/otra-url"),   # repetida por puesto+empresa
    ("Automation Engineer", "Acme", "https://acme.com/jobs/1?utm=x"),                   # nueva
    ("Automation Engineer", "Acme", "https://acme.com/jobs/1"),                         # repetida por link
    ("Junior Forward Deployed AI Engineer - AI/ML & Data Track - Remote - Latin America", "FullStack", "https://linkedin.com/jobs/view/1"),  # nueva
    ("Forward Deployed Engineer", "FullStack", "https://jobleads.com/cl/job/2"),        # misma oferta en otro portal
    ("Senior Data Engineer", "FullStack", "https://fullstack.com/jobs/3"),              # otro puesto, misma empresa: nueva
]:
    e = ev(puesto, empresa)
    items.append({"ev": e, "dec": calcular_prioridad(e), "url": url})

with mock.patch.object(planilla, "_cliente") as cli, mock.patch.dict(os.environ, {"GOOGLE_SHEET_ID": "falso"}):
    cli.return_value.open_by_key.return_value = libro
    agregadas, repetidas = planilla.guardar_en_bandeja(items, {"Acme": "SaaS de logística · 50 empleados"})

bandeja = libro.worksheet("Bandeja agente").get_all_values()
chequeos = [
    ("crea la pestaña Bandeja agente con encabezado", bandeja[0] == planilla.COLUMNAS),
    ("agrega 3 filas nuevas", agregadas == 3 and len(bandeja) == 4),
    ("detecta 3 repetidas (puesto+empresa, link y mismo puesto en otro portal)", len(repetidas) == 3),
    ("13 columnas por fila", len(bandeja[1]) == 13),
    ("la de JobLeads de FullStack es la repetida", any("Forward Deployed Engineer — FullStack" == r for r in repetidas)),
    ("numeración correlativa", [f[0] for f in bandeja[1:]] == ["1", "2", "3"]),
    ("# = 1 y Estado = Pendiente de revisión", bandeja[1][0] == "1" and bandeja[1][11] == "Pendiente de revisión"),
    ("resumen de empresa en Notas", "SaaS de logística" in bandeja[1][12]),
    ("no toca tu pestaña semanal", len(semana.filas) == 2),
]
for nombre, ok in chequeos:
    print(f"{'✅' if ok else '❌'} {nombre}")

raise SystemExit(0 if all(ok for _, ok in chequeos) else 1)
