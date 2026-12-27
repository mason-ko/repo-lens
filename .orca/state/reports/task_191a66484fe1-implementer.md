# Phase 6-5: 사용자 결정 서비스 (User Decision Service) — Implementer Report

- Task ID: task_191a66484fe1
- Dispatch ID: ctx_5a8b3810bde3
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

AI 추천과 사용자 결정의 구조적 분리(DEVELOPMENT_PLAN Phase 6 작업 4-5 `:163-164`, 완료
조건 :171 "AI 추천이 사용자 결정을 덮어쓰지 않음")를 저장 계층에서 구현했다.
Coordinator ruling(R-D1~R-D6)을 그대로 구현했으며, ruling 내 위임 판단(R-D2.3 FK
사전 조회 여부)은 아래 decision 1건으로 기록한다.

1. **`decision_persistence.py`(신규, R-D1/R-D2/R-D3/R-D4/R-D6)** — 단일 파일(오케스트레이션
   계층 불요: 사용자 액션 1회 = record 1건, 다단계 합성 없음):
   - `record_decision(session, repository_id, final_category, *, recommendation_id=None,
     decision_reason=None)`: (1) 어휘 검증 — `validate_recommended_category`(P6-1 도메인
     validator) fast-fail, **사용자 경로는 DELETE_CANDIDATE 포함 6종 전부 허용**(정책
     unreachable 규칙 R-P3은 AI 산출 경로에만 적용 — policy.py 모듈 docstring의 "users may
     still record DELETE_CANDIDATE"와 정합; 분리 semantics: AI는 보수적으로, 사용자는 최종
     결정권), (2) append-only — 호출마다 신규 row, update/delete 경로 없음(:137/:183),
     `created_at`은 `utc_now_naive` 단일 시계(변경 시각 저장 — FR-10 :165), (3) 호출당
     1 commit(P3-1 관행), 영속된 `UserDecision` 반환. 로그 1곳: repository_id/final_category
     만(R-D6 — P6-4 R-S5 미러; 사용자 액션은 항상 기록이라 skip 경로 없음).
   - `get_current_decision(session, repository_id)`: 가장 최근의 유효한 결정(:137) —
     `(created_at, id)` 내림차순 첫 행(P5-5 `list_evaluations` 결정적 순서 선례의 역순,
     id tie-break), 이력 없으면 `None`. repository 스코프 필수(:172-173).
   - `list_decision_history(session, repository_id)`: 전체 이력 `(created_at, id)` 오름차순
     (FR-09 Decision History 화면 — Phase 7 consumption 대응; 현재는 서비스 함수 + 테스트만).
     repository 스코프 필수.
2. **테스트** — `test_decision_persistence.py` 11건(스펙 테스트 1-9 대응): 필드 fidelity
   (recommendation_id/reason None 포함) + 1 commit + naive `created_at`, 잘못된 category
   ValueError(소문자/오타/빈 문자열 — validator 방어), **6종 전부 record 성공(DELETE_CANDIDATE
   포함 — AI unreachable와 대비 어서션)**, recommendation_id 참조 저장 + 조회 왕복,
   append-only(결정 2회 -> row 2건, 기존 행 category/created_at/reason 불변),
   `get_current_decision`(이력 없음 `None` -> 서비스 왕복; 명시적 created_at/id 직접 삽입으로
   `(created_at, id)` 역순 결정성 + 동일 created_at tie는 id로 — P5-5 선례 관행),
   `list_decision_history`(오름차순 + tie id 결정성 + repository 스코프), **분리 보장 2건**
   (record가 recommendation 전 필드 불변; AI 쓰기 경로(`save_recommendation`)가 결정 row
   불변 — :171 구조적 양방향 증명), 로그 규율 caplog(marker가 decision_reason 내 — 미기록
   어서션 + repository_id/category 기록 어서션). 임시 DB 픽스처(`build_engine`/
   `build_session_factory`, tmp_path, FK PRAGMA listener) — 실제
   `repository_intelligence.db` 무접촉.

## Files

- `backend/app/application/services/decision_persistence.py`: 신규 — `record_decision` +
  `get_current_decision` + `list_decision_history`(R-D1~R-D4, R-D6).
- `backend/tests/test_decision_persistence.py`: 신규 — 테스트 11건.
- 기존 파일 무수정: recommendation/policy/persistence, P5-5 services, 도메인 모델,
  마이그레이션, frontend 모두 git status 무변경 확인(services 파일 1 + 테스트 파일 1로
  한정 — 범위 준수).

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 (재설치, dependency 변경 없음) |
| `.venv/Scripts/ruff.exe check .` | PASS | "All checks passed!" (format 후 재실행 포함) |
| `.venv/Scripts/ruff.exe format --check .` | PASS | 최초 실행에서 신규 2파일 미포맷 감지 -> 신규 2파일에만 `ruff format` 적용(무관 파일 무접촉) -> "121 files already formatted" exit 0 |
| `.venv/Scripts/python.exe -m pytest` (변경 전 기준선) | PASS | `645 passed, 4 skipped`(스펙 기준선 확인) |
| `.venv/Scripts/python.exe -m pytest` (변경 후 최종) | PASS | **`656 passed, 4 skipped`** — 기준선 645 + 신규 11, 신규 테스트만 증가 |
| `pytest tests/test_decision_persistence.py -v` (단독) | PASS | 11 passed in 3.47s |
| frontend | NOT RUN | git status frontend 무변경(76/76 불변 — 무접촉 확인) |
| 분리 grep 검증 | PASS | `UserDecision\|user_decisions` 참조는 신규 모듈 + 도메인 정의(`domain/recommendation/models.py`, `__init__.py`)에만 존재 — AI 측 코드(recommendation_persistence/orchestration/policy)는 `user_decisions` 쓰기 경로 없음(R-D5 구조적 확인) |

