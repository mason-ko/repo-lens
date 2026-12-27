# Phase 1-3: 저장소 조회 API·동기화 오케스트레이션·오류 매핑 — Implementer Report

- Task ID: task_f7331252f4f8
- Dispatch ID: ctx_cda0f25ff30a
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/ARCHITECTURE.md` §4(모듈 경계)·§5(Discovery→Metadata Persistence)·§8(단순 실행)와 `docs/PROJECT_CONTEXT.md` §7.2 결정 1·2·3·4·6에 따라 고정 API 계약 그대로 HTTP 표면을 구현했다. `GET /repositories`(items+count, `local_path` 제외)와 `POST /repositories/sync`(동기 실행 오케스트레이션 `run_sync` = `GitHubClient.fetch_all_repos()` → 레코드별 `upsert_repository` → 카운트 집계)를 라우트로 제공하고, 오류는 계약 매핑(401 `AUTH_FAILED` / 429 `RATE_LIMITED`+`retry_after` / 502 `GITHUB_UNREACHABLE`)하며 Coordinator 결정대로 아이템 단위 `pydantic.ValidationError`도 502 버킷에 매핑한다(P1-2 보고서 Risk #3). `main.py`에 라우터 등록 + `CORSMiddleware`(§7.2 결정 4 origins, credentials 없음) + 엔진/세션 수명 배선을 추가하고, `session.py`에 `get_session` 의존성(yield 패턴)을 추가했다. 신규 테스트 17건(임시 DB 의존성 override + fake 커넥터 전용 — 실제 GitHub 호출 없음) 포함 전체 pytest 52건 통과, `ruff check .` / `ruff format --check .` / `pip install -e ".[dev]"` 전부 exit 0. 실 DB에 `alembic upgrade head` 1회 실행(P1-1 인계 사항): `fdd62b51799c -> 28f5a548b0c3`, `current` = `28f5a548b0c3 (head)` 확인. uvicorn 실기동 smoke에서 `GET /repositories` → 200 `{"items":[],"count":0}` (sync 미호출, 토큰 미사용), 종료 후 포트 해제 확인. git commit/push는 하지 않았다(Coordinator 수행 범위).

### 관례 결정 기록 (task spec이 위임한 항목 포함 — AGENTS.md 규칙 7)

| 결정 | 선택 | 근거 |
|---|---|---|
| **리스트 정렬** (위임) | `updated_at_remote` DESC **NULLS LAST** + `full_name` ASC 타이브레이크 | task 예시 관례 채택 — GitHub 쪽 최신 갱신 우선이 저장소 목록 UI 의도에 가장 가깝다. NULLS LAST로 원격 타임스탬프가 없는 행이 최상단을 차지하는 것을 방지. 타이브레이크로 결정적(안정적) 순서 보장 — `test_list_orders_by_updated_at_remote_desc_nulls_last`가 3축(desc/tiebreak/nulls last)을 pins |
| **트랜잭션 커밋 시점** (위임) | **레코드별 커밋** — P1-1 관례 상속 | `upsert_repository`가 건당 자체 커밋(P1-1 결정: "이후 실패가 이전 저장소를 롤백하지 않음"). `run_sync`는 외부 트랜잭션을 추가하지 않음 — 읽기 전용인 서비스 계약과 모순될 수 없음. 계약 매핑 오류(3종+ValidationError)는 전부 **fetch 단계**(집착 시작 전) 발생 → 부분 상태 없음(테스트로 증명: ValidationError 502 후 행 수 0) |
| **DI 수명주기** (위임) | **app.state** — lifespan에서 엔진/세션 팩토리 생성(`Settings.database_url`), shutdown 시 dispose; `settings`는 create_app 본문에서 설정 | 모듈 레벨 lazy 싱글톤 대비: side-effect 없는 `session.py` 관례 보존, 앱 인스턴스별 설정(테스트 override 격리), 종료 정리의 대칭성. `get_session`은 `request.app.state.session_factory`를 읽고 yield 후 close — 커밋/롤백 강제 없음(P1-1 커밋 관례 위임). `test_real_get_session_wiring_serves_requests`가 override 없는 실제 배선 경로 전체를 검증 |
| **CORS methods** | `allow_methods=["*"]`, headers는 Starlette 기본값 유지 | origins가 고정된 보안 경계(§7.2 결정 4, dev 전용)인데 Starlette 기본 methods는 **GET뿐**이라 계약의 `POST /repositories/sync` 프리플라이트가 400으로 거부됨(실측 발견 — 기본값 유지 시 프리플라이트 테스트 실패). 로컬 단일 사용자 API에서 dev origins 한정 와일드카드 메서드는 최소 합리적 선택; credentials 없음 유지 |
| **클라이언트 팩토리 DI seam** | `get_github_client_factory` 의존성(app.state.settings.github_token → zero-arg 팩토리), 테스트는 이 의존성을 override | `run_sync`의 `client_factory` 파라미터(task 지정)와 1:1 대응. 토큰은 클로저 캡처만 — 로그/응답 없음(§10). 실제 `GitHubClient`는 테스트에서 절대 생성되지 않음(빈 토큰 케이스까지 fake 사용 — 클라이언트 회귀 시 실 HTTP 호출 리스크를 원천 차단) |
| **`run_sync`의 `settings` 파라미터** | task 지정 서명 그대로 유지, 현재 본문 소비처 없음 | 클라이언트 생성(및 토큰 출처)은 팩토리 소유. 서명 계약 보존 + 향후 discovery 단계 설정 예약 — docstring에 명시적으로 기록(무성 제거가 아닌 의도된 유보) |
| **ValidationError → 502 메시지** | 고정 메시지("GitHub returned a structurally invalid repository payload"), 원본 pydantic 오류는 응답 미노출 + `error_count`만 warning 로그 | 원본 오류는 신뢰 불가 upstream 아이템을 echo하고 수백 줄에 달해 응답으로 부적합. Coordinator 결정(502 버킷 매핑)은 그대로 보존하고 메시지는 계약 shape(code/message) 준수 |
| **매핑 외 오류 전파** | `httpx.HTTPStatusError`(P1-2가 매핑 외 4xx에 대해 의도적으로 전파) 등 예상 외 오류는 FastAPI 일반 500으로 propagate | 계약이 정의하지 않은 코드 자체를 발명하지 않기 위함(scope control). 프론트엔드는 `HTTP_<status>` 폴백으로 graceful degrade — Risks #2에 기록 |
| **`RepositoryOut` 타이핑** | `id: UUID`(JSON 직렬화 = string — 계약 "string/uuid"), `external_id: int`(계약 고정; 컬럼은 String(64) provider 비의존 → 라우트에서 `int()` 변환), `provider: str`(DATA_MODEL 확장 여지), `visibility: Literal["PUBLIC","PRIVATE"]`(api→infrastructure import 회피), 타임스탬프 `datetime` → ISO 8601 naive UTC(P1-1 관례) | P1-1 Risks의 "id 직렬화 형식은 P1-3 계약 범위" 지점 처리. naive ISO는 프론트엔드 `formatDate`(slice(0,10))와 호환 — P1-4 커밋본과 read-only 대조로 확인 |
| **빈 토큰 사전 검사 중복** | 라우트 측 중복 검사 없음 — task 명시대로 P1-2 클라이언트 사전 검사 + 라우트 매핑으로 충분 | fake가 클라이언트의 정확 메시지("GITHUB_TOKEN is not configured")로 401 매핑을 테스트(§7.2 결정 6의 not-configured 메시지 통과 검증) |
| **스키마 명명** | `RepositoryListResponse`(items+count), `SyncSummary`·`RepositoryOut`(계약 명칭 그대로) | `HealthResponse` 관례(단수 리소스+Response)를 따름; wire shape는 계약 고정 |

## Files

- `backend/app/api/schemas/repositories.py`: 신규 — `RepositoryOut`(계약 필드 16종, `local_path` 제외), `RepositoryListResponse`, `SyncSummary` + 직렬화 결정 문서화.
- `backend/app/api/routes/repositories.py`: 신규 — `GET /repositories`(정렬 관례는 위 표), `POST /repositories/sync`(오케스트레이션 호출 + 오류 매핑 4경로), `get_github_client_factory` 의존성, `_repository_to_out` 매핑. 프리픽스 없음(`/health` 관례, §7.2 결정 1).
- `backend/app/application/services/repository_discovery.py`: 신규 — `run_sync(session, client_factory, settings) -> SyncSummary`, `_upsert_data` 매핑(external_id int→str, GitHub created/updated→`*_remote` 컬럼, visibility `.value`), 클라이언트 `finally` close, 카운트 집계.
- `backend/app/main.py`: 수정 — repositories 라우터 등록, `CORSMiddleware`(origins §7.2 결정 4, `allow_methods=["*"]`, credentials=False), lifespan 엔진/세션 팩토리 생성+dispose, `app.state.settings`. 기존 비시크릿 로그 라인 보존.
- `backend/app/infrastructure/database/session.py`: 수정 — `get_session` 의존성 추가만(위임 범위 준수; 기존 `resolve_database_url`/`build_engine`/`build_session_factory` 시그니처 불변, diff로 대조 확인).
- `backend/tests/test_repositories_api.py`: 신규 — 17건(Verification 참조).
- `.orca/state/reports/task_f7331252f4f8-implementer.md`: 본 보고서.
- **무변경(읽기 전용 확인):** `app/domain/**`, `repository_upsert.py`, `infrastructure/github/**`, `app/core/**`, `backend/alembic/**`, `frontend/**`, 설계 문서, `pyproject.toml` — git status/diff 대조(위 표).
- **데이터 파일(코드 아님):** 저장소 루트 `repository_intelligence.db` — SCOPE #7 지시대로 `alembic upgrade head` 1회 실행(gitignore 대상, 커밋 범위 아님).

## Verification

모든 명령 cwd `backend/`, venv `.venv/Scripts/python.exe` (§7.1 결정 1). 명령 계약 #1–4 재실행 포함:

| Command/check | Result | Evidence |
|---|---|---|
| #1 `pip install -e ".[dev]"` | PASS | exit 0 (최종 트리 상태 기준) |
| #2 `ruff check .` | PASS | "All checks passed!" exit 0 — 저장소 전체(병행 워커 산출물 포함) |
| #3 `ruff format --check .` | PASS | "34 files already formatted" exit 0 |
| #4 `pytest` | PASS | **52 passed**, 1 warning — 신규 17건 + 기존 35건(`test_health` 포함). warning은 P0-6/§7.2 기록 StarletteDeprecationWarning(무관) |
| uvicorn 실기동 smoke | PASS | `GET /health` 200, **`GET /repositories` → 200 `{"items":[],"count":0}`** (실 DB, 토큰 미사용, **sync 미호출**). PID 기록: bash `$!`=483, 서버 로그 "Started server process [25532]". 종료: kill exit 143(SIGTERM), `netstat` 리스너 소멸 = **포트 8000 해제 확인**. 로그에 토큰/시크릿 없음(lifespan 비시크릿 라인만 출력) |
| `alembic upgrade head` (실 DB, SCOPE #7) | PASS | `Running upgrade fdd62b51799c -> 28f5a548b0c3, create repositories table`; `alembic current` = **`28f5a548b0c3 (head)`** |
| 실제 GitHub 호출 없음 | PASS | 전 sync 테스트 `FakeGitHubClient` 전용(빈 토큰 케이스도 fake — 실제 `GitHubClient` 미생성); 네트워크 생성 코드 경로 없음 |
| 토큰 비노출 | PASS | `test_token_never_appears_in_responses` — settings에 심은 합성 시크릿이 502 응답·목록 응답 text 양쪽에 부재, "Bearer" 부재. 테스트 Settings는 `database_url`/`github_token`을 init kwargs로 오버라이드(실 .env 값 유입 차단) |
| 재동기화 중복 없음 (API 수준) | PASS | `test_resync_same_data_creates_no_duplicate` — 동일 픽스처 2회 sync → created 2→0, unchanged 0→2, 행 수 2 불변, GET count=2 |
| 오류 매핑 4경로 | PASS | 401 AUTH_FAILED(메시지 통과 + retry_after 키 부재), 401 not-configured 메시지, 429 RATE_LIMITED(retry_after=30 / None→null), 502 GITHUB_UNREACHABLE(connection + ValidationError — 후자는 행 수 0으로 부분 집착 없음 증명) |
| 계약 shape 대조 | PASS | 빈 목록 `{"items":[],"count":0}`; 아이템 필드 집합 == 계약 16필드(`local_path` 부재), 타입 단정(id str + UUID 파싱, external_id int, visibility 값, 타임스탬프 ISO 파싱, nullable null), sync 요약 4카운트 |
| CORS | PASS | dev origins 2종 ACAO 헤더 존재, 타 origin 헤더 부재, `POST /repositories/sync` 프리플라이트 200 + allow-methods에 POST 포함(와일드카드 확장 목록 실측: DELETE, GET, HEAD, OPTIONS, PATCH, POST, PUT, QUERY) |
| git status 소유 범위 | PASS | 내 변경분만: `M session.py`, `M main.py`, `?? api/schemas/repositories.py`, `?? api/routes/repositories.py`, `?? application/services/repository_discovery.py`, `?? tests/test_repositories_api.py` + 본 보고서. (세션 시작 시점 스냅샷의 frontend 미추적분은 Coordinator가 P1-4로 커밋 완료 — d52bb65/4905fd6, 내 작업과 무관) |
| 읽기 전용 파일 무변경 | PASS | 위 Files 표 대조 + `git diff`로 세션별 검사(session.py diff = `get_session` 추가 + import 2줄만) |

### 신규 테스트 17건 목록

empty shape / sync 3갈래 카운트(+클라이언트 close 회수) / 재동기화 중복 없음 / 401 auth / 401 not-configured / 429 retry_after / 429 retry_after null / 502 connection / 502 ValidationError(+부분 persist 없음) / GET 아이템 계약 shape / nullable 필드 null / 정렬 관례(desc+tiebreak+nulls last) / 실 get_session 배선(override 없음) / 토큰 비노출 / CORS 허용 origin / CORS 거부 origin / CORS 프리플라이트.

## Acceptance criteria

- [x] 계약 엔드포인트 2종 구현 — 응답 shape/detail code가 고정 계약과 일치(테스트로 증명): Verification "계약 shape 대조" + 오류 매핑 행, `test_get_repositories_item_matches_contract` 외 6건
- [x] 오류 매핑 4경로 테스트 통과 (auth/rate limit/connection + 재동기화 중복 없음): 401×2, 429×2, 502×2(connection/ValidationError), resync 테스트 — 전부 PASS
- [x] CORS 설정(§7.2 결정 4 origins), DI 패턴 동작(기존 `/health` 테스트 포함 전체 pytest exit 0): CORS 3건 + 배선 1건 PASS, 전체 52 passed exit 0
- [x] `ruff check .` / `ruff format --check .` exit 0: 저장소 전체 PASS (병행 P1-1 진행 시기 P1-2 Risks #1의 포맷 문제는 현재 트리에서 이미 정리된 상태 확인)
- [x] uvicorn smoke + 명령 계약 #1–4 재실행 exit 0 + git status 소유 범위 확인: 위 Verification 행 일괄

## Risks and limitations

1. **실계정 동기화 미검증 (§7.2 결정 7, P1-2 Risks #2 이월):** `GITHUB_TOKEN` 미설정 상태라 실계정 수집 미실행 — Phase 1 완료 조건 "실제 계정의 저장소 목록 수집"은 사용자 토큰 설정 후 별도 검증 대기. 계약면(엔드포인트·매핑·오류·중복 없음)은 전부 fake 기반 pins 완료.
2. **매핑 외 upstream 4xx → 일반 500:** P1-2가 의도적으로 전파하는 `httpx.HTTPStatusError`(예: 404)는 계약 코드가 없어 FastAPI 일반 500(`{"detail":"Internal Server Error"}`)으로 나간다 — 프론트엔드는 `HTTP_500` 폴백으로 degrade. 유효 PAT로 `/user/repos`가 404를 반환할 가능성은 낮으나, 계약에 코드를 추가할지 Coordinator가 추후 결정하면 한다(내가 임의 발명하지 않은 이유: scope control).
3. **동기 실행의 요청 차단 (§7.2 결정 3):** 대량 계정(수천 레포) 시 `POST /repositories/sync` 요청이 스레드풀에서 long-running — MVP 단일 계정 규모에선 허용 범위. §8 백그라운드 작업은 Phase 2 clone 단계에서 도입(문서대로).
4. **동시 sync 요청 경합:** 두 `POST /repositories/sync` 동시 도달 시 unique 제약 충돌이 가능 — 로컬 단일 사용자 MVP에서 무잠금(no-lock) 선택(scope control). 잠금 도입 여부는 Coordinator 판단.
5. **`external_id` int 변환:** String(64) 컬럼(provider 비의존) → 계약 int 변환은 GITHUB 숫자 id 전제(MVP 데이터는 전부 숫자 id라 조건 충족). 비숫자 provider id가 도입되면 라우트 변환 재평가 필요.
6. **`run_sync`의 `settings` 미소비:** task 지정 서명 보존용(위 결정표) — 미래 discovery 설정의 소비처가 생기면 활성화를 검토하거나 서명 협의를 거침.
7. **테스트의 .env 의존:** `Settings()`가 루트 `.env`를 읽으므로 테스트는 init kwargs로 `database_url`/`github_token`을 오버라이드해야 실값 유입이 차단됨 — 본 테스트 파일은 `_hermetic_settings` 헬퍼로 전부 오버라이드 적용(문서화됨).

## Remaining work

1. Coordinator: 변경분 커밋(Worker는 commit/push 금지) — 수정 2파일 + 신규 4파일 + 본 보고서. 실 DB 파일은 gitignore 대상이라 커밋 범위 아님(로컬 데이터 상태 변경으로만 기록).
2. 제품 오너: `.env`에 `GITHUB_TOKEN` 설정 후 실계정 sync 검증(Risks #1) — §7.2 결정 7 사용자 대기 항목.
3. Phase 1 QA 게이트(본 보고서의 계약 대조 증거 재검증 기대).

## Decisions requiring product-owner approval

- **CORS `allow_methods=["*"]`** — task가 고정한 것은 origins + credentials만; methods는 워커 결정으로 기록(Starlette 기본값 GET-only가 계약 POST 프리플라이트를 깨뜨림을 실측 확인). 이견 시 `["GET", "POST"]`로 축소 가능.
- **리스트 정렬 관례** (`updated_at_remote` desc nulls last + `full_name` asc) — task 위임 항목의 예시 관례 채택; UI 의도와 다르면 Coordinator 조정.
- 나머지(트랜잭션=레코드별, DI=app.state, ValidationError 고정 메시지, 매핑 외 500 전파, `RepositoryOut` 타이핑)는 위 결정표에 근거 기록 — P1-1/P1-2 읽기 전용 계약과의 정합성 확인 완료.