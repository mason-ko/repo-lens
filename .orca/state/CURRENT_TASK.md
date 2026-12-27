# Current Task

- **Task ID (runtime hint, machine-local):** P5-3 ( upcoming — spec 작성 중)
- **Dispatch ID (runtime hint, machine-local):** TBD
- **Title:** Phase 5-3: Pydantic 출력 스키마 + Evidence ID 참조 검증
- **Role:** implementer
- **Status:** SPEC_WRITING — P5-2 완료 (b90f74e), P5-3 스펙 작성 중
- **Acceptance criteria:** Pydantic 출력 스키마(criterion/score/reasoning/evidence_ids/confidence_label/limitations/missing_information), Evidence ID 참조 검증, 단위 테스트
- **Relevant context:** P5-1/P5-2 완료 (531+4 기준선). DEVELOPMENT_PLAN :134-135 (Phase 5 작업 6-7). P5-2 Context Builder 활용, LLM 출력 검증
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.