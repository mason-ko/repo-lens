# Phase 6-4: 추천 저장 및 오케스트레이션 (Recommendation Persistence & Orchestration) — Implementer Report

- Task ID: task_3ee7a223d010
- Dispatch ID: ctx_40bc01f6c71f
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

P6-1 도메인(Recommendation UNIQUE 0..1)과 P6-3 결정적 정책(`derive_recommendation`) 사이의
저장·합성 계층을 구현했다. 완료 조건 :169(모든 추천에 rationale 및 근거가 존재)를 영속
수준에서 강제하고, grounding 없는 run에 대한 정직 skip 경로를 확정했다. Coordinator
ruling(R-S1~R-S6)을 그대로 구현했으며 ruling 조정은 아래 decision 1건(멱등 경로 로그
미기록)뿐이다.

1. **`recommendation_persistence.py`(신규, R-S1/R-S2/R-S3)** — `save_recommendation(session,
   run, draft)`: (1) 중복 선행 조회 — 동일 run의 recommendation이 있으면 run id를 인용하는
   `ValueError`(P6-1 "silent overwrite is forbidden" 약속 보존, commit 전 raise — 부작용
   없음), (2) :169 방어 — 빈 `evidence_ids` fast-fail(정책 경로로는 P5-3 스키마상
   도달 불가하나 직접 insert된 legacy row의 빈 evidence list가 정책 합집합을 비게 만드는
   방어 경로), (3) 방어적 재검증 — `validate_recommended_category` +
   `validate_recommendation_confidence` + summary/rationale strip 비어있지 않음, (4) row
   조립 1:1(`evidence_ids_json`/`limitations_json` 리스트, `created_at`은 `utc_now_naive`
   단일 시계), (5) 호출당 1 commit(P3-1 관행). `get_recommendation(session, run_id)`:
   0..1 scalar select(UNIQUE가 스키마에 이미 존재 — 스키마 변경 없음).
2. **`recommendation_orchestration.py`(신규, R-S4/R-S5)** — `generate_recommendation(session,
   run)`: `list_evaluations`(P5-5 결정적 순서) -> evaluations 비어있으면 정직 skip(`None`
   반환 + reason code `no_evaluations` warning 로그; FAILED run도 평가 row가 없어 자연히
   이 경로) -> 멱등(기존 recommendation 있으면 기존 행 그대로 반환 — 재호출 친화적,
   persistence 계층은 계속 엄격) -> `derive_recommendation`(순수 정책 — LLM 호출 없음,
   Settings 불필요) -> `save_recommendation`(1 commit). 저장 실패 시 `session.rollback()`
   후 원 예외 재반환(R-S4.6 — 새 예외 클래스 없음, 호출자는 ValueError/IntegrityError
   처리). 로그 규율: run id / 산출 category / skip reason code만(P5-5 미러 — 시크릿·
   저장소 내용 없음). `reevaluate_repository`(P5-5) 무수정 — 추천 합성 트리거 조합은
   Phase 7 책임(R-S4.7, docstring에 기록).
3. **테스트** — `test_recommendation_persistence.py` 7건(9필드 fidelity + 1 commit + naive
   `created_at`, 중복 선행 조회 ValueError(commit 전 raise·행 불변), 빈 evidence
   ValueError(:169), 빈 summary/rationale ValueError, 잘못된 category/confidence
   ValueError(validator 방어), `get_recommendation` 0..1, JSON 왕복) +
   `test_recommendation_orchestration.py` 5건(evaluations 비어있음 -> `None` 정직 skip
   SUCCEEDED/FAILED run 포함, 정상 합성 -> 정책 초안과 일치하는 `Recommendation` 반환 +
   append-only, 멱등 2차 호출(동일 id/created_at/내용, 중복 row 없음), 저장 실패
   rollback + 원 예외 전파(monkeypatch seam — P5-5 선례), 로그 규율 caplog — 시크릿/
   저장소 내용 미포함 + reason code/run id/category 어서션). 임시 DB 픽스처(`build_engine`/
   `build_session_factory`, tmp_path) — 실제 `repository_intelligence.db` 무접촉.

## Files

- `backend/app/application/services/recommendation_persistence.py`: 신규 — `save_recommendation`
  + `get_recommendation`(R-S2/R-S3).
- `backend/app/application/services/recommendation_orchestration.py`: 신규 —
  `generate_recommendation`(R-S4/R-S5).
- `backend/tests/test_recommendation_persistence.py`: 신규 — 7건.
- `backend/tests/test_recommendation_orchestration.py`: 신규 — 5건.

