# Phase 7-1: API analysis 읽기 도메인 (runs/facts/repository detail) — Implementer Report

- Task ID: task_1e076e99798b
- Dispatch ID: ctx_78a0825e26ca
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Coordinator ruling R-A1~R-A5 그대로 Dashboard-first 읽기 표면을 구현했다. `backend/app/api/routes/analysis.py` 신규 + `main.py` registration 1줄(기존 라우터 3종 뒤)로 엔드포인트 4종을 제공하고 — `GET /repositories/{repository_id}`(P1 `RepositoryOut` shape 재사용, `local_path` 제외 §7.2), `GET /repositories/{repository_id}/analysis-runs`(repository 스코프, `(started_at, id)` 내림차순, 페이지네이션 없음, 빈 목록 `{"items": [], "count": 0}`), `GET /analysis-runs/{run_id}`(전 필드 + `repository_id` 화면 조인용), `GET /analysis-runs/{run_id}/facts`(`(category, fact_key)` 오름차순, `value_json` 서버측 파싱, availability passthrough) — unknown/malformed id는 전부 opaque fixed message 404(evidence.py 패턴 문자 그대로; malformed == unknown), 손상 `value_json`은 500 + opaque 메시지 + 값 내용 미포함 로그다. 응답 스키마는 기존 schemas 위치 관행(`app/api/schemas/`) 미러로 `analysis.py` 신규(`AnalysisRunOut` 상세/목록 공용, `RunFactOut`, 목록 wrapper는 `{"items", "count"}` shape 미러). 라우터 모듈 상단에 P7-4 frontend 이식 대상 contract 전문을 한국어 본문 + 영문 식별자로 고정했다(R-A4 — 본문은 아래 "Contract docstring" 절). 신규 테스트 20건(과제 7영역 전부 커버) 포함 전체 pytest **693 passed + 4 skipped**(기준선 673+4 + 신규 20만 증가), 명령 계약 4종 전부 exit 0. frontend 무접촉(git status 확인 — 76/76 불변 전제). 기존 라우터 3종/도메인 모델/마이그레이션/P5-P6 services 무수정.

### 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices, objection 시 조정 가능)

