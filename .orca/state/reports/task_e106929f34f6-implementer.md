# Phase 4-3: Evidence Service — 유효성 재검사 + 조회 API (backend) — Implementer Report

- Task ID: task_e106929f34f6
- Dispatch ID: ctx_5e7256f29df8
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

P4-3 스펙대로 Evidence **조회 API**(`GET /analysis-runs/{run_id}/evidence`)와 **유효성 검사 API**(`POST /evidence/{evidence_id}/validate`)를 구현했다 — DEVELOPMENT_PLAN Phase 4 작업 7·8, §7.5 결정 7/10. 분석 트리거 API는 계속 이월(§7.4 결정 1 — Phase 7). **발급 로직은 범위 밖**(P4-2 병행) — 본 태스크의 테스트는 P4-1 영속화 헬퍼(`issue_evidence`)와 직접 모델 생성으로 만든 Evidence를 소비한다(§7.5 결정 11).

레이어 3종 + 라우터 등록: application 계층 `evidence_service.py`(lookup + 재검사 로직 소유 — 결정 7 lifecycle, per-source-type 규칙, 결정론적 실패 매핑), API 계층 `routes/evidence.py`(opaque id passthrough → 404, pydantic 입력 검증 → 422) + `schemas/evidence.py`(12필드 `EvidenceOut` + envelope + validate 응답, 도메인 상수 Literal 미러), `main.py` 라우터 등록(import 1줄 + include_router 1줄 — P1/P2 관행). 테스트 33건(lookup 11 + validate 22 — parametrize 포함).

커맨드 계약 4종 전부 exit 0 실측(§Verification). **공유 체크아웃 병행 고지**: 세션 중 P4-2 워커가 `analysis_orchestration.py`(수정)·`evidence_issuance.py`·`test_evidence_issuance.py`(신규)를 동시 편집했고, 내 실행 도중 그 파일의 진행 중 테스트 2건이 일시 실패한 것을 관측했다(내 변경과 무관, 내 owned path 밖). P4-2 완료 시점에 해소되어 최종 전역 스위트는 그린(482 passed + 4 skipped, exit 0). 내 소유 범위(기존 431+4 + 신규 33)는 내내 green — P4-2 파일을 제외한 scoped 실행 464 passed + 4 skipped, exit 0.

## Files

- `backend/app/application/services/evidence_service.py`: 신규 — `lookup_run_evidence`(run 스코프 필수, 미존재/ malformed run_id → `None` → 라우터 404; 필터/페이지네이션은 P4-1 `list_evidence` pass-through; `count` = 페이지네이션 이전 매칭 총수) + `validate_evidence`(결정 7 lifecycle 재검사, 결정 10 write — `validity_status` 전이만) + 재검사 헬퍼(`_recheck_file_like`/`_recheck_git_history`/`_resolve_evidence_repo_path`/`_resolve_source_target`) + 고정 reason 어휘 상수 + `EvidenceLookupResult`/`EvidenceValidateResult` dataclass. per-call commit(P4-1 관행).
- `backend/app/api/routes/evidence.py`: 신규 — `GET /analysis-runs/{run_id}/evidence` + `POST /evidence/{evidence_id}/validate`. opaque `str` path 파라미터(형식 강제 없음 — 404가 방어), pydantic 입력 검증(`category`/`source_type` Literal 부분집합, `offset>=0`, `limit` 1..200 — outside → 422), Annotated 쿼리 alias(B008-clean, `SessionDep` 관행 미러), 고정 404 메시지.
- `backend/app/api/schemas/evidence.py`: 신규 — `EvidenceOut`(DATA_MODEL :72-83 12필드 그대로; id 3종 opaque `str`, `source_type`/`validity_status`/요청 `category`는 도메인 상수 Literal 미러), `EvidenceListResponse`(`{items, count}` — P1 envelope 미러), `EvidenceValidateResponse`(`{evidence_id, validity_status, reason}`).
- `backend/app/main.py`: 수정(+2/−1) — `from app.api.routes import evidence, health, repositories`(import 줄) + `app.include_router(evidence.router)`(1줄). P1/P2 관행.
- `backend/tests/test_evidence_api.py`: 신규 — 테스트 33건(lookup 11 + validate 22).
- 무접촉 경로 일체 미수정: `app/domain/**`, `app/infrastructure/**`, `app/application/services/{evidence_persistence, analysis_orchestration, evidence_issuance*, repository_clone, analysis_persistence}.py`, `app/api/routes/repositories.py`, `frontend/**`, `docs/**`, `.env*`, 기존 테스트 파일 — 전부 소비만(import/읽기). `git status`로 소유 범위 확인(아래 §Verification).
- `.orca/state/reports/task_e106929f34f6-implementer.md`: 본 보고서.

