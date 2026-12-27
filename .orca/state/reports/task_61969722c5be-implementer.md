# Phase 6-1: Recommendation / UserDecision 도메인 모델 + 마이그레이션 — Implementer Report

- Task ID: task_61969722c5be
- Dispatch ID: ctx_d27e2260249f
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DATA_MODEL.md :104-137의 Recommendation/UserDecision 엔티티를 도메인 모델 + alembic 마이그레이션으로
확정했다(로직 없음 — 스키마와 어휘 상수만). Phase 6 후속 작업(정책·저장·결정 서비스·명세서)의 토대이다.

1. **`app.domain.recommendation` 신규 패키지** — `Recommendation`(9 필드, `recommendations` 테이블) +
   `UserDecision`(6 필드, `user_decisions` 테이블) + 어휘 상수 2종(`RECOMMENDED_CATEGORIES` 6종 —
   DATA_MODEL :118-124 정확한 철자, `RECOMMENDATION_CONFIDENCE_LABELS` HIGH/MEDIUM/LOW — :113) +
   fast-fail validator 2종. Evaluation 모델 관행 미러: bare FK(relationship 없음 — Evidence 관행),
   CHECK 없음(7.4 결정 6 관대 스키마), `utc_now_naive` single clock helper(P3-1 cross-domain import 선례),
   docstring에 DATA_MODEL 행번호 출처 명시.
2. **UNIQUE 0..1 인코딩** — `uq_recommendations_analysis_run_id`(DATA_MODEL :172 AnalysisRun 1---0..1
   Recommendation; facts `uq_repository_facts_run_category_key` 선례 스타일). 중복 insert는 IntegrityError —
   저장 레이어(P6-4)는 선행 조회로 명확한 오류를 던진다(침묵 덮어쓰기 금지).
3. **cascade 없음** — 모든 FK bare(ondelete 미지정): DATA_MODEL :183 과거 이력 무조건 제거 금지.
   `user_decisions`는 append-only(unique 없음 — :137) + 조회 인덱스 `ix_user_decisions_repository_id` 1건.
   `recommendation_id`/`decision_reason` nullable(:131-132).
4. **마이그레이션 `f24cf6cbae63_create_recommendation_tables`** — down_revision `023842aaa24a`(현재 헤드,
   `alembic heads`로 확인). upgrade 순서 recommendations → user_decisions(FK 의존), downgrade 역순
   (child first — analysis_tables 선례 논리 docstring 명시). 컬럼 정의는 모델과 1:1.
5. **env.py 등록** — recommendation 모델 import 추가(알파벳 순 위치) + 등록 목록 주석 갱신.
6. **테스트 8건**(`test_recommendation_models.py`) — spec 목록 1:1. 신규분 포함 전체 스위트
   **601 passed + 4 skipped**(기준선 593+4 유지), ruff check/format 클린, round trip + `alembic check`
   실측 완료(§Verification). frontend 무접촉(76/76 불변). commit/push 없음(체크포인트는 Coordinator).

## Files

신규(owned paths):
- `backend/app/domain/recommendation/__init__.py`: 패키지 export(모델 2 + 상수 2 + validator 2),
  evaluation/evidence/analysis 패키지 관행 미러
- `backend/app/domain/recommendation/models.py`: `Recommendation` + `UserDecision` 모델,
  `RECOMMENDED_CATEGORIES`/`RECOMMENDATION_CONFIDENCE_LABELS` 상수(DATA_MODEL :118-124/:113 출처 주석),
  `validate_recommended_category`/`validate_recommendation_confidence`(ValueError fast-fail),
  index `ix_user_decisions_repository_id`, unique `uq_recommendations_analysis_run_id`,
  설계 결정 전체를 module docstring에 기록
- `backend/alembic/versions/f24cf6cbae63_create_recommendation_tables.py`: 다중 테이블 단일 마이그레이션
  (2fa00e246106 선례), docstring에 DATA_MODEL correspondence(:104-137, :171-173, :183) + 설계 결정 +
  upgrade/downgrade 순서 사유 기록. revision hash는 `alembic revision`으로 생성, 파일 스타일은
  기존 마이그레이션 관행 미러(`collections.abc.Sequence`, `str | Sequence[str] | None` — 기본 템플릿의
  `Union` 형태 미사용)
- `backend/tests/test_recommendation_models.py`: 테스트 8건(§Verification 표 참조), test_analysis_models/
  test_evidence_models 관행 미러(temporary DB만 사용, 실제 `repository_intelligence.db` 무접촉)

