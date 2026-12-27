# Phase 3-3.1 (마이크로 픽스): P2-1 git runner UTF-8 디코딩 — Implementer Report

- Task ID: task_129504cbb97d
- Dispatch ID: ctx_69175b90e3c2
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

P3-3 보고서 Worker 결정 기록 6이 기록한 실제 버그를 Coordinator 지시대로 P2-1 runner 자체를 수정해 고쳤다. `run_git`의 `subprocess.run` 호출에 `encoding="utf-8"` + `errors="replace"`를 추가했다(`text=True` 유지, 최소 diff +9줄: 코멘트 7 + kwargs 2). 태스크 텍스트의 "`_run`"은 실 코드에서 `run_git` 본문의 유일한 `subprocess.run` 호출 지점을 가리킨다(별도 `_run` 헬퍼 없음) — 수정 지점은 정확히 한 곳이다. runner의 다른 시맨틱(argv 배열 `shell=False`, `GIT_CONFIG_*` 토큰 주입, `GIT_TERMINAL_PROMPT=0`, scrub-then-truncate 순서, `GitNotFoundError`, `timed_out`, `run_git` 서명/`GitResult`)은 전부 무변경 — 기존 테스트 19건이 무수정 상태로 통과함으로써 증명된다.

신규 테스트 3건 추가(비아스키 왕복, invalid UTF-8 세이프티넷, decode kwargs 고정). **수정 전 실패를 실측**했다: 3건 모두 실패(`KeyError: 'encoding'`; `assert '' == '초기 커밋 가나다'`; `assert '\ufffd' in ''`) — 빈 stdout의 실제 기제가 `_readerthread`의 `UnicodeDecodeError: 'cp949' codec can't decode byte 0x80/0xe9`(스레드가 삼킴 → `communicate()`가 `stdout=None` → `_as_text(None)` → `""` → 거짓 "최근 커밋 없음" 사실)임함을 throwaway repro로 확인했다. 수정 후 22/22 통과, 전역 스위트 386 passed + 4 skipped(baseline 383+4 + 신규 3), `test_git_history.py` 24/24 그대로 통과(P3-3 우회 무접촉). 커맨드 계약 4종 전부 exit 0 실측. commit/push 없음, worker_done 정확히 1회.

**픽스처 메커니즘 결정(태스크 기록 요구사항):** invalid UTF-8 바이트 주입은 `git commit -F` 경로가 불가하다 — 이 git for Windows(2.52.0.windows.1)는 커밋 시점에 비-UTF-8 메시지 바이트를 UTF-8로 재인코딩함을 실측했다(디스크 원바이트 `0xE9` → 저장 객체 `C3 A9`, 기본 cleanup과 `--cleanup=strip` 동일; repro2). 따라서 세이프티넷 픽스처는 **plumbing 경로**를 쓴다: 손으로 조립한 커밋 객체 바이트(원시 `0xE9` 제목)를 `hash-object -w -t commit <file>`로 저장 → `update-ref refs/heads/main <sha>` → `git log --format=%s`가 원시 바이트를 방출(repro2 실측: `b'latin-1 \xe9 byte subject\n'`) → runner의 utf-8/replace 디코드가 `'latin-1 \ufffd byte subject'` 반환(크래시 없음). 한국어 왕복 픽스처는 기존 `git_commit` 헬퍼(`-m` argv) 그대로 — git for Windows의 UTF-16 argv→UTF-8 변환이 정확함을 repro1로 확인(저장 객체에 올바른 UTF-8 `\xec\xb4\x88\xea\xb8\xb0...`).

`errors="replace"` 근거는 지시대로 수용했다(이의견 없음): strict면 디코드 실패가 `UnicodeDecodeError`로 호출자에게 전파되어 P2-3 분류를 크래시시키고, replace는 레거시 인코딩 바이트에서 치환 문자(U+FFFD)만 발생 — 사실 수집 best-effort, 분류 문자열은 영문 git 메시지라 무영향.

## Files

