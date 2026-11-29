# AI Job Search Agent

An AI agent that searches the web for current job openings, evaluates each one against a candidate profile, researches the hiring companies in parallel, and files new matches into a Google Sheet — twice a week, unattended.

Built step by step as a hands-on study of agent fundamentals: **model calls, instructions vs. context, tools, the agent loop, limits, structured outputs, evals and sub-agents.**

**▶ Live replay demo:** [agente-busqueda-muestra-demo.vercel.app](https://agente-busqueda-muestra-demo.vercel.app/) — a step-by-step replay of a recorded run against the fictional sample candidate profile (no API calls).

> **Sample data:** the CV and preferences in `datos/` are a **fictional sample candidate profile**. They do not describe a real person; they exist so the agent, the eval cases and the demo have realistic input.

---

## How it works

```mermaid
flowchart LR
    A[Search agent<br/>OpenAI Agents SDK] -->|buscar_ofertas| T[Tavily search<br/>+ URL filters]
    A -->|evaluar_publicacion| E[Extractor LLM<br/>structured output]
    E --> D[decidir.py<br/>deterministic rules]
    D -->|A / B / C| S[Company research<br/>sub-agents in parallel]
    S --> P[Google Sheet<br/>'Bandeja agente' tab]
    D -->|DESCARTAR| R[Report]
    P --> R
    G[GitHub Actions<br/>Mon & Thu] -.-> A
```

1. **Search agent** — decides what to search and which postings to evaluate (short queries, seniority terms, stops at 3 good matches or when its budget runs out).
2. **Extraction (LLM)** — reads a posting and returns a validated `Evaluacion` object: role category, seniority, location validity, contract type, salary normalized to USD/month, and every requirement tagged *meets / partial / doesn't meet* with evidence from the CV.
3. **Decision (code)** — `decidir.py` turns those fields into a priority (A / B / C / DISCARD). Same input → same output, always.
4. **Company research (sub-agents)** — one agent per company, run concurrently with `asyncio.gather`, each with its own tools and budget. Flags staffing agencies and red flags, with sources.
5. **Sheet** — appends new matches to a review tab, de-duplicating against every tab (by link, and by title similarity within the same company across job boards).

## Design decisions

| Decision | Why |
|---|---|
| **The LLM extracts, code decides** | Early versions let the model compute priorities; most failures were *arithmetic* (counting missing requirements, applying downgrades). Moving the rules to Python made results stable and testable without API calls. |
| **Field order as reasoning** | `trabajo_principal` comes *before* `categoria` in the schema, so the model describes the day-to-day work before classifying it. This fixed recurring "data engineer → data analyst" misclassifications. |
| **Limits live in code, not prompts** | `max_turns`, per-tool budgets, and a read-only toolset. There is no tool to apply or send a CV — the agent can't do it even if a prompt says so. |
| **Deterministic filters before the model** | Profile pages, company cards and social posts are dropped by URL rules; page noise is stripped before truncation. |
| **Fail soft** | A failed page, evaluation, sub-agent or sheet write never loses the rest of the run; the report is always saved. |

## Evaluation

- **`evaluar_casos.py`** — 6 frozen real job postings that previously broke the agent, each run 3× against the fictional sample candidate to catch instability. It is a regression check on a small curated set, not a general accuracy measure. Latest run (2026-11-29): **18/18** (6 cases × 3 runs), logged with every earlier run in `casos/casos.md`.
- **`test_decidir.py`** — 31 unit tests for the priority rules (no API).
- **`test_planilla.py`** — sheet logic against an in-memory fake spreadsheet (no Google API).
- **`casos/casos.md`** — a log of every failure found, why it happened, and the fix.

## Stack

Python · OpenAI Agents SDK · OpenAI Responses API (structured outputs) · Pydantic · Tavily · gspread · GitHub Actions

## Project structure

```
agente_busqueda.py   search agent (loop, tools, budgets)
evaluador.py         LLM extraction with structured output
modelos.py           Pydantic contracts (Evaluacion, PerfilEmpresa)
decidir.py           deterministic priority rules
investigador.py      company-research sub-agents (parallel)
planilla.py          Google Sheets writer with de-duplication
buscar_y_guardar.py  full pipeline (what CI runs)
traza.py             run recording for the replay demo
prompts/             instructions (how to work)
datos/               fictional sample candidate: CV + profile (context)
casos/ ofertas/      eval cases and frozen postings
paso1.py … paso6.py  the learning path, one concept per step
```

## Learning path

| Step | Concept |
|---|---|
| `paso1.py` | A single model call: CV + posting → "do I fit?" |
| `paso2.py` | Separate **instructions** (how to work) from **context** (who I am) |
| `paso3.py` | **Tools**: functions + schemas the model can request |
| `paso4.py` | **The loop**, by hand: feed tool results back until the model answers |
| `paso5.py` | **Agents SDK + limits**: max turns, budgets, read-only actions |
| `paso6.py` | **Structured output + rules in code** |
| `buscar_y_guardar.py` | **Sub-agents**, persistence and scheduling |

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env          # OPENAI_API_KEY, TAVILY_API_KEY (+ Google Sheet settings)
python test_decidir.py        # rules, no API
python evaluar_casos.py       # eval cases
python buscar_y_guardar.py --sin-planilla   # full run without writing to Sheets
```

Google Sheets + scheduled runs: see `SETUP.md`. Prompts and code comments are in Spanish.
