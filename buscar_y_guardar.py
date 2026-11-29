"""
PASO 7 - Flujo completo (lo que corre GitHub Actions lunes y jueves):

  1. El agente busca y evalúa ofertas (agente_busqueda.py).
  2. Subagentes investigan EN PARALELO las empresas de las ofertas A/B/C (investigador.py).
  3. Las ofertas nuevas se agregan a la pestaña "Bandeja agente" (planilla.py), sin duplicar.
  4. Se arma un reporte en markdown (y en GitHub, en el resumen de la corrida).

Uso:
    python buscar_y_guardar.py
    python buscar_y_guardar.py --sin-planilla           # no escribe en Google Sheets
    python buscar_y_guardar.py --sin-investigar         # no corre los subagentes
    python buscar_y_guardar.py --pedido "buscá roles de Forward Deployed Engineer"
"""
import argparse
import asyncio
import os
from datetime import datetime
from pathlib import Path

import traza
from agente_busqueda import buscar
from evaluador import formatear
from investigador import investigar_empresas, resumen_empresa

BASE = Path(__file__).parent
ORDEN = {"A": 0, "B": 1, "C": 2}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pedido", default=None)
    p.add_argument("--sin-planilla", action="store_true")
    p.add_argument("--sin-investigar", action="store_true")
    p.add_argument("--traza", action="store_true", help="graba la corrida en un JSON para la demo replay")
    args = p.parse_args()
    if args.traza:
        traza.activar()

    # 1) Buscar y evaluar
    print("== 1. Búsqueda ==")
    resultados = buscar(args.pedido)
    validas = sorted([r for r in resultados if "ev" in r and r["dec"].prioridad in ORDEN],
                     key=lambda r: ORDEN[r["dec"].prioridad])
    descartadas = [r for r in resultados if r not in validas]

    # 2) Investigar empresas en paralelo
    perfiles = {}
    if validas and not args.sin_investigar:
        print(f"\n== 2. Investigando {len({r['ev'].empresa for r in validas})} empresas en paralelo ==")
        perfiles = asyncio.run(investigar_empresas([(r["ev"].empresa, r["ev"].puesto, r["url"]) for r in validas]))
    resumenes = {empresa: resumen_empresa(perfil) for empresa, perfil in perfiles.items()}

    # 3) Guardar en la planilla
    linea_planilla = "Planilla: no se escribió (--sin-planilla)."
    hubo_error = False
    if validas and not args.sin_planilla:
        from planilla import guardar_en_bandeja   # import acá: sin credenciales igual se puede correr con --sin-planilla
        print("\n== 3. Guardando en 'Bandeja agente' ==")
        try:
            agregadas, repetidas = guardar_en_bandeja(validas, resumenes)
            linea_planilla = f"Planilla: {agregadas} nuevas en 'Bandeja agente'; {len(repetidas)} ya estaban cargadas."
            if repetidas:
                linea_planilla += " Repetidas: " + "; ".join(repetidas)
        except Exception as e:
            # La planilla falló, pero NO perdemos la búsqueda: el reporte se guarda igual
            hubo_error = True
            linea_planilla = f"⚠ Planilla: ERROR al escribir ({type(e).__name__}: {str(e)[:300]}). Las ofertas quedan solo en este reporte."
            print(linea_planilla)
    elif not validas:
        linea_planilla = "Planilla: no hubo ofertas A/B/C para agregar."

    # 4) Reporte
    partes = [f"# Búsqueda {datetime.now():%Y-%m-%d %H:%M}", "", linea_planilla, ""]
    for r in validas:
        partes.append(formatear(r["ev"], r["dec"], r["url"]))
        if r["ev"].empresa in resumenes:
            partes.append(f"- Empresa (investigación): {resumenes[r['ev'].empresa]}")
        partes.append("")
    if not validas:
        partes.append("Ninguna oferta válida en esta corrida.\n")
    partes.append("## Descartadas")
    for r in descartadas:
        if "error" in r:
            partes.append(f"- {r['url']}: {r['error']}")
        else:
            motivo = "; ".join(r["dec"].deal_breakers or r["dec"].explicacion[1:]) or r["ev"].motivo
            partes.append(f"- {r['ev'].puesto} — {r['ev'].empresa}: {motivo}")
    reporte = "\n".join(partes)
    traza.registrar("planilla", texto=linea_planilla)
    ruta_traza = traza.guardar(BASE / "casos" / "salidas", meta={
        "fecha": datetime.now().isoformat(timespec="minutes"),
        "perfil": os.getenv("DATOS_DIR", "datos"),
        "modelo": os.getenv("OPENAI_MODEL", "gpt-5-mini"),
        "pedido": args.pedido or "Buscá ofertas actuales que encajen con mi perfil.",
    })
    if ruta_traza:
        print(f"[traza guardada en {ruta_traza.relative_to(BASE)}]")

    print("\n" + reporte)
    carpeta = BASE / "casos" / "salidas"
    carpeta.mkdir(parents=True, exist_ok=True)
    salida = carpeta / f"busqueda_{datetime.now():%Y%m%d_%H%M}.md"
    salida.write_text(reporte, encoding="utf-8")
    print(f"\n[guardado en {salida.relative_to(BASE)}]")

    # En GitHub Actions, el reporte aparece en la página de la corrida
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(reporte + "\n")

    # Si la planilla falló, salimos con error DESPUÉS de guardar el reporte:
    # así GitHub Actions marca la corrida en rojo y te avisa, pero no se pierde nada.
    if hubo_error:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
