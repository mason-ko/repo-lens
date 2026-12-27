# Phase 5-3: Pydantic Output Schema + Evidence ID Reference Validation — Implementer Report

- Task ID: task_5625352afbe7
- Dispatch ID: ctx_6535645b7443
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Implemented DEVELOPMENT_PLAN Phase 5 tasks 6–7: the **Pydantic output schema**
(`EvaluationCriterion`, `EvaluationResult`) and **Evidence ID reference
validation** (`validate_evidence_references`, `validate_evaluation_result`,
`EvidenceValidationError`). The schema validates the structured JSON an LLM
returns for one repository evaluation (ARCHITECTURE §6 output contract); the
validation module checks that every referenced Evidence ID exists in the
analysis run's evidence list and belongs to the same Repository and
AnalysisRun (run isolation). Scope stayed at "infrastructure that receives
and validates LLM output" — per-criterion execution (task 8) and
deferred-judgement handling (task 9) are P5-4 and were not touched.

## Files

- `backend/app/application/evaluation/schemas.py`: new — `EvaluationCriterion`
  + `EvaluationResult` Pydantic models (design contract §2).
- `backend/app/application/evaluation/validation.py`: new —
  `EvidenceValidationError`, `validate_evidence_references`,
  `validate_evaluation_result` (design contract §3).
- `backend/app/application/evaluation/__init__.py`: modified — added the new
  public re-exports and updated the module docstring (design contract §1
  tree: "P5-2 existing + new export additions"; the file is not in the
  no-contact list — recorded as worker decision 1).
- `backend/tests/test_output_schema.py`: new — 20 test cases covering the 10
  contract schema tests.
- `backend/tests/test_evidence_validation.py`: new — 8 test cases covering
  contract tests 11–16 plus a malformed-ID case; fixtures per contract test
  17 (synthetic in-memory rows).
- `.orca/state/CURRENT_TASK.md` shows as modified in `git status` — changed
  by the Orca runtime/Coordinator during dispatch, **not touched by this
  worker** (P5-1/P5-2 precedent). The untracked
  `task_f281c9fce879-implementer.md` is the P5-2 report, pre-existing. No
  commit/push performed.

## Schema structure (schemas.py)

`EvaluationCriterion` — one LLM evaluation item, per the design contract:

- `criterion: str` — non-empty after `strip()` (field validator).
- `score: int | None` — `ge=0, le=100`; `None` expresses a **deferred
  judgement** (insufficient evidence — the score is omitted, never
  fabricated; ARCHITECTURE §6 "score or grade", AGENTS.md "missing data is
  not a negative fact").
- `reasoning: str` — non-empty after `strip()` (field validator).
- `evidence_ids: list[str]` — at least one entry required (field validator):
  an evaluation without grounded evidence is rejected (no unevidenced
  claims).
- `confidence_label: Literal["high", "medium", "low"]` — the three-level
  vocabulary (ARCHITECTURE §6); quality stays separate from confidence.
- `limitations: list[str]`, `missing_information: list[str]` — optional,
  default to empty lists.

`EvaluationResult` — `evaluations: list[EvaluationCriterion]`, at least one
entry required (field validator).

## Validation logic (validation.py)

`validate_evidence_references(evaluation, evidence_list, repository,
analysis_run) -> None` raises `EvidenceValidationError` when, for any
referenced ID:

1. the ID is not in `evidence_list` (existence — malformed strings are
   rejected the same way; they can never resolve to a real row),
2. `evidence.repository_id != repository.id` (repository isolation),
3. `evidence.analysis_run_id != analysis_run.id` (run isolation — grounding
   never mixes across analysis runs).

`validate_evaluation_result(...)` runs the same check over every criterion
of a parsed `EvaluationResult`.

**ID normalization (worker decision 2):** the contract sketch compared the
LLM's string IDs directly against `e.id` keys — a `str`-vs-`UUID` comparison
that could never match a database-loaded row. The lookup map is keyed by
`str(evidence.id)` instead. This is grounded in the P5-2 context builder,
which emits evidence IDs as strings (`context.py:161` — `"id":
str(item.id)`), so the IDs the LLM sees and returns match the validation
keys exactly. The Repository/AnalysisRun comparisons stay direct
(same-typed `UUID` model attributes on both sides).

## Security discipline (ARCHITECTURE §10 / AGENTS.md)

- **No forged Evidence IDs.** LLM-generated IDs are never trusted without
  validation; unknown/malformed IDs are rejected (`EvidenceValidationError`).
- **Repository/AnalysisRun isolation.** Cross-run or cross-repository
  references are rejected — one run's evaluation can never cite another
  run's grounding (data-leak prevention; DEVELOPMENT_PLAN Phase 4 completion
  criterion "분석 실행 간 근거가 섞이지 않음").
- **Score range bounded.** `ge=0, le=100` rejects anomalous scores.
- **Untrusted repository content.** Neither module executes or interprets
  repository content; the schema only checks output shape, and tests use
  synthetic values only (no secrets, no real repository data).

