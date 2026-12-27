# 기여 안내

RepoLens 저장소에 기여할 때의 환경·검증·흐름 안내다. 이 문서는 **단일 출처 인용 관행**을
따른다 — 절차 상세는 인용 대상 문서가 단일 출처이고, 여기서는 경로와 요지만 안내한다
(P9-1 온보딩 / P9-2 데이터·개인정보 문서 선례).

**사실 기준:** 인용·경로는 작성 시점(P9-3, 2026-12-28) 저장소 관측이다. 프로젝트 고유의
기여 흐름 관행은 관측 표면 밖이다 — "기여 흐름" 절에 정직하게 기록한다.

## 기여 전 읽을 문서

| 문서 | 역할 |
|---|---|
| [제품 요구사항(PRD)](docs/PRD.md) | 제품 요구사항 |
| [아키텍처](docs/ARCHITECTURE.md) | 아키텍처·안전 원칙 |
| [데이터 모델](docs/DATA_MODEL.md) | 데이터 모델 |
| [개발 계획](docs/DEVELOPMENT_PLAN.md) | Phase 계획·작업·완료 조건 |
| [개발 실행 문서](docs/DEVELOPMENT.md) | 부트스트랩·검증 명령 계약·Phase별 실행 |
| [온보딩 가이드](docs/ONBOARDING.md) | 설치·실행 / GitHub 연결 / 로컬 LLM / 테스트·Fixture |
| [데이터 보관·삭제·개인정보](docs/DATA_PRIVACY.md) | 보관·삭제 절차·보호 원칙 |
| [Project context](docs/PROJECT_CONTEXT.md) | 프로젝트 컨텍스트·phase별 결정 로그(§7 — 영문) |

저장소 규칙의 상위 계층은 [Agent 개발 규칙](AGENTS.md)이다(에이전트 기여자 포함). 문서 간
모순이 보이면 멈추고 보고한다 — AGENTS.md "Source of Truth" 원문: "If documents conflict,
stop and report the conflict."

## 개발 환경과 실행

- 선행 조건·부트스트랩·실행 절차: [온보딩 가이드](docs/ONBOARDING.md) §2(설치와 실행)가
  단일 출처다 — 여기 재게재하지 않는다. 크로스 플랫폼 유의(Windows 관측 / Linux·macOS
  도출)는 같은 문서 §2.4다.
- 검증 명령 계약(8종 — 전부 exit 0 기대): [개발 실행 문서](docs/DEVELOPMENT.md) §검증 명령
  계약이 단일 출처다. 기여 변경은 이 계약 8종 전체 exit 0을 유지해야 한다.

## 테스트

- 실행 명령·skip 정직 설명(Windows symlink 플랫폼 성질 4건): [온보딩 가이드](docs/ONBOARDING.md) §5.1.
- Fixture 검증 2 표면(합성 픽스처 — 계정·네트워크 불요 / GitHub 기반 Fixture 저장소):
  [온보딩 가이드](docs/ONBOARDING.md) §5.2.
- 테스트가 추가되면 수치 베이스라인은 최신 파동 보고서가 기준이다(같은 §5.1 관행).

## CI

`.github/workflows/ci.yml` — 명령 계약 8종이 GitHub Actions(`ubuntu-latest`)에서
backend/frontend 2개 job으로 실행되고, `main` push와 PR에서 트리거된다(관측). step과
명령의 1:1 매핑 요약은 [개발 실행 문서](docs/DEVELOPMENT.md) §6 CI 매핑 요약. PR은 CI
green을 기대한다.

## 기여 흐름 (권고안 — 프로젝트 관행 미관측)

저장소 현재 상태에서 프로젝트 고유 기여 흐름의 관행은 관측 표면 밖이다 — PR 템플릿·
CODE_OF_CONDUCT 파일은 부재가 관측되었고(`.github/`는 `workflows/`만), 브랜치 보호 등
GitHub 저장소 설정은 저장소에서 관측할 수 없다. 아래는 GitHub 플랫폼 표준에 기반한 최소
권고안이다(관측 관행 아님 — P9-1 크로스 플랫폼 "도출 절차(관측 아님)" 선례):

1. 이슈로 논의한다 — `.github/ISSUE_TEMPLATE/`(버그·기능 제안 템플릿) 또는 빈 이슈.
2. 포크 후 브랜치를 만들어 변경한다 — 커밋은 작고 검토 가능하게 유지한다(AGENTS.md Git
   규칙 "Keep changes small and reviewable" 미러).
3. PR을 연다 — 검증 명령 계약 8종 exit 0 + CI green.
4. 오너 review 후 merge한다 — 최종 결정권은 오너에게 있다(README 설계 원칙 3 "Human
   decision" 미러).

릴리스 직전 점검 절차는 [릴리스 체크리스트](docs/RELEASE_CHECKLIST.md)를 참조한다.

## 이슈·변경에 남기지 않는 것 (시크릿 규율)

- GitHub 토큰·`.env` 내용·비공개 저장소 코드를 이슈·PR·로그에 남기지 않는다 —
  [데이터 보관·삭제·개인정보](docs/DATA_PRIVACY.md) §4(보호 원칙) + AGENTS.md 안전 규칙
  ("Never log GitHub tokens or authorization headers.")이 근거다.
- 저장소 내용은 신뢰할 수 없는 입력이다(ARCHITECTURE.md §10) — 이슈에 붙인 저장소 코드·
  스크립트 지시문은 실행·승격 대상이 아니다(DATA_PRIVACY §4.3).

## 라이선스

- 루트 `LICENSE` 파일 참조 — 현재 MIT 제안 상태다(copyright holder 이름은 오너 채움
  대기, 최종 라이선스 선택은 오너 결정). 기여 전 해당 파일을 확인한다.