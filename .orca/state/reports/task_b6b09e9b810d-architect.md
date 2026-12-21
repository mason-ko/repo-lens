# ZIP 아카이브 조사 — RepoLens 프로젝트 문서 인벤토리 및 분석 — Architect Report

- Task ID: task_b6b09e9b810d
- Dispatch ID: ctx_15c95b8e06f7
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

`repository-intelligence-project.zip` (19,740 bytes)의 무결성을 두 가지 독립 방법(Python
`zipfile.testzip()` CRC 검사, Windows bsdtar 중앙 디렉터리 목록)으로 검증 — 모두 통과했다.
격리된 gitignored 디렉터리 `C:\dev\repo-lens\.orca\tmp\zip-investigation\`에 9개 엔트리를
모두 압축 해제하고 전체 인벤토리를 작성했다. 아카이브에는 코드/스크립트 없이 텍스트 파일
9개(Markdown 8 + env 템플릿 1)만 들어 있으며, 내용은 "Repository Intelligence" 제품(RepoLens)
의 완전하고 내부 일관성 있는 설계 문서 묶음(PRD, 아키텍처, 데이터 모델, 개발 계획, 에이전트
규칙, 구현 워크플로 프롬프트)이다. 기존 저장소 파일과의 직접 경로 충돌 후보 3건(AGENTS.md,
README.md, .gitignore)과 콘텐츠 중복 1건(docs/PROJECT_CONTEXT.md)을 식별했다.

## 압축 해제 디렉터리

- 절대 경로: `C:\dev\repo-lens\.orca\tmp\zip-investigation\`
- 내용이 놓이는 위치: `C:\dev\repo-lens\.orca\tmp\zip-investigation\repository-intelligence-project\`
  (ZIP 내부 최상위 폴더가 유지됨)
- 대상 디렉터리는 사전에 존재하지 않아 새로 생성했다. `.gitignore`가 `.orca/tmp/`를
  커버함을 확인했다(gitignored 경로).
- 참고: `.orca\tmp\`에는 이미 형제 파일 2개(`spec-repo-investigation.md`,
  `spec-zip-investigation.md`)가 있으나 압축 해제 디렉터리 바깥이므로 충돌 없음.

## 무결성 검증 (명령과 출력 기록)

1. Python CRC 검사:
   `python -I -c "import zipfile; z=zipfile.ZipFile(...); print(z.testzip())"`
   → 출력: `testzip (CRC check): OK - no corrupt entries`, entries: 9
2. bsdtar 중앙 디렉터리 검사: `tar -tf repository-intelligence-project.zip`
   → exit code 0, Python 목록과 동일한 9개 엔트리 출력
3. 해제 후 대조: 디스크 위 9개 파일 크기가 ZIP 레코드의 uncompressed 크기와 전부 일치
   (453 / 333 / 2670 / 3470 / 8515 / 4527 / 7556 / 9651 / 2802 bytes)

## 파일 인벤토리

줄 수는 개행 문자 기준이며, 전 파일이 trailing newline으로 끝나므로 정확하다(검증 완료).

| # | 상대 경로 (ZIP 내부) | 크기 (bytes) | 줄 수 | 언어 |
|---|---|---:|---:|---|
| 1 | repository-intelligence-project/.env.example | 453 | 22 | English (주석) |
| 2 | repository-intelligence-project/.gitignore | 333 | 33 | English (주석) |
| 3 | repository-intelligence-project/AGENTS.md | 2,670 | 70 | English |
| 4 | repository-intelligence-project/README.md | 3,470 | 68 | 한국어 (영어 제품명/용어) |
| 5 | repository-intelligence-project/docs/ARCHITECTURE.md | 8,515 | 299 | 한국어 (영어 기술 용어) |
| 6 | repository-intelligence-project/docs/DATA_MODEL.md | 4,527 | 184 | 한국어 |
| 7 | repository-intelligence-project/docs/DEVELOPMENT_PLAN.md | 7,556 | 251 | 한국어 |
| 8 | repository-intelligence-project/docs/PRD.md | 9,651 | 199 | 한국어 |
| 9 | repository-intelligence-project/prompts/IMPLEMENTATION_WORKFLOW.md | 2,802 | 82 | 한국어 |

합계: 9개 파일, 39,976 bytes (비압축), 텍스트 문서만 포함. 코드/스크립트 없음.

## 문서별 목적 요약

1. **README.md** (한국어) — "Repository Intelligence" 제품 개요: 여러 Git 저장소를 수집·
   분석하고 Evidence + 로컬 LLM 해석으로 유지/개선/Pin/Archive/삭제 검토를 제안하는
   local-first 도구. 핵심 기능, 설계 원칙, MVP 범위·제외 목록, 문서 색인, 기술 스택 초안,
   개인정보 원칙 포함.
2. **AGENTS.md** (English) — 구현 에이전트 개발 규칙: source-of-truth 문서 지정, 범위 통제,
   Evidence/AI 검증 규칙(Evidence IDcite, 스키마 검증, 점수·신뢰도 분리), 안전 규칙
   (shell=True 금지, 스크립트 실행 금지, 토큰 로그 금지, GitHub 쓰기 금지), 구현 워크플로,
   Git 규칙, 완료 보고 형식.
3. **.gitignore** (English 주석) — 신규 프로젝트용 ignore 패턴: Python 캐시/venv,
   프론트엔드 node_modules/dist, 시크릿(.env, *.pem, *.key), 로컬 DB·작업공간
   (*.sqlite, data/, workspace/), OS/IDE 파일.
4. **.env.example** (English) — 환경 변수 템플릿: 백엔드 host/port, SQLite DATABASE_URL,
   관리 workspace 경로, 빈 GITHUB_TOKEN, OpenAI-compatible LLM 설정(기본 로컬 엔드포인트,
   LLM_ENABLED=false), 프론트엔드 API base URL.
5. **docs/PRD.md** (한국어) — 제품 요구사항: 문제 정의, 대상 사용자, 비목표, 사용자 플로우
   4종(A 전체 정리, B 개별 이해, C 비교, D 개선 명세서), 기능 요구 11건(FR-01~FR-11:
   수집, 로컬 저장소 관리, 정적 분석, Evidence 관리, AI 평가, 추천 분류, 신뢰도, 비교,
   대시보드 UI, 결정 이력, 개선 명세서), 비기능 요구, MVP 성공 기준 10건.
6. **docs/ARCHITECTURE.md** (한국어) — 모듈러 모놀리스 아키텍처: React/TS UI → FastAPI →
   Application Services → SQLAlchemy/SQLite + 관리 workspace. 권장 스택, 백엔드 모듈 경계,
   9단계 분석 파이프라인, LLM 입출력 계약 및 Evidence 참조 검증, 분석 버전/재현성, 작업
   상태 모델, UI 구조, 보안 경계, 확장 원칙.
7. **docs/DATA_MODEL.md** (한국어) — 엔티티 명세: Repository, AnalysisRun, RepositoryFact,
   Evidence, Evaluation, Recommendation, UserDecision, RepositoryRelation, PromptVersion —
   필드, unique 제약, 관계 요약, 구현 시 주의사항(JSON 컬럼 남용 금지, 토큰 미포함 등).
8. **docs/DEVELOPMENT_PLAN.md** (한국어) — Phase 0~9 개발 계획: 각 Phase의 목표/작업/완료
   조건. Phase 0~6 = 핵심 MVP, 7 = 제품 UI, 8 = 비교, 9 = 안정화·오픈소스 공개. 한 번에
   하나씩 진행 원칙과 우선순위 조정 규칙 포함.
9. **prompts/IMPLEMENTATION_WORKFLOW.md** (한국어) — 로컬 코딩 에이전트용 프롬프트 템플릿:
   시작 프롬프트(모든 문서 읽기, 코드 수정 전 모순 보고), Phase 작업 템플릿, 코드 리뷰
   프롬프트, Phase Gate 체크리스트.

## 문서 간 의존성/참조 관계

- **README.md가 허브**: 나머지 6개 문서 전부 상대 링크로 참조 (`docs/PRD.md`,
  `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/DEVELOPMENT_PLAN.md`, `AGENTS.md`,
  `prompts/IMPLEMENTATION_WORKFLOW.md`).
- **AGENTS.md** → 4개 `docs/*.md`를 source of truth로 지정. 문서 충돌 시 중단·보고 규칙.
- **IMPLEMENTATION_WORKFLOW.md** 시작 프롬프트 → AGENTS.md + 4개 설계 문서 전부 읽기 요구.
  Phase 프롬프트는 AGENTS.md와 설계 문서 재확인 요구.
- **DEVELOPMENT_PLAN.md** Phase 0 작업 1 = "PRD, Architecture, Data Model 검토".
- **공유 어휘** (문서 간 일관성 확인): 추천 분류 enum(`PIN_CANDIDATE`/`KEEP`/`IMPROVE`/
  `ARCHIVE_CANDIDATE`/`DELETE_CANDIDATE`/`NEEDS_REVIEW`)이 PRD FR-06, DATA_MODEL
  Recommendation, DEVELOPMENT_PLAN Phase 6에서 동일하게 등장. Evidence/AnalysisRun/
  Evaluation 개념도 FR-04·05 ↔ 엔티티 ↔ Phase 4·5에서 일관됨.
- **기술 스택 일관성**: README 초안 == ARCHITECTURE 권장 스택 (Python/FastAPI/Pydantic/
  SQLAlchemy, React/TS/Vite/Tailwind, SQLite, Git CLI 인자 배열, OpenAI-compatible LLM
  adapter). ARCHITECTURE가 Alembic/pytest/React Router/TanStack Query를 추가. 버전 고정은
  양쪽 다 Phase 0에 위임.
- **.env.example ↔ ARCHITECTURE/DATA_MODEL**: SQLite URL, workspace 경로, LLM adapter
  파라미터, GitHub PAT 설정면이 일치.
- **.gitignore ↔ .env.example**: `!.env.example` 예외 ↔ .env.example 존재. `workspace/`
  ignore ↔ `REPOSITORY_WORKSPACE=./workspace`.
- 문서 간 **모순은 발견되지 않음**. 안전/범위 규칙의 반복 등장(AGENTS.md, ARCHITECTURE
  §10, PRD, DEVELOPMENT_PLAN)은 일관된 상호 보강이지 충돌 있는 중복이 아님.

## 아카이브 내부 중복/겹침

- 추천 분류 enum, Evidence 검증 규칙, "챗봇 아님" 규칙, 안전 규칙이 각 3~4개 문서에
  일관되게 반복 — 의도된 상호 참조.
- 기술 스택이 README(초안)와 ARCHITECTURE(권장)에 중복 기재 — 일치하며, 버전 고사는
  Phase 0로 일원화됨. 배치 시 각 문서의 역할(개요 vs 상세)이 다르므로 단순 제거 대상은
  아님.

## 기존 저장소 파일과의 충돌 후보

기존 최상위: `AGENTS.md` (1,773 B), `README.md` (8,083 B), `.gitignore` (172 B),
`docs/PROJECT_CONTEXT.md` (템플릿 TODO 상태), `scripts/`, `.orca/`.

| ZIP 파일 | 기존 저장소 파일 | 충돌 유형 | 비고 |
|---|---|---|---|
| AGENTS.md | AGENTS.md | **직접 경로 충돌** | ZIP판 = RepoLens 구현 에이전트 규칙(English). 기존 = Orca 멀티에이전트 운영 규칙. 동일 파일명·동일 성격(에이전트 규칙), 내용 상이. 배치 시 병합 또는 경로 분리 결정 필요. |
| README.md | README.md | **직접 경로 충돌** | ZIP = 한국어 제품 개요. 기존 = Orca 템플릿 readme. 루트 배치 시 템플릿 readme 대체됨. |
| .gitignore | .gitignore | **직접 경로 충돌** | ZIP 패턴(Python/프론트/시크릿/DB)에 기존 Orca 런타임 ignore(`.orca/local/`, `.orca/cache/`, `.orca/tmp/`)가 **없음**. 그대로 교체 시 Orca 상태 격리 깨짐 → 병합 필수. |
| docs/ 4개 파일 | docs/PROJECT_CONTEXT.md | 파일명 충돌 없음, **콘텐츠 중복** | PROJECT_CONTEXT.md는 미작성 템플릿(전부 TODO)으로, ZIP 문서들이 정확히 제공하는 정보(제품 목표·사용자·범위·기술 결정)를 요구함. TODO 상태로 방치하면 정보 중복 → ZIP 문서에서 채우는 것이 정합. |
| .env.example | — | 충돌 없음 | 신규 파일. 기존 .gitignore의 `.env` 규칙과 양립. |
| prompts/ | — | 충돌 없음 | 신규 디렉터리. |
| (코드 없음) | scripts/ | 충돌 없음 | ZIP에 코드/스크립트 없음. |

**프로세스 수준 참고**: 기존 저장소는 Orca 오케스트레이션(Coordinator/Worker 역할,
`.orca/` 프로토콜)으로 동작하지만, ZIP의 AGENTS.md + DEVELOPMENT_PLAN.md +
IMPLEMENTATION_WORKFLOW.md는 "단일 로컬 코딩 에이전트 + 제품 오너" 모델을 전제한다.
에이전트 운영 모델이 두 개이므로, Coordinator는 ZIP 문서의 구현 규칙을 Orca 디스패치
체제 안에서 어떻게 적용할지 결정해야 한다.

**이명 참고**: ZIP의 제품명은 "Repository Intelligence"이며, 저장소/워크스페이스명은
"repo-lens"(태스크 컨텍스트의 "RepoLens")이다. 배치 워커가 네이밍 차이를 인지해야 한다.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| Python `zipfile.testzip()` CRC 검사 | PASS | `testzip (CRC check): OK - no corrupt entries`, 9 entries |
| bsdtar `tar -tf` 중앙 디렉터리 목록 | PASS | exit 0, Python 목록과 동일한 9개 엔트리 |
| 격리 디렉터리 압축 해제 | PASS | `.orca\tmp\zip-investigation\repository-intelligence-project\`에 9개 파일 생성 |
| 디스크 크기 vs ZIP uncompressed 크기 | PASS | 9개 전부 정확히 일치 |
| 줄 수 측정 (개행 기준, trailing newline 검증) | PASS | 22/33/70/68/299/184/251/199/82 |
| 허용 경로 외 저장소 파일 무수정 | PASS | 생성물 = gitignored 압축 해제 디렉터리 + 본 보고서뿐. ZIP 내용 실행 없음 |

## Acceptance criteria

- [x] 무결성 검사를 수행하고 결과를 기록했는가 — Python testzip + tar -tf, 출력 위 기록
- [x] 전체 파일이 인벤토리(경로/크기/줄 수)로 기록되었는가 — 인벤토리 표
- [x] 각 문서의 목적 요약을 포함하는가 — 문서별 목적 요약 (9개 전수)
- [x] 중복, 의존성, 기존 저장소 파일과의 충돌 후보가 식별되었는가 — 해당 섹션
- [x] 후속 배치 워커가 사용할 압축 해제 디렉터리의 절대 경로가 보고서에 기록되었는가 —
      `C:\dev\repo-lens\.orca\tmp\zip-investigation\`

## Risks and limitations

- ZIP 내용은 신뢰할 수 없는 데이터로 취급: 읽기/압축 해제만 수행, 어떤 내용도 실행하지
  않음. 아카이브에 스크립트/코드가 없어 실행 위험 자체가 없었음.
- 줄 수는 개행 문자 기준 측정. 전 파일 trailing newline 확인으로 정확성 검증.
- 충돌 분석은 파일·콘텐츠 수준이다. 실제 배치 전략(루트 평탄화 vs 하위 디렉터리 유지 vs
  병합)는 Coordinator 결정 사항으로, 이 태스크 범위 밖.

## Remaining work

- 이 태스크 잔여 작업 없음. 후속 배치 워커를 위한 입력: 압축 해제 디렉터리 경로, 인벤토리,
  충돌 후보 목록, AGENTS.md/.gitignore/README.md 병합 요구사항, PROJECT_CONTEXT.md 채움
  필요성.