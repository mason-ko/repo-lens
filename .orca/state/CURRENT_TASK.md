# Current Task

- **Task ID (runtime hint, machine-local):** P6-1 (settled) → P6-2 (prep)
- **Dispatch ID (runtime hint, machine-local):** 없음 (ctx_d27e2260249f 릴리스 완료)
- **Title:** Phase 6-1 완료·검증 — P6-2 평가 프로필 기본값 구성 스펙 준비 중
- **Role:** Coordinator
- **Status:** P6-1 SETTLED (f759805) — pytest 601+4 독립 검증, round trip 재검증, 오염 0, worker decision 5건 수락. 다음: P6-2 스펙(평가 항목 어휘 출처 확인) → 디스패치
- **Acceptance criteria:** P6-2 — 평가 프로필 기본값(어휘·매핑) 구성 + 커맨드 계약 exit 0 (기준선 601+4)
- **Relevant context:** Wave: P6-1(완료)→P6-2(평가 프로필 — R2 rule-2 어휘 선행)→P6-3(추천 정책 FR-06/07)→P6-4(저장/오케스트레이션 :157)→P6-5(결정 서비스 :160)→P6-6(명세서 MD FR-11)→P6-7(문서 §13)→P6-8(QA)
- **Report:** `.orca/state/reports/task_61969722c5be-implementer.md` — 본 state 커밋에 포함

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.