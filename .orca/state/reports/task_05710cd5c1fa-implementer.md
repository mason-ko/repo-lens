# Phase 1-2: GitHub 커넥터 (인증·페이지네이션·오류 분류·토큰 비노출) — Implementer Report

- Task ID: task_05710cd5c1fa
- Dispatch ID: ctx_cc55dd64db66
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/ARCHITECTURE.md` §3(GitHub REST + PAT)·§5(Discovery — 코드 미수집)·§10(토큰/인증 헤더 로그
금지)와 `docs/PROJECT_CONTEXT.md` §7.2 결정 6·7·8에 따라 `app/infrastructure/github/` 패키지에
GitHub 저장소 목록 수집 클라이언트를 구현했다. `GitHubClient.fetch_all_repos()`는
`GET /user/repos`(`per_page=100`, `sort=full_name`)를 빈 페이지까지 루프 수집하고,
`private`→`visibility` 매핑(§7.2 결정 8), typed 오류 3종(`GitHubAuthError`/
`GitHubRateLimitError`/`GitHubConnectionError`, 공통 베이스 `GitHubConnectorError`)을 매핑하며,
토큰 값을 어떤 예외 메시지·로그에도 포함하지 않는다. 테스트는 httpx `MockTransport`만 사용
(실제 GitHub 호출 없음, §7.2 결정 7) — 21건 전부 통과. `pyproject.toml`에서 `httpx==0.29.0`를
dev extras에서 프로덕션 `dependencies`로 승격했다(버전 고정 유지, 그 외 변경 없음). git
commit/push는 하지 않았다(Coordinator 수행 범위).

### 워커 결정 기록 (task spec이 위임한 항목 포함)

| 결정 | 선택 | 근거 |
|---|---|---|
| `RepositoryData` 데이터 타입 | **pydantic `BaseModel`** (`extra="ignore"`, `populate_by_name`) | GitHub 응답은 신뢰 불가 입력(§10) — pydantic이 스키마 검증(타입·required·datetime 파싱)을 공짜로 제공하고 이미 프로덕션 의존성. dataclass는 수동 검증을 요구해 더 큼. `api/schemas/`는 P1-3 소유라 커넥터 수준 타입은 이 패키지에 둠 |
| 페이지네이션 안전 상한 | `MAX_PAGES = 50` (50×100 = 저장소 최대 5000개) | 무한 루프 방지용 2차 안전장치(1차: 빈 페이지 종료). 상한 도달 시 warning 로그 후 종료 — 데이터가 조용히 잘리지 않게 로그를 남김. 테스트 `test_pagination_safety_cap_stops_the_loop`이 가드 동작을 pins |
| 인증 헤더 구성 | **요청별(per-request)** `Authorization: Bearer <token>` + `Accept: application/vnd.github+json` + `X-GitHub-Api-Version: 2022-11-28` | 주입된 httpx 클라이언트(MockTransport)에도 헤더가 실려 테스트에서 검증 가능. Api-Version pin은 api.github.com REST 관례(§3의 최소 합리적 선택) |
| 생성자 시그니처 | `token: str` (positional) + keyword-only `base_url`/`http_client`/`timeout_seconds=10.0` | spec의 "토큰 문자열(또는 Settings 주입)" 중 문자열 채택 — P1-3가 `settings.github_token`을 전달. Settings 오버로드는 현재 사용 사례 없어 미도입(scope control) |
| 토큰 사전 검사 위치 | `fetch_all_repos()` 진입 시, HTTP 호출 전 | spec "HTTP 호출 없이 발생" — 빈/공백 토큰(`.strip()`)이면 `GitHubAuthError("GITHUB_TOKEN is not configured")`(§7.2 결정 6) |
| 매핑 외 4xx (404 등) | `response.raise_for_status()` → `httpx.HTTPStatusError` 전파 | spec이 정의한 3종 외 상태 — httpx 오류를 그대로 노출해 호출부가 실제 상태를 봄. 임의 매핑은 invented behavior라 회피 |
| 200이지만 비-JSON/비-리스트 body | `GitHubConnectionError` (chain 보존, body 내용 미포함) | 사용 가능한 목록을 전혀 만들 수 없는 응답 — 3종 중 가장 가까운 분류(프록시 HTML 주입 등 현실 시나리오). P1-3는 §7.2 결정 6대로 502 `GITHUB_UNREACHABLE` 버킷 |
| 아이템 단위 스키마 위반 | pydantic `ValidationError` 전파 (매핑하지 않음) | 개별 저장소 객체의 계약 위반은 "연결" 오류로 부르기 어렵고, 전파가 진단을 honesty하게 유지. 응답 수준 garbage와 구분 |
| 공통 예외 베이스 | `GitHubConnectorError` 추가 | 호출부 일괄 catch 편의 — 3종 typed 오류의 상위 클래스로 spec과 양립 |
| 클라이언트 수명주기 | `close()` + context manager; 주입 클라이언트는 close하지 않음 | 자기가 생성한 `httpx.Client`만 정리(소켓 누수 방지). 주입분은 호출부 소유 |
| `mask_secret` 임계값 | len > 12면 앞 4 + 고정 `********`(8자) + 뒤 4, 이하/빈 값은 완전 마스킹 | 고정 폭은 원본 길이 미누출. 이 프로젝트의 시크릿(PAT 36자+, LLM 키)엔 앞뒤 4자 노출로 식별 가능 수준 유지. `app/core/security.py` docstring에 §10 로깅 규약 문서화 |

### 필드 매핑표 (GitHub 응답 → `RepositoryData`)

| GitHub 필드 | `RepositoryData` 필드 | 타입 | 비고 |
|---|---|---|---|
| `id` | `external_id` | `int` | required (`validation_alias="id"`) |
| `full_name` | `full_name` | `str` | |
| `name` | `name` | `str` | |
| `description` | `description` | `str \| None` | GitHub는 설명 없으면 `null` |
| `html_url` | `html_url` | `str` | |
| `clone_url` | `clone_url` | `str` | |
| `default_branch` | `default_branch` | `str` | |
| `created_at` | `created_at` | `datetime` | ISO 8601 파싱 검증 |
| `updated_at` | `updated_at` | `datetime` | ISO 8601 파싱 검증 |
| `pushed_at` | `last_commit_at_remote` | `datetime \| None` | 빈 저장소는 `null`; 키 누락도 `None` (테스트 검증) |
| `private` | `visibility` | `RepositoryVisibility` | `true`→`PRIVATE`, 그 외→`PUBLIC` (§7.2 결정 8, before-validator) |
| 그 외 모든 필드 | — | 무시 | `extra="ignore"` — 신뢰 불가 입력 (§10) |

### 오류 매핑표

| 조건 | 결과 | `retry_after` |
|---|---|---|
| 토큰 빈/공백 (사전 검사, HTTP 미호출) | `GitHubAuthError` "GITHUB_TOKEN is not configured" | — |
| HTTP 401 | `GitHubAuthError` | — |
| HTTP 403 + (`X-RateLimit-Remaining: 0` 또는 `Retry-After` 헤더) | `GitHubRateLimitError` | `Retry-After` 초 정수, 없으면 `None` |
| HTTP 403 (rate limit 지표 없음) | `GitHubAuthError` | — |
| HTTP 429 | `GitHubRateLimitError` | `Retry-After` 초 정수, 없으면 `None` |
| `httpx.TransportError` | `GitHubConnectionError` (chain 보존) | — |
| HTTP 5xx | `GitHubConnectionError` | — |
| 200 + 비-JSON/비-리스트 body | `GitHubConnectionError` | — |
| 매핑 외 4xx | `httpx.HTTPStatusError` 전파 | — |
| 아이템 스키마 위반 | `pydantic.ValidationError` 전파 | — |

모든 예외 메시지에 토큰 값 없음 (테스트로 str/repr/caplog 검증). `httpx` 오류 메시지도
전달 메시지·URL만 포함 — 헤더/토큰 미포함.

## Files

- `backend/app/infrastructure/github/__init__.py`: 신규 — 패키지 docstring + 재수출
  (`GitHubClient`, `RepositoryData`, `RepositoryVisibility`, 오류 4종) + `__all__`
  (database 패키지와 동일 관례).
- `backend/app/infrastructure/github/client.py`: 신규 — `GitHubClient`(인증 헤더, 페이지네이션
  루프, 오류 분류, `close`/context manager), `RepositoryData`/`RepositoryVisibility`(pydantic),
  typed 오류 3종 + 베이스, 모듈 상수(`PER_PAGE`/`SORT`/`MAX_PAGES`/`GITHUB_API_VERSION`).
- `backend/app/core/security.py`: 신규 — `mask_secret()` + §10 로깅 규약 문서화(모듈
  docstring). 클라이언트는 이 헬퍼를 쓰지 않고 토큰을 로그조차 하지 않음(헬퍼는 향후 진단/UI용).
- `backend/tests/test_github_client.py`: 신규 — 21개 테스트 (MockTransport 전용).
- `backend/pyproject.toml`: 수정 — `httpx==0.29.0`을 dev extras에서 프로덕션
  `dependencies`로 이동(버전 고정 유지, 코멘트 갱신만). 그 외 변경 없음(diff 검증).
- `.orca/state/reports/task_05710cd5c1fa-implementer.md`: 본 보고서.

## Verification

모든 명령 cwd `backend/`, venv `.venv/Scripts/python.exe` (§7.1 결정 1).

| Command/check | Result | Evidence |
|---|---|---|
| `pip install -e ".[dev]"` (httpx 승격 후) | PASS | exit 0; `pip show repolens-backend` → Requires에 `httpx` 포함(프로덕션 메타데이터 확인) |
| `ruff check app/infrastructure/github app/core/security.py tests/test_github_client.py` | PASS | "All checks passed!" (exit 0) |
| `ruff format --check` (동일 범위) | PASS | "4 files already formatted" (exit 0) |
| `ruff check .` (저장소 전체) | FAIL (내 범위 외) | exit 1 — UP017 3건, 전부 병행 P1-1 파일: `app/application/services/repository_upsert.py:70`, `app/domain/repositories/models.py:42`, `tests/test_repository_upsert.py:190`. 내 파일 무관 (상세는 Risks #1) |
| `ruff format --check .` (저장소 전체) | FAIL (내 범위 외) | exit 1 — 10 파일, 전부 P1-1 경로: `alembic/versions/28f5a548b0c3_*`, `app/application/**`(3), `app/domain/**`(3), `app/infrastructure/database/base.py`, `tests/test_repository_model.py`, `tests/test_repository_upsert.py`. 내 4파일은 "already formatted" |
| `pytest tests/test_github_client.py -v` | PASS | 21 passed, exit 0 (캡처: 페이지네이션 4·단일·빈목록·visibility·pushed_at nullable·상한 가드·오류 6·토큰 사전검사 2·비노출 2·헤더 1·mask_secret 2) |
| `pytest` (전체 스위트) | PASS | 35 passed, exit 0 (내 21 + 기존 health 1 + P1-1 병행 테스트 13 — 경고 1건은 관측된 StarletteDeprecationWarning, §7.2 Cosmetic 기록과 동일) |
| git status 소유 범위 | PASS | 내 변경분만: `M pyproject.toml`, `?? app/core/security.py`, `?? app/infrastructure/github/`, `?? tests/test_github_client.py` + 본 보고서. 나머지 미추적/수정분(`alembic/env.py`, `app/application/`, `app/domain/`, `app/infrastructure/database/base.py`, `tests/test_repository_*`, `frontend/src/**`)은 병행 P1-1/P1-4 작업 — 내가 만지지 않음 |
| 수정 금지 파일 무변경 | PASS | `app/core/config.py`(기존 `github_token` 필드만 사용), `app/main.py`, `app/api/**`, `frontend/**`, 설계 문서 무변경 — git status 대조 |
| 토큰 비노출 (예외 str/repr) | PASS | `test_token_absent_from_exception_messages` — 오류 3종 각각에 대해 `FAKE_TOKEN not in str/repr` |
| 토큰 비노출 (로그) | PASS | `test_token_never_appears_in_logs` — caplog(INFO)에서 성공 수집 + rate-limit 실행 후 `FAKE_TOKEN`/`"Bearer"` 부재 |
| 실제 GitHub API 호출 없음 | PASS | 전 테스트 `httpx.MockTransport` 전용; 네트워크 생성 코드 경로 없음 |
| 시크릿 미포함 (커밋 대상 코드) | PASS | 테스트의 `FAKE_TOKEN`은 합성 값("test-token-abcdef0123456789"); `.env`/실제 토큰 읽기 없음; subprocess/`shell=True` 미사용 |

## Acceptance criteria

- [x] 페이지네이션 루프 테스트 통과 (다중 페이지 전부 수집, 빈 페이지에서 루프 종료) —
  `test_fetch_collects_all_pages_until_empty_page` (6개 수집, 요청 4회=빈 페이지에서 stop,
  page/per_page/sort/url 경로 단정) + `test_fetch_single_page` + `test_fetch_empty_account`
- [x] 오류 3종 매핑 테스트 통과 (auth/rate limit/connection), rate limit `retry_after` 파싱
  확인 — 401/403(지표 없음)/403(remaining=0, retry_after None)/429(Retry-After=30→retry_after
  30)/transport/5xx 6건 통과
- [x] 토큰 비노출 테스트 통과 (예외·로그 양쪽) — 위 Verification 2행
- [x] `pip install -e ".[dev]"` exit 0 (httpx 승격 후 의존성 설치 정상, Requires 확인)
- [x] `pytest` 전체 스위트 exit 0 — 35 passed
- [ ] `ruff check .` / `ruff format --check .` 전체 exit 0 — **내 소유 범위에선 exit 0이나
  저장소 전체는 병행 P1-1 진행중 파일에서 실패** (Risks #1 — 내 소유권 한어로 수정 불가,
  P1-1 또는 Coordinator 조치 필요). 내 파일에 대한 개별 증빙은 Verification 2·3행

## Risks and limitations

1. **저장소 전체 ruff 게이트가 병행 P1-1 파일로 막힘**: `ruff check .` UP017 3건 +
   `ruff format --check .` 10파일 전부 P1-1 소유 경로(`domain/`, `application/`,
   `infrastructure/database/base.py`, `alembic/versions/`, `tests/test_repository_*`)에서
   발생 — 태스크 시작 시점엔 존재하지 않던 병행 작업 산출물이며 내 수정 금지 목록
   (`app/domain/**` 등)이라 제가 처리할 수 없음. Phase 1 QA 전에 P1-1이 정리하거나
   Coordinator가 범위별 ruff 게이트를 결정해야 함. (관측: P1-1 파일의 format diff는
   동일 텍스트 재치환 형태 — trailing 공백/CRLF 계열로 추정, P1-1 소관.)
2. **실계정 검증 대기 (§7.2 결정 7)**: `GITHUB_TOKEN` 미설정 상태라 실제 계정 수집은 미실행 —
   Phase 1 완료 조건 "실제 계정의 저장소 목록 수집"은 사용자 토큰 설정 후 별도 검증으로
   남아 있음. MockTransport 기반 계약(엔드포인트·파라미터·매핑·오류)은 전부 pins 완료.
3. **아이템 단위 `ValidationError` 전파**: 단일 저장소 객체의 스키마 위반은 typed 오류가
   아니라 pydantic 예외로 전파됨(위 결정표) — P1-3 에러 매핑 시 500 버킷으로 처리하거나
   Coordinator 결정 필요.
4. **`MAX_PAGES=50` 상한**: 5000 저장소 초과 계정은 warning 로그 후 절단 — MVP 단일 계정
   규모에선 무관할 것이나, 실제 계정 저장소 수가 많으면 상한 조정 검토.
5. **403 rate-limit 판별은 헤더 휴리스틱**: `X-RateLimit-Remaining: 0` 또는 `Retry-After`
   부재 시 auth로 분류(spec 명시 기준) — GitHub의 403 서브클래스(예: abuse detection)와
   구분이 불가능한 구간은 실계정 운영에서 관측 필요.
6. **`app/infrastructure/__init__.py` docstring 노후화**: "github, git, ... follow in their
   own phases"라 기술하지만 해당 docstring은 내 쓰기 허용 목록에 없어 미수정 — Coordinator가
   갱신 여부 결정(사소).

## Remaining work

- Coordinator: 변경분 커밋(Worker는 commit/push 금지) — `pyproject.toml` + 신규 4파일 + 본
  보고서. 병행 P1-1/P1-4 변경분과 혼동되지 않도록 Ownership 대조 완료(위 Verification).
- P1-1 (또는 Coordinator): Risks #1의 ruff 정리 — Phase 1 QA 게이트 전 필수.
- 제품 오너: `.env`에 `GITHUB_TOKEN` 설정 후 실계정 수집 검증 (Risks #2) — §7.2 결정 7대로
  사용자 대기 항목.
- 제품 오너 승인 필요 결정: 없음 — 데이터 타입·상한·오류 분류 경계 결정은 전부 spec 위임
  항목이며 위 표에 근거 기록.