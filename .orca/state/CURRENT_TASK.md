# Current Task

- **Task ID (runtime hint, machine-local):** P8-3 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_c7ffc8c976dd
- **Title:** Phase 8-3: LLM 의미론적 유사성 — PURPOSE_SIMILARITY (작업 4-5 — 목적 비교 + 의미적 유사성)
- **Role:** implementer (application 비교 LLM 계층 wave — domain/api/frontend/docs/migration 무접촉)
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p8-3-llm-semantic-similarity.md`)
- **Acceptance criteria:** evaluation 미러 모듈(prompts/schemas/validation/execution — context builder 위치 워커 결정) — DB/session/영속화/logging 0(client 주입, import grep 증명); 고정 system prompt + context-as-data(§10 — excerpt/content_hash 제외 pin 테스트); COMPARISON_PROMPT_VERSION + bump 규율(prompt_version 컬럼 gap 관측 오너 큐); 엄격 schema(score int|None ge0 le100/evidence_ids ≥1/confidence_label 분리 — score/confidence 분리 규율); pair-aware validation(양측 grounding union + side 귀속 run/repository 검증 — 위조/cross-side/cross-run 전체 거부); grounding precondition ValueError unwrapped; skip: precondition=`no_citable_evidence` 재사용/LLM deferred=신규 코드(오너 등급)=행 미기록; PURPOSE_SIMILARITY만 생성 pin; 테스트 green — 787+4+신규 정밀 일치; backend 커맨드 계약 4종 exit 0; 오염 python 스캔 0+양성 대조; ruling 상수 보고서 기록+P8-4 handoff 노트
- **Relevant context:** evaluation 파이프라인 실측 선례(prompts.py:9-13/:30-35, context.py:174-193/:449-450, schemas.py:35-81, validation.py:62-158, execution.py:65-132/:135-142/:32, limits.py 순수 상수), documentation grounding = documentation category(GITHUB_METADATA 행 category="structure" :169 — purpose grounding 무관), Repository description 컬럼(repositories/models.py:45 — _repository_section 발명 금지 Option A), P8-2 handoff(ComparisonDimensionResult struct 재사용/skip 어휘/dependencies shared_members), R5 = 서비스 계층 게이트 해석(API llm_enabled/llm_model 409 = P8-5 스코프), 오염 스캐너 PYTHONIOENCODING=utf-8(cp949 crash 교훈), 스펙 사전 스캔 자기 유입 CJK 적발 선례(P8-1/P8-2/P8-3 동일 패턴)
- **Report:** `.orca/state/reports/task_e489bbdd698f-implementer.md` 예정 (ruling 상수 실제 값 표 + 신규 skip 코드 verbatim + prompt_version gap 관측 + P8-4 handoff 노트 필수)

The Coordinator updates this file when a task becomes active and clears it when the task is
complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.