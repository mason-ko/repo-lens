"""Health API smoke test (Phase 0 completion criterion: Health API response).

Smoke level only per P0-6 scope: verifies the wired app answers ``GET /health``
with 200 and the documented body. Business-logic tests land with later phases.
"""

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_returns_ok() -> None:
    # Context manager form exercises the app lifespan wiring as well.
    with TestClient(create_app()) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