## Acceptance criteria

- [x] AI 추천이 사용자 결정을 덮어쓰지 않음(:171) — 구조적 분리: AI 측 코드에 decision 쓰기
  경로 없음(grep 검증) + 테스트 2건으로 양방향 불변 증명( recommendation 전 필드 불변,
  결정 row 전 필드 불변)
- [x] 사용자 결정 append-only 이력 + 현재 결정 조회(:137) — update/delete 경로 없음,
  `get_current_decision`은 `(created_at, id)` 역순 첫 행
- [x] 변경 사유/시각 저장(FR-10) — `decision_reason`(nullable) + `created_at`
  (`utc_now_naive`)
- [x] 사용자 경로 6종 어휘(R-D2.1) — DELETE_CANDIDATE 포함 전체 기록 성공 테스트
- [x] 커맨드 계약 exit 0 — 위 Verification 표 (최종 656 passed + 4 skipped)
- [x] 범위 한정 — services 파일 1 + 테스트 파일 1, 기존 파일 무수정

## Worker decisions (Coordinator 기록 후보)

1. **R-D2.3 FK 사전 조회 — 미실시(위임 판단, 최소 구현)**: `recommendation_id` 존재 확인을
   위한 사전 조회 없이 FK 선언에만 의존했다. 근거: SQLite는 `PRAGMA foreign_keys` 기본
   off이고 `build_engine`이 설정하지 않으며(P5-5 기록된 한계 — 무접촉 계층), 사전 조회는
   그 환경에서 best-effort에 불과하다. 테스트는 in-memory row로 성립 케이스만 증명한다
   (스펙 지시 그대로). 더 강한 사전 조회 검증이 필요하면 후속 인프라 결정으로 부의한다
   (§7.7 기록 후보).
2. **R-D2.4 decision_reason nullable 정합 판정**: 스키마는 DATA_MODEL :132 문자 그대로
   nullable이고, FR-10 "변경 사유 저장"과의 정합은 "사유 수집은 Phase 7 UI 책임(변경 시
   사유 입력 prompt)"으로 판정 — docstring에 기록. MVP 백엔드는 사유 없는 결정 기록을
   허용한다(스케줄상 Phase 7 UI가 prompt를 강제).
3. **순서/tie 테스트는 직접 삽입 관행**: `record_decision`은 실시간 시계를 쓰므로 동일
   created_at tie를 실호출로 재현할 수 없어, P5-5 `list_evaluations` 테스트 선례대로
   명시적 `created_at`/`id` 직접 삽입으로 결정적 순서를 고정했다(스펙 테스트 6/7의
   "(created_at, id) 결정성 — tie는 id로" 요건 충족). 서비스 경로는 별도 테스트
   (`test_get_current_decision_none_without_history_then_recorded_row`)에서 `None` ->
   record -> 왕복으로 증명.

## Risks and limitations

- **FK runtime 강제 없음(환경 의존)**: R-D2.3 decision 1과 동일 — SQLite FK PRAGMA 공백
  환경에서 존재하지 않는 `recommendation_id`/`repository_id` 기록이 DB 수준에서 거부되지
  않을 수 있다. P5-5에서 기록된 한계의 계승이며 본 태스크 범위 밖(인프라 결정).
- **`get_current_decision`의 "유효한" 정의**: DATA_MODEL :137의 "가장 최근의 유효한 결정"
  에서 "유효한"을 별도 상태 필드 없이 "존재하는 최근 행"으로 해석했다(UserDecision에
  상태 컬럼 없음 — P6-1 스키마 그대로). 무효화 메커니즘이 필요해지면 스키마 결정이 필요하다.
- Decision History UI(FR-09)와 변경 시 사유 입력 prompt는 Phase 7 — 현재는 서비스 함수 +
  테스트만 존재(스펙 범위 밖 명시).

## Remaining work

- Phase 6-6(개선 명세서 MD), P6-7(문서), P6-8(QA) — 후속 태스크.
- Decision History UI + 사유 입력 prompt(Phase 7, FR-09/R-D2.4).
- 필요 시 `recommendation_id`/`repository_id` 사전 조회 검증 또는 FK PRAGMA 인프라 결정
  (위 decision 1, Coordinator 부의).