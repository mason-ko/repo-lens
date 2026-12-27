# Phase 8-4 오케스트레이션 + 영속화 - Relation 조립 (작업 6) - Implementer Report

- Task ID: task_a51943666731
- Dispatch ID: ctx_da4c3455fdd6
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

P8-4로 `comparison_orchestration.py`(진입점 `compare_repositories`)와 `comparison_persistence.py`(`save_comparison_results` / `list_comparison_relations` / `ComparisonConflictError`)를 신규 추가했다. P8-2의 `compare_runs`와 P8-3의 `execute_purpose_comparison` / `purpose_grounding` / `is_deferred_judgement` / `PURPOSE_RELATION_TYPE` / skip 코드 내보내기를 소비하고, llm_client는 파라미터 주입, 세션 수명주기는 호출자 소유로 처리했다. settings는 도입하지 않았다(입증된 필요 없음). 신규 테스트 35개(orchestration 24 + persistence 11)를 추가해 전체 스위트가 842+35=877 passed + 4 skipped로 정확히 일치한다. backend 4커맨드 계약 중 3개는 exit 0으로 실행·관찰했고, `pip install -e ".[dev]"`는 의존성 변경 0(pyproject.toml 무수정)이라 선례대로 skip했다. commit/push는 수행하지 않았다(Coordinator 영역).

## Files

- `backend/app/application/services/comparison_orchestration.py` (신규, 618줄): 진입점 `compare_repositories(session, repository_a_id, repository_b_id, llm_client) -> ComparisonOutcome`. 13단계 흐름: 가드/정규화 -> 사전 검사 -> facts/evidence 로드(+전체 형태 검증) -> 결정론적 차원 -> purpose 사전 조건 -> semantic 실행(주입된 client) -> deferred 감지 -> POSSIBLE_DUPLICATE 파생 -> 단일 커밋 영속화.
- `backend/app/application/services/comparison_persistence.py` (신규, 246줄): `save_comparison_results`(배치 단일 커밋 + triple 사전 검사 + IntegrityError 백스톱 + 방어 가드), `list_comparison_relations`(pair 스코프, 순서 무관), `ComparisonConflictError`(409 grade).
- `backend/tests/test_comparison_orchestration.py` (신규, 1167줄, 테스트 24개): R-84.7 매트릭스 전문.
- `backend/tests/test_comparison_persistence.py` (신규, 402줄, 테스트 11개): 실 DB 왕복(tmp_path sqlite + FK pragma + session_factory 픽스처 미러).

무접촉 경로 확인: frontend/domain/api/docs/migration 변경 0. 도메인 파일은 읽기 전용으로만 사용했다.

## 설계 결정 (오너 검토 등급 항목)

### 1. Run 해석 (Coordinator ruling 구현)

저장소별 최근 terminal non-FAILED run: `{SUCCEEDED, PARTIALLY_SUCCEEDED}` 집합 내 `(started_at, id)` DESC (P7-1 convention). 한쪽 저장소에 run이 없으면 facts/evidence가 없어 모든 차원이 정직하게 skip된다(임의 special-case 없이 기존 정책의 skip 코드가 자연히 생성됨: 한쪽 부재 -> `no_usable_signals`/`no_present_facts` + purpose `no_citable_evidence`). 저장소 부재 -> `AnalysisRepositoryNotFoundError` 재사용(단일 소스, P7-2 W-1 선례), 고정 메시지 "repository not found". 가드: self-pair -> ValueError(저장소 id 인용), 동일 run -> ValueError(rule-2 메시지 인용, 방어적 - FK가 서로 다른 저장소 행으로는 도달 불가하며 monkeypatch seam으로 pin).

### 2. 원자성 (ruling)

모든 계산은 메모리에서 최종 단일 커밋(`save_comparison_results` 내부)까지 수행된다. 모든 실패 - `ComparisonSemanticError`(체이닝된 `__cause__` 보존), unwrapped ValueError, IntegrityError(래핑) - 의 결과는 zero rows + 전파다. 실패 후 세션은 사용 가능하다(부분 쓰기 없음, R-S4.6 rollback+re-raise 선례). skip은 error가 아니다: skip은 행을 만들지 않지만 커밋된 행은 유지된다(테스트 pin: 2 rows + 1 skip 동반 커밋).

### 3. POSSIBLE_DUPLICATE 파생 규칙 (제안 - 오너 검토 등급)

