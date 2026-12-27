# Current Task

- **Task ID (runtime hint, machine-local):** P6-4 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_40bc01f6c71f
- **Title:** Phase 6-4: 추천 저장 및 오케스트레이션 (정직 skip·멱등·:169 방어)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-4-persistence.md`)
- **Acceptance criteria:** services/recommendation_persistence.py(save 중복 선행 조회 ValueError + :169 evidence 방어 + get_recommendation) + recommendation_orchestration.py(generate_recommendation — 빈 evaluations None 정직 skip/멱등 기존 반환/rollback 후 원 예외 전파/재평가 훅 없음) + 테스트 ~12건; 커맨드 계약 exit 0 (기준선 633+4)
- **Relevant context:** P5-5 선례(anchor :60/:75-76/:79/:117/:199-201), P6-1 UNIQUE 약속, P6-3 정책 API, 완료 조건 :169. P5-5 파일·정책·도메인 무수정 금지
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.