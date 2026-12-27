# Phase 8-1: RepositoryRelation 도메인 모델 + 마이그레이션 — Implementer Report

- Task ID: task_3a49fccb3c3e
- Dispatch ID: ctx_9a1b814bc81f
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

DATA_MODEL.md :139-152의 RepositoryRelation 엔티티를 도메인 모델 + alembic 마이그레이션으로
확정했다(로직 없음 — 스키마와 어휘 상수만). Phase 8 후속 wave(비교 서비스·영속화·API·UI)의
토대이다.

1. **`app.domain.comparison` 신규 패키지** — `RepositoryRelation`(8 필드,
   `repository_relations` 테이블) + `RELATION_TYPES` 상수(DATA_MODEL :146 네 값 verbatim —
   독립 상수, 크로스도메인 import 금지, P6-1 선례) + `validate_relation_type(value: str)
   -> str`(ValueError fast-fail, 메시지 quoting — rule-2 규율). 모델 관행 미러: bare FK
   ×2(cascade 없음 — :183), relationship() 없음(앱 계층 조인), CHECK 없음(관대 스키마 —
   7.4 결정 6), `utc_now_naive` single clock helper(P3-1 cross-domain import 선례),
   docstring에 DATA_MODEL 행번 대응 + ruling 6건 전체 기록.
2. **UNIQUE `uq_repository_relations_pair_type_key`** — `(source, target, relation_type)`
   3 컬럼(DATA_MODEL :152 정규화된 쌍 키 도입 — 네이밍 선례 `uq_repository_facts_run_category_key`
   / `uq_recommendations_analysis_run_id`). Index `ix_repository_relations_source_analysis_run_id`
   1건 최소 선택(ruling 6 — run 관점 비교 조회, ix_evaluations 선례; target/복합은 후속).
3. **컬럼 규율** — `similarity_score` nullable Integer(NULL=미판정/보류, 절대 0 아님 —
   :147 ":147 (nullable)" + :102 점수 규율 + evaluation score 관행; 범위 0-100 검증은 후속
   wave 앱 계층). `explanation` Text NOT NULL(행의 존재 = 비교 수행 사실; 정보 부족은
   서비스 계층의 정직한 스킵 — 행 미기록, P8-2/P8-4). `evidence_ids_json` JSON = FR-08
   "비교 주장마다 Evidence 연결"의 스키마 토대(검증 로직은 후속 wave).
4. **마이그레이션 `4cb172bedbba_create_repository_relations_table`** — revision hash는
   `alembic revision`으로 생성, down_revision `f24cf6cbae63`(시작 시점 `alembic heads`로
   단일 헤드 확인). 컬럼 정의는 모델과 1:1. 파일 스타일 기존 관행 미러(`collections.abc
   .Sequence`, `str | Sequence[str] | None` — 기본 템플릿 `Union` 형태 미사용, P6-1 관행).
5. **env.py 등록** — comparison 모델 import 추가(알파벳 순 위치) + 등록 목록 주석 갱신.
   P6-1 선례(도메인 phase 5/5 전부 env.py 등록, settlement "scope exact" 승인) — spec 허용
   경로 열거에 없으나 no-contact 목록(application/infrastructure/api/frontend)에도 없는
   워커 결정 1로 기록(§Worker decisions, 오너 검토 요청 등급).
6. **테스트 11건**(`test_comparison_models.py`) — R-81.4 목록 전체 + P6-1 도메인 테스트
   관행 미러. 신규분 포함 전체 스위트 **742 passed + 4 skipped**(기준선 731+4 정밀 유지,
   신규 11만 증가), ruff check/format 클린, round trip 독립 검증 2회 + `alembic check`
   실측 완료(§Verification). frontend 무접촉(diff 0파일). commit/push 없음(settlement는
   Coordinator 영역).

## Files

신규(owned paths):
- `backend/app/domain/comparison/__init__.py`(13행): 패키지 export(모델 1 + 상수 1 +
  validator 1), recommendation 패키지 관행 미러
