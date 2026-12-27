# Phase 7-3: API decision + 재평가 트리거 + settings — Implementer Report

- Task ID: task_7da2992a971b
- Dispatch ID: ctx_2c050cb1f0d5
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Coordinator ruling R-D1~R-D4 그대로 Phase 7 API 표면을 완성했다. 서비스 계층은 전부 기존 것
(record_decision/get_current_decision/list_decision_history — P6-5 / reevaluate_repository — P5-5 /
generate_recommendation — P6-4 idempotent)이고 이 wave는 노출 + 합성 조립만 한다. 신규 9파일
(routes/schemas 3종 x 2 + main.py registration)으로 엔드포인트 5종을 제공한다 —
`POST /repositories/{repository_id}/decisions` (append-only 기록; repository 결손 → 404 opaque
라우터 사전 조회 — FK 미강제 방어, P7-2 W-6 선례; 잘못된 category → **422 + 단일 fixed message**
"invalid final_category" — 서비스 validator ValueError 매핑, 입력 값 절대 미반영; recommendation_id
사전 조회 없음 R-D2.3 계승), `GET .../decisions/current` (**200 `{"decision": DecisionOut | null}`**
— 이력 없음은 상태, 404 아님), `GET .../decisions/history` (`{"items","count"}` envelope — 서비스
`(created_at, id)` 오름차순 passthrough), `POST .../reevaluation` (**동기 실행** P3-4 관행 —
**R5 수렴 게이트**가 client 생성과 어떤 파이프라인 호출보다 이전: `llm_enabled=False` → 409 /
`llm_model=""` → 409 각 fixed message; 통과 시에만 `OpenAIClient(settings)` 생성 — app 내 최초
프로덕션 생성 지점, 생성자 실측 미러 → `reevaluate_repository` → **R-S4.7 합성**
`generate_recommendation`(새 run에 대해 멱등 호출); 오류 매핑: AnalysisRepositoryNotFoundError →
404, EvaluationExecutionError/ReevaluationError/generate 실패 → **502 + 단일 fixed message** "reevaluation
did not complete" — run/평가 row는 커밋 유지, FAILED run은 오류가 아닌 정직한 200 상태),
`GET /settings/llm` (**비시크릿 4필드만** — llm_api_key/GitHub 토큰 presence 절대 미포함).
**분리 규율(R-D5)**: decision 라우터는 recommendation을 쓰지 않는다 — record_decision은
recommendation_id를 read-only 참조로 다루고 테스트가 response-side(6필드 key set) + row-comparison
(byte-identical snapshot)로 증명한다. 라우터 모듈 상단에 P7-4 frontend 이관 대상 contract 전문을
한국어 본문 + 영문 식별자로 고정했다(본문은 아래 "Contract docstring" 절 — 3 라우터 전문). 신규
테스트 **22건**(decision 12 / reevaluation 8 / settings 2 — 과제 8영역 + 분리 규율 + contract pin;
과제 추정 ~16-20 초과 근거는 W-9) 포함 전체 pytest **731 passed + 4 skipped**(기준선 709+4 + 신규만
증가), 명령 계약 4종 전부 exit 0. frontend/docs 무접촉(git status 확인 — frontend 76/76 불변 전제).
기존 라우터 5종(health/repositories/evidence/analysis/evaluation — analysis는 상수 읽기만)/서비스
계층/도메인/마이그레이션 무수정. **커밋은 수행하지 않았다(과제 범위 아님).**

### 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices, objection 시 조정 가능)

| 결정 | 선택 | 근거 |
|---|---|---|
| **W-1 `_MSG_REPOSITORY_NOT_FOUND` 재사용** | no-contact analysis 라우터의 상수를 **import**(읽기 전용 재사용) | task가 상수 재사용을 명시적으로 허용; P7-2 W-1 선례. analysis.py는 무수정. objection 시 W-2 선례(duplication)로 전환 가능 |
| **W-2 helper 중복** | `_parse_uuid`(decision+reevaluation), `_run_to_out`/`_recommendation_to_out`(reevaluation)을 **수정본으로 복제**(import 아님) | P4-3 결정 6 계보 — no-contact 모듈의 private helper는 import 대신 중복. key set은 P7-1/P7-2 contract-shape 회귀 테스트가 고정(변경 시 drift 감지) |
| **W-3 main.py `settings_routes` alias** | `from app.api.routes import settings as settings_routes` 별도 문 + justify comment | `create_app(settings: Settings \| None)` 파라미터가 함수 내 모듈명을 shadow → `settings.router`는 AttributeError; task의 import 열거(7명)에 settings가 빠져 있었으나 R-D4는 include_router 줄을 요구; ruff isort(I001)가 `as` import를 별도 statement로 강제. 대안(create_app 파라미터 개명)은 무관 변경으로 거부 |
| **W-4 합성 실패 catch 표면 `(ValueError, IntegrityError)`** | generate_recommendation 실패는 문서화된 호출자 처리 타입 2종만 502로 매핑; 그 외 예기치 못한 예외는 FastAPI generic 500 | 서비스 계약(P6-4 R-S4.6 docstring)이 호출자 처리 타입을 ValueError(중복/방어 가드) + IntegrityError(pre-check/commit race)로 한정; BLE001 규율(저장소 내 `noqa: BLE001`는 isolation contract에만 사용 선례); P1 관행(예기치 못한 예외 → generic 500 — 코드 발명 없음). 초안의 broad except는 ruff BLE001 적발 후 계약 조사로 수정 |
| **W-5 DecisionRequest typing** | `final_category: str` plain + `recommendation_id: UUID \| None` | plain str는 잘못된 값을 서비스 validator → fixed 422로 보낸다(Literal로 고정하면 pydantic 422가 입력 값을 반사 — R-D1 opaque 위반); malformed uuid-form은 pydantic 표준 request validation 422(P4-1/P4-3 request-input 관행 — path id의 opaque 404 규율과 층이 다름) |
| **W-6 decision check order** | repository 사전 조회(404)가 서비스 호출(422)보다 이전 | 주소(payload)보다 먼저 검증; record_decision은 자체 repository 확인이 없으므로 사전 조회가 유일한 repository 방어 |
| **W-7 reevaluation 무사전 조회** | repository 404는 서비스 `AnalysisRepositoryNotFoundError` 매핑(source of truth) | task 오류 매핑 절이 지정; run_analysis가 run 생성 전에 raise — 라우터 사전 조회는 서비스 검사의 중복이 된다. malformed id는 `_parse_uuid`에서 short-circuit |
| **W-8 fixed message 어휘 확정** | 4종 메시지 — task 예시 문구 verbatim + 409 pair 평행 구성 | "invalid final_category"/"reevaluation requires llm evaluation to be enabled"/"reevaluation did not complete"는 task 예시 그대로; "reevaluation requires llm model to be configured"는 worker 확정(평행 pair) — 아래 어휘 확정 목록 참조 |
| **W-9 테스트 22건(추정 ~16-20 초과)** | ReevaluationError → 502 매핑 테스트 + contract-shape pin 추가 | 문서화된 매핑(EvaluationExecutionError와 동일 502 shape) 전부에 테스트 존재 — 과소가 아닌 매핑 completeness. 건수 범위는 과제의 추정치임을 기록 |
| **W-10 502 logging 규율** | 파이프라인 실패 log는 fixed text만(런 id 없음); 합성 실패 log는 `run_id=%s` 포함 | 파이프라인 예외는 run id를 운반하지 않음(서비스가 run id/reason을 이미 log); 합성 실패 시에는 reevaluate 성공 후라 run id 사용 가능. 내용(저장소 데이터)은 절대 미포함 — P3-4 관행 |
| **W-11 FinalCategoryLiteral 독립 mirror** | schemas/decision에 별도 정의(schemas/evaluation의 RecommendedCategoryLiteral import 아님) | 모듈별 mirror 관행(P7-1/P7-2 W-4 — 각 schemas 모듈이 자기 wire contract의 mirror를 소유); 동일 domain 상수(RECOMMENDED_CATEGORIES 6종)against drift-pin 테스트 |
| **W-12 FAILED run 테스트 = 실 파이프라인** | local_path=None repository로 real run_analysis 경유(경계 해석 실패 → committed FAILED run) — monkeypatch 없음 | filesystem 접근 없는 가장 정직한 분석 실패 시뮬레이션; P5-5 skip 계약(grounding 없는 합성은 정직 skip)을 실 코드로 증명 |
| **W-13 합성 실패 테스트 주입 = ValueError** | `save_recommendation` boom을 `ValueError("recommendation draft carries no evidence ids")`로 주입 | W-4의 문서화된 호출자 처리 표면(guard family) 중 하나; IntegrityError arm은 동일 매핑(계약 completeness — 테스트는 대표 표면 1종으로 충분) |

## Files

- `backend/app/api/routes/decision.py`: **신규** — 라우터 3엔드포인트(R-D1), contract-pinned docstring(한국어 본문 + 영문 식별자), `_parse_uuid`/`_decision_to_out` private helper(W-2), `_MSG_INVALID_CATEGORY` 상수(신규 422 메시지), `_MSG_REPOSITORY_NOT_FOUND` 재사용(W-1 import), `SessionDep` alias 관행. 라우터 prefix 없음, tags=["decision"].
- `backend/app/api/schemas/decision.py`: **신규** — `DecisionOut`(6필드 — grade류 제외, DATA_MODEL :126-137), `DecisionRequest`(W-5 typing), `DecisionResponse`/`DecisionHistoryResponse` envelope, `FinalCategoryLiteral`(RECOMMENDED_CATEGORIES 6종 mirror — W-11).
- `backend/app/api/routes/reevaluation.py`: **신규** — 트리거 엔드포인트 1종(R-D2), R5 수렴 게이트(client 생성 이전), `OpenAIClient(settings)` 최초 프로덕션 생성 지점(context manager), R-S4.7 합성 호출, 오류 매핑(404/409x2/502), fixed message 3종, helper 중복 3종(W-2), `tags=["reevaluation"]`.
- `backend/app/api/schemas/reevaluation.py`: **신규** — `ReevaluationResponse`(run/evaluations_count/recommendation — AnalysisRunOut/RecommendationOut 공유 schemas 재사용, 신규 schema 발명 없음).
- `backend/app/api/routes/settings.py`: **신규** — `GET /settings/llm`(R-D3), `request.app.state.settings` 읽기(P1 관행), tags=["settings"].
- `backend/app/api/schemas/settings.py`: **신규** — `LlmSettingsOut`(비시크릿 4필드 — llm_api_key/GitHub 토큰 presence 미포함이 contract에 고정).
- `backend/app/main.py`: **수정(+20/-1)** — import 블록 확장(parenthesized 7명 알파벳순: analysis/decision/evaluation/evidence/health/reevaluation/repositories) + `settings_routes` alias 별도 statement(W-3 — justify comment 포함) + include_router 3줄(evaluation 뒤: decision/reevaluation/settings_routes). 무관 변경 없음.
- `backend/tests/test_decision_api.py`: **신규** — 테스트 12건(Verification 목록 참조).
- `backend/tests/test_reevaluation_api.py`: **신규** — 테스트 8건(P5-1 MockTransport + P5-5 seam 관행; route 모듈 `OpenAIClient` 심볼 patch counting factory).
- `backend/tests/test_settings_api.py`: **신규** — 테스트 2건(4필드 shape + secret marker 부재).
- `.orca/state/reports/task_7da2992a971b-implementer.md`: 본 보고서.
- **무변경(읽기 전용 확인):** `app/api/routes/{health,repositories,evidence,analysis,evaluation}.py`(analysis는 `_MSG_REPOSITORY_NOT_FOUND` 상수 읽기만), `app/domain/**`, `backend/alembic/**`, `app/application/services/**`(P3~P6 전체), `app/application/evaluation/**`, `app/infrastructure/llm/client.py`(생성 관행 실측만), `frontend/**`, 설계 문서, `pyproject.toml` — git status/diff 대조.

## Verification

모든 명령 cwd `backend/`, 인터프리터 `.venv/Scripts/python.exe`(Python 3.13). 명령 계약 #1-4 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 확인 | PASS | `pytest` = **709 passed, 4 skipped** — task 스펙 기준선(P7-2 최종)과 정확히 일치 |
| #1 `pip install -e ".[dev]"` | PASS | exit 0 |
| #2 `ruff check .` | PASS | "All checks passed!" exit 0 — 저장소 전체 |
| #3 `ruff format --check .` | PASS | "138 files already formatted" exit 0 (기준선 129 + 신규 9파일; 신규 파일 9종은 최초 Write 후 trailing-newline/line-join 교정 후 포매터 확인) |
| #4 `pytest` (최종) | PASS | **731 passed, 4 skipped** = 기준선 709+4 + 신규 22만 증가 (decision 12 / reevaluation 8 / settings 2) |
| 신규 파일 단위 pytest | PASS | `tests/test_decision_api.py` = 12 passed; `tests/test_reevaluation_api.py` = 8 passed; `tests/test_settings_api.py` = 2 passed |
| frontend/docs 무접촉 | PASS | `git status --short frontend/ docs/` 출력 없음 — frontend 테스트 미실행(무접촉, 커맨드 계약은 backend 한정; 76/76 불변 전제) |
| git status 소유 범위 | PASS | 내 변경분만: `M backend/app/main.py` + `??` 신규 9파일 + 본 보고서 |
| main.py diff 형태 | PASS | `git diff` = +20/-1 — import 블록 확장 + settings_routes alias(comment) + include_router 3줄; 무관 변경 없음 |
| 라우터 registration smoke | PASS | `app.openapi()['paths']` = 18 paths (기준선 13 + 신규 5: POST decisions / GET decisions/current / GET decisions/history / POST reevaluation / GET settings/llm) — 경로 충돌 없음 |
| 외부 문자 오염 스캔 | PASS | 신규 파일 non-ASCII = Hangul + EM DASH뿐(§는 기존 관행 — analysis.py "§10" 선례); CJK ideograph/CJK 구두점/fullwidth 문자 **0**; 화살표는 ASCII `->` |
| 시크릿 노출/로깅 없음 | PASS | settings 테스트: marker 값(llm_api_key/github_token에 심은 합성 문자열)이 응답 text에 부재 + 키 부재 어서션; 라우터 logging은 fixed text/run id만 — 시크릿 경로 없음(AGENTS safety) |
| shell=True/저장소 코드 실행/GitHub 쓰기 없음 | PASS | reevaluate는 기존 파이프라인 호출만(run_analysis → evaluation → synthesis — 저장소 스크립트 실행 경로 없음); git 쓰기/subprocess 없음; 테스트는 MockTransport(외부 LLM 호출 0) + hermetic settings(실 .env 차단); 프로덕션 기본은 llm_enabled=False → 409 게이트 |

### 신규 테스트 22건 목록 (기능 영역 매핑)

- **결정 기록 (R-D1):** `test_record_decision_happy_path`(필드 fidelity + append-only — 2회 기록 → 2 rows, 첫 row 불변) / `test_record_decision_with_recommendation_reference`(recommendation_id 참조 저장 — 존재 사전 조회 없음 R-D2.3)
- **결정 invalid category:** `test_record_decision_invalid_category_returns_422`(422 + `{"detail": "invalid final_category"}` + "not-a-category" 응답 text 부재 + row 0건)
- **결정 current/history:** `test_get_current_decision_absent_returns_null`(200 + null — 404 아님) / `test_get_current_decision_returns_latest`((created_at, id) 내림차순 — 명시적 timestamp, created_at이 id보다 우선) / `test_list_decision_history_ascending_passthrough`(out-of-order insert 100/300/200 + 동일 created_at tie → [100,200,300] 서비스 순서 그대로) / `test_list_decision_history_scoped`(repo B의 이른 row가 섞이지 않음)
- **결정 404 family:** `test_record_decision_repository_404_family` / `test_get_current_decision_repository_404_family`(unknown + malformed 동일 opaque)
- **분리 규율 (R-D5):** `test_record_decision_does_not_touch_recommendation`(response key set == 결정 6필드 + recommendation row byte-identical snapshot)
- **R5 수렴 게이트:** `test_reevaluation_llm_disabled_returns_409`(factory_calls == [] client 미생성 + handler_calls == [] MockTransport 호출 0 + run row 없음) / `test_reevaluation_llm_model_unset_returns_409`
- **재평가 happy/FAILED:** `test_reevaluation_happy_path`(200 envelope — run SUCCEEDED + prompt_version == PROMPT_VERSION + model_identifier == MODEL + evaluations_count == 1 + recommendation 9필드 + category in RECOMMENDED_CATEGORIES + analysis_run_id == run.id + handler_calls == 1 + factory_calls == 1) / `test_reevaluation_failed_run_returns_honest_state`(실 파이프라인 — local_path=None repository: 200 + status FAILED + error_summary truthy + count 0 + recommendation null + handler_calls == [])
- **재평가 오류 매핑:** `test_reevaluation_repository_404_family`(unknown은 서비스 도달 → AnalysisRepositoryNotFoundError → 404; malformed는 short-circuit; run 0건) / `test_reevaluation_execution_error_returns_502`(MockTransport HTTP 500 → 실 LLMAdapterError → 실 execute_evaluation wrap → EvaluationExecutionError → 502 fixed; "LLM endpoint" 미반영; run 커밋 관측은 기존 run-list/evaluations 엔드포인트로 — run SUCCEEDED + prompt_version None + evaluations {"items":[],"count":0}) / `test_reevaluation_persistence_error_returns_502`(save_evaluation_result boom → ReevaluationError → 502; run은 커밋 유지 SUCCEEDED + evaluations 0) / `test_reevaluation_generate_failure_returns_502`(save_recommendation boom ValueError → 502; run+evaluations는 유효하게 커밋(prompt_version == PROMPT_VERSION, count 1) + recommendation 엔드포인트 null — 멱등 재시도 안전 문서화)
- **settings:** `test_get_llm_settings_shape`(4-key 정확 집합 + 값 verbatim) / `test_get_llm_settings_excludes_secrets`(marker 부재 + 시크릿 키 부재)
- **contract pin + drift:** `test_contract_key_sets_pinned`(DecisionOut + current/history envelope key 집합 고정 — P7-4 이관 대비) / `test_schema_literals_mirror_domain_constants`(FinalCategoryLiteral ↔ RECOMMENDED_CATEGORIES 6종)

## Contract docstring (P7-4 이관 대상 전문 — 3 라우터 모듈 docstring의 wire contract 블록)

### `backend/app/api/routes/decision.py`

```text
POST /repositories/{repository_id}/decisions
body: {"final_category": str, "recommendation_id": str|null,
       "decision_reason": str|null}
200 -> DecisionOut
DecisionOut: id(string/uuid, opaque), repository_id(string/uuid, opaque),
  recommendation_id(string/uuid|null — None=직접 결정),
  final_category("PIN_CANDIDATE"|"KEEP"|"IMPROVE"|"ARCHIVE_CANDIDATE"|
  "DELETE_CANDIDATE"|"NEEDS_REVIEW"), decision_reason(string|null),
  created_at(string ISO8601)
- 기록: append-only 신규 row (record_decision — 1 commit은 서비스
  책임). 사용자 경로는 6개 카테고리 전부 유효 (R-D2.1 —
  DELETE_CANDIDATE는 사용자 결정 경로; P6-3 도달불가 규율은 AI
  출력 경로에만 적용).
- repository 결손 -> 404 opaque (라우터 사전 조회 — FK 미강제 한계
  방어, P7-2 W-6 선례; 서비스 예외가 아님 — record_decision은
  repository 확인이 없다).
- 잘못된 category -> 422 {"detail": "invalid final_category"}
  (fixed message — 서비스 validator ValueError 매핑; 입력 값은
  절대 미반영, opaque).
- recommendation_id: 존재 사전 조회 없음 (R-D2.3 계승 — FK 선언이
  제약을 운반; 문서화된 한계: SQLite FK PRAGMA는 기본 off).
  malformed uuid-form 문자열 -> FastAPI 표준 request validation
  422 (pydantic — P4-1/P4-3 request-input 관행).

GET /repositories/{repository_id}/decisions/current
200 -> {"decision": DecisionOut | null}
- 이력 없음은 오류가 아니라 상태: 200 + null (P7-2 recommendation
  미러 — "결측은 부정 사실 아님"). 404 아님.
- 현재 결정 = 가장 최근의 유효한 결정 (get_current_decision —
  (created_at, id) 내림차순 첫 행; DATA_MODEL :137).
- repository 결손 -> 404 opaque (사전 조회; 동일 메시지).

GET /repositories/{repository_id}/decisions/history
200 -> {"items": [DecisionOut], "count": <int>}
- 순서: 서비스 passthrough — list_decision_history의 (created_at, id)
  오름차순 그대로 (정렬 재발명 금지 — ruling R-D1; id tie-break는
  P6-5 선례).
- 빈 목록: {"items": [], "count": 0} (P1/P7-1/P7-2 envelope shape).
- repository 스코프: 다른 repository의 결정은 섞이지 않는다.
- repository 결손 -> 404 opaque (사전 조회; 동일 메시지).

(세 엔드포인트 모두: unknown 또는 malformed repository_id -> 404
{"detail": "repository not found"} — opaque; malformed == unknown,
P4-3 decision 1 패턴; analysis 라우터 상수 읽기 전용 재사용 —
P7-2 W-1 선례.)
```

P7-4 frontend 클라이언트 참고: 인증 없음(MVP local-first), 에러는 FastAPI 표준 `{"detail": <string>}`(404 repository / 422 category / 409 게이트 — fixed plain string, code vocabulary 없음), history envelope은 `{"items", "count"}`, current envelope은 `{"decision": ... | null}`. append-only — 수정/삭제 경로 없음(화면에서도 제공 금지).

### `backend/app/api/routes/reevaluation.py`

```text
POST /repositories/{repository_id}/reevaluation
200 -> {"run": AnalysisRunOut, "evaluations_count": <int>,
        "recommendation": RecommendationOut | null}
- AnalysisRunOut/RecommendationOut: P7-1/P7-2 shape 재사용 (공유
  schemas 위치 — schemas/analysis, schemas/evaluation).
- 동기 실행: 응답은 완료된 트리거 결과. FAILED run (분석 실패)은
  오류가 아니다: 200 + run.status="FAILED" + evaluations_count=0 +
  recommendation=null (정직 상태 — P5-5 skip 계약; grounding 없는
  합성은 정직 skip).
- recommendation null은 grounding 부재일 때 (상태, 오류 아님 —
  availability 철학 미러 "결측은 부정 사실 아님").
- 게이트 거부: 409 {"detail": <fixed message>} (위 R5 수렴 게이트 —
  client 생성도 호출도 안 함).
- unknown 또는 malformed repository_id -> 404
  {"detail": "repository not found"} (analysis 라우터 상수 읽기 전용
  재사용 — P7-2 W-1 선례; malformed == unknown).
- repository row 결손 (valid uuid) -> 404 동일 opaque 메시지 (서비스
  ``AnalysisRepositoryNotFoundError`` 매핑 — ``run_analysis``가 run
  생성 전에 raise).
- 파이프라인 실패 (``EvaluationExecutionError`` unwrapped /
  ``ReevaluationError`` persist wrap) 또는 합성 실패
  (``generate_recommendation`` — save rollback + 원본 재상승;
  멱등이라 재시도 안전) -> 502
  {"detail": "reevaluation did not complete"} (단일 fixed message —
  logger.error는 run id 가능, 내용 절대 금지). run/평가 row는
  커밋된 상태 유지 (정직 상태 — run 목록 엔드포인트로 관측 가능;
  응답만 실패 보고).
- 합성 실패의 catch 표면: 서비스 계약이 호출자 처리 타입을
  ``ValueError`` (중복/방어 가드) + ``IntegrityError`` (pre-check/
  commit race)로 한정 (P6-4 R-S4.6) — 그 둘만 502로 매핑. 그 외
  예기치 못한 예외는 P1 관행대로 FastAPI generic 500 (코드 발명
  없음; BLE001 규율).
```

P7-4 frontend 클라이언트 참고: 동기 트리거 — 요청은 분석+평가+합성 완료를 기다린다(P3-4 관행; RUNNING 중간 상태는 run 목록 엔드포인트 `GET /repositories/{repository_id}/analysis-runs`로 관측). 게이트 거부는 `llm_enabled`/`llm_model` 설정 문제 — settings 엔드포인트로 진단 가능. 재시도는 안전(idempotent 합성).

### `backend/app/api/routes/settings.py`

```text
GET /settings/llm
200 -> {"llm_enabled": bool, "llm_model": str, "llm_base_url": str,
        "llm_timeout_seconds": int}
- 비시크릿 4필드 (config.py :35-39) verbatim passthrough.
- 오류 경로 없음: 순수 settings 읽기 (DB/외부 호출 없음 — 예기치 못한
  실패는 P1 관행대로 FastAPI generic 500; 코드 발명 없음).
```

P7-4 frontend 클라이언트 참고: `llm_api_key`/GitHub 토큰 presence는 응답에 절대 없음(secret 경계 — 화면은 4필드 표시만). `llm_enabled=False`는 유효한 표시 상태(gating 없음 — 재평가 트리거의 409 게이트가 enforcement 지점).

## Fixed message 어휘 확정 목록 (W-8)

| 메시지 (verbatim) | Status | 정의 위치 | 트리거 |
|---|---|---|---|
| `repository not found` | 404 | `analysis.py` `_MSG_REPOSITORY_NOT_FOUND` (읽기 전용 재사용 — W-1) | unknown/malformed repository_id(4개 경로 전부) + decision 라우터의 repository row 결손(사전 조회) + reevaluation의 서비스 예외 매핑 |
| `invalid final_category` | 422 | `decision.py` `_MSG_INVALID_CATEGORY` (신규) | record_decision validator ValueError — 입력 값 미반영 |
| `reevaluation requires llm evaluation to be enabled` | 409 | `reevaluation.py` `_MSG_LLM_DISABLED` (신규) | R5 게이트 — `llm_enabled=False`(client 생성/호출 미수행) |
| `reevaluation requires llm model to be configured` | 409 | `reevaluation.py` `_MSG_LLM_MODEL_UNSET` (신규 — worker 확정, 평행 pair) | R5 게이트 — `llm_enabled=True` + `llm_model=""` |
| `reevaluation did not complete` | 502 | `reevaluation.py` `_MSG_REEVALUATION_INCOMPLETE` (신규 — 단일) | EvaluationExecutionError / ReevaluationError / generate 실패 전부 동일 메시지 |

## OpenAIClient 생성 관행 실측 기록 (task 요구 — `infrastructure/llm/client.py` 생성자 실측 후 미러)

- **생성자 시그니처(실측):** `OpenAIClient(settings, *, http_client: httpx.Client | None = None)` — settings는 positional(읽는 필드: `llm_base_url` / `llm_model` / `llm_api_key` / `llm_timeout_seconds` — config.py :35-39); `http_client`는 선택 주입(테스트 경로).
- **`.model` 속성:** `settings.llm_model` 미러 — P5-5가 run에 기록하는 `model_identifier`(reevaluation happy path 테스트가 `== MODEL` 어서션).
- **API key:** `self._api_key` private — 로깅/노출 영구 없음(section 10 규율). 라우터는 시크릿 관련 아무것도 log하지 않는다.
- **소유권:** `_owns_client = http_client is None` — 주입 client는 `close()`가 no-op; 소유 client만 `close()`/`__exit__`로 종료.
- **Context manager:** `__enter__`는 self 반환, `__exit__`는 소유 client를 close.
- **라우터 생성 지점:** `with OpenAIClient(settings) as client:` — `reevaluate_repository(session, settings, parsed, client)`에 전달. **app/ 내 최초 프로덕션 생성 지점**(P5/P6에서는 테스트 factory 주입만 존재했음). context manager 형태가 소유권 관행을 미러(종료 시 소유 httpx.Client close).
- **테스트 주입:** route 모듈 심볼(`reevaluation_routes.OpenAIClient`)을 counting factory로 patch — factory는 `OpenAIClient(settings, http_client=httpx.Client(transport=httpx.MockTransport(handler)))` 반환(주입 경로 `_owns_client=False` + P5-1 MockTransport 관행: `.invalid` TLD + 합성 키). `factory_calls`/`handler_calls` 카운터로 409 경로의 "client 미생성 + 외부 호출 0"을 증명.

## Acceptance criteria

- [x] R-D1 decision 라우터 3엔드포인트 — POST/current/history; 404 opaque 사전 조회(FK 미강제 방어); 422 + "invalid final_category" fixed(값 미반영); recommendation_id 사전 조회 없음; DecisionOut 6필드(grade류 제외); Literal drift pin — 테스트 12건으로 증명
- [x] R-D2 재평가 트리거 — 동기 실행; R5 수렴 게이트 409x2(client 생성 이전); OpenAIClient 생성 관행 미러(app 최초 프로덕션 지점); R-S4.7 합성(generate_recommendation 멱등); 오류 매핑 404/502(단일 fixed); FAILED run = 정직한 200 — 테스트 8건으로 증명
- [x] R-D3 settings — GET /settings/llm 비시크릿 4필드 verbatim; request.app.state.settings; secret marker 부재 테스트
- [x] R-D4 main.py — import 확장 + include_router 3줄(+20/-1, 무관 변경 없음; W-3 alias 기록)
- [x] 분리 규율 (R-D5) — decision 라우터는 recommendation을 쓰지 않음: response key set 6필드 + row byte-identical snapshot 테스트
- [x] 정직한 상태 — current 이력 없음 200+null / FAILED run 200 / recommendation null(404·오류 아님)
- [x] contract-pinned docstring 3종 — 라우터 모듈 상단(한국어 본문 + 영문 식별자); 보고서에도 전문 수록(위)
- [x] 테스트 22건 — 과제 8영역 + 분리 규율 + contract pin 커버(위 목록); 기준선 무손상(709+4 유지 + 신규만 증가)
- [x] 커맨드 계약 exit 0 — pip install / ruff check / ruff format --check / pytest 전부 PASS; 최종 **731 passed + 4 skipped**
- [x] frontend/docs 무접촉 — git status frontend/ docs/ 비어 있음(76/76 불변 전제)
- [x] 금지 사항 — decision update/delete 경로 없음(append-only), recommendation 쓰기 없음(decision 라우터), 시크릿 노출/로깅 없음, shell=True 없음, 저장소 코드 실행 없음(reevaluate는 기존 파이프라인 호출만), GitHub 쓰기 없음, 외부 LLM 호출 없음(테스트 MockTransport 제외 — 프로덕션은 llm_enabled=False 기본 차단), 기존 라우터 5종/서비스/도메인/마이그레이션 무수정
- [x] 커밋 없음 — task에 미할당(산출물 = 보고서 + worker_done 1건)

## Risks and limitations

1. **`_MSG_REPOSITORY_NOT_FOUND` 재사용 결합 (W-1):** analysis 라우터의 private 상수를 import했다. task가 상수 재사용을 명시했고 읽기 전용이지만 private symbol 간 결합이다 — upstream rename 시 import가 startup에서 깨진다. 문자열 동일 + 테스트가 상수로 대조하므로 drift 위험은 낮음; objection 시 W-2 선례(duplication)로 전환 가능.
2. **합성 실패 catch 표면이 좁음 (W-4):** `(ValueError, IntegrityError)` 외 예기치 못한 save 실패(예: OperationalError "database is locked")는 P1 관행대로 generic 500이 된다. 전 예외 → 502를 원하면 한 줄 확장(+noqa BLE001 필요 — 저장소 선례상 isolation contract에만 사용) — Coordinator 승인 사안.
3. **recommendation_id malformed → pydantic 422 (W-5):** 입력 값이 반사된다(request validation 층 관행 — P4-1/P4-3). path id의 opaque 404 규율과 층이 다르다 — contract 블록에 문서화됨. 결정: request-input 관행 우선.
4. **FK 미강제 한계 계승 (R-D2.3):** recommendation_id 존재가 사전 검사되지 않는다 — 없는 recommendation을 참조하는 decision이 저장될 수 있다(SQLite FK PRAGMA 기본 off; 서비스-level 문서화된 한계).
5. **Literal mirror의 DB 무제약 공존 (W-11):** vocabulary 외 값이 DB에 직접 삽입되면(도구/수동) 응답이 500(pydantic)이 된다 — P7-1/P7-2 W-4와 동일 한계(app-layer validator가 정상 경로를 지킴).
6. **동기 트리거의 요청 차단:** 분석+평가+합성이 완료될 때까지 요청이 블로킹된다(P3-4 관행; 큰 저장소에서 요청 timeout 위험). RUNNING 중간 상태는 run 목록으로 관측 가능 — MVP 볼륨 기준 수용, 근거 생기면 후속 결정.
7. **테스트 22건 vs 과제 추정 ~16-20 (W-9):** 초과분은 ReevaluationError→502 매핑 테스트 + contract-shape pin — 문서화된 매핑 전부에 테스트가 존재한다 — 과소가 아닌 매핑 completeness. 건수(~16-20)는 과제의 추정치이며, 초과 근거는 W-9에 기록됨.
8. **main.py alias 편차 (W-3):** task 열거의 문자 그대로 `settings`가 아닌 `settings_routes` — shadowing이 강제하며 대안(create_app 파라미터 rename)은 무관 변경으로 거부. objection 시 조정 가능.

## Remaining work

- **P7-4+ (frontend):** decision/reevaluation/settings 클라이언트 이식 + 화면(Decision History :185 / Settings :186 / 재평가 트리거 UI + "분석 진행 상태" :191 / "최종 분류 변경" :194) — contract 전문은 위 docstring 절과 각 라우터 모듈 docstring에 고정됨. 완료 조건 "사용자가 최종 분류를 변경 가능"(:200)의 UI 경로.
- **Standalone recommendation 생성 엔드포인트:** 범위 밖 — 트리거 합성으로 충분(R-S4.7); 필요 시 wave 결정.
- **페이지네이션:** MVP 범위 밖 — decision history 무제한 반환(볼륨 작음; 근거 없는 인프라 금지 AGENTS).
- **QA 게이트:** Coordinator 판단(Phase 7 wave 관행).
- git commit/push는 하지 않았다 — task에 미할당(Coordinator 수행 범위; AGENTS git rules).