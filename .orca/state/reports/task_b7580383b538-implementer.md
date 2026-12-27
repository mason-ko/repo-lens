# Phase 5-4: 평가 항목별 실행 + 판단 보류 및 제한 사항 처리 — Implementer Report

- Task ID: task_b7580383b538
- Dispatch ID: ctx_91a7a8802c2e
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Implemented DEVELOPMENT_PLAN Phase 5 tasks 8–10 (orchestration layer): the
**evaluation execution orchestration** (`execute_evaluation`) that wires
context building (P5-2) → prompt messages (P5-2) → LLM call (P5-1) → strict
schema parsing (P5-3) → Evidence-ID validation (P5-3) into one flow, the
**deferred-judgement / limitations handling** (`has_deferred_judgement`,
`get_limitations_summary`, `get_missing_information_summary`), and
**PROMPT_VERSION recording** on `AnalysisRun.prompt_version` (in-memory; the
caller owns the session commit). All execution failures are wrapped in
`EvaluationExecutionError` (original chained as `__cause__`). Re-evaluation
logic is deliberately not implemented (task text); the design direction is
recorded in the module docstring for P5-5. Recommendation/Decision
(Phase 6) untouched.

## Files

- `backend/app/application/evaluation/execution.py`: new — `EvaluationExecutionError`,
  `execute_evaluation`, `has_deferred_judgement`, `get_limitations_summary`,
  `get_missing_information_summary` (design contract §2–§3).
- `backend/app/application/evaluation/__init__.py`: modified — added the new
  public re-exports + docstring update (design contract §1 tree: "P5-3 기존 +
  execution export 추가"; not in the no-contact list — P5-3 decision 1 precedent,
  worker decision 1 below).
- `backend/tests/test_evaluation_execution.py`: new — 15 test cases covering
  the 12 contract test items.
- No other file modified. `.orca/state/CURRENT_TASK.md` shows as modified in
  `git status` — changed by the Orca runtime/Coordinator during dispatch,
  **not touched by this worker** (P5-1/P5-2/P5-3 precedent). The untracked
  `task_f281c9fce879-implementer.md` is the P5-2 report, pre-existing.
  No commit/push performed.

## Evaluation execution structure

`execute_evaluation(repository, analysis_run, facts, evidence, llm_client)
-> EvaluationResult` — six steps (design contract §2):

1. `build_evaluation_context` (P5-2) — empty evidence raises `ValueError`
   from the builder and propagates **unwrapped** (a caller precondition, not
   an execution failure; the contract's Raises lists only the three wrapped
   categories).
2. `build_evaluation_messages` (P5-2) — fixed system prompt + context as
   data in the user message.
3. `llm_client.chat_completion(messages)` — `LLMAdapterError` /
   `LLMTimeoutError` / `LLMParseError` wrapped as
   `"LLM call failed: …"`; the adapter's messages are already
   secret-sanitized (P5-1).
4. `EvaluationResult.model_validate_json(response.content)` — pydantic
   `ValidationError` (covers both invalid JSON and schema violation) wrapped
   as `"Schema parsing failed: …"` (worker decision 2).
5. `validate_evaluation_result` (P5-3) — `EvidenceValidationError` wrapped
   as `"Evidence validation failed: …"`.
6. `analysis_run.prompt_version = PROMPT_VERSION` — set **only on success**
   (a failed execution produced no evaluation; recording the version would
   falsely claim the run evaluated with this prompt — worker decision 8,
   tested). In-memory mutation; the session commit is the caller's
   responsibility (the function takes no session — P5-5 owns persistence).

