# Phase 4-2: Evidence issuer — 근거 발급 + 오케스트레이션 통합 (backend) — Implementer Report

- Task ID: task_d20d76f349c9
- Dispatch ID: ctx_e19e9ad5e419
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

P4-2 스펙대로 결정론적 Evidence 발급기(`evidence_issuance.py`, 진입점 `issue_run_evidence(session, *, run, repository, repo_path, scan, facts) -> list[Evidence]` — 고정 서명 그대로)를 구현하고 `run_analysis` 수명주기에 통합했다(§7.5 결정 5 — fact 영속화 직후·finish 직전, "Facts + Evidence Persistence" 단일 단계). 5개 source_type 전부 발급: FILE(documentation/testing/ci 경로별 + structure symlink 샘플), MANIFEST(매니페스트 경로별 — dependencies 요약 observation **병합**, 중복 발급 회피), GIT_HISTORY(커밋당 1건 ≤20, 고정 어휘), STATIC_ANALYSIS(structure/languages/size 사실당 집계), GITHUB_METADATA(repository 행 요약 1건 — 최우선 발급). coverage 규칙(결정 3): PRESENT/ABSENT 사실 보유 category는 같은 run/category Evidence ≥1건 보장(finer-grained 근거가 없는 category에는 coverage grounding 행 1건), UNKNOWN(설계상)/NOT_APPLICABLE은 발급 의무 없음. content_hash=발급 시점 원시 바이트 sha256(결정 7 — 읽기 불가/디코딩 실패 시 None + observation 사유 기록), excerpt ≤2KiB+`…[truncated]` mark(결정 8), locator는 결정론적 파생 시에만(requirements 줄 스캔 / pyproject `[project]` dependencies 블록 — 줄 번호 절대 발명 안 함), cap `EVIDENCE_MAX_PER_RUN=500` 도달 시 warning+중단(결정 9 — silent 절단 금지), 발급 실패 격리(warning+중단+rollback, run 상태 무영향, 부분 발급 허용). 단위 테스트 11 + 오케스트레이션/통합 7 = **18건 신규 전부 통과**, 커맨드 계약 4종 전부 exit 0 실측(§Verification), 전역 스위트 482 passed + 4 skipped(기준선 431+4 유지 + 병행 P4-3의 33건 포함). validity 재검증/lookup API는 범위 밖(P4-3 병행 워커 소유) — 변경 없음.

## Files

- `backend/app/application/services/evidence_issuance.py`: **신규(712줄)** — 발급기 본체. 공개 진입점 `issue_run_evidence` + 고정 상수(`EVIDENCE_MAX_PER_RUN=500`, `FILE_SAMPLE_LIMIT=20`, `GIT_SUBJECT_MAX_CHARS=100`, `TRUNCATION_MARK="…[truncated]"`, `GITHUB_METADATA_CATEGORY="structure"` — Worker 결정 1). 내부: `_Issuance` 상태 객체, `_issue`(cap 가드 일원화), `_content_fields`(단일 읽기 — hash/excerpt/text/실패 suffix), `_requirements_locator`/`_pyproject_locator`/`_manifest_locator`(결정론 파생만), category별 발급 함수 6종(매핑 표 §아래), `_issue_coverage_grounding`(category별 fallback), `_run_issuance`(결정론적 순서: metadata → fact별(fact 조립 순서) → coverage). 격리: `_CapReached`(rollback 없음 — cap은 DB touch 전에 감지)와 generic `except Exception`(warning + `session.rollback()` best-effort + 중단) 분리. **무접촉 계승**: `issue_evidence`(P4-1)의 일관성 가드·fast-fail 그대로 소비(`repository_id=run.repository_id` 전달), `MANIFEST_DEFINITIONS`/`GIT_RECENT_COMMITS_*`(P3-2/P3-3 상수 소비 — 복사 아님), `EVIDENCE_EXCERPT_MAX_BYTES`(P4-1 상수 소비).
- `backend/app/application/services/analysis_orchestration.py`: **수정(+19/−5)** — `issue_run_evidence` import 1줄 + `_analyze`의 fact 영속화 로그 직후·status 매핑 직전 발급 호출(+count 로그) + 모듈/진입점 docstring의 수명주기 기술 갱신. 3개 FAILED 경로는 호출 자체를 건너뜀(조기 return 유지 — 결정 5). 그 외 로직 무변경.
- `backend/tests/test_evidence_issuance.py`: **신규(1234줄, 테스트 18건)** — 단위 11(합성 ScanResult+facts 주입: 매핑 표 전수, 샘플 상한, coverage 규칙+면제, excerpt 2KiB 경계+mark(다국어 문자 경계 포함), content_hash 정확값/읽기 불가/디코딩 실패, locator 파생 실측(requirements/pyproject 멀티라인/인라인/미파생 3종/읽기 불가), cap 중단+warning, git 어휘 고정+한계+malformed skip, symlink 미추적, dependencies 병합+coverage, issuer 예외 격리(단위)) + FAILED 0건 2 + 격리 통합 1 + 통합 4(python baseline 전수 대조 — hash/locator/observation/run 스코프, PARTIALLY_SUCCEEDED 부분 발급, 빈 저장소 GIT_HISTORY 0건, existence-only UNKNOWN 무의무). 고아 세션 관행: 속성 단정은 세션 블록 내부(per-call commit 만료 — P4-1 fixture 관행 계승).
- `backend/tests/test_analysis_orchestration.py`: **무변경** — 기존 assert 중 발급 부재를 기대하는 충돌분 0건(기존 테스트는 facts/status/commit_sha/logs만 단정) 확인. 스펙이 허용하는 "충돌분만 최소 수정" 대상이 없었음.
- `.orca/state/reports/task_d20d76f349c9-implementer.md`: 본 보고서.
- 무접촉 경로 일체 미수정(`git status`로 소유 범위 확인 — 병행 P4-3 워커의 변경분(`app/main.py`, `app/api/**`, `evidence_service.py`, `test_evidence_api.py`)은 무접촉 유지, 내 변경과 트리에서 분리됨).

