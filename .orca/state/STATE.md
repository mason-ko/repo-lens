# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 2 구현 (Local Repository Manager)
- **Objective:** Phase 2: 선택 저장소 전용 Workspace clone/update, 경로 검증, Git CLI 인자 안전, 실패 보고·재시도
- **Current milestone:** M3 진행 중 — Phase 1 완료·검증·push·CI green(2026-12-27), Phase 2 Run 생성 + Wave 1 디스패치
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-27

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- Phase 2 Wave 4: P2-5 QA 게이트(`spec-p2-qa.md`) 디스패치 — Wave 1·2·3 settlement 완료(P2-1 ebeebdd / P2-2 9536870 / P2-3 3b8e927 / P2-4 8c27d68)
- QA 통과 시: Phase 2 체크포인트 보고 → push + CI 관측 → Phase 3 착수(정적 분석 엔진)

## Blockers / decisions
- 하드 블로커 없음 — **사용자 대기(비차단)**: `.env` `GITHUB_TOKEN` 설정 시 Phase 1 실계정 sync 1회 실측 (QA special handling 대기 기록 — Phase 2 차단 아님)
- §7.3 결정 기록(272b3d7): 클론은 동기 배치(§8 작업 상태 메커니즘은 Phase 3 이연 — §7.2-3 기대 supersede), **DATA_MODEL 갭 플래그**: 클론 작업/오류 엔티티 부재 → 오류 이력 영속화는 신규 테이블 필요(제품 오너 검토 항목, 임의 invention 금지)
- §7.3 safety contract: 토큰은 GIT_CONFIG_* env로만(subprocess argv·.git/config·로그 금지), GIT_TERMINAL_PROMPT=0, clone_url 미신뢰(URL은 검증 세그먼트로 구성), realpath 포함 검사, 인자 배열 전용 shell=True 금지
- 이월 유지: httpx2(Starlette 외부 제약 — httpx==0.29.0 유지), script.py.mako, 동시 sync 잠금, jsdom/testing-library 의존성 결정

## Next action
- P2-5 QA settlement → 판정 APPROVED면 Phase 2 체크포인트 보고 + push + CI 관측 → Phase 3(정적 분석 엔진) 착수

## Recent completed work
- 2026-12-27: P2-4 settlement (8c27d68) — DEVELOPMENT.md §9(+149 순수 삽입) + README 항목 8 + 인용 행 3, 61행 대조표 + 독립 spot check 7건 일치, 오염 0건, 문서 불일치 발견(ARCHITECTURE §7→실제 §5)을 무수정으로 처리
- 2026-12-27: P2-3 settlement (3b8e927) — 클론 서비스+API 5파일, pytest 193 passed+1 skipped(기존 144 유지+신규 50) 독립 재실행, 오염 0건, worker 결정 10건 수락(D2 AUTH_FAILED 우선 순서는 git 403 래핑 근거 확인)
- 2026-12-27: P2-1 settlement (ebeebdd) — git runner+경로 검증 5파일, pytest 143 passed+1 skipped(symlink skip=스펙 허용, CI에서 실행 예정) 독립 재실행, 오염 0건, worker 결정 5건 수락(git prepend/fullmatch/스크러브 순서/check=False 명시/typed 오류 계층)
- 2026-12-27: P2-2 settlement (9536870) — 클론 UI 11파일(pinned 계약), 테스트 76/76(44 유지+32 신규)·lint·build exit 0 독립 재실행, 오염 0건, worker 기록 설계 3건 수락
- 2026-12-27: Phase 1 완료 — QA APPROVED(12b6f7b) + push(ab67814..04bab0b, 12커밋) + CI run 52082614708 green(pytest 52·vitest 44·build ✓, 로컬과 일치)
- 2026-12-27: P1-6 QA settlement — 완료 조건 5건 + 계약 8건 + smoke(401 경로) + 문서 12건 + 안전 4항목, 비차단 관찰 5건 기록
- 2026-12-27: Phase 2 착수 — PROJECT_CONTEXT §1 갱신 + §7.3 결정 11건(272b3d7), Run 생성, Wave 1 스펙 2건
- 2026-12-27: P1-5 settlement — DEVELOPMENT.md §8 + README 항목 7 / P1-3 (5fa5fb1)·P1-4 (4905fd6)·P1-1 (8cb6aa1)·P1-2 (f8f6527) settlement
- 2026-12-21: Phase 0 완료·검증 — QA APPROVED + push(16커밋) + CI 첫 run green(20/20 step)