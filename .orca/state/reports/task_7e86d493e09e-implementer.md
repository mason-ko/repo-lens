# Phase 3-1: Analysis 도메인 모델 + 마이그레이션 + 영속화 헬퍼 — Implementer Report

- Task ID: task_7e86d493e09e
- Dispatch ID: ctx_e57292cb6a43
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

P3-1 스펙(`.orca/tmp/spec-p3-domain.md`)대로 Phase 3 분석 도메인의 영속화 기반을 구현했다: `AnalysisRun` + `RepositoryFact` 모델(DATA_MODEL §2 필드 그대로), 상수 9-category/availability/source_type/status 부분집합/버전 상수 + fast-fail 검증 헬퍼, 손글씨 마이그레이션 1건(`2fa00e246106`, head `28f5a548b0c3` 이후 — `analysis_runs` + `repository_facts` + FK + unique `(analysis_run_id, category, fact_key)`), application 계층 영속화 헬퍼 3종(`create_analysis_run` / `finish_analysis_run` / `upsert_fact` — per-call commit, P1-1 관행 미러), 모델·영속화 단위 테스트 21건. 커맨드 계약 5종 전부 exit 0 실측(§Verification).

진행 중 Coordinator ruling 1건 수신·반영: `AnalysisRun.commit_sha` **nullable**(String 40, None 허용) — 스펙 필드 목록의 non-nullable 표기와 §7.4 결정 5/6/9 파이프라인 시맨틱(런 생성이 git 이력 수집보다 선행, no-clone FAILED 경로는 HEAD sha가 영구 부재) 간 모순을 `ask`로 보고했고, Coordinator ruling로 nullable이 확정됨(7.4 결정 11 기록은 Coordinator 수행 — `docs/**`는 무접촉이라 본 워커는 미수정). ruling이 지정한 decision-9 실패 형태 테스트(status FAILED + error_summary + commit_sha None)를 포함했다.

병행 P3-2 워커와 동일 체크아웃 공유(파일 트리 분리). 검증 중 관측한 일시적 발견 중 P3-2 기여분 3건(ruff: `app/infrastructure/analyzers/__init__.py` I001, `tests/test_file_scanner.py` PLW1510; pytest: `tests/test_language_detection.py` 실패 1건)은 무접촉 경로라 미개입 — 내 파일의 SIM117 1건은 수정했고, P3-2분은 이후 자체가 수정해 최종 전역 실행은 모두 green이다.

## Files

- `backend/app/domain/analysis/__init__.py`: 신규 — 패키지 export(모델 + 상수 + 검증 헬퍼), repositories 패키지 관행 미러
- `backend/app/domain/analysis/models.py`: 신규 — `AnalysisRun`/`RepositoryFact` 모델, 상수(`FACT_CATEGORIES` 9종, `RUN_STATUSES` 5종 부분집합, `TERMINAL_RUN_STATUSES`, `FACT_AVAILABILITY`, `FACT_SOURCE_TYPES`, `ANALYZER_VERSION="1.0.0"`, `EVALUATION_SCHEMA_VERSION="1"`), 검증 헬퍼 3종(ValueError fast-fail), unique 제약 `uq_repository_facts_run_category_key`
- `backend/alembic/versions/2fa00e246106_create_analysis_tables.py`: 신규 — `analysis_runs` + `repository_facts` 테이블(FK `repositories.id` / `analysis_runs.id`, unique 제약), `down_revision="28f5a548b0c3"`, 손글씨 현대 스타일(P1-1 관행), downgrade 역순 드롭 검증 완료
- `backend/alembic/env.py`: 수정(+3/−2) — analysis 모델 registration import 1줄 + 주석 갱신. **소유 경로 목록 밖 변경(문서화된 편차)**: 스펙은 base.py에서의 "analysis metadata 등록"을 허용했으나 base.py→domain 방향 import는 순환 import로 불가능하고, P1-1 선례의 등록 지점이 env.py이며 env.py는 무접촉 목록에 없다. `alembic check`가 "No new upgrade operations detected."로 등록 동작을 증명. Coordinator 이의 시 1줄 되돌리기 가능.
- `backend/app/application/services/analysis_persistence.py`: 신규 — `create_analysis_run` / `finish_analysis_run` / `upsert_fact`, per-call commit, 상수 주입, 검증 fast-fail
- `backend/tests/test_analysis_models.py`: 신규 — 모델 단위 테스트 11건
- `backend/tests/test_analysis_persistence.py`: 신규 — 영속화 단위 테스트 10건
- 무접촉 경로 일체 미수정(`git status`로 소유 범위 확인 — P3-2의 untracked 파일은 병행 작업분, 미개입)
- `.orca/state/reports/task_7e86d493e09e-implementer.md`: 본 보고서

## Verification

