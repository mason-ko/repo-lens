# Phase 2-1: Git CLI 인프라 + Workspace 경로 검증 (backend) — Implementer Report

- Task ID: task_ae57372dc1b3
- Dispatch ID: ctx_11c6eedeef56
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`backend/app/infrastructure/git/` 신규 패키지로 Phase 2 클론 서비스(P2-3가 소비할) 기반 인프라를
구축했다. 클론 오케스트레이션/API는 만들지 않았다(태스크 범위 준수).

**runner.py** — `run_git(args, *, cwd, token, timeout, executor) -> GitResult`:
- subprocess **인자 배열** 전용, `shell=False` 명시, `capture_output`/`text`/`check=False` 명시.
  호출자는 git 서브커맨드 인자만 넘기고 **runner가 `git` 실행파일명 자체를 prepend**한다
  (`GIT_EXECUTABLE` 상수) — 실행파일 소유권을 runner가 가져 `GitNotFoundError` 의미가 정확해진다
  (missing binary는 항상 git). 문자열 명령은 executor 도달 전 `GitRunnerError`로 거부.
- env: `os.environ` 사본 + `GIT_TERMINAL_PROMPT=0` **항상**. 토큰 요청(비어있지 않을 때) 시에만
  `GIT_CONFIG_COUNT=1` / `GIT_CONFIG_KEY_0=http.extraheader` /
  `GIT_CONFIG_VALUE_0=Authorization: Bearer <token>` — argv에 토큰 없음(테스트로 검증).
- 출력: 스크러빙(토큰 값 → `***`) 후 64KiB truncation(`MAX_OUTPUT_CHARS`) — **순서가 핵심**:
  스크러빙이 잘라내기 전에 수행돼야 경계에 걸친 토큰이 완전 치환된다(경계 테스트로 고정).
  빈 토큰은 스크러빙 스킵(`str.replace("", "***")` 문자 폭주 방지).
- timeout → 프로세스 kill(subprocess.run 시맨틱) + `timed_out=True` + `exit_code=None`
  (부분 출력은 스크러빙 후 반환). git 바이너리 없음 → 전용 예외 `GitNotFoundError`
  (P2-3가 `GIT_NOT_FOUND`로 매핑 가능한 구별 신호).
- executor callable 주입 가능(기본 `subprocess.run`) — 단위 테스트 결정성.
- 상수: `CLONE_TIMEOUT_SECONDS = 300`, `FETCH_TIMEOUT_SECONDS = 120` (모듈 상수, 설정 키 미추가).

