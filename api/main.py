import json
import logging
import secrets
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.schemas import Credentials, ResearchRequest
from api.utils import auth
from database.database import get_database
from src.orchestration.orchestrator import LimitReached, Orchestrator
from src.utils.cache import cache
from src.utils.helpers import clean_topic, env_value

logger = logging.getLogger(__name__)


def allowed_origins() -> list:
    value = env_value("ALLOWED_ORIGINS")
    try:
        return json.loads(value) if value else ["http://localhost:8501"]
    except ValueError:
        return [origin.strip() for origin in value.split(",")]


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_database().close_open_runs()
    yield


app = FastAPI(title="AI Research Orchestrator API", version="2.0.0", lifespan=lifespan,
              description="Five agents search, analyse, check, draw and write. Register, log in, and paste the "
                          "`access_token` under **Authorize** to start research.")
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins(), allow_methods=["GET", "POST", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])


def current_account(token: HTTPAuthorizationCredentials = Depends(HTTPBearer(auto_error=False))) -> dict:
    account_id = auth.read_token(token.credentials) if token else None
    account = get_database().find_account(account_id=account_id) if account_id else None
    if not account:
        raise HTTPException(401, "Please log in.", {"WWW-Authenticate": "Bearer"})
    return account


def own_run(run_id: str, account: dict = Depends(current_account)) -> dict:
    run = get_database().get_run(run_id, account["id"])
    if not run:
        raise HTTPException(404, "This research run does not exist.")
    return run


@app.get("/")
def root():
    return {"service": app.title, "version": app.version, "docs": "/docs"}


@app.get("/health")
def health():
    database = get_database()
    if not database.is_up():
        raise HTTPException(503, "The database does not answer.")
    return {"status": "healthy", "database": database.kind, "cache": cache.kind}


@app.post("/auth/register", status_code=201)
def register(credentials: Credentials):
    try:
        return auth.register(get_database(), credentials.email, credentials.password)
    except auth.AuthError as error:
        raise HTTPException(400, str(error)) from None


@app.post("/auth/login")
def login(credentials: Credentials):
    try:
        account = auth.login(get_database(), credentials.email, credentials.password)
    except auth.AuthError as error:
        raise HTTPException(401, str(error)) from None
    return {"access_token": auth.create_token(account["id"]), "token_type": "bearer"}


@app.get("/auth/me")
def me(account: dict = Depends(current_account)):
    return {"id": account["id"], "email": account["email"]}


@app.get("/agents")
def agents():
    orchestrator = Orchestrator()
    model = orchestrator.language_model
    return {"ai": model.provider if model else None,
            "agents": [{"name": agent.name, "role": agent.role} for agent in orchestrator.agents]}


@app.post("/research/start", status_code=202)
def start_research(request: ResearchRequest, tasks: BackgroundTasks, account: dict = Depends(current_account)):
    try:
        topic = clean_topic(request.topic)
        subtopics = [clean_topic(subtopic) for subtopic in request.subtopics if subtopic.strip()]
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    run_id = f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(4)}"
    get_database().save_run(run_id, account["id"], topic, "running", "Waiting to start")
    tasks.add_task(do_research, run_id, account["id"], topic, subtopics, request.depth, request.citation_style)
    return {"id": run_id, "status": "running"}


async def do_research(run_id: str, account_id: int, topic: str, subtopics: list, depth: str, style: str) -> None:
    database = get_database()

    def on_step(name: str, text: str) -> None:
        database.save_run(run_id, account_id, topic, "running", f"{name} {text or 'is working'}")

    try:
        result = await Orchestrator().run(topic, subtopics, depth, style, on_step, run_id)
        step = "Finished" if result["status"] == "completed" else result["message"]
        database.save_run(run_id, account_id, topic, result["status"], step, result)
    except LimitReached as error:
        database.save_run(run_id, account_id, topic, "failed", str(error))
    except Exception:
        logger.exception("Research run %s failed", run_id)
        database.save_run(run_id, account_id, topic, "failed", "Something went wrong. Please try again.")


@app.get("/research/history")
def history(account: dict = Depends(current_account)):
    return [{key: run[key] for key in ("id", "topic", "status", "created")}
            for run in get_database().list_runs(account["id"])]


@app.get("/research/{run_id}/status")
def research_status(run: dict = Depends(own_run)):
    return {key: run[key] for key in ("id", "status", "step")}


@app.get("/research/{run_id}")
def research(run: dict = Depends(own_run)):
    hidden = ("folder", "documents", "charts")      # paths on the server
    result = run["result"] and {key: value for key, value in run["result"].items() if key not in hidden}
    return {**run, "result": result}


@app.get("/research/{run_id}/report", response_class=PlainTextResponse)
def report(run: dict = Depends(own_run)):
    if run["status"] != "completed":
        raise HTTPException(409, "This run has no report.")
    return PlainTextResponse(run["result"]["report"], media_type="text/markdown")


@app.get("/research/{run_id}/report.pdf", response_class=FileResponse)
def report_pdf(run: dict = Depends(own_run)):
    path = Path(run["result"]["documents"]["pdf"]) if run["status"] == "completed" else None
    if not path or not path.exists():
        raise HTTPException(404, "This run has no PDF.")
    return FileResponse(path, media_type="application/pdf", filename="research_report.pdf")


@app.delete("/research/{run_id}", status_code=204)
def delete(run: dict = Depends(own_run), account: dict = Depends(current_account)):
    get_database().delete_run(run["id"], account["id"])