| Command/check (cwd `backend/`) | Result | Evidence |
|---|---|---|
| 기준선(변경 전) `pytest -q` | PASS | `193 passed, 1 skipped`(194 collected) — 기존 계약 기준 확인 |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0(pip 업그레이드 notice만 출력) |
| `.venv/Scripts/ruff.exe check .` (최종 전역) | PASS | `All checks passed!` exit 0. 최초 전역 실행은 발견 3건: 내 파일 SIM117 1건(수정) + P3-2 진행 중 파일 2건(analyzers/__init__.py I001, test_file_scanner.py PLW1510 — 무접촉, P3-2가 자체 수정, 이후 전역 green) |
| `.venv/Scripts/ruff.exe format --check .` (최종 전역) | PASS | `55 files already formatted` exit 0(내 파일 6종은 `ruff format`으로 정규화 후 재검증) |
| `.venv/Scripts/python.exe -m pytest tests/test_analysis_models.py tests/test_analysis_persistence.py -q` | PASS | `21 passed`(모델 11 + 영속화 10) |
| 기존 194건 + 신규 21건 subset `pytest -q` | PASS | `214 passed, 1 skipped` — 기존 194건(collect) 전부 유지 통과 |
| `.venv/Scripts/python.exe -m pytest -q` (전역 최종) | PASS | `263 passed, 4 skipped`(P3-2 진행 중 테스트 52건 포함; 진행 중이던 test_language_detection 실패 1건은 P3-2가 수정) |
| `.venv/Scripts/python.exe -m alembic current` (upgrade 전) | PASS | `28f5a548b0c3` |
| `.venv/Scripts/python.exe -m alembic upgrade head` (로컬 실 DB) | PASS | `Running upgrade 28f5a548b0c3 -> 2fa00e246106, create analysis tables` |
| `.venv/Scripts/python.exe -m alembic current` (upgrade 후) | PASS | `2fa00e246106 (head)` |
| `.venv/Scripts/python.exe -m alembic check` (추가 증거) | PASS | `No new upgrade operations detected.` — env.py registration 포함 메타데이터↔DB 일치 |
| 마이그레이션 가역성: `alembic downgrade -1` → `upgrade head` | PASS | downgrade 후 `28f5a548b0c3`, 재upgrade 후 `2fa00e246106 (head)` |
| `git status --short` 소유 범위 | PASS | 내 변경: env.py(M) + 신규 6 파일. P3-2 untracked(analyzers/, filesystem/, 테스트 3건)는 미개입 |
| 시크릿/무관 변경 diff inspect | PASS | env.py diff는 registration import+주석만; 시크릿 없음 |

테스트가 고정하는 주요 동작: 필드/nullability(DATA_MODEL 대조 + ruling 반영 nullable 집합), unique `(run, category, fact_key)` 중복 → IntegrityError 및 서로 다른 run/category에서는 허용, FK 거부(없는 repository_id/run_id → IntegrityError, 테스트 엔진에 `PRAGMA foreign_keys=ON`), status 상수 일관성(CANCELLED 미포함), naive UTC 기본값(started_at/completed_at/collected_at), per-call commit(신선 세션 재조회로 증명), create 기본값/상수 주입, finish 전이 가드(RUNNING 소스 필수, terminal 타깃 필수, 재-finish 거부), upsert created/updated 경로(JSON 왕복, 행 id 보존, collected_at 갱신), 검증 fast-fail(DB touch 이전 — row 0건 증명), **decision-9 실패 형태(commit_sha=None + FAILED + error_summary persist)**.

## Acceptance criteria

- [x] AnalysisRun/RepositoryFact 모델 — DATA_MODEL 필드 그대로, commit_sha nullable은 Coordinator ruling(결정 11 기록 대기)
- [x] 마이그레이션 1건 — head `28f5a548b0c3` 이후, 로컬 DB `upgrade head` + `current` = `2fa00e246106 (head)` 증거 포함(+check, +가역성)
- [x] category 9종/availability/source_type/버전 상수 모듈 export + 검증 헬퍼 fast-fail
- [x] 영속화 헬퍼 3종 — 서명 스펙대로, per-call commit, 상수 주입, 전이 가드
- [x] 테스트 — 모델 단위·영속화 단위·기존 194건 유지·ruff 클린(전역 최종 green)
- [x] 커맨드 계약 5종 전부 exit 0(§Verification 실측)
- [x] 보고서 작성, commit/push 없음(금지 준수)

## Risks and limitations

- **프로덕션 FK 강제 실행 공백**: SQLite는 `PRAGMA foreign_keys` 기본 off이고 `build_engine`(P0-5 인프라, 무접촉)이 설정하지 않는다. 테스트는 엔진별로 PRAGMA을 켜 FK 거부를 검증했으나, 프로덕션 세션에서는 FK 위반이 silently 통과할 수 있다. 후속 인프라 결정 사항으로 기록(빌드 엔진 변경은 소유 범위 밖).
- **env.py registration 편차**: 소유 경로 목록 밖 파일이나 스펙의 "analysis metadata 등록" 허용 의지 + P1-1 선례 + 무접촉 목록 부재에 근거한 최소 변경(1줄). Coordinator 판단 사항 — 미수락 시 해당 import/주석은 1줄 되돌리면 되고, 그 경우 `alembic check`/autogenerate 정합성 과제는 후속 태스크 이월.
- **commit_sha nullable 편차**: ruling 수신·반영 완료. PROJECT_CONTEXT 7.4 결정 11 기록은 Coordinator 수행 대기(docs 무접촉). DATA_MODEL.md 원문은 미수정.
- **공유 워크트리**: 검증 시점의 전역 ruff/pytest 상태가 병행 P3-2 진행분과 상호 의존 — 최종 전역 실행은 green이었으나 settlement 시점 상태는 Coordinator 확인 범위.
- `finish_analysis_run`은 RUNNING 소스만 허용(스펙 "RUNNING 밖에서의 무분별한 전이 금지") — 동기 MVP 흐름에서는 P3-4가 run을 `status="RUNNING"`으로 생성해야 decision-9 즉시 실패 경로가 동작한다(PENDING 생성 후 finish는 ValueError). P3-4 스펙에 반영 필요.