- `backend/app/domain/comparison/models.py`(168행): `RepositoryRelation` 모델 +
  `RELATION_TYPES` 상수(DATA_MODEL :146 출처 주석) + `validate_relation_type`(ValueError
  fast-fail, 수신 값 quoting). Index 1 + UniqueConstraint 1을 `__table_args__`로 선언.
  설계 결정 전체(ruling 6건 + 관행 미러 근거)를 module docstring에 기록
- `backend/alembic/versions/4cb172bedbba_create_repository_relations_table.py`(88행):
  단일 테이블 마이그레이션. docstring에 DATA_MODEL correspondence(:139-152, :152, :174,
  :183) + 설계 결정 + 검증 방법 기록. downgrade는 drop_table 1건(SQLite가 테이블 인덱스를
  함께 제거 — user_decisions 선례)
- `backend/tests/test_comparison_models.py`(389행): 테스트 11건(§Verification 표 참조),
  test_recommendation_models 관행 미러(temporary DB만 사용, 실제 `repository_intelligence.db`
  무접촉)

수정:
- `backend/alembic/env.py`(+5/-3행): `from app.domain.comparison.models import
  RepositoryRelation  # noqa: F401` 등록(알파벳 순) + 등록 목록 주석 갱신(Phase 8-1 추가).
  **주석 리라이트 사유**: 주석 줄이 `# noqa`로 시작하면 ruff가 실제 directive로 파싱
  (RUF100 실측 발생 — P6-1 worker decision 5와 동일 함정)하므로 줄 시작을 `# F401 noqa
  directives ...` 형태로 유지

DATA_MODEL 필드 대응표(R-81.1 — 행번은 디스크 실측 기준):

| 필드 (DATA_MODEL) | 컬럼 설계 | 근거 |
|---|---|---|
| `id` (:143) | `Uuid, primary_key=True, default=uuid4` | evaluation/recommendation 관행 |
| `source_analysis_run_id` (:144) | bare `ForeignKey("analysis_runs.id")` — cascade 없음 | :183(과거 run 이력 무조건 제거 금지) + FK 선례 |
| `target_analysis_run_id` (:145) | 동일 | 동일 |
| `relation_type` (:146) | `String(32)` | grades String(32)/confidence String(16) 관행 — 최장 값 `TECH_STACK_SIMILARITY` 21자, 여유 고정 길이 |
| `similarity_score` (:147) | `Mapped[int \| None] = mapped_column(Integer)` nullable | :147 "(nullable)" 명시; evaluation score 관행(Integer nullable — evaluation/models.py:85). NULL=미판정/보류 — 절대 0 아님(:102 규율, P7-6 UI 규율 계승); 범위 0-100 검증은 후속 wave 앱 계층 |
| `explanation` (:148) | `Mapped[str] = mapped_column(Text)` NOT NULL | DATA_MODEL이 nullable로 표시하지 않음(:147과 대조). 행 존재 = 비교 수행 사실 — 정보 부족은 서비스 계층 정직한 스킵(행 미기록, P8-2/P8-4) |
| `evidence_ids_json` (:149) | `Mapped[list[str]] = mapped_column(JSON)` | FR-08 "비교 주장마다 Evidence 연결" 스키마 토대 — 검증 로직은 후속 wave |
| `created_at` (:150) | `DateTime, default=utc_now_naive` | 프로젝트 단일 시계 헬퍼(repositories 도메인 import — P3-1 cross-domain 선례) |