## Verification

| Command/check (cwd `backend/`) | Result | Evidence |
|---|---|---|
| 기준선(변경 전) `pytest -q` | PASS | `431 passed, 4 skipped, 1 warning in 21.02s` — 태스크 시작 기준 그대로 확인(세션 초입 실측) |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 명시 echo(pip 업그레이드 notice만 출력) |
| `.venv/Scripts/ruff.exe check .` | PASS | 최종 전역 실행 `All checks passed!` + exit 0 명시 echo. 최초 신규 모듈 실행은 발견 2건: I001(import 정렬 — `--fix`) + F401(`ScannedFile` 미사용 import — 스캔 분류 미소비로 제거, Worker 결정 6) 수동 정리 후 통과 |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `82 files already formatted` + exit 0 명시 echo. 신규 2파일은 먼저 `ruff format`으로 정규화(P3-1 관행) 후 재검증 |
| `.venv/Scripts/python.exe -m pytest tests/test_evidence_issuance.py -q` | PASS(최종) | `18 passed in 2.46s`. 이력: 1차 `11 failed` — `issuance_setup` fixture의 두 번째 commit이 `repository`를 재만료 → detach 속성 접근 `DetachedInstanceError`(최종 commit 후 양 인스턴스 `refresh`로 수정); 2차 `2 failed` — ①git 테스트 `19 != 20`: **구현 결함**(원시 리스트를 잘라 malformed가 한도 예산을 소진 — 한도를 "발급 행" 기준으로 수정: malformed skip은 예산 미소비) ②deps 테스트 detach(단정 블록 내부 이동); 3차 전건 통과 |
| `.venv/Scripts/python.exe -m pytest tests/test_analysis_orchestration.py -q` | PASS | `23 passed in 7.43s` — 통합 호출 추가 후 기존 스위트 무손상(무변경 파일) |
| `.venv/Scripts/python.exe -m pytest -q` (전역 최종) | PASS | `482 passed, 4 skipped, 1 warning in 24.62s` + exit 0 명시 echo. 분해: 기준선 431 + 신규 18 + **병행 P4-3의 33**(`tests/test_evidence_api.py` 단독 실측 `33 passed`). 이력: 최초 전역 실행은 병행 P4-3 진행 중 파일의 collection 오류 3건(`test_evidence_api/test_health/test_repositories_api` — FastAPI `Query` default in `Annotated` 단정)으로 중단 → 해당 경로는 무접촉이라 내 테스트는 격리 실행으로 검증, 최종 실행 시 P4-3측이 자기 파일을 수정해 collection 복구 → 전수 통과 |
| `git status --short` 소유 범위 | PASS | 내 변경: orchestration(M) + issuance/테스트(신규) + 보고서. 무접촉 경로 변경 0건 |
| 시크릿/무관 변경 diff inspect | PASS | orchestration diff = docstring 2곳 + import 1줄 + 발급 호출/로그 1블록뿐. 로그는 run_id/count만(저장소 내용·토큰 미출력 — AGENTS safety). observation의 내용(경로/sha8/카운트)은 DB 기록일 뿐 로그 아님 |

