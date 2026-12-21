# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 0 Wave 1 — P0-A 스택 결정 기록 + DATA_MODEL 리뷰 / P0-B Node 26 LTS 업그레이드
- **Role:** architect (P0-A) + implementer (P0-B)
- **Status:** IN_PROGRESS — Wave 1 디스패치 (Run 바인딩은 `.orca/local/run.md` 참조)
- **Acceptance criteria:** 태스크 spec 기준 (`.orca/tmp/` — gitignored; 실행 시점 기준선: Phase E 보고서 + 미결 사항 해소 기록)
- **Relevant context:** M0 완료(적재 커밋 96d318e). 미결 사항 9건 해소 완료. 기준선 문서 = Phase E 보고서(`task_109e9dc86b0f-architect.md`)
- **Report:** 완료 시 `.orca/state/reports/` — Wave 1 보고서 2건 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.