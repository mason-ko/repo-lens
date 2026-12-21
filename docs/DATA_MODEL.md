# Data Model

## 1. 설계 원칙

- 모든 분석 결과는 특정 `AnalysisRun`에 귀속됩니다.
- 저장소 메타데이터와 분석 시점별 사실을 분리합니다.
- AI 평가와 추천, 사용자 결정을 분리합니다.
- Evidence는 AI 평가가 인용할 수 있는 검증 가능한 근거의 원장입니다.
- 원본 파일 내용을 무제한 DB에 복제하지 않습니다. 필요한 발췌만 제한적으로 보관하고 경로·줄 범위·해시를 기록합니다.

## 2. 주요 엔티티

### Repository
저장소의 현재 식별 정보와 최신 메타데이터.

필드:
- id: UUID
- provider: `GITHUB` (향후 확장)
- external_id: GitHub repository ID
- full_name
- name
- description
- visibility: `PUBLIC` / `PRIVATE`
- html_url
- clone_url
- default_branch
- created_at_remote
- updated_at_remote
- last_commit_at_remote (nullable)
- local_path (nullable, 내부 경로)
- last_synced_at
- created_at
- updated_at

Unique: `(provider, external_id)`

### AnalysisRun
한 저장소에 대한 한 번의 분석 실행.

필드:
- id: UUID
- repository_id
- status
- commit_sha
- analyzer_version
- prompt_version (nullable)
- evaluation_schema_version
- model_identifier (nullable)
- started_at
- completed_at (nullable)
- error_summary (nullable)

### RepositoryFact
정적 분석기가 수집한 구조화된 사실.

필드:
- id: UUID
- analysis_run_id
- category
- fact_key
- value_json
- availability: `PRESENT`, `ABSENT`, `UNKNOWN`, `NOT_APPLICABLE`
- source_type
- collected_at

Unique 권장: `(analysis_run_id, category, fact_key)`

### Evidence
사실 또는 평가 주장을 뒷받침하는 근거.

필드:
- id: UUID
- analysis_run_id
- repository_id
- category
- source_type: `GITHUB_METADATA`, `GIT_HISTORY`, `FILE`, `MANIFEST`, `STATIC_ANALYSIS`
- source_path (nullable)
- locator_json (nullable: line range, JSON path 등)
- observation
- excerpt (nullable, 길이 제한)
- content_hash (nullable)
- collected_at
- validity_status: `VALID`, `STALE`, `UNAVAILABLE`

Evidence는 `analysis_run_id`와 `repository_id`가 서로 일치해야 합니다.

### Evaluation
평가 항목별 AI 해석 결과.

필드:
- id: UUID
- analysis_run_id
- criterion
- score (nullable)
- grade (nullable)
- reasoning
- confidence_label: `HIGH`, `MEDIUM`, `LOW`
- evidence_ids_json
- limitations_json
- created_at

점수는 평가 근거가 충분할 때만 저장합니다. `null`은 0점이 아니라 평가 불가를 의미합니다.

### Recommendation
한 분석 실행에 대한 종합 추천.

필드:
- id: UUID
- analysis_run_id
- recommended_category
- summary
- rationale
- overall_confidence
- evidence_ids_json
- limitations_json
- created_at

추천 분류:
- `PIN_CANDIDATE`
- `KEEP`
- `IMPROVE`
- `ARCHIVE_CANDIDATE`
- `DELETE_CANDIDATE`
- `NEEDS_REVIEW`

### UserDecision
사용자가 내린 최종 결정.

필드:
- id: UUID
- repository_id
- recommendation_id (nullable)
- final_category
- decision_reason (nullable)
- created_at

사용자 결정은 append-only 이력으로 보관하는 방식을 권장합니다. 현재 결정은 가장 최근의 유효한 결정으로 조회합니다.

### RepositoryRelation
두 저장소 간 비교 결과.

필드:
- id: UUID
- source_analysis_run_id
- target_analysis_run_id
- relation_type: `TECH_STACK_SIMILARITY`, `STRUCTURE_SIMILARITY`, `PURPOSE_SIMILARITY`, `POSSIBLE_DUPLICATE`
- similarity_score (nullable)
- explanation
- evidence_ids_json
- created_at

동일 저장소 쌍의 중복 결과를 방지하도록 정규화된 쌍 키를 둘 수 있습니다.

### PromptVersion
평가 프롬프트 버전.

필드:
- id: UUID
- name
- version
- content
- content_hash
- created_at

## 3. 관계 요약

```text
Repository 1 --- N AnalysisRun
AnalysisRun 1 --- N RepositoryFact
AnalysisRun 1 --- N Evidence
AnalysisRun 1 --- N Evaluation
AnalysisRun 1 --- 0..1 Recommendation
Repository 1 --- N UserDecision
AnalysisRun N --- N AnalysisRun (RepositoryRelation)
```

## 4. 구현 시 주의사항

- DB의 JSON 컬럼은 조회·필터링의 핵심 키로 남용하지 않습니다.
- 관계형 필드는 검색과 무결성에 필요한 값에 사용합니다.
- Evidence ID는 클라이언트가 임의로 생성하거나 조작하지 못하게 합니다.
- 외부 GitHub 응답 원문 전체를 무기한 저장하지 않습니다.
- 삭제·재분석 시 과거 AnalysisRun과 사용자 결정 이력을 무조건 제거하지 않습니다.
- 개인정보와 토큰은 이 데이터 모델에 포함하지 않습니다.
