# Phase 5-5: 결과 저장 및 재평가 — Implementer Report

- Task ID: task_ccaf31f7cf70
- Dispatch ID: ctx_c455769b0350
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DEVELOPMENT_PLAN Phase 5 작업 10(결과 저장 및 재평가)을 구현했다:

1. **결과 저장** — 검증된 `EvaluationResult`(P5-3/P5-4)를 항목별 1행 `Evaluation` DOMAIN 행으로 영속화하는
   `save_evaluation_result`(호출당 1 커밋, P3-1/P4-1 Thin helper 관행) + 재평가 이력 조회 `list_evaluations`.
2. **재평가** — `reevaluate_repository`: P3-4 `run_analysis`를 조립만 해 재사용(무수정)하여 **새 AnalysisRun**을
   만들고(기존 run/평가 절대 미수정 — ARCHITECTURE §7 append-only) 분석→평가 파이프라인을 재실행, P5-4
   `execute_evaluation`으로 검증된 결과를 저장. FAILED run은 근거가 없으므로 평가 생략, evidence 빈 run은
   warning 후 생략(정직함). `EvaluationExecutionError`는 그대로 전파(삼키지 않음) — 이 경우 run은 분석 단계
   terminal 상태를 유지하고 "평가 없음"이 행 0건 + `prompt_version` NULL + `model_identifier` NULL로 정직하게
   기록된다. 저장 실패만 `ReevaluationError`로 감싼다(`__cause__` 체이닝).
3. **버전 기록** — `prompt_version`(P5-4가 성공 시 in-memory 설정 → 이번 태스크의 저장이 커밋)과
   `model_identifier`(`getattr(llm_client, "model", None)` — client.py :66 공개 설정 모델)를 run에 기록
   (ARCHITECTURE §7).

Coordinator ruling 반영: **R3** — `missing_information_json`을 nullable JSON 컬럼으로 추가(DATA_MODEL 미등록
필드 — 정보 손실 금지, 편차는 모델 docstring + migration docstring + 본 보고서에 기록; DATA_MODEL 문서는
무접촉). **R4** — `grade` 컬럼은 DATA_MODEL 필드 보존용으로 두되 MVP는 항상 NULL. **R1/R2**는 범위 밖 그대로
(무접촉). `llm_enabled` 게이팅은 호출자 정책으로 유지(태스크 설계 근거 4 — 정책 발명 없음).

신규 테스트 19건(영속화 10 + 오케스트레이션 9) 추가, 전체 스위트 **593 passed + 4 skipped**(기준선 574+4 유지),
ruff check/format 클린, 마이그레이션 round trip(upgrade→downgrade -1→upgrade)+`alembic check` 실측 완료
(§Verification). commit/push 없음.

## Files

신규(owned paths):
- `backend/app/domain/evaluation/__init__.py`: 패키지 export(모델 + 상수 + 검증 헬퍼), analysis/evidence 패키지 관행 미러
- `backend/app/domain/evaluation/models.py`: `Evaluation` 모델(DATA_MODEL :87-101 대응 + R3/R4 편차 docstring 기록),
  `EVALUATION_CONFIDENCE_LABELS`(HIGH/MEDIUM/LOW 대문자), `validate_confidence_label`(ValueError fast-fail),
  index `ix_evaluations_analysis_run_id`, FK `analysis_runs.id`만(relationship 없음 — Evidence 관행), CHECK 없음(7.4 결정 6 관대 스키마)
- `backend/app/application/services/evaluation_persistence.py`: `save_evaluation_result`(항목별 1행, 호출당 1 커밋,
  confidence 대문자 변환, grade=None, score None=보류 그대로, prompt_version은 execute_evaluation in-memory 값 함께 커밋,
  model_identifier 선택 기록, 빈 evaluations 방어적 ValueError), `list_evaluations`(run 스코프 + `(created_at, id)` 정렬)
- `backend/app/application/services/evaluation_orchestration.py`: `ReevaluationError`, `reevaluate_repository`
  (위 Summary 흐름; 로그는 run id/status/사유만)
- `backend/alembic/versions/023842aaa24a_create_evaluations_table.py`: `evaluations` 테이블(모델 1:1 — 타입/널러빌리티/인덱스명),
  `down_revision="ad7dcf45b38f"`(head 실측 확인 후 고정), upgrade docstring에 DATA_MODEL 대응 + R3/R4 편차 + 인덱스 근거 기록
- `backend/tests/test_evaluation_persistence.py`: 영속화 단위 테스트 10건
- `backend/tests/test_evaluation_orchestration.py`: 오케스트레이션 단위 테스트 9건(`run_analysis` monkeypatch seam + P5-4 MagicMock 관행)

