# Current Task

- **Task ID (runtime hint, machine-local):** P4-1 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 1 단일
- **Title:** Phase 4-1 Evidence 도메인 모델 + 마이그레이션 + 영속화 헬퍼
- **Role:** implementer ×1 (domain/evidence + alembic + evidence_persistence + 테스트 2파일)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조 (Phase 4 Run)
- **Acceptance criteria:** `.orca/tmp/spec-p4-domain.md` — DATA_MODEL :68-85 필드 그대로 + 일관성 가드 + 서버 UUID4 발급 + excerpt 2KiB fast-fail + locator 검증 + run 스코프 list 가드 + 마이그레이션 round trip, 기존 409+4sk 유지
- **Relevant context:** §7.5 결정 2/4/7/8 원문 우선. P3-1 관행 미러(상수+fast-fail+per-call commit+env.py registration 선례). Wave 2는 P4-2(issuer) ∥ P4-3(Service/API)
- **Report:** `.orca/state/reports/` — implementer 보고서 1건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.