"""SQLAlchemy engine/session infrastructure (docs/ARCHITECTURE.md section 4).

Materialized by Phase 0-5. SQLAlchemy 2.x style: ``create_engine`` /
``sessionmaker`` factories with no module-level side effects; domain
consumers (repositories, services in later phases) build on these.

Path convention (recorded in the Phase 0-5 implementer report): relative
SQLite database paths in ``Settings.database_url`` are resolved against the
repository root, so the database location never depends on the process
working directory. The root ``.env`` keeps ``./repository_intelligence.db``
unchanged; resolution happens here.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings

# backend/app/infrastructure/database/session.py -> parents[4] is the repository
# root (same derivation convention as app/core/config.py, which uses parents[3]).
_REPO_ROOT = Path(__file__).resolve().parents[4]


def resolve_database_url(url: str, repo_root: Path = _REPO_ROOT) -> str:
    """Resolve a relative SQLite database path against ``repo_root``.

    ``Settings.database_url`` may carry a relative SQLite path (the root
    ``.env`` ships ``sqlite:///./repository_intelligence.db``). Relative
    paths are resolved against the repository root so the database file
    location is independent of the current working directory.

    The URL is returned unchanged for non-SQLite backends, absolute SQLite
    paths, and in-memory SQLite (``sqlite://`` or ``:memory:``).

    The resolved URL is rebuilt manually as ``<drivername>:///<posix path>``
    instead of via ``URL.render_as_string``, which percent-escapes Windows
    path characters (``sqlite:///C%3A%5C...``). The escaped form round-trips
    through ``make_url`` but is rejected by configparser interpolation when
    passed to ``alembic.config.Config.set_main_option`` (observed with
    alembic 1.20.1 on Windows, 2026-12-21). Query parameters, if present,
    are preserved.
    """
    parsed = make_url(url)
    if parsed.get_backend_name() != "sqlite":
        return url
    database = parsed.database
    if not database or database == ":memory:" or Path(database).is_absolute():
        return url
    resolved = (repo_root / database).resolve()
    url_str = f"{parsed.drivername}:///{resolved.as_posix()}"
    if parsed.query:
        pairs = "&".join(f"{key}={value}" for key, value in parsed.query.items())
        url_str = f"{url_str}?{pairs}"
    return url_str


def build_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine for ``database_url``.

    Defaults to ``Settings().database_url`` (root ``.env``); there is no
    hardcoded database location. Relative SQLite paths are resolved against
    the repository root (see ``resolve_database_url``).
    """
    if database_url is None:
        database_url = Settings().database_url
    url = resolve_database_url(database_url)
    connect_args: dict[str, Any] = {}
    if make_url(url).get_backend_name() == "sqlite":
        # SQLite connections are thread-affine by default; FastAPI serves
        # requests from worker threads, so pooled connections must be
        # allowed to cross threads.
        connect_args["check_same_thread"] = False
    return create_engine(url, connect_args=connect_args)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a session factory bound to ``engine``.

    Session options stay at SQLAlchemy defaults until domain consumers exist
    (Phase 1 onward); this factory is the single place to adjust them later.
    """
    return sessionmaker(bind=engine)


def get_session(request: Request) -> Iterator[Session]:
    """FastAPI dependency yielding a request-scoped session (Phase 1-3).

    The ``session_factory`` is read from ``app.state`` — ``create_app`` builds
    it from ``Settings.database_url`` during lifespan startup and disposes the
    engine on shutdown (worker decision recorded in the Phase 1-3 implementer
    report: per-app state over a module-level lazy singleton, keeping this
    module free of side effects and the app testable with dependency
    overrides). The session is always closed after the request; no commit or
    rollback is imposed here — ``upsert_repository`` commits per record by
    its own convention (Phase 1-1).
    """
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()