**paths.py** — `validate_segment` / `resolve_repo_path` / `build_clone_url`:
- 세그먼트: non-empty + `.`/`..` 거부 + 문자집합 `fullmatch`. **전체 문자열 매치는 `fullmatch`로
  구현**(스펙 원문 `^[...]+$` + `match()`의 trailing-newline 구멍 차단 — Python `$`는 마지막
  개행 직전에도 매치되어 `"repo\n"`이 통과; 태스크 자체의 "제어문자 거부" 규칙과 모순. 아래
  결정 #2 참조). 셸 메타문자/슬래시/역슬래시/NUL/제어문자/비ASCII는 문자집합 하나로 거부.
- `resolve_repo_path`: 세그먼트 검증 → `Path.resolve()`(symlink 추적) → realpath 포함 관계
  (`is_relative_to`) 검사 — traversal·symlink escape 방어. 디렉토리 생성 안 함(P2-3 소유).
- `build_clone_url`: `https://github.com/<owner>/<name>.git` — 검증된 세그먼트에서만 구성,
  API `clone_url`은 git에 넘기지 않는다(§7.3 결정 3).
- typed 오류 계층(github client 관행 미러): `GitPathError` ← `InvalidSegmentError`(→`INVALID_NAME`
  매핑 후보), `WorkspacePathError`; `GitRunnerError` ← `GitNotFoundError`.

**실 git 통합 테스트가 잡아낸 설계 결함(수정 완료)**: 최초 구현은 인자를 subprocess.run에
직접 전달했으나, 통합 테스트(로컬 clone)에서 `WinError 2`(지정된 파일을 찾을 수 없음) 관측 —
`["clone", ...]`의 args[0]이 실행파일로 해석되는 버그. fake executor 단위 테스트는 spawn을
하지 않아 이 층위가 잡을 수 없었고, 실 git 통합 테스트가 잡았다. 수정: runner가 `git`을
prepend(위 Contract). 재실행 후 통합 테스트 PASSED.

**테스트**: 신규 92케이스(91 passed + 1 skipped) + 기존 52 전부 유지 = 총 144 collected
(143 passed, 1 skipped). skipped는 symlink escape 테스트 — 이 OS가 symlink 생성 거부
(WinError 1314, 실측)이며 태스크 스펙이 미리 허용한 경로("OS가 symlink 생성 거부하면 skipif").

commit/push 하지 않았다. 작업 트리에 `frontend/**` 변경이 보이나 **동시 dispatch(Wave 1)의
산출물로 내 변경이 아님** — 내 변경은 아래 Files의 backend 신규 경로뿐(무접촉 경로 git status로
확인: 기존 테스트/API/application/domain/core/pyproject 변경 0건).

## Files

- `backend/app/infrastructure/git/__init__.py`: 신규 — 퍼블릭 API re-export 12종
  (run_git, GitResult, GitNotFoundError, GitRunnerError, GitPathError, InvalidSegmentError,
  WorkspacePathError, validate_segment, resolve_repo_path, build_clone_url,
  CLONE_TIMEOUT_SECONDS, FETCH_TIMEOUT_SECONDS). github 패키지 관행 미러.
- `backend/app/infrastructure/git/runner.py`: 신규 — 위 runner Contract 전체(210행).
- `backend/app/infrastructure/git/paths.py`: 신규 — 위 paths Contract 전체(109행).
- `backend/tests/test_git_runner.py`: 신규 — 테스트 함수 19개(단위 17 + 실 git 통합 2).
- `backend/tests/test_workspace_paths.py`: 신규 — 테스트 함수 8개, parametrized 포함 73케이스.
- `.orca/state/reports/task_ae57372dc1b3-implementer.md`: 본 보고서.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` (cwd backend/) | PASS | exit 0 — 최종 상태에서 무파이프 실측 |
| `.venv/Scripts/ruff.exe check .` | PASS | exit 0, "All checks passed!" (무파이프 실측) |
| `.venv/Scripts/ruff.exe format --check .` | PASS | exit 0, "39 files already formatted" (무파이프 실측) |
| `.venv/Scripts/python.exe -m pytest` | PASS | exit 0, "143 passed, 1 skipped, 1 warning in 1.78s" (무파이프 실측) |
| 기존 테스트 52건 유지 | PASS | 변경 전 baseline 실측 "52 passed, 1 warning in 1.25s"; 최종 143 passed = 52 기존 + 91 신규; 기존 테스트 파일 git status 변경 0건 |
| 신규 테스트 파일별 | PASS | `test_git_runner.py` "19 passed in 0.54s"; `test_workspace_paths.py` "72 passed, 1 skipped in 0.10s" |
| 실 git 통합 (로컬 clone→fetch→ff-only merge) | PASS | `test_local_clone_fetch_ff_only_merge_roundtrip` PASSED, `test_clone_of_missing_local_path_returns_failure_result` PASSED — git 2.52.0.windows.1, tmp_path 합성 픽스처, 네트워크 0/토큰 0/저장소 코드 실행 0 |
| symlink escape 테스트 | SKIPPED | WinError 1314 실측(이 OS symlink 생성 거부) — 스펙 허용 경로; 포함 관계 로직은 코드 리뷰로 확인, symlink 허용 환경에서 실행됨 |
| `shell=True` 코드 사용 0건 | PASS | grep 실측: 매치는 runner.py docstring 금지 문구 1건(+컴파일된 .pyc)뿐; 호출부는 `shell=False` 명시(runner.py:139) |
| 시크릿 스캔 | PASS | 신규 3개 파일 grep(ghp_*/github_pat_/AKIA/BEGIN 키 패턴): 합성 `FAKE_TOKEN`(테스트 상수, "never a real token" 주석) 외 0건 |
| Owned paths 준수 | PASS | `git status --short -- backend/`: `?? backend/app/infrastructure/git/`, `?? backend/tests/test_git_runner.py`, `?? backend/tests/test_workspace_paths.py`뿐; 무접촉 경로(api/application/domain/main/core/pyproject/alembic/frontend/docs/.env*) 내 변경 0건 — frontend/** 변경은 동시 dispatch 산출물(무접촉) |
| 디버깅 산출물 정리 | PASS | 임시 `tests/test_debug_spawn_tmp.py` (원인 진단용) 삭제 실측 — git status에 잔존 0건 |

## Acceptance criteria

- [x] 안전한 git CLI runner — 인자 배열 전용, `shell=True` 금지, executor 주입 — runner.py
  `run_git`(shell=False/capture_output/text/check=False 명시) + 단위 테스트
  `test_arguments_reach_executor_as_array_with_shell_disabled`, `test_command_string_is_rejected_before_execution`
- [x] `GitResult` shape (exit_code/stdout/stderr/timed_out) — dataclass +
  `test_git_result_shape`, `test_nonzero_exit_returns_result_without_raising`,
  `test_timeout_returns_timed_out_result_with_scrubbed_partial_output`(exit_code=None 관측)
- [x] 환경변수 구성 — `os.environ` 사본 + `GIT_TERMINAL_PROMPT=0` 항상, 토큰은 요청 시에만
  `GIT_CONFIG_*`(http.extraheader), argv에 토큰 없음 — 4개 env 테스트 +
  `test_token_never_appears_in_argv` 전부 PASSED
- [x] 출력 스크러빙 + truncation — `test_output_is_scrubbed_when_stdout_or_stderr_contains_token`,
  `test_output_truncated_at_64k`, `test_token_straddling_truncation_boundary_is_fully_scrubbed`(순서
  계약 고정), `test_scrubbing_skipped_for_empty_token` 전부 PASSED
- [x] git-missing 구별 신호 + timeout kill — `GitNotFoundError` 전용 예외 +
  `test_missing_git_binary_raises_not_found`; timeout은 `timed_out=True` 결과 플래그 +
  `test_timeout_returns_timed_out_result_with_scrubbed_partial_output` PASSED
- [x] `validate_segment` — `^[A-Za-z0-9._-]+$`(fullmatch 구현), `.`/`..`/빈값/NUL/제어문자 거부 —
  safe 8케이스 + reject 37케이스(셸 메타문자/슬래시/백슬래시/절대경로/제어문자/비ASCII 포함) 전부 PASSED
- [x] `resolve_repo_path` — realpath 포함 관계, traversal 거부 — `../`, 절대경로, `..\`, owner/name
  양쪽 16케이스 PASSED; symlink escape 테스트는 이 OS에서 skip(스펙 허용), 로직은 코드 리뷰 확인
- [x] `build_clone_url` — `https://github.com/<owner>/<name>.git`, 세그먼트 검증, API clone_url 미사용 —
  shape + reject 8케이스 PASSED
- [x] 상수 `CLONE_TIMEOUT_SECONDS=300`/`FETCH_TIMEOUT_SECONDS=120` — `test_timeout_constants_match_contract` PASSED
- [x] 실 git 통합 테스트(안전) — 로컬 파일 경로 clone/fetch/ff-only merge + GitResult shape, 네트워크
  0·토큰 0·합성 픽스처 — 2건 PASSED(위 Verification)
- [x] 기존 테스트 52건 전부 유지 통과 — 위 Verification baseline 행
- [x] `ruff check .` + `ruff format --check .` 클린 — 위 Verification (exit 0 각각)
- [x] Command contract 4종 전부 exit 0 (cwd backend/) — 위 Verification 4행 (무파이프 실측)

## Worker decisions (태스크 재량 범위 내 — 제품 오너 승인 불요, QA 확인용 기록)

1. **Runner가 `git` 실행파일명 소유**(`GIT_EXECUTABLE` prepend, 호출자는 서브커맨드 인자만):
   GitNotFoundError 의미 정확화 + 임의 실행파일 오염 방지. 최초 구현의 직접 전달 방식은 통합
   테스트가 WinError 2로 잡아 수정(위 Summary) — 실 git 통합 층위의 존재 가치 실측 근거.
2. **`fullmatch` 구현(스펙 원문 `$`+match 대안)**: Python `$`는 trailing newline 직전 매치 —
   `"repo\n"`이 리터럴 정규식을 통과해 태스크 자체의 "제어문자 거부" 규칙과 모순. fullmatch가
   스펙 의도(문자집합 외 전부 거부)를 정확히 구현. paths.py 상시 주석으로 기록.
3. **스크러빙→truncation 순서**: 경계 걸침 토큰 완전 치환(위 테스트). 순서 뒤집으면 prefix 유출 —
   경계 테스트가 두 구현을 구분한다(`endswith("***")` + prefix 부재).
4. **`check=False`/`shell=False` 명시**: ruff 기본 규칙 `PLW1510`이 `subprocess.run`에 explicit
   check를 요구함(프로브로 실측) — 태스크 Contract의 shell=False 명시와 함께 의도 문서화.
5. **typed 오류 계층 + 모듈 분리**(runner/paths/__init__ 3파일): github 클라이언트의 typed error
   관행 미러, ARCHITECTURE §4 `infrastructure/git/` 폴더와 정합. 파일 구성은 태스크 재량
   ("내부 파일 구성은 자유").

## Risks and limitations

- **symlink 포함 관계 미실행(이 머신)**: WinError 1314로 스킵 — 스펙 허용 경로이나, 이 환경에서
  `WorkspacePathError` 경로는 실측 검증되지 않음. 로직은 3줄(`resolve`+`is_relative_to`)이며
  symlink 허용 환경(CI/개발자 모드)에서 자동 실행됨. 잔여 리스크로 기록.
- **GitNotFoundError가 cwd 관련 FileNotFoundError도 매핑**(POSIX에서 존재하지 않는 cwd):
  docstring에 문서화 — P2-3는 git 실행 전 `resolve_repo_path`로 경로를 검증해야 함(그 역할).
- **Windows timeout은 직계 자식만 kill**: git이 spawn한 손자 프로세스가 남을 수 있음
  (subprocess.run 시맨틱) — MVP 규모 허용, Known limitation으로 기록.
- **`MAX_OUTPUT_CHARS`는 문자 기준**(text 모드): ASCII/UTF-8 git 출력에서 문자≈바이트 근사 —
  runner.py 주석 기록.
- **`run_git` timeout 기본값 None**(무제한): 호출자가 모듈 상수를 전달해야 함(§7.3 결정 7) —
  docstring에 강제 문서화. P2-3가 상수를 사용하는 것이 이 태스크 범위 밖.
- **기존 StarletteDeprecationWarning**(httpx): §7.3 결정 10 carryover — 본 태스크 무관, 신규 경고 0건.
- **작업 트리 `frontend/**` 변경**: 동시 dispatch 산출물(내 무관) — Coordinator state sync 시
  경로 지정 commit 권장(`git add -A`는 동시 Worker 파일 흡수 위험).

## Remaining work

- 본 태스크 잔여 작업 없음. 후속(범위 밖): P2-3가 본 인프라를 소비해 클론 오케스트레이션/API를
  구현 — 오류 코드 매핑(`GitNotFoundError`→`GIT_NOT_FOUND`, `InvalidSegmentError`→`INVALID_NAME` 등
  §7.3 enum), PRIVATE+빈 토큰 사전 검사, timeout 상수 적용, 중복 방지(§7.3 결정 5).