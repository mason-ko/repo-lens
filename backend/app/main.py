"""FastAPI application entry point.

Structure follows docs/ARCHITECTURE.md section 4 (backend modular monolith):
API routers live under ``app/api``, configuration under ``app/core``.
Domain/application/infrastructure packages are materialized by their own
phases (section 4: folders are a starting point; avoid over-layering).

Phase 1-3 wiring (decisions recorded in the Phase 1-3 implementer report):

- ``app.state.settings`` is set at app creation; ``app.state.engine`` and
  ``app.state.session_factory`` are built in lifespan startup (from
  ``Settings.database_url``) and the engine is disposed on shutdown —
  per-app state instead of a module-level lazy singleton, so ``create_app``
  stays side-effect free and tests can override ``get_session``.
- CORS allows the dev frontend origins only, without credentials
  (PROJECT_CONTEXT.md section 7.2 decision 4).
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    analysis,
    comparison,
    decision,
    evaluation,
    evidence,
    health,
    reevaluation,
    repositories,
)

# ``settings`` is aliased (ruff isort keeps ``as`` imports in their own
# statement): ``create_app``'s ``settings`` parameter (the Settings
# instance) shadows the module name inside the function body, so
# ``settings.router`` would raise AttributeError. Worker decision, P7-3
# report (the task's import enumeration also omitted ``settings`` —
# the include_router line needs it).
from app.api.routes import settings as settings_routes
from app.core.config import Settings
from app.infrastructure.database.session import build_engine, build_session_factory

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

logger = logging.getLogger(__name__)

# Dev frontend origins (PROJECT_CONTEXT.md section 7.2 decision 4: dev only,
# no credentials). Vite defaults for the Phase 1 UI.
_DEV_CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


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
        # Database infrastructure lifecycle (Phase 1-3): engine construction
        # is lazy (no connection until first use); dispose on shutdown.
        app.state.engine = build_engine(settings.database_url)
        app.state.session_factory = build_session_factory(app.state.engine)
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(title="RepoLens API", version="0.1.0", lifespan=lifespan)
    # Settings for request-scoped consumers (e.g. the repositories router's
    # client factory); set at creation so it exists independent of lifespan.
    app.state.settings = settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_DEV_CORS_ORIGINS,
        # No credentials (section 7.2 decision 4). Methods are left
        # unconstrained: the pinned origins are the security boundary for a
        # dev-only local API, and Starlette's default (GET only) would break
        # preflight for the contract's POST /repositories/sync and any later
        # JSON-body calls. Header defaults (Accept/Content-Type family) stay.
        allow_methods=["*"],
        allow_credentials=False,
    )
    app.include_router(health.router)
    app.include_router(repositories.router)
    app.include_router(evidence.router)
    app.include_router(analysis.router)
    app.include_router(evaluation.router)
    app.include_router(decision.router)
    app.include_router(reevaluation.router)
    # Comparison router placement (worker decision, Phase 8-5): adjacent
    # to the reevaluation trigger (both are synchronous Flow triggers);
    # route order does not affect matching (disjoint paths).
    app.include_router(comparison.router)
    app.include_router(settings_routes.router)
    return app


app = create_app()
