# Phase 3-2: 스캐너 코어 — 파일 트리·통계·언어 감지·한도 — Implementer Report

- Task ID: task_f357fa26174f
- Dispatch ID: ctx_96c9b92e145a
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

순수 수집기(collectors)만 구현했다 — DB 영속화(P3-1), 오케스트레이션(P3-4), 매니페스트/문서/테스트/CI 탐기(P3-3)는 범위 밖.
`scan_repository(repo_path) -> ScanResult` 하나짜리 스캐너 코어를 작성했다: 제외 디렉토리 16종 상수(`.git` 포함, 이름 기준·임의 깊이),
symlink/junction 미추적(기록만, 가리키는 방향 무관), `MAX_FILES=10_000` 절단(truncated 플래그), `MAX_CONTENT_BYTES=1 MiB` 콘텐츠 읽기 한도,
NUL 스니핑(앞 8 KiB)+확장자 목록 이진 판정, UTF-8 디코딩 실패 → 이진 취급+플래그, 언어별 원시 카운트(확장자 매핑 baseline 19종 + other 버킷 + 확장자별 카운트),
통계(파일/바이트/디렉토리/빈 디렉토리/이진/초과/top-10 최대 파일). 출력 경로는 전부 저장소 루트 기준 상대 POSIX 문자열(절대경로 미노출).
코드는 바이트만 읽고 아무것도 실행하지 않으며 네트워크 import가 정적 가드 테스트로 고정된다.

신규 테스트 52건(49 passed + 3 skipped) 추가 — 전체 pytest **263 passed, 4 skipped, 0 failed**(공유 트리 기준; 시작 시점 baseline은 193 passed+1 skipped=194 collect였고,
병행 P3-1 워커가 도메인/영속화 테스트 21건을 공유 트리에 추가해 현재 267 collect — 내 변경은 P3-1 경로 무접촉, 전체 스위트 통과로 상호 무손상 확인).
`ruff check .` / `ruff format --check .` / `pip install -e ".[dev]"` 전부 exit 0. commit/push는 하지 않았다(Coordinator 수행 범위).

### 관례 결정 기록 (AGENTS.md 규칙 7 — 기존 관례 부재 지점은 smallest choice)

1. **filesystem 패키지**: 태스크가 owned path로 지정한 `app/infrastructure/filesystem/**`를 최소 구성으로 생성 — 헬퍼 1개(`relative_posix_path`).
   상대 POSIX 출력 규율은 P3-3/P3-4의 Evidence 파일 경로에서도 재사용되므로 스캐너 내부가 아니라 infrastructure 헬퍼로 분리.
2. **`BINARY_EXTENSIONS`**: 태스크가 "확장자 목록"만 언급하고 집합을 명시하지 않음 → 이미지/아카이브/컴파일 산출물/폰트/미디어/PDF/DB의 최소 합리 집합으로 결정하고
   테스트로 고정(`test_binary_extensions_constant_pinned`). NUL 스니핑이 목록 외 이진 파일을 잡으므로 목록은 fast path일 뿐.
3. **콘텐츠 제외 사유 어휘**: 태스크 지정 3종(`oversized`/`binary`/`encoding_failed`) + 워커 확장 1종(`read_failed`).
   읽기 실패는 collection 실패이지 부재가 아니므로 §7.4 결정 3에 따라 사유로 기록(상류 UNKNOWN 근거).
4. **사유 우선순위**: `oversized`(stat만으로 판정, 콘텐츠 미읽음) > `binary`(확장자 fast path, 미읽음) > NUL 스니핑 > 디코딩 실패 > `read_failed`.
   초과 파일은 콘텐츠를 읽지 않으므로 `is_binary`는 확장자 판정만 받음(기록된 설계 동작).