Single responsibility: execution only; persistence stays with the caller.
`facts` is typed `list[RepositoryFact]` (the persisted model the P5-2
builder accepts — the contract sketch's bare `list` with a "RepositoryFact
rows" comment).

## 판단 보류 처리 (deferred judgement / limitations)

- `has_deferred_judgement(result) -> bool` — True when any criterion has
  `score=None`. Semantics: `None` = insufficient evidence, the score is
  omitted and never fabricated (ARCHITECTURE §6; AGENTS.md "missing data is
  not a negative fact"); Phase 6 maps it to `NEEDS_REVIEW`.
- `get_limitations_summary(result) -> list[str]` — distinct limitations
  across all criteria (what the evaluation could not cover; UI display).
- `get_missing_information_summary(result) -> list[str]` — distinct
  missing-information items (what the evidence lacked; improvement
  suggestions).
- Both summaries return `sorted(set(...))` — deterministic order (worker
  decision 4); dedup per the contract.

## 재평가 설계 방향 (recorded, not implemented — P5-5)

Per ARCHITECTURE §7 and contract §4, recorded in the module docstring:
a re-evaluation runs as a **new** `AnalysisRun` and never overwrites earlier
results; a different `prompt_version` counts as a different prompt (a
re-evaluation trigger). P5-5 can add `reevaluate_repository(repository,
previous_run)`; this task records `PROMPT_VERSION` on the run object and
leaves the session commit / run creation to the caller.

## 보안 규율 준수 (ARCHITECTURE §10 / contract §5)

- **LLM 응답 신뢰 금지**: the response is used only after schema parsing +
  Evidence validation both pass; nothing from it reaches the result before
  that. Tested (wrapped-failure tests 2–6).
- **Repository 내용 격리**: the context passes through from P5-2 unchanged
  (no source code in context — P5-2 discipline carries over); repository
  content never reaches an exception message.
- **예외 메시지 sanitization**: wrapped adapter exceptions are sanitized by
  the LLM layer (P5-1 masking); API keys/authorization headers never reach
  this module. Note (risk below): pydantic's `ValidationError` string echoes
  the failing response content — untrusted, but never our secrets.
- No GitHub writes, no repository-script execution, no secrets in code or
  tests (synthetic values only).

## Verification (cwd `backend/`, all exit 0)

| Command | Result | Evidence (measured) |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS (exit 0) | editable install re-validated; no dependency changes |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` |
| `.venv/Scripts/ruff.exe format --check .` | PASS (after fix) | first run flagged 2 of my files (trailing newlines); after `ruff format` on my 3 files: `99 files already formatted` |
| `.venv/Scripts/python.exe -m pytest` (full suite) | PASS | `574 passed, 4 skipped, 1 warning in 22.70s` — baseline was `559 passed, 4 skipped` (P5-3 measured); +15 new cases; the 1 warning is the pre-existing Starlette/httpx2 deprecation |
| `.venv/Scripts/python.exe -m pytest tests/test_evaluation_execution.py` | PASS | `15 passed in 0.42s` |
| `git status --short` / `git diff` inspection | PASS | only owned paths changed: 2 new files + `evaluation/__init__.py` export additions (decision 1). `.orca/state/CURRENT_TASK.md` modified by the Orca runtime, not this worker. No secrets in diff. |

## Acceptance criteria (contract test list)

- [x] 1. 정상 실행 흐름 — `test_execute_evaluation_returns_validated_result`
      (+ `test_execute_evaluation_sends_prompt_and_context_as_data` pins the
      context→messages→call→parse→validate wiring)
- [x] 2. LLM 호출 실패 — `test_llm_adapter_error_wrapped`
- [x] 3. LLM timeout — `test_llm_timeout_error_wrapped`
- [x] 4. LLM parse 실패 — `test_llm_parse_error_wrapped`
- [x] 5. 스키마 파싱 실패 — `test_invalid_json_response_wrapped` +
      `test_schema_violation_response_wrapped`
- [x] 6. Evidence 검증 실패 — `test_unknown_evidence_id_wrapped`
- [x] 7. 판단 보류 감지 — `test_has_deferred_judgement_true_when_score_is_none`
      (+ false variant)
- [x] 8. limitations 수집 — `test_get_limitations_summary_deduplicates`
- [x] 9. missing_information 수집 —
      `test_get_missing_information_summary_deduplicates`
- [x] 10. PROMPT_VERSION 상수 — `test_prompt_version_constant` (`"eval-v1"`)
- [x] 11. mock LLM client — `MagicMock(spec=OpenAIClient)`; no real LLM calls
- [x] 12. fixture repository/analysis_run/facts/evidence — in-memory
      synthetic rows (P5-2/P5-3 convention)
- [x] Baseline suite preserved: 559 passed + 4 skipped → 574 passed +
      4 skipped (+15 new)
- [x] ruff check + format clean; command contract exits 0
- [x] Scope held: Recommendation/Decision (Phase 6) and re-evaluation logic
      not implemented

## Worker decisions (smallest reasonable choice; Coordinator can overrule)

1. **`__init__.py` export additions.** The owned-paths list enumerates the
   two new files, but the design contract §1 tree explicitly shows
   `__init__.py` as "P5-3 기존 + execution export 추가" and the no-contact
   list does not include it. Added the re-exports following the P5-2/P5-3
   convention. A small revert if the Coordinator prefers the file untouched.
2. **`except Exception` narrowed to `ValidationError`.** The sketch caught
   broad `Exception` around schema parsing, but its own Raises text says
   "스키마 파싱 실패 (Pydantic ValidationError)"; pydantic v2 raises
   `ValidationError` for both invalid JSON and schema violations (verified
   by the passing tests), so the narrow catch matches the documented
   contract and cannot mask unrelated bugs.
3. **Dead `import json` dropped.** The sketch's parse block imported `json`
   but never used it (`model_validate_json` parses directly).
4. **`sorted(set(...))` instead of `list(set(...))`.** Set iteration order
   is not guaranteed; the summaries feed the UI and tests, so a deterministic
   sorted order was chosen. Dedup preserved per the contract.
5. **Loop variable `evaluation` (not `eval`).** Avoids shadowing the
   builtin; matches `validation.py` naming.
6. **`ChatCompletionResponse` imported from `app.infrastructure.llm.models`**
   (its defining module, `prompts.py` precedent) rather than re-exported via
   `client` as the sketch showed — same object.
7. **Explicit `(LLMAdapterError, LLMTimeoutError, LLMParseError)` tuple kept**
   per the sketch although the subclasses are covered by the base; the tuple
   names the three failure modes the orchestration distinguishes.
8. **`prompt_version` recorded only on success.** Setting it on a failed
   execution would claim the run produced an evaluation with this prompt.
   Tested (`test_prompt_version_not_recorded_when_execution_fails`).
9. **`MagicMock(spec=OpenAIClient)` for the client double.** The repo has no
   existing mock convention (tests use `httpx.MockTransport` / in-memory
   rows); the contract explicitly requires mocking the client itself, and
   `spec=` guards against adapter API drift. The HTTP layer stays covered by
   the P5-1 adapter tests.
10. **Exception message texts verbatim from the contract**
    (`"LLM call failed: …"` etc.). See risk 3 re: pydantic echoing response
    content.

## Risks and limitations

1. **No real-endpoint validation.** The orchestration is tested against a
   mocked client; the first live LLM round trip belongs to P5-5 or a manual
   check when the user runs Ollama (no local LLM in the test environment).
2. **`prompt_version` persistence is caller-owned.** The in-memory mutation
   is lost if the caller does not commit the session; P5-5 must wire the
   commit (and the new-`AnalysisRun` re-evaluation flow) around it.
3. **Schema-parse messages may echo response content.** Pydantic's
   `ValidationError` string includes the failing input (the LLM response).
   That content is untrusted but never our secrets (API keys cannot reach
   this layer). If the Coordinator wants P5-1-style snippet masking here,
   it is a small follow-up.
4. **`model_identifier` not recorded.** ARCHITECTURE §7 lists it as a run
   field and `ChatCompletionResponse.model` carries it, but the task scope
   is PROMPT_VERSION recording only; flagged for P5-5 (decision needed).
5. **Rule-2 / rule-5 checks absent (scope flag).** The P5-3 report listed
   "rule-2/rule-5 validation extensions" (allowed criterion vocabulary,
   evidence relevance — ARCHITECTURE §6) as P5-4 scope, but the P5-4 task
   contract does not include them. Not implemented (scope control — AGENTS.md
   "do not expand scope"); flagged for the Coordinator to schedule.

## Remaining work

- P5-5: result persistence + re-evaluation (new `AnalysisRun`, never
  overwrite; `reevaluate_repository`), the `prompt_version` session commit,
  and optionally `model_identifier` recording (risk 4).
- Coordinator decision: whether rule-2/rule-5 validation (risk 5) belongs
  to P5-5 or a dedicated task; whether `extra="forbid"` on the output models
  (P5-3 decision 4) is still open.
- Live-endpoint smoke test once a local LLM endpoint is available.