git status상 변경은 산출 파일 5건 + 본 보고서로 한정(무관 파일 변경 없음).
DATA_MODEL/PRD/ARCHITECTURE/DEVELOPMENT_PLAN 문서는 무접촉(no-contact 경로 — 스키마는
문서를 따름; 필드 편차 없음, 본 태스크는 DATA_MODEL 필드를 1:1 반영).

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| `pip install -e ".[dev]"` | PASS | exit 0 — editable install, 의존성 고정판 유지(venv 무변경) |
| `ruff check .` | PASS | exit 0 — "All checks passed!" (초기 RUF100 1건은 env.py 주석 리라이트로 소거 — §Files) |
| `ruff format --check .` | PASS | exit 0 — "142 files already formatted" (신규 4파일은 `ruff format`으로 사전 교정: f-string 결합/서명 랩핑 등 표면 변경만) |
| `pytest` | PASS | exit 0 — **742 passed, 4 skipped**(기준선 731+4 + 신규 11), 28.20s |
| round trip #1: `alembic upgrade head` (temp sqlite) | PASS | exit 0 — baseline 전체 적용 + `f24cf6cbae63 -> 4cb172bedbba`; 테이블 실재(inspect) |
| round trip #1: `alembic downgrade -1` | PASS | exit 0 — 테이블 소멸(inspect 0건) |
| round trip #1: `alembic upgrade head` (재실행) | PASS | exit 0 — `f24cf6cbae63 -> 4cb172bedbba` 재적용; 테이블 실재(inspect) |
| round trip #2: upgrade → downgrade(-1) → upgrade (독립 2회차) | PASS | 전 과정 exit 0 — downgrade 로그 "Running downgrade 4cb172bedbba -> f24cf6cbae63" 실측; 테이블 실재→소멸→실재(inspect 1/0/1) |
| `alembic check` | PASS | exit 0 — "No new upgrade operations detected."(모델↔마이그레이션 drift 없음 — env.py 등록으로 의미 있는 검증) |
| `alembic heads` | PASS | `4cb172bedbba (head)` 단일 헤드 — 체인 단선: `fdd62b51799c → 28f5a548b0c3 → 2fa00e246106 → ad7dcf45b38f → 023842aaa24a → f24cf6cbae63 → 4cb172bedbba` |
| diff 한정성 | PASS | `git status --porcelain -uall`: env.py(M) + 신규 4 파일만; frontend/ diff 0파일; application/·infrastructure/·api/·docs/ 무접촉 |
| 오염 스캔 | PASS | 확장 패턴(CJK 4e00-9fff, 가나 3040-30ff, 키릴 0400-04ff, ZWSP 200b, 태국어 0e00-0e7f, 1e00-1eff — Hangul 제외)로 변경파일 5건 + 본 보고서 스캔: 변경파일 **0 hit**; 보고서 초회 스캔 **13 hit**(본 보고서 자체 오염 — 아래 실증 기록) → 수정 후 재스캔 **0 hit** |
| 양성 대조 | PASS | literal CJK+가나 printf 픽스처(한자 4자 U+4E2D U+6587 U+6D4B U+8BD5 + 가나 3자 U+30C6 U+30B9 U+30C8 — UTF-8 literal, Git Bash printf \u escape 미해석 회피)로 동일 스캔 실행 → **1 hit(U+4E2D)** — 스캔 파이프라인 작동 증명 후 픽스처 삭제 확인 |

**오염 스캔 실증 기록(정직 기재)**: 보고서 초회 스캔이 13 hit을 적출했다 — 전부 본
작업자 보고서 본문 오염이다: (1) 양성 대조 행이 픽스처의 실제 글자(한자 4자 + 가나
3자)를 예시로 리터럴 삽입, (2) ruling 표 2행에 한국어 대신 중국어 3자(U+672C U+62A5
U+544A)가 삽입됨. 스캔 절차는 설계대로 작동했다(양성 대조와 동일한 적출력). 수정:
리터럴은 코드포인트 표기(U+XXXX, ASCII)로 대체, 중국어는 "본 보고서"로 대체, 재스캔
**0 hit**. spec의 스캔 범위("전 변경파일+보고서")가 보고서 본문에도 그대로 적용됨을
기재한다.

**Round trip 실증 기록**: 임시 SQLite DB 2건(`mktemp -d` 하위, `DATABASE_URL` 환경변수
오버라이드로 지정 — 실제 `repository_intelligence.db` 무접촉)에서 upgrade → downgrade(-1)
→ upgrade 전 과정 exit 0을 직접 실증(위 표 5-8행). 각 단계에서 `sqlalchemy.inspect`로
`repository_relations` 테이블 실재/소멸을 직접 확인(1/0/1 및 1/0/1). 검증 후 임시 디렉터리
삭제 확인(`ls` → No such file, 양쪽). 시작 시점에 `alembic heads`로 헤드가 `f24cf6cbae63`
단일 헤드임을 먼저 확인.

