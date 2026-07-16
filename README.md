# Flowcraft_AI

## Overview

**FlowCraft AI** is an AI-powered ETL/ELT pipeline builder for **Databricks** that automates the entire data engineering workflow—from source discovery to deployment. It uses a multi-phase orchestration pattern with specialized LLM agents to design, validate, and deploy enterprise-grade data pipelines, mitigating critical pain points like data quality corruption, silent schema drift, API timeouts, and complex HIPAA/GDPR compliance requirements.

### What It Solves

- **Data Quality & Corruption**: Automated profiling and quality checks built into the pipeline
- **Schema Drift Detection**: Dedicated agent identifies and proposes handling strategies for schema changes
- **Source Discovery**: Intelligent discovery of data sources (DBs, APIs, files, streams) with profiling
- **Compliance**: Guides data governance, PII/HIPAA/GDPR masking, and audit trails
- **Pipeline Generation**: Auto-generates production-ready Databricks notebooks, SQL scripts, and Databricks Asset Bundle (DAB) configurations
- **CI/CD Ready**: Generates GitHub Actions workflows for bundle validation and deployment

---

## Architecture

### Stack

- **Language(s):** Python 43% + HTML 57% (frontend templates)
- **Framework / Runtime:** FastAPI + Uvicorn
- **Notable Libraries:** 
  - `openai` (AzureOpenAI client for LLM agent orchestration)
  - `pydantic` (request/response schemas)
  - `nbformat` (Jupyter notebook generation)
  - `pandas` (dataset profiling)
  - `python-dotenv` (configuration)

### How It's Organized

```
app/
  main.py                           FastAPI server with REST endpoints
  schemas.py                        Pydantic models (RunRequest, AgentOutput, RunResponse)
  orchestrator.py                   Full-pipeline orchestration (all 6 agents in sequence)
  orchestrator_phased.py            Two-phase orchestration (Phase1: discovery, Phase2: impl.)
  
  llm.py                            AzureOpenAI client wrapper (DIAL endpoint integration)
  memory.py                         LLM-based summarization between agent phases
  artifact_writer.py                Writes Databricks notebooks, SQL, DAB configs, GitHub Actions
  job_store.py                      In-memory job tracking (status, outputs, artifacts)
  dataset_profiler.py               CSV/JSON file profiling (schema, null rates, samples)
  
  agents/                           Agent system prompts (Markdown-based)
    refinement.agent.md             Refines user story, clarifies scope
    source_discovery.agent.md       Discovers and profiles data sources
    schema_drift.agent.md           Detects schema changes, proposes handling
    transformation.agent.md         Designs data transformations (SQL + Python)
    trust_quality.agent.md          Defines data quality rules and SLAs
    deployment.agent.md             Plans Databricks and CI/CD deployment
  
  templates/
    index.html                      Web UI for pipeline builder

generated/
  runs/                             Output directory for pipeline artifacts per run
    {run_id}/
      {agent}.md                    LLM output per agent
      04_transform/
        notebooks/pipeline_transform.ipynb    Generated Jupyter notebook
        sql/query_*.sql                       SQL extraction queries
      06_deploy/
        databricks.yml              DAB bundle config
        resources/jobs.yml          DAB job definition
        generated_pipeline/         Notebook copy for bundle deployment
        .github/workflows/          GitHub Actions CI/CD workflow

requirements.txt                    Python dependencies
.env                                Configuration (DIAL API key, endpoint, model)
```

### How It Fits Together

1. **User submits request** via FastAPI endpoint (`POST /api/run_async` or `/api/run_phase1`)
   - Request contains: user story, constraints, known sources, drift inputs
   
2. **Orchestrator runs agents in sequence** (or phases):
   - Each agent receives system prompt (from `app/agents/*.agent.md`) + user context
   - LLM (Azure OpenAI via DIAL) processes agent instructions
   - Agent output is persisted and summarized for next agent
   
3. **Artifact generation** (triggered at specific agent milestones):
   - **transformation agent** → Jupyter notebook + SQL scripts
   - **deployment agent** → Databricks.yml, jobs.yml, GitHub Actions workflow
   
4. **Job status tracking** via in-memory store:
   - UI polls `/api/status/{run_id}` to track progress
   - Status progresses: `queued` → `running` → `done` (or `error`)

5. **Artifacts are written to `generated/runs/{run_id}/`** and returned to user

---

## How to Run It

### Prerequisites

