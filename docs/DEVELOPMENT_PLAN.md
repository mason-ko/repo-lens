# Development Plan

## 개발 운영 원칙

이 프로젝트는 로컬 AI Agent가 구현하고 사용자가 제품 오너로 검토하는 방식으로 개발합니다.

- 한 번에 하나의 Phase만 진행합니다.
- 각 Phase는 작은 작업 단위로 나눕니다.
- 구현 전에 기존 코드와 문서를 읽게 합니다.
- 기능 구현과 테스트를 같은 작업에서 수행합니다.
- 테스트 통과와 완료 보고를 확인한 뒤 다음 Phase로 이동합니다.
- Agent가 범위를 임의로 확장하지 못하게 합니다.

## Phase 0 — 설계 검토 및 프로젝트 기반

### 목표
실행 가능한 개발 골격과 기본 규칙을 확립합니다.

### 작업
1. PRD, Architecture, Data Model 검토
2. 기술 스택과 버전 확인
3. 모노레포 또는 단일 저장소 구조 확정
4. Backend FastAPI 초기화
5. Frontend React + TypeScript 초기화
6. SQLite 및 Alembic 연결
7. 환경 변수 설정
8. lint, format, test 명령 설정
9. 기본 CI 구성
10. README 및 개발 실행 문서 작성

### 완료 조건
- Backend와 Frontend가 로컬 실행됨
- Health API 응답 확인
- DB migration 실행 가능
- 최소 smoke test 통과
- 개발 명령이 문서화됨

## Phase 1 — GitHub Repository Discovery

### 목표
GitHub 계정의 저장소 목록과 메타데이터를 수집합니다.

### 작업
1. PAT 기반 인증 설정
2. 저장소 목록 API 및 페이지네이션
3. 공개·비공개 저장소 구분
4. 메타데이터 DB 저장 및 upsert
5. 연결 오류·권한 오류·rate limit 처리
6. 저장소 목록 조회 API
7. 저장소 선택 UI
8. 토큰 비노출 및 안전한 저장

### 완료 조건
- 실제 계정의 저장소 목록 수집
- 페이지네이션 정상 동작
- 재동기화 시 중복 레코드 생성 안 됨
- 토큰이 로그에 노출되지 않음
- API 실패 상황 테스트

## Phase 2 — Local Repository Manager

### 목표
선택된 저장소만 전용 Workspace에 Clone 또는 업데이트합니다.

### 작업
1. Workspace 경로 설정
2. Clone 대상 선택
3. 기존 Clone 상태 확인
4. Clone 및 fetch/update
5. 진행 상태 및 오류 저장
6. 경로 traversal 및 symlink 검증
7. Git 명령 인자 안전 처리
8. 실패 후 재시도

### 완료 조건
- 선택한 저장소만 로컬에 준비됨
- 동일 저장소 중복 Clone 방지
- 경로가 Workspace 밖으로 벗어나지 않음
- Git 명령에 사용자 입력이 셸 코드로 삽입되지 않음
- 실패 원인과 재시도 가능 여부 표시

## Phase 3 — Static Analysis Engine

### 목표
LLM 없이 객관적인 Repository Facts를 수집합니다.

### 작업
1. 파일 트리 스캔
2. 파일 개수 및 크기 통계
3. 언어 감지 및 비중
4. 주요 Manifest 탐지
5. 의존성 파싱
6. README 및 LICENSE 탐지
7. 테스트 파일·디렉터리 탐지
8. CI 설정 탐지
9. Git 이력 수집
10. 분석 한도 및 제외 패턴 구현

초기 언어·Manifest 지원 범위는 실제 보유 레포에서 사용되는 생태계를 먼저 확인해 결정합니다. 모든 언어를 한 번에 지원하지 않습니다.

### 완료 조건
- 최소 5개 실제 또는 Fixture 저장소 분석
- 원본 파일 및 Git 정보와 결과 대조
- `UNKNOWN`과 `ABSENT` 구분
- 대용량·특수 파일로 인한 실패 처리
- 단위 테스트 및 통합 테스트 통과

## Phase 4 — Evidence Engine

### 목표
수집한 사실을 검증 가능한 Evidence로 저장합니다.

### 작업
1. Evidence 스키마 및 저장소 구현
2. 파일 경로 및 줄 범위 근거
3. Manifest 및 Metadata 근거
4. Git History 근거
5. Evidence ID 발급
6. 분석 실행과 Evidence 연결
7. Evidence 유효성 검사 API
8. Evidence 조회 API

