# Current Task

- **Task ID (runtime hint, machine-local):** P7-6 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_f51c4234715c
- **Title:** Phase 7-6: Evaluation Review + Evidence Explorer 화면 (criterion-Evidence 연결)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-6-evaluation-evidence.md`)
- **Acceptance criteria:** frontend 커맨드 계약 4종 exit 0 (baseline 147 + 신규 ~20-30건); api/evidence.ts 신규 이식 (contract-pinned, EvidenceOut 12필드); score null "보류" 배지 (0 치환 금지 pin); evidence_ids→하이라이트 링크 + 미발견 정직 노트; recommendation 정직 null 상태; backend 무접촉 (731+4 불변)
- **Relevant context:** observation/excerpt는 untrusted 데이터 — React 텍스트 렌더만 (dangerouslySetInnerHTML 금지), validate mutation 요약행 관행 (P7-5 W-9 미러), 필터 UI는 P7-8 (클라이언트 파라미터 준비만), 명세서 버튼 없음 (Flow D는 P7-7)
- **Report:** `.orca/state/reports/task_9466fcf62604-implementer.md` 예정 (score 보류 증명 + 정직 상태 3종 증명 필수)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.