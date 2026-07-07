from __future__ import annotations

from fastapi import FastAPI

from .api.v1.router import api_router
from .core.config import Settings, get_settings
from .core.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings)

    app = FastAPI(
        title=app_settings.project_name,
        version="0.1.0",
    )
    app.include_router(api_router, prefix=app_settings.api_v1_prefix)
    return app


app = create_app()
