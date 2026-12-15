"""Single-container FastAPI application serving Tools A-E, mock DPI, voice, and frontend."""

from pathlib import Path
from typing import Literal
from fastapi import Depends, FastAPI, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from backend.routers import cognis, economics, mock_dpi, superflow, voice
from backend.state_store import StateStore
from backend.tools import (
    tool_a_consent,
    tool_b_policy,
    tool_c_cashflow,
    tool_d_bcri,
    tool_e_dossier,
)
from backend.tools.tool_a_consent import get_state_store

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = REPO_ROOT / "frontend"


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    sqlite_status: Literal["ready"]
    version: Literal["1.3.0"]


app = FastAPI(
    title="BharatCredit Deterministic Core",
    version="1.3.0",
)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check(
    store: StateStore = Depends(get_state_store),
) -> HealthResponse:
    _ = store.db_path
    return HealthResponse(status="ok", sqlite_status="ready", version="1.3.0")


app.include_router(tool_a_consent.router)
app.include_router(tool_b_policy.router)
app.include_router(tool_c_cashflow.router)
app.include_router(tool_d_bcri.router)
app.include_router(tool_e_dossier.router)
app.include_router(mock_dpi.router)
app.include_router(mock_dpi.doc_audit_router)
app.include_router(cognis.router)
app.include_router(economics.router)
app.include_router(voice.router)
app.include_router(superflow.router)

@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    return Response(status_code=204)


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
