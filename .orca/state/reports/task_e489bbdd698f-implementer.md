# Phase 8-3: LLM 의미론적 유사성 — PURPOSE_SIMILARITY (작업 4-5) — Implementer Report

- Task ID: task_e489bbdd698f
- Dispatch ID: ctx_c7ffc8c976dd
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

P8-2 결정론적 정책 위에 Phase 8 작업 4-5(프로젝트 목적 비교 + LLM 의미적 유사성 평가)의 **LLM 계층**을
구현했다. `application/comparison/` 내 신규 5모듈(prompts / schemas / validation / context / execution)이
`PURPOSE_SIMILARITY` 차원 1개만 생성하는 LLM 파이프라인을 구성한다 — evaluation 파이프라인 미러
(고정 system prompt + context-as-data, 엄격 스키마, 3중 검증, wrap 체인 실행) + P8-2 인용 규율 미러
(VALID-only grounding, side 귀속). 순수성 계약(R-83.1): DB/session/영속화/logging 0(import grep 증명 —
§Verification), LLM client는 파라미터 주입, 도메인 모델 + infrastructure.llm만 import.

1. **Prompt + 버전** — `COMPARISON_PROMPT_VERSION = "compare-v1"`(신규 패밀리 초판). 고정 system
   prompt(저장소 입력 0) + `{context_json}` 데이터 채널(중괄호 doubling 관행). bump 규율 = evaluation
   :3-7/:30-35 미러. **DATA_MODEL gap 관측**: RepositoryRelation에 prompt_version 컬럼 없음(P8-1 8필드
   실측) → 행 단위 버전 기록 불가 — 상수+docstring 규율만(오너 큐, 비차단).
2. **엄격 스키마** — `PurposeSimilarityResult`(단일 차원 — 1 호출 = 1 차원, list 패턴 불요):
   score int|None(ge=0 le=100 — **None=deferred**, never zero), explanation non-empty(저장 컬럼
   정합 명명 — worker decision 2), evidence_ids ≥1(**deferred도** — 부족을 보인 근거 인용),
   confidence_label Literal 3종(score/confidence 분리), limitations/missing_information
   default_factory. relation_type 필드 부재(LLM이 타입을 받지 않음 — 고정 상수).
3. **Pair-aware validation** — 인용 3중 검증 미러의 쌍 적응: grounding union 존재(위조 거부) +
   side 귀속(run anchor + repository 정합 — cross-side/cross-run 거부). 위조/cross-side/cross-run →
   **전체 거부**(:133-139 규약). side anchor = facts 파생(P8-2 decision 6/10 선례), repository 참조
   = 입력 Repository 행(직접 검사). 완전형 run↔repository 교차 검증은 P8-4 handoff.
4. **Grounding ruling 구현** — 인용 가능 grounding = documentation category VALID Evidence per
   side(R-83.4 Coordinator ruling verbatim). STALE/UNAVAILABLE = policy filter(거부 카운트 안함 —
   P8-2 선례). side별 grounding 0 → precondition(ValueError unwrapped).
5. **실행 흐름** — `execute_purpose_comparison`: side anchor(fast-fail) → grounding precondition
   (ValueError **unwrapped** — :449-450/7.6 decision 7 선례) → context → messages → LLM call(3종
   예외 wrap `__cause__`) → strict parse(wrap) → validation(wrap) → 버전 기록(gap — docstring 정직
   기록, 입력 객체 무변경). 오류 클래스 `ComparisonSemanticError`(EvaluationExecutionError 미러).
   logging 0(adapter sanitization 계승 — 예외 메시지에 API key 없음).
6. **스킵 의미** — precondition 실패 → `SKIP_NO_CITABLE_EVIDENCE` 재사용(의미 정합: 인용 가능
   Evidence 0). LLM deferred(score None) → **신규 코드 `SKIP_DEFERRED_JUDGEMENT =
   "deferred_judgement"`**(워커 지명 — 오너 검토 요청 등급). validation/LLM 실패 → 예외 전파(skip은
   오류 은폐가 아님). 스킵 = 행 미기록(완료 조건 4 — NULL/deferred는 0이 아님).
7. **테스트 55건**(43 함수, parametrized 6) — R-83.8 매트릭스 전체. 전체 스위트 **842 passed + 4
   skipped**(기준선 787+4 정밀 유지 + 신규 55). backend 커맨드 계약 4종 exit 0. frontend/domain/api/
   docs/migration 무접촉(git status 신규 6파일 + `__init__.py` 수정 한정). commit/push 없음.

## Files

신규(owned paths — spec 변경 허용 목록과 일치):

- `backend/app/application/comparison/prompts.py`(101행): 고정 system prompt + user 템플릿 +
  `COMPARISON_PROMPT_VERSION` + `build_comparison_messages`. module docstring에 bump 규율 +
  prompt_version gap 정직 기록(DATA_MODEL — 오너 큐) + §10 보안 규율.