## Verification (cwd `backend/`, all exit 0)

| Command | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS (exit 0) | editable install re-validated; no dependency changes |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` (after `--fix` resolved 3 isort/`__all__` ordering issues in my files — worker decisions 1/6) |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `97 files already formatted` (4 of my files reformatted for trailing newlines) |
| `.venv/Scripts/python.exe -m pytest` (full suite) | PASS | `559 passed, 4 skipped, 1 warning in 22.84s` — baseline was `531 passed, 4 skipped` (P5-2 measured); +28 new cases; the 1 warning is the pre-existing Starlette/httpx2 deprecation |
| `.venv/Scripts/python.exe -m pytest tests/test_output_schema.py tests/test_evidence_validation.py` | PASS | `28 passed in 0.42s` |
| `git status --short` / `git diff` inspection | PASS | only owned paths changed: 4 new files + `evaluation/__init__.py` export additions (decision 1). `.orca/state/CURRENT_TASK.md` modified by the Orca runtime, not this worker. No secrets in diff. |

## Acceptance criteria

- [x] Pydantic schema validates LLM output: criterion, score (0-100 or
      None), reasoning, evidence_ids, confidence_label, limitations,
      missing_information — all 10 contract schema tests implemented
      (20 cases) and passing
- [x] Evidence ID existence check against the run's evidence list
- [x] Repository isolation check (`repository_id` match)
- [x] AnalysisRun isolation check (`analysis_run_id` match)
- [x] Whole-result validation (`validate_evaluation_result` over all
      criteria)
- [x] Synthetic fixtures for Repository/AnalysisRun/Evidence (contract
      test 17)
- [x] Baseline suite preserved: 531 passed + 4 skipped → 559 passed +
      4 skipped (+28 new)
- [x] ruff check + format clean; command contract exits 0
- [x] Security discipline (no forged IDs, run isolation, bounded scores)
- [x] Scope held: tasks 8–9 (per-criterion execution, deferred-judgement
      handling) not implemented — P5-4

## Worker decisions (smallest reasonable choice; Coordinator can overrule)

1. **`__init__.py` export additions.** The owned-paths list enumerates the
   four new files, but the design contract §1 tree explicitly shows
   `__init__.py` as "P5-2 기존 + 신규 export 추가" and the no-contact list
   does not include it. Added the re-exports following the P5-2 convention
   (`infrastructure/llm/__init__.py` precedent). A 3-line revert if the
   Coordinator prefers the file untouched.
2. **str↔UUID normalization in validation.** The contract sketch's direct
   `str`-vs-`UUID` dict comparison could never match database-loaded rows;
   the map is keyed by `str(evidence.id)` (grounded in `context.py:161`,
   which emits string IDs to the LLM). Malformed ID strings are rejected
   identically to unknown IDs — tested (`test_malformed_evidence_id_rejected`).
3. **English descriptions/docstrings.** The contract sketch's `Field`
   descriptions and docstrings are Korean; every existing module in this
   repo (P1–P5) is English. Kept the meanings, wrote them in English per
   AGENTS.md rule 7 (preserve existing conventions).
4. **Extra fields: Pydantic default (ignored).** The contract does not
   specify `extra="forbid"`; the models ignore unknown fields rather than
   rejecting them. Flagged as a follow-up decision if the Coordinator wants
   stricter output rejection (AGENTS.md "strict schema" could be read either
   way; the contract code is the requirement implemented here).
5. **In-memory test fixtures, no DB session.** Validation is a pure function
   over model attributes; the P5-2 test convention (construct domain rows in
   memory) is followed rather than spinning up SQLite. All IDs are synthetic
   `uuid4` values.
6. **Ruff auto-fixes applied to my files only.** `ruff check --fix` +
   `ruff format` touched exactly the 5 files in scope (isort/`__all__`
   type-class ordering + trailing newlines); the 93 pre-existing files were
   left unchanged ("93 files left unchanged" / "4 files reformatted").

## Risks and limitations

- **No real-endpoint validation yet.** The schema/validation consume parsed
  LLM output; the first live LLM round trip belongs to P5-4 (per-criterion
  execution), which will wire `build_evaluation_messages` → adapter →
  schema parse → validation.
- **Criterion vocabulary not enforced.** `criterion` is a free string; the
  ARCHITECTURE §6 rule-2 check ("허용된 평가 항목인지") and the rule-5
  evidence-relevance check are P5-4 scope per the task text.
- **`extra="forbid"` undecided** (decision 4) — a payload with stray fields
  parses rather than fails.
- **Duplicate IDs in `evidence_list`** would collapse in the lookup map
  (last wins); impossible in practice (UUID4 primary keys), not defended.

## Remaining work

- P5-4 consumes this infrastructure: per-criterion execution (task 8) and
  deferred-judgement/limitations handling (task 9), plus the rule-2/rule-5
  validation extensions and the `PROMPT_VERSION` recording on
  `AnalysisRun.prompt_version`.
- Optional follow-up: `extra="forbid"` on the output models if the
  Coordinator wants strict field rejection (decision 4).