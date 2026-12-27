# Current Task

- **Task ID (runtime hint, machine-local):** P3-4 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 3 단일
- **Title:** Phase 3-4 분석 서비스 오케스트레이션 + 5 fixture 검증
- **Role:** implementer ×1 (application/services 신규 1파일 + 테스트 신규)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p3-orchestration.md` — 동기 수명주기(RUNNING 생성→scan→탐지기→fact 조립→finish) + status 매핑(수집 오류 기준, 설계상 UNKNOWN 강등 아님) + commit_sha 40-hex flow + 경계 검증 + 5 fixture ground truth 대조 + 기존 386+4sk 유지
- **Relevant context:** Wave 2.5 완료(P3-3.1 c69c677 — runner UTF-8 픽스). 계승 계약: create status="RUNNING"(P3-1), FactCandidate vocabulary(P3-3 결정 1), ScanResult shape(P3-2), 신규 API 없음(§7.4)
- **Report:** `.orca/state/reports/` — implementer 보고서 1건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.