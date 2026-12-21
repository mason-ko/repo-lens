# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 0-6 lint/format/test 명령 구성 (ruff + pytest + vitest)
- **Role:** implementer (단일 — backend/ + frontend/ 소유, 병행 워커 없음)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** 태스크 spec 기준 (`.orca/tmp/` — gitignored; 기준선: PROJECT_CONTEXT §7.1 + P0-3/P0-4/P0-5 보고서)
- **Relevant context:** P0-3/P0-4/P0-5 완료(backend 스켈레톤+DB/alembic, frontend 스캐폴딩). 프론트엔드 린터는 oxlint(템플릿 기본). 기준선 문서 = `docs/PROJECT_CONTEXT.md` §7.1, Phase E 보고서 §4.1/§4.3
- **Report:** 완료 시 `.orca/state/reports/` — P0-6 보고서 1건 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.