테스트가 고정하는 주요 동작: 매핑 표 전수(5 source_type + GITHUB_METADATA 최우선·고정 어휘), coverage(ABSENT category grounding 행, UNKNOWN/NOT_APPLICABLE 무의무·무행), excerpt 경계(정확히 2048바이트 mark 없음 / 초과 시 mark 부착+문자 경계 절단+한글 3바이트 시퀀스 무손상), content_hash(sha256 정확값, 소실 파일→None+"unreadable" suffix, 비UTF-8→None+"not UTF-8 decodable" suffix, Evidence는 그대로 발급), locator(requirements {3,5} 실측, pyproject 멀티라인 {3,6}·인라인 {5,5}, package.json/go.mod/읽기 불가→None), cap(상한 도달 행 수+warning 로그+이전 발급 행 커밋 유지), git 어휘(`commit <sha8> <date> <subject>` 고정, subject 100자 무마크 절단, 20행 한계, malformed skip), symlink(내용 미읽음 — excerpt/hash None, 대상 내용 미누출), dependencies 병합(행 1건+요약 suffix+coverage 행), 격리(중단 후 부분 발급 유지·세션 사용 가능·run 상태 무영향·fact 영속화 유지), FAILED 0건(2 경로), 통합 대조(baseline 9 category 전부 row 보유+5 source_type+run 스코프 일관성+VALID, pyproject locator {3,7}·requirements {2,3} 실측, 한국어 subject 왕복, FILE 경로 집합 정확, PARTIALLY_SUCCEEDED 발급 유지, 빈 저장소 git 행 0+category 행 0, existence-only dependencies 행 0+manifest locator None).

## 발급 매핑 표 — 고정본 (P4-4 검증 계약이 참조하는 구현 상태)

| fact category / 소스 | source_type | 행 수·조건 | source_path | locator | excerpt / content_hash | observation 어휘(고정) |
|---|---|---|---|---|---|---|
| (repository row) — run당 1회, 최우선 | `GITHUB_METADATA` | 1건(FAILED 제외 모든 run) | None | None | None / None | `repository metadata: full_name={full_name}; visibility={visibility}; default_branch={default_branch\|(none)}` |
| documentation / testing / ci | `FILE` | PRESENT 사실의 value 경로별, 사실당 ≤`FILE_SAMPLE_LIMIT`(20). testing은 `sample_paths`(P3-3가 이미 ≤20), 그 외 `paths` | 상대 POSIX 경로 | None(존재 근거 — 줄 범위 불요) | 읽기+디코딩 성공 시: 앞부분 ≤2KiB(초과 시 `…[truncated]`) / sha256 hex. 실패 시: None+suffix | `file present: {path}` + 실패 suffix(`; content unreadable at issuance` / `; content not UTF-8 decodable` / `; path rejected as unsafe`) 중 하나 |
| structure.symlinks (+) | `FILE` | symlink 경로별 ≤20 — **링크는 추적하지 않음**(내용 읽기 없음) | 링크 경로(상대 POSIX) | None | **None / None**(항상) | `symlink recorded: {path} (link not followed)` |
| manifest | `MANIFEST` | PRESENT 사실의 경로별 ≤20. paired dependencies PRESENT이면 observation에 요약 병합(중복 행 없음 — Worker 결정 5) | 매니페스트 경로 | **결정론적 파생 시에만**: requirements.txt = 파서 규칙 미러(`#` 제거 후 비어 있지 않은 줄)의 1-based 포괄 범위 `{line_start, line_end}`; pyproject.toml = `[project]` 내 `dependencies =` 키 줄→닫는 `]` 줄(인라인이면 동줄). 그 외 파서/실패 → None(절대 발명 안 함) | 파일 정책 위와 동일 | `manifest present: {path}` + (`; dependencies: {total_count} declared`)? + 실패 suffix |
| dependencies | (병합 — 행 없음) | 자체 행 0: 요약은 manifest 행 observation에 병합. category coverage는 grounding 행이 담당(Worker 결정 5 — 긴장 기록) | — | — | — | (병합 suffix) |
| git (`git.recent_commits` PRESENT만) | `GIT_HISTORY` | 커밋당 1건, run당 ≤`GIT_RECENT_COMMITS_LIMIT`(20) — **한도는 발급 행 기준**(malformed skip은 예산 미소비, Worker 결정 7). head/branch/commit_count 사실은 자체 행 없음 | None | None | None / None | `commit {sha[:8]} {date} {subject[:100]}`(subject 절단은 무마크 — Worker 결정 4) |
| structure / languages / size | `STATIC_ANALYSIS` | PRESENT 사실당 집계 1건 | None | None | None / None | `directories: {count} (empty: {empty})` / `symlinks: {count}` / `language {lang}: {files} files, {code_bytes} code bytes` / `total files: {count}` / `total bytes: {bytes}` / `binary files: {count}` / `oversized files: {count}` |
| coverage grounding(결정 3 보장 행) | `STATIC_ANALYSIS` | finer-grained 행이 0건인 의무 category당 1건(정렬 순) | None | None | None / None | `coverage grounding: category '{category}' has {n} PRESENT/ABSENT fact(s) without finer-grained grounding (scan covered {total_files} file(s))` |

