# Architecture

## 1. 아키텍처 목표

- 단일 개발자가 로컬에서 실행·유지할 수 있는 단순한 구조
- 정적 분석과 LLM 평가의 명확한 분리
- Evidence 중심 데이터 흐름
- LLM 제공자 및 추론 서버 교체 가능
- 추후 기능 확장 시 핵심 도메인 로직을 재작성하지 않는 구조

초기 버전은 **모듈러 모놀리스**로 구현합니다. 마이크로서비스, 메시지 브로커, Kubernetes는 도입하지 않습니다.

## 2. 논리 구성

```text
React + TypeScript UI
        |
        v
     FastAPI
        |
        +-- Repository API
        +-- Analysis Job API
        +-- Evaluation API
        +-- Evidence API
        +-- Comparison API
        +-- Decision API
        |
        v
Application Services
        |
        +-- GitHub Connector
        +-- Local Repository Manager
        +-- Static Analyzer
        +-- Evidence Service
        +-- Evaluation Orchestrator
        +-- Recommendation Service
        +-- Comparison Service
        +-- Decision Service
        |
        +-- LLM Provider Adapter
        |
        v
SQLAlchemy / SQLite
        |
        +-- Metadata & analysis records
        +-- Evidence
        +-- Evaluation & recommendations
        +-- User decisions

Managed Local Workspace
        |
        +-- cloned repositories
        +-- temporary analysis artifacts
```

## 3. 권장 기술 스택

### Backend
- Python
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic
- pytest

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS
- React Router
- TanStack Query
- 차트 라이브러리는 실제 Dashboard 요구를 확인한 후 선택

### Storage
- SQLite
- 로컬 파일 시스템의 전용 Workspace

### GitHub
- GitHub REST API
- PAT부터 시작하는 단순 인증 방식 권장
- OAuth App은 다중 사용자 배포가 필요해질 때 검토

### Git
- Git CLI를 subprocess 인자 배열 방식으로 실행
- GitPython은 필요성이 확인될 때만 도입

### LLM
- OpenAI-compatible Chat Completions API를 우선 지원하는 Adapter
- Base URL, 모델명, timeout, context budget을 설정 가능하게 구성
- 로컬 엔드포인트를 기본 예제로 제공
- 특정 추론 엔진의 독점 기능에 의존하지 않기

버전은 Phase 0에서 공식 문서와 현재 설치 환경을 확인해 lockfile로 고정합니다.

## 4. Backend 모듈 경계

```text
backend/
  app/
    api/
      routes/
      schemas/
    core/
      config.py
      logging.py
      security.py
    domain/
      repositories/
      analysis/
      evidence/
      evaluation/
      recommendations/
      decisions/
    application/
      services/
      jobs/
    infrastructure/
      github/
      git/
      filesystem/
      database/
      llm/
      analyzers/
    main.py
  tests/
```

폴더는 출발점이며, 실제 구현 시 과도한 계층 분리를 피합니다. 도메인 규칙을 API 라우터나 프론트엔드에 넣지 않습니다.

## 5. 분석 파이프라인

```text
GitHub Repository Discovery
          |
          v
Metadata Persistence
          |
          v
User Selects Repositories
          |
          v
Clone / Update Local Repository
          |
          v
Static Analysis
          |
          v
Facts + Evidence Persistence
          |
          v
LLM Evaluation
          |
          v
Evidence Reference Validation
          |
          v
Recommendation Generation
          |
          v
Human Review & Decision
```

### 단계별 책임

**Repository Discovery**
- GitHub API를 통해 목록과 메타데이터를 가져옵니다.
- 코드 전체를 가져오지 않습니다.

**Local Repository Manager**
- 사용자가 선택한 저장소만 관리 Workspace에 Clone 또는 업데이트합니다.
- 경로 검증, 중복 Clone 방지, 실패 복구를 담당합니다.

**Static Analysis**
- 파일 구조, Manifest, 테스트, 문서, CI, Git 이력을 수집합니다.
- 코드 실행은 하지 않습니다.
- 파일 크기, 파일 개수, 무시 패턴 등 안전 한도를 둡니다.

**Evidence Service**
- 정적 분석 결과와 원본 출처를 Evidence로 관리합니다.
- 각 Evidence는 분석 실행과 연결됩니다.

**Evaluation Orchestrator**
- 평가 입력을 제한된 크기의 구조화된 Context로 만듭니다.
- 필요 시 평가를 여러 주제로 나누되 불필요한 LLM 호출을 피합니다.
- 모델 응답을 Pydantic 스키마로 검증합니다.

