# 릴리스 체크리스트

Phase 체크포인트·공개 릴리스 직전 점검 절차다(DEVELOPMENT_PLAN Phase 9 작업 "릴리스
체크리스트"). **이 문서는 점검 절차 문서다** — 아래 수치는 작성 시점(P9-3, 2026-12-28)
관측이며, 실행 결과는 다음 릴리스 시점의 실측으로 기록한다(발명 금지 — [온보딩 가이드](ONBOARDING.md)
§5.1 "작성 시점 관측" 한정어 관행 계승).

**사실 기준:** 명령 계약·버전·체크포인트 관행의 단일 출처는 인용 대상 문서다 — 여기서는
점검 순서와 기준만 안내한다.

## 1. 검증 명령 계약 (8종 전부 exit 0)

- 단일 출처: [개발 실행 문서](DEVELOPMENT.md) §검증 명령 계약 — 8종 표(백엔드 install/
  lint/format/test + 프론트 install/lint/test/build)를 여기에 재게재하지 않는다.
- 베이스라인 수치: **최신 파동 보고서가 기준이다**(온보딩 가이드 §5.1 관행 — 테스트가
  추가되면 수치 베이스라인은 갱신된다). 작성 시점(P9-3) 관측값: pytest 897 passed +
  4 skipped / frontend 314 passed · 36 files / ruff 158 files / build 182 modules —
  point-in-time 값이다.
- 백엔드 의존성 설치(계약 #1)는 로컬에서 `backend/pyproject.toml` 무변경 시 skip 선례가
  있다(P9-1/P9-2 보고서) — 무변경 proof(git diff 0행)와 함께 기록한다.

## 2. 문서·인용 drift 점검

- **절명 우선 관행**: 문서 본문의 인용은 행번호 대신 절명 + 경로/심볼 인용이다(P9-2
  결정 9 — drift 방지). 점검 항목: 인용한 절명이 실재하는지 / 인용 경로가 실재하는지 /
  verbatim 인용이 원문과 일치하는지.
- **NC 큐 관행**: drift 발견 항목은 즉시 고치지 말고 NC 큐에 기록해 차기 접촉 wave로
  라우팅한다(P8-7/P9-1 선례 — stale 내용 verbatim 보존).
- 상호 링크 앵커 유효성: README 문서 목록 / 온보딩 가이드 §6 매핑 표 / 데이터·개인정보
  §1 범위 표.

## 3. 체크포인트·커밋 관행

- 체크포인트 선례: Phase 8 체크포인트(`4a496ec` — 과거 완료 이벤트의 해시 앵커)는
  [Project context](PROJECT_CONTEXT.md) §7.9 integration decisions 기록 + §1 상태 갱신 +
  push + CI green 관측 + 오너 보고서 전달 패턴이다(관측 — `.orca/state/STATE.md`
  체크포인트 행; 오케스트레이션 표면 — 공개 범위는 오너 큐).
- commit·push·CI 관측은 Coordinator 영역이다 — 워커는 commit/push 하지 않는다(관행).
- push 후 CI run green을 관측해 기록한다(`.github/workflows/ci.yml` — main push
  트리거 관측).

## 4. 버전 호환 (관측된 버전만)

| 항목 | 작성 시점 관측값 | 출처 |
|---|---|---|
| Python | 3.13.5 (3.13.x 라인) | [온보딩 가이드](ONBOARDING.md) §2.1 미러 |
| Node.js | 26.15.1 (26 LTS 라인) | 같은 §2.1 |
| npm | 11.21.3 (Node 동봉) | 같은 §2.1 |

전체 스택 표(ruff·pytest·vitest 버전 등)의 단일 출처는 [개발 실행 문서](DEVELOPMENT.md)
§요구 환경이다. 미관측 버전(Git CLI 등)은 기재하지 않는다(관측 아님).

## 5. 공개 표면 점검

- 공개 준비 산출물(P9-1~P9-3): README 온보딩 영역 / LICENSE(copyright holder 실명
  채움 — 오너 큐 대기) / CONTRIBUTING / 이슈 템플릿.
- 시크릿 스캔: 커밋 diff에 토큰·자격증명·machine-local 런타임 상태(`.orca/local/`)가
  없는지(AGENTS.md 안전 규칙 + `.orca/` 경계 관행).