발급 순서(결정론적): ① GITHUB_METADATA → ② 사실별 조립 순서대로 category별 정책 → ③ coverage grounding(category 사전 정렬). GITHUB_METADATA 행은 coverage 계산에서 제외(run 수준 맥락 — Worker 결정 1). cap은 전 행 합산 기준(도달 시 warning + 중단, 그 전 행은 per-call commit으로 유지).

## P4-4 검증 계약에 넘길 규칙 (고정)

1. **coverage 검증**: PRESENT/ABSENT 사실을 1개 이상 가진 category는 같은 run/category의 Evidence ≥1건을 가져야 함(위 표의 grounding 행 포함). **UNKNOWN(설계상)/NOT_APPLICABLE 사실은 무의무** — 해당 사실들의 부재를 위반으로 플래그하면 안 됨(결정 3 / 7.4 결정 3).
2. **coverage는 category 단위**: Evidence에 `fact_key` 컬럼이 없음(P4-1이 flag한 DATA_MODEL 갭) — 사실 단위 검증은 불가하며, 발급 측도 category 단위 보장(Worker 결정 2).
3. **GITHUB_METADATA 행**: category가 `"structure"`(Worker 결정 1 — Coordinator ruling 대기). 검증 시 run 수준 맥락으로 취급하고 category coverage 계산에서 제외(발급기가 그렇게 계산함).
4. **FAILED run = Evidence 0건**(호출 자체를 건너뜀). PARTIALLY_SUCCEEDED는 부분 발급 정상.
5. **excerpt 불변식**: 모든 행 excerpt ≤2048 UTF-8 바이트; 절단된 excerpt는 `…[truncated]`로 끝남. 발췌가 없는 행(FILE 실패/symlink/비파일 source_type)은 None.
6. **content_hash 불변식**: FILE/MANIFEST 행만 해시 가능; None이면 observation suffix가 사유를 기록(`unreadable`/`not UTF-8 decodable`/`path rejected as unsafe`). 해시 algorithm = sha256 hex(소문자 64자), 발급 시점 바이트 기준.
7. **locator 불변식**: MANIFEST 행의 line range만 존재(1-based inclusive, requirements/pyproject 파생); FILE/GIT_HISTORY/STATIC_ANALYSIS/GITHUB_METADATA 행은 locator None.
8. **GIT_HISTORY 불변식**: run당 ≤20행, observation은 `commit {8-hex} {ISO date} {subject≤100}` 어휘, source_path/content_hash/excerpt/locator 전부 None.
9. **cap**: run당 ≤500행; cap 도달 시 warning 로그가 남으므로 "행 수 == 기대 값" 검증은 cap 미도달 run에 한함(자연 카운트는 far below).
10. **run 스코프**: 모든 행 `analysis_run_id == run.id`, `repository_id == run.repository_id`(DATA_MODEL :85 가드가 발급 시 강제).
11. **symlink SAMPLE 행**: excerpt/content_hash None(링크 미추적) — "파일 근거는 해시로 재검증 가능"(:125)의 예외로 취급.
12. **validity**: 발급 시 전부 VALID; STALE/UNAVAILABLE 전이는 P4-3 재검증 소유 — 발급 불변식으로 검증하지 말 것.

