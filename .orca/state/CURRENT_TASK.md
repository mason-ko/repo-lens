# Current Task

- **Task ID (runtime hint, machine-local):** P4-2 + P4-3 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 2 병렬 2건
- **Title:** Phase 4 Wave 2 — P4-2 Evidence issuer ∥ P4-3 Evidence Service/API
- **Role:** implementer ×2 (트리 분리: orchestration+issuance+테스트2 ∥ service+routes+schemas+main+테스트1)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조 (Phase 4 Run)
- **Acceptance criteria:** `.orca/tmp/spec-p4-issuers.md` (5 source_type 발급 매핑+coverage 규칙+excerpt 절단+cap 500+FAILED 0건+통합) ∥ `.orca/tmp/spec-p4-service-api.md` (조회 404/422/limit 검증+validate lifecycle FILE/GIT/METADATA 3분류+전이 무제약)
- **Relevant context:** Wave 1 완료(P4-1 2061626 — 431+4sk 기준선). §7.5 결정 5/6/7/8/9/10 원문 우선. P4-4는 settlement 후
- **Report:** `.orca/state/reports/` — implementer 보고서 2건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.