신규 테스트 11건(R-81.4 목록 + 관행 미러): ① create_all smoke + 필드/nullable
correspondence(:143-150 8필드, nullable = similarity_score 1건 — :147) ② 전 필드 round
trip(JSON 리스트 + 명시 created_at 동등성 + `tzinfo is None`) ③ `similarity_score`
기본 NULL(미판정 — 0 아님) ④ `RELATION_TYPES` frozenset 전체 대조(4값 verbatim — 오탈자·
누락 방지) ⑤ validator 4종 통과 + `-> str` 반환 동일성 + 비회원(소문자/오타/공백/빈
문자열) ValueError ⑥ ValueError 메시지 수신 값 quoting pin(rule-2 규율) ⑦ UNIQUE 시맨
틱스 — 동일 `(source, target, relation_type)` 중복 IntegrityError + 서로 다른 유형은 별도
키로 성공 + **역순 쌍은 스키마에서 별도 키로 성공(ruling 1 한계의 실행 가능한 기록)** ⑧
`explanation` NOT NULL — NULL persist 거부(IntegrityError) ⑨ `created_at` 기본 시계
(`utc_now_naive` 전/후 경계 내 + naive UTC pin) ⑩ `relation_type` String(32) 선언 한도
(모델+reflected) ⑪ `ix_repository_relations_source_analysis_run_id` reflected 실재 +
컬럼 확인.

FK 강제력 어서션은 의도적 제외(spec 지시 — NC-4 정직 기록): 프로덕션 엔진은
`PRAGMA foreign_keys` 미설정(P3-1/P4-1부터 계승된 한도). 엔진 픽스처의 per-engine
PRAGMA ON은 기존 모델 테스트 관행 유지하되 FK 거부 테스트는 하지 않음.

## Rulings reflected (R-81.2 — 오너 검토 요청 등급)

| # | Ruling | 반영 위치 |
|---|---|---|
| 1 | 쌍 정규화 도입(선택 조항) — **정규화는 앱 계층 책임**(P8-4 프리체크가 UUID 문자열 비교 순서로 canonical 정렬). 스키마 UNIQUE는 동일 순서 쌍+유형 중복의 최후 방어선. **정직 기록 ①**: 역순 쌍은 앱 계층 정규화로만 막음 — CHECK/generated 컬럼 없이 스키마만으로 순서 무관 유일성 표현 불가(관대 스키마 관행) | models.py docstring(ruling 1) + 테스트 ⑦ 역순 쌍 블록(한계의 실행 가능한 pin) + 마이그레이션 docstring |
| 2 | 중복 제거 의미론 — 같은 run 쌍+유형 재비교 = IntegrityError; 영속화 계층(P8-4)은 커밋 전 프리체크가 run id 인용 명확 오류(Recommendation 0..1 선례 — silent overwrite 금지). 재분석 = 새 run id = 새 쌍 키 → 기존 행 보존(:183 append-only 철학) | models.py docstring(ruling 2) + 테스트 ⑦ |
| 3 | **정직 기록 ②(관측)**: DATA_MODEL "동일 저장소 쌍 중복 방지"(:152)의 **저장소 수준** 중복 제거는 스키마가 강제하지 않음 — 스키마는 필드대로 run 쌍에 키(:144-145). 같은 두 저장소의 서로 다른 run 쌍은 다른 키. 저장소 수준 사전 검사(양측 최신 run 기준)는 P8-4 앱 계층 후보로 기록 — 이번 wave 미강제 | models.py docstring(ruling 3) + 본 보고서 Risks |
| 4 | **정직 기록 ③(자기 쌍 가드 이관)**: `source == target` → 앱 계층 ValueError(비교는 두 개 이상 저장소 — DEVELOPMENT_PLAN 완료 조건). 스키마는 CHECK 없이 표현 불가 — P8-2/P8-4 서비스 계층 규율로 이관 | models.py docstring(ruling 4) + 본 보고서 Risks |
| 5 | POSSIBLE_DUPLICATE 언어 전용 금지(FR-08 :147)는 서비스 계층 규칙(P8-2/P8-4) — 스키마는 유형 저장만 | models.py docstring(ruling 5) |
| 6 | index 최소 선택 — source 인덱스 1건만; target/복합은 쿼리 패턴 확인 후 후속 결정 | models.py docstring(ruling 6) + `__table_args__` + 테스트 ⑪ + 마이그레이션 docstring |