| 결정 | 선택 | 근거 |
|---|---|---|
| **W-1 `_repository_to_out` 중복** | no-contact repositories 라우터의 private 매핑을 **수정본으로 복제**(import 아님) | P4-3 결정 6 선례("no-contact 모듈의 private helper는 import 대신 중복 — P3-4 결정 7 계보"). repositories 라우터는 이 task의 no-contact 경로이므로 private symbol import는 선례에 반한다. drift 위험은 key-set pin 테스트(`test_contract_key_sets_pinned` — 16필드 집합 + `local_path` 부재)로 차단 |
| **W-2 `_parse_uuid` 중복** | evidence_service의 4줄 private helper 동일 선례로 복제 | W-1과 같은 근거(P4-3 결정 6). opaque passthrough(malformed == unknown → 404) 동작은 evidence.py:119-133 패턴 문자 그대로 |
| **W-3 `AnalysisRunOut` id 타이핑** | `id`/`repository_id`는 **opaque `str`**(P1 `UUID` 타이핑 아님), 라우트에서 `str(row.id)` 변환 | P4-3 `EvidenceOut` 관행(7.5 결정 4 — id는 server-issued opaque, 클라이언트가 forge/supply 불가). 분석 인접 엔드포인트는 evidence 라우터가 closest precedent. wire form은 동일(uuid-form string) — 차이는 내부 타이핑뿐 |
| **W-4 Literal mirror 4종** | `RunStatusLiteral`(RUN_STATUSES — CANCELLED 제외), `FactCategoryLiteral`(FACT_CATEGORIES), `FactAvailabilityLiteral`(FACT_AVAILABILITY), `FactSourceTypeLiteral`(FACT_SOURCE_TYPES)을 schemas 모듈에 두고 drift-pin 테스트 | `EvidenceOut`의 Literal mirror 관행(test-pinned against drift). DB schema는 generous 유지(no CHECK — app-layer constants 결정), API 계약만 vocabulary 고정 |
| **W-5 404/500 메시지 어휘** | `_MSG_REPOSITORY_NOT_FOUND = "repository not found"`(신규 — "analysis run not found"/"evidence not found" 스타일 미러), `_MSG_RUN_NOT_FOUND = "analysis run not found"`(evidence.py:84 문자 그대로), `_MSG_FACT_VALUE_UNPARSEABLE = "fact value could not be parsed"`(신규 500 메시지 — opaque, 값 내용 미포함) | fixed plain message 관행(P1 — code vocabulary는 고정된 곳에만 존재, 발명 금지). 존재 노출 금지(opaque) |
| **W-6 손상 fact 로그 규율** | `logger.error`는 run_id/category/fact_key(식별자)만 — 값 내용 미포함·미echo; `from exc` 체인은 안전(`str(JSONDecodeError)`는 document 미포함) | P6-4 R-S5 로그 규율 미러(id/category/reason만), AGENTS.md safety. 손상 데이터는 UI에 새지 않게(ruling R-A2.4) |
| **W-7 main.py diff 형태** | 기존 import 줄 확장(`from app.api.routes import analysis, evidence, health, repositories`) + registration 1줄(evidence 뒤) | task의 "registration 1줄" 충족; import는 ruff isort merge 관행상 기존 줄 확장이 최소 형태(별도 줄은 I001) |
| **W-8 run 목록 정렬 구현** | `(started_at, id)` **모두 DESC**(tie는 id DESC) — 테스트는 explicit started_at tie + id로 양 키 pin | ruling R-A2.2 + P6-3 `get_current_decision` 역순 결정성 선례 |
| **W-9 손상 value는 목록 전체 500** | 개별 행 손상 시 그 run의 facts 목록 전체가 500 | ruling R-A2.4 문자대로(spec 동작). analyzer는 항상 유효 JSON 기록(`upsert_fact` json.dumps)이라 edge case — 한계로 기록 |
| **W-10 테스트 seed 방식** | run/fact 직접 모델 생성(P4-1/P6-5 ordering-test 패턴 — explicit id/started_at 결정론) | 손상 값 케이스는 `upsert_fact` 우회가 필요하므로 직접 생성이 일관됨 |

## Files

- `backend/app/api/routes/analysis.py`: **신규** — 라우터 4엔드포인트(ruling R-A1/R-A2), contract-pinned docstring(한국어 본문 + 영문 식별자, R-A4), `_parse_uuid`/`_get_repository`/`_get_run`/`_repository_to_out`/`_run_to_out`/`_fact_to_out` private helper, fixed message 상수 3종, `SessionDep` alias 관행. 라우터 prefix 없음, tags=["analysis"].
- `backend/app/api/schemas/analysis.py`: **신규** — `AnalysisRunOut`(11필드, 상세/목록 공용 — R-A3 MVP 단순화), `RunFactOut`(6필드 — category/fact_key/value/availability/source_type/collected_at), `AnalysisRunListResponse`/`RunFactListResponse`(`{"items", "count"}` envelope 미러), Literal mirror 4종 + 직렬화 결정 문서화.
- `backend/app/main.py`: **수정(2줄)** — import 줄에 `analysis` 추가 + `app.include_router(analysis.router)` 1줄(기존 3종 뒤, W-7).
- `backend/tests/test_analysis_api.py`: **신규** — 테스트 20건(과제 7영역 + drift pin, Verification 참조).
- `.orca/state/reports/task_1e076e99798b-implementer.md`: 본 보고서.
- **무변경(읽기 전용 확인):** `app/api/routes/{health,repositories,evidence}.py`, `app/domain/**`, `backend/alembic/**`, `app/application/services/**`(P3~P6 전체), `frontend/**`, 설계 문서, `pyproject.toml` — git status/diff 대조.

## Verification

