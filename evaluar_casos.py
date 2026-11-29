"""
Casos de prueba (v2: salida estructurada + prioridad en código).
La versión anterior (texto + regex) quedó en evaluar_casos_v1.py para comparar.

Uso:
    python evaluar_casos.py
    python evaluar_casos.py --veces 3
"""
import argparse
import json
from pathlib import Path

from evaluador import evaluar_oferta, formatear

BASE = Path(__file__).parent


def asegurar_oferta(caso: dict) -> str:
    ruta = BASE / caso["oferta"]
    if not ruta.exists():
        from herramientas import leer_publicacion
        print(f"  ↓ descargando {caso['url'][:70]}...")
        ruta.write_text(leer_publicacion(caso["url"]), encoding="utf-8")
    return ruta.read_text(encoding="utf-8")


def chequear(caso: dict, ev, dec) -> list[str]:
    errores = []
    if dec.prioridad not in caso["prioridad_esperada"]:
        errores.append(f"prioridad {dec.prioridad} (esperada {'/'.join(caso['prioridad_esperada'])})")
    if caso.get("categoria_ninguna") and ev.categoria != "ninguna":
        errores.append(f"categoría '{ev.categoria}' (esperada 'ninguna')")
    return errores


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--veces", type=int, default=1)
    veces = p.parse_args().veces

    casos = json.loads((BASE / "casos" / "casos.json").read_text(encoding="utf-8"))
    ok = total = 0
    for caso in casos:
        oferta = asegurar_oferta(caso)
        for i in range(veces):
            total += 1
            ev, dec = evaluar_oferta(oferta)
            errores = chequear(caso, ev, dec)
            salida = BASE / "casos" / "salidas" / f"eval6_{caso['id']}_{i + 1}.md"
            salida.parent.mkdir(parents=True, exist_ok=True)
            salida.write_text(formatear(ev, dec) + "\n\n```json\n" + ev.model_dump_json(indent=2) + "\n```", encoding="utf-8")
            if errores:
                print(f"❌ {caso['id']} [{i + 1}]: {'; '.join(errores)}")
            else:
                ok += 1
                print(f"✅ {caso['id']} [{i + 1}]  ({dec.prioridad})")
    print(f"\nResultado: {ok}/{total} pasaron. Salidas en casos/salidas/eval6_*.md")


if __name__ == "__main__":
    main()
