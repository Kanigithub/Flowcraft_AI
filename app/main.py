from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import HTMLResponse,Response
from fastapi.templating import Jinja2Templates
from pathlib import Path
from dotenv import load_dotenv
from uuid import uuid4

from .schemas import RunRequest
from .orchestrator import run_pipeline
from .job_store import create, get, update
from .orchestrator_phased import run_agents, PHASE1, PHASE2

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.cache = {}  # prevents: cannot use 'tuple' as a dict key

app = FastAPI(title="FlowCraft AI- ETL/ELT Builder (Databricks)")

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/favicon.ico")
def favicon():
    return Response(status_code=204)

@app.get("/api/status/{run_id}")
def status(run_id: str):
    job = get(run_id)
    if not job:
        return {"error": "not_found"}
    return {
        "run_id": job.run_id,
        "status": job.status,
        "current_agent": job.current_agent,
        "outputs": job.outputs,
        "artifacts_written": job.artifacts,
        "error": job.error,
    }

def _run_job(run_id: str, inputs: dict):
    def progress_cb(status: str, current_agent: str | None, outputs, artifacts):
        update(run_id, status=status, current_agent=current_agent, outputs=outputs, artifacts=artifacts)

    try:
        update(run_id, status="running")
        rid, outputs, artifacts = run_pipeline(inputs, progress_cb=progress_cb)
        # keep original run_id stable in UI
        update(run_id, status="done", current_agent=None, outputs=outputs, artifacts=artifacts)
    except Exception as e:
        update(run_id, status="error", error=str(e), current_agent=None)

@app.post("/api/run_async")
def run_async(req: RunRequest, bg: BackgroundTasks):
    run_id = uuid4().hex
    create(run_id)
    bg.add_task(_run_job, run_id, req.model_dump())
    return {"run_id": run_id}

@app.get("/api/dial_ping")
def dial_ping():
    from .llm import run_llm
    return {"reply": run_llm("ping", "Reply with exactly 'pong'.", "pong?")}


@app.post("/api/run_phase1")
def run_phase1(req: RunRequest):
    run_id, outputs, artifacts = run_agents(req.model_dump(), PHASE1)
    return {"run_id": run_id, "outputs": outputs, "artifacts_written": artifacts}

@app.post("/api/run_phase2/{run_id}")
def run_phase2(run_id: str, req: RunRequest):
    run_id, outputs, artifacts = run_agents(req.model_dump(), PHASE2, run_id=run_id)
    return {"run_id": run_id, "outputs": outputs, "artifacts_written": artifacts}