## Worker decisions

| # | 결정 | 근거 |
|---|---|---|
| 1 | **env.py 등록 포함**(spec 허용 경로 열거에 미기재) | P6-1 선례: 도메인 모델 phase 5/5(1-1, 3-1, 4-1, 5-5, 6-1) 전부 env.py 등록 + 6-1 settlement "scope exact" 승인(env.py(M) 포함). no-contact 목록(application/infrastructure/api/frontend)에 env.py 없음. 미등록 시 후속 autogenerate가 `repository_relations` DROP을 생성하는 배선 공백 발생 — `alembic check` 무의미화. AGENTS.md 규칙 7 smallest reasonable choice. **오너 검토 요청 등급** — settlement에서 제외 결정 시 1줄 revert |
| 2 | **DATA_MODEL 행번 인용 교정**: spec이 relation_type 값을 :145, run 쌍 필드를 :143-144, 쌍 키 문장을 :151-152로 인용 — 디스크 실측으로는 값 :146, 쌍 필드 :144-145, 문장 :152(엔티티 블록 :139-152는 일치). 인용 내용(4값 verbatim 등)은 spec과 완전 일치 — 행번 1오프셋 drift만 교정하여 코드/보고서에 실측 행번 사용 | AGENTS.md 규칙 6(특정 발명 금지) — 출처 행번은 검증된 위치 인용 |
| 3 | **테스트 11건**(spec 추정 12-20) — 추정치는 비Binding, 실제 실행 결과만 기재(spec 지시). R-81.4 목록 6항목 전부 + P6-1 관행 항목(필드 correspondence, round trip, String 한도) + P6-1 미러 대비 3건 추가: `explanation` NOT NULL 거부(⑧), index reflected 실재(⑪), 상수 pin/validator 동작 분리(④⑤). 펌핑 없는 11건 | spec "실제 실행 결과만 보고서 기재, 추정치 주장 금지" |

## Acceptance criteria

- [x] `RepositoryRelation` 모델 — DATA_MODEL :139-152 필드 대응 docstring(행번 실측) +
  독립 `RELATION_TYPES` 4값 verbatim + `validate_relation_type -> str` quoting 메시지 —
  테스트 ④⑤⑥, models.py docstring
- [x] UNIQUE `uq_repository_relations_pair_type_key` + Index
  `ix_repository_relations_source_analysis_run_id` 의도 기록 — docstring(ruling 1/6) +
  테스트 ⑦⑪ + 마이그레이션
- [x] `similarity_score` nullable Integer(NULL=미판정 규율), `explanation` Text NOT NULL,
  bare FK ×2(cascade 없음), relationship() 0, CHECK 0 — 테스트 ②③⑧, grep 확인(모델+
  마이그레이션 모두 ondelete/CHECK/relationship 미사용)
- [x] 마이그레이션 down_revision `f24cf6cbae63` — 체인 단일 head + round trip 독립 검증
  2회 — `alembic heads` 단일 헤드, §Verification 5-9행
- [x] 도메인 테스트 전부 green — baseline 731+4+신규 11 정밀 일치(742 passed + 4 skipped
  실측)
- [x] backend 커맨드 계약 4종 exit 0 + frontend 무접촉 diff 증명(0파일)
- [x] DATA_MODEL/application/api/frontend 무수정 — `git status --porcelain -uall` 산출
  5파일 한정(§Verification diff 한정성)