발화 조건(모두 충족 시):

1. purpose 행 존재(skip/deferred 아님 - grounding 부재 또는 deferred 판정 시 파생 없음, 조건 ii)
2. purpose score >= 70 (`_DUPLICATE_MIN_PURPOSE_SCORE`)
3. TECH_STACK `dependencies` 서브시그널의 shared_members 비어 있지 않음(공유 정규화 의존성 패키지 >= 1개, 조건 iii의 deterministic corroborator)

never-fire pin: 언어/프레임워크 동일성만으로는 절대 파생하지 않는다 - FR-08 :147 verbatim 금지 조항("단순히 같은 언어 또는 프레임워크를 쓴다는 이유로 중복이라고 판단하지 않기")의 테스트 pin. 언어 완전 일치(TECH 100)여도 purpose grounding 없으면 파생 없음.

- score = purpose passthrough(발명 없음, 조건 iv).
- evidence_ids = sorted union(purpose 인용, TECH_STACK 인용) - FR-08 per-claim grounding(조건 iii).
- explanation = ASCII 템플릿 + 데이터 토큰(score, threshold, 공유 패키지 수, 금지 조항 문구).
- sub_signals = () (저장 안 됨 - P8-1의 8필드 record에 컬럼 없음).
- 미발화는 skip이 아니다(조용한 부재).

상수 표:

| 상수 | 값 | 근거 |
|---|---|---|
| `_DUPLICATE_MIN_PURPOSE_SCORE` | 70 | 제안값(오너 검토 등급). purpose 70+ = "강한 목적 중복" 구간; 의존성 corroborator와 결합 시 오탐 보존. 단일 상수라 조정 용이 |
| `_DEPENDENCIES_SUB_SIGNAL` | "dependencies" | P8-2 TECH_STACK 차원의 서브시그널 이름(어휘 단일 소스) |
| `_COMPARABLE_RUN_STATUSES` | {SUCCEEDED, PARTIALLY_SUCCEEDED} | Coordinator ruling |
| `_TECH_STACK_RELATION_TYPE` | "TECH_STACK_SIMILARITY" | `validate_relation_type` 경유 |
| `_POSSIBLE_DUPLICATE_RELATION_TYPE` | "POSSIBLE_DUPLICATE" | `validate_relation_type` 경유 |

threshold 70 선정 이유: 스펙 후보 중 "purpose >= N + 공유 의존성 결합"(후보 2)을 채택. 후보 1(purpose >= N 단독)은 의존성 corroborator 없이 오탐 위험이 크고, FR-08의 언어-only 금지 정신(결정론적 사실으로 뒷받침되지 않는 중복 주장 금지)에 후보 2가 더 부합한다. 공유 의존성은 파생에 사용 가능한 가장 강한 결정론적 corroborator다(새 fact 도입 없이).

### 4. 가드 + 오류 체계 (P8-5 매핑 제안 포함)

| 상황 | 오류 | 인용 내용 | P8-5 HTTP 제안 |
|---|---|---|---|
| 저장소 부재 | `AnalysisRepositoryNotFoundError`(기존 클래스 재사용) | 고정 "repository not found"(콘텐츠 없음) | 404 |
| self-pair | `ValueError` | 저장소 id | 400/422 |
| 동일 run(방어) | `ValueError` | run id(rule-2 메시지) | 400/422 |
| 기존 pair 관계 존재 | `ComparisonConflictError`(신규 - worker 명명, ReevaluationError grade 미러) | run id 쌍 + 기존 type 목록 + "silent overwrite is forbidden" | 409 |
| 전체 형태 검증 불일치 | unwrapped `ValueError` | run/repo id 인용 | 400/422 |
| LLM/파싱/검증 실패 | `ComparisonSemanticError`(P8-3, `__cause__` 체이닝) | P8-3 메시지 | 502(reevaluation trigger 선례) |
| 저장소 계층 방어 가드 | `ValueError` | 상세 메시지 | (정규 오케스트레이션 경로에서 도달 불가) |
| IntegrityError 백스톱 | `ComparisonConflictError`(래핑, 체이닝) | 위반 개요 + 금지 문구 | 409 |

방어 가드(R-S2.2/R-S2.3 미러): 미지 relation type / 빈 explanation / 빈 evidence_ids -> 커밋 전 ValueError fast-fail.