모든 명령 cwd `backend/`, 인터프리터 `.venv/Scripts/python.exe`(Python 3.13.5 — PATH의 기본 `python`은 3.11이라 프로젝트 venv 사용; venv는 `pip install -e ".[dev]"`로 editable 확인). 명령 계약 #1–4 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 사전 확인 (변경 전) | PASS | `pytest` = **673 passed, 4 skipped** — 스펙 기준선과 정확히 일치 |
| #1 `pip install -e ".[dev]"` | PASS | exit 0 (`pip show repolens-backend` = 0.1.0) |
| #2 `ruff check .` | PASS | "All checks passed!" exit 0 — 저장소 전체 |
| #3 `ruff format --check .` | PASS | 신규 3파일을 `ruff format` 후 "126 files already formatted" exit 0 |
| #4 `pytest` (최종) | PASS | **693 passed, 4 skipped** = 기준선 673+4 + 신규 20만 증가 (warning은 P0-6/§7.2 기록 StarletteDeprecationWarning — 무관) |
| 신규 파일 단위 pytest | PASS | `tests/test_analysis_api.py` = 20 passed (format 전후 2회) |
| frontend 무접촉 | PASS | `git status --short frontend/` 출력 없음 — frontend 테스트 미실행(무접촉, 커맨드 계약은 backend 한정; 76/76 불변 전제) |
| git status 소유 범위 | PASS | 내 변경분만: `M backend/app/main.py`(2줄), `?? backend/app/api/routes/analysis.py`, `?? backend/app/api/schemas/analysis.py`, `?? backend/tests/test_analysis_api.py` + 본 보고서. (세션 시작 스냅샷의 `.orca/state/STATE.md` 변경분은 내 작업 무관 — 현재 트리에서 clean, Coordinator 소관) |
| 외부 문자 오염 스캔 | PASS | 신규 3파일 non-ASCII = Hangul(한국어 본문) + EM DASH + SECTION SIGN + MIDDLE DOT뿐; 테스트의 `↔`는 기존 관행(`domain/evaluation/profile.py:30`, `domain/evidence/models.py:24` 동일 문자). 초기 작성 시 유입된 중국문자 1자는 커밋 전 스캔으로 발견·수정함(한자 미포함 확인) |
| availability 규율 (ABSENT/UNKNOWN 부정 사실화 금지) | PASS | `test_list_run_facts_availability_passthrough` — ABSENT value=0 verbatim, UNKNOWN value=None verbatim, NOT_APPLICABLE value=False verbatim (변형/부정 사실화 없음) |
| opaque 404 (존재 노출 금지) | PASS | repository/run/facts 전 경로 unknown·malformed id가 동일 fixed message 404(메시지 상수 import로 문자 그대로 대조) — 422 아님 |
| 손상 value 500 + 미노출 | PASS | `test_list_run_facts_corrupted_value_returns_500_opaque` — invalid JSON 직접 삽입 → 500 `{"detail": "fact value could not be parsed"}`, 마커 문자열 응답 text 부재 |
| 시크릿/저장소 코드 실행 없음 | PASS | 이 wave의 코드는 로컬 DB 읽기만 — git/subprocess/네트워크/GitHub 호출 경로 없음, `shell=True` 없음. 테스트는 tmp_path SQLite + 합성 settings(실 .env 토큰 차단) |

### 신규 테스트 20건 목록 (과제 7영역 매핑)

- **영역 1 (repository detail):** `test_get_repository_detail_reuses_p1_shape`(200 = P1 shape, local_path 미노출) / `test_get_repository_unknown_id_returns_404` / `test_get_repository_malformed_id_returns_404`(동일 opaque 메시지)
- **영역 2 (run 목록):** `test_list_analysis_runs_scoped_and_ordered_desc`(repository 스코프 + `(started_at, id)` DESC — explicit tie pin, 다른 repository run 미포함) / `test_list_analysis_runs_empty_shape` / `test_list_analysis_runs_unknown_repository_returns_404` / `test_list_analysis_runs_malformed_repository_returns_404`
- **영역 3 (run 상세):** `test_get_analysis_run_full_fields`(전 11필드 + repository_id) / `test_get_analysis_run_nullable_fields_flow_as_null` / `test_get_analysis_run_unknown_id_returns_404` / `test_get_analysis_run_malformed_id_returns_404`
- **영역 4 (facts):** `test_list_run_facts_ordering_and_value_parsing`(`(category, fact_key)` ASC + dict/list/scalar/string 파싱 + source_type 포함) / `test_list_run_facts_availability_passthrough` / `test_list_run_facts_empty_shape` / `test_list_run_facts_unknown_run_returns_404` / `test_list_run_facts_malformed_run_returns_404`
- **영역 5 (손상 value):** `test_list_run_facts_corrupted_value_returns_500_opaque`
- **영역 6 (run↔repository 일관성):** `test_run_detail_repository_id_consistent_with_scoped_list`
- **영역 7 (contract shape 회귀) + drift pin:** `test_contract_key_sets_pinned`(4개 응답 key 집합 고정 — P7-4 이식 대비) / `test_schema_literals_mirror_domain_constants`(Literal 4종 ↔ domain constants)