- Python 3.10+
- Azure OpenAI API credentials (DIAL endpoint)
  - Set `.env` variables: `DIAL_API_KEY`, `DIAL_ENDPOINT`, `DIAL_API_VERSION`, `DIAL_DEPLOYMENT`

### Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure .env with your DIAL credentials
cp .env.example .env
# Edit .env and add your DIAL_API_KEY

# Start the FastAPI server
python -m uvicorn app.main:app --reload

# Open browser to http://localhost:8000
# Or test via curl:
curl -X POST http://localhost:8000/api/run_async \
  -H "Content-Type: application/json" \
  -d '{
    "user_story": "Ingest daily customer transactions from Oracle and apply real-time deduplication and masking",
    "constraints": "Latency < 1 hour, PII masks required",
    "known_sources": "Oracle DB: SALES_DB.TRANSACTIONS",
    "drift_inputs": "Schema changes expected quarterly"
  }'
```

### API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/` | Web UI (HTML) |
| `GET` | `/health` | Health check |
| `POST` | `/api/run_async` | Start async pipeline (returns `run_id`) |
| `GET` | `/api/status/{run_id}` | Poll job status and artifacts |
| `POST` | `/api/run_phase1` | Run discovery phase only (source discovery + refinement) |
| `POST` | `/api/run_phase2/{run_id}` | Run implementation phase (schema drift → deployment) |
| `GET` | `/api/dial_ping` | Test LLM connectivity |

### Output

Each run produces:
- **Markdown files**: Agent outputs (exploration, decisions, specs)
- **Jupyter notebook**: `04_transform/notebooks/pipeline_transform.ipynb` (executable Python + SQL)
- **SQL files**: `04_transform/sql/query_*.sql` (extraction queries)
- **Databricks Asset Bundle**: `06_deploy/databricks.yml`, `resources/jobs.yml`
- **GitHub Actions workflow**: `.github/workflows/databricks-bundle.yml` (CI/CD pipeline)

---

## Agents & Workflow

The pipeline uses **6 agents** that run in sequence (or grouped by phase):

| Phase | Agent | Purpose | Output |
|-------|-------|---------|--------|
| 1 | **refinement** | Clarify requirements, scope, constraints | Refined user story & acceptance criteria |
| 1 | **source_discovery** | Find and profile data sources | Schema, profiling, ingestion specs, discovery queries |
| 2 | **schema_drift** | Detect & handle schema evolution | Drift detection rules, evolution strategy |
| 2 | **transformation** | Design data transformations | SQL + Python code (embedded in notebook) |
| 2 | **trust_quality** | Define QA/SLA rules | Data quality assertions, SLAs, monitoring |
| 2 | **deployment** | Plan Databricks + CI/CD | DAB config, GitHub Actions workflow |

**Phase1** + **Phase2** split allows human review between discovery and implementation.

---

## Configuration

Create or edit `.env`:

```bash
# Azure OpenAI (DIAL endpoint)
DIAL_API_KEY=<your-api-key>
DIAL_ENDPOINT=https://ai-proxy.lab.epam.com
DIAL_API_VERSION=2025-04-01-preview
DIAL_DEPLOYMENT=gpt-5-mini-2025-08-07

# Optional: Local LLM (Ollama)
# OLLAMA_URL=http://127.0.0.1:11434
# OLLAMA_MODEL=llama3.1:8b

# Optional: OpenAI
# OPENAI_API_KEY=<your-key>
# OPENAI_MODEL=gpt-4o-mini
```

---

## Development

### Run Tests

```bash
# (No tests currently; add pytest as needed)
```

### Project Structure Notes

- **Agent prompts** are stored as Markdown files in `app/agents/` to keep them readable and versionable
- **Artifact writers** encapsulate Databricks/DAB/GitHub Actions generation logic
- **Two orchestration modes**:
  - `orchestrator.py` - Full pipeline (all agents in one call)
  - `orchestrator_phased.py` - Two-phase (discovery, then implementation)

### Key Design Decisions

- **Phased execution**: Allows human review and iteration before code generation
- **Memory/summarization**: Each agent receives a concise summary of prior agent outputs to maintain context
- **LLM-driven**: All logic (discovery, drift detection, transformation) is LLM-generated; prompts are customizable
- **Databricks-first**: Output is optimized for Databricks notebooks, Delta Lake, Databricks Asset Bundles

---

## Try Asking

- "How do I customize the agent prompts to focus on specific data domains (e.g., financial, healthcare)?"
- "Can I integrate with existing Databricks workspaces for live source profiling instead of static inputs?"
- "What telemetry or monitoring should I add to track agent performance and LLM token costs?"
