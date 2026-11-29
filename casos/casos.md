# Casos de prueba (fallos detectados)
Repetir después de cada cambio en prompts, perfil o código.

> El CV y el perfil de `datos/` son un candidato ficticio de ejemplo (fictional sample candidate profile), no una persona real.
> Este registro se escribió durante el desarrollo; las referencias al CV están descritas de forma genérica ("el rol administrativo", "un proyecto de portfolio").

## Caso 1 - Loop3 "Software Engineer, Data Platform"
Archivo: ofertas/loop3_data_platform.txt
Fallo detectado en paso1 (2026-11-26):
- Contó ~4 años sumando el rol administrativo (con automatizaciones en Python) como experiencia de backend/datos.
- Trató un proyecto de portfolio sobre un dataset público como pipeline "operado" en producción.
- Inventó "monitoreo y resolución de incidentes" en un sistema del CV (no está en el CV).
- Veredicto "Aplica" pese a que faltan dbt, orquestador, cloud y Docker (obligatorios).
- Se salió de la tarea (plan de estudio, frases para CV).
Esperado:
- Años relevantes en backend/datos: ~1-2 (solo los roles de desarrollo). El rol administrativo: adyacente, no suma.
- PRIORIDAD: DESCARTAR / VEREDICTO: NO ENCAJA. Motivos: es un rol de data engineering (fuera de las categorías buscadas) y senior (4-6+ años) sin match de stack alto (dbt, Airflow/Dagster, cloud, Docker no están).
- Lista explícita de obligatorios no cumplidos: dbt, Airflow/Dagster, cloud, Docker, bases de grafos, años.

Resultado paso2 (2026-11-26): PRIORIDAD y VEREDICTO correctos, años bien contados, sin invenciones.
Fallo restante: clasificó el rol como "Analista de datos/BI con foco en IA" (debía ser "ninguna") y reportó "Deal-breakers: ninguno".
Fix: se agregó la sección "Categoría de rol" a las instrucciones. Esperado: Categoría "ninguna" + deal-breaker "rol fuera de categorías".

## Caso 2 - Búsquedas que traen perfiles y fichas de empresas (paso3, 2026-11-26)
Fallo: el modelo armó consultas larguísimas con todo el stack ("AI Automation Engineer remoto Argentina n8n Make Zapier TypeScript Node.js OpenAI Anthropic RAG junior")
y Tavily devolvió perfiles de LinkedIn, fichas de empresas (tavily.com/knowledge) y posts de Facebook/Instagram.
Fix: consultas cortas (descripción de la tool + agente.md) y filtro de URLs en código (herramientas.py).
Esperado: la mayoría de los resultados son publicaciones de empleo.

## Caso 3 - Vertu Agent "AI Automation Specialist" (paso4, 2026-11-26)
URL: https://jobgether.com/offer/6afe27308acd9c1f9b28a5fb-ai-automation-specialist
Fallo: PRIORIDAD A. La publicación pide mid-level 2-5 años, 2+ años construyendo automatizaciones de negocio con portfolio de workflows en vivo,
experiencia con empresas de EE. UU. e inglés C1/C2. El agente no comparó años ni marcó "experiencia con empresas de EE. UU.".
Además dijo que faltaba Airtable/Notion cuando el requisito es "Airtable, Notion o Google Sheets" (alternativas).
Esperado: PRIORIDAD B (faltan años y experiencia con empresas de EE. UU.). Remoto LatAm = ubicación válida.

## Caso 4 - Ofertas leídas que desaparecen (paso4, 2026-11-26)
Fallo: leyó 5 publicaciones, reportó 3 y en Descartadas dijo "ninguna". Faltan "ML/AI Engineer (JobLeads)" y "Docusketch AI ML Engineer".
Fix: regla "cada publicación leída aparece en la lista principal o en Descartadas".

## Caso 6 - Agentics IA, pago por proyecto (evaluar_casos, 2026-11-26)
Regresión introducida por la regla de sueldo mínimo: comparó "USD 300 a 600 por implementación" contra el mínimo MENSUAL de USD 1.500 y descartó.
Fix: el sueldo solo se compara si es mensual o anual; pago por proyecto/hora = "no comparable".
Esperado: B (faltan 2 obligatorios: n8n en producción con evidencia y agente de WhatsApp para un cliente real).

