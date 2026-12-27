# Current Task

- **Task ID (runtime hint, machine-local):** P7-3 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_2c050cb1f0d5
- **Title:** Phase 7-3: API decision/reevaluation trigger/settings 엔드포인트
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-3-api-decision.md`)
- **Acceptance criteria:** routes/schemas 3 라우터(decision 3엔드포인트 422 fixed·정직 null·ASC / reevaluation 트리거 R5 수렴 게이트 409+오류 매핑 404·502 fixed / settings 비시크릿 4필드) + 테스트 ~16-20건; 커맨드 계약 exit 0 (기준선 709+4)
- **Relevant context:** P7-1/P7-2 관행 계승(opaque 404/envelope/정직 null/Literal mirror/contract docstring), 서비스 계층 존재(decision_persistence P6-5/reevaluate_repository P5-5/generate_recommendation 멱등 P6-4), llm_client는 라우트 주입(프로덕션 최초 생성 지점 — llm/client.py 생성자 실측 미러), 시크릿 노출 없음(settings 4필드, api_key 제외)
- **Report:** `.orca/state/reports/task_7da2992a971b-implementer.md` 예정 (contract 전문 = P7-4 이관용)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.