### 5. Pair 정규화 (ruling 1)

canonical = UUID 문자열 순서(`str(a) <= str(b)`) -> source/target 저장 키. 설명문의 "run A"/"run B" 토큰은 호출 측 순서를 기술하는 별개 어휘다(의도적 구분, 모듈 docstring에 기록). 역순 pair 직접 저장 제한은 persistence 테스트로 pin: 정규화는 오케스트레이션 계층의 책임이며 P8-1 record(same-order UNIQUE 제한)는 그대로 유효하다.

### 6. 사전 검사 3층 (ruling 2 + R-84.3 순서 긴장 조정)

1. 오케스트레이션 초기 pair 수준 검사: 계산 전이므로 type을 알 수 없어 pair 단위(임의 type 존재 -> conflict). LLM 비용 전에 실패하고, "동일 run 재비교 -> conflict"를 무조건 적용한다(ruling 2가 triple 면서를 요구하나, 초기 시점에는 triple이 불가능하므로 pair가 superset 역할을 한다).
2. 저장소 계층 triple 사전 검사(`(source, target, type)`): ruling 2 verbatim("persistence layer pre-checks before commit"), `save_comparison_results` 직접 호출자 보호.
3. IntegrityError 백스톱: narrow catch + rollback + `ComparisonConflictError` 래핑 체이닝(P7-3 W-4 / R-S2 선례). race와 same-order UNIQUE를 커버.

저장소 수준 dedup은 강제하지 않는다(ruling 3 - 관찰 전용).

### 7. 전체 형태 검증 범위 (DATA_MODEL :85)

결정: 로드된 모든 evidence에 대해 `evidence.repository_id`가 해당 측 저장소와 일치해야 한다(run 행이 authoritative). facts는 저장소 id 컬럼이 없어 검증 대상 아님. 불일치 -> unwrapped ValueError(run/repo id 인용): 데이터 일관성 이상은 정직 skip이 아니라 표면 실패다(모순 데이터 != negative fact; P8-3 context 결정 10 선례). 오너 검토 등급.

### 8. 세션 수명주기 + 로깅 규율

호출자가 세션을 소유한다. comparison은 `save_comparison_results` 내부의 단일 배치 커밋 외에는 어떤 커밋도 수행하지 않으며, zero-row 결과는 DB를 전혀 건드리지 않는다(모듈 docstring에 커밋 경계 기록). 로깅: `logger.info`에 run id + rows/skip 수 + skip reason 코드만; CONTENT_LEAK_MARKER 테스트가 저장소 콘텐츠(description/observation)가 로그에 도달하지 않음을 증명하고, 저장소 전체 이름도 부재를 확인한다. 시크릿 로깅 0.

## P8-5 Handoff

- HTTP 매핑 제안: 위 4번 표 참조(404 = `AnalysisRepositoryNotFoundError`, 409 = `ComparisonConflictError`, 422/400 = 가드 ValueError, 502 = `ComparisonSemanticError`/LLM gate - reevaluation 라우트 선례 미러).
- 반환 구조: `ComparisonOutcome`(frozen dataclass, slots) - `rows: list[RepositoryRelation]`(커밋된 행) + `skips: list[ComparisonSkip]`(relation_type + reason 코드). 라우트는 기존 response schema 패턴으로 직렬화하고, skips는 정보성 페이로드로 노출할지 결정하면 된다.
- 목록 헬퍼 시그니처: `list_comparison_relations(session, run_id_a: UUID, run_id_b: UUID) -> list[RepositoryRelation]` - pair 스코프, 호출 방향 무관, `(created_at, id)` 오름차순 결정론적 순서.
- 진입점 시그니처 pin 테스트 존재: `compare_repositories(session, repository_a_id, repository_b_id, llm_client)` 파라미터 순서.
- 오너 검토 필요 항목 요약: (a) run 선택 규칙(최근 terminal non-FAILED), (b) 원자성 ruling(단일 커밋, zero-row 실패), (c) 파생 threshold 70 + 규칙(purpose >= 70 + 공유 의존성), (d) 전체 형태 검증 범위(evidence.repository_id 대측 저장소).

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 pytest(변경 전) | PASS | 842 passed, 4 skipped - 스펙 기준선과 정확히 일치 |
| `pip install -e ".[dev]"` | SKIP(선례) | pyproject.toml 무수정 - 의존성 변경 0(`git status`로 확인) |
| `ruff check .` | PASS | "All checks passed!" exit 0 |
| `ruff format --check .` | PASS | "155 files already formatted" exit 0 |
| `pytest`(전체) | PASS | 877 passed, 4 skipped, 1경고 - 경고는 fastapi/starlette의 httpx deprecation(서드파티, TestClient import에서 발생; 신규 파일 무관) |
| 신규 테스트 collect/run | PASS | orchestration 24 + persistence 11 = 35; 842+35=877 정확 일치 |
| ASCII 바이트 스캔(4개 신규 파일) | PASS | non-ASCII 바이트 0 (코드 파일 순수 ASCII) |
| 오염 스캔 | PASS | 아래 오염 스캔 섹션: 0 hits + chr() 양성 대조군 확인 |
| 온디스크 검증 | PASS | grep 마커: `def compare_repositories`(1), `class ComparisonConflictError`(1), `def list_comparison_relations`(1), 테스트 함수 수(22+8), 줄 수(618/246/1167/402) |
| Git 경계성 | PASS | `git status`: 신규 untracked 4파일만; 기타 경로 변경 0; commit/push 미수행 |
| 안전 규칙 | PASS | 저장소 콘텐츠 실행 0, shell=True 0, GitHub write 0, 시크릿 로깅 0, 실 DB 미접근(테스트는 tmp_path sqlite만) |