## Caso 7 - Resultados casi todos senior (paso5, 2026-11-26)
Fallo: 3 de 4 ofertas eran senior (una pedía 7+ años y technical lead) y quedaron como C; ninguna A. Cortó con 4 lecturas sin tener A/B.
Fix: consultas con término de seniority, seguir buscando hasta 3 A/B, tope de C (≤5 años mínimos, sin liderazgo), freelance baja un nivel.
Esperado: Senior AI Solutions Engineer (A La C.A.R.T.E.) = DESCARTAR. Agentics = C.

## Caso 8 - Sezzle "Junior Software Engineer with Accounting Experience" (paso5, 2026-11-26)
URL: https://weworkremotely.com/remote-jobs/sezzle-junior-software-engineer-with-accounting-experience-argentina
Fallo: PRIORIDAD A con "Obligatorios que NO cumplo: ninguno". La publicación exige bachelor's degree (Accounting/CS/afín) -> la carrera del CV está en curso;
y "experiencia previa como contador o analista financiero" -> el rol administrativo del CV tiene otro nombre (tareas parecidas = Parcial).
También estiró la categoría ("aceptable dentro de Qué busco") para un rol de Software Engineer.
Fix: reglas 6 (títulos en curso) y 7 (puesto específico = Parcial) en instrucciones.md. Categoría: el usuario sumó "Software/Full-stack Engineer con IA/automatización en las tareas principales". Esperado: B.

## Caso 9 - Provectus archivada / Crossing Hurdles descartada por suposición (paso5, 2026-11-26)
Fallo: Provectus quedó como B aunque la publicación estaba archivada. Crossing Hurdles se descartó por "riesgo" de exigir residencia en EE. UU., sin que la publicación lo dijera.
Fix: archivadas -> Descartadas; ubicación no especificada -> evaluar igual, no descartar por suposición.

## Corrida evaluar_casos --veces 2 (2026-11-26): 9/12
- caso6 Agentics: dio B las 2 veces -> no aplicó la baja por freelance (la regla estaba en el perfil pero nada la forzaba).
  Fix: cálculo explícito en la salida ("Tipo de contratación" + "Prioridad base → ajuste").
- caso8 Sezzle: 1 de 2 dio DESCARTAR (categoría "ninguna"), la otra B -> regla de categoría ambigua (inestable).
  Fix: criterio concreto (a) automatización/LLMs en las tareas o (b) IA como requisito obligatorio. Además en la corrida B listó el tech stack (Golang, AWS, K8s) como requisitos -> regla 8.

## Corrida --veces 3 (2026-11-27): 16/18
- caso1 Loop3 [2]: la evaluación era CORRECTA (DESCARTAR por categoría), pero escribió "Data Platform / Data Engineer" en vez de "ninguna" -> falso negativo del chequeo.
  Fix: la categoría ahora es una lista cerrada (valor exacto).
- caso8 Sezzle [1]: A con 1 "No cumple" (título) + 2 "Parcial". La regla de A ("falta como máximo 1 herramienta puntual") no decía cómo contar los Parcial.
  Fix: A y B definidos contando "No cumple" y "Parcial" explícitamente.

## Paso 6 - evaluar_casos v2 --veces 3 (2026-11-27): 16/18
Las reglas en código funcionaron; el problema pasó a la EXTRACCIÓN (granularidad de requisitos):
- caso5 Finance [3]: listó 31 "obligatorios" mezclando tareas del puesto con requisitos (en la corrida OK fueron 12).
- caso3 Vertu [1]: partió un requisito en dos ("CRMs… or Google Sheets" + "Google Sheets (key skill)") -> 4 No cumple.
Fix: campo `origen` (requisitos | responsabilidades | etiquetas); el código cuenta solo "requisitos". Prompt: un ítem = un requisito.
También en paso6_agente: Virtustant (part-time) salió A con 0 requisitos detectados.
Fix: sin requisitos -> tope B (info insuficiente); "part-time" baja un nivel como freelance.

## Paso 6 - tras fix de origen (2026-11-27): 17/18
- Granularidad resuelta: Finance 3/3 A, Vertu 3/3 B.
- caso1 Loop3 [3]: categoría "Analista funcional o de datos/BI con IA" (debía ser "ninguna"). La prioridad igual salió DESCARTAR por la regla de senior (defensa en profundidad).
Fix: campo `trabajo_principal` ANTES de `categoria` en el schema (el modelo genera los campos en orden: primero describe el trabajo, después clasifica) + exclusiones explícitas en la descripción del campo.

