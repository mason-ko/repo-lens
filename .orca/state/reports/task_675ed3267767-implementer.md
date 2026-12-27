# Phase 3-4: 분석 서비스 오케스트레이션 + 5 fixture 검증 (backend) — Implementer Report

- Task ID: task_675ed3267767
- Dispatch ID: ctx_4a22b5006edb
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DEVELOPMENT_PLAN Phase 3 완료 조건을 만족하는 **오케스트레이션 서비스 1종 + 5 fixture 검증 테스트**를 구현했다.
`run_analysis(session, settings, repository_id) -> AnalysisRun` 하나짜리 동기 수명주기(§7.4 결정 5):
repository row 조회 → `RUNNING` run 생성(P3-1 계승 계약) → 워크스페이스 경계 검증(이 모듈 책임, P3-3 계승 노트) →
단일 경로 고정 스캔(TOCTOU) → 탐지기 5종 소비(manifests/documentation/testing/ci + git history) → fact 조립
(structure/languages/size + 탐지기 6 category) → `commit_sha` 추출 → `upsert_fact` per-call 영속화 →
상태 매핑 → 완결 run 재조회 반환. **신규 API 엔드포인트 없음**(§7.4 결정 1 — Phase 7 이월), 네트워크는 git 읽기 전용
명령 외 0, 저장소 코드 실행 0. 스캐너/탐지기/영속화/runner는 전부 소비만 했다(무접촉).

상태 매핑은 "수집 오류/한도/실패 유무" 기준이며 **설계상 UNKNOWN은 강등하지 않는다**(§7.4 결정 2-3): 존재-only
생태계 의존성 UNKNOWN(`{"reason": ...}`, errors 없음)·빈 저장소 NOT_APPLICABLE은 완전한 정보이지 실패가 아니다.
반면 scan errors·truncated 한도·fact errors(parse/git/scan_truncated 등)는 PARTIALLY_SUCCEEDED 유입 트리거다.
`commit_sha`는 검증 통과(PRESENT) 40-hex head sha만 통과시키고 이상 sha는 run 컬럼에 통과시키지 않는다(결정 11
nullable + 방어적 재검사). 로깅은 수명주기 경계만(시작/사실 카운트/완결 상태+duration/실패 사유 코드) — 저장소
내용·토큰·authorization 헤더 미출력(§7.4 결정 6, AGENTS.md safety).

신규 테스트 **23건**(단위 18 + 통합 5) 추가 — 전역 스위트 **409 passed + 4 skipped**(시작 기준 386+4 유지 + 신규
23). 커맨드 계약 4종 전부 exit 0 실측(§Verification). 5 fixture는 tmp_path 합성 트리 + **실 git 로컬 저장소**(네트워크
0·실 토큰 0·코드 실행 0 — P3-3 관행)로 구성하고 ground truth와 **정확 대조**(카운트/경로/문자열 단위)했다. commit/push
없음(금지 준수), worker_done 정확히 1회.

## Files

- `backend/app/application/services/analysis_orchestration.py`: 신규 — `run_analysis` 진입점 + 수명주기 헬퍼
  (`_resolve_analysis_root` 경계 검증, `_scan_facts` structure/languages/size 조립, `_assemble_facts` 중복 방지,
  `_extract_commit_sha` 40-hex flow, `_collection_error_kinds` 상태 매핑) + `AnalysisRepositoryNotFoundError` +
  고정 실패 메시지/사유 코드 + pinned fact_key 어휘 상수. 모음 docstring에 worker 결정 1-8 기록.
- `backend/tests/analysis_fixtures.py`: 신규 보조 모듈 — 5 fixture 빌더(`build_*_fixture`) + `FixtureRepo` +
  git 헬퍼(`git_init`/`git_commit`/`git_commit_empty`/`head_sha`, P3-3 `make_repo` 관행 미러) + `write_file`
  (정확 바이트 기록 — §Worker 결정 9). pytest가 수집하지 않는 보조 모듈(`test_*.py` 패턴 비매칭).
- `backend/tests/test_analysis_orchestration.py`: 신규 — 단위 18건 + 통합 5건.
- 무접촉 경로 일체 미수정(`git status --short`로 소유 범위 확인 — tracked 파일 변경 0건, `git diff --stat` 공백).
- `.orca/state/reports/task_675ed3267767-implementer.md`: 본 보고서.

## Verification

cwd `backend/`, 전부 실측.