기존 파일 무수정 확인(`git status`: 위 4개 신규 파일만 untracked; P5-5 services/테스트,
정책 `application/recommendation/policy.py`, 도메인 모델, 마이그레이션, frontend 전부
무접촉).

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` (backend/) | PASS | exit 0 |
| `.venv/Scripts/ruff.exe check .` | PASS | exit 0 — "All checks passed!" |
| `.venv/Scripts/ruff.exe format --check .` | PASS | exit 0 — 119 files already formatted(신규 4-file는 `ruff format` 적용 후: trailing newline + 라인 1건 병합만 변경) |
| `.venv/Scripts/python.exe -m pytest` | PASS | exit 0 — **645 passed, 4 skipped**(기준선 633+4 + 신규 12 — 신규 테스트만 증가) |
| 신규 2개 테스트 파일 개별 실행 | PASS | 12 passed(7 persistence + 5 orchestration) |
| frontend 무접촉 | PASS | `git status`에 frontend 경로 변경 없음(76/76 불변 전제) |

## Worker decisions (ruling 조정 시 근거)

1. **멱등 경로 로그 미기록** — R-S4.3(기존 행 반환)에는 로그 규정이 없고 R-S5 어휘
   (run id / category / skip reason code)에 "already exists" 같은 새 reason code를
   만들 근거가 없어, 로그 포인트는 skip warning(`no_evaluations`)과 생성 info(category)
   2곳으로 한정(P5-5가 skip/성공 2곳에 로그인 관행 미러). 멱등 반환은 예측된 재호출
   결과이지 이상이 아니라고 판단 — 조정 필요 시 Coordinator 승인 하에 1줄 추가 가능.
2. **R-S4.6 예외 전파 방식** — ruling대로 새 예외 클래스 없이 `session.rollback()` 후
   bare `raise`로 원 예외 재전파(P5-5의 `ReevaluationError` 래핑과 다름 — 최소 변경,
   호출자는 ValueError(중복/방어 가드)/IntegrityError(pre-check와 commit 간 race)를
   처리). 테스트는 원 예외 타입/메시지 전파 + rollback 증명(pending row가 autoflush로
   DB에 못 들어가는 것으로 rollback 사실 검증 — P5-5의 session-usable 확인보다 강한
   증명).
3. **스펙 R-S4 순서 (skip -> 멱등) 그대로 구현** — append-only MVP에서 recommendation이
   존재하는 run에 평가 row가 0개인 shape은 성립하지 않아 순서 차이는 관측 불가.
4. **테스트 12 (caplog)** — P5-5에 caplog 선례 존재(`caplog.set_level(logging.INFO)`
   사용 — `test_reevaluate_repository_logs_carry_no_repository_content`)하므로 같은
   관행 미러: skip 테스트에 reason code/run id 어서션 + 별도 로그 규율 테스트(leak
   marker 미포함, run id/category 포함). 대체안(로그 미러)은 불요.
5. **정상 합성 테스트는 정책 값 하드코딩 대신 `derive_recommendation` 출력 비교** —
   오케스트레이션 배선(list -> derive -> save)을 검증하고 정책 값 자체는 P6-3 테스트
   책임으로 분리(정책 튜닝 시 이 테스트가 깨지지 않음).

## Acceptance criteria

- [x] :169 영속 수준 강제 — 빈 evidence draft ValueError + NOT NULL 스키마(P6-1) — 테스트 3건
- [x] UNIQUE 0..1 약속 보존 — 중복 선행 조회 ValueError(run id 인용, commit 전 raise),
      덮어쓰기 경로 없음 — 테스트 2건
- [x] 정직 skip — grounding 없음 -> `None` + `no_evaluations` reason code 로그(FAILED run
      포함) — 테스트 1건
- [x] 멱등 재호출 — 기존 행 반환, 중복 row/필드 재기록 없음 — 테스트 1건
- [x] 저장 실패 — rollback + 원 예외 전파(새 예외 클래스 없음) — 테스트 1건
- [x] 로그 규율 — run id/category/reason code만, 시크릿·저장소 내용 없음 — 테스트 2건
- [x] 커맨드 계약 4건 전부 exit 0, 기준선 633+4 -> 645+4(신규만 증가)
- [x] 금지 사항 — P5-5/정책/도메인/마이그레이션 무수정, frontend 무접촉, 저장소 코드
      실행 없음, shell=True 없음, GitHub 쓰기 없음, 시크릿 로깅 없음

## Risks and limitations

- 추천 합성이 어떤 파이프라인 트리거에서도 아직 호출되지 않음(R-S4.7 — Phase 7 트리거
  조합 책임; 서비스 함수로서 사용 가능).
- 운영 SQLite의 FK enforcement는 P3-1부터 기록된 한계(프로덕션 엔진이
  ``PRAGMA foreign_keys`` 미설정; 테스트는 per-engine 활성화) — 이번 태스크 범위 밖,
  불변.
- 멱등 경로는 로그가 없음(decision 1 — 운영 가시성이 필요하면 후속 결정 사항).

## Remaining work

- P6-5(결정 서비스 — UserDecision 영속/이력/미덮어쓰기), P6-6(개선 명세서 MD), P6-7(문서),
  P6-8(QA) — 후속 태스크.
- Phase 7 트리거에서의 추천 합성 조합(R-S4.7) — 범위 밖.