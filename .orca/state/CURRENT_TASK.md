# Current Task

- **Task ID (runtime hint, machine-local):** P6-2 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_4f836fc0a872
- **Title:** Phase 6-2: 평가 프로필 기본값 구성 (PRD FR-05 어휘) + 프롬프트 연동 + rule-2 검증
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-2-profile.md`)
- **Acceptance criteria:** 프로필 모듈(10 criterion_id+한글 label, DEFAULT_PROFILE) + 컨텍스트 criteria 섹션 + PROMPT_VERSION eval-v2 + rule-2 strict 검증 + 테스트(신규+Phase 5 갱신); 커맨드 계약 exit 0 (기준선 601+4 유지)
- **Relevant context:** 어휘 출처 PRD :104-114(FR-05 평가 영역 10개 — canonical), ARCHITECTURE §6 :207/:220, R2 rule-2 fulfill, rule-5/affinity는 P6-3 이연, 문서 §12 eval-v1 서술 갱신은 P6-7
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.