| Command/check | Result | Evidence (실측) |
|---|---|---|
| 기준선(변경 전) `pytest -q` | PASS | `386 passed, 4 skipped, 1 warning in 14.23s` — 태스크 명시 시작 기준과 일치 |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 (pip 업그레이드 notice만; 신규 의존성 없음 — 표준 라이브러리 + 기존 소비만) |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` exit 0. 최초 실행은 내 테스트 파일 I001(import 정렬) 1건 + RUF059(미사용 unpack 변수) 1건 — 수정 후 green. 서비스 파일의 미사용 `# noqa: BLE001` 1건은 RUF100으로 제거(해당 except는 BLE001 미발동 — git_history의 동일 noqa는 발동하므로 유지) |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `70 files already formatted` exit 0 (기준 67 + 신규 3; 신규 파일은 `ruff format`으로 정규화 후 재검증) |
| `.venv/Scripts/python.exe -m pytest tests/test_analysis_orchestration.py -q` | PASS | `23 passed in 5.67s` (단위 18 + 통합 5) |
| `.venv/Scripts/python.exe -m pytest` (전역 최종) | PASS | `409 passed, 4 skipped, 1 warning in 16.83s` exit 0 — 시작 기준(386+4) 전부 유지 + 신규 23. warning은 기존 fastapi/starlette testclient deprecation(무관, §7.2 결정 10) |
| throwaway smoke(임시 디렉토리, 저장소 외부 — 검증 후 삭제) | PASS | 실 git 1커밋 픽스처 → `STATUS: SUCCEEDED`, `commit_sha`=실 HEAD 40-hex, fact 29건(c/git/structure/languages/size/manifest/documentation/testing/category 골고루), `completed_at` 설정 — 수명주기 왕복 확인 |
| `git status --short` 소유 범위 | PASS | 신규 untracked 3파일(소유 경로)뿐 — `analysis_orchestration.py`, `analysis_fixtures.py`, `test_analysis_orchestration.py`. tracked 파일 변경 0(`git diff --stat` 공백) = 무접촉 경로 일체 미수정 |
| 시크릿/무관 변경 inspect | PASS | 신규 3파일뿐; 토큰은 합성 테스트 값(`ghp_test-token-...`, ARCHITECTURE §10)뿐, 실 토큰/authorization 헤더 없음, 로깅 금지 내용 미출력(테스트로 고정) |

테스트가 고정하는 주요 동작: **단위** — repository 부재 → `AnalysisRepositoryNotFoundError`(run 미생성), FAILED 3경로
(local_path 없음/경계 검증 실패 traversal·세그먼트 초과/스캔 루트 오류) + 예상 외 크래시 → FAILED run(zombie RUNNING 없음),
SUCCEEDED(+commit_sha 통과), PARTIALLY_SUCCEEDED 3유입(scan errors/truncated 한도/fact errors), 설계상 UNKNOWN
미강등, commit_sha-flow(PRESENT 통과/UNKNOWN·NOT_APPLICABLE·malformed → None + 방어적 재검사 warning), fact 조립
중복 방지(first-wins·단일 upsert), 로깅 금지(토큰·소스 내용 미출력 + 수명주기 로그 존재), 재트리거 append-only(신규 run).
**통합** — 아래 5 fixture 대조 표.

## 5 fixture 대조 표 (ground truth = 원본 파일/Git 정보, 정확 대조)

