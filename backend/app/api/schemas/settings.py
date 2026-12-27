"""Settings API schemas (Phase 7-3).

Wire contract for the Settings screen (P7-3 ruling R-D3; DEVELOPMENT_PLAN
Phase 7 screen "Settings" :186 — the screen's real-data display basis) —
do not drift; the full contract text (Korean body — the P7-4 frontend
porting target) lives in ``app/api/routes/settings.py``:

```text
GET /settings/llm
    -> {"llm_enabled": bool, "llm_model": str, "llm_base_url": str,
        "llm_timeout_seconds": int}
```

**Non-secret fields only** (ruling R-D3 — ARCHITECTURE section 10 /
AGENTS.md safety): ``llm_api_key`` is NEVER included in the response,
and GitHub token presence is not exposed either (the P1 sync 401
guidance already covers the auth-failure diagnosis path — no second
secret-exposure surface is invented). The four fields mirror
``app/core/config.py`` :35-39 verbatim; the route reads them from
``request.app.state.settings`` (the P1 convention) and no secret is
logged.
"""

from pydantic import BaseModel


class LlmSettingsOut(BaseModel):
    """The four non-secret LLM configuration fields of ``Settings``.

    ``llm_enabled``/``llm_model``/``llm_base_url``/
    ``llm_timeout_seconds`` pass through verbatim (config.py :35-39).
    The secret fields (``llm_api_key``, ``github_token``) are absent by
    contract — the response key set is pinned by the Phase 7-3 test.
    """

    llm_enabled: bool
    llm_model: str
    llm_base_url: str
    llm_timeout_seconds: int
