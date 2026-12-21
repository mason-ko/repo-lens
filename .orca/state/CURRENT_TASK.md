# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 0-7 GitHub Actions CI 구성
- **Role:** implementer (단일 — .github/ 소유, 병행 워커 없음)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** 태스크 spec 기준 (`.orca/tmp/` — gitignored; 기준선: P0-6 보고서 명령 계약 표 + Phase E 보고서 §4.3)
- **Relevant context:** P0-3~P0-6 완료(backend/frontend 스캐폴딩 + DB/alembic + lint/test 명령 계약). CI job 매핑 = backend(commands 1–4) / frontend(commands 5–8), secrets 불필요, ubuntu-latest
- **Report:** 완료 시 `.orca/state/reports/` — P0-7 보고서 1건 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.