| Fixture | 트리/히스토리 ground truth | 대조한 사실(정확 단위) | run |
|---|---|---|---|
| **1 Python baseline 풀** | pyproject.toml(`[project]` deps 3) + requirements.txt(줄 2+주석 1) + tests/test_*.py 2 + README.md + LICENSE + .github/workflows/ci.yml + git 커밋 3(한국어 제목 포함) | `dependencies.pyproject.dependencies`==3 deps 리터럴 일치·`total_count`==3; `dependencies.requirements.requirements`==["pytest>=8.0","ruff==0.17.8"](주석 제거)·count 2; `manifest.pyproject/requirements.paths` 정확; `testing.files.count`==2·sample_paths 정확; `ci.config.paths`==[".github/workflows/ci.yml"]; `readme/license.paths` 정확; `git.head_sha` 40-hex·`git.branch`=={"name":"main"}·`git.commit_count`==3·`git.recent_commits` 제목 ["add ci workflow","초기 커밋 가나다","initial commit"] **한국어 왕복**; `languages.python` files==2·code_bytes==원본 바이트 합 | **SUCCEEDED**, commit_sha==실 HEAD |
| **2 JS/TS 앱** | package.json(deps 2+devDeps 1) + *.test.ts 2 + README만(LICENSE 없음) | `license`==**ABSENT**(확정 부재, paths []); `readme` PRESENT; `dependencies.package_json` 세 집합 카운트(dependencies 2·devDependencies 1·peerDependencies {}·total_count 3·truncated false); `testing.files` PRESENT count 2; `testing.directories` ABSENT(테스트 디렉토리 성분 없음) | **SUCCEEDED** |
| **3 존재-only 생태계** | go.mod + Cargo.toml + 소스 최소(main.go/main.rs) + 테스트 없음 | `manifest.go_mod/cargo_toml` 2건 PRESENT(경로 정확); `dependencies.go/rust`==**UNKNOWN** + 사유 `ECOSYSTEM_NOT_SUPPORTED_REASON` 고정 문구; `testing.files/directories`·`ci.config`·`readme/license`==ABSENT; **공통 대조 의무**: UNKNOWN(dependencies.go)과 ABSENT(testing.files)가 한 run에 공존·명백히 구분(단정) | **SUCCEEDED**(설계상 UNKNOWN 미강등), commit_sha==실 HEAD |
| **4 빈 저장소** | git init(커밋 0) + 파일 일부(README.md, src/app.py) | `git` 사실 4건(head_sha/branch/commit_count/recent_commits)==**NOT_APPLICABLE** + `{"reason":"empty_repository"}`; scan 기반 사실 정상(`size.total_files` count 2·`readme` PRESENT·`languages.python` PRESENT) | **SUCCEEDED**, **commit_sha=None**(결정 11) |
| **5 대용량·특수 파일** | 1MiB 초과 파일 1(big.txt, 통계 전용) + 바이너리(NUL, payload.dat — 확장자 fast path 밖 → NUL 스니핑) + 유니코드 이름(한글.txt) + 중첩 깊이(level1/2/3) | 스캔 수준 cross-check: 경로 {big.txt, payload.dat, 한글.txt, level1/level2/level3/inner.txt} **유니코드 보존(상대 POSIX)**·oversized_count==1·binary_count==1·truncated==False; orchestration 수준: `size.oversized_files`=={count:1,truncated:False}·`size.binary_files`=={count:1,truncated:False}·`size.total_files`=={count:4,truncated:False}·`structure.directories.count`==3(중첩) | **SUCCEEDED** |

공통 대조 의무(UNKNOWN/ABSENT 동시 공존 구분)는 fixture 3이 대표 케이스로 단정 고정했다. 대용량·특수 파일 실패 처리
(완료 조건 :105)는 fixture 5 + 기존 한도 테스트(P3-2 `test_analysis_limits.py`)로 충족된다.

## Acceptance criteria

- [x] 동기 수명주기(RUNNING 생성→경계 검증→스캔→탐지기→fact 조립→commit_sha→영속화→finish→재조회 반환) — 단위/통합 테스트로 고정
- [x] 워크스페이스 경계 검증 이 모듈 책임(P2 `resolve_repo_path` 소비) + 경로 고정(TOCTOU — 1회 해석·전 단계 공유)
- [x] no-clone FAILED 경로(결정 9 형태: FAILED + error_summary + commit_sha=None, 스캔하지 않음)
- [x] Status 매핑 §8 부분집합(FAILED 3경로 / PARTIALLY_SUCCEEDED 수집 오류·한도 유입 / SUCCEEDED) + 설계상 UNKNOWN 미강등
- [x] commit_sha-flow: 검증 통과 40-hex head만 통과, 이상 sha·UNKNOWN·NOT_APPLICABLE → None(결정 11 + 방어적 재검사)
- [x] fact 조립 중복 방지(category/fact_key first-wins) + 비중(ratio) 미계산(카운트+전체량만) + truncated 플래그 size 사실 반영
- [x] 로깅 §7.4 결정 6 — 수명주기 경계만, 저장소 내용·토큰·authorization 헤더 미출력(테스트 고정)
- [x] 5 fixture 통합 검증 — tmp_path 합성 트리 + 실 git 로컬 저장소, ground truth 정확 대조(카운트/경로/문자열)
- [x] UNKNOWN/ABSENT 구분 단정 고정(fixture 3 공존 대조)
- [x] 단위 18 + 통합 5 = 신규 23건; 기존 스위트 유지(386+4 → 409+4); ruff check/format 클린
- [x] 커맨드 계약 4종 전부 exit 0(§Verification 실측)
- [x] 신규 API 엔드포인트 없음·네트워크 git 읽기 전용 외 0·저장소 코드 실행 0·신규 의존성 없음
- [x] 보고서 작성, commit/push 없음(금지 준수), worker_done 정확히 1회

