# Current Task

- **Task ID (runtime hint, machine-local):** P3-6 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 5 QA 게이트
- **Title:** Phase 3-6 QA 게이트 — Phase 3 전체 독립 검증 (전 스택)
- **Role:** QA ×1 (코드 무수정 — 검증+보고서만, P2-5 선례)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p3-qa.md` — 커맨드 계약 8종 재실행(기대 409+4sk/76) + 안전 규칙 감사 + Evidence 규율 감사 + 크로스-phase 일관성 + 문서 대조 + 완료 조건 :101-106 판정 → verdict APPROVED/CHANGES_REQUESTED
- **Relevant context:** Wave 4 완료(P3-5 ef8b74e). Phase 3 커밋 범위: b916bb1/300fcb1/070a58a/c69c677/3ad28b7/ef8b74e + state 커밋. QA 후 Phase 3 체크포인트(오너 보고서+push+CI 관측)
- **Report:** `.orca/state/reports/` — QA 보고서 1건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.