## Acceptance criteria

- [x] R-84.1 신규 2 모듈 + 2 테스트 파일; backend 한정; 무접촉 경로 유지; 기준선 정확 일치; P8-2/P8-3 내보내기 소비; llm_client 주입; 세션 파라미터(호출자 소유); settings 미도입 - Files/Verification 참조
- [x] R-84.2 진입점 시그니처; 반환 rows+skips( worker 결정: `ComparisonOutcome`); run 해석 ruling; 단일 소스 오류 클래스; 가드 인용; 정규화; 전체 형태 검증 기록 - 설계 결정 1/4/5/7
- [x] R-84.3 흐름 순서(가드 -> 사전 검사 -> 로드 -> 결정론적 -> purpose 사전 조건 -> semantic -> deferred -> 파생 -> 영속화); 원자성 단일 커밋; skip != error; 행 매핑 P8-3 handoff verbatim(score->similarity_score, explanation->explanation, evidence_ids->evidence_ids_json 정렬 list(str), created_at=utc_now_naive, sub_signals=()) - 설계 결정 2/3, 테스트 pin
- [x] R-84.4 파생: 언어-only never-fire pin; purpose grounding 필요; evidence 비어 있지 않음; score passthrough; threshold+규칙 제안과 근거/상수 표 기록 - 설계 결정 3
- [x] R-84.5 사전 검사 3층; run id 인용 conflict 오류; IntegrityError 백스톱; 저장소 dedup 미강제(ruling 3) - 설계 결정 6
- [x] R-84.6 저장 헬퍼(배치 단일 커밋) + pair 스코프 목록 헬퍼; 픽스처 미러; 실 DB 왕 + evidence_ids_json 왕복 pin - Files, 테스트 8필드 매핑/단일 시계/순서 무관 목록
- [x] R-84.7 테스트 매트릭스 전문(가드+인용, 정규화, run 해석, 차원 조립, skip 조립, 파생 pin, 원자성, 전체 형태 검증, conflict 사전 검사+백스톱; persistence 8필드 왕복+UNIQUE+시계+목록); `MagicMock(spec=OpenAIClient)` 팩토리 패턴; 전체 스위트 877 정확 - 테스트 파일
- [x] R-84.8 4커맨드 exit 0(pip skip 선례); 오염 스캔 0 hits + chr() 양성 대조군; PYTHONIOENCODING=utf-8 - Verification/오염 스캔 섹션
- [x] R-84.9 이 보고서에 P8-5 handoff(HTTP 매핑 제안, 반환 구조, 목록 헬퍼 시그니처) + 오너 검토 등급 항목 기록 - P8-5 Handoff 섹션

## Risks and limitations