수정:
- `backend/alembic/env.py`: `from app.domain.recommendation.models import Recommendation, UserDecision
  # noqa: F401` 등록 + 등록 목록 주석 갱신(Phase 6-1 추가). **주석 리라이트 사유**: 기존 문구의 마지막
  줄이 `# noqa ...`로 시작하면 ruff가 실제 noqa directive로 파싱(RUF100)하므로 "F401 noqa directives
  above ..." 형태로 재작성 — import 줄의 실제 `# noqa: F401` directive는 유지

git status상 변경은 산출 파일 5건으로 한정(무관 파일 변경 없음). DATA_MODEL/PRD/ARCHITECTURE/
DEVELOPMENT_PLAN/PROJECT_CONTEXT 문서는 무접촉(스키마는 문서를 따름; 편차 없음 — 본 태스크는 DATA_MODEL
필드를 1:1 반영).

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| `pip install -e ".[dev]"` | PASS | exit 0 — "Successfully installed repolens-backend-0.1.0" |
| `ruff check .` | PASS | exit 0 — "All checks passed!" (신규 파일 초기의 I001/RUF022/RUF100 4건은 수정 후 소거) |
| `ruff format --check .` | PASS | exit 0 — "110 files already formatted" |
| `pytest` | PASS | exit 0 — **601 passed, 4 skipped**(기준선 593+4 + 신규 8), 25.49s |
| round trip: `alembic upgrade head` (temp sqlite) | PASS | exit 0 — baseline 전체 적용 + `023842aaa24a -> f24cf6cbae63` |
| round trip: `alembic downgrade -1` | PASS | exit 0 — `f24cf6cbae63 -> 023842aaa24a`(user_decisions → recommendations 역순 drop) |
| round trip: `alembic upgrade head` (재실행) | PASS | exit 0 — `023842aaa24a -> f24cf6cbae63` 재적용 |
| `alembic check` (선례 검증, 추가) | PASS | exit 0 — "No new upgrade operations detected."(모델↔마이그레이션 drift 없음) |
| diff 한정성 | PASS | `git status --porcelain`: env.py(M) + 신규 3 경로만 |

**Round trip 실증 기록**: 임시 SQLite DB(`mktemp -d` 하위, `DATABASE_URL` 환경변수 오버라이드로 지정 —
실제 `repository_intelligence.db` 무접촉)에서 upgrade → downgrade(-1) → upgrade 전 과정 exit 0을
`PIPESTATUS`로 직접 실증(위 표 5-7행). 검증 후 임시 DB 디렉터리 삭제 확인(`ls` → No such file).
`alembic heads`로 시작 시점에 헤드가 `023842aaa24a`임을 먼저 확인.

신규 테스트 8건(spec 목록 1:1): ① create_all smoke + 필드/nullable correspondence(:107-116 9필드,
:129-135 6필드, nullable = recommendation_id/decision_reason) ② Recommendation 전 필드 round trip
(JSON 리스트 + naive UTC created_at) ③ UserDecision round trip(recommendation_id NULL 포함 — 직접
결정 이력) ④ category validator 6종 통과 + 비회원(소문자/오타/공백/빈 문자열) ValueError ⑤ confidence
validator 3종 통과 + 비회원 ValueError ⑥ 동일 analysis_run_id 2건 insert → IntegrityError(0..1 unique;
FK PRAGMA 무관하게 sqlite 강제) + 서로 다른 run은 별도 행 ⑦ 동일 repository_id 결정 3건 append 성공
(unique 없음 — :137) ⑧ category 컬럼 String(32) 선언 한도(모델+reflected).

## Worker decisions

1. **Validator 반환 타입 `-> str`**: spec 시그니처가 `validate_recommended_category(value: str) -> str`
   인 반면 기존 레포 validator(`validate_confidence_label` 등)는 `-> None`이다. spec의 명시적 시그니처를
   따라 검증된 값을 반환하는 형태로 구현(`validate_recommendation_confidence`도 모듈 내 일관성 —
   "동일 패턴"). None 반환 패턴의 상위 호환(반환값을 무시하는 호출자와 `x = validate_y(v)` 형태의
   양쪽 사용법 모두 동작).
   판정 근거와 함께 models.py docstring에 기록. QA가 레포 관행(`-> None`) 기준으로 볼 경우 이곳이
   유일한 편차 지점임 — 명시적으로 보고한다.
