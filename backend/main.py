"""Builds the web application."""

from fastapi import FastAPI

from backend import health
from backend.core.config import Settings
from backend.core.database import Database


def create_app(database: Database) -> FastAPI:
    app = FastAPI(title="Service at Home API", version="0.1.0")
    app.state.database = database
    app.include_router(health.router)
    return app


app = create_app(Database(Settings.from_environment().database_url))
