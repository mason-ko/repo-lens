# Current Task

- **Task ID (runtime hint, machine-local):** P7-2 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_cd90c5385f87
- **Title:** Phase 7-2: API evaluation/recommendation/improvement-spec 엔드포인트
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-2-api-evaluation.md`)
- **Acceptance criteria:** routes/schemas evaluation 3엔드포인트(정직 null·409 단일 메시지·reasoning 노출 구분) + 테스트 ~12-16건; 커맨드 계약 exit 0 (기준선 693+4)
- **Relevant context:** P7-1 관행 계승(opaque 404/envelope/Literal mirror/contract docstring), 서비스 계층 존재(list_evaluations/get_recommendation/generate_improvement_spec_markdown), side effect 금지(generate_recommendation 미호출)
- **Report:** `.orca/state/reports/task_774eecf37e89-implementer.md` 예정 (contract 전문 = P7-4 이관용)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.