2. **어휘 상수 독립 정의**: spec대로 `RECOMMENDATION_CONFIDENCE_LABELS`를 Evaluation의
   `EVALUATION_CONFIDENCE_LABELS`와 동일 값으로 두되 독립 상수로 정의(domain/evaluation cross-import
   금지 — 도메인 자율성).
3. **UNIQUE 인코딩 해석**: `UniqueConstraint("analysis_run_id", name="uq_recommendations_analysis_run_id")`
   를 `__table_args__`로 선언(facts 선례 스타일 — 컬럼 레벨 `unique=True` 미사용, 이름 명시 일관성).
4. **테스트 선별**: spec의 8건만 구현. FK 강제력 어서션은 의도적 제외(계승 항목 — 프로덕션 엔진이
   `PRAGMA foreign_keys` 미설정, P3-1/P4-1 한도). 엔진 픽스처의 per-engine PRAGMA ON은 기존 모델 테스트
   관행 유지(해당 테스트는 FK 거부 어서션만 하지 않음). naive UTC 기본값 어서션은 별도 테스트 대신
   round trip 내 명시 created_at 동등성 + `tzinfo is None` 확인으로 흡수(spec 목록 충실).
5. **env.py 주석 재작성**: 위 §Files 참조 — `# noqa`로 시작하는 주석 줄이 directive로 파싱되는 ruff
   동작 회피. 문의 의미는 동일하게 유지.

## Acceptance criteria

- [x] Recommendation 9필드 DATA_MODEL :104-124 1:1 — 테스트 ① correspondence 어서션
- [x] UserDecision 6필드 :126-137 1:1(nullable :131-132 포함) — 테스트 ①③
- [x] UNIQUE 0..1 인코딩 + IntegrityError — 테스트 ⑥, 마이그레이션 `uq_recommendations_analysis_run_id`
- [x] append-only(unique 없음) + 조회 인덱스 — 테스트 ⑦, `ix_user_decisions_repository_id`
- [x] cascade 없음(bare FK, :183) — 모델/마이그레이션 모두 ondelete 미지정
- [x] 어휘 상수 6종 정확한 철자 + confidence 3종 + validator fast-fail — 테스트 ④⑤
- [x] 마이그레이션 down_revision `023842aaa24a`, upgrade/downgrade 순서 + docstring 사유 — f24cf6cbae63
- [x] env.py 등록 + 주석 갱신 — diff 확인
- [x] round trip 전 과정 exit 0 실증 + 임시 DB 삭제 — §Verification
- [x] 커맨드 계약 4건 exit 0, 기준선 유지(593+4 → 601+4, 신규 8만 증가) — §Verification
- [x] diff 산출 파일 5건 한정 — §Verification

## Risks and limitations

- **FK PRAGMA 공백(계승, 범위 밖)**: 프로덕션 엔진은 `PRAGMA foreign_keys`를 설정하지 않으므로 FK는
  선언적일 뿐 런타임 강제가 아니다(P3-1/P4-1부터 기록된 한도). 본 스키마의 FK도 동일 한도를 상속한다.
  UNIQUE 제약은 FK PRAGMA과 무관하게 sqlite에서 강제됨(테스트 ⑥ 실증).
- **"현재 결정 = 가장 최근 유효 결정"** (:137)은 스키마가 아닌 app-layer 쿼리 규칙이다(P6-5 구현
  범위 — `(created_at, id)` 내림차순 결정적 순서, P5-5 선례). 스키마는 이 규칙을 강제하지 않는다(의도).
- **String(32) 한도**: sqlite는 VARCHAR 길이를 강제하지 않는다 — 선언적 한도이며 테스트 ⑧은 선언값
  어서션만 확인(관례 동일).
- validator `-> str` 반환은 worker decision 1(위) — spec 시그니처 준수 선택.
- `alembic check` PASS로 모델↔마이그레이션 drift 없음 확인(추가 검증 — spec 의무 항목은 아님).

## Remaining work

- 없음(본 태스크 범위 내). 후속: P6-2 평가 프로필 어휘, P6-3 추천 분류 정책, P6-4 저장 +
  rationale/근거 필수 검증(선행 조회로 명확한 오류 — 침묵 덮어쓰기 금지), P6-5 결정 서비스
  (append-only 이력 + AI 추천이 사용자 결정 미덮어쓰기), P6-6 명세서, P6-7 문서화, P6-8 QA 게이트.
- 제품오너 승인 필요 결정 사항: 신규 없음(모든 결정이 spec/DATA_MODEL 기반; worker decision 1은
  명시적 보고 대상이나 승인 블로커 아님).