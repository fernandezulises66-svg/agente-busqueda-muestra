"""
Grabación de una corrida (para la demo "replay" del portfolio).

Cada paso del agente se registra como un evento con su segundo desde el inicio.
Al final se guarda un JSON que la página de replay reproduce paso a paso.
Solo graba si se activó (python buscar_y_guardar.py --traza).
"""
import json
import time
from datetime import datetime
from pathlib import Path

_eventos: list[dict] = []
_estado = {"activa": False, "inicio": 0.0}


def activar() -> None:
    _eventos.clear()
    _estado.update(activa=True, inicio=time.monotonic())


def registrar(tipo: str, **datos) -> None:
    if _estado["activa"]:
        _eventos.append({"t": round(time.monotonic() - _estado["inicio"], 1), "tipo": tipo, **datos})


def guardar(carpeta: Path, meta: dict) -> Path | None:
    if not _estado["activa"]:
        return None
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"traza_{datetime.now():%Y%m%d_%H%M}.json"
    ruta.write_text(json.dumps({"meta": meta, "eventos": _eventos}, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta
