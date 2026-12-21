# RepoLens 초기 적재 — 파일 배치 계획 (Phase B)

- 작성: Coordinator (Orca Run: repo-lens 초기 적재)
- 날짜: 2026-12-21
- 입력: `.orca/state/reports/task_b6b09e9b810d-architect.md` (ZIP 조사), `.orca/state/reports/task_0f3d3fb5f85c-architect.md` (저장소 조사)
- 소스: `C:\dev\repo-lens\.orca\tmp\zip-investigation\repository-intelligence-project\` (ZIP 9개 파일, 무결성 검증 완료)

## 1. 네이밍 기준

- ZIP 문서의 제품명 "Repository Intelligence" = 저장소명 `repo-lens` = 지시서의 "RepoLens".
- 배치 산출물 표기는 각 문서의 원어(한국어 문서 유지)를 따르고, 프로젝트 식별 표기는
  "RepoLens (Repository Intelligence)"로 통일한다. 문서 내용을 임의 번역/수정하지 않는다.

## 2. 파일별 배치 매핑

| # | 소스 (ZIP 내부) | 대상 (저장소) | 전략 | 담당 |
|---|---|---|---|---|
| 1 | docs/PRD.md | `docs/PRD.md` | 신규 복사 (원문 그대로) | Worker C |
| 2 | docs/ARCHITECTURE.md | `docs/ARCHITECTURE.md` | 신규 복사 (원문 그대로) | Worker C |
| 3 | docs/DATA_MODEL.md | `docs/DATA_MODEL.md` | 신규 복사 (원문 그대로) | Worker C |
| 4 | docs/DEVELOPMENT_PLAN.md | `docs/DEVELOPMENT_PLAN.md` | 신규 복사 (원문 그대로) | Worker C |
| 5 | prompts/IMPLEMENTATION_WORKFLOW.md | `prompts/IMPLEMENTATION_WORKFLOW.md` | 신규 디렉터리 + 복사 | Worker C |
| 6 | AGENTS.md | `AGENTS.md` | **병합** (보존+추가) | Worker C |
| 7 | (ZIP 문서 사실 기반) | `docs/PROJECT_CONTEXT.md` | **필드 단위 채우기** | Worker C |
| 8 | README.md | `README.md` | **병합** (보존+identity 추가+map 갱신) | Worker D |
| 9 | .gitignore | `.gitignore` | **병합** (append-only, 중복 제거) | Worker D |
| 10 | .env.example | `.env.example` | 신규 복사 + 시크릿 검증 | Worker D |

신규 생성 대상: `prompts/` 디렉터리. 나머지 기존 파일은 전부 병합/채우기이며 통째 교체 금지.

## 3. 병합 규칙 (충돌 파일별)

### 3.1 AGENTS.md (Worker C)
- **보존**: 기존 전체 — Operating rules(8개), Worker boundaries(5개), Technology neutrality.
  `.orca/START_HERE.md`, `ORCHESTRATION.md`가 이 파일을 참조하므로 삭제/재작성 금지.
- **추가**: ZIP AGENTS.md(RepoLens 구현 에이전트 규칙)를 신규 섹션으로 통합.
- **우선순위 명시 (레이어 분리 결정)**:
  - 오케스트레이션 디스패치 라이프사이클(워커 기동, ask, worker_done, 보고서)은
    `.orca/` 프로토콜이 지배.
  - RepoLens 제품 구현 작업의 내용 규칙(source-of-truth 문서, Evidence/AI 검증, 안전 규칙,
    Git 규칙)은 ZIP AGENTS.md 규칙이 지배.
  - 두 모델의 충돌 시: 오케스트레이션 형식은 `.orca/`, 작업 내용은 RepoLens 규칙.
- 근거: 기존 저장소는 Orca 오케스트레이션 체제로 동작하고, ZIP 문서는 "단일 로컬 코딩
  에이전트" 모델을 전제 — 레이어 분리가 양쪽을 모두 보존하는 최소 변경.

### 3.2 README.md (Worker D)
- **상단 identity 섹션 추가**: ZIP README.md의 제품 개요(RepoLens/Repository Intelligence,
  한 줄 설명, 핵심 기능, 문서 색인)를 기반으로 한 섹션을 최상단에 배치. 문서 색인의 상대
  링크는 배치 후 경로(`docs/PRD.md` 등)와 일치하므로 그대로 유효.
- **보존**: 템플릿 운영 섹션 전체 — Orca 전제조건, Principles, Quick start, First project
  setup, Operating model, Important boundaries, Version compatibility.
- **갱신**: Repository map 트리에 배치 후 구조 반영 — `docs/PRD.md`, `docs/ARCHITECTURE.md`,
  `docs/DATA_MODEL.md`, `docs/DEVELOPMENT_PLAN.md`, `prompts/IMPLEMENTATION_WORKFLOW.md`,
  `.env.example`. (Worker C와 병렬 실행이므로 실제 완료 대기 대신 본 계획의 트리를 기준으로 기재)
- 템플릿의 H1("Orca Development Template")은 제품 정체성 섹션으로 대체되고, 템플릿 버전
  이력/운영 정보는 하위 섹션에 보존.

### 3.3 .gitignore (Worker D)
- **append-only**: 기존 규칙·주석 전체 보존 (특히 `.orca/local|cache|tmp/`, `.env`,
  `.env.*`, `!.env.example`, `*.log`, OS/에디터 그룹).
- ZIP .gitignore 패턴(Python 캐시/venv, node_modules/dist, 시크릿 `*.pem`/`*.key`,
  `*.sqlite`, `data/`, `workspace/`)을 기존 파일과 **중복 제거** 후 새 주석 그룹으로 추가.
  `.env`/`!.env.example` 계열은 기존 규칙이 이미 커버 — 중복 추가 금지.
- ZIP .gitignore에 Orca 런타임 ignore가 없으므로 그대로 교체 시 상태 격리 깨짐 — 교체 방식 NEVER.

### 3.4 docs/PROJECT_CONTEXT.md (Worker C)
- **채우기**: §1 Project identity(Name: RepoLens / Repository Intelligence, 한 줄 설명,
  Current phase, Owner), §2 Goal and users, §3 Scope(in/out — MVP 제외 목록 포함),
  §4 Constraints(기술 스택 결정: ARCHITECTURE.md 권장 스택 참조, 버전 고사는 Phase 0),
  §6 Project-specific references(신규 docs 링크).
- **보존**: §5 Acceptance expectations(실제 내용 있음).
- **제거**: 상단 "Replace this starter content" 노트.
- **§7 Decisions**: 본 계획의 결정 기록 (AGENTS.md 레이어 분리, README 병합 방식,
  .gitignore append-only, ZIP 파일 처리 보류).
- 사실 출처: 배치된 docs 문서들 (Worker C가 배치 직후 읽음).

### 3.5 .env.example (Worker D)
- ZIP 원본 그대로 복사. 검증: 실제 시크릿 값 없음 (GITHUB_TOKEN 빈 값, LLM 기본 로컬
  엔드포인트, LLM_ENABLED=false 등 템플릿 값만 존재하는지).

## 4. 건드리지 않는 것 (전 워커 공통)

- `.orca/` 전체 (오케스트레이션 파일), `scripts/`, `.orca/state/STATE.md`,
  `CURRENT_TASK.md` (Coordinator 소유), `repository-intelligence-project.zip` (사용자
  파일 — 삭제/이동/커밋 금지, 처리는 최종 보고에서 사용자 결정으로 넘김).
- Git 커밋/푸시 없음 — 이번 작업은 워킹 트리 변경까지만 (사용자 검토 후 커밋).

## 5. 병렬 실행 및 소유권

- Worker C (Implementer): `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`,
  `docs/DEVELOPMENT_PLAN.md`, `docs/PROJECT_CONTEXT.md`, `AGENTS.md`,
  `prompts/IMPLEMENTATION_WORKFLOW.md` + 자체 보고서.
- Worker D (Implementer): `README.md`, `.gitignore`, `.env.example` + 자체 보고서.
- 두 워커의 allowed paths는 서로 겹치지 않음 → `--worktree current` 병렬 실행 안전.
- 보고서는 태스크 ID 기반 별도 파일 → 충돌 없음.

## 6. 후속 검증 (Phase D — 검증 워커)

- 필수 문서 존재: docs 4종 + prompts + AGENTS + README + .gitignore + .env.example +
  PROJECT_CONTEXT.
- 문서 간 명칭 일치 (RepoLens / Repository Intelligence 표기).
- 아키텍처 vs 개발 계획 vs PRD 모순 여부 (ZIP 조사에서 모순 없음 보고 — 배치 후 재확인).
- AGENTS.md: 기존 Orca 규칙 보존 + RepoLens 규칙 추가 + 레이어 명시 확인.
- README identity vs PRD 제품 목표 일치.
- .gitignore: 기존 규칙 전체 보존 + 시크릿/빌드 산출물 누락 여부.
- .env.example: 실제 시크릿 미포함.
- 상대 링크 유효성 (README 문서 색인, AGENTS.md source-of-truth 링크, PROJECT_CONTEXT §6).
- MVP 범위 일관성 (PRD ↔ README ↔ DEVELOPMENT_PLAN).
- Git diff로 변경 범위 확인 (OWNED paths 위반 여부).