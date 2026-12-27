# Current Task

- **Task ID (runtime hint, machine-local):** P7-10 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_77305d833d93
- **Title:** Phase 7-10: QA 게이트 — 커맨드 계약 / 안전 / 규율 / 완료 조건 / §14 문서 감사 / 크로스-phase 일관성
- **Role:** qa-implementer (읽기 전용 감사 — 코드/문서 수정 금지)
- **Status:** IN_PROGRESS — QA 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-10-qa-gate.md`)
- **Acceptance criteria:** 커맨드 계약 8종 exit 0 (backend 731+4 / -rs skip 사유 실측, frontend 260·32 files 정확 일치); 안전 감사 6항 위반 0; 규율 감사 10항 위반 0 (보류 0미표시/availability/정직 상태/untrusted 텍스트만/append-only structural/Flow D 표시·복사만/422·409 verbatim/분리 라벨/flat ruling/Evidence 계승); 완료 조건 :198-201 판정 + 작업 항목 :189-195 매핑표 (:198 오너 대기 정직 기록 — 충족 주장 금지); §14 인용 41행 전수 재실측 + 수치 전량 (fetch 17 vs openapi 18 포함) + identity 5쌍 byte 비교; 문구 정정 4곳 + schemas 제5 occurrences NC routing 권고; 크로스-phase 일관성 위반 0 (baseline 추이 76→260/누적 diff 분해 d9faaf5^..f0626da); NC·오너 큐 검증 + §7.8 기록 대상 목록 초안; 오염 전수 스캔 0 + 양성 대조 증명; verdict APPROVED/blocking 0 또는 blocking 목록
- **Relevant context:** QA 읽기 전용 (P6-8/P5-7 선례 — 발견은 보고서 기록, adjudication은 Coordinator), §14 감사 전수 (P7-9는 13건 표본), drift 발견 3건 NC 큐 검증 (main.py:25 stale/schemas 제5/evidence.ts 느슨 행번도), §7.8 목록 초안은 PROJECT_CONTEXT 기록의 Coordinator 입력 (Phase 6 §7.7 선례),양성 대조 필수 (literal CJK printf — Git Bash \u escape 미해석)
- **Report:** `.orca/state/reports/task_9e947ad7e8bf-qa-implementer.md` 예정 (verdict + 항목별 실측 표 + 완료 조건 판정표 + §7.8 초안 + 양성 대조 증명 필수)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.