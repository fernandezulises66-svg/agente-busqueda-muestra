"""
PASO 6 - El modelo extrae, el código decide.

Uso:
    python paso6.py                              # oferta de Loop3
    python paso6.py ofertas/sezzle_junior_swe_accounting.txt
"""
import sys
from pathlib import Path

from evaluador import evaluar_oferta, formatear

BASE = Path(__file__).parent
ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "ofertas" / "loop3_data_platform.txt"

ev, dec = evaluar_oferta(ruta.read_text(encoding="utf-8"))

print(formatear(ev, dec))
print("\n--- Lo que devolvió el modelo (JSON) ---")
print(ev.model_dump_json(indent=2))