- `sub_signals` 미저장: `RepositoryRelation`은 8필드이며 서브시그널 컬럼이 없다(P8-1 record 유지). 파생 판정에 사용된 공유 의존성 근거는 explanation 텍스트 토큰으로만 남는다.
- prompt_version 공백 상속: P8-3이 행에 프롬프트 버전을 기록하지 않으므로 P8-4도 그렇다(재현성 추적 공백은 상위 계층 과제).
- 역순 pair UNIQUE 제한: same-order UNIQUE만 강제된다. 정규화된 sanctioned 경로에서는 발현되지 않으나, `save_comparison_results` 직접 호출자가 역순으로 저장하면 divergent pair가 생성될 수 있다(테스트로 제한 pin).
- 파생 threshold 70은 제안값이다(오너 검토 등급). 단일 상수라 조정 비용은 낮다.
- LLM 비결정성: purpose score/explanation이 호출마다 달라질 수 있고, 파생 행이 그 변이를 상속한다.
- 설명문의 "run A"/"run B" 토큰은 호출 측 순서 기준이고 저장 키는 정규화 순서다(별개 어휘 - docstring에 기록).
- SQLAlchemy flush 순서 관찰(신규 발견): unit of work는 bare FK 컬럼만 연결된(relationship() 없음) 매퍼 쌍 사이에 INSERT 순서를 보장하지 않는다. 한 세션에서 repositories+runs를 함께 시드하면 `analysis_runs`가 먼저 flush되어 FK pragma에 걸릴 수 있다. persistence 픽스처는 2단계 커밋으로 회피했고 픽스처 docstring에 기록했다. 향후 테스트 작성자 주의.
- FK 강제는 테스트에서 PRAGMA으로 켠다; 운영 DB의 FK 동작은 드라이버/설정 의존이다(P8-1 기존 기록).
- `ComparisonOutcome.rows`는 커밋 후 live ORM 객체를 담는다(기본 expire_on_commit). 라우트 계층은 detached 상태를 가정하지 말 것.

## Remaining work

- P8-5(후속 작업): HTTP 라우트 매핑(제안 표 참조), rows+skips 응답 스키마, `list_comparison_relations`를 GET 엔드포인트에 배선, 오너 검토 항목 4건(a-d) 확정.

## Worker decision log

| Decision | Rationale |
|---|---|
| 반환 구조 = `ComparisonOutcome` dataclass(rows+skips) | R-84.2가 구조를 worker 결정으로 위임; 두 결과를 한 반환으로 운반 |
| 오류 클래스 명명 = `ComparisonConflictError` | ReevaluationError grade 미러(worker 명명 권한); P8-5 409 매핑 대상 |
| 파생 규칙 = purpose >= 70 + 공유 의존성 | 스펙 후보 2; FR-08 언어-only 금지 + 의존성이 가장 강한 결정론적 corroborator |
| 사전 검사 3층 | R-84.3 순서와 ruling 2 verbatim 간 긴장; 각 층이 상이한 실패 모드 커버(pair 초기/직접 호출자/race) |
| 정규화 = 저장 키만, 설명 토큰은 호출 측 어휘 | 의도적 구분; docstring + 테스트로 기록 |
| 전체 형태 검증 = evidence.repository_id 대측 저장소 | DATA_MODEL :85; run 행 authoritative; 모순 데이터는 skip이 아님 |
| persistence 픽스처 2단계 커밋 | SQLAlchemy flush 순서 관찰(위 Risks 참조) |

## 오염 스캔

- 스캐너: 저장소 외부 스크래치 디렉터리에 둔 6-range python 스캐너, `PYTHONIOENCODING=utf-8`(cp949 크래시 교훈).
- 범위: CJK 한자 U+4E00-U+9FFF, 가나 U+3040-U+30FF, Cyrillic U+0400-U+04FF, ZWSP U+200B, Thai U+0E00-U+0E7F, Latin Extended U+1E00-U+1EFF. Hangul(U+AC00-U+D7AF)은 제외 - 보고서에서 허용.
- 스캔 대상: 신규 코드 파일 4개 + 이 보고서.
- 결과: 0 hits (코드 파일 4개는 바이트 스캔으로 순수 ASCII 확인; 보고서는 Hangul+ASCII만 사용, 한자/가나/Cyrillic/ZWSP/Thai/LatinExt 0).
- 양성 대조군: `chr()`로 구성한 픽스처(U+4E2D / U+30C6 / U+042F / U+200B / U+0E01 / U+1E0D - 리터럴 없이 코드포인트 생성)가 스캐너에 6건 모두 감지됨 -> 스캐너 작동 확인. 픽스처 파일은 확인 후 삭제했다.