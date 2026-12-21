# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 0-8 README 및 개발 실행 문서 (항목 10)
- **Role:** implementer (단일 — README.md + 개발 문서 소유, 병행 워커 없음)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** 태스크 spec 기준 (`.orca/tmp/` — gitignored; 기준선: DEVELOPMENT_PLAN Phase 0 작업 10 + P0-6 명령 계약 표 + P0-7 workflow 매핑)
- **Relevant context:** P0-3~P0-7 완료(backend/frontend/DB/alembic/lint-test/CI). 문서가 인용할 사실 원본 = 각 보고서 + PROJECT_CONTEXT §7.1
- **Report:** 완료 시 `.orca/state/reports/` — P0-8 보고서 1건 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.