## Contract docstring (P7-4 이관 대상 전문 — `backend/app/api/routes/analysis.py` 모듈 docstring의 wire contract 블록)

```text
GET /repositories/{repository_id}
200 -> RepositoryOut (P1 shape 그대로 재사용 — local_path 제외, §7.2)
오류: unknown 또는 malformed repository_id -> 404
  {"detail": "repository not found"}
  (opaque — 존재 노출 금지; malformed == unknown, P4-3 decision 1 패턴)

GET /repositories/{repository_id}/analysis-runs
200 -> {"items": [AnalysisRunOut], "count": <int>}
AnalysisRunOut: id(string/uuid, opaque), repository_id(string/uuid, opaque),
  status("PENDING"|"RUNNING"|"SUCCEEDED"|"PARTIALLY_SUCCEEDED"|"FAILED"),
  commit_sha(string|null), analyzer_version(string),
  prompt_version(string|null), evaluation_schema_version(string),
  model_identifier(string|null), started_at(string ISO8601),
  completed_at(string ISO8601|null), error_summary(string|null)
- 정렬: (started_at, id) 내림차순 — 최신 먼저 (UI 관행; P6-3
  get_current_decision 역순 결정성 선례). tie는 id 내림차순.
- 페이지네이션 없음 (MVP — 재평가 트리거는 사용자 액션이라 run 볼륨이
  작다; 근거 없는 인프라 금지, AGENTS).
- repository 스코프: 다른 repository의 run은 섞이지 않는다.
- 빈 목록: {"items": [], "count": 0} (repositories 목록 shape 미러).
- unknown 또는 malformed repository_id -> 404 (위와 동일한 opaque message).

GET /analysis-runs/{run_id}
200 -> AnalysisRunOut (전 필드 — repository_id 포함, 화면 조인용)
오류: unknown 또는 malformed run_id -> 404
  {"detail": "analysis run not found"}
  (opaque passthrough — evidence.py 패턴 문자 그대로; malformed == unknown)

GET /analysis-runs/{run_id}/facts
200 -> {"items": [RunFactOut], "count": <int>}
RunFactOut: category(string — 9개 fact category 중 하나), fact_key(string),
  value(파싱된 JSON — 서버측 value_json 파싱; dict/list/scalar),
  availability("PRESENT"|"ABSENT"|"UNKNOWN"|"NOT_APPLICABLE"),
  source_type("FILE"|"MANIFEST"|"GIT_HISTORY"|"STATIC_ANALYSIS"),
  collected_at(string ISO8601)
- 정렬: (category, fact_key) 오름차순 — 결정론적 그룹핑.
- value_json 손상 -> 500 {"detail": "fact value could not be parsed"}
  (opaque — 손상 데이터를 UI에 새지 않게; logger.error는 값 내용 미포함).
- availability 규율 passthrough: ABSENT/UNKNOWN 값은 절대 파싱·변형·
  부정 사실화 금지 (§7.4 decision 3).
- unknown 또는 malformed run_id -> 404 (GET /analysis-runs/{run_id}와 동일).
```

P7-4 frontend 클라이언트 참고: 인증 없음(MVP local-first — R-A5), 에러는 FastAPI 표준 `{"detail": <string>}`(repositories 라우터의 code/message dict와 다름 — 404/500은 fixed plain string), 목록 envelope는 `{"items", "count"}`.

## Acceptance criteria