- `backend/app/application/comparison/schemas.py`(94행): `PurposeSimilarityResult` 단일 차원 출력
  모델. design points docstring(score None=deferred / explanation 명명 근거 / confidence 비저장 /
  deferred도 evidence ≥1 / extra="forbid" 미설정 — R1 미러).
- `backend/app/application/comparison/validation.py`(170행): `ComparisonEvidenceValidationError` +
  `validate_purpose_result`(flat pair 파라미터 — evaluation flat 미러) + `SIDE_A`/`SIDE_B` 상수.
  side anchor 파생 최소형 + 완전형 P8-4 handoff docstring 기록.
- `backend/app/application/comparison/context.py`(207행): `build_comparison_context` —
  repository_a/b 섹션(_repository_section 필드 미러), documentation_a/b 요약(presence + truncated
  공개), evidence 섹션(side 라벨 + id asc + per-side cap + excerpt/content_hash 제외), limits
  블록. context builder 위치 = 별도 모듈(worker decision 1).
- `backend/app/application/comparison/execution.py`(279행): `ComparisonSemanticError` +
  `execute_purpose_comparison` + `purpose_grounding`(재사용 가능 precondition-check shape) +
  `is_deferred_judgement` + `PURPOSE_RELATION_TYPE`(도메인 validator로 import 시점 fast-fail) +
  `SKIP_DEFERRED_JUDGEMENT`. purity 계약 + skip 의미 + 버전 gap을 module docstring에 전체 기록.
- `backend/tests/test_comparison_semantic.py`(921행): 테스트 43 함수/55 item — §Verification 표
  참조. test_evaluation_execution.py fake client 패턴(MagicMock spec=OpenAIClient) + P8-2 고정
  UUID 관행 미러.

수정: `backend/app/application/comparison/__init__.py`(74행, +50/-7) — P8-2 export 8종 전부 유지
(SKIP 4 + struct 3 + compare_runs) + 신규 16종 export(context/prompts/schemas/validation/execution
공개 surface). 무접촉 증명: `git status --porcelain -uall` = 신규 6파일 + `__init__.py` 1건;
frontend/domain/api/docs/마이그레이션 diff 0파일; `git diff --stat` = `__init__.py` 단일 파일.

## Prompt와 버전 (R-83.2)

- **system prompt = 고정 상수** `COMPARISON_SYSTEM_PROMPT` — 저장소/사용자 입력 절대 미포함(prompts.py
  §10 미러). 지시 4종: 제공된 context 사실만 해석 / source location·사실 관찰 발명 금지 / 제공된
  Evidence ID만 인용(양측 side 귀속 명시) / 근거 부족 → score null + missing_information(evaluation
  :38-47 패턴 미러).
- **context = user message 내 엄격히 데이터** — `{context_json}` literal 중괄호 doubling 관행
  (:49-55 미러). 테스트가 양방향 pin: 포맷 후 메시지에 `{{` 잔존 0 + 템플릿 원문에는 doubling 존재.
- **`COMPARISON_PROMPT_VERSION = "compare-v1"`** — 신규 패밀리 초판(spec 제안값 수용). bump 규율 =
  evaluation :3-7/:30-35 미러(템플릿 변경 → 버전 bump).
- **DATA_MODEL gap 관측(오너 큐 — 정직 기록)**: RepositoryRelation 8필드(P8-1 실측)에
  prompt_version 컬럼 없음 → `AnalysisRun.prompt_version`과 달리 행 단위 버전 기록 불가. 본 wave의
  규율 = 상수 + docstring(템플릿 변경 시 bump). 7.5 fact_key join gap과 동일 등급 — 비차단.

## Schema 엄격성 (R-83.3)

| 필드 | 계약 | 미러 출처 |
|---|---|---|
| `score` | `int \| None`, ge=0 le=100 — **None=deferred/부족**(never zero) | evaluation :42-47 + has_deferred_judgement :135-142 어휘 |
| `explanation` | str non-empty(strip 검증) — 명명은 저장 컬럼 정합(worker decision 2) | DATA_MODEL :148 `explanation` Text NOT NULL + P8-2 struct 필드 |
| `evidence_ids` | list[str] ≥1 validator — **deferred도**(부족을 보인 근거 인용) | evaluation :76-81 |
| `confidence_label` | Literal["high","medium","low"] — **비저장**(컬럼 없음 — 검증/UI 신호) | evaluation :52-54 + P8-1 8필드 실측 |
| `limitations` / `missing_information` | list[str] default_factory=list | evaluation :55-60 |
| (relation_type) | **필드 부재** — LLM 출력이 relation type을 받지 않음, 고정 상수 | R-83.4 |

`extra="forbid"` 미설정(R1 — Pydantic default ignore 유지; PROJECT_CONTEXT 7.6 decision 5 미러,
차기 검토 유지). explanation은 데이터 — P8-6 React text-only 렌더 규율 계승 노트(docstring 기록).

## Validation ruling 구현 (R-83.4)

