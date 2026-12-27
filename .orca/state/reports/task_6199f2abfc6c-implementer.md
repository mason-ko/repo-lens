# Phase 4-1: Evidence 도메인 모델 + 마이그레이션 + 영속화 헬퍼 (backend) — Implementer Report

- Task ID: task_6199f2abfc6c
- Dispatch ID: ctx_308f87201e05
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

P4-1 스펙대로 Evidence 영속화 기반을 구현했다: `Evidence` 모델(DATA_MODEL §2 :72-83 필드 그대로 — **12종**, 태스크 텍스트의 "13종"과 불일치는 아래 Worker 결정 1), 상수 `EVIDENCE_SOURCE_TYPES`(5종)/`EVIDENCE_VALIDITY_STATUSES`(3종)/`EVIDENCE_EXCERPT_MAX_BYTES=2048` + fast-fail 검증 헬퍼(category는 analysis의 `validate_category` 재사용), 손글씨 마이그레이션 1건(`ad7dcf45b38f`, head `2fa00e246106` 이후 — `evidence` 테이블 + FK 2종 + index `(analysis_run_id, category)`), application 계층 영속화 헬퍼 4종(`issue_evidence` / `set_validity_status` / `get_evidence` / `list_evidence` — per-call commit, P3-1 관행 미러), env.py registration import 1줄(P3-1 선례), 모델·영속화 단위 테스트 22건. 커맨드 계약 5종 전부 exit 0 실측(§Verification), 마이그레이션 round trip(upgrade→check→downgrade -1→upgrade) 실측 완료.

issuer/서비스/API는 범위 밖(§7.5 결정 11: P4-1 단독 wave) — 본 태스크는 모델·제약·헬퍼·테스트만 다뤘다.

## Files

- `backend/app/domain/evidence/__init__.py`: 신규 — 패키지 export(모델 + 상수 + 검증 헬퍼 5종), analysis/repositories 패키지 관행 미러
- `backend/app/domain/evidence/models.py`: 신규 — `Evidence` 모델(12 필드), 상수 3종(`EVIDENCE_SOURCE_TYPES`, `EVIDENCE_VALIDITY_STATUSES`, `EVIDENCE_EXCERPT_MAX_BYTES`), 검증 헬퍼 4종(`validate_source_type`, `validate_validity_status`, `validate_excerpt`, `validate_locator` — ValueError fast-fail), `validate_category` 재수출(analysis import, 복사 아님), FK 2종 + index `ix_evidence_analysis_run_id_category`, unique 제약 없음(append-only)
- `backend/alembic/versions/ad7dcf45b38f_create_evidence_table.py`: 신규 — `evidence` 테이블(12 컬럼 + FK 2종 + lookup index), `down_revision="2fa00e246106"`, 손글씨 현대 스타일(P3-1 관행), downgrade 드롭 검증 완료(round trip)
- `backend/alembic/env.py`: 수정(+4/−2) — evidence registration import 1줄 + 주석 갱신. P3-1 선례 수락 동일 지점(순환 import로 base.py 등록 불가). `alembic check`가 "No new upgrade operations detected."로 등록 동작 증명
- `backend/app/application/services/evidence_persistence.py`: 신규 — `issue_evidence`(서버 UUID4 발급, 결정 2 일관성 가드, 상수/excerpt/locator/observation fast-fail), `set_validity_status`(결정 7 lifecycle), `get_evidence`, `list_evidence`(run 스코프 필수 + 필터 + `(collected_at, id)` 결정론적 정렬), per-call commit
- `backend/tests/test_evidence_models.py`: 신규 — 모델 단위 테스트 11건
- `backend/tests/test_evidence_persistence.py`: 신규 — 영속화 단위 테스트 11건
- 무접촉 경로 일체 미수정(`git status`로 소유 범위 확인 — `app/domain/{repositories,analysis}/**`(소비만), `app/infrastructure/**`, `app/api/**`, `app/main.py`, `app/core/**`, 기존 services 3종, `frontend/**`, `docs/**`, `.env*`, 기존 테스트 파일 무접촉 유지)
- `.orca/state/reports/task_6199f2abfc6c-implementer.md`: 본 보고서

## Verification