## Paso 7 - primera corrida completa (2026-11-27)
- FullStack cargada 2 veces (LinkedIn + JobLeads, títulos distintos) -> dedupe por palabras del título dentro de la misma empresa.
- Haleon: A con 1 solo requisito detectado y título = encabezado de sección -> MIN_REQUISITOS_PARA_A = 3; descripción del campo puesto; limpieza de texto antes de recortar.
- Bumeran "AI & Automation Builder" (híbrido Escobar) descartado con un motivo de ubicación ambiguo ("fuera de la región") -> el perfil pasó a definir la zona válida como una lista explícita de localidades. Sigue descartado, ahora por la regla correcta.

## Corrida de la demo (perfil de ejemplo, 2026-11-27)
- Whippy: requisitos blandos ("Curious, coachable", "Fast and proactive") marcados "No cumple" y contados para la prioridad.
  Fix: clase "habilidad blanda", excluida del cálculo; el prompt pide marcarlas "Parcial" si no hay evidencia.
- Vixiees: senior con 5 "Parcial" salió C ("match técnico muy alto") porque la regla solo miraba los "No cumple" de herramientas.
  Fix: C senior = lo único que falta son los años y como mucho 1 parcial (MAX_PARCIALES_C).

## evaluar_casos --veces 3 tras blandas/C senior (2026-11-29): 17/18
- caso5 Finance [2]: el modelo etiquetó "senior" una oferta "Mid-level (2-5 years)" que pide 3+ años (que el candidato cumple) -> rama senior -> C.
  Fix: si hay años pedidos, decide el número (>= 4 = senior); la etiqueta solo cuenta si no hay años. Descripción del campo seniority: no deducirlo.

## evaluar_casos --veces 3 con el candidato ficticio (2026-11-29): 17/18
Primera corrida después de reemplazar `datos/` por el candidato ficticio de ejemplo (6 casos × 3 ejecuciones, gpt-5-mini). Es un chequeo de estabilidad sobre un conjunto curado, no una medida de accuracy general.
- caso1 Loop3 3/3 DESCARTAR (categoría "ninguna"), caso3 Vertu 3/3 B, caso5 Finance 3/3 A, caso6 Agentics 3/3 C, caso7 Senior lead 3/3 DESCARTAR.
- caso8 Sezzle [2]: DESCARTAR por categoría "ninguna". Los requisitos salieron igual que en las corridas OK (8 obligatorios, 1 No cumple = título en curso), así que sin el deal-breaker de categoría habría sido B.
  El `trabajo_principal` decía "software/backend para procesos financieros, incluyendo automatización y conciliaciones": cumple el criterio (a) de "Software/Full-stack Engineer con IA" (y el (b): la oferta exige experiencia con Claude/LLMs), pero la exclusión "Backend = ninguna" de la descripción del campo pesó más. Es la misma inestabilidad de categoría que este caso ya mostró el 2026-11-26.
  Fix propuesto (aplicado en la corrida siguiente): en la descripción de `categoria`, evaluar primero los criterios (a)/(b) y aclarar que la exclusión "Backend" no aplica cuando se cumplen.

## evaluar_casos --veces 3 tras fix de categoría backend/IA (2026-11-29): 18/18
Fix: la descripción del campo `categoria` (modelos.py) decía "Backend = 'ninguna'" sin condiciones, y eso podía pisar los criterios positivos de "Software/Full-stack Engineer con IA".
Ahora distingue backend/software tradicional sin IA relevante ('ninguna') de software/backend donde IA, LLMs, agentes o automatización de procesos son parte explícita del rol (tareas o requisito obligatorio, no solo deseables). Las exclusiones de data engineering, DevOps y QA no cambiaron, ni las reglas de decidir.py ni los resultados esperados.
- 6 casos × 3 ejecuciones (gpt-5-mini), candidato ficticio de ejemplo: 18/18. Loop3 3/3 DESCARTAR con categoría "ninguna"; Vertu 3/3 B; Finance 3/3 A; Agentics 3/3 C; Senior lead 3/3 DESCARTAR; Sezzle 3/3 B con categoría "Software/Full-stack Engineer con IA".
- Es un chequeo de estabilidad sobre un conjunto curado de casos difíciles, no una medida de accuracy general del agente.
