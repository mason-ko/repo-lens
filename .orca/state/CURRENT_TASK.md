# Current Task

- **Task ID (runtime hint, machine-local):** P2-5 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 4 단일 (QA)
- **Title:** Phase 2-5 완료 조건 검수 QA (Phase Gate)
- **Role:** qa (단일 — 수정 금지·검증만, 보고서만 쓰기)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p2-qa.md` — 완료 조건 5건 원문↔증거 + 계약 8건 exit 0 + smoke(422/NOT_FOUND 배치 시맨틱) + 문서 spot check + 안전 4항목(subprocess는 runner.py 한정 허용)
- **Relevant context:** Wave 1–3 settlement 완료. 실계정 special handling: 토큰 공백→대기 기록, 값 있음→clone 1회 실측(읽기 전용)+update 멱등 관측
- **Report:** `.orca/state/reports/` — QA 보고서 1건 (판정 APPROVED/REJECTED/NEEDS_DECISION)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.