### 완료 조건
- 모든 주요 Fact에 출처가 연결됨
- 파일 근거가 실제 파일에서 재확인 가능
- 잘못된 경로·줄 범위 거부
- 분석 실행 간 근거가 섞이지 않음

## Phase 5 — LLM Adapter 및 Evaluation

### 목표
로컬 LLM이 Evidence 기반 평가를 수행하도록 합니다.

### 작업
1. OpenAI-compatible Adapter
2. Base URL 및 모델 설정
3. timeout 및 오류 처리
4. 평가 Context Builder
5. Prompt Version 관리
6. Pydantic 출력 스키마
7. Evidence ID 참조 검증
8. 평가 항목별 실행
9. 판단 보류 및 제한 사항 처리
10. 결과 저장 및 재평가

### 완료 조건
- 로컬 LLM 엔드포인트 연결
- JSON 형식 오류 처리
- 존재하지 않는 Evidence 참조 차단
- 근거 부족 시 점수 생략 또는 보류
- 최소 5개 서로 다른 성격의 레포 평가
- 모델 미연결 시 정적 분석 기능은 정상 동작

## Phase 6 — Recommendation & Decision

### 목표
평가를 사용자에게 유용한 추천과 결정 이력으로 연결합니다.

### 작업
1. 추천 분류 정책 구현
2. 점수와 신뢰도 분리
3. 삭제 후보 보수적 정책
4. AI 추천과 사용자 결정 분리
5. 결정 사유 및 변경 이력
6. 평가 프로필 기본값 구성
7. 개선 작업 명세서 Markdown 생성

### 완료 조건
- 모든 추천에 rationale 및 근거가 존재
- 정보 부족 시 NEEDS_REVIEW
- AI 추천이 사용자 결정을 덮어쓰지 않음
- GitHub 쓰기 작업이 발생하지 않음

## Phase 7 — Frontend Product UI

### 목표
챗봇이 아닌 분석 대시보드 중심의 실제 제품 UI를 완성합니다.

### 화면
1. Dashboard
2. Repository Explorer
3. Repository Detail
4. Evaluation Review
5. Evidence Explorer
6. Decision History
7. Settings

### 작업
- API 연동
- 로딩·빈 상태·오류 상태
- 분석 진행 상태
- 필터 및 정렬
- 평가 항목과 Evidence 연결 표시
- 최종 분류 변경
- 데스크톱 사용성 검증

### 완료 조건
- 실제 데이터로 모든 핵심 화면 동작
- 추천 근거를 UI에서 확인 가능
- 사용자가 최종 분류를 변경 가능
- 주요 흐름에 대한 E2E 또는 통합 UI 테스트

## Phase 8 — Repository Comparison

### 목표
저장소 간 유사성과 차별점을 근거와 함께 보여줍니다.

### 작업
1. 기술 스택 비교
2. 의존성 비교
3. 구조적 특징 비교
4. 프로젝트 목적 비교
5. LLM 의미적 유사성 평가
6. 관계 결과 저장
7. 비교 UI

### 완료 조건
- 두 개 이상 저장소 비교
- 유사성의 근거 및 차이점 표시
- 동일 언어 사용만으로 중복 판정하지 않음
- 분석 정보가 부족한 비교는 보류

## Phase 9 — 안정화 및 오픈소스 공개

### 작업
- 설치 및 실행 문서
- GitHub 연결 문서
- 로컬 LLM 설정 문서
- 데이터 보관·삭제 및 개인정보 문서
- 테스트 및 샘플 Fixture
- Docker 실행은 필요성이 확인된 경우 추가
- 라이선스 선택
- CONTRIBUTING
- 이슈 템플릿
- 릴리스 체크리스트

### 완료 조건
- 새 사용자가 문서에 따라 실행 가능
- 로컬 LLM 설정으로 분석 가능
- 토큰과 비공개 코드 보호 원칙 문서화
- 핵심 기능 테스트 통과
- 공개 가능한 README 및 라이선스 준비

## 우선순위 조정 규칙

- Phase 0~6이 핵심 MVP입니다.
- Phase 7은 실제 사용성을 완성하는 단계입니다.
- Phase 8은 핵심 분석 흐름이 안정화된 뒤 진행합니다.
- Phase 9는 공개 준비 단계입니다.
- 일정이 부족하면 Comparison의 고급 의미 분석을 축소하고 기본 기술·구조 비교부터 완성합니다.
- 코드 수정 Agent, Sandbox, 보안 점검 기능은 MVP에 추가하지 않습니다.
