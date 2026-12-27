# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 1-5 문서 task (DEVELOPMENT.md §8 + README 최소 갱신) — 디스패치 중
- **Role:** implementer (단일 활성 워커)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p1-docs.md` — 인용 대조표, 토큰 안전 문구, 기존 구조 보존(README 헤더 22건), 오염 스캔
- **Relevant context:** P1-1~P1-4 implementation settlement 완료 — 문서는 인용만 (사실 지어내기 금지), 실계정 수집은 사용자 토큰 대기 사실 기록
- **Report:** `.orca/state/reports/` — P1-5 보고서 대기 (P1-1~P1-4 커밋 완료)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.