- **grounding 집합**(Coordinator ruling verbatim): 인용 가능 grounding = documentation category
  VALID Evidence per side. `purpose_grounding`이 구축 1회 — context 제시 집합 = 동일 집합(side
  라벨 포함) = validation 참조 집합(동일성 by identity). STALE/UNAVAILABLE = 인용 불가(policy
  filter — 거부 카운트 안함, P8-2 선례). side별 grounding 0 → precondition(R-83.5).
- **인용 3중 검증 pair 적응**(validate_evidence_references :62-105 미러): (1) 존재 — 인용 ID가
  양측 grounding union에 없으면 거부(위조; malformed 문자열도 동일 거부). (2) side 귀속 — 행이
  제시된 side의 run anchor(P8-2 `_run_anchor` facts 파생 — decision 6/10 선례) 소속 +
  repository_id가 그 side의 Repository 행과 정합. 검사 순서 = evaluation 미러(repository 먼저,
  run 나중). anchor None(facts 빈 side) = 귀속 불가 — 정직한 거부(결측은 부정 사실 아님).
- **위조/cross-side/cross-run → 전체 거부**(:133-139 규약 — 부분 유효 결과 허용 0). 메시지 =
  수신값 quoting(:117-118 규율 — ID/run/repository 실제값 인용).
- **side anchor 파생 = 최소형**(P8-2 decision 11 선례): repository 참조는 입력 Repository 행의
  직접 검사(P8-2의 side 내 일관성 최소형보다 강함 — facts-only 제약이 없는 입력 계약), run anchor는
  facts 파생. **완전형 run↔repository 교차 검증**(AnalysisRun.repository_id == Evidence.repository_id
  — DATA_MODEL :85)은 AnalysisRun 행 보유 P8-4 handoff(입력 계약 밖).
- **relation_type 고정**: PURPOSE_SIMILARITY는 LLM 출력이 받지 않음 — `PURPOSE_RELATION_TYPE`
  상수(execution.py, 도메인 `validate_relation_type`로 import 시점 fast-fail)가 P8-4 매핑 경계에
  적용. criterion-vocabulary 검증(:108-124) 패턴 적응 = 본 wave 생성 차원 1개(출력검증 대상 필드
  자체가 부재 — schema field-absence 테스트가 pin).
- bucket 충돌 엣지케이스(worker decision 13): 한 행이 양쪽 bucket에 동시 존재(병리적 호출자 오류 —
  프로덕션에서 불가, evidence는 run당 발급)하면 인용이 적어도 한 side 귀속을 만족하면 수용 —
  인용은 실제 grounding을 가리키므로 정직한 수용; 전 side 실패가 거부.

## 실행 흐름 (R-83.5)

```
execute_purpose_comparison(repository_a, repository_b, facts_a, facts_b,
                           evidence_a, evidence_b, llm_client)
  1. side run anchor      — ValueError unwrapped (multi-run side; P8-2 decision 6)
  2. purpose_grounding    — documentation VALID per side (ruling 집합, 구축 1회)
  3. grounding precondition — 양측 비어있지 않음; 실패 ValueError unwrapped
  4. build_comparison_context — context.py (side 라벨 grounding + 메타데이터 + doc 요약)
  5. build_comparison_messages — 고정 system + context-as-data
  6. llm_client.chat_completion — 3종 예외 wrap __cause__ (adapter sanitization 계승)
  7. model_validate_json   — ValidationError wrap __cause__
  8. validate_purpose_result — ComparisonEvidenceValidationError wrap __cause__
  9. 버전 기록             — GAP: 컬럼 없음 (docstring 정직 기록; 입력 객체 무변경)
  → PurposeSimilarityResult (score None 가능 — is_deferred_judgement 감지 seam)
```