5. **`encoding_failed`는 `is_binary=True`** — 태스크 원문 "인코딩 실패 → 이진 취급 + 플래그"를 충실히 반영. 실패는 절대로 부재로 취급하지 않음.
6. **언어별 통계 해석**: `language_counts[lang].files` = 구조적 카운트(이진/초과 파일 포함 — 언어 감지는 확장자 기반 구조 사실),
   `code_bytes` = 콘텐츠 읽기 가능분만(태스크 "콘텐츠 읽기 가능분만" 절의 의미 대상). 제외 파일은 code_bytes에 0 기여 — 상류 UNKNOWN 근거.
7. **무확장자 파일**(`LICENSE`/`Makefile`/`.gitignore`): other 버킷 + `other_extensions["(none)"]` 센티널 키(`NO_EXTENSION_KEY`). PurePath suffix가 leading-dot 이름을 확장자로 보지 않는 점을 반영.
8. **Windows junction**: junction은 `is_symlink()==False`로 보고되므로 `entry.is_junction()`(3.12+, 3.13 필수 요건)로 함께 잡아 link로 취급(기록+미추적).
   symlink 대상 절대경로는 기록하지 않음(저장소 밖 절대경로 노출 금지) — `points_outside` 불리언만.
9. **결정론적 출력**: 정렬된 DFS 순회, `files`/`symlinks`는 경로순, `largest_files`는 (크기 내림차순, 경로), 매핑 키 정렬, `errors`는 순회 순서. 같은 트리 → 같은 결과(재현성, ARCHITECTURE §7).
10. **로거 없음**: 스캐너는 순수 수집기 — 실패는 `ScanResult.errors`/제외 사유로 반환하고 로깅은 P3-4가 (§7.4 결정 6).
11. **`ScanError` 어휘**: `directory_read_failed`/`stat_failed`/`unsupported_entry` — 기록만 하고 드롭하지 않음(§7.4 결정 3).
12. **절단 의미**: `files`는 최대 `MAX_FILES`건 보관, 순회상 (MAX_FILES+1)번째 파일에서 `truncated=True` 후 중단. 정확히 `MAX_FILES`건이면 `truncated=False`(경계 테스트로 고정).
13. **루트 검증**: 부재 → `FileNotFoundError`, 디렉토리 아님 → `NotADirectoryError`. 워크스페이스 경계 검증은 호출자 책임(P2 `resolve_repo_path`/P3-4) — 스캐너는 link 미추적 + 상대 POSIX 출력만 강제.
14. **MAX_FILES 테스트 방식**: monkeypatch 대신 실 파일 10,001건 생성(실측 ~2.5s) — 상수 자체에 대한 정직한 경계 검증. 정확 한도(10,000건, 미절단) 경계 테스트도 별도 포함.
15. **symlink skipif + junction 보강**: 이 머신은 symlink 생성 거부(ERROR 1314) → symlink 테스트 3건 skipif(기존 `test_workspace_paths.py` 관례 동일).
    태스크의 "로직 리뷰 보강" 요구에 대응해 privilege 불필요한 junction(`mklink /J`) 기반 테스트 2건이 이 머신에서 실제로 돌아 동일한 로직(외부 미진입/내부 기록+미순회)을 고정.
16. **테스트 중 Windows 대소문자 함정 수정**: 첫 실행에서 `Main.RS`가 `main.rs`를 덮어써(파일명 대소문자 무시 FS) 실패 1건 → base name를 다르게(`Alpha.RS`) 수정. 스캐너 결함이 아닌 테스트 작성 실수였고 주석으로 기록.

## ScanResult 출력 shape (P3-3/P3-4 소비 계약)