## Acceptance criteria

- [x] 고정 진입점 `issue_run_evidence(session, *, run, repository, repo_path, scan, facts) -> list[Evidence]` — 서명 그대로
- [x] `run_analysis` 통합(결정 5): fact 영속화 직후·finish 직전, 고정 repo_path 재사용(결정 6 — 재해석 없음), FAILED 3경로 0건, PARTIALLY_SUCCEEDED 부분 발급
- [x] 5개 source_type 결정론적 발급(매핑 표 고정본 § above) — LLM 없이 순수 문자 조립(사실 값 포함)
- [x] coverage 규칙(결정 3): PRESENT/ABSENT category ≥1행 보장 + UNKNOWN/NOT_APPLICABLE 무의무(P4-4 규칙 1번으로 고정)
- [x] content_hash 결정 7(발급 시점 sha256, 실패 None+사유), excerpt 결정 8(2KiB+mark, 디코딩 실패 None), locator 결정 8(결정론적 파생만, 미명 None), cap 결정 9(500, warning+중단)
- [x] 격리 계약: issuer 내부 예외 → warning+중단+rollback(best-effort)+run 상태 무영향, 부분 발급 유지(per-call commit)
- [x] 일관성 가드 소비: `repository_id=run.repository_id` 전달(P4-1 `issue_evidence` 가드 fast-fail 그대로)
- [x] 테스트: 단위(합성 주입) 11 + 통합(실 fixture 흐름) 7 = 18건, 전부 통과 실측; `test_analysis_orchestration.py` 충돌 assert 0건 → 무변경
- [x] 기존 스위트 유지: 기준선 431+4 → 전역 482+4(병행 P4-3 33 포함), ruff check/format 클린
- [x] 커맨드 계약 4종 전부 exit 0(§Verification 명시 echo 포함)
- [x] 보고서 작성(본 파일), commit/push 없음(금지 준수), 무접촉 경로 변경 0건, `worker_done` 정확히 1회(본 보고서 제출과 함께 전송)

## Risks and limitations

- **GITHUB_METADATA category 공백(최우선 flag — Worker 결정 1)**: `Evidence.category`는 9개 FACT_CATEGORIES로 검증되는데(P4-1 validator, 결정 2는 스키마 추가 금지) "repository metadata"에 대응하는 category가 없음. Least-harmful bucket으로 `"structure"`를 명명 상수(`GITHUB_METADATA_CATEGORY`)로 배정하고 **coverage 계산에서 제외**했으므로 어떤 category의무도 masking/satisfy하지 않지만, P4-3 lookup의 category 필터와 Phase 5 LLM 컨텍스트에서 메타데이터 행이 "structure"로 보이는 부작용이 있음. 전용 category ruling이 필요(스키마 결정 수반 시 후속 마이그레이션).
- **coverage category 단위 한계(Worker 결정 2)**: decision 3 문구("같은 run/category의 Evidence ≥1건")은 category 단위로 충족 가능하지만 `fact_key` 컬럼 부재로 사실 단위 추적이 불가. P4-1이 DATA_MODEL 갭을 flag한 사항과 동일 뿌리 — 사실 단위 보장이 요구되면 스키마 결정이 선행되어야 함.
- **dependencies 병합 vs coverage 긴장(Worker 결정 5)**: 병합 결정으로 dependencies category에 finer-grained 행이 0건이 되어도, 결정 3의 엄격 독해에 따라 uniform fallback(coverage grounding 행 1건)이 발급됨. "의무 category = PRESENT/ABSENT 사실 보유 category"의 문자 그대로 적용 — 의도된 동작이나, dependencies category에 grounding 행이 보이는 것이 자연스러운지는 Coordinator 판단(이의 시 `_issue_coverage_grounding`의 obligation 집합에서 dependencies 제외 1줄).
- **shared checkout/Settlement 순서**: 내 전역 pytest 최초 실행은 병행 P4-3 진행 중 코드의 collection 오류로 중단됨(무접촉 경로). 최종 실행에서는 P4-3측 수정 후 482+4로 통과를 실측했으나, **Settlement 시점에 트리 상태가 다를 수 있음** — QA/최종 검증은 양 워커 확정 후 재실행 권장.
- **해시 드리프트 창(결정 7 고유)**: content_hash는 발급 시점 바이트 기준 — P4-3 재검증이 나중에 다시 읽으면 그 사이 파일 변경 시 불일치(STALE 판정 대상). 발급-재검증 간 원자성은 보장하지 않음(스펙 설계 그대로).
- **Windows symlink 실생성 미사용**: symlink 샘플 테스트는 링크 경로에 일반 파일을 두고 "어떤 경우에도 읽지 않음"을 고정(권한 필요 real symlink 대신). 구현은 symlink 경로의 내용 읽기 경로 자체가 없음(`_issue_structure_fact`가 content 필 미호출) — 스캐너가 링크를 ScanResult에서 배제하는 규율 계승.
- **cap 상수 주입 테스트 기법**: `EVIDENCE_MAX_PER_RUN`은 `Final`(타이핑 전용) 상수라 테스트가 monkeypatch로 상향/축소 주입(런타임 가드 읽 시점 참조). 프로덕션 값 500은 테스트와 별도 고정(상수 선언부).
- **rollback 무차별 실행(Worker 결정 8)**: 스펙은 "트랜잭션 오염(DB 오류)은 rollback 후 중단"이나, 구현은 모든 중단 예외에서 rollback을 best-effort 실행(DB 오류 판별 없이 보수적 superset). per-call commit이므로 이미 발급된 행은 보존 — 비DB 예외에서의 rollback은 무의미한 no-op에 가깝고 안전.

## Remaining work

- **Coordinator**: ① GITHUB_METADATA category ruling(위 Risk 1 — 최우선), ② Worker 결정 2(category 단위 coverage)/5(dependencies 병합+fallback 긴장)/7(한도=발급 행 기준) 수락 또는 조정, ③ Settlement 시 전역 스위트 재실행(공유 체크아웃 — Risk 4).
- **P4-3(Evidence Service/lookup/validate — 병행)**: lookup category 필터에서 GITHUB_METADATA 행이 "structure"로 노출되는 점(ruling 대기) 인지; validate API의 재검증은 FILE/MANIFEST 해시 대조 시 None 해시(읽기 불가/디코딩 실패/symlink 샘플)를 "해시 대조 불가" 경로로 처리해야 함(P4-4 규칙 6/11).
- **P4-4(검증 계약)**: §P4-4 규칙 12종 그대로 소비 — 특히 규칙 1(UNKNOWN/NOT_APPLICABLE 무의무)과 규칙 3(metadata category 제외)을 검증기 인코딩 시 실수 주의.
- **Phase 5(후속)**: LLM 컨텍스트 조립 시 evidence category 어휘가 fact category와 동일 집합임을 전제 — metadata 행 처리는 ruling 결과에 따름.
- 본 태스크의 잔여 작업 없음 — 구현·검증·보고 전부 완료(커밋은 금지 사항이라 미실행).

## Worker 결정 기록 (스펙 미기재/모호 항목 — smallest reasonable choice, 이의 시 Coordinator 조정)

