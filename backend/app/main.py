"""FastAPI application entry point.

Structure follows docs/ARCHITECTURE.md section 4 (backend modular monolith):
API routers live under ``app/api``, configuration under ``app/core``.
Domain/application/infrastructure packages are materialized by their own
phases (section 4: folders are a starting point; avoid over-layering).
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import health
from app.core.config import Settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI app. ``settings`` defaults to values loaded from the repo-root .env."""
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Log non-secret configuration only; never log tokens or API keys.
        logger.info(
            "starting app_env=%s host=%s port=%s llm_enabled=%s",
            settings.app_env,
            settings.app_host,
            settings.app_port,
            settings.llm_enabled,
        )
        yield

    app = FastAPI(title="RepoLens API", version="0.1.0", lifespan=lifespan)
    app.include_router(health.router)
    return app


app = create_app()
