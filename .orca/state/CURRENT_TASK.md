# Current Task

- **Task ID (runtime hint, machine-local):** P6-8 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_f4533220d8ba
- **Title:** Phase 6-8: QA 게이트 (전 스택 계약·안전/규율 감사·완료 조건 판정)
- **Role:** qa (읽기 전용 — 코드 수정 없음, 발견은 보고서로)
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-8-qa.md`)
- **Acceptance criteria:** 커맨드 계약 8종 exit 0 (673+4/76/76 기대) + 안전/규율 감사 + 완료 조건 :154-173 판정표 + §13 스팟체크 + 오염 + 크로스-phase 일관성 → verdict APPROVED/REJECTED
- **Relevant context:** P5-7/P4-6 QA 패턴 미러, DEVELOPMENT_PLAN :154-173 직접 실측, AGENTS.md 안전 규칙, ARCHITECTURE §6/§7 규율. 실제 DB 무접촉, 네트워크 0, 보고서 인용 신뢰 없음(전부 실측)
- **Report:** `.orca/state/reports/task_39d381a52e05-implementer.md`(P6-7) + P6-8 QA 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.