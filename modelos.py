"""
Modelos de datos (Pydantic) = el "contrato" entre el modelo y el código.

El LLM completa estos campos (extracción + juicio sobre cada requisito).
El código (decidir.py) usa los campos para calcular la prioridad.
Con salida estructurada, la API GARANTIZA que la respuesta respeta este schema:
no hay que parsear texto con regex.
"""
from typing import Literal

from pydantic import BaseModel, Field

Categoria = Literal[
    "IA y agentes",
    "Automatización con IA / RPA",
    "AI Ops / procesos con IA",
    "Implementación / FDE / Solutions con IA",
    "Analista funcional o de datos/BI con IA",
    "Software/Full-stack Engineer con IA",
    "ninguna",
]


class Requisito(BaseModel):
    descripcion: str = Field(description="El requisito tal como lo pide la oferta, resumido.")
    origen: Literal["requisitos", "responsabilidades", "etiquetas"] = Field(
        description="requisitos = ítem de la sección de requisitos/qualifications ('What we look for', 'Requirements', "
        "'Requisitos', 'Experiencia'); responsabilidades = tarea del puesto ('What you'll do', 'Responsibilities'); "
        "etiquetas = skills sueltos o 'key skills' fuera de la lista de requisitos. SOLO 'requisitos' cuenta para la prioridad."
    )
    tipo: Literal["obligatorio", "deseable"]
    clase: Literal["herramienta", "años", "título", "experiencia en puesto o dominio", "idioma", "habilidad blanda", "otro"] = Field(
        description="herramienta = tecnología o skill técnico concreto; años = cantidad de experiencia; "
        "título = estudios formales; experiencia en puesto o dominio = 'como contador', 'con empresas de EE. UU.', "
        "'agente de WhatsApp en producción'; habilidad blanda = rasgo personal o actitud "
        "('curioso', 'proactivo', 'buena comunicación', 'low-ego', 'organizado'), que un CV no puede probar."
    )
    estado: Literal["Cumple", "Parcial", "No cumple"]
    evidencia: str = Field(description="Cita breve del CV/perfil que lo respalda, o 'sin evidencia'.")


class Evaluacion(BaseModel):
    puesto: str = Field(description="Título de la publicación (el nombre del puesto), NO un encabezado de sección como 'Qué vas a hacer'.")
    empresa: str = Field(description="Empresa que contrata. Si publica una agencia o portal y se nombra al cliente, el cliente.")
    publicacion_activa: bool = Field(description="false si la publicación está archivada, cerrada o vencida.")
    trabajo_principal: str = Field(
        description="En una oración, qué hace esta persona día a día según las tareas de la oferta "
        "(p. ej. 'construir pipelines de datos y warehouse', 'armar automatizaciones con n8n para clientes'). "
        "Completalo ANTES de elegir la categoría."
    )
    categoria: Categoria = Field(
        description="Categoría según trabajo_principal. Data Engineer / Data Platform / pipelines / warehouse / "
        "DevOps / QA = 'ninguna' (no son 'Analista de datos/BI', aunque usen SQL o Python). "
        "Backend o software tradicional, sin IA relevante en el rol = 'ninguna'. Pero si el núcleo es desarrollar software "
        "y la IA, los LLMs, los agentes o la automatización de procesos de negocio son parte explícita del rol (en las tareas "
        "o como requisito obligatorio, no solo en deseables) = 'Software/Full-stack Engineer con IA', aunque sea backend. "
        "'Analista ... con IA' es para quien ANALIZA datos o procesos de negocio, no para quien construye infraestructura."
    )
    seniority: Literal["junior", "semi-senior", "senior", "no especifica"] = Field(
        description="Como lo dice la publicación: 'mid-level' o 'semi senior' = semi-senior. No lo deduzcas de los años."
    )
    anios_minimos_pedidos: int | None = Field(
        description="Mínimo de años de experiencia pedidos (el número más bajo del rango). null si no pide."
    )
    exige_liderazgo: bool = Field(description="true si exige liderar equipos: tech lead, manager, arquitecto a cargo.")
    tipo_contratacion: Literal["full time empleado", "full time contractor", "part-time", "por proyecto/freelance", "no especifica"]
    ubicacion_cita: str = Field(description="Cita breve de la publicación sobre ubicación/modalidad, o 'no especifica'.")
    ubicacion_valida: Literal["sí", "no", "no especifica"] = Field(
        description="'no' si exige residencia en USA/Canadá/UE (incluye 'remoto solo UE'), mudarse, "
        "o presencial/híbrido fuera de la zona válida definida en el perfil. 'no especifica' si la publicación no lo dice."
    )
    fecha_publicacion: str = Field(
        description="Fecha de publicación si aparece (AAAA-MM-DD, o texto como 'hace 3 días'), o 'no especifica'."
    )
    sueldo_texto: str = Field(description="Lo que publica sobre el pago, o 'no especifica'.")
    sueldo_usd_mensual_max: float | None = Field(
        description="SOLO si el pago es MENSUAL o ANUAL en USD: máximo del rango expresado por mes (anual / 12). "
        "null si no publica, si es por proyecto/hora/tarea, o si está en otra moneda."
    )
    requisitos: list[Requisito]
    anios_relevantes: float = Field(description="Años del candidato en roles cuyo trabajo principal coincide con la oferta.")
    detalle_anios: str = Field(description="La cuenta de años, rol por rol.")
    motivo: str = Field(description="Una oración: por qué encaja o no.")


class PerfilEmpresa(BaseModel):
    """Lo que devuelve el subagente investigador de empresas."""
    empresa: str
    es_intermediario: bool = Field(
        description="true si es agencia de staffing/reclutamiento o plataforma de empleo que publica para un cliente."
    )
    cliente_final: str = Field(description="Empresa cliente si es intermediario y se puede saber; si no, 'no encontrado'.")
    que_hace: str = Field(description="Qué hace la empresa, en una oración.")
    tamanio: str = Field(description="Cantidad aproximada de empleados, o 'no encontrado'.")
    sede: str = Field(description="País/ciudad de la sede, o 'no encontrado'.")
    etapa_financiamiento: str = Field(description="Bootstrapped, Seed, Serie A..., pública, o 'no encontrado'.")
    uso_de_ia: str = Field(description="Cómo usa IA la empresa o su producto, o 'no encontrado'.")
    contrata_en_latam: Literal["sí", "no", "no encontrado"]
    senales_positivas: list[str]
    alertas: list[str] = Field(
        description="Red flags concretas con su fuente: reseñas negativas, despidos, quejas de pagos, empresa sin información verificable."
    )
    fuentes: list[str] = Field(description="URLs consultadas.")