## Risks and limitations

- **`local_path` vs `full_name` 경로 소 divergence(Worker 결정 2)**: 본 서비스는 스펙 문구("repository row의
  `local_path` → P2 `resolve_repo_path`")를 문자 그대로 읽어 `local_path`의 두 세그먼트를 경로 소로 사용한다.
  P2-3 클론 서비스는 clone/update 라우팅 시 `full_name` 세그먼트에서 디렉토리를 파생한다. 따라서 클론 이후 GitHub
  저장소 이름이 변경되면 클론은 새 `owner/name`로 갱신하지만 분석은 기존 `local_path` 디렉토리를 본다. MVP 단일
  로컬 규모에서 수용; Coordinator 조정 시(예: `full_name` 소로 전환) 1줄 변경. 양쪽 모두 세그먼트 검증+containment
  방어가 동일하므로 보안 차이는 없다.
- **truncated의 size 외 사실 반영(Worker 결정 3)**: 스펙은 truncated 플래그를 size 사실에 반영하라고만 했으나,
  truncated 워크는 모든 통계를 부분치로 만들므로(결정 4) structure/languages 사실에도 동일하게 `truncated` 플래그를
  실었다(일관성). 또한 truncated 자체를 PARTIALLY_SUCCEEDED 한도 트리거로 본다(판정 기준 "수집 오류/**한도**/실패
  유무"). 이의 시 Coordinator 조정 가능.
- **예상 외 예외 → FAILED run(Worker 결정 5)**: 스캔/탐지기 외부의 예상 외 예외(조립 버그·DB 오류)는 traceback
  로깅+rollback+FAILED run으로 기록한다(예외 전파 대신) — append-only run 이력의 zombie RUNNING 방지. 스펙의
  "치명 실패는 예외 대신 FAILED run" 지시 수용. 단, `finish` 자체의 DB 실패는 세션 파괴로 전파된다(수용 한계).
- **`read_failed` 가시성 공백**: 스캐너가 파일별 `content_excluded_reason="read_failed"`로 기록하는 읽기 실패는
  orchestration 사실(카운트)에 별도 surfacing되지 않는다(스펙 PARTIALLY_SUCCEEDED 트리거 목록에 없음). 매니페스트
  읽기 실패는 content_unavailable/read_failed → UNKNOWN fact로 이미 유입된다. 비매니페스트 read_failed는 드문
  엣지케이스로 한계 기록.
- **`other_extensions`/`content_excluded_counts` 미영속화**: ScanResult의 재평가 기준(확장자별 카운트)·제외 사유
  카운트는 본 버전 fact 어휘에 포함하지 않았다(최소 MVP). 필요 시 Phase 5 평가에서 보강.
- **공유 워크트리**: 검증 시점 전역 ruff/pytest가 병행 태스크분과 상호의존 가능 — 최종 전역 실행은 green이었으나
  settlement 시점 상태는 Coordinator 확인 범위(P3-1/P3-2/P3-3와 동일 단서).
- **Windows 픽스처 바이트 결정성(Worker 결정 9)**: `write_text`의 Windows `\n`→`\r\n` 변환이 바이트 카운트
  ground truth를 흐뜨린다(개발 중 fixture 1 code_bytes 71 vs 67 실패로 발견). `write_file`를 정확 바이트 기록으로
  고정해 해결 — 크로스플랫폼 결정론적 ground truth.

## Remaining work

- **Coordinator**: commit/push(워커 금지 범위). 본 보고서 worker 결정 기록 중 PROJECT_CONTEXT 기록이 필요한 항목
  (예: status 매핑 해석의 "truncated=한도 트리거", `local_path` 경로 소 해석) 반영 여부 판단.
- **Phase 7(이월)**: 분석 트리거 API 엔드포인트(본 태스크는 신규 API 없음 — §7.4 결정 1). `AnalysisRepositoryNotFoundError`
  → 404 매핑 + "먼저 클론하라" 호출자 책임은 Phase 7 API의 몫.
- 본 태스크의 잔여 작업 없음 — 구현·검증·보고 전부 완료.

## Worker 결정 기록 (스펙 미기재/해석 항목 — smallest reasonable choice, 이의 시 Coordinator 조정 가능)

1. **repository row 부재 → `AnalysisRepositoryNotFoundError`(LookupError 서브클래스)**: 코드베이스에 `NotFoundError`
   타입이 존재하지 않고, P2-3의 not-found 관행은 per-item 배치 *결과*(배열 envelope)다. 단일-run 서비스에는 run을
   key할 row가 없으므로(FK) FAILED run 기록도 불가 — 예외가 유일한 일관 선택지. P2-3의 고정 메시지("repository not
   found")를 재사용하고 타입은 `LookupError` 서브클래스로 최소화. Phase 7 API가 404로 매핑. (스펙 "NotFoundError
   관행 따라 — P2-3 관행 재사용, 보고서에 기록" 지시 기록.)
2. **`local_path`를 경로 소로(문자 그대로)**: 위 §Risks 1 참조 — 스펙 문구 우선, P2-3 `full_name` 관행과의 divergence
   는 리스크로 기록. 세그먼트는 `resolve_repo_path`로 재검증+containment 재확인(7.3 결정 6 "매 사용 시 재검증").
3. **truncated 플래그를 전 조립 사실에 반영 + truncated=한도 트리거**: 위 §Risks 2 참조. 스펙의 size 사실 반영
   지시를 최소가 아닌 일관 적용으로 확장(결정 4 정직성), 한도 자체를 PARTIALLY_SUCCEEDED 유입으로 본다(판정 기준
   "수집 오류/한도/실패 유무").
4. **fact 조립 중복 → first-wins 드롭 + warning**: 탐지기 category(manifest/dependencies/documentation/testing/ci/git)
   와 orchestration category(structure/languages/size)는 구성상 상호배타라 충돌은 프로그래밍 오류뿐 — 먼저 온
   (탐지기) fact가 이기고 run은 계속된다(스펙 "동일 키 2회 upsert 금지"). `_assemble_facts`에서 (category, fact_key)
   seen-set으로 드롭. 단위 테스트로 고정.
5. **예상 외 예외 → FAILED run**: 위 §Risks 3 참조. traceback 로깅(run id만, 내용 미출력)+rollback+FAILED.
6. **commit_sha 방어적 40-hex 재검사**: collector가 권위 있는 검증자(P3-1 결정 9)이나 스펙 "이상 sha를 run 컬럼에 통과
   시키지 않음"을 로컬에서 보장하기 위해 `_SHA_40_HEX`(collector pinned 패턴 미러)로 재검사. PRESENT지만 malformed면
   warning + None.
7. **워크스페이스 루트 해석 헬퍼 중복(4줄)**: `repository_clone._resolve_workspace_root`는 private이고 무접촉이라
   import 대신 관상 중복(상대 경로를 repo 루트에 기준 — cwd 무관). 관행 보존.
8. **`runner` 주입 파라미터 없음**: 스펙이 진입점 시그니처를 고정(`run_analysis(session, settings, repository_id)`)
   했으므로 P2-3의 runner seam 대신 확립된 모듈 attribute monkeypatch seam(P3-3 패턴)을 단위 테스트에 사용. 고정
   시그니처 보존.
9. **픽스처 `write_file` 정확 바이트 기록**: Windows 텍스트 모드의 `\n`→`\r\n` 변환이 바이트 카운트 ground truth를
   흐뜨림(개발 중 fixture 1 code_bytes 불일치로 실측 발견) → str도 `encode("utf-8")` 후 `write_bytes`로 정확 기록.
   크로스플랫폼 결정론적 대조 보장. (git autocrlf는 워킹트리 파일을 scanner가 읽는 바이트에 영향 없음 — 실측 확인.)
10. **fact_key 어휘(pinned 모듈 상수, P3-3 관행 미러)**: structure — `structure.directories`/`structure.symlinks`;
    languages — `languages.<lang>`( LANGUAGE_BY_EXTENSION 값 + `other`, 정렬 순, 카운트+code_bytes만·비중 없음);
    size — `size.total_files`/`size.total_bytes`/`size.binary_files`/`size.oversized_files`. 전 사실
    `source_type=STATIC_ANALYSIS`·availability=PRESENT(통계는 항상 수집 가능). 탐지기 category의 pinned key와
    상호배타. languages는 "카운트+전체량만"(§7.4 — PRD FR-03 언어 비중은 Phase 5에서 카운트로 파생).