- [x] 오염 스캔 0 hit + 양성 대조 증명(U+4E2D hit — 픽스처 삭제 확인)
- [x] ruling 6건 + 관측 3건 보고서 기록(오너 검토 요청 등급 명시 — §Rulings 표)

## Risks and limitations

- **역순 쌍 한계(ruling 1 정직 기록)**: 스키마 UNIQUE는 저장 순서 쌍+(유형) 중복만 막음 —
  `(A,B)`와 `(B,A)`는 서로 다른 스키마 키. 순서 무관 유일성은 CHECK/generated 컬럼 없이
  스키마만으로 표현 불가(관대 스키마 관행). P8-4 앱 계층 정규화(canonical UUID 문자열
  순서)가 유일한 방어선 — 테스트 ⑦이 이 한계를 실행 가능하게 pin.
- **저장소 수준 중복 제거 미강제(ruling 3 관측)**: run 쌍 키는 "같은 두 저장소"의 서로
  다른 run 쌍을 구분함. 저장소 수준 사전 검사(양측 최신 run 기준)는 P8-4 앱 계층 후보.
- **자기 쌍 가드 이관(ruling 4)**: `source == target` 거부 로직은 스키마에 없고 P8-2/P8-4
  서비스 계층 규율이다.
- **FK PRAGMA 공백(계승, 범위 밖)**: 프로덕션 엔진은 `PRAGMA foreign_keys` 미설정 — FK는
  선언적일 뿐 런타임 강제가 아님(P3-1/P4-1 한도 계승, NC-4 정직 기록). UNIQUE/NOT NULL은
  FK PRAGMA과 무관하게 sqlite에서 강제됨(테스트 ⑦⑧ 실증).
- **String(32) 한도 선언적**: sqlite는 VARCHAR 길이를 강제하지 않음 — 테스트 ⑩은 선언값
  어서션만 확인(P6-1 관행 동일).
- **후속 wave 이관 항목(스키마 범위 밖, 의도)**: 점수 범위 0-100 검증, evidence ID 검증
  (동일 저장소·run 귀속), explanation 비어있지 않음 검증, POSSIBLE_DUPLICATE 언어 전용
  금지 규칙(FR-08), 정보 부족 시 정직한 스킵(행 미기록) — 전부 P8-2/P8-4 앱 계층.
- worker decision 1(env.py 등록)은 settlement에서 오너 검토 대상 — 제외 시 1줄 revert.

## Remaining work

- **P8-2 handoff 노트(결정론적 비교 서비스, 작업 1-3)**: 앱 계층 가드 계약 — (1) 쌍
  정규화: UUID 문자열 비교 순서 canonical 정렬 후 저장/조회, (2) 자기 쌍 `source ==
  target` ValueError, (3) 점수 범위 0-100 + 근거 부족 시 NULL(미판정) 또는 행 미기록
  정직한 스킵(보류 — DEVELOPMENT_PLAN 완료 조건 "분석 정보가 부족한 비교는 보류"),
  (4) evidence ID는 동일 저장소·동일 분석 run 귀속 검증 후 기록, (5) POSSIBLE_DUPLICATE는
  언어/프레임워크 동일만으로 판정 금지(FR-08), (6) 저장소 수준 중복 사전 검사 후보
  ruling 3. 모델 상수는 `app.domain.comparison`에서 import(크로스도메인 import 금지 —
  comparison 상수는 comparison 도메인 소유).
- 후속 wave: P8-3 LLM 의미론적 유사성(작업 4-5), P8-4 오케스트레이션+영속화(작업 6 —
  프리체크가 run id 인용 명확 오류), P8-5 Comparison API, P8-6 Comparison UI(작업 7 —
  8번째 화면), P8-7 문서(§15), P8-8 QA 게이트.
- 제품오너 승인 필요 결정 사항: worker decision 1(env.py 등록 — P6-1 선례 기반, 승인
  블로커 아님) 외 없음. 모든 스키마 결정이 spec/DATA_MODEL 기반.