- [x] 라우터 4종 (R-A1/R-A2) — `routes/analysis.py` + registration 1줄; 엔드포인트/경로/정렬/스코프 전부 ruling대로 (테스트 20건으로 증명)
- [x] opaque 404 (존재 노출 금지) — unknown·malformed 동일 fixed message, 전 경로 (evidence.py 패턴 문자 그대로)
- [x] contract-pinned docstring (R-A4) — 라우터 모듈 상단, 한국어 본문 + 영문 식별자; 보고서에도 전문 수록 (위)
- [x] availability passthrough (§7.4 결정 3) — ABSENT/UNKNOWN/NOT_APPLICABLE verbatim (테스트로 증명)
- [x] 테스트 7종 (과제 7영역) — 20개 테스트 함수로 전 영역 커버 (위 목록 매핑)
- [x] 커맨드 계약 exit 0 — pip install / ruff check / ruff format --check / pytest 전부 PASS; 최종 **693 passed + 4 skipped** (기준선 673+4 + 신규만 증가)
- [x] frontend 무접촉 (76/76 불변) — git status frontend/ 비어 있음
- [x] 금지 사항 — 기존 라우터 3종/도메인/마이그레이션/P5-P6 services 무수정, 시크릿 로깅 없음, 저장소 코드 실행 없음, shell=True 없음, GitHub 쓰기 없음

## Risks and limitations

1. **`_repository_to_out` 복제 drift (W-1):** P1 계약이 변하면 복제본이 drift될 수 있음 — key-set pin 테스트(`test_contract_key_sets_pinned`)가 16필드 집합을 고정해 drift를 테스트 실패로 드러냄. 선례(P4-3 결정 6)로는 중복이 올바른 선택이나, import 방식이 원하면 Coordinator 재지시 가능.
2. **손상 value_json은 목록 전체 500 (W-9):** ruling R-A2.4 문자대로 개별 행 손상이 그 run의 전체 facts 응답을 막는다. analyzer는 항상 유효 JSON을 기록(`upsert_fact` = `json.dumps`)하므로 실발생 확률은 매우 낮으나(발생 시에도 값 내용은 미노출), "한 행이 전체를 막는다"는 한계는 기록한다. 부분 성공(손상 행만 skip)은 계약 밖 동작이라 발명하지 않음.
3. **`GET /repositories/sync` 코너 케이스:** POST 전용 경로가 GET으로 도달하면 기존에는 405(partial match)였으나, 신규 `GET /repositories/{repository_id}`가 path match가 되어 이제 404 opaque("sync"는 uuid 아님)로 나간다. 기존 테스트/소비자 없음(테스트는 POST만 사용), 두 응답 모두 오류 — 기록만 한다.
4. **Literal mirror의 DB 무제약 공존 (W-4):** domain constants 외 값이 DB에 직접 삽입되면(도구/수동) 해당 응답이 500(pydantic validation)이 된다. generous schema 결정(no CHECK)과 API 계약 고정의 짝_behavior — app-layer validator(`create_analysis_run`/`upsert_fact`)가 정상 경로를 지킨다.
5. **페이지네이션 없음 (ruling R-A2.2):** run/fact 볼륨이 큰 저장소에서는 응답이 커진다 — MVP 근거(재평가 트리거는 사용자 액션)로 수용; 근거가 생기면 후속 wave에서 추가(근거 없는 인프라 금지 AGENTS).
6. **실데이터 미검증:** 이 wave는 합성 seed(row 직접 삽입)로만 검증 — 실제 analysis 실행이 생성한 run/facts에 대한 E2E는 Phase 7 프론트엔드 연결(P7-4~) 또는 QA 게이트에서 실제 데이터로 확인 가능(owner-pending 실계정 항목과 별개 — 로컬 DB만 사용).

## Remaining work

- **P7-2/P7-3 (후속 wave):** evaluation/recommendation/spec/decision 엔드포인트, 재평가 트리거, settings — 이 task 범위 밖(명시적).
- **P7-4~ (frontend):** 이 contract의 클라이언트 이식 + Dashboard/Repository Detail/Explorer 화면 — contract 전문은 위 docstring 절과 `routes/analysis.py` 모듈 docstring에 고정됨.
- **QA 게이트:** Coordinator 판단 (Phase 7 wave 관행).
- git commit/push는 하지 않았다 (Coordinator 수행 범위 — AGENTS git rules).