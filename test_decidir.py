"""
Tests de las reglas de prioridad. NO llaman a la API: son instantáneos y gratis.
Cada test arma una Evaluacion "a mano" (como si la hubiera devuelto el modelo)
y verifica que decidir.py calcule lo esperado.

Uso:
    python test_decidir.py
"""
from decidir import calcular_prioridad
from modelos import Evaluacion, Requisito


def req(estado, clase="herramienta", tipo="obligatorio", desc="req", origen="requisitos"):
    return Requisito(descripcion=desc, origen=origen, tipo=tipo, clase=clase, estado=estado, evidencia="-")


def oferta(**cambios) -> Evaluacion:
    base = dict(
        puesto="Puesto", empresa="Empresa", publicacion_activa=True, trabajo_principal="-",
        categoria="Automatización con IA / RPA", seniority="junior", anios_minimos_pedidos=None,
        exige_liderazgo=False, tipo_contratacion="full time contractor",
        ubicacion_cita="Remote LatAm", ubicacion_valida="sí",
        fecha_publicacion="no especifica", sueldo_texto="no especifica", sueldo_usd_mensual_max=None,
        requisitos=[req("Cumple")] * 3, anios_relevantes=1.5, detalle_anios="-", motivo="-",
    )
    base.update(cambios)
    return Evaluacion(**base)


CASOS = [
    # (nombre, evaluación, prioridad esperada)
    ("todo cumple -> A", oferta(), "A"),
    ("1 parcial -> A", oferta(requisitos=[req("Cumple")] * 2 + [req("Parcial")]), "A"),
    ("1 herramienta faltante -> A", oferta(requisitos=[req("Cumple")] * 2 + [req("No cumple")]), "A"),
    ("título faltante -> B (Sezzle)", oferta(requisitos=[req("No cumple", "título"), req("Parcial", "experiencia en puesto o dominio"), req("Parcial")]), "B"),
    ("años + exp. EE.UU. -> B (Vertu)", oferta(anios_minimos_pedidos=2, requisitos=[req("No cumple", "años"), req("No cumple", "experiencia en puesto o dominio")]), "B"),
    ("4 no cumple -> DESCARTAR", oferta(requisitos=[req("No cumple")] * 4), "DESCARTAR"),
    ("freelance B -> C (Agentics)", oferta(tipo_contratacion="por proyecto/freelance", requisitos=[req("No cumple", "experiencia en puesto o dominio"), req("Parcial")]), "C"),
    ("freelance A -> B", oferta(tipo_contratacion="por proyecto/freelance"), "B"),
    ("categoría ninguna -> DESCARTAR (Loop3)", oferta(categoria="ninguna"), "DESCARTAR"),
    ("residencia USA -> DESCARTAR", oferta(ubicacion_valida="no"), "DESCARTAR"),
    ("archivada -> DESCARTAR", oferta(publicacion_activa=False), "DESCARTAR"),
    ("sueldo 1000/mes -> DESCARTAR", oferta(sueldo_usd_mensual_max=1000), "DESCARTAR"),
    ("sueldo 2000/mes -> A", oferta(sueldo_usd_mensual_max=2000), "A"),
    ("senior 5 años, match alto -> C (Jobsity)", oferta(seniority="senior", anios_minimos_pedidos=5, requisitos=[req("No cumple", "años"), req("Cumple")]), "C"),
    ("senior 7 años -> DESCARTAR", oferta(seniority="senior", anios_minimos_pedidos=7), "DESCARTAR"),
    ("senior con liderazgo -> DESCARTAR", oferta(seniority="senior", anios_minimos_pedidos=4, exige_liderazgo=True), "DESCARTAR"),
    ("senior sin match técnico -> DESCARTAR", oferta(seniority="senior", anios_minimos_pedidos=4, requisitos=[req("No cumple"), req("No cumple")]), "DESCARTAR"),
    ("tareas no cuentan -> B (Finance)", oferta(requisitos=[req("No cumple", "años")] + [req("No cumple", origen="responsabilidades")] * 6), "B"),
    ("etiquetas no cuentan -> A", oferta(requisitos=[req("Cumple")] * 3 + [req("No cumple", origen="etiquetas")]), "A"),
    ("sin requisitos -> B (info insuficiente)", oferta(requisitos=[]), "B"),
    ("part-time A -> B", oferta(tipo_contratacion="part-time"), "B"),
    ("part-time sin requisitos -> C (Virtustant)", oferta(tipo_contratacion="part-time", requisitos=[]), "C"),
    ("blandas no cuentan -> A (Whippy)", oferta(requisitos=[req("Cumple")] * 3 + [req("No cumple", "habilidad blanda")] * 3), "A"),
    ("senior 5 parciales -> DESCARTAR (Vixiees)", oferta(seniority="senior", anios_minimos_pedidos=None, requisitos=[req("No cumple", "experiencia en puesto o dominio")] + [req("Parcial")] * 5 + [req("Cumple")] * 2), "DESCARTAR"),
    ("senior: solo faltan años + 1 parcial -> C", oferta(seniority="senior", anios_minimos_pedidos=4, requisitos=[req("No cumple", "años"), req("Parcial"), req("Cumple"), req("Cumple")]), "C"),
    ("senior: falta experiencia de dominio -> DESCARTAR", oferta(seniority="senior", anios_minimos_pedidos=4, requisitos=[req("No cumple", "años"), req("No cumple", "experiencia en puesto o dominio"), req("Cumple")]), "DESCARTAR"),
    ("etiqueta senior pero pide 3 años y cumplo todo -> A (Finance)", oferta(seniority="senior", anios_minimos_pedidos=3, requisitos=[req("Cumple")] * 4 + [req("Parcial")]), "A"),
    ("sin años y etiqueta senior -> rama senior", oferta(seniority="senior", anios_minimos_pedidos=None, requisitos=[req("Cumple")] * 3), "C"),
    ("deseables no cuentan -> A", oferta(requisitos=[req("Cumple")] * 3 + [req("No cumple", tipo="deseable")] * 2), "A"),
    ("solo 1 requisito detectado -> B (Haleon)", oferta(requisitos=[req("Cumple")]), "B"),
    ("2 requisitos todos cumple -> B", oferta(requisitos=[req("Cumple")] * 2), "B"),
]

fallas = 0
for nombre, ev, esperada in CASOS:
    obtenida = calcular_prioridad(ev).prioridad
    ok = obtenida == esperada
    fallas += not ok
    print(f"{'✅' if ok else '❌'} {nombre}" + ("" if ok else f"  -> obtuvo {obtenida}"))

print(f"\n{len(CASOS) - fallas}/{len(CASOS)} tests pasaron")
raise SystemExit(1 if fallas else 0)
