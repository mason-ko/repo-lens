# Current Task

- **Task ID (runtime hint, machine-local):** P4-4 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** 미디스패치
- **Title:** Phase 4-4: 완료 조건 검증 + GIT_HISTORY locator 조정
- **Role:** implementer
- **Status:** PLANNED — Run 바인딩은 `.orca/local/run.md` 참조 (Phase 4 Run)
- **Acceptance criteria:** 완료 조건 :123-127 검증(coverage/run 격리/거부) + GIT_HISTORY Evidence의 `locator_json={"commit_sha": "<40-hex>"}` 기록 조정(P4-3 재검사와 정합)
- **Relevant context:** Wave 2 완료(cb21592 — 482+4 기준선). P4-2 issuer가 GIT_HISTORY locator를 None으로 두고 observation 텍스트에만 sha 기록 — P4-3 validate는 `locator_json["commit_sha"]`에서 sha를 읽으므로 조정 필요. DATA_MODEL gap(fact_key 컬럼 없음)은 Phase 4 체크포인트에서 오너 검토 요청
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.