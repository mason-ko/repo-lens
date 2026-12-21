# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 0 Wave 2 — P0-3 backend 초기화 / P0-4 frontend 스캐폴딩
- **Role:** implementer ×2 (병렬 — 소유 범위 분리: backend/+루트 .env·workspace/ vs frontend/)
- **Status:** IN_PROGRESS — Wave 2 디스패치 (Run 바인딩은 `.orca/local/run.md` 참조)
- **Acceptance criteria:** 태스크 spec 기준 (`.orca/tmp/` — gitignored; 기준선: PROJECT_CONTEXT §7.1 + Phase E 보고서)
- **Relevant context:** Wave 1 완료 (결정 기록 87c12a3 + Node 26.15.1 LTS). 기준선 문서 = `docs/PROJECT_CONTEXT.md` §7.1, Phase E 보고서(`task_109e9dc86b0f-architect.md`)
- **Report:** 완료 시 `.orca/state/reports/` — Wave 2 보고서 2건 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.