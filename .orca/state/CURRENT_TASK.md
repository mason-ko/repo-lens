# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 1-6 완료 조건 검수 QA (Phase Gate) — 디스패치 중
- **Role:** qa (단일 — 수정 금지·검증만, 보고서만 쓰기)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p1-qa.md` — 완료 조건 5건 원문↔증거 + 계약 8건 exit 0 + smoke(401 경로) + 문서 spot check + 안전 4항목
- **Relevant context:** P1-1~P1-5 전부 settlement 완료. 실계정 항목 special handling: GITHUB_TOKEN 공백→대기 기록, 값 있음→sync 1회 실측(읽기 전용)
- **Report:** `.orca/state/reports/` — P1-6 QA 보고서 1건 (판정 APPROVED/REJECTED/NEEDS_DECISION)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.