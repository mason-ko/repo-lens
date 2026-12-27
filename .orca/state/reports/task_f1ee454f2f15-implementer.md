# Phase 5-1: LLM Adapter 인프라 — Implementer Report

- Task ID: task_f1ee454f2f15
- Dispatch ID: ctx_952d2959b792
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Built the OpenAI-compatible LLM Adapter infrastructure (DEVELOPMENT_PLAN Phase 5
tasks 1–3): an `httpx`-based Chat Completions client (`OpenAIClient`), typed
exception hierarchy with masked-snippet parse errors, and request/response
dataclasses. All HTTP in tests goes through `httpx.MockTransport`; no real
endpoint is contacted. Scope stayed at the adapter layer — Context Builder
(P5-2), prompt management (P5-3), and output schemas remain untouched.

**Notable finding:** the `Settings` LLM fields the task asked to add
(`llm_base_url`, `llm_model`, `llm_api_key`, `llm_timeout_seconds`) **already
exist** in `backend/app/core/config.py` since Phase 0-3 (commit 72c9c07), with
different defaults than the design-contract sketch plus an extra `llm_enabled`
field. `config.py` was therefore **not modified** — see Worker decisions #1.

## Files

- `backend/app/infrastructure/llm/__init__.py`: new — package docstring + public re-exports (`OpenAIClient`, `ChatMessage`, `ChatCompletionResponse`, `LLMAdapterError`, `LLMTimeoutError`, `LLMParseError`), following the `infrastructure/github/__init__.py` convention.
- `backend/app/infrastructure/llm/client.py`: new — `OpenAIClient` (Settings-driven base_url/model/api_key/timeout, owned-or-injected `httpx.Client`, context manager, `chat_completion(messages, *, temperature=0.7, max_tokens=None)`, request-body serialization, response parsing) + `_parse_completion`.
- `backend/app/infrastructure/llm/exceptions.py`: new — `LLMAdapterError` (with `status_code`), `LLMTimeoutError`, `LLMParseError` (with `raw_response_snippet`: first 200 chars, secret patterns masked to `***`).
- `backend/app/infrastructure/llm/models.py`: new — `ChatMessage` / `ChatCompletionResponse` dataclasses per design contract §4.
- `backend/tests/test_llm_adapter.py`: new — 20 test cases covering contract tests 1–8 plus shape errors, transport errors, secret-leak checks, and client-ownership behavior.
- `.env.example`: modified — comments only (local LLM accepts empty/placeholder key; external API requires a real key; `LLM_MODEL` example). **No values changed.**
- `backend/app/core/config.py`: **not modified** (decision #1 below).

## LLM Adapter 구조

```
backend/app/infrastructure/llm/
├── __init__.py      # re-exports
├── client.py        # OpenAIClient + _parse_completion + _request_body
├── exceptions.py    # LLMAdapterError / LLMTimeoutError / LLMParseError + snippet masking
└── models.py        # ChatMessage / ChatCompletionResponse (dataclass)
```

- Client: `POST {llm_base_url}/chat/completions` with `Authorization: Bearer {key}` + `Content-Type: application/json`; body `{"model", "messages", "temperature", "max_tokens"?}`; parses `choices[0].message.content`, `model` (payload value, falling back to configured model), `finish_reason`, `usage`.
- Error mapping (contract §2): `httpx.TimeoutException` → `LLMTimeoutError`; `httpx.HTTPStatusError` → `LLMAdapterError(status_code=...)`; JSON/shape failures → `LLMParseError` (masked snippet); other `httpx.HTTPError` → `LLMAdapterError`. No retry logic (contract §6).
- Timeout: owned `httpx.Client` is built with `httpx.Timeout(settings.llm_timeout_seconds)`; connection pooling via the shared client; `close()`/`__enter__`/`__exit__` close only an owned client (GitHubClient convention).

## 설정 필드 (config.py — existing, unchanged)

`Settings` already declares: `llm_base_url="http://127.0.0.1:11434/v1"`,
`llm_api_key="local"`, `llm_model=""`, `llm_timeout_seconds: int = 120`,
`llm_enabled: bool = False` (since Phase 0-3, commit 72c9c07; `.env.example`
matches). The client reads exactly the contract's field names, so P5-2/P5-3
are unaffected. Defaults differ from the contract sketch — decision #1.

## 예외 계층

`LLMAdapterError(Exception)` with keyword-only `status_code: int | None` →
`LLMTimeoutError` (inherits) and `LLMParseError` (adds
`raw_response_snippet: str | None`). The snippet invariant is enforced in the
constructor: truncate to `SNIPPET_LIMIT = 200`, then mask `sk-…`,
`Bearer …`, and `api_key/apikey/token/secret/password = value` patterns with
`***`. Messages never contain the API key or auth headers.

## 보안 규율 준수 (ARCHITECTURE §10 / AGENTS.md)

- API key stored as private `self._api_key`; never logged, never interpolated into exception messages (tested: `test_api_key_never_appears_in_errors_or_logs` asserts key and `Bearer` absent from messages and DEBUG-level logs; `test_parse_error_masks_echoed_api_key` asserts a key echoed by the server is masked).
- `LLMParseError` snippets: ≤200 chars + pattern masking (tested: `test_parse_error_snippet_masks_secret_patterns`, `test_non_json_response_maps_to_parse_error`).
- Default timeout comes from Settings (120s as committed; contract sketch said 30.0 — decision #1); adjustable per deployment.
- Repository/response content treated as untrusted: parsed output is validated structurally (dict shape, `choices[0].message.content` is a string) before becoming a `ChatCompletionResponse`; nothing from the response is treated as fact beyond extracted strings.
- No network retries added (contract §6 defers the policy).

## Verification

| Command/check (cwd `backend/`) | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS (exit 0) | editable install re-validated; no dependency changes needed (httpx==0.29.0 already pinned) |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `88 files already formatted` |
| `.venv/Scripts/python.exe -m pytest` (full suite) | PASS | `509 passed, 4 skipped, 1 warning in 22.76s` — baseline was `489 passed, 4 skipped` (measured pre-change); +20 new cases; the 1 warning is the pre-existing Starlette/httpx2 deprecation warning |
| `.venv/Scripts/python.exe -m pytest tests/test_llm_adapter.py` | PASS | `20 passed in 0.60s` |
| `git status --short` diff inspection | PASS | only owned paths changed: `.env.example` (comments), new `backend/app/infrastructure/llm/`, new `backend/tests/test_llm_adapter.py`. No secrets in diff. `.orca/state/CURRENT_TASK.md` also shows as modified — changed by the Orca runtime/Coordinator during dispatch, **not touched by this worker**. |

## Acceptance criteria

- [x] OpenAI-compatible client (httpx) — `client.py`, tested via MockTransport
- [x] Base URL / model / API key / timeout settings — existing Settings fields read by the client (decision #1)
- [x] Timeout + error handling (network, JSON parse, HTTP status incl. 400/500) — contract tests 3–6 pass
- [x] Contract tests 1–8 all implemented and passing (20 cases)
- [x] Baseline suite preserved: 489 passed + 4 skipped → 509 passed + 4 skipped
- [x] ruff check + format clean; command contract exits 0
- [x] Security discipline (no key logging, masked snippets, no retries)
- [ ] Contract's exact config defaults (`llama3.1`, `""`, `30.0`, `localhost`) — **not applied**; deliberate deviation recorded as decision #1 for Coordinator ruling

## Worker decisions (smallest reasonable choice; Coordinator can overrule)

1. **`config.py` left unmodified.** The contract says "add LLM settings fields", but all four field names already exist since Phase 0-3 (commit 72c9c07) with different defaults (`llm_model=""` vs sketch `llama3.1`; `llm_api_key="local"` vs `""`; `llm_timeout_seconds: int = 120` vs `float = 30.0`; `127.0.0.1` vs `localhost`) plus `llm_enabled` (which the contract doesn't mention and which supports the Phase 5 completion condition "모델 미연결 시 정적 분석 기능은 정상 동작"). Changing committed, QA-reviewed defaults is a product decision (AGENTS.md rules 6–7: don't invent technology choices; preserve conventions) — e.g. defaulting `llm_model` to `llama3.1` would hard-code a model choice. The client works with either value set since it reads by field name. If the Coordinator wants the sketch defaults, it is a small follow-up (config.py + `.env.example` + any tests asserting defaults).
2. **API key kept private** (`self._api_key`) although the contract sketch shows `self.api_key` — follows the established `GitHubClient._token` convention and §10 (a public attribute invites logging/repr leaks). `base_url`, `model`, `timeout` are public per the sketch.
3. **Optional keyword-only `http_client` injection** on `OpenAIClient.__init__` (contract sketch takes only `settings`) — required for MockTransport-based tests and mirrors `GitHubClient`; the positional `settings` parameter is unchanged.
4. **`max_tokens` omitted from the request body when `None`** instead of sending JSON `null` — strict OpenAI-compatible servers may reject explicit nulls; the contract's body sketch shows the field but its signature default is `None`.
5. **Parse-failure catch is `ValueError`** (the class `json.JSONDecodeError` belongs to, plus body decoding failures) — matches the GitHub client precedent and keeps `LLMParseError` the single parse-failure type; structurally valid JSON with a wrong shape (no `choices`, non-string `content`) also raises `LLMParseError`, per its contract docstring ("응답이 예상 형식이 아님").
6. **`ChatCompletionResponse.model`** prefers the payload's `model` and falls back to the configured model when the endpoint omits it (some compatible servers omit it); `usage` is passed through as `dict | None` without deep validation (diagnostic metadata only).
7. **Doc-reference discrepancies observed** (no action taken): the task's required reading cites `docs/DATA_MODEL.md` §3 (`LLMEvaluationRun`, `LLMEvaluationItem`) — those entities do not exist; DATA_MODEL.md §2 defines an `Evaluation` entity and §3 is "관계 요약". It also cites `docs/PROJECT_CONTEXT.md` §6.5 — that section does not exist (§6 is references, §7 is decisions). I read the nearest actual sections; nothing conflicts with this task's scope (evaluation domain models are P5-2+ work). Flagging so future task specs can cite correct anchors.

## Risks and limitations

- No real-endpoint validation was possible (no local LLM in this environment); all behavior is verified against `httpx.MockTransport`. First real connection smoke test belongs to P5-2 or a manual check when the user runs Ollama.
- Snippet masking is pattern-based (`sk-`, `Bearer`, key=value shapes); a server echoing a secret in an unusual format could leak a fragment into the ≤200-char snippet. The configured API key itself is never placed into snippets by the client.
- `LLMTimeoutError.status_code` is always `None` (timeouts have no HTTP status); callers must not rely on it for timeout classification — use the exception type.
- No retry/backoff and no rate-limit-specific handling (429 arrives as `LLMAdapterError(status_code=429)`); contract §6 defers both decisions.

## Remaining work

- P5-2 (Context Builder) and P5-3 (prompt management + output schemas) consume this adapter; they are out of this task's scope.
- Coordinator ruling on decision #1 (config defaults) and, if desired, a follow-up to align `.env.example`/`config.py` with the contract sketch.
- Optional: a real-endpoint smoke test once a local LLM is available (completion condition "로컬 LLM 엔드포인트 연결" ultimately needs one).