`files`(ScannedFile: path·size_bytes·language·extension·is_binary·content_excluded_reason), `total_files`, `total_bytes`,
`directories_count`, `empty_directories_count`(재귀 기준: 파일 후손 없는 디렉토리), `binary_count`, `oversized_count`, `truncated`,
`language_counts`(lang → LanguageStat(files, code_bytes)), `other_extensions`(확장자별 카운트, 무확장자 `(none)`),
`largest_files`(top 10 FileStat: path·size_bytes), `symlinks`(SymlinkRecord: path·points_outside), `errors`(ScanError: path·kind),
`excluded_dirs_applied`(적용된 제외 상수 튜플), `skipped_dirs_count`(스킵된 디렉토리 인스턴스 수), `content_excluded_counts`(사유별 카운트).
모든 경로는 상대 POSIX. `truncated=True`이면 전 통계는 부분치 — 상류는 UNKNOWN 처리 의무.

## Files

- `backend/app/infrastructure/filesystem/__init__.py`: 신규 — re-export(`relative_posix_path`).
- `backend/app/infrastructure/filesystem/paths.py`: 신규 — 루트 기준 상대 POSIX 경로 헬퍼(`PurePath.relative_to` 내장 containment).
- `backend/app/infrastructure/analyzers/__init__.py`: 신규 — 스캐너 코어 re-export(git 패키지 관례).
- `backend/app/infrastructure/analyzers/languages.py`: 신규 — baseline 확장자→언어 매핑 상수(19종), `detect_language`, other/none 키.
- `backend/app/infrastructure/analyzers/scanner.py`: 신규 — 한도 상수(`MAX_FILES`/`MAX_CONTENT_BYTES`/`NUL_SNIFF_BYTES`), 제외 목록, 이진 확장자, dataclass 6종, `scan_repository`(반복 스택 DFS), `_inspect_file`, 결과 조립.
- `backend/tests/test_file_scanner.py`: 신규 19건 — 제외/상대POSIX/이진(NUL·확장자·인코딩)/symlink 3건(skipif)/junction 2건/통계 정확값/top-10/빈 저장소/루트 검증/실행 미발생 trap/순수 stdlib import 가드.
- `backend/tests/test_language_detection.py`: 신규 26건 — 매핑 전수 고정(19 parametrize 포함)/other 버킷/무확장자 none/대소문자/code_bytes 가독분만/키 정렬.
- `backend/tests/test_analysis_limits.py`: 신규 7건 — 상수 3종 고정/절단+정지점/정확 한도 경계/초과 파일 통계 전용/1 MiB 경계(== 읽기 가능, > 초과).

## Verification

cwd `backend/`, 전부 실측.

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS (exit 0) | install 완료, 신규 의존성 없음(표준 라이브러리만) |
| `.venv/Scripts/ruff.exe check .` | PASS (exit 0) | "All checks passed!" (초기 I001 1건 auto-fix, PLW1510 1건 `check=False` 수동 보강) |
| `.venv/Scripts/ruff.exe format --check .` | PASS (exit 0) | "55 files already formatted" (초기 8파일 reformat 후 클린) |
| `.venv/Scripts/python.exe -m pytest` | PASS (exit 0) | **263 passed, 4 skipped, 1 warning** (warning은 Starlette TestClient httpx2 — 기존 외부 제약, PROJECT_CONTEXT 7.2 결정 10) |
| 신규 3개 테스트 파일 단위 실행 | PASS | 49 passed + 3 skipped(symlink OS 거부) — junction 테스트 2건은 실제로 실행되어 통과 |
| 기존 테스트 유지 | PASS | 시작 baseline 193 passed+1 skipped 전부 유지(공유 트리에 P3-1 병행 추가분 포함 267 collect, 0 failed) |
| 실트리 smoke (`scan_repository(Path('app'))`) | PASS | 37 files/123,202 bytes/15 dirs/16 skipped(`__pycache__` 16 실측과 일치)/errors 0/symlinks 0, 경로 전부 상대 POSIX |
| 무접촉 확인 | PASS | `git diff --stat` 수정 추적 파일은 `backend/alembic/env.py`(P3-1 소유)뿐 — 내 변경은 전부 owned path 내 신규 파일 |

## Acceptance criteria

