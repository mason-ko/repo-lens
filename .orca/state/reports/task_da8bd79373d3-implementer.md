# Phase 1-1: Repository 도메인 모델·migration·upsert 서비스 — Implementer Report

- Task ID: task_da8bd79373d3
- Dispatch ID: ctx_0b38e532d012
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/DATA_MODEL.md` §2의 `Repository` 엔티티를 SQLAlchemy 2.1.10 declarative 모델로 구현하고(`app/domain/repositories/models.py`, `DeclarativeBase` 기반 `Base`는 `app/infrastructure/database/base.py` 신규 — `session.py` 미수정), Phase 0 빈 baseline(`fdd62b51799c`) 이후 첫 실제 migration `28f5a548b0c3`(repositories 테이블 생성, `down_revision = "fdd62b51799c"`)을 추가하며 `alembic/env.py`의 `target_metadata`를 `Base.metadata`로 연결했다. `(provider, external_id)` 기준 3갈래(`created`/`updated`/`unchanged`) upsert 서비스(`app/application/services/repository_upsert.py`)를 구현하고, 재동기화 중복 없음(동일 데이터 2회 upsert → 레코드 1건)을 포함 신규 테스트 13건 작성 — 전체 pytest 35건 통과(기존 `test_health` + 병행 P1-2의 `test_github_client` 포함), `ruff check .` / `ruff format --check .` / `pip install -e ".[dev]"` 전부 exit 0. migration 왕복(`upgrade head` → `downgrade base` → `upgrade head`)은 저장소 루트 실 DB를 오염시키지 않도록 임시 DB(`DATABASE_URL` 환경변수 오버라이드 — pydantic-settings에서 env > .env)로 실측, 전부 exit 0 + `alembic check`("No new upgrade operations detected")로 모델↔migration 동기화 확인. git commit/push는 하지 않았다(Coordinator 수행 범위).

### 관례 결정 기록 (AGENTS.md 규칙 7 — 기존 관례 부재 지점은 smallest choice)

1. **Base**: SQLAlchemy 2.x 권장 스타일인 `DeclarativeBase` 서브클래스 선택(레거시 `declarative_base()` 함수 아님) — 태스크가 "워커 결정 + 기록"을 요구한 지점. 위치는 태스크 지정대로 `app/infrastructure/database/base.py`; domain 모델의 infrastructure Base import는 ARCHITECTURE §4("폴더는 출발점, 과도한 계층 분리 회피")의 실용적 해석으로 기록.
2. **타임스탬프 저장 관례: naive UTC.** 단일 헬퍼 `utc_now_naive()`(models 모듈)가 모델 default와 서비스 양쪽의 시계 단일 출처. SQLite에 timezone 저장 포맷이 없고 관례가 하나여야 비교가 안정적. 원본 원격 타임스탬프(`*_remote`)는 서비스에서 `datetime`|ISO 8601 문자열|`None`을 받아 naive UTC로 정규화(aware → UTC 변환 → tzinfo 제거; naive는 이미 UTC로 간주). µs 정밀도는 SQLite 왕복에서 보존됨(테스트로 증명).
3. **`updated_at`에 `onupdate` 없음 (의도적).** 태스크 고정 관례상 `unchanged` 갈래에서도 `last_synced_at`만 UPDATE되는데, 컬럼 레벨 `onupdate`는 그 UPDATE에서도 발동해 `updated_at`이 틀어진다.따라서 `updated_at`은 서비스가 필드 변경 시에만 명시 갱신.
4. **upsert 의미 (태스크 고정 관례 구현 + 테스트 증명):** `last_synced_at`은 3갈래 모두 갱신(동기화 사실 자체), `updated_at`은 비교 필드 변경 시에만. 추가로 smallest choice로 결정한 항목(이견 시 Coordinator 조정 — §결정 필요 1): upsert 1건 = 커밋 1트랜잭션(동기화 루프에서 이후 실패가 이전 저장소를 롤백하지 않음), 미지 키는 무시(호출자가 GitHub payload 유래 매핑을 사전 필터링 없이 전달 가능), `data`에 없는 필드는 갱신 시 미 touch(부분 갱신 허용), `provider`/`external_id` 부재 시 `ValueError` fast-fail, non-nullable 컬럼 누락은 DB가 거부.
5. **컬럼 타입/길이:** `id`는 `sqlalchemy.Uuid`(2.1 신규 포터블 타입, SQLite에서는 CHAR(32)로 렌더링 — 실측 DDL 확인). `external_id`는 `String(64)`: DATA_MODEL이 "provider: GITHUB (향후 확장)"이라 provider 비의존 문자열 선택(BigInteger 아님). 문자열 길이 상한은 관례적 여유값(provider 32, name/full_name/default_branch 255, visibility 16, urls 512, local_path 1024, description은 Text) — SQLite는 VARCHAR 길이를 강제하지 않으므로 위험 낮음, 기록만.
6. **nullable 범위:** 태스크 SCOPE #2 기준 — `description`, `default_branch`, 3개 `*_remote` 타임스탬프, `local_path`만 nullable(DATA_MODEL §2는 last_commit_at_remote/local_path만 명시; 태스크가 나머지 모호성을 해제). 테스트가 리플렉팅된 nullable 집합으로 고정.
7. **migration은 수작업 작성** (autogenerate 아님): P0-6가 유보한 `script.py.mako` 레거시 스타일 문제(`typing.Union` 등)를 회피하고 P0-6 수정본 baseline과 동일한 모던 스타일로 작성. 모델↔migration 일치는 `alembic check` exit 0 + DDL 대조로 증명(autogenerate와 동등 보장). 템플릿 자체는 미수정(§결정 필요 4).
8. **검증 DB: 임시 DB 선택.** `DATABASE_URL` 환경변수로 .env 오버라이드(절대 SQLite 경로는 `resolve_database_url` 통과) — 실 DB(`repository_intelligence.db`)는 무접촉, 현재 baseline `fdd62b51799c` 유지 확인. 통합 시점에 실 DB에 `alembic upgrade head` 1회 필요(§Remaining work 1).
9. **패키지 관례:** 기존 저장소 관례(모든 패키지 디렉터리에 docstring `__init__.py`, `app/infrastructure/database/__init__.py`의 re-export 패턴)을 따라 `app/domain/__init__.py`, `app/application/__init__.py`(신규 상위 패키지) 및 `repositories`/`services` `__init__.py` re-export 생성. 쓰기 허용 목록의 owned 서브트리 진입을 위한 최소 부수 산출물.
10. **개발 중 ruff 자동 수정 9건**: UP017(`timezone.utc` → `datetime.UTC` 별칭 — 3.13 기준 권장) 3건 + 후속 미사용 import/정렬 6건, 신규 10파일 LF 정규화(`ruff format`). 의미 변경 없음(수정 후 pytest 재실행 통과).

## 필드 대조표 (DATA_MODEL §2 Repository ↔ 모델 ↔ migration)

| DATA_MODEL 필드 | 모델 (`models.py`) | migration (`28f5a548b0c3`) | Nullable |
|---|---|---|---|
| id: UUID | `id: Mapped[UUID]`, `Uuid` PK, `default=uuid4` | `sa.Uuid()` NOT NULL, PRIMARY KEY | No |
| provider | `String(32)` | `sa.String(32)` | No |
| external_id | `String(64)` | `sa.String(64)` | No |
| full_name | `String(255)` | `sa.String(255)` | No |
| name | `String(255)` | `sa.String(255)` | No |
| description | `Text` | `sa.Text()` | Yes |
| visibility | `String(16)` | `sa.String(16)` | No |
| html_url | `String(512)` | `sa.String(512)` | No |
| clone_url | `String(512)` | `sa.String(512)` | No |
| default_branch | `String(255)` | `sa.String(255)` | Yes |
| created_at_remote | `DateTime` | `sa.DateTime()` | Yes |
| updated_at_remote | `DateTime` | `sa.DateTime()` | Yes |
| last_commit_at_remote | `DateTime` | `sa.DateTime()` | Yes |
| local_path | `String(1024)` | `sa.String(1024)` | Yes |
| last_synced_at | `DateTime`, `default=utc_now_naive` | `sa.DateTime()` NOT NULL | No |
| created_at | `DateTime`, `default=utc_now_naive` | `sa.DateTime()` NOT NULL | No |
| updated_at | `DateTime`, `default=utc_now_naive` (onupdate 없음 — 결정 3) | `sa.DateTime()` NOT NULL | No |

Unique `(provider, external_id)`: 모델 `UniqueConstraint(..., name="uq_repositories_provider_external_id")` = migration 동명 제약 = 실측 DDL `CONSTRAINT uq_repositories_provider_external_id UNIQUE (provider, external_id)`. 17필드 집합 일치는 `test_columns_match_data_model_section_2`(리플렉팅 + `__table__` 양쪽 대조)로 자동화.

## Files

- `backend/app/infrastructure/database/base.py`: 신규 — `DeclarativeBase` 서브클래스 `Base` (결정 1).
- `backend/app/domain/__init__.py`, `backend/app/domain/repositories/__init__.py`: 신규 — 패키지 docstring + re-export (결정 9).
- `backend/app/domain/repositories/models.py`: 신규 — `Repository` 모델(위 대조표) + `utc_now_naive()` 헬퍼.
- `backend/app/application/__init__.py`, `backend/app/application/services/__init__.py`: 신규 — 패키지 docstring + re-export.
- `backend/app/application/services/repository_upsert.py`: 신규 — `upsert_repository(session, data) -> "created" | "updated" | "unchanged"`, 정규화 헬퍼(`_to_utc_naive`, `_normalize`).
- `backend/alembic/versions/28f5a548b0c3_create_repositories_table.py`: 신규 — repositories 테이블 생성/_drop, `down_revision = "fdd62b51799c"`.
- `backend/alembic/env.py`: 수정 — import 2줄 추가(`Repository` noqa F401 등록용 import, `Base`) + `target_metadata = Base.metadata` (기존 render_as_batch 등 관례 보존, diff는 위 두 변경만).
- `backend/tests/test_repository_model.py`: 신규 5건 — 컬럼 집합 대조, nullable 집합, unique 위반 `IntegrityError`, 전체 필드 왕복(µs 포함), 타임스탬프 default naive UTC.
- `backend/tests/test_repository_upsert.py`: 신규 8건 — 3갈래, **재동기화 중복 없음(레코드 1건 + id 안정)**, unchanged는 last_synced_at만 갱신, updated는 양쪽 갱신(+동일 `now` 일치), 부분 갱신, 필수 키 ValueError, 미지 키 무시, 원격 타임스탬프 정규화(+등가 시각 재동기화 unchanged).
- `.orca/state/reports/task_da8bd79373d3-implementer.md`: 본 보고서.
- **미수정(수정 금지 목록):** `session.py`, `main.py`, `config.py`, `api/**`, `infrastructure/github/**`, `frontend/**`, 설계 문서, `pyproject.toml`. 트리의 `pyproject.toml` 변경분은 병행 P1-2의 작업(httpx prod 의존 이동) — diff로 확인, 내 변경 아님.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `pip install -e ".[dev]"` (backend/) | PASS exit 0 | 최종 계약 실행에서 재확인 (P1-2 pyproject 변경 후 트리 상태 기준) |
| `ruff check .` | PASS exit 0 | `All checks passed!` |
| `ruff format --check .` | PASS exit 0 | `30 files already formatted` |
| `pytest` | PASS exit 0 | `35 passed, 1 warning in 0.69s` — 신규 13건 전부 PASSED(-v 캡처), `test_health` 포함; warning은 P0-6 기록 StarletteDeprecationWarning(무관) |
| `alembic upgrade head` (임시 DB, fresh) | PASS exit 0 | `Running upgrade -> fdd62b51799c` + `fdd62b51799c -> 28f5a548b0c3` |
| `alembic current` | PASS exit 0 | `28f5a548b0c3 (head)` |
| DDL 실측 (`sqlite_master`) | PASS | `CREATE TABLE repositories` — 17컬럼 대조표와 1:1, `PRIMARY KEY (id)`, 동명 UNIQUE 제약 확인 |
| `alembic downgrade base` | PASS exit 0 | downgrade 2단계 실행, 테이블 소멸 확인(`tables after downgrade: ['alembic_version']`) |
| `alembic upgrade head` (재실행) | PASS exit 0 | `current` → `28f5a548b0c3 (head)` 재확인 |
| `alembic check` (모델↔migration 동기화) | PASS exit 0 | `No new upgrade operations detected.` — Uuid(CHAR(32)) 리플렉션 옐로 없음 |
| 왕복 검증 DB 격리 | PASS | 임시 DB(`%TEMP%`) 사용 후 삭제; 실 DB 무접촉 |
| 실 DB 상태 (`repository_intelligence.db`) | PASS (무변경) | `alembic current` → `fdd62b51799c`, tables = `['alembic_version']`만 |
| git status 소유 범위 | PASS | 내 변경 = 위 Files 목록만; 트리에 병행 P1-2(`infrastructure/github/`, `core/security.py`, `pyproject.toml`, `tests/test_github_client.py`)·P1-4(`frontend/**`) 변경분 공존 — 모두 내 쓰기 범위 외, 미터치 |
| 설계 문서/시크릿 | PASS | `docs/**` 변경 없음; 토큰·시크릿 로그 없음(`GITHUB_TOKEN` 미출력) |

## Acceptance criteria

- [x] 모델 필드가 DATA_MODEL §2 Repository와 1:1 대응(필드별 대조표 위), Unique `(provider, external_id)` 존재 — 대조표 + `test_columns_match_data_model_section_2` + DDL 실측 + `test_duplicate_provider_external_id_raises`
- [x] migration `upgrade head` → `downgrade base` → `upgrade head` 왕복 exit 0, `current`가 새 revision(`28f5a548b0c3 (head)`) — 임시 DB 실측 캡처
- [x] upsert 3갈래 + 재동기화 중복 없음 테스트 통과 — `test_upsert_created_updated_unchanged`, `test_resync_same_data_creates_no_duplicate` 외 6건
- [x] `ruff check .` / `ruff format --check .` / `pytest` exit 0 — `test_health` 포함 전체 35건 통과

## Risks and limitations

- **실 DB가 baseline에 정지:** 저장소 루트 `repository_intelligence.db`는 아직 `fdd62b51799c`(repositories 테이블 없음). Phase 1 통합(동기화 흐름 실행) 전에 `alembic upgrade head` 1회 필요 — 의도된 선택(결정 8), Remaining work 1.
- **문자열 길이 상한은 관례값:** SQLite는 미강제이나, 향후 이형 DB 검토 시 재평가 대상(ARCHITECTURE §3상 MVP는 SQLite).
- **`script.py.mako` 레거시 유지:** P0-6 유보 사항. 이번 revision은 수작업으로 회피했으나, 향후 autogenerate 산출물은 ruff 기본 규칙에 걸릴 수 있음 — §결정 필요 4.
- **테스트 시계 의존:** `last_synced_at`/`updated_at` 선행 비교는 2ms sleep 보장에 의존 — strict `>` 단정 통과로 clock advance 실측 확인. Clock 모의 주입은 후속 리팩토링 여지.
- **`id` 직렬화:** SQLite에서 CHAR(32) hex 저장 — P1-3 `RepositoryOut`의 id 직렬화 형식(`str(uuid)`)은 P1-3 계약 범위(§7.2.2는 타임스탬프만 명시).
- **병행 워커 공유 트리:** 내 pytest/계약 실행은 실행 시점 트리 상태 기준(P1-2 테스트 포함 35건). P1-2/P1-4의 이후 변경은 각 워커 책임.
- **StarletteDeprecationWarning 잔존:** P0-6 결정 #1(httpx2 전환 Coordinator 이관) 사안, 본 태스크 무관.

## Remaining work

1. (통합 단계, Coordinator/P1-3) 실 DB에 `alembic upgrade head` 실행 — 동기화 흐름 전제.
2. (Coordinator 결정) `script.py.mako` 모던화 시점 — P0-6에서 Phase 1 유보, 이번에도 미수정 유지.
3. (P1-2 범위) GitHub 커넥터가 `upsert_repository` 소비 — 내 서비스 계약은 위 관례 기록 참조.

## Decisions requiring Coordinator/product-owner approval

1. **upsert 부가 관례 확인** (태스크 고정관례 외 내 smallest choices): upsert별 커밋, 미지 키 무시, 부분 갱신(미포함 필드 미touch), 필수 키 ValueError. 태스크가 "이견 시 Coordinator 조정"을 명시한 지점 — 특히 **미지 키 무시**(엄격 TypeError 대안)와 **커밋 위치**(서비스 내 vs 호출자).
2. **`external_id` 타입**: `String(64)`(provider 비의존) vs BigInteger(GitHub 전용 가정).
3. **문자열 길이 상한 표** (결정 5) — 이의 없으면 관례로 고정.
4. **`script.py.mako` 모던화** — P0-6 유결 정점(Phase 1) 도달; 템플릿 갱신 vs per-file-ignores vs 개별 fix 중 선택 필요.