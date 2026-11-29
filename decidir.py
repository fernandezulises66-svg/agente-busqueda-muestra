"""
Reglas de prioridad en CÓDIGO (determinísticas).

Antes el modelo contaba faltantes y aplicaba ajustes, y a veces se equivocaba.
Ahora el modelo solo dice el estado de cada requisito; la cuenta la hace Python.
Misma entrada -> misma prioridad, siempre. Y se puede testear sin llamar a la API.
"""
from dataclasses import dataclass, field

from modelos import Evaluacion

# --- Parámetros de tu criterio (cambialos acá) ---
SUELDO_MINIMO_USD = 1500     # mensual
UMBRAL_SENIOR_ANIOS = 4      # si piden 4+ años, lo tratamos como senior
MAX_ANIOS_PARA_C = 5         # senior que pide más de esto -> DESCARTAR
MAX_NO_CUMPLE_B = 3          # más "No cumple" que esto -> DESCARTAR
MAX_PARCIALES_C = 1          # senior: más parciales que esto -> no es 'match muy alto'
MIN_REQUISITOS_PARA_A = 3    # con menos requisitos detectados, la página seguro vino incompleta -> tope B

BAJA_UN_NIVEL = {"A": "B", "B": "C", "C": "C"}
CONTRATACIONES_QUE_BAJAN = {"por proyecto/freelance", "part-time"}


@dataclass
class Decision:
    prioridad: str
    base: str
    ajuste: str
    deal_breakers: list[str] = field(default_factory=list)
    explicacion: list[str] = field(default_factory=list)


def deal_breakers(ev: Evaluacion) -> list[str]:
    motivos = []
    if ev.categoria == "ninguna":
        motivos.append("el rol no es de ninguna categoría buscada")
    if ev.ubicacion_valida == "no":
        motivos.append(f"ubicación no válida ({ev.ubicacion_cita})")
    if not ev.publicacion_activa:
        motivos.append("publicación cerrada o archivada")
    if ev.sueldo_usd_mensual_max is not None and ev.sueldo_usd_mensual_max < SUELDO_MINIMO_USD:
        motivos.append(f"sueldo máximo USD {ev.sueldo_usd_mensual_max:,.0f}/mes < mínimo USD {SUELDO_MINIMO_USD:,}")
    return motivos


def calcular_prioridad(ev: Evaluacion) -> Decision:
    db = deal_breakers(ev)
    if db:
        return Decision("DESCARTAR", "DESCARTAR", "sin cambio", deal_breakers=db)

    # Solo cuentan los ítems de la sección de requisitos (no tareas ni etiquetas sueltas)
    # Las habilidades blandas no cuentan: un CV no puede probar "curioso" o "proactivo", eso se ve en la entrevista
    obligatorios = [r for r in ev.requisitos
                    if r.tipo == "obligatorio" and r.origen == "requisitos" and r.clase != "habilidad blanda"]
    no_cumple = [r for r in obligatorios if r.estado == "No cumple"]
    parcial = [r for r in obligatorios if r.estado == "Parcial"]
    explicacion = [f"obligatorios: {len(obligatorios)} | No cumple: {len(no_cumple)} | Parcial: {len(parcial)}"]

    anios = ev.anios_minimos_pedidos or 0
    # Si la oferta dice cuántos años pide, manda el número (es concreto); la etiqueta "senior"
    # del modelo es ruidosa ("mid-level" a veces sale como senior) y solo se usa si no hay años.
    if ev.anios_minimos_pedidos is not None:
        es_senior = ev.anios_minimos_pedidos >= UMBRAL_SENIOR_ANIOS
    else:
        es_senior = ev.seniority == "senior"

    if es_senior:
        if anios > MAX_ANIOS_PARA_C or ev.exige_liderazgo:
            base = "DESCARTAR"
            explicacion.append(f"senior que pide más de {MAX_ANIOS_PARA_C} años o liderazgo")
        else:
            # Match muy alto = lo único que falta son los años, y como mucho 1 requisito parcial
            faltan_otros = [r for r in no_cumple if r.clase != "años"]
            if not faltan_otros and len(parcial) <= MAX_PARCIALES_C:
                base = "C"
                explicacion.append("senior con match muy alto (solo faltan años)")
            else:
                base = "DESCARTAR"
                explicacion.append("senior sin match técnico muy alto")
    else:
        unico_es_herramienta = len(no_cumple) == 1 and no_cumple[0].clase == "herramienta"
        if (not no_cumple and len(parcial) <= 1) or (unico_es_herramienta and not parcial):
            base = "A"
        elif len(no_cumple) <= MAX_NO_CUMPLE_B:
            base = "B"
        else:
            base = "DESCARTAR"
            explicacion.append(f"más de {MAX_NO_CUMPLE_B} obligatorios no cumplidos")

    # Pocos requisitos detectados = información insuficiente (página incompleta): no puede ser A
    if base == "A" and len(obligatorios) < MIN_REQUISITOS_PARA_A:
        base = "B"
        explicacion.append(f"solo {len(obligatorios)} requisitos detectados: información insuficiente, tope B")

    prioridad, ajuste = base, "sin cambio"
    if ev.tipo_contratacion in CONTRATACIONES_QUE_BAJAN and base != "DESCARTAR":
        prioridad = BAJA_UN_NIVEL[base]
        ajuste = f"baja un nivel ({ev.tipo_contratacion})" if prioridad != base else "sin cambio (C ya es el mínimo)"

    return Decision(prioridad, base, ajuste, explicacion=explicacion)
