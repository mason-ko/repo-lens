"""Settings API tests (Phase 7-3).

Covers the P7-3 acceptance criteria against the fixed wire contract
(ruling R-D3; DEVELOPMENT_PLAN Phase 7 screen "Settings" :186 — the
screen's real-data display basis):

1. ``GET /settings/llm`` returns exactly the four non-secret fields
   (``llm_enabled``/``llm_model``/``llm_base_url``/
   ``llm_timeout_seconds``) with the configured values (config.py
   :35-39 verbatim passthrough).
2. **Secret absence is contract-pinned**: marker values placed in
   ``llm_api_key`` and ``github_token`` never appear in the response
   text, and the key set carries no secret field (AGENTS.md "never
   expose or commit secrets" at the wire boundary; GitHub token
   presence is not exposed either — the P1 sync 401 guidance covers
   the auth-failure diagnosis path).

Task constraints: no real network/GitHub; the real
``repository_intelligence.db`` is never touched (tmp_path SQLite);
synthetic marker values only — never a real key or token (ARCHITECTURE
section 10; the P5-1 convention).
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.main import create_app

# Synthetic markers only — never a real key or token (section 10).
API_KEY_MARKER = "sk-fake-settings-marker-0123456789abcdef"
GITHUB_TOKEN_MARKER = "gh-fake-settings-marker-0123456789abcdef"

# The four non-secret wire fields (ruling R-D3 — config.py :35-39).
_LLM_SETTINGS_FIELDS = {
    "llm_enabled",
    "llm_model",
    "llm_base_url",
    "llm_timeout_seconds",
}


# --- fixtures / helpers -------------------------------------------------------


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1
    convention)."""
    url = f"sqlite:///{(tmp_path / 'settings_api_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


def _marked_settings() -> Settings:
    """Settings with distinctive secret markers (the absence assertions
    need values that would be obvious if they leaked); every field the
    endpoint reports is set explicitly so the machine-local root
    ``.env`` cannot change outcomes (the P5-1 convention)."""
    return Settings(
        database_url="sqlite://",  # in-memory; get_session is overridden
        github_token=GITHUB_TOKEN_MARKER,
        llm_base_url="http://settings.test.invalid/v1",
        llm_api_key=API_KEY_MARKER,
        llm_model="settings-test-model",
        llm_timeout_seconds=42,
        llm_enabled=True,
    )


def _build_app(session_factory: sessionmaker[Session]) -> FastAPI:
    """``create_app`` with the marked settings and ``get_session``
    overridden (P1-3 convention)."""
    application = create_app(_marked_settings())

    def override_get_session() -> Iterator[Session]:
        yield session_factory()

    application.dependency_overrides[get_session] = override_get_session
    return application


@pytest.fixture
def app(session_factory: sessionmaker[Session]) -> FastAPI:
    return _build_app(session_factory)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


# --- 1. the four-field shape ---------------------------------------------------


def test_get_llm_settings_shape(client: TestClient) -> None:
    # 200 with EXACTLY the four non-secret fields, values verbatim from
    # the settings (the Settings screen's real-data display basis).
    response = client.get("/settings/llm")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == _LLM_SETTINGS_FIELDS
    assert body["llm_enabled"] is True
    assert body["llm_model"] == "settings-test-model"
    assert body["llm_base_url"] == "http://settings.test.invalid/v1"
    assert body["llm_timeout_seconds"] == 42


# --- 2. secret absence (contract-pinned) ---------------------------------------


def test_get_llm_settings_excludes_secrets(client: TestClient) -> None:
    # The api key / GitHub token marker values NEVER appear in the
    # response text, and the key set carries no secret field
    # (llm_api_key / github_token absent by contract — ruling R-D3).
    # The GitHub token presence is not exposed either (the P1 sync 401
    # guidance covers the auth-failure diagnosis path).
    response = client.get("/settings/llm")

    assert response.status_code == 200
    assert API_KEY_MARKER not in response.text
    assert GITHUB_TOKEN_MARKER not in response.text
    assert "llm_api_key" not in response.json()
    assert "github_token" not in response.json()
