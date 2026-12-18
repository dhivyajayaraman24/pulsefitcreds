"""FastAPI preview application for PulseFitCreds."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for service readiness checks."""

    status: Literal["ok"]


app = FastAPI(
    title="PulseFitCreds API",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
)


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
