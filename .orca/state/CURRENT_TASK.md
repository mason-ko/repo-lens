# Current Task

- **Task ID (runtime hint, machine-local):** Phase 7 킥오프 (Coordinator)
- **Dispatch ID (runtime hint, machine-local):** 없음 — 워커 미디스패치 (Wave 계획 중)
- **Title:** Phase 7: Frontend Product UI — 킥오프 + Wave 계획
- **Role:** coordinator
- **Status:** IN_PROGRESS — Run 생성·바인딩(run_249532cb642b), 다음: 기존 frontend 페이지/backend 라우터 표면 조사 → Wave 분할 → Wave 1 스펙 디스패치
- **Acceptance criteria:** DEVELOPMENT_PLAN :174-202 (화면 7종 + 작업 7종 + 완료 조건 4건) — Wave 계획에서 완료 조건 4건의 오너 의존 관계 판정 포함
- **Relevant context:** Phase 6 서비스 계층 완료(추천/결정/명세서 — UI 연결 대상), API 엔드포인트 없음(§7.4 결정 1 — Phase 7 이월: 라우터 표면 health/repositories/evidence만), frontend 기존 표면(P1-4/P2-*: 저장소 목록/상세/동기화/클론 — 조사 필요), 기준선 673+4/76/76
- **Report:** 체크포인트 커밋(§7.7/§1/CI 기록) 완료 — Wave 스펙 후속

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.