- `backend/app/infrastructure/git/runner.py`: 수정(+9/−0) — `run_git` 내 `subprocess.run` 호출에 `encoding="utf-8"`, `errors="replace"` 추가 + 근거 코멘트(호스트 코드페이지 디코딩의 reader-thread 크래시 → 거짓 사실, P3-3 결정 6 참조; replace는 세이프티넷). 그 외 행동 무변경.
- `backend/tests/test_git_runner.py`: 수정(+80/−0) — 신규 테스트 3건:
  - `test_subprocess_call_decodes_as_utf8_with_replace_safety_net`(단위): 기본 executor가 `text=True`+`encoding="utf-8"`+`errors="replace"`를 받음을 고정.
  - `test_non_ascii_commit_subject_roundtrips_through_log`(실 git): 한국어 제목 "초기 커밋 가나다" 커밋 → `log --format=%s` 정확 복호화 고정.
  - `test_invalid_utf8_commit_bytes_are_replaced_not_raised`(실 git, plumbing 픽스처): 원시 `0xE9` 바이트 커밋 객체 → `log -1 --format=%s`가 U+FFFD 치환 포함 출력 반환, `UnicodeDecodeError` 전파 없음 고정.
  - 기존 테스트 19건 무수정 유지(파일 끝 append + 단위 섹션 삽입뿐).
