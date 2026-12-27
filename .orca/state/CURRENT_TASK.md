# Current Task

- **Task ID (runtime hint, machine-local):** P3-3 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 2 단일
- **Title:** Phase 3-3 탐지기 — 매니페스트·의존성·문서·테스트·CI + git 이력
- **Role:** implementer ×1 (infrastructure/analyzers 탐지기 모듈 + 테스트 신규)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p3-detectors.md` — FactCandidate 계약 + availability 규율(실패≠ABSENT) + baseline 파싱/존재-only + git 읽기 전용(runner 소비) + 실 git 로컬 fixture, 기존 263+4sk 유지
- **Relevant context:** Wave 1 완료(P3-1 b916bb1 / P3-2 300fcb1). ScanResult shape는 P3-2 보고서 소비 계약 절. P3-4 계승 노트: 동기 흐름 create status="RUNNING", commit_sha 40hex 검증은 P3-3 소유
- **Report:** `.orca/state/reports/` — implementer 보고서 1건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.