- **precondition ValueError unwrapped**(execution.py step 3): `build_evaluation_context` :449-450 +
  PROJECT_CONTEXT 7.6 decision 7 "propagates unwrapped"/decision 11 "missing data is not a negative
  fact" 선례. precondition은 실행 실패가 아님 — 호출자 책임. 테스트가 미래핑(`not isinstance
  ComparisonSemanticError`) + LLM 미호출(`assert_not_called`) pin.
- **precondition-check 재사용 shape**(P8-4 소비 — worker decision 8): `purpose_grounding(evidence)`
  함수 노출 + 문서화된 규칙("양측 모두 non-empty; 하나라도 비면 SKIP_NO_CITABLE_EVIDENCE 스킵").
  spec의 "함수 또는 문서화된 규칙" 양쪽 모두 충족.
- **logging 0**: evaluation execution 선례(adapter sanitization; 예외 메시지에 API key 없음 —
  client.py §10 계승). import grep 증명 §Verification.
- **시그니처 제약 준수**: 양측 repository 메타데이터 + facts + evidence + 주입 client, session
  미수령(caller owns). `llm_enabled`/`llm_model` 409 API 게이트는 P8-5 스코프 — 본 모듈은 client
  주입만(docstring 기록).

## Context builder (R-83.6)

섹션(evaluation context.py 미러 적응):

- `repository_a`/`repository_b` — `_repository_section` :124-140 필드 미러(full_name/description/
  visibility/default_branch/provider/created_at/updated_at). **발명 금지** Option A 선례: description
  None은 None 그대로 통과(테스트 pin).
- `documentation_a`/`documentation_b` — readme/license presence 요약: `has_readme`/`has_license`
  (PRESENT/ABSENT = 의미 있는 값, UNKNOWN/missing = **None** — 결측을 부정 사실으로 위조 0, decision 3
  규율) + `truncated_facts`(value의 `partial: true` fact key 정렬 목록 — P8-2 truncated 공개 계승;
  스캐너 한계는 저장소 사실이 아니라 스캔 한계의 공개).
- `evidence` — 양측 grounding(side 라벨 항목별), side 내 **id asc**, **per-side cap**
  `MAX_EVIDENCE_ITEMS`(worker decision 6 — 전역 id-asc cap은 한 side를 전체 기아시킬 수 있음: UUID
  순서는 side 무관; per-side cap은 각 side를 evaluation의 단일 저장소 한도와 동일하게 제한),
  side A 블록 → side B 블록. **excerpt/content_hash 제외 pin**(§10 — 테스트가 key set + 본문
  부재 양방향). 필드 = evaluation evidence 섹션 미러 + side.
- `limits` — `{"max_evidence_items": 50}`: 실제로 작동하는 cap만 보고(evaluation limits-block
  precedent — documentation 요약은 고정 2키 어휘라 per-category cap 미작동).
- **side 대칭성**: A/B 결정론적, 입력 순서 의존 0(side 내 id-asc 정렬 + 고정 어휘 집합). 테스트 pin:
  동일 값 fresh 인스턴스 + 뒤집힌 grounding 순서 → 동일 context dict.
- value_json 신뢰 규율(worker decision 10): 서버 작성 JSON 신뢰(evaluation context.py :26-28
  precedent — 파싱 실패는 데이터 무결성 버그, 은폐 0). P8-2 정책의 방어 파싱은 결정론적 정책의
  계약이지 이 input-preparation 계층의 계약이 아님.

## 스킵 사유 코드 표 (R-83.7 — P8-4 verbatim 소비)

| 코드 | 상수 | 발화 조건 | 행 기록 |
|---|---|---|---|
| `no_citable_evidence` | `SKIP_NO_CITABLE_EVIDENCE`(P8-2 export **재사용**) | 어느 한 side grounding 0(precondition) | 미기록 |
| `deferred_judgement` | `SKIP_DEFERRED_JUDGEMENT`(**신규** — execution.py) | LLM score None(deferred) | 미기록 |
| (예외 전파) | `ComparisonSemanticError` | validation/LLM 실패 — skip 아님 | 0행(오류) |

- 신규 코드 지명(worker decision 3 — **오너 검토 요청 등급**): spec 후보 2종 중
  `deferred_judgement` 채택. 근거: `has_deferred_judgement` 어휘 미러(spec 명시) + P8-2 reason-code
  간결 어휘(no_present_facts 등 4종 스타일) 정합. "llm_" 접미는 LLM 계층 모듈 내에서는 self-evident
  (이 계층의 deferred 출처는 LLM뿐). 스킵 shape = P8-2 `ComparisonSkip(relation_type, reason)` 재사용 —
  P8-4가 `relation_type=PURPOSE_RELATION_TYPE`로 조립.
- 스킵 = 행 미기록(보류) = 완료 조건 4("분석 정보가 부족한 비교는 보류"). NULL≠0 규율 일관
  (score 0은 실제 계산 값 — is_deferred_judgement 테스트가 None/0 구분 pin).
- validation/LLM 실패 → 예외 전파: skip은 오류 은폐가 아님(정직한 실패 전파; P8-4 오케스트레이션
  zero-row 매핑 — 7.6 decision 11 선례).

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 사전 실측(변경 전) | PASS | 787 passed + 4 skipped, 28.11s — STATE.md P8-2 수치와 정밀 일치 |
| `pip install -e ".[dev]"` | PASS | exit 0 — 의존성 변경 0(pyproject.toml 무수정; skip 선례가 가능했으나 실행하여 exit 0 기록) |
| `ruff check .` | PASS | exit 0 — "All checks passed!"(신규 6파일: I001 1건 `--fix`로 소거 — context.py import 순서) |
| `ruff format --check .` | PASS | exit 0 — "151 files already formatted"(기준선 145 + 신규 6) |
| `pytest`(전체) | PASS | exit 0 — **842 passed, 4 skipped**(기준선 787+4 + 신규 55 정밀 일치), 28.05s |
| 신규 테스트 collect | PASS | 55 tests(43 함수; parametrized 6: score 범위 2+4, explanation 3, confidence 3+3, LLM 예외 3) |
| 순수성 import grep | PASS | 5모듈 import = stdlib 6(json/typing/collections.abc/datetime/uuid) + pydantic 2 + 패키지 내부 5 + 도메인 4(analysis/comparison/evidence/repositories — 타입·validator) + infrastructure.llm 3(prompts/execution만 — client 주입 계약) + evaluation.limits 1(순수 상수 cross-package — worker decision 16). 금지 패턴(sqlalchemy/logging/logger/session/engine/persisten/settings/httpx/requests/subprocess/os.system/socket/urllib/open() 매칭 = **execution.py docstring 3행(:13/:51/:58)뿐**, 코드 사용 0 |
| git 한정성 | PASS | `git status --porcelain -uall`: 신규 6파일 + `__init__.py` 수정 1건; `git diff --stat` = `__init__.py`(+50/-7) 단일; frontend/domain/api/docs/migration 0파일. commit/push 없음(Coordinator 영역) |
| 오염 스캔 | PASS | python codepoint 스캐너(6 range — CJK 4e00-9fff, 가나 3040-30ff, 키릴 0400-04ff, ZWSP 200b, 태국어 0e00-0e7f, LatinExt 1e00-1eff — Hangul 제외): 변경파일 7건 **0 hit**; 본 보고서 재스캔 결과 = §오염 스캔 절 기록 |
| 양성 대조 | PASS | chr() 픽스처(range당 문자 1개: U+4E2D/U+30C6/U+042F/U+200B/U+0E01/U+1E0D — literal 미사용, P8-1 함정 회피) temp 디렉터리 구성 → 스캔 **6 hit**(전 range 적출) → 픽스처 삭제 확인(`fixture removed: True`) |
| on-disk 검증 | PASS | memory 계승 관행: ASCII 마커 grep로 디스크 반영 확인(compare-v1 x2 / PURPOSE_RELATION_TYPE x2 / SIDE_A x2 / test_context_determinism x1) |

신규 테스트 55건(R-83.8 매트릭스 전체): ① prompt 고정 상수+버전 pin("compare-v1") ② system prompt
무주입(repository full_name 미포함) ③ context-as-data(이중 중괄호 양방향 pin) ④⑤ score 범위
(0/50/100/None 수용, -1/101 거부) ⑥ deferred≠zero ⑦ explanation non-empty 3종 ⑧ evidence_ids ≥1
⑨ deferred도 evidence ≥1 ⑩⑪ confidence Literal 수용 3/거부 3 ⑫ optional defaults ⑬ grounding
VALID-only 필터(STALE/타 category 제외) ⑭ precondition ValueError unwrapped(미래핑 + LLM 미호출
pin) ⑮ multi-run side fast-fail(메시지 quoting) ⑯ 시그니처 pin(session/run 파라미터 0) ⑰ 성공
흐름(필드 passthrough) ⑱ messages 역할+데이터 ⑲ 결정론적 messages ⑳ 3종 예외 wrap `__cause__`
(parametrized) ㉑ invalid JSON wrap ㉒ schema violation wrap ㉓ validation 실패 wrap ㉔ 유효 인용
통과 ㉕ 위조 ID 거부(quoting) ㉖ cross-side 거부 ㉗ cross-run 거부 ㉘ repository 부정합 거부
㉙ 전체 거부(유효+위조 혼합) ㉚ anchor None 귀속 불가 ㉛ side 라벨+순서+union 동일성 ㉜
excerpt/content_hash 제외 pin(key set + 본문 부재) ㉝ per-side cap(51→50, 최하위 id 유지) ㉞
limits 블록 ㉟ repository 섹션(필드 set + None 통과) ㊱ documentation 요약(PRESENT/ABSENT/partial
공개) ㊲ UNKNOWN→None ㊳ 결정론성+순서 무관 ㊴⑤ skip 코드 verbatim 2종 ㊶ is_deferred
None/0/100 구분 ㊷⑧ relation_type 상수 surface(단일 RELATION_TYPE export) + schema field-absence.

## Acceptance criteria

- [x] R-83.1 모듈 구조 — prompts/schemas/validation/execution 필수 4종 + context.py 별도 모듈
  (worker decision 1); 순수성 계약 import grep 증명(§Verification); `__init__` P8-2 export 8종 유지
  + 신규 추가
- [x] R-83.2 prompt/버전 — 고정 system prompt(저장소 입력 0) + context-as-data + "compare-v1" +
  bump 규율 + prompt_version gap 정직 기록(오너 큐)
- [x] R-83.3 schema — score int|None(0-100, None=deferred) / explanation non-empty / evidence_ids
  ≥1(deferred 포함) / confidence Literal 3종 분리 / defaults — 테스트 ④-⑫
- [x] R-83.4 validation — grounding ruling verbatim(VALID documentation per side) + 3중 검증 pair
  적응(존재/run anchor/repository) + whole-result rejection + relation_type 고정 — 테스트 ⑬㉔-㉚㊷㊸
- [x] R-83.5 실행 흐름 — precondition ValueError unwrapped + 3종 wrap `__cause__` + parse/validation
  wrap + 버전 gap docstring + logging 0 — 테스트 ⑭⑮⑳-㉓
- [x] R-83.6 context — 4섹션 + side 라벨 + id asc + per-side cap + excerpt/content_hash pin +
  limits + side 대칭 결정론 — 테스트 ㉛-㊳
- [x] R-83.7 스킵 의미 — precondition=`no_citable_evidence` 재사용 / deferred=신규 코드(오너 등급) /
  실패 전파 / 행 미기록 / `__init__` export 갱신 — 테스트 ㉔㊴㊵㊶
- [x] R-83.8 테스트 — 55건(43 함수), 전체 스위트 842+4 정밀 일치, 커맨드 계약 4종 exit 0
- [x] R-83.9 안전 — 저장소 콘텐츠 untrusted(system prompt 규율), 시크릿 로깅 0(logging import 0),
  저장소 코드 실행 0, client 주입만(llm 게이트 P8-5 소관), git owned path 한정(commit/push 없음)
- [x] R-83.10 P8-4 handoff — §Remaining work 전체 기록(결과 매핑/skip 표/precondition shape/완전형
  검증/prompt_version 결정/POSSIBLE_DUPLICATE 파생 입력)
- [x] 오염 스캔 0 hit + 양성 대조(chr() 픽스처 6 hit — 삭제 확인)

## Risks and limitations

- **prompt_version 기록 gap(DATA_MODEL — 오너 큐)**: RepositoryRelation 컬럼 없음 → 행 단위 버전
  기록 불가. 상수+docstring 규율로 대체(템플릿 변경 시 bump). 7.5 fact_key gap과 동일 등급 —
  비차단, 오너 검토 요청.
- **grounding 집합 구축은 attribution 필터 없음(ruling verbatim)**: R-83.4 grounding ruling은
  category+VALID만 규정 — 오염된 bucket(caller가 타 side 행을 잘못 배정)은 context에 제시된 채로
  지나고, LLM이 인용하면 validation에서 거부된다(정직한 실패 전파). P8-2 정책의 구축 시점 귀속
  필터와 다름 — ruling 문자 그대로 + 실패 지연 감지. 비프로덕션 엣지케이스(프로덕션에서 evidence는
  run당 발급 — bucket 오류는 호출자 버그).
- **완전형 run↔repository 검증 부재(의도 — P8-4 handoff)**: AnalysisRun 행이 입력 계약 밖.
  현재 = facts 파생 run anchor + Repository 행 직접 검사(최소형). 완전형(AnalysisRun.repository_id ==
  Evidence.repository_id — DATA_MODEL :85)은 P8-4 오케스트레이션(행 보유) 후보.
- **deferred 인용 의무의 LLM 의존**: score None이어도 evidence_ids ≥1(schema 강제) — LLM이 부족을
  보인 grounding을 인용하지 않으면 schema 거부(wrap 전파). endpoint 품질 의존 — 로컬 LLM 실엔드포인트
  검증은 완료 조건 :147/:151 오너 대기 동일 등급.
- **confidence_label 비저장**: 컬럼 없음(P8-1 실측) — 검증/UI 신호로만. 향후 영속화 결정 시
  스키마 변경 wave 필요(본 wave 무변경).
- **documentation 요약 어휘 = analyzer 어휘**: readme/license 2키 + partial 플래그만(다른 documentation
  신호는 수집기 부재 — Option A 발명 금지). truncated_facts는 스캔 한계 공개(부정 사실 아님).
- **LLM 출력 비결정성**: context/messages는 결정론적이나 점수/explanation은 endpoint 산출물 —
  스키마+검증 게이트가 형식·인용만 보장. 의미 품질은 P8-8 QA/오너 검토 표면.
- **FK PRAGMA 등 계승 한도**: 본 wave는 application 계층(무접촉) — 도메인/인프라 한도 기록 불변.
- **스킵 shape 상한 계승**: ComparisonSkip = relation_type + reason만(P8-2 규율) — deferred 세부
  (missing_information)는 행 미기록이므로 유실(스킵 = 보류의 정직한 요약; P8-4 로깅 후보).

## Remaining work

**P8-4 handoff 노트(R-83.10 — 오케스트레이션/영속화가 소비할 계약)**:

- **결과 매핑**(LLM 출력 → 저장 경계): `PurposeSimilarityResult` → P8-2
  `ComparisonDimensionResult(relation_type=PURPOSE_RELATION_TYPE, score=result.score,
  explanation=result.explanation, evidence_ids=tuple(sorted(result.evidence_ids)), sub_signals=())`.
  컬럼 매핑: score → `similarity_score`(0-100 int; deferred는 행 미기록이므로 저장 시 NOT NULL
  상당), explanation → `explanation`(Text NOT NULL — non-empty schema 보장), evidence_ids →
  `evidence_ids_json`(list(str) 변환 — FR-08 연결), created_at은 영속화 계층(`utc_now_naive`).
  **sub_signals=()**: LLM 차원은 하위 신호 없음(P8-2 결정론 차원과의 스키마 동일성 유지).
- **스킵 조립**(P8-4 오케스트레이션): precondition 프리체크 = `purpose_grounding(evidence_a)` /
  `purpose_grounding(evidence_b)` 양측 non-empty 확인 → 하나라도 비면
  `ComparisonSkip(relation_type=PURPOSE_RELATION_TYPE, reason=SKIP_NO_CITABLE_EVIDENCE)`(행
  미기록). execute 후 `is_deferred_judgement(result)` True →
  `ComparisonSkip(..., reason=SKIP_DEFERRED_JUDGEMENT)`(행 미기록). `ComparisonSemanticError` /
  unwrapped ValueError는 skip이 아님 —zero-row 오류 매핑(7.6 decision 11 선례). skip 코드 2종은
  package `__init__`에서 verbatim export 완료.
- **완전형 검증 후보**: run↔repository 교차 검증(AnalysisRun 행 보유 시 — DATA_MODEL :85) + 쌍
  정규화(UUID 문자열 순서 canonical — P8-1 ruling 1) + 자기 쌍 가드(P8-1 ruling 4)는 P8-4 프리체크
  소유(P8-2 handoff 계승 목록과 동일).
- **prompt_version 기록 결정**(DATA_MODEL gap — 오너 큐): RepositoryRelation에 컬럼 추가 wave인지
  상수 규율 유지인지 오너 결정 사항. 본 wave는 후자(정직 기록).
- **POSSIBLE_DUPLICATE 파생 입력**(FR-08 :147 — 언어 전용 금지 파생은 P8-4 ruling): PURPOSE 결과
  (`PurposeSimilarityResult` score/explanation/evidence_ids) + P8-2 `dependencies` sub_signal의
  `shared_members`(정규화 공유 패키지명) + `languages` shared_members(공유 언어명) — 파생 규칙
  (의미 유사 + 구조 신호 조합, 언어만으로 판정 금지)의 입력 표면. 본 wave는 PURPOSE_SIMILARITY만
  생성(테스트 pin — P8-2 ⑱ 역방향).
- 후속 wave: P8-4 오케스트레이션+영속화(작업 6), P8-5 Comparison API(llm_enabled/llm_model 409
  게이트 — 본 모듈이 client 주입만인 이유), P8-6 Comparison UI(explanation text-only 렌더 규율),
  P8-7 문서(§15), P8-8 QA 게이트.
- 제품오너 승인 필요 결정 사항: (1) `SKIP_DEFERRED_JUDGEMENT = "deferred_judgement"` 코드 지명
  (worker decision 3 — 오너 검토 요청 등급), (2) prompt_version 기록 gap(DATA_MODEL — 오너 큐),
  (3) per-side cap ruling(worker decision 6 — objection 시 조정 가능).

## Worker decisions

| # | 결정 | 근거 |
|---|---|---|
| 1 | context builder = **별도 `context.py`**(execution.py 내 아님) | spec "워커 실측 결정" 항목 — evaluation 패키지 레이아웃 미러(context.py 분리 = input-preparation/execution 단일 책임; spec이 "evaluation 미러"를 반복 지시) + P8-2 __init__ 코멘트의 recommendation 레이아웃 선례. 5모듈이 각자 미러 대응물 1:1 |
| 2 | 출력 필드명 = **`explanation`**(evaluation 어휘 `reasoning` 아님) | spec "필드 명명 워커 결정" 항목 — 저장 컬럼 `RepositoryRelation.explanation`(DATA_MODEL :148) + P8-2 `ComparisonDimensionResult.explanation` 정합 → P8-4 매핑 직접. evaluation의 `reasoning`은 평가 항목 모델 어휘(차이 기록) |
| 3 | 신규 skip 코드 = **`SKIP_DEFERRED_JUDGEMENT = "deferred_judgement"`** | spec 후보 2종 중 지명 — `has_deferred_judgement` 어휘 미러(spec 명시) + P8-2 간결 reason-code 스타일. **오너 검토 요청 등급**(spec 지시) |
| 4 | 오류 클래스 = `ComparisonSemanticError`(spec 지명) + `ComparisonEvidenceValidationError`(validation 경계 — EvaluationValidationError 대응물) | wrap 체인 미러: execution이 3계층 wrap, validation 오류는 별도 클래스로 판별 가능(P6-2 서브클래스 판별 선례와 동일 목적 — 독립 계층이라 서브클래스 불요) |
| 5 | 시그니처 = side별 4분할 + client 주입; 반환 = `PurposeSimilarityResult`(스키마 모델) | P8-2 `compare_runs` 4분할 선례(decision 10) + 쌍 본질. 반환 모델 = `execute_evaluation → EvaluationResult` 미러(스키마 모델 반환; ComparisonDimensionResult 매핑은 P8-4 경계 — R-83.10이 "LLM 출력 → struct" 매핑을 handoff로 규정) |
| 6 | evidence cap = **per-side** `MAX_EVIDENCE_ITEMS`(50) + side 내 id asc + A→B 블록 | 전역 id-asc cap은 한 side 전체 기아 가능(UUID 순서 side 무관) — side 대칭성(R-83.6) 위반. per-side = 각 side를 evaluation의 단일 저장소 한도와 동일하게 제한. 자연 행수(doc grounding ≤41/side)에서 cap 비작동 — 방어적 |
| 7 | limits 블록 = `max_evidence_items`만 | evaluation precedent "actually applies" — documentation 요약은 고정 2키 어휘라 per-category cap 미작동 |
| 8 | precondition = execute 내 명시 단계 + `purpose_grounding` 재사용 함수 | spec 흐름 "precondition → context" 순서 문자 그대로; P8-4 프리체크 소비 shape = "함수 또는 문서화된 규칙"(spec 허용) 양면 충족 |
| 9 | documentation 요약 = presence 2키 + `truncated_facts`(partial 공개) | "truncated 공개 계승" 지시 — documentation fact의 truncation 마커는 `partial`(facts.py presence_value/unknown_value 실측; P8-2의 `truncated` 플래그와 다른 키 — 문서 분석기 어휘). UNKNOWN partial도 공개(스캔 한계는 availability 무관) |
| 10 | value_json 신뢰 규율(파싱 실패 surfacing) | evaluation context.py :26-28 precedent(서버 작성 JSON 신뢰 — "data-integrity bug that should surface"). P8-2 방어 파싱은 결정론적 정책 계약(임의 입력) — LLM input-preparation 계층은 다름 |
| 11 | `extra="forbid"` 미설정 | R1 미러(PROJECT_CONTEXT 7.6 decision 5 — Pydantic default ignore 유지, Phase 5 체크포인트 재검토 후에도 이연) |
| 12 | validation = flat pair 파라미터(7종) + 신규 struct 없음 | evaluation flat 시그니처 미러(validate_evidence_references 4파라미터); P8-2 frozen struct 관행은 정책 결과물용 — 검증 입력은 호출 1회소진이라 최소 변경 |
| 13 | bucket 충돌 시 "적어도 한 side 통과 = 수용" | 병리적 호출자 중복 배정에서 인용은 실제 grounding을 가리킴 — 정직한 수용; 전 side 실패만 거부(프로덕션 불가 엣지케이스 — evidence run당 발급) |
| 14 | 테스트 파일명 = `test_comparison_semantic.py` | spec "test_comparison_semantic*.py(이름 워커 결정)" — 오류 클래스 어휘(ComparisonSemantic)와 정합 |
| 15 | `is_deferred_judgement` helper 노출 | evaluation `has_deferred_judgement`(:135-142) seam 미러 — 단일 결과이므로 "is" 동사; P8-4 스킵 매핑의 어휘 경계 |
| 16 | limits = **cross-package import**(`app.application.evaluation.limits`) | spec 허용 항목 — 실측 확인: limits.py는 `typing.Final` 상수만(pure). 재선언은 drift 위험; import가 단일 출처 |

## 오염 스캔 재스캔 (본 보고서 포함)

본 보고서 작성 후 6-range python 스캐너(§Verification과 동일 파이프라인 — CJK/가나/키릴/ZWSP/태국어/
LatinExt, Hangul 제외)로 스캔 실행:

- 변경파일 7건(신규 5모듈 + `__init__.py` + 테스트): **0 hit**(첫 패스부터 clean — 코드/테스트는
  English ASCII, 한국어가 필요한 데는 보고서뿐).
- 보고서 본문: 스캔 결과 = 아래 기록(초안 작성 시 유입 여부 확인).
- chr() 양성 대조: range당 문자 1개(U+4E2D/U+30C6/U+042F/U+200B/U+0E01/U+1E0D — literal 미사용)
  픽스처 구성 → 스캔 **6 hit**(전 range 적출) → 픽스처 삭제 확인(`fixture removed: True`).

실측 기록(P8-1/P8-2 정직 기재 패턴 재현 — 자기 적발 2회): **초안 1차 스캔 4 hit 적발** —
U+6B64/U+5730(한자 2문자, 스킵 사유 코드 표 절의 오입력), U+7269(한자 1문자, Risks의 LLM
비결정성 행 오입력), U+8655(한자 1문자, 본 절 초안 오입력). 전수 한글 순어로 교체 후 재스캔 =
**0 hit**. 이후 본 기록 절을 작성하면서 동일 4문자가 literal로 재인용되어 재스캔이 4 hit를 또
적발(P8-1 교훈 실증 — 오염은 기재 과정 자체에서 재유입된다) → 모든 코드포인트 지칭을 U+ 표기로만
교체(literal 0)하고 최종 재스캔 = **0 hit**. 변경파일 7건 + 본 보고서 전수: 0 hit(§Verification
오염 행과 동일 파이프라인 — scanner는 scratch 디렉터리에 보관, 저장소 무접촉).