| Command/check (cwd `backend/`) | Result | Evidence |
|---|---|---|
| 기준선(변경 전) `pytest -q` | PASS | `409 passed, 4 skipped, 1 warning in 15.34s` — 태스크 기준(409+4) 그대로 확인 |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0(pip 업그레이드 notice만 출력) |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` exit 0(명시 재확인). 최초 전역 실행은 발견 3건: TRY004 2건(`validate_locator` — 태스크 계약 ValueError 고정이라 정당한 편차로 noqa 기록, Worker 결정 10) + I001 1건(테스트 import 정렬, `--fix` 자동 수정) |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `76 files already formatted` exit 0(명시 재확인). 신규 파일은 먼저 `ruff format`으로 정규화(P3-1 관행) 후 재검증 |
| `.venv/Scripts/python.exe -m pytest tests/test_evidence_models.py tests/test_evidence_persistence.py -q` | PASS | `22 passed`(모델 11 + 영속화 11). 최초 실행은 9 failed — fixture의 detach된 `AnalysisRun` 속성 접근(`DetachedInstanceError`); fixture가 commit 후 `session.refresh(run)`으로 수정 후 전건 통과 |
| `.venv/Scripts/python.exe -m pytest -q` (전역 최종) | PASS | `431 passed, 4 skipped, 1 warning in 16.37s`, exit 0(명시 재확인) — 기존 409+4 전부 유지 + 신규 22 |
| `.venv/Scripts/python.exe -m alembic upgrade head` (로컬 실 DB) | PASS | `Running upgrade 2fa00e246106 -> ad7dcf45b38f, create evidence table` |
| `.venv/Scripts/python.exe -m alembic current` (upgrade 후) | PASS | `ad7dcf45b38f (head)` — 신규 head 확인 |
| `.venv/Scripts/python.exe -m alembic check` (추가 증거) | PASS | `No new upgrade operations detected.` — env.py registration 포함 메타데이터↔DB 일치(JSON locator 컬럼·index 이름 포함) |
| 마이그레이션 가역성: `alembic downgrade -1` → `upgrade head` | PASS | downgrade 후 `2fa00e246106`, 재upgrade 후 `ad7dcf45b38f (head)` — round trip 실측. 드롭된 `evidence` 테이블은 이번 세션에 생성된 비어 있는 테이블뿐(사용자 데이터 무손실) |
| `git status --short` 소유 범위 | PASS | 내 변경: env.py(M) + 신규 5 파일/디렉터리. 무접촉 경로 0건 |
| 시크릿/무관 변경 diff inspect | PASS | env.py diff는 registration import+주석만; 시크릿 없음 |

테스트가 고정하는 주요 동작: 필드/nullability(DATA_MODEL 대조 — nullable 4종: source_path/locator_json/excerpt/content_hash), 상수 일관성(5종/3종/2048 고정), excerpt 바이트 상한 fast-fail(문자 아님 — "가"×683=2049바이트 거부), category 검증 헬퍼 재사용(analysis `validate_category`와 동일 객체 + 9종 부분집합), FK 2종/index 존재, append-only(unique 부재 — 동일 (run, category) 중복 행 허용), naive UTC `collected_at` 기본값, JSON locator 왕복, **서버 UUID4 발급(2건 발급 ID 상이 + version 4, 결정 4)**, **일관성 가드(repository_id 불일치 → ValueError + row 0건, DB touch 이전, :85)**, run 부재 FK 거부(PRAGMA ON — IntegrityError), locator 형식 검증(line_start>line_end/부분 범위/0-based/bool/비정수/비직렬화/비-dict 거부 + 유효 형태 허용), observation 빈 문자열 거부, excerpt 초과 거부, set_validity_status 3종 전이 lifecycle + 부분집합 밖/미존재 ID 거부, get_evidence 조회, list_evidence run 스코프 방어(인자 누락/None → ValueError — TypeError 아님) + category/source_type 필터 + `(collected_at, id)` 결정론적 정렬(tie-break 포함) + limit/offset 통과, per-call commit(신선 세션 재조회), validity 기본값 VALID.

## Acceptance criteria

- [x] `domain/evidence` 모델 + 상수 + 검증 헬퍼 — DATA_MODEL :72-83 필드 그대로(12종 — 결정 1 참조), 일관성 규칙은 FK+헬퍼 가드로 분리(결정 2), unique 없음 + index (analysis_run_id, category)
- [x] 마이그레이션 1건 — head `2fa00e246106` 이후, 로컬 실 DB `upgrade head` + `current` = `ad7dcf45b38f (head)` 증거 포함(+check, +round trip)
- [x] 영속화 헬퍼 4종 — 서명 스펙대로(`issue_evidence`/`set_validity_status`/`get_evidence`/`list_evidence`), 서버 UUID4 발급(결정 4), 일관성 가드 fast-fail(결정 2/:85), per-call commit(P3-1 관행)
- [x] 테스트 — 모델 단위 11 + 영속화 단위 11, 기존 409+4 유지(전역 431 passed + 4 skipped), ruff check/format 클린
- [x] 커맨드 계약 5종 전부 exit 0(§Verification 실측 — pytest/ruff exit code 명시 재확인 포함)
- [x] 보고서 작성, commit/push 없음(금지 준수)

## Risks and limitations

- **프로덕션 FK 강제 실행 공백(계승)**: SQLite는 `PRAGMA foreign_keys` 기본 off이고 `build_engine`(P0-5 인프라, 무접촉)이 설정하지 않는다. 테스트는 엔진별로 PRAGMA을 켜 FK 거부를 검증했으나, 프로덕션 세션에서는 FK 위반이 silently 통과할 수 있다 — P3-1 보고서와 동일한 한계 기록, 후속 인프라 결정 사항.
- **"13종" 표기 불일치(결정 1)**: 태스크 텍스트는 13종이라 했으나 DATA_MODEL :72-83과 §7.5 결정 2 열거 모두 12 필드. DATA_MODEL 원문 그대로(12) 구현 — 13번째 필드는 어느 문서에도 존재하지 않는다. Coordinator가 13번째 필드를 의도한 것이라면 스키마 변경(신규 마이그레이션 또는 현행 수정)이 필요하므로 판단 요구.
- **locator 계약 해석(결정 3)**: 스펙 문구가 두 가지로 읽힐 수 있어 DATA_MODEL :78("JSON path 등") 양립 해석을 선택·기록. 이의 시 `validate_locator` 1개 함수 수정으로 조정 가능.
- **observation 컬럼 타입(결정 2)**: 태스크는 "String"이나 길이 미지정 — Text 선택(근거 기록). 이의 시 String(n)으로 1줄 변경.
- **env.py registration**: 소유 경로 목록 내이나 변경 자체가 스펙이 허용한 편차 지점(P3-1 선례) — import 1줄+주석, `alembic check`로 증명.
- **TRY004 noqa 2건**: ruff 기본 규칙이 타입 위반에 TypeError를 권하나 태스크 계약은 ValueError fast-fail 고정(테스트가 ValueError 단정) — 정당한 편차로 noqa 기록(프로젝트 manual cleanup 관행 유지, 규칙셋 변경 없음).

## Remaining work

- Coordinator: 결정 1(12 vs 13 필드) 확인; 결정 2/3/10(recorded deviations) 수락/조율 판단.
- P4-2(issuers): `source_path` 상대 POSIX 규율 + 워크스페이스 경계 검증(결정 6, `resolve_repo_path` 소비), `content_hash` sha256 계산(결정 7), 발췌 절단 정책(초과 시 — 본 레이어는 fast-fail만, 절단 mark 정책은 issuer 소유), `EVIDENCE_MAX_PER_RUN=500` cap(결정 9), `run_analysis` 통합(결정 5 — `analysis_orchestration.py` 수정은 그 태스크 소유).
- P4-3(Evidence Service): validate API의 unknown ID → 404 매핑(`set_validity_status` ValueError 소비), lookup API의 요청 입력 검증(`list_evidence` 필터/pagination은 pass-through — API 레이어 책임), `list_evidence`의 SQLite `LIMIT` 음수 semantics 주의(request validation에서 차단).
- 후속 인프라 결정: 프로덕션 FK enforce(PRAGMA) 여부 — `build_engine` 변경 수반(P3-1 이월 그대로).
- 본 태스크의 잔여 작업 없음 — 구현·검증·보고 전부 완료.

## Worker 결정 기록 (스펙 미기재/모호 항목 — smallest reasonable choice, 이의 시 Coordinator 조정)

1. **필드 수 12 vs 13**: 태스크 텍스트("13종") vs DATA_MODEL :72-83 열거(12 필드) + §7.5 결정 2 열거(동일 12 필드). 소스 오브 트루스(DATA_MODEL) 열거를 그대로 구현 — "그대로"가 실질 지시이고, 13번째 필드는 어디에도 문서화되지 않았으며 임의 발명은 금지(AGENTS.md). :71-83이 "필드:" 헤더(:71) 포함 13줄이라 오기산으로 추정. 보고서 최상위로 flag — Coordinator 확인 필요.
2. **observation → Text**: 태스크는 "String"이나 길이를 고정하지 않음. 자유 서술 필드의 프로젝트 선례(`Repository.description`, `AnalysisRun.error_summary`)가 Text이고, 임의 String(n) 한계 발명은 자의적. SQLite는 양쪽 미강제라 기능 차이 없음 — 이의 시 String(n) 1줄 변경.
3. **locator 계약 해석**: "dict면 line_start <= line_end(정수, 1-based) 외 형식 거부 — JSON 직렬화 가능 구조만"의 모호한 점에 대해: None 또는 JSON-직렬화 가능 dict 허용; line-range 키 보유 dict는 양 키 필수 + 정수(bool 거부) + >=1(1-based) + start<=end; line-range 키 없는 dict는 일반 JSON 구조로 허용(DATA_MODEL :78 "JSON path 등" 양립 — 결정 8의 정렬 규칙은 line-range locator를 직접 대상으로 함); 비-dict는 거부("외 형식 거부"의 문서화된 locator 형태 = JSON object). 고정 테스트(line_start>line_end 거부)는 모두 충족. 이의 시 1개 함수 수정.
4. **observation 빈 문자열 거부 위치**: 모델 필드 계약("필수, 빈 문자열 거부")이 태스크의 영속화 검증 목록에 없으나 필드 계약은 강제 지점 필요 — `issue_evidence`(유일한 발급 경로)에서 강제, 공백만 있는 문자열도 빈 것으로 간주(strip).
5. **list_evidence의 analysis_run_id**: 태스크가 "누락 → ValueError"를 고정 — Python 필수 keyword는 누락 시 TypeError이므로 파라미터를 `None` 기본 + None 가드로 구현(고정 동작 그대로 충족). 필터(category/source_type)와 offset/limit은 pass-through(조회 필터 상수 검증 없음 — 미일치 값은 매칭 0건; 요청 입력 검증은 P4-3 API 책임).
6. **set_validity_status 미존재 ID → ValueError**: 서명이 `-> Evidence`(None 아님)이므로 fast-fail ValueError; P4-3가 404로 매핑(결정 4/10). 3종 간 전이무제약(결정 7 — STALE/UNAVAILABLE 재검증 가능, 동일 상태 재설정 포함).
7. **source_path/content_hash pass-through**: 상대 POSIX 규율·워크스페이스 경계(결정 6)와 sha256 계산(결정 7)은 값을 생성하는 P4-2 issuer 책임 — P3-1 commit_sha pass-through 선례(검증 목록에 없음).
8. **CHECK/server_default 부재**: P3-1 관행(관대한 스키마 — enum 규율은 앱 레이어 상수+검증만). `validity_status` 기본 VALID와 `collected_at` 기본은 Python-side default(마이그레이션에 server_default 없음 — 메타데이터↔DB 정합, `alembic check` 통과로 증명). 모든 쓰기는 ORM 경유.
9. **index 이름**: `ix_evidence_analysis_run_id_category`(autogenerate 스타일, 명시 이름 — alembic check 정합 필요). unique 제약 없음(DATA_MODEL 미기재 — append-only).
10. **TRY004 noqa 2건**: `validate_locator`의 isinstance 후 ValueError raise 2곳 — ruff TRY004는 TypeError 권장하나 태스크 계약은 ValueError fast-fail 고정(테스트가 ValueError 단정, TypeError는 ValueError 하위 아님). 정당한 편차로 noqa+근거 기록; ruff 기본 규칙셋 자체는 변경 없음(P0-6 결정 유지).
11. **validate_category 재수출**: evidence 패키지가 analysis의 `validate_category`를 import해 재수출(복사 아님 — 테스트가 동일 객체 identity 고정). category 어휘는 fact↔evidence 단일 집합(결정 3). cross-domain import는 P3-1 결정 3 선례 준용.
12. **FK 검증은 DB 레벨**: 헬퍼에 run/repository 존재성 사전 검사 없음(P3-1 관행) — 테스트는 PRAGMA ON으로 FK 거부(IntegrityError)를 고정. 일관성 가드(:85)는 도메인 규칙이므로 헬퍼 책임(스펙 명시).