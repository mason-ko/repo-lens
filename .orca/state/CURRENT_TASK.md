# Current Task

- **Task ID (runtime hint, machine-local):** P8-2 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_a369eb7c0683
- **Title:** Phase 8-2: 결정론적 비교 정책 — 기술 스택/의존성/구조 (순수 함수 — LLM/영속화 없음)
- **Role:** implementer (application 비교 정책 wave — domain/api/frontend/migration 무접촉)
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p8-2-deterministic-comparison.md`)
- **Acceptance criteria:** `application/comparison/` 순수 정책 — LLM/DB/영속화/로깅 0 (import grep 증명); TECH_STACK_SIMILARITY(언어 Jaccard+의존성 Jaccard 하위 신호 평균)+STRUCTURE_SIMILARITY(symlink paths+디렉터리 프로필); PRESENT-only 집합/UNKNOWN 제외/round 0-100 fast-fail/NULL≠0; 스킵 3종+사유 코드 verbatim(행 미기록=보류); Evidence 인용(category 매핑+VALID 필터+귀속 검증+상한 ruling+근거 0→스킵); truncated/unparseable 정직 공개; 테스트 green — 742+4+신규 정밀 일치; backend 커맨드 계약 4종 exit 0; 오염 python 스캔 0+양성 대조; ruling 상수 보고서 기록(오너 등급)+P8-4 handoff 노트
- **Relevant context:** P6-3 순수 정책 선례(테스트 입력 구성 관행 실측 후 미러), evidence_issuance decision 3 coverage 보장(같은 run+category Evidence ≥1행), P8-1 handoff (3)(4) 소유/(1)(2)(5)(6) 이관, Fact 값 형태 실측(analysis_orchestration :280-320), 오염 스캔 권위 도구 = python codepoint 스캐너(literal Grep range 패턴 함정), 스펙 사전 스캔 8 hit 적발·정정 선례
- **Report:** `.orca/state/reports/task_23607b226076-implementer.md` 예정 (ruling 상수 실제 값 표 + 스킵 사유 코드 + Evidence 상한 실측 근거 + P8-4 handoff struct 스키마 필수)

The Coordinator updates this file when a task becomes active and clears it when the task is
complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.