## Verification

| Command/check (cwd `backend/`) | Result | Evidence |
|---|---|---|
| 기준선(변경 전) `pytest -q` | PASS | `431 passed, 4 skipped, 1 warning` — 태스크 기준(431+4) 그대로 확인 |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0(`Successfully installed repolens-backend-0.1.0`) |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` exit 0(전역 — P4-2 신규 파일 포함). 최초 실행 발견: B008 2건(쿼리 파라미터 default의 `Query()` 호출 — Annotated alias로 수정) + I001/F841/RUF059(테스트 import 정렬·미사용 변수 — 수정) |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `82 files already formatted` exit 0(전역). 신규 파일은 `ruff format`으로 정규화 후 재검증 |
| `.venv/Scripts/python.exe -m pytest tests/test_evidence_api.py -q` | PASS | `33 passed`(lookup 11 + validate 22) |
| scoped `pytest -q --ignore=tests/test_evidence_issuance.py` | PASS | `464 passed, 4 skipped` exit 0 — 기존 431+4 전부 유지 + 신규 33(병행 P4-2 진행 중 파일 제외) |
| `.venv/Scripts/python.exe -m pytest -q` (전역 최종) | PASS | `482 passed, 4 skipped, 1 warning` exit 0(명시 재확인) — 기존 431+4 + 신규 33 + P4-2 issuance 18(최종 실행 시점 green) |
| `git status --short` 소유 범위 | PASS | 내 변경: `main.py`(M, +2/−1) + 신규 4 파일(evidence_service/routes/schemas/test). 무접촉 경로 0건 수정. 병행 P4-2 변경(`analysis_orchestration.py` M +19/−5, `evidence_issuance.py`·`test_evidence_issuance.py` 신규)는 내 편집 아님 — 무접촉 유지 |
| 시크릿/무관 변경 diff inspect | PASS | `main.py` diff는 import 1줄 + include_router 1줄만; 시크릿 없음 |

**병행 P4-2 일시 실패 관측(정직 기록)**: 내 실행 중 전역 스위트가 `2 failed, 480 passed`(한 시점)로 나온 적이 있다 — 실패 2건은 모두 병행 P4-2 워커의 진행 중 파일 `tests/test_evidence_issuance.py` 내부였다(`test_dependencies_merge_avoids_duplicate_rows`의 `DetachedInstanceError` — 그 테스트 헬퍼의 세션/detach 버그, `test_evidence_issuance.py:865`; `test_git_observation_vocabulary_pinned` — vocabulary 고정). 두 건 모두 내 모듈(`evidence_service`/`routes`/`schemas`)과 무관하고 내 owned path 밖이다. P4-2 워커가 편집을 완료한 후(내 최종 실행) 해소되어 전역 스위트가 그린. 내 변경이 기존 테스트를 깨뜨린 바 없음(scoped 464+4 exit 0로 증명).

테스트가 고정하는 주요 동작:

- **Lookup**: envelope 스키마 고정(`{items, count}` + `EvidenceOut` 12필드 집합 + 타입 — opaque string id uuid-form, locator JSON 왕복, ISO8601 timestamp, null flows as null), run 스코프(:127 — 타 run Evidence 미노출 + `analysis_run_id` 단정), 404(미존재 run / malformed run id — 422 아님), 필터(category/source_type 단일·결합·무매칭 빈 페이지), 422(부분집합 밖 필터 / limit 0·음수·상한초과 / offset 음수; 경계값 1·200 허용), 결정론적 정렬 통과(`(collected_at, id)` + id tie-break, offset/limit 페이지네이션, `count`=페이지네이션 이전 총수).
- **Validate**: FILE 일치(→VALID 유지) / 파일 변경(→STALE) / 파일 소실(→UNAVAILABLE) / 재복원(→VALID — UNAVAILABLE 재검증 가능) / MANIFEST 동일 규칙 / `content_hash` 부재 발급(상태 유지 + 사유) / `source_path` 부재(상태 유지 + 사유) / unsafe source_path(`../outside.py`, `/etc/passwd`, `src/../../outside.py`, `C:/evil.py` — 상태 유지 + 사유, 워크스페이스 밖 읽기 없음) / repo 워크스페이스 부재(→UNAVAILABLE).
- **GIT_HISTORY(옵션 (a) 고정)**: 명령 계약(`cat-file -e <sha>` + cwd=경계검증 repo path + 명시 timeout — fake runner로 단정)·존재(→VALID) / 소실(비0 exit →UNAVAILABLE) / sha 부재· malformed(locator 없음/문자열 아님/40-hex 아님 → 상태 유지 + 사유, git 미호출) / repo 부재(→UNAVAILABLE, git 미호출) / runner 실패(`GitNotFoundError`·timeout → 상태 유지 + 사유) / **실제 로컬 git 저장소 end-to-end**(head sha →VALID, 무작위 40-hex →UNAVAILABLE — 네트워크·토큰·저장소 코드 실행 없음, P3-3/P3-4 관행).
- **GITHUB_METADATA·STATIC_ANALYSIS**: 독립 소스 파일 없음 → 행 존재 재확인 후 상태 유지 + not-subject 사유(parametrize 2건).
- **404/전이/격리/결정론**: 미존재 id·malformed id → 404(422 아님), 전이 무제약(동일 상태 재설정 VALID→VALID·STALE→STALE 무에러), 격리(한 Evidence 검사가 형제 행·타 run 무영향 — DB 상태 단정), 예외 시 500 아닌 결정론적 오류(RuntimeError 주입 → 200 + 상태 유지 + unexpected 사유, DB 불변).
- **schema drift pin**: API schema Literal 3종 == 도메인 상수(`EVIDENCE_SOURCE_TYPES`/`EVIDENCE_VALIDITY_STATUSES`/`FACT_CATEGORIES`) 집합 동일.

## Design contract adherence

- **조회 API(결정 10)**: run 스코프 필수(:127 API 레벨 방어 — 미존재 run_id 404), `category`/`source_type` 필터(상수 부분집합 밖 422), `offset>=0`/`limit` 1..200(밖이면 422 — SQLite LIMIT 음수 semantics request validation에서 차단, P4-1 계승), 항목당 Evidence 12필드 직렬화(id opaque 문자열 — 결정 4).
- **유효성 검사 API(결정 7/10)**: 미존재 id 404(P4-1 계승 — `set_validity_status` 미존재 실패를 service `None`으로 표출 → 라우터 404). FILE/MANIFEST 재읽기+sha256 비교(일치 VALID/불일치 STALE/소실·읽기불가 UNAVAILABLE; 해시·경로 부재 시 상태 유지 + 사유 — 지어낸 판정 금지). GIT_HISTORY는 옵션 (a). GITHUB_METADATA/STATIC_ANALYSIS 재검사 대상 아님(상태 유지 + 사유). write는 `validity_status` 전이만(결정 10 — GitHub 쓰기 금지, Evidence 내용 불변). 전이 무제약(결정 7 — 동일 상태 재설정 포함).
- **보안 규율(AGENTS.md safety)**: 토큰/authorization 미로깅, 저장소 내용 로깅 금지(log는 id/status만 — unexpected 오류도 id+status만, exc_info 미사용). git 재검사는 읽기 전용 명령만(`cat-file -e`, argument array, `shell=False`), 저장소 코드 실행 0, 네트워크 0(로컬 파일 + 로컬 git만). 입력 검증: run_id/evidence_id opaque passthrough(404 방어), 필터/페이지네이션 422 검증. source_path 경계: 상대 POSIX 강제 + `resolve_repo_path`(repo root) + realpath containment(source_path join) + symlink escape 거부.

## Acceptance criteria

- [x] 조회 API — run 스코프 필수(:127), 404(미존재 run), 필터(category/source_type), 422(부분집합 밖/limit 경계/offset 음수), 결정론적 정렬 통과, envelope 스키마 고정
- [x] 유효성 검사 API — 404(미존재 id), 재검사 lifecycle(FILE/MANIFEST 해시 비교, GIT_HISTORY 옵션 (a), GITHUB_METADATA/STATIC_ANALYSIS 상태 유지), write는 validity_status 전이만, 전이 무제약
- [x] 재검사 로직 `evidence_service.py` 소유(결정 7), P2 `resolve_repo_path` 소비(경계 검증), 읽기 전용 git만
- [x] 테스트 33건 — 조회 11 + 검사 22(위 §Verification 고정 목록), 기존 431+4 유지(scoped 464+4 exit 0), ruff check/format 클린(전역)
- [x] 커맨드 계약 4종 전부 exit 0(§Verification 실측 — pip/ruff check/ruff format/pytest; 전역 pytest 최종 482+4 exit 0)
- [x] 보고서 작성, commit/push 없음(금지 준수), worker_done 정확히 1회

## Risks and limitations

- **공유 체크아웃 병행(P4-2)**: 세션 중 P4-2 워커의 진행 중 파일에서 일시 실패 2건을 관측했다(§Verification — 내 변경과 무관, 내 owned path 밖). 최종 전역 스위트는 그린이나, P4-2가 이후 재편집 시 스위트가 다시 실패할 수 있음 — 통합 게이트(P4-4/P4-6)의 조정 사항. 내 owned 범위는 내내 green.
- **GIT_HISTORY sha locator 관례(조정 지점)**: 재검사는 `locator_json["commit_sha"]`(40-hex)에서 sha를 읽는다. P4-2 issuer가 sha를 여기에 기록하지 않으면(예: observation 텍스트만) 재검사는 "no valid commit sha recorded"로 상태 유지한다. **Coordinator가 P4-2와 정합 확인 요구** — GIT_HISTORY Evidence 발급 시 `locator_json={"commit_sha": "<40-hex>"}` 기록.
- **content_hash 재읽기에 크기 상한 없음**: 검증은 발급 시 전체 파일 sha256과 비교하므로 capped read는 잘못된 해시(거짓 STALE)를 만든다 — 전체 읽기가 정확상 필수. 거대 파일은 validate 요청을 지연시킬 수 있다(MVP 로컬 API, 단일 사용자). 기록된 리스크.
- **프로덕션 FK 강제 실행 공백(계승)**: SQLite `PRAGMA foreign_keys` 기본 off, `build_engine` 미설정(P0-5 인프라, 무접촉) — P3-1/P4-1과 동일한 한계, 후속 인프라 결정 사항. 본 태스크는 FK 위반을 테스트하지 않는다(API 계층).
- **opaque id → 404(422 아님)**: malformed run_id/evidence_id는 형식 강제가 아닌 404로 처리된다(결정 4 — "형식 강제 없음, 404가 방어"). 의도된 동작이나, 클라이언트가 형식 오류를 404로 관찰할 수 있다.
- **`count` semantics**: envelope `count`는 페이지네이션 이전 매칭 총수다(P1 `{items, count}` 형식 미러, 페이지네이션에 대해 semantics 적용 — Worker 결정 1). `len(items) <= limit`.

## Remaining work

- Coordinator: **GIT_HISTORY sha locator 관례를 P4-2 issuer와 정합 확인**(`locator_json.commit_sha`) — 위 조정 지점. Worker 결정 1(count semantics)/3(id typing)/9(Annotated 쿼리) 수락/조율 판단.
- P4-4(completion-criterion validation): coverage + run isolation + rejection tests(통합 레벨 — 본 태스크의 단위/API 테스트 위에).
- P4-5(docs), P4-6(QA gate).
- 본 태스크의 잔여 작업 없음 — 구현·검증·보고 전부 완료.

## Worker 결정 기록 (스펙 미기재/모호 항목 — smallest reasonable choice, 이의 시 Coordinator 조정)

1. **Envelope `count` semantics**: `{items, count}` 형식은 P1 미러이나, 페이지네이션이 있으면 `count=len(items)`는 중복적이다. `count` = run 스코프 + 필터 매칭 **총수**(offset/limit 이전) — 클라이언트가 페이지 수/종료 판단 가능. 이의 시 service 1개 쿼리 변경.
2. **id typing**: `id`/`analysis_run_id`/`repository_id`는 `str`(opaque 문자열 — 태스크 "id는 opaque 문자열 — 결정 4"). P1 `RepositoryOut`은 id를 `UUID`로 typed했으나, 태스크 텍스트의 opaque-string 규율이 우선; 라우트가 `str(row.id)` 변환. `source_type`/`validity_status`/요청 `category`는 도메인 상수 Literal 미러(`VisibilityLiteral` 선례) + drift-pin 테스트. `category`(출력)는 `str`(fact 어휘 공유 — 결정 3).
3. **GIT_HISTORY 재검사 옵션 (a) 선택**: `git cat-file -e <sha>` 읽기 전용 객체 존재 재확인. 근거: 옵션 (b)(저장소 디렉토리 존재 확인만)는 존재하는 저장소와 citation commit이 garbage-collected/애초에 없던 저장소를 구분하지 못해 — evidence가 주장하는 것("이 commit이 grounding")보다 적게 검증한다. (a)는 읽기 전용·argument array·명시 timeout으로 안전(저장소 코드 실행 0, 네트워크 0). 상수는 본 모듈 자체 소유(30s — P3-3 read-only-query scale; P3-3 `git_history.py` 상수 무접촉).
4. **GIT_HISTORY sha locator 관례**: sha는 `locator_json["commit_sha"]`에서 읽는다(DATA_MODEL :78 — locator는 JSON 구조 허용; 결정 8 line-range 규칙은 여기에 적용 안됨). malformed/부재 sha는 git 인자로 통과시키지 않고 상태 유지 + 사유(지어낸 판정 금지). **P4-2 issuer 조정 지점** — 위 Risks 참조.
5. **repo/workspace 부재 → UNAVAILABLE(FILE/MANIFEST·GIT_HISTORY 공통)**: local_path 기록됐으나 디렉토리 소실/경계검증 실패는 소스가 결정론적으로 없음(dir 존재 확인엔 git 불요) → UNAVAILABLE(단일 고정 사유). FILE "소실/읽기불가 → UNAVAILABLE"와 일관.
6. **unsafe source_path → 상태 유지 + 사유(fail-closed)**: 절대/드라이브/UNC, backslash, NUL, empty/`.`/`..` segment, realpath containment 이탈(symlink escape)은 거부 — 상태 유지 + 고정 사유, 워크스페이스 밖 읽기 없음, 판정 발명 없음(ARCHITECTURE §10). UNAVAILABLE(소실 단정)이 아닌 유지(상태 미판정)가 더 정직함.
7. **404 detail = 고정 plain 메시지**(`"analysis run not found"`/`"evidence not found"`): code 어휘 발명 없음 — contract code는 고정된 곳에만(P1 관행). P1의 `{detail: {code, message}}`는 sync 전용 고정 contract라 여기 적용 안됨.
8. **workspace root resolution은 P2-3 private helper 중복(4줄)**: import 대신 — `repository_clone.py`/`analysis_orchestration.py`는 무접촉이고 helper는 private(P3-4 결정 7 선례; 상대 경로는 repo root 기준).
9. **쿼리 파라미터 Annotated style**: B008-clean(`Query()`를 parameter default에 호출 금지 — 기본 ruff 규칙셋, `extend-immutable-calls` 설정 없음, pyproject.toml은 내 owned path 밖). FastAPI 0.168은 `Annotated` 내 `Query()`에 default 불가 → default는 signature `=`로, alias는 검증 제약만 보유. `SessionDep` alias 관행 미러.
10. **unexpected 예외 → 상태 유지 + 사유(500 아님)**: 재검사/write 내부의 예상치 못한 예외는 log(evidence id + status만 — 저장소 내용/토큰/경로 미로깅, exc_info 미사용) 후 "상태 유지 + unexpected 사유"로 매핑 — 결정론적, P3-3 isolation-contract 선례(`collect_git_history` never raise). lookup 경로는 plain read — 예기치 못한 DB 오류는 FastAPI 일반 500으로 전파(P1 관행, code 발명 안함).
11. **동일 상태 재설정 write**: 재검사가 계산한 status가 현재와 같아도 write한다(결정 7 — 동일 상태 재설정 허용) — 단일 write 경로, equality 분기 없음. "상태 유지" 케이스(precondition 부재/not-subject)는 write 안 함.
12. **기본 페이지 limit 100**: P4-1 `list_evidence` 헬퍼 기본값 미러.
13. **정렬 테스트는 직접 모델 생성**: `(collected_at, id)` + tie-break 고정은 명시 `collected_at`/id 직접 삽입(P4-1 정렬 테스트 패턴); 동작 테스트는 `issue_evidence` 사용. 둘 다 P4-1 레이어 생성 — P4-2 issuer 미소비(태스크 제약 §7.5 결정 11).
14. **reason 어휘 = 고정 텍스트**: 14개 고정 상수(결과 설명만 — 저장소 내용/토큰/경로 없음). 테스트는 상수 import로 매핑 고정(프로젝트 상수 import 관행).