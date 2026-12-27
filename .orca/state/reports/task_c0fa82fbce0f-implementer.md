# Phase 3-3: 탐지기 — 매니페스트·의존성·문서·테스트·CI + git 이력 (backend) — Implementer Report

- Task ID: task_c0fa82fbce0f
- Dispatch ID: ctx_1b13146cdea5
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DEVELOPMENT_PLAN Phase 3 tasks 4–9의 순수 탐지기(detector)와 git 이력 수집기를 구현했다. 각 탐지기는 `(repo_path, scan) -> list[FactCandidate]` 형태이며 P3-4가 조립·영속화할 fact 후보 목록을 반환한다(P3-4 오케스트레이션/영속화는 범위 밖). 저장소 코드는 절대 실행하지 않으며 네트워크는 git 읽기 전용 명령 외 0이다.

- **Task 4+5 (매니페스트·의존성):** baseline 풀 지원 4종(pyproject.toml `tomllib` `[project]`+optional-dependencies, requirements.txt 비주석·비빈 줄, setup.py **텍스트 파싱만** — 실행 금지, package.json dependencies/devDependencies/peerDependencies) + 존재-only 생태계 7종(go.mod, Cargo.toml, pom.xml, build.gradle(.kts), Gemfile, composer.json, *.csproj) → 매니페스트 PRESENT(경로), 의존성 UNKNOWN + 사유 "ecosystem not in initial support scope". `MAX_DEPENDENCIES_LISTED=500` 초과 시 `truncated:true` + 정확한 count.
- **Task 6 (문서):** README 대소문자 무시 변형(.md/.rst/.txt/.markdown, 확장자 없음), LICENSE/LICENSE.md/LICENSE.txt/LICENCE*/COPYING — 임의 깊이, value에 탐지 경로(상대 POSIX).
- **Task 7 (테스트):** 테스트 디렉토리(tests/test/__tests__/spec) + 파일 패턴(test_*.py, *_test.py, *.test.ts(x), *.test.js(x), *.spec.ts(x), conftest.py) — ScanResult.files 매칭(재스캔 없음), PRESENT(카운트+샘플 ≤20)/ABSENT.
- **Task 8 (CI):** .github/workflows/*.yml|yaml, .gitlab-ci.yml, Jenkinsfile, .circleci/config.yml, azure-pipelines.yml, .travis.yml, bitbucket-pipelines.yml.
- **Task 9 (git 이력):** P2-1 runner 소비(`run_git`, cwd=repo_path), 읽기 전용 명령만, `GIT_HISTORY_TIMEOUT_SECONDS=30` 명시 전달, commit_sha 40-hex 검증(형식 불일치 → UNKNOWN, 이상 sha를 AnalysisRun에 통과 금지), 빈 저장소 → git 사실 NOT_APPLICABLE, detached HEAD → 상태 기록(결정론적), GitNotFoundError → 전체 UNKNOWN.

검증 중 **실제 버그 1건 발견·수정**: P2-1 runner가 `text=True`이나 `encoding` 미지정으로 호스트 로케일 코드페이지(cp949)로 git UTF-8 출력을 디코드 → 비아스키 커밋 제목에서 reader thread 크래시 → 빈 stdout → **거짓 "최근 커밋 없음" fact**. ASCII 전용 픽스처로는 잡히지 않아 실저장소 self-smoke로 발견. 무접촉인 P2-1 runner는 수정하지 않고 `run_git`의 문서화된 `executor` 주입점에 `encoding="utf-8"`+`errors="replace"`를 바인딩하는 워커 결정으로 우회(§Worker 결정 기록 6). 수정 후 실 backend 트리에서 `git.recent_commits`가 실제 커밋 20건을 반환함을 확인.

커맨드 계약 4종 전부 exit 0 실측(§Verification). 신규 테스트 120건(6 파일), 전역 스위트 383 passed + 4 skipped. commit/push 없음(금지 준수), worker_done 1회.

## Files

- `backend/app/infrastructure/analyzers/facts.py`: 신규 — `FactCandidate` 출력 계약(frozen+slots dataclass, P3-1 검증 헬퍼로 fast-fail) + 공유 오류 어휘(`ERROR_*` 17종) + value 헬퍼(`error_entry`/`unknown_value`/`presence_value`/`truncated_scan_error`) + availability/source_type 리터럴
- `backend/app/infrastructure/analyzers/manifests.py`: 신규 — `MANIFEST_DEFINITIONS`(11종 고정 어휘) + baseline 파서 4종(tomllib/텍스트/JSON) + 존재-only 7종 + `MAX_DEPENDENCIES_LISTED=500` 캡 + 매니페스트별·탐지기별 격리
- `backend/app/infrastructure/analyzers/documentation.py`: 신규 — README/LICENSE 대소문자 무시 변형 탐지(임의 깊이, 상대 POSIX 경로)
- `backend/app/infrastructure/analyzers/testing.py`: 신규 — 테스트 디렉토리/파일 패턴 탐지(ScanResult.files 매칭, 샘플 ≤20)
- `backend/app/infrastructure/analyzers/ci.py`: 신규 — CI 설정 경로 탐지(GitHub workflows leaf-only + 루트 exact 6종)
- `backend/app/infrastructure/analyzers/git_history.py`: 신규 — 읽기 전용 git 이력 수집기(P2-1 runner 소비, UTF-8 executor, fact별 격리, 고정 읽기 전용 명령 집합)
- `backend/app/infrastructure/analyzers/__init__.py`: 수정(+72/−8) — 탐지기 API + 상수 re-export(P3-2 scanner/languages export는 무수정)
- `backend/tests/test_detectors_manifests.py`: 신규 — 42건
- `backend/tests/test_detectors_docs.py`: 신규 — 15건
- `backend/tests/test_detectors_testing.py`: 신규 — 15건
- `backend/tests/test_detectors_ci.py`: 신규 — 10건
- `backend/tests/test_detectors_isolation.py`: 신규 — 14건(격리 계약 + import 가드)
- `backend/tests/test_git_history.py`: 신규 — 24건(실 git 픽스처 + fake runner + runner 계약)
- 무접촉 경로 일체 미수정(`git status --short`로 소유 범위 확인 — P3-1 domain/P3-2 scanner·filesystem/P2-1 git은 소비만)
- `.orca/state/reports/task_c0fa82fbce0f-implementer.md`: 본 보고서

## Verification

| Command/check (cwd `backend/`) | Result | Evidence (실측) |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 — `Successfully installed repolens-backend-0.1.0`(pip 업그레이드 notice만) |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` exit 0. 최초 실행은 `_utf8_executor`의 PLW1510(`subprocess.run` without explicit `check`) 1건 — `check`를 명시 forward하도록 수정 후 green |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `67 files already formatted` exit 0 |
| `.venv/Scripts/python.exe -m pytest tests/test_git_history.py -q` | PASS | `24 passed`(실 git 6 + fake-runner 11 + runner 계약 7) |
| 신규 6 파일 `--collect-only` 합계 | PASS | 42+15+15+10+14+24 = **120건** (전역 증가분 383−263과 일치) |
| `.venv/Scripts/python.exe -m pytest` (전역 최종) | PASS | `383 passed, 4 skipped, 1 warning` exit 0 — 시작 기준(263 passed+4 skipped) 유지 + 신규 120. warning은 기존 fastapi/starlette testclient deprecation(무관) |
| self-analysis smoke(실 `backend/` 트리: scan+5 탐지기+git 이력) | PASS | `git.recent_commits PRESENT n=20`(first sha `174e1eda`, subject 비어있지 않음·비ASCII → UTF-8 디코드 검증), `git.commit_count PRESENT count=52`, `git.branch {'name':'main'}`, 총 21 facts. **수정 전에는 `{"commits": []}` 거짓 사실이었음** |
| `git status --short` 소유 범위 | PASS | 변경: analyzers/__init__.py(M) + 신규 analyzer 6 + 신규 테스트 6. 소유 경로 밖 변경 없음 |
| 시크릿/무관 변경 diff inspect | PASS | 변경분은 탐지기 코드·테스트뿐; 시크릿 없음, 토큰/authorization 헤더 로깅 없음 |

테스트가 고정하는 주요 동작: FactCandidate 검증 fast-fail(잘못된 category/availability/source_type → ValueError)·JSON 직렬화 가능·결정론적 순서; 매니페스트 baseline 파싱(pyproject `[project]` 부재 → UNKNOWN `no_project_section`, requirements 주석/빈 줄/인라인 주석, setup.py 텍스트 파싱 — **실행 금지 trap 테스트**(임의 마커 파일 미생성), bracket-in-string `requests[security]>=2.0`, 변수/비리터럴 요소 → `text_parse_failed`); 존재-only 8건 parametrized(사유 문구 고정); 500건 캡(`truncated:true`+정확 count); 문서 대소문자 무시·임의 깊이·비매칭(READMEX.md, my_readme.md); 테스트 패턴 대소문자 민감(*.spec.js **미매칭** — 태스크가 .spec.ts(x)만 고정)·샘플 ≤20; CI workflows leaf-only·exact 6종; **격리 계약**(탐지기 내부 monkeypatch 장애 → 해당 사실만 UNKNOWN, 다른 탐지기 무영향; 전역 매칭 장애 → 전 사실 UNKNOWN); git 실 fixture(3커밋, 25커밋→상한 20, 빈 저장소 NOT_APPLICABLE, detached HEAD, **비ASCII 제목 UTF-8 왕복**); fake-runner(GitNotFoundError→전체 UNKNOWN ≠ ABSENT, timeout, not_a_repository, invalid_head_sha는 head 사실만, malformed log/count는 해당 사실만); runner 계약(timeout==30·cwd==repo_path·token 미전달, 발급 명령 ⊆ READ_ONLY_COMMANDS, 빈 저장소는 명령 2개만).

## Acceptance criteria

- [x] Task 4+5 매니페스트·의존성 — baseline 4종 풀 파싱 + 존재-only 7종, 500 캡, 파싱 실패 → UNKNOWN(§Files, §Verification)
- [x] Task 6 문서 — README/LICENSE 변형·임의 깊이·상대 POSIX 경로
- [x] Task 7 테스트 — 디렉토리+파일 패턴, ScanResult 재스캔 없음, PRESENT(카운트+샘플)/ABSENT
- [x] Task 8 CI — 고정 패턴 집합(GitHub workflows + exact 6종)
- [x] Task 9 git 이력 — 읽기 전용 명령만, timeout 30 명시, 40-hex sha 검증, 빈 저장소 NOT_APPLICABLE, detached 상태 기록, GitNotFoundError → UNKNOWN, hook 안전장치 판단 기록(§Worker 결정 4)
- [x] FactCandidate 계약 — frozen dataclass, category(9종)/fact_key(결정론적)/value(JSON)/availability/source_type, P3-1 검증 통과
- [x] availability 규율(§7.4 결정 3) — 실패를 절대로 ABSENT로 매핑 금지(테스트로 고정: GitNotFoundError ≠ ABSENT)
- [x] 탐지기·사실별 격리(§7.4 결정 6) — 탐지기는 예외를 던지지 않음, 한 탐지기/사실의 실패는 다른 곳에 무영향
- [x] scan.truncated → 부분치 결정론적 처리(partial/scan_truncated — §Worker 결정 3)
- [x] 테스트 — 단위(tmp_path 합성 트리) + git은 실 로컬 fixture; 네트워크 0·실 토큰 0·코드 실행 0
- [x] 기존 스위트 유지(시작 기준 263+4) + ruff 클린(전역 최종 green)
- [x] 커맨드 계약 4종 전부 exit 0(§Verification 실측)
- [x] 보고서 작성, commit/push 없음(금지 준수), worker_done 정확히 1회

## Risks and limitations

- **P2-1 runner 인코딩 한계(교차 영향):** runner가 `text=True`+`encoding` 부재로 로케일 코드페이지 디코드. 본 태스크는 `executor` 주입으로 우회했으나 **P2-1 runner 자체는 무접촉이라 미수정** — 동일 한도는 git 출력을 소비하는 다른 경로(예: P2-3 clone/fetch의 stdout 파싱)에도 존재한다. Coordinator가 P2-1 runner에 UTF-8 디코딩을 반영할 것을 권장(§Worker 결정 6).
- **SHA-256 저장소(64-hex):** `git.head_sha`는 40-hex만 검증 — SHA-256 저장소(드묾)는 head 사실 UNKNOWN(`invalid_head_sha`). 다른 git 사실(branch/count/commits)은 영향 없음(사실별 격리).
- **빈 테스트 디렉토리 가시성:** 스캐너는 파일만 보고(`ScanResult.files`) 빈 `tests/` 디렉토리는 트리에 나타나지 않음 → 디렉토리가 존재하나 비어 있으면 testing 탐지가 보지 못함(스캔 기반 탐지의 본질적 한계). 파일 패턴으로는 보정됨.
- **setup.py 휴리스틱:** 실행 없이 `install_requires=[...]` 리터럴만 텍스트 추출 — 루프/변수/함수 호출로 동적 조립하는 setup.py는 `text_parse_failed` UNKNOWN. 트리포클 주석· 이스케이프 경계는 state machine으로 처리했으나 비표현 요소는 conservatively UNKNOWN.
- **TOCTOU:** 매니페스트/문서/테스트/CI 사실은 사전 스캔된 ScanResult에서, git 사실은 라이브 runner 호출에서 수집 — 분석 중 저장소가 변하면 사실 간 스냅샷 불일치 가능. P3-4 오케스트레이션이 경로 고정/스냅샷을 책임져야 함(경계 검증도 P3-4).
- **\*.spec.js 의도적 배제:** 태스크가 `*.spec.ts(x)`만 고정 — 순수 JS 저장소의 `.spec.js` 테스트는 매칭되지 않음(스펙 준수, 임의 확장 금지).
- **README/LICENSE 임의 깊이:** 루트뿐 아니라 임의 깊이에서 매칭 — 하위 디렉토리의 README가 "프로젝트 README"로 잡힐 수 있음(태스크 "변형 탐지" 해석; 정확한 루트 전용 규칙이 필요하면 P3-4에서 조정).
- **공유 워크트리:** 검증 시점 전역 ruff/pytest가 병행 태스크분과 상호의존 가능 — 최종 전역 실행은 green이었으나 settlement 시점 상태는 Coordinator 확인 범위.

## Remaining work

- **P3-4(오케스트레이션·영속화):** 본 탐지기가 반환한 `list[FactCandidate]`를 조립·검증·`upsert_fact`로 영속화; `repo_path` 워크스페이스 경계 검증(본 워커는 repo_path를 신뢰 입력으로 받음 — 경계 검증은 P3-4 책임); AnalysisRun 수명주기 연결; 사실 조립 시 category/fact_key 중복 처리.
- **Coordinator:** commit/push(워커 금지); **P2-1 runner UTF-8 디코딩 반영 검토**(교차 영향 — §Risks); 본 보고서의 worker 결정 기록 중 PROJECT_CONTEXT 기록이 필요한 항목(예: source_type 매핑 규칙, 존재-only 생태계 범위) 반영 여부 판단.
- 본 태스크의 잔여 작업 없음 — 구현·검증·보고 전부 완료.

## Worker 결정 기록 (스펙 미기재/해석 항목 — smallest reasonable choice, 이의 시 조정 가능)

1. **FactCandidate vocabulary(P3-4가 소비 — 고정):**
   - **category(9종 중 6종 사용):** `manifest`, `dependencies`(매니페스트 탐지기), `documentation`, `testing`, `ci`(파일 트리 탐지기), `git`(이력 수집기). 나머지 3종(`structure`, `languages`, `size`)은 본 태스크 범위 밖(P3-2 스캐너/P3-4 영역).
   - **fact_key(결정론적 모듈 상수):** 매니페스트 — `manifest.pyproject`/`manifest.requirements`/`manifest.setup_py`/`manifest.package_json`/`manifest.go_mod`/`manifest.cargo_toml`/`manifest.pom_xml`/`manifest.gradle`/`manifest.gemfile`/`manifest.composer_json`/`manifest.csproj`; 의존성 — `dependencies.pyproject`/`dependencies.requirements`/`dependencies.setup_py`/`dependencies.package_json`(baseline 4) + `dependencies.go`/`dependencies.rust`/`dependencies.java_maven`/`dependencies.java_gradle`/`dependencies.ruby`/`dependencies.php`/`dependencies.dotnet`(존재-only 7). 문서 — `readme`/`license`. 테스트 — `testing.files`/`testing.directories`. CI — `ci.config`. git — `git.head_sha`/`git.branch`/`git.commit_count`/`git.recent_commits`.
   - **source_type 매핑 규칙:** manifest/dependencies → `MANIFEST`; documentation/testing/ci → `FILE`(트리 경로); git → `GIT_HISTORY`. `STATIC_ANALYSIS`는 본 태스크 미사용(후속 단계).
   - **의존성 key는 매니페스트별(per-source), 집계 아님:** 태스크 예시는 `"dependencies.python"`이었으나, 동일 생태계 내 여러 매니페스트(pyproject+requirements+setup.py)와 생태계 간 구분을 위해 source별 key 채택(`dependencies.pyproject` 등). P3-4가 생태계 단위 집계가 필요하면 병합 가능 — 탐지기는 원본 source별 사실을 유지.
   - **의존성 사실은 매니페스트 존재 시에만 방출:** 매니페스트가 ABSENT이면 대응 `dependencies.*` 사실은 내보내지 않음(사유 없는 의존성 사실 부재는 negative fact 혼동 — 결정 3 규율). 매니페스트 PRESENT + 존재-only → 의존성 사실 UNKNOWN(사유 고정 문구).
   - **value shape 규약:** UNKNOWN → `{"errors":[{"kind","detail?"}], "partial"?}`; 트리 매칭 presence → `{"paths":[정렬 상대 POSIX], "partial"?}`; 매니페스트 의존성 → 파서별 구조화 payload(list/dict) + 캡 시 `truncated:true`+정확 `total_count`; git → head `{"sha"}`, branch `{"name"}` 또는 `{"state":"DETACHED"}`, count `{"count"}`, commits `{"commits":[{"sha","date","subject"}]}`, 빈 저장소 `{"reason":"empty_repository"}`. 권위는 각 모듈 + 테스트.

2. **scan.truncated 처리(결정론적 고정):** 스캔이 truncated면 트리 기반 탐지(manifest/documentation/testing/ci)의 부분치는 — 존재 확인 → `PRESENT` + `value.partial:true`; 부재 확인 → `UNKNOWN` + `errors:[scan_truncated]` + `partial:true`(부재 확증 불가). 모든 스캔 기반 탐지에 균일 적용. git 사실은 스캔과 무관(라이브 runner)이라 truncated 영향 없음.

3. **hook 안전장치 판단(태스크 필수 기록):** `-c core.hooksPath=` 무효화를 **전달하지 않음** — 근거: git은 저장소 hook을 라이프사이클 작업(commit/checkout/merge/push/receive)에서만 실행; 본 수집기가 발급하는 `rev-parse`/`symbolic-ref`/`rev-list`/`log`는 hook 표면이 없는 읽기 전용 ref/object 쿼리, `--format` 출력은 diff를 반입하지 않음(저장소 config/`.gitattributes`의 textconv/diff driver 미경유), 캡처된 pipe 출력은 pager를 호출하지 않음, 네트워크 작업 없음 → credential helper 미경유. 빈 `core.hooksPath=` 변형은 실증적으로 무해했으나 이 명령들에는 보호 부가가 없고 크로스플랫폼 null-device 시맨틱이 모호 → 의도적으로 미사용.

4. **빈 저장소/detached HEAD 시맨틱 + 보조 명령:** 빈 저장소(0 커밋, unborn HEAD) → git 사실 4건 전체 `NOT_APPLICABLE`(§7.4 결정 3의 예시, 오류 아님). 감지 위해 `rev-parse --verify HEAD`(non-zero) 후 `rev-parse --is-inside-work-tree`로 **변별**(태스크 명령 목록에 없던 보조 명령 추가 — unborn HEAD vs 비-저장소 경로 구분; `true` → 빈 저장소 NOT_APPLICABLE, 그 외 → `not_a_repository` UNKNOWN). detached HEAD(HEAD 해석되나 symbolic-ref 아님) → `git.branch` 사실 `{"state":"DETACHED"}` `PRESENT`(결정론적 상태 기록, 결정 6 사실별 격리로 다른 사실 무영향).

5. **git log 파싱(엄격 검증):** `log --max-count=20 --format=%H%x1f%aI%x1f%s%x1e` — 필드 구분 0x1f(unit separator), 레코드 구분 0x1e(record separator). sha/ISO date는 고정 폭·제어문 불가, subject는 단일 줄이므로 구분자는 충돌 없음. 파싱은 **신뢰 검증 후 사용**: 필드 수 불일치/non-hex sha/비ISO date → `malformed_git_output` UNKNOWN(조용한 drop 없음). 레코드 후행 `\n`은 git이 커밋별 출력하는 종료자이므로 `strip("\n")`으로 정확 제거.

6. **UTF-8 executor 결정(검증 중 발견한 실제 버그 수정):** P2-1 runner는 `text=True`이나 `encoding` 미지정 → subprocess가 로케일 코드페이지(호스트 cp949)로 디코드. git은 UTF-8 출력 → 비아스키 커밋 제목/브랜치명에서 reader thread 크래시 → 빈 stdout → **거짓 "최근 커밋 없음" fact**(실 backend 트리 self-smoke로 발견: 52커밋 저장소가 `{"commits": []}` 반환). 무접촉인 runner는 수정 불가 → `run_git`의 문서화된 `executor` 주입점에 `_utf8_executor`(`encoding="utf-8"`+`errors="replace"`)를 바인딩하는 `_default_runner`를 기본 runner로 사용. **디코드 코덱만 변경** — runner의 argv 배열(shell 미사용)/env 구성/timeout/출력 스크럽/`GitNotFoundError` 신호는 전부 보존(`check`를 명시 forward해 runner의 `check=False` — non-zero exit은 result로 반환, raised 안 함 — 유지; detached-HEAD `symbolic-ref`가 의존). `errors="replace"`는 레거시 인코딩 세이프티넷(크래시 아님). fake-runner 테스트는 자체 runner 주입으로 기본을 override하므로 runner 계약 테스트에 executor 미노출. **Coordinator 권장:** P2-1 runner 자체가 git 출력(예: P2-3 clone/fetch stdout)을 UTF-8로 디코드하도록 수정 — 교차 경로 한계.

7. **BLE001 noqa 정당화:** 격리 계약("탐지기는 예외를 던지지 않음")상 의도된 blind `except Exception` 6곳에 `# noqa: BLE001` + 정당 주석(탐지기별/전역 격리 래퍼) 부착 — ruff BLE001 예외 처리. 각 catch는 해당 탐지/사실을 UNKNOWN + 오류 kind로 강등하고 다른 곳에 전파하지 않음.

8. **상대 POSIX 경로 규율 상속:** 문서/테스트/CI 탐지의 value 경로는 P3-2 `relative_posix_path` 헬퍼 규율(상대 POSIX, 윈도우 세퍼러 없음)을 따라 결정론적·크로스플랫폼. 스캔이 이미 상대 POSIX 경로를 제공하므로 탐지기는 재변환 없음.

9. **import 가드 테스트(의존성 규율):** `test_detectors_isolation.py`에 AST 기반 import 가드 1건 — facts/manifests/documentation/testing/ci 모듈이 허용 루트(`dataclasses`/`fnmatch`/`json`/`pathlib`/`re`/`tomllib`/`typing`/`app` domain) 외 표준/서드파티를 import하지 않음을 고정(신규 의존성 금지 — 표준 라이브러리 + tomllib만). `git_history`는 `subprocess`(표준) + P2-1 runner 소비로 설계상 제외(의도적).

10. **결정론적 사실 순서:** 각 탐지기는 고정 정의 순서(MANIFEST_DEFINITIONS 고정 튜플, 문서 README→LICENSE, 테스트 files→directories, CI 단일, git head→branch→count→commits)로 사실을 반환 — P3-4 영속화/테스트 재현성. `__all__`/상수 정렬은 ruff RUF022 준수.