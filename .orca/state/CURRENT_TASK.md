# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 1 Wave 2 — P1-3 조회 API·동기화 오케스트레이션 (디스패치) / P1-4 저장소 목록 UI (진행 중)
- **Role:** implementer (P1-3), implementer (P1-4 — 병행, frontend/src 소유)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p1-api.md` (Coordinator 추가 결정 2건 반영본) / `.orca/tmp/spec-p1-frontend.md`
- **Relevant context:** P1-1/P1-2 settlement 완료 (모델·업서트·커넥터 소비 가능), 실 DB는 baseline — P1-3이 smoke 전 upgrade 실행, GITHUB_TOKEN 공백 (fixture 전략)
- **Report:** `.orca/state/reports/` — P1-1/P1-2 보고서 커밋 완료, P1-3/P1-4 보고서 대기

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.