1. **GITHUB_METADATA evidence category = `"structure"`(명명 상수) + coverage 제외**: 9개 FACT_CATEGORIES에 metadata 대응이 없고(결정 2로 스키마 추가 금지), 컬럼이 non-null + validator 강제라 임의 배정 필요. run 수준 맥락으로 coverage 계산에서 제외(`source_type != GITHUB_METADATA` 필터)하여 bucket 선택이 어떤 category의무에도 영향 없도록 고립. **최상위 flag — ruling 요구**(Risk 1).
2. **coverage는 category 단위 + uniform fallback**: decision 3의 "≥1건"을 category 단위로 충족(사각지대 없음). finer-grained 행이 0건인 의무 category(ABSENT 판정, git head/branch/count만, dependencies 병합)에 grounding 행 1건 — 어휘는 표 고정. 사실 단위 보장은 `fact_key` 컬럼 없이는 불가(P4-1 갭 계승). 이의 시 fallback 집합 수정 1곳.
3. **`FILE_SAMPLE_LIMIT = 20`(사실당)**: decision 9 "top-N 샘플"의 N을 P3-3 `MAX_TEST_SAMPLE_PATHS`(20)와 미러 — testing value는 이미 ≤20이므로 documentation/ci/symlink에 동일 한계. 상한 초과 경로는 샘플 제외(value에는 전 경로 보존 — 사실 손실 없음).
4. **git subject 절단 무마크(`GIT_SUBJECT_MAX_CHARS=100`)**: 결정 8의 "마크 부착, silent 금지"는 **excerpt** 대상 규칙; observation은 유한 기록(사실 값 포함 문자 조립)이고 git subject는 관례상 짧음. 마크 vocabulary에 `…[truncated]`를 추가하면 "truncate"만 지시한 스펙 문구와 어휘가 충돌 — 무마크 절단+상수 고정을 선택(테스트 고정).
5. **dependencies 요약 병합은 type-level + coverage fallback 병행**: `total_count`는 매니페스트 type 전체 집계(P3-2 파서 관행) — 단일 경로(일반 케이스)에서는 정확, 다중 경로 type에서는 동일 type-level 카운트가 각 행에 병합됨. 병합으로 dependencies category가 무행이 되지만 결정 3 엄격 독해상 fallback 적용(Risk 3 — 긴장 flag).
6. **`scan` 인수의 용도**: content는 항상 발급 시점 fresh read(결정 7 — 스캔 시점 분류 미신뢰, F401로 미사용 import 제거 이력)하며, `scan`은 coverage grounding observation의 "scan covered N file(s)"(ABSENT 판정이 기대는 스캔 범위 — 정직성)에 소비. 서명은 스펙 고정.
7. **git 한도는 발급 행 기준**: 원시 리스트 사전 슬라이스 시 malformed entry가 예산을 소진함(테스트 1차 실행이 발견한 실제 결함) — "≤20"은 발급 Evidence 행 수로 해석(수집기가 이미 well-formed ≤20을 보장하므로 프로덕션 동작 동일, 방어적 심층만 달라짐).
8. **rollback 무차별**(Risk와 동일): 중단 예외 구분 없이 best-effort rollback — DB 오염 판별 의존 제거, per-call commit으로 발급 행 보존.
9. **unsafe path 방어**(`_is_safe_rel_path`): manifests 파서의 동등 검사를 미러(PurePosixPath, 절대 경로 아님, `..` 파트 없음) — ScanResult 경로는 계약상 root-relative이지만 fact value에 이상 경로가 유입되면 FS touch 없이 `; path rejected as unsafe` suffix로 기록(방어적 심층).
10. **structure/languages/size 집계 발급은 PRESENT 게이트**: 집계 observation은 카운트/합계를 싣므로 PRESENT 사실에만 발급; ABSENT/UNKNOWN 집계 사실(현 오케스트레이션 조립에서는 불가 — 방어적)은 행 없음(의무는 fallback이 담당).
11. **observation 어휘 전체를 표로 고정**(§매핑 표): 스펙이 "결정론적 고정 문구"를 요구 — 모든 문구(실패 suffix 포함)가 테스트로 고정되어 P4-4/Phase 5가 참조 가능한 안정 어휘.
12. **pyproject locator 파생 규칙**: `[project]` 섹션 내 `^dependencies\s*=` 정확 매치(optional-dependencies/dynamic/dependenciesfoo 충돌 차단) → 인라인 `]` 동줄, 아니면 subsequent 첫 `]`-시작 줄(문자열 내 `]` 오탐 방지 — 예: `requests[security]`는 줄 시작이 아님). 미발견 시 None(추측 범위 금지 — AGENTS "줄 번호 발명 금지"). requirements는 파서 규칙 미러(`split("#",1)[0].strip()` 비어 있지 않은 줄의 min/max).
13. **fixture 재사용 관행**: 통합 테스트는 P3-3/P3-4 fixture 빌더(real local git, 네트워크/코드 실행 없음) + orchestration 테스트의 helper 관행(`_seed_repository` 등) 미러 — 새 파일 관행 확립 없음.