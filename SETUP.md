# Setup: Google Sheets + GitHub Actions

## 1. Service account de Google (una sola vez, ~10 min)
1. Entrá a https://console.cloud.google.com/ y creá un proyecto (ej. `agente-busqueda`).
2. Menú **APIs y servicios → Biblioteca** → buscá **Google Sheets API** → **Habilitar**.
3. **APIs y servicios → Credenciales → Crear credenciales → Cuenta de servicio**. Nombre: `agente-busqueda`. Sin roles. Listo.
4. Entrá a la cuenta de servicio → pestaña **Claves → Agregar clave → Crear clave nueva → JSON**. Se descarga un archivo.
5. Guardalo como `credenciales/service_account.json` en esta carpeta (está en `.gitignore`: no se sube).
6. Abrí el JSON, copiá el `client_email` (termina en `iam.gserviceaccount.com`).
7. En tu planilla "tu planilla de búsqueda": **Compartir** → pegá ese email → **Editor** → sin notificar.
8. En tu `.env` agregá `GOOGLE_SHEET_ID` y `GOOGLE_SERVICE_ACCOUNT_FILE` (ver `.env.example`).

Prueba local: `python buscar_y_guardar.py` -> tiene que crear la pestaña **Bandeja agente**.

## 2. Repo en GitHub
1. `datos/` trae un candidato ficticio de ejemplo. Si lo reemplazás por tu CV y perfil reales, usá un repo **privado**.
2. Antes del primer push, revisá que `git status` NO muestre `.env` ni `credenciales/`.

## 3. Secrets del repo
En GitHub: **Settings → Secrets and variables → Actions → New repository secret**:

| Nombre | Valor |
|---|---|
| `OPENAI_API_KEY` | tu key de OpenAI |
| `TAVILY_API_KEY` | tu key de Tavily |
| `GOOGLE_SHEET_ID` | `TU_GOOGLE_SHEET_ID` |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | el CONTENIDO completo del archivo JSON |

Opcional, en la pestaña **Variables**: `OPENAI_MODEL` (si no, usa `gpt-5-mini`).

## 4. Probar
**Actions → Búsqueda de empleo → Run workflow**. Al terminar, el reporte aparece en el resumen de la corrida y como artefacto descargable; las ofertas nuevas, en la pestaña "Bandeja agente".

Se corre solo lunes y jueves ~08:17 (hora Argentina). GitHub puede demorarlo unos minutos, y desactiva los workflows programados si el repo pasa 60 días sin commits.
