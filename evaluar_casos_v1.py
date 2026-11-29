"""
Corre todos los casos de casos/casos.json y verifica que la evaluación
siga dando lo esperado. Correlo después de CADA cambio en prompts o perfil.

- Si una oferta tiene "url" y todavía no está guardada, la descarga UNA vez
  y la guarda en ofertas/ (las publicaciones se borran; así el caso queda fijo).
- El modelo no es determinista: con --veces 3 corre cada caso 3 veces.

Uso:
    python evaluar_casos.py
    python evaluar_casos.py --veces 3
"""
import argparse
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
BASE = Path(__file__).parent
MODELO = os.getenv("OPENAI_MODEL", "gpt-5-mini")


def leer(ruta: str) -> str:
    return (BASE / ruta).read_text(encoding="utf-8")


def asegurar_oferta(caso: dict) -> str:
    ruta = BASE / caso["oferta"]
    if not ruta.exists():
        from herramientas import leer_publicacion  # solo si hace falta descargar
        print(f"  ↓ descargando {caso['url'][:70]}...")
        ruta.write_text(leer_publicacion(caso["url"]), encoding="utf-8")
    return ruta.read_text(encoding="utf-8")


def evaluar(cliente: OpenAI, oferta: str) -> str:
    """Misma evaluación que paso2.py."""
    contexto = f"<cv>\n{leer('datos/cv.md')}\n</cv>\n\n<perfil_y_preferencias>\n{leer('datos/perfil.md')}\n</perfil_y_preferencias>"
    r = cliente.responses.create(
        model=MODELO,
        instructions=leer("prompts/instrucciones.md"),
        input=f"{contexto}\n\n<oferta>\n{oferta}\n</oferta>\n\nEvaluá si esta oferta encaja con mi perfil.",
    )
    return r.output_text


def chequear(caso: dict, salida: str) -> list[str]:
    errores = []
    m = re.search(r"PRIORIDAD:\s*\**\s*(A|B|C|DESCARTAR)", salida)
    prioridad = m.group(1) if m else None
    if prioridad not in caso["prioridad_esperada"]:
        errores.append(f"prioridad {prioridad} (esperada {'/'.join(caso['prioridad_esperada'])})")
    if caso.get("categoria_ninguna"):
        linea = re.search(r"Categor[ií]a de rol:(.*)", salida)
        if not linea or "ninguna" not in linea.group(1).lower():
            errores.append("categoría debería ser 'ninguna'")
    return errores


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--veces", type=int, default=1)
    veces = p.parse_args().veces

    casos = json.loads(leer("casos/casos.json"))
    cliente = OpenAI()
    ok = total = 0

    for caso in casos:
        oferta = asegurar_oferta(caso)
        for i in range(veces):
            total += 1
            salida = evaluar(cliente, oferta)
            errores = chequear(caso, salida)
            (BASE / "casos" / "salidas" / f"eval_{caso['id']}_{i + 1}.md").write_text(salida, encoding="utf-8")
            if errores:
                print(f"❌ {caso['id']} [{i + 1}]: {'; '.join(errores)}")
            else:
                ok += 1
                print(f"✅ {caso['id']} [{i + 1}]")

    print(f"\nResultado: {ok}/{total} pasaron. Salidas en casos/salidas/eval_*.md")


if __name__ == "__main__":
    main()