수정(owned — 최소 변경):
- `backend/alembic/env.py`: domain 모델 import 1줄(`from app.domain.evaluation.models import Evaluation  # noqa: F401`,
  isort 순서 위치) + 아래 registration 주석 갱신(P4-1 "+4/−2 — import 1줄 + 주석 갱신" 선례 동일 지점). `alembic check`가
  "No new upgrade operations detected."로 등록 동작 증명

무접촉 확인: `git status --short`상 내 변경은 위 7개 파일/디렉터리뿐 — `app/api/**`, `app/infrastructure/**`,
`app/domain/{analysis,evidence,repositories}/**`, `app/application/evaluation/**`, 기존 services, `frontend/**`,
`docs/**`, `.env*`, 기존 alembic versions 일체 미수정. 참고: `.orca/state/CURRENT_TASK.md` 변경은 **Coordinator 병행
세션의 것**(내 작업 무관 — 미수정/미커밋).

## 도메인 모델 구조 (DATA_MODEL :87-101 대응)

| DATA_MODEL 필드 | 컬럼 | 비고 |
|---|---|---|
| id | `Uuid` PK, `default=uuid4` | 서버측 UUID4 |
| analysis_run_id | `Uuid` FK `analysis_runs.id` | 유일한 FK, relationship 없음 |
| criterion | `String(64)` | 관대한 고정 길이(worker 결정 7) |
| score | `Integer` nullable | **NULL = 평가 불가(보류), 0점 아님**(DATA_MODEL :102) |
| grade | `String(32)` nullable | R4 — MVP 항상 NULL |
| reasoning | `Text` | |
| confidence_label | `String(16)` | HIGH/MEDIUM/LOW 대문자(:97); P5-3 소문자는 저장 시 `.upper()` |
| evidence_ids_json | `JSON` non-null | |
| limitations_json | `JSON` non-null | |
| — (R3) | `missing_information_json` `JSON` **nullable** | DATA_MODEL 미등록 — P5-3 검증 산출물 보존(정보 손실 금지), Phase 6 NEEDS_REVIEW 표시용 |
| created_at | `DateTime` `utc_now_naive` | repositories 도메인 import(P3-1 크로스도메인 선례) |

index: `ix_evaluations_analysis_run_id`(조회 인덱스 — Evidence 선례). unique 제약 없음(append-only — DATA_MODEL 미지정).

## 영속화/오케스트레이션 설계

- **호출당 1 커밋**: `save_evaluation_result`는 행 일괄 add + run 버전 컬럼 변경 + 단일 commit — 후속 단계 실패가
  이전 run/fact/evidence를 되돌리지 못함(P3-1/P4-1 관행). `prompt_version`은 별도 설정 불필요: P5-4가 성공 시
  in-memory 설정한 값이 이 커밋에 함께 포함된다.
- **재검증 없음(문서화)**: `EvaluationResult`는 `validate_evaluation_result`(P5-3) 통과 계약 — Evidence 참조
  재검증을 반복하지 않는다(태스크 설계 명시).
- **오케스트레이션 조립**: P3-4 코드 무수정. evidence는 id 오름차순 로드(P5-2 `MAX_EVIDENCE_ITEMS` 캡 결정론적
  순서 유지 — 컨트랙트 고정), facts는 `(category, fact_key)` 오름차순(worker 결정 3). repository 행은
  `repository_id`로 재조회(run_analysis가 반환하지 않음; 존재는 직전 run_analysis가 보장 — 없으면
  `AnalysisRepositoryNotFoundError`로 run 생성 전에 실패, worker 결정 5).
- **실패 규약**: `EvaluationExecutionError` 무언포장 전파(run 상태 불변 — 평가 실패가 run 상태를 덮어쓰지 않음,
  설계 근거 2; "평가 없음" = 행 0건 + 버전 컬럼 NULL — 결측은 부정 사실 아님). 저장 실패만 `ReevaluationError`
  (`__cause__` 체이닝 + 선행 `session.rollback()` — worker 결정 4).
- **로그 규율**: run id/status/reason 코드(`analysis_failed`/`no_evidence`)/건수만 — 저장소 내용·토큰·인증 헤더
  절대 미기록(P3-4 관행). 예외 메시지도 고정 어휘.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 (작업 시작 전 베이스라인 + 완료 후 재실행) |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `106 files already formatted` (베이스라인 99 + 신규 7) |
