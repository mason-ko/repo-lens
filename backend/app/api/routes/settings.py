"""Settings API routes (Phase 7-3).

``GET /settings/llm`` — the non-secret LLM configuration read
(DEVELOPMENT_PLAN Phase 7 screen "Settings" :186 — the screen's
real-data display basis) — no ``/api`` prefix, consistent with the
existing routers (PROJECT_CONTEXT 7.2 decision 1). No authentication
(MVP local-first — the existing routers' convention; R-E4/R-A5
lineage).

**Non-secret fields only** (ruling R-D3 — ARCHITECTURE section 10 /
AGENTS.md safety): ``llm_api_key`` is NEVER included in the response,
and GitHub token presence is not exposed either (the P1 sync 401
guidance already covers the auth-failure diagnosis path — no second
secret-exposure surface is invented). The four fields are read from
``request.app.state.settings`` (the P1 convention — the repositories
router's settings-access lineage) and no secret is logged.

Wire contract (P7-3 ruling R-D3 — pinned for the P7-4 frontend client;
the P7-1/P7-2 contract blocks are the format precedent — do not drift):

```text
GET /settings/llm
200 -> {"llm_enabled": bool, "llm_model": str, "llm_base_url": str,
        "llm_timeout_seconds": int}
- 비시크릿 4필드 (config.py :35-39) verbatim passthrough.
- 오류 경로 없음: 순수 settings 읽기 (DB/외부 호출 없음 — 예기치 못한
  실패는 P1 관행대로 FastAPI generic 500; 코드 발명 없음).
```

Recorded conventions (AGENTS.md rule 7 — worker decisions in the
Phase 7-3 report):

- **Secret absence is contract-pinned**: the Phase 7-3 test asserts the
  response key set AND that marker values placed in ``llm_api_key`` /
  ``github_token`` never appear in the response text (the AGENTS.md
  "never expose or commit secrets" rule at the wire boundary).
- **No gating**: the endpoint is a plain read — it reports the
  configuration as-is (``llm_enabled=False`` is a valid display state;
  the re-evaluation trigger's 409 gate is the enforcement point, not
  this surface).
"""

from fastapi import APIRouter, Request

from app.api.schemas.settings import LlmSettingsOut

router = APIRouter(tags=["settings"])


@router.get("/settings/llm", response_model=LlmSettingsOut)
def get_llm_settings(request: Request) -> LlmSettingsOut:
    """The four non-secret LLM configuration fields (ruling R-D3).

    ``request.app.state.settings`` read (the P1 convention); ``None``
    fields never occur (the Settings defaults are total — config.py).
    ``llm_api_key``/``github_token`` are absent by contract; no secret
    is logged.
    """
    settings = request.app.state.settings
    return LlmSettingsOut(
        llm_enabled=settings.llm_enabled,
        llm_model=settings.llm_model,
        llm_base_url=settings.llm_base_url,
        llm_timeout_seconds=settings.llm_timeout_seconds,
    )