- [x] 파일 트리 스캔 + 제외 디렉토리 상수(16종) 테스트 고정 — `test_scan_excludes_standard_directories`, `test_excluded_dirs_constant_pinned`
- [x] symlink/junction 미추적(외부 미진입, 내부 기록+미순회) — symlink 3건 skipif + junction 2건 실측 통과
- [x] `MAX_FILES=10_000` 절단 + `truncated` 플래그 + 정지점 결정론 — `test_truncation_at_max_files`(10,001 실파일), `test_no_truncation_at_exact_limit`
- [x] 이진 판정(NUL 8KiB 스니핑 + 확장자 목록) — `test_nul_sniff_marks_binary`, `test_nul_sniff_window_is_first_8k`, `test_binary_extension_fast_path`
- [x] `MAX_CONTENT_BYTES=1 MiB` — 초과 파일은 통계만, 콘텐츠 파싱 없음 — `test_oversized_file_counted_in_stats_only`, `test_content_limit_boundary`
- [x] 인코딩 실패 → 이진 취급+플래그(부재 아님) — `test_undecodable_content_treated_as_binary`
- [x] 통계 정확 카운트(파일/바이트/디렉토리/이진/초과/빈 디렉토리/top-10) — `test_statistics_exact_counts`, `test_largest_files_capped_at_top_10`
- [x] 언어 감지 baseline 전수 매핑 + other 버킷 + 확장자별 카운트 + code_bytes는 가독분만 — `test_language_detection.py` 26건
- [x] 상대 POSIX 경로(절대경로 미노출) — `test_paths_are_root_relative_posix`(전 출력 리스트 검사)
- [x] 스캐너 무실행·네트워크 0 — trap 파일 테스트 + 순수 stdlib import 정적 가드
- [x] 신규 의존성 없음(표준 라이브러리만), owned path 외 무접촉, commit/push 없음

## Risks and limitations

- **symlink 테스트가 이 머신에서 skip**(OS symlink 생성 거부, ERROR 1314) — junction 기반 테스트가 동일한 로직을 대체 고정하지만 directory junction만 생성 가능(file junction은 privilege 필요). 로직 리뷰로 보완: link는 가리키는 방향과 무관하게 항상 기록+미추적.
- **에러 경로 3종(`directory_read_failed`/`stat_failed`/`unsupported_entry`)은 Windows에서 이식적으로 재현 불가**(perm denied/FIFO) — 행위 테스트 대신 코드 리뷰 + import 가드로 커버.
- **TOCTOU**: stat 크기와 콘텐츠 읽기 사이에 파일이 변경될 수 있음(로컬 신뢰 워크스페이스 가정 하 수용).
- **디코딩 검증 비용**: `content.decode("utf-8")`는 throwaway 문자열을 생성(파일당 ≤1 MiB) — MVP 규모에서 충분.
- **스위트 시간**: 절단 경계 테스트 2건이 ~5s 추가(전체 ~14s) — 한도 정확성 대 트레이드오프, 수용.
- **공유 트리 병렬 작업**: P3-1이 동일 트리에 도메인/영속화 코드·테스트를 추가 중(내 paths 무접촉, 전체 스위트는 진행 중 코드 포함해 통과). baseline 카운트는 공유 트리 현재 값 기준(267 collect)으로 기록.

## Remaining work

- P3-3(매니페스트/문서/테스트/CI 탐기 + git 이력)·P3-4(오케스트레이션 + 5 fixture 검증)가 `ScanResult`를 소비 — 이 태스크 범위 밖.
- commit/push는 Coordinator 수행(워커 금지 범위).
- 결정 필요 사항 없음 — 위 결정 기록 1-16은 전부 smallest-choice/worker 결정이며 이견 시 Coordinator 조정 가능(특히 결정 2 `BINARY_EXTENSIONS` 집합, 결정 3 `read_failed` 확장, 결정 6 언어 통계 해석).