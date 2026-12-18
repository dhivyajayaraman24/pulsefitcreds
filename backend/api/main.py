"""FastAPI preview application for PulseFitCreds."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from api.auth import router as auth_router
from api.db import initialize_database


class HealthResponse(BaseModel):
    """Response schema for service readiness checks."""

    status: Literal["ok"]


app = FastAPI(
    title="PulseFitCreds API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
)
app.include_router(auth_router)


@app.on_event("startup")
async def startup() -> None:
    """Prepare local preview persistence when no database is configured."""

    await initialize_database()


@app.get(
    "/api/health",
    response_model=HealthResponse,
    status_code=200,
    summary="Check API health",
    tags=["system"],
)
async def health() -> HealthResponse:
    """Return readiness status without exposing protected data."""

    return HealthResponse(status="ok")