| `.venv/Scripts/python.exe -m pytest` (전체) | PASS | **593 passed, 4 skipped** in 24.32s — 기준선 574+4 유지 + 신규 19 |
| `.venv/Scripts/python.exe -m pytest tests/test_evaluation_persistence.py tests/test_evaluation_orchestration.py` | PASS | 19 passed in 3.57s |
| 베이스라인 pytest (작업 시작 전) | PASS | 574 passed, 4 skipped in 22.69s — 기준선 실측 확인 |
| `alembic heads` (작업 전) | PASS | `ad7dcf45b38f (head)` — down_revision 고정 근거 |
| 마이그레이션: 임시 sqlite `DATABASE_URL`로 `alembic upgrade head` | PASS | 5개 revision 전부 실행, `023842aaa24a (head)` |
| 마이그레이션: `alembic downgrade -1` | PASS | `ad7dcf45b38f` — evaluations 테이블 드롭 |
| 마이그레이션: `alembic upgrade head` (재실행) | PASS | `023842aaa24a (head)` — round trip 완료 |
| `alembic check` (추가 증거, P4-1 선례) | PASS | `No new upgrade operations detected.` — env.py registration 포함 메타데이터↔migration 동기화 |
| 임시 DB 정리 | PASS | `repolens_p55_migration_check.db` 삭제 — 실 DB(`repository_intelligence.db`) 무접촉 |
| `git status --short` 소유 범위 | PASS | 내 변경: 신규 6 파일/디렉터리 + env.py(M)만. 무접촉 경로 0건 |
| 시크릿/무관 변경 diff inspect | PASS | env.py diff는 import 1줄 + 주석 갱신만; 시크릿 없음; 신규 코드에 토큰/API 키 문자열 없음 |

테스트가 고정하는 주요 동작(19건): 항목별 행 생성 + 컬럼 매핑(score/grade NULL, confidence 대문자 변환, JSON
리스트, created_at), run `prompt_version`+`model_identifier` 기록(신선 세션 재조회 — per-call commit),
model_identifier 생략 시 NULL, score=None 보류가 NULL로(0점 아님), 빈 evaluations ValueError fast-fail(DB touch
이전), confidence 상수 검증 + model_construct 우회 fast-fail 경로, `list_evaluations` `(created_at, id)` 결정론적
정렬(tie-break 포함) + run 격리, 모델 nullability/index/FK 단위 검증 — 영속화 10건. 오케스트레이션: 정상 흐름
(새 run + 행 저장 + 버전 기록 + run 반환), append-only(기존 run 상태/행 불변), FAILED run 평가 생략(execute
spy 호출 없음 + 행 0건 + 버전 NULL), EvaluationExecutionError 전파(행 0건 + 버전 NULL + run 상태 불변 + 예외
메시지에 저장소 내용 없음), PARTIALLY_SUCCEEDED 평가 수행, evidence 빈 run 생략(spy 호출 없음), model
getattr 폴백(spec mock은 인스턴스 속성 미노출 → NULL), 로그 규율(caplog에 마커/저장소명 미포함 + persisted 로그
확인), 저장 실패 ReevaluationError 체이닝 + rollback 후 세션 사용 가능 — 오케스트레이션 9건.

## 보안 규율 준수

- 저장소 내용/토큰/인증 헤더는 로그·예외 메시지에 일절 미포함(고정 어휘 + run id/status/reason만) — 테스트 15가
  caplog로 증명. SQLAlchemy engine INFO 로그는 `sqlalchemy` 로거가 import 시 WARNING으로 고정되어 pytest root
  caplog에 도달하지 않음(실측 확인) — 마커는 DB 행에만 존재.
- 테스트는 실제 LLM 엔드포인트 호출 없음(`MagicMock(spec=OpenAIClient)` — P5-4 관행), 실제 git/네트워크 없음,
  저장소 스크립트 실행 없음, `shell=True` 없음.
- 마이그레이션 downgrade는 신규 테이블만 드롭(사용자 데이터 무손실); 검증은 임시 DB로 수행 후 삭제 — 실 DB 무접촉.
- 저장소 내용은 P5-2대로 컨텍스트에서 데이터로만 전달(무접촉 모듈 — 변경 없음). GitHub 쓰기 없음.

## Risks and limitations

- `model_identifier`는 클라이언트 설정 모델(`llm_model`)에서 오며 **실제 응답 payload의 모델명**이 아님
  (`execute_evaluation`이 `ChatCompletionResponse.model`을 노출하지 않음) — 태스크 설계 근거 3이 이미 한계로
  기록한 사항. `llm_model` 미설정(기본 `""`)이면 컨트랙트 문 그대로 `getattr(..., "model", None)`가 `""`를
  전달하므로 컬럼에 빈 문자열이 기록될 수 있음(NULL 아님) — 컨트랙트 문자 그대로의 결과이며 Phase 7 트리거가
  설정을 보장하면 발생하지 않음.
- 재평가는 단위 테스트 중심(`run_analysis` monkeypatch — 태스크 설계: 실제 파이프라인 재실행은 P3-4 integration이
  검증). 실제 파이프라인+LLM 엔드포인트를 함께 도는 end-to-end 재평가 검증은 엔드포인트 환경 필요(잔여 작업).