## Remaining work

- Coordinator: PROJECT_CONTEXT 7.4에 결정 11(commit_sha nullable ruling) 기록; env.py 편차 수락/거부 판단.
- P3-3: commit_sha 형식(40 hex) 검증은 git 이력 수집기가 생성하는 지점에서 수행(본 태스크는 pass-through — 스펙 검증 목록에 없음).
- P3-4: 서비스 오케스트레이션이 헬퍼 사용(동기 흐름 = create(status="RUNNING") → 분석 → finish); `error_summary` 존재 여부는 호출자 책임(finish에서 강제하지 않음 — 스펙 미기재).
- 후속 인프라 결정: 프로덕션 FK enforce(PRAGMA) 여부 — `build_engine` 변경 수반.
- 본 태스크의 잔여 작업 없음 — 구현·검증·보고 전부 완료.

## Worker 결정 기록 (스펙 미기재 항목 — smallest reasonable choice, 이의 시 조정 가능)

1. **commit_sha nullable**: Coordinator ruling(2026-12-27) — 스펙 필드 목록(non-nullable 암시) vs 헬퍼 서명(`commit_sha=None` 기본) vs §7.4 결정 5/6/9 파이프라인 모순을 ask로 보고, ruling대로 nullable(String 40). 결정 11로 기록 예정.
2. **env.py registration import**: 스펙 허용 지점은 base.py이나 순환 import로 불가; P1-1 선례(env.py 등록) + 무접촉 목록 외 파일 + `alembic check` 정합성 필요 → 최소 변경(1줄+주석). 편차로 문서화.
3. **`utc_now_naive` cross-domain import**: analysis 모델이 `app.domain.repositories.models.utc_now_naive`를 import(복제하지 않음) — 해당 helper의 docstring이 "the single clock helper"라 선언한 프로젝트 전역 시계의 단일 정의 보존이 우선; 순수 함수 import이므로 결합도는 최소. Shared 모듈로의 추후 추출은 무접촉 경로를 건드려 보류.
4. **finish 전이 가드**: 소스 `RUNNING` 필수 + 타깃 `TERMINAL_RUN_STATUSES`(SUCCEEDED/PARTIALLY_SUCCEEDED/FAILED) 필수, 위반 ValueError fast-fail. 스펙 문구("RUNNING 밖에서의 무분별한 전이 금지, 실수는 테스트가 잡음")의 직접 해석; PENDING 생성 run은 동기 흐름에서 status="RUNNING"로 생성하는 P3-4 쪽 계약이다.
5. **create의 status 검증**: `RUN_STATUSES` 부분집합 밖 → ValueError(fast-fail 연장 — "앱 레이어 상수로만, 관대한 스키마" 규율; 스펙 검증 목록에 명시되진 않으나 create/finish 시맨틱에 불가결). CANCELLED도 거부(MVP 미사용).
6. **upsert_fact 반환**: `"created"|"updated"` 2값만(스펙 서명) — repository upsert의 `"unchanged"` 없음: 같은 run 내 재수집은 항상 collected_at 갱신.
7. **미지정 문자열 길이**: 스펙이 고정한 길이(commit_sha 40, category 32, fact_key 128, availability 16, source_type 32)는 그대로; 미지정(status 32, analyzer_version 32, prompt_version 64, evaluation_schema_version 32, model_identifier 255)은 P1-1 "generous bounds" 관행(SQLite는 VARCHAR 길이 미강제).
8. **CHECK 제약 부재**: 스펙대로 스키마는 관대한 — enum 규율은 앱 레이어 상수+검증으로만.
9. **commit_sha pass-through**: 형식(40 hex) 검증을 헬퍼에 넣지 않음 — 스펙 fast-fail 목록에 없고, 값 생성자(P3-3 git 이력 수집)의 책임.
10. **FK 검증은 DB 레벨**: 헬퍼에 run 존재성 사전 검사를 넣지 않음(스펙 미기재) — 테스트는 PRAGMA ON으로 FK 거부(IntegrityError)를 고정.
11. **테스트 FK PRAGMA**: 테스트 엔진별로 `event.listen(..., "connect")` + `PRAGMA foreign_keys=ON`(스펙 "SQLite FK 제약 설정 확인" 지시) — 프로덕션 엔진 설정은 무접촉이라 한계로 기록.