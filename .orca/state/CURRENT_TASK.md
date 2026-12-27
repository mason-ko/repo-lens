# Current Task

- **Task ID (runtime hint, machine-local):** P8-4 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_da4c3455fdd6
- **Title:** Phase 8-4: 오케스트레이션 + 영속화 — relation 조립 (작업 6 — 비교 오케스트레이션 + relation 영속화 + POSSIBLE_DUPLICATE 파생)
- **Role:** implementer (application services 비교 wave — domain/api/frontend/docs/migration 무접촉)
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p8-4-orchestration-persistence.md`)
- **Acceptance criteria:** comparison_orchestration + comparison_persistence pair(명명 미러) — session caller owns + llm_client 주입(생성 P8-5); 가드(자기 쌍/자기 run ValueError + run/repository id quoting) + 쌍 정규화(UUID 문자열 순서 canonical — (A,B)/(B,A) 동일 키) + run 해석 ruling(terminal 비FAILED {SUCCEEDED, PARTIALLY_SUCCEEDED} 최신 `(started_at,id)` DESC — 오너 등급; no-run = 전 차원 스킵 정직 보류); 조립(결정론적 compare_runs → purpose precondition purpose_grounding 양측 non-empty → semantic execute → is_deferred_judgement → 파생 → 영속화 단일 commit); **atomicity(commit 전 in-memory — 모든 실패 zero rows + 전파 — 오너 등급)**; POSSIBLE_DUPLICATE 파생 제약(언어 전용 금지 pin + purpose grounding 필수 + evidence 비어있지 않음 + 임계값 워커 제안 오너 등급); 프리체크(pair+type triple 충돌 = 명확 오류 run-id quoting + IntegrityError backstop); 완전형 run↔repository 검증 후보 결정 기록; 테스트 green — 842+4+신규 정밀 일치; backend 커맨드 계약 4종 exit 0; 오염 python 스캔 0+양성 대조; ruling 상수 보고서 기록+P8-5 handoff 노트
- **Relevant context:** reevaluate_repository 템플릿(evaluation_orchestration — client 주입 + 정직 흐름 "never attempt evaluation on a failed analysis" + _load_facts/_load_evidence(session, run_id)), AnalysisRepositoryNotFoundError 재사용(단일 출처 — P7-2 W-1), persistence pair 명명(save_*/list_*) + tmp_path sqlite fixture 패턴(test_analysis_persistence — FK pragma listener), run status 5값(:66)/terminal 3값(:69-71), (started_at,id) DESC 관행(analysis.py:258), P8-2/P8-3 handoff 소비(ComparisonDimensionResult→컬럼 매핑/skip 조립 shape/zero-row 오류 매핑/shared_members 파생 입력/완전형 검증 후보), P8-1 ruling 1-6 계승(정규화/dedup 프리체크/자기 쌍 가드/언어 전용 금지), 오염 스캔 6-range 사각지대 보완 = 비한글 codepoint 전수 덤프 선례(P8-4 스펙 사전 스캔)
- **Report:** `.orca/state/reports/task_a51943666731-implementer.md` 예정 (ruling 상수 실제 값 표 + 파생 규칙 제안 근거 + 오너 등급 4건 기록 + P8-5 handoff 노트(오류→HTTP 매핑/반환 shape/list helper) 필수)

The Coordinator updates this file when a task becomes active and clears it when the task is
complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.