- 무접촉 확인: `git status --short`상 변경은 소유 경로 2건뿐 — `analyzers/**`(포함 `git_history.py`의 `_utf8_executor`/`_default_runner`), `git_history.py`, `application/**`, `domain/**`, `api/**`, `core/**`, `alembic/**`, `frontend/**`, `docs/**`, `.env*` 일체 미수정.
- `.orca/state/reports/task_129504cbb97d-implementer.md`: 본 보고서.
- throwaway repro 2건(저장소 외부 `%TEMP%\orca_repro_task129504\`, 커밋 대상 아님): 수정 전 기제/메커니즘 규명용.

## Verification

| Command/check (cwd `backend/`) | Result | Evidence (실측) |
|---|---|---|
| baseline 전역 pytest(수정 전) | PASS | `383 passed, 4 skipped, 1 warning in 11.62s` — 태스크 명시 baseline과 일치 |
| **수정 전** `pytest tests/test_git_runner.py -q` | FAIL(의도) | `3 failed, 19 passed` — 신규 3건 실패: `:126 KeyError: 'encoding'` / `:424 assert '' == '초기 커밋 가나다'` / `:467 assert '\ufffd' in ''`. 부수 증거: `_readerthread`의 `UnicodeDecodeError: 'cp949' codec can't decode byte 0x80 in position 45`(한국어) 및 `byte 0xe9 in position 8`(latin-1) — 스레드 크래시가 삼켜져 빈 stdout |
| throwaway repro1(수정 전 기제 확인) | PASS | buggy read(text=True, no encoding): `rc=0 stdout=None` + reader-thread UnicodeDecodeError(0x80 pos 16) → `_as_text(None)=""` → 거짓 사실 기제 확정. fixed read: `'초기 커밋 가나다\n'` 왕복 성공. `-m` argv의 저장 객체 바이트가 올바른 UTF-8임 확인 |
| throwaway repro2(픽스처 경로 규명) | PASS | `git commit -F`는 원시 `0xE9`를 `C3 A9`로 재인코딩(기본/strip 동일) → 불가. plumbing(`hash-object -w -t commit` + `update-ref`)은 원시 `0xE9` 저장, `git log` 원시 바이트 방출(`b'latin-1 \xe9 byte subject\n'`), utf-8/replace 디코딩 `'latin-1 \ufffd byte subject'` 확인. 머신 git config에 i18n 설정 없음(`core.autocrlf=true`만) |
| **수정 후** `pytest tests/test_git_runner.py -q` | PASS | `22 passed in 0.85s` (기존 19 + 신규 3), thread-exception warning 0 |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 — `Successfully installed repolens-backend-0.1.0`(pip 업그레이드 notice만) |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` exit 0 |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `67 files already formatted` exit 0 |
| `.venv/Scripts/python.exe -m pytest`(전역 최종) | PASS | `386 passed, 4 skipped, 1 warning in 11.76s` exit 0 — baseline 383+4 유지 + 신규 3. warning은 기존 fastapi/starlette testclient deprecation(무관) |
| `pytest tests/test_git_history.py -q`(P3-3 우회 무수정 증명) | PASS | `24 passed in 3.27s` exit 0 — `_utf8_executor`/`_default_runner` 무접촉 그대로(신규 kwargs는 `_utf8_executor`가 동일 값으로 덮어쓰는 멱등 경로 — 행동 변경 없음) |
| `git status --short` + `git diff --stat` 소유 범위 | PASS | 변경은 소유 2파일뿐(+89/−0, 삭제 없음 = 기존 테스트 무수정). 시크릿 없음, 토큰/authorization 헤더 로깅 없음 |
| 줄끝 일관성 | PASS | `git ls-files --eol`: 수정 파일·무접촉 파일 모두 `i/lf w/lf` — LF/CRLF warning은 시스템 `core.autocrlf=true`의 기존 노이즈(저장소 규율과 충돌 없음) |

테스트가 고정하는 동작: 기본 executor가 UTF-8 디코드 kwargs를 받음(단위); 비아스키(한국어) 커밋 제목이 `log --format=%s`를 통과해 바이트 단위로 정확히 복호화됨(실 git); 비-UTF-8 바이트 커밋 객체가 `UnicodeDecodeError` 없이 U+FFFD 치환 출력을 반환하고 인접 ASCII가 온전함(실 git plumbing 픽스처).

## Acceptance criteria

- [x] Fix contract 1 — `encoding="utf-8"` + `errors="replace"` 추가, `text=True` 유지, 최소 diff(+9줄), replace 근거 수용(이의견 없음, §Summary 기록)
- [x] Fix contract 2 — runner 시맨틱 전부 보존: argv 배열(`shell=False`), `GIT_CONFIG_*` 토큰 주입, `GIT_TERMINAL_PROMPT=0`, scrub-then-truncate 순서, `GitNotFoundError`, `timed_out`, `run_git` 서명/`GitResult` 무변경 — 기존 단위 테스트 19건 무수정 통과로 증명
- [x] Fix contract 3a — 비아스키 왕복 테스트: 수정 전 실패 실측(`'' == '초기 커밋 가나다'`, cp949 reader-thread 크래시 삼킴), 수정 후 통과 실측(22/22)
- [x] Fix contract 3b — invalid UTF-8 세이프티넷 테스트: 수정 전 실패 실측(`'\ufffd' in ''`, cp949가 0xe9에서 크래시), 수정 후 통과 실측(U+FFFD 치환, 무크래시); 픽스처 메커니즘(`-F` 재인코딩 실측 → plumbing 선택) 보고서 기록
- [x] Fix contract 3c — 기존 테스트 전부 유지: baseline 383+4 → 최종 386+4(순증가), `test_git_runner.py` 기존 19건 무수정 통과
- [x] Fix contract 4 — P3-3 우회 무수정: `git_history.py` 미변경(status/diff 증거), `test_git_history.py` 24/24 통과(단독 + 전역 스위트)
- [x] Command contract 4종 전부 exit 0(§Verification 실측)
- [x] 보고서 작성, commit/push 없음(금지 준수), worker_done 정확히 1회

## Risks and limitations

- **replace의 손실성:** 레거시(비-UTF-8) 인코딩 출력의 비-ASCII 문자는 원복 문자가 아닌 U+FFFD로 치환된다 — fix contract가 수용한 트레이드오프(크래시 없는 best-effort 수집 > 레거시 바이트 완전 복호). git의 기본 출력 인코딩은 UTF-8이므로 일반 경로는 무손실.
- **왕복 픽스처의 argv 의존:** git for Windows가 `-m` argv를 UTF-16→UTF-8로 변환함을 이 빌드(2.52.0.windows.1)에서 실측 확인했다. argv 변환이 다른 플랫폼에서 어긋나면 픽스처 바이트가 달라져 테스트가 **조용히가 아니라 명시적으로** 실패한다(대체 경로: plumbing). 대상 호스트에서는 문제 없음.
- **수정 전 stderr 노이즈:** pre-fix 실행 시 `_readerthread`의 삼켜진 UnicodeDecodeError가 "Exception in thread" 트레이스백으로 출력된다(pytest threadexception warning 포함) — 기존 기제의 진단 증거이며 수정 후엔 소멸(22 passed, warning 0).
- **plumbing 픽스처의 고정 타임스탬프:** author/committer 시각 `1798364664 +0900` 하드코딩(결정론적 픽스처; git은 임의의 유효 시각 허용).
- **`_utf8_executor`의 현재 역할:** runner 수정 후 P3-3 우회는 동일 값을 덮어쓰는 멱등 오버라이드가 됐다 — 태스크 지시대로 무접촉·방어 심층으로 유지(P3-4 소비 중). 장래 정리 여부는 Coordinator 판단.
- **공유 워크트리:** 검증 시점 전역 실행은 green이었으나 settlement 시점 상태는 Coordinator 확인 범위(P3-3 보고서와 동일한 단서).

## Remaining work

- 본 태스크 잔여 작업 없음 — 수정·테스트·검증·보고 전부 완료.
- Coordinator: commit/push(워커 금지). P2-3 클론 서비스(`repository_clone.py:459` 기본 runner) 등 `run_git` 소비 경로는 수정으로 자동 수혜를 받는다 — 추가 작업 불요.