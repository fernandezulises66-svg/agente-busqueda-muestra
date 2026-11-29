"""
Arma demo/index.html (la página de replay del portfolio) a partir de una traza grabada.

    python demo/armar_demo.py --github https://github.com/<usuario>/<repo>
    python demo/armar_demo.py casos/salidas/traza_20261127_1500.json --github ...

- Sin archivo, usa la traza más reciente de casos/salidas/.
- Protección para quien ponga su CV real en datos/: se niega a usar una traza que no se haya grabado con
  DATOS_DIR=datos_ejemplo, porque la demo es pública. En este repo datos/ ya es el candidato ficticio de
  ejemplo, así que para regenerar la demo con él se puede usar --forzar.
- La página resultante es un único HTML sin dependencias: se puede subir a Vercel tal cual.
"""
import argparse
import html
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PLANTILLA = Path(__file__).resolve().parent / "plantilla.html"
SALIDA = Path(__file__).resolve().parent / "index.html"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("traza", nargs="?", help="ruta a traza_*.json (por defecto, la más reciente)")
    p.add_argument("--github", default="#", help="URL del repo público")
    p.add_argument("--forzar", action="store_true", help="permitir una traza con el perfil real (NO recomendado)")
    args = p.parse_args()

    if args.traza:
        ruta = Path(args.traza)
    else:
        trazas = sorted((BASE / "casos" / "salidas").glob("traza_*.json"))
        if not trazas:
            sys.exit("No hay trazas. Grabá una con: DATOS_DIR=datos_ejemplo python buscar_y_guardar.py --sin-planilla --traza")
        ruta = trazas[-1]

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if datos.get("meta", {}).get("perfil") != "datos_ejemplo" and not args.forzar:
        sys.exit(f"⛔ {ruta.name} se grabó con el perfil '{datos.get('meta', {}).get('perfil')}', no con datos_ejemplo. "
                 "La demo es pública: grabá otra con DATOS_DIR=datos_ejemplo.")

    evaluaciones = [e for e in datos["eventos"] if e["tipo"] == "evaluacion" and "ev" in e]
    if not evaluaciones:
        sys.exit("⛔ La traza no tiene ofertas evaluadas: grabá otra corrida.")

    # "</" dentro de un <script> cerraría el tag: se escapa como "<\/"
    traza_json = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    pagina = PLANTILLA.read_text(encoding="utf-8")
    pagina = pagina.replace("/*TRAZA*/", traza_json).replace("__GITHUB__", html.escape(args.github, quote=True))
    SALIDA.write_text(pagina, encoding="utf-8")

    prioridades = [e["dec"]["prioridad"] for e in evaluaciones]
    print(f"✅ {SALIDA.relative_to(BASE)} armada con {ruta.name}: {len(datos['eventos'])} eventos, "
          f"{len(evaluaciones)} ofertas ({', '.join(prioridades)}).")


if __name__ == "__main__":
    main()