- SQLite FK enforcement는 프로덕션 engine에서 미활성(P0-5 기록된 한계 — 테스트는 per-engine PRAGMA로 검증).
- `reevaluate_repository`의 호출자(Phase 7 트리거)는 아직 없음 — `llm_enabled` 게이팅은 호출자 책임(설계 근거 4).
- DEVELOPMENT_PLAN Phase 5 완료 조건 중 "최소 5개 서로 다른 성격의 레포 평가"는 실제 LLM 엔드포인트 + 실
  저장소가 필요한 acceptance 활동으로 본 태스크(영속화·재평가 구현) 범위 밖.

## Remaining work

- Phase 6: Recommendation/Decision이 `Evaluation` 행을 소비(NEEDS_REVIEW 표시에 `missing_information_json` 활용 —
  R3 편건의 존재 이유).
- Phase 7: 재평가 트리거 API/UI 연결(`llm_enabled` 게이팅 정책은 호출자).
- Phase 5 체크포인트: R1(`extra="forbid"` 현행 유지) 재검토; R2(rule-2/rule-5 검증) 전용 후속 태스크로 예약됨.
- Coordinator: R3(`missing_information_json`) 및 R4(`grade`) 편차를 PROJECT_CONTEXT에 기록(태스크 명시).

## Worker 결정 기록 (AGENTS.md rule 7 — smallest reasonable choices, 이의 시 Coordinator 조정)

1. **R3 nullable 해석**: 스키마 스케치는 `Mapped[list[str]]`에 "# see Coordinator ruling R3" 주석, R3 본문은
   "Nullable JSON 컬럼으로 추가" — ruling 본문이 권위라고 판단해 `Mapped[list[str] | None]` + migration
   `nullable=True`로 구현. 승인된 저장 경로는 항상 리스트를 기록(P5-3 스키마 기본 `[]`)하므로 NULL은 미래 호출자가
   None을 명시 전달하는 경우에만 출현. 편차는 모델/migration docstring에 기록.
2. **`list_evaluations` 정렬 `(created_at, id)`**: 스펙은 created_at 오름차순 고정; 단일 저장 호출의 행들은
   동일 `created_at` 타임스탬프를 공유하므로 id tie-break로 결정론적 순서를 보장(P4-1 `list_evidence`
   `(collected_at, id)` 선례). 테스트가 tie 순서(10 < 20)까지 고정.
3. **facts 로드 정렬 `(category, fact_key)`**: 컨트랙트가 고정하는 것은 evidence 순서뿐; facts는 unique 제약
   `(analysis_run_id, category, fact_key)`이 전순서를 보장하는 결정론적 정렬을 부여(근거 없는 DB 자연 순서
   의존 회피).
4. **저장 실패 시 `session.rollback()` 후 `ReevaluationError`**: 실패한 commit 이후 세션은 SQLAlchemy상
   rollback 없이는 재사용 불가(PendingRollbackError) — 호출자 세션 사용 가능성을 위해 유지. rollback은 in-memory
   `prompt_version` 변경도 되돌려 DB가 행 0건 + 버전 NULL의 정직한 "평가 없음" 형태에 머뭄(설계 근거 2와 일관).
5. **repository 재조회에 None 가드 없음**: 직전 `run_analysis`가 행 부재를 run 생성 전
   `AnalysisRepositoryNotFoundError`로 거부하므로 재조회 시점 부재는 단일 사용자 동기 흐름에서 도달 불가 —
   docstring에 보장 근거를 명시(가드 추가는 호출 가능 경로 없음).
6. **버전 기록 테스트의 run 재부착**: 픽스처 run은 분리(detached) 상태라 새 세션에서 변경이 추적되지 않음 —
   실제 흐름(run_analysis가 동일 세션의 run을 반환)과 같이 저장 세션에서 `session.get`으로 재부착 후 검증.
   helper는 caller 세션에 첨부된 run을 받는 관행 유지(P4-1 `issue_evidence` 선례).
7. **`criterion` String(64)**: 태스크 스케치가 고정한 관대한 고정 길이(스키마상 제약 없음 — SQLite는 VARCHAR
   길이 미강제). 어휘 고정은 R2 후속 태스크 범위.
8. **env.py 주석 갱신**: "import 1줄 추가" 최소 변경에 registration 주석 갱신을 더한 이유는 P4-1 동일 지점
   선례("+4/−2 — import 1줄 + 주석 갱신") — 주석만 두면 등록 테이블 목록이 낡아짐.
9. **테스트 15의 caplog 전제 실측**: SQLAlchemy engine 로그는 `sqlalchemy` 로거의 import 시 WARNING 고정으로
   pytest caplog(INFO)에 도달하지 않음을 실측 확인 — 마커(저장소 내용)는 DB 행에만 존재하므로 로그 규율
   검증이 engine 로그 포맷에 좌우되지 않음.