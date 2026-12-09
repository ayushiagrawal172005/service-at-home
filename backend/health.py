"""Health check used by the CLI, the web app and monitoring."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.core.database import Database, get_database

router = APIRouter(prefix="/api", tags=["health"])


class HealthReport(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["up", "down"]


@router.get("/health")
def check_health(database: Annotated[Database, Depends(get_database)]) -> HealthReport:
    if database.is_reachable():
        return HealthReport(status="ok", database="up")
    return HealthReport(status="degraded", database="down")