**Recommendation Service**
- 평가 결과와 정책을 바탕으로 추천을 생성합니다.
- 삭제 후보는 보수적으로 취급합니다.
- 근거가 부족하거나 상충하면 `NEEDS_REVIEW`를 반환합니다.

**Decision Service**
- 사용자의 최종 분류와 사유를 기록합니다.
- AI 추천을 덮어쓰지 않습니다.

## 6. LLM 입력·출력 계약

LLM에 전체 저장소를 무차별적으로 전달하지 않습니다.

입력은 다음을 포함하는 제한된 JSON Context입니다.
- 저장소 메타데이터
- 정적 분석 요약
- 핵심 파일 목록
- 선택된 파일 발췌와 경로·줄 번호
- Evidence ID와 관찰 내용
- 평가 기준 및 출력 스키마

LLM 출력은 다음을 포함합니다.
- criterion
- score 또는 grade
- reasoning
- evidence_ids
- confidence_label
- limitations
- missing_information

서버는 다음을 검증합니다.
1. 스키마 유효성
2. 허용된 평가 항목인지
3. Evidence ID가 실제 존재하는지
4. Evidence가 같은 Repository 및 Analysis Run에 속하는지
5. 해당 Evidence가 주장과 무관하지 않은지에 대한 최소 규칙 검증

LLM이 생성한 파일 경로, 줄 번호, 커밋 해시를 사실로 받아들이지 않습니다. 출처 위치는 분석기가 제공한 Evidence에서만 가져옵니다.

## 7. 분석 버전 및 재현성

각 AnalysisRun은 다음 버전을 기록합니다.
- analyzer_version
- prompt_version
- evaluation_schema_version
- model_identifier
- model_parameters (비밀 값 제외)
- repository commit SHA
- started_at / completed_at

분석 코드나 프롬프트가 변경되면 기존 결과를 덮어쓰지 않고 새 AnalysisRun을 생성합니다.

## 8. 작업 실행 방식

MVP에서는 복잡한 큐 시스템 대신 DB에 상태를 저장하는 단순한 백그라운드 작업 실행으로 시작합니다.

작업 상태:
- PENDING
- RUNNING
- SUCCEEDED
- PARTIALLY_SUCCEEDED
- FAILED
- CANCELLED

각 분석 단계의 결과를 저장하고, 재시도 시 완료된 단계를 불필요하게 반복하지 않도록 합니다.

단일 사용자 로컬 앱에서 안정성 문제가 확인되면 작업 큐 도입을 검토합니다.

## 9. UI 구조

메인 UI는 챗봇이 아니라 분석 대시보드입니다.

```text
App Shell
  ├── Sidebar
  │    ├── Dashboard
  │    ├── Repositories
  │    ├── Review Center
  │    ├── Comparisons
  │    └── Settings
  |
  └── Main Content
       ├── Dashboard
       ├── Repository Explorer
       ├── Repository Detail
       │    ├── Overview
       │    ├── Technical Analysis
       │    ├── Evaluation
       │    ├── Evidence
       │    └── Decision History
       ├── Evaluation Review
       └── Comparison
```

Dashboard는 전체 저장소 수, 분류별 수, 분석 상태, 최근 분석, Pin 후보, 검토 대상을 보여줍니다. 자연어 질의는 추후 보조 기능으로만 검토합니다.

## 10. 보안·안전 경계

- GitHub 토큰은 환경 변수나 OS 보안 저장소 등 안전한 방식으로 관리합니다.
- 토큰과 인증 헤더를 로그에 남기지 않습니다.
- 비공개 코드의 외부 전송은 기본 금지입니다.
- 외부 LLM 사용 시 전송 대상·범위·설정을 사용자에게 명확히 노출합니다.
- 저장소 내용은 신뢰할 수 없는 입력으로 취급합니다.
- README, 주석, 스크립트 안의 지시문을 시스템 명령으로 취급하지 않습니다.
- 저장소 코드나 스크립트를 실행하지 않습니다.
- 경로 traversal 및 symlink escape를 방어합니다.
- Git 명령은 `shell=True`를 사용하지 않습니다.
- GitHub 쓰기 권한은 MVP에서 요청하지 않습니다.

## 11. 확장 원칙

향후 코드 개선 Agent나 Sandbox를 추가하더라도 현재 분석 엔진과 Evidence 모델을 재사용합니다. 다만 MVP에 실행 엔진을 미리 구현하지 않습니다.
