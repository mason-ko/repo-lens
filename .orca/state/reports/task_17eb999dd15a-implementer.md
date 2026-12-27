# Phase 4-4: 완료 조건 검증 + GIT_HISTORY locator 조정 (backend) — Implementer Report

- Task ID: task_17eb999dd15a
- Dispatch ID: ctx_169ddab58358
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DEVELOPMENT_PLAN Phase 4 완료 조건(:123-127)을 통합 레벨에서 검증하고, **GIT_HISTORY locator 조정**으로 P4-2 issuer와 P4-3 validator의 sha 관례를 정합시켰다.

**locator 조정**: `evidence_issuance.py`의 `_issue_git_fact`가 GIT_HISTORY Evidence 발급 시 `locator={"commit_sha": <40-hex>}`를 기록하도록 수정(module docstring의 매핑 표 기술도 함께 갱신). observation 어휘는 그대로 유지(`commit {sha[:8]} {date} {subject}` — 8자 축약, 가독성) — locator는 machine-readable(P4-3 validator의 `cat-file -e` 재검사 소비용), observation은 human-readable 요약. sha는 P3-3 collector가 수집 지점에서 40-hex 검증을 완료하므로 발급 시 재검증 없이 그대로 기록(태스크 지시 그대로). 이제 P4-3 validator가 `locator_json["commit_sha"]`에서 sha를 읽어 재검사를 수행할 수 있고(이전에는 "no valid commit sha recorded"로 상태 유지) — P4-3 보고서 §Risks의 조정 지점이 해소됨.

**완료 조건 검증**(`test_evidence_coverage.py` 신규, 테스트 7건): ① coverage 보장(결정 3 + P4-2 규칙 1) — PRESENT/ABSENT/UNKNOWN/NOT_APPLICABLE 4종 availability가 한 run에 혼재하는 fixture로 run_analysis → category별 Evidence row 수 단정: 의무 category(PRESENT/ABSENT 보유)는 ≥1행(grounding 행 포함), 면제 category(dependencies UNKNOWN-only, git NOT_APPLICABLE-only)는 0행이며 위반 아님, GITHUB_METADATA 행은 coverage 계산에서 제외(규칙 3 — 직접 증명 테스트 포함). ② run 격리(:127) — 2개 저장소 2개 run: 행 수준 run_id/repository_id 일관성, grounding 행 category가 같은 run의 fact category에만 존재, coverage는 run별 자기 행으로만 충족, lookup API가 run 스코프 강제(타 run Evidence 미노출 — 무필터/카테고리 필터). ③ 거부(:125-126) — invalid path(절대 `/etc/passwd`, `..` segment 2종)는 `_is_safe_rel_path` 방어로 FS 미접근(`; path rejected as unsafe` suffix + excerpt/hash None + 외부 canary 내용 무유출), symlink/junction escape는 스캐너가 기록만 하고 미추적(발급 샘플 excerpt/hash None, 외부 내용 무유출), invalid line-range는 발급 파이프라인 출력 전수 검사(1-based inclusive, start<=end; persistence 측 shape 가드는 test_evidence_persistence가 고정). ④ integration flow — run_analysis → 발급(5 source_type 전부) → lookup API(전부 조회, count=전체) → validate API(전부 재검사 → happy path 전부 VALID)에서 coverage/격리/거부 유지. ⑤ GIT_HISTORY locator — 40-hex `commit_sha` 기록 + observation 8자 어휘 유지 + HEAD sha의 fixture ground truth(`head_sha`) 대조 + validator가 locator sha를 소비해 재검사(commit-exists 사유로 sha 읽음 증명).

커맨드 계약 4종 전부 exit 0 실측(§Verification). 전역 스위트 **489 passed + 4 skipped**(기준선 482+4 유지 + 신규 7; skip 4건은 기준선과 동일 — 신규 symlink 테스트는 junction fallback으로 실행됨). ruff check/format 클린. coverage 계산은 issuer 내부(`_issue_coverage_grounding`)를 직접 호출하지 않고 영속화된 facts+evidence에서 독립 재계산(태스크 테스트 전략 준수). 무접촉 경로 일체 미수정(`git status`로 소유 범위 확인).

## Files

- `backend/app/application/services/evidence_issuance.py`: **수정(+13/−1, 712→723줄)** — `_issue_git_fact`의 `_issue` 호출에 `locator={"commit_sha": sha}` 인자 추가(호출 지점 주석: 관례·재검증 불요 사유·locator/observation 소비처 구분) + module docstring의 git 매핑 행 갱신(`source_path`/`content_hash` None 유지, locator는 `{"commit_sha": <40-hex>}` 기록). observation 어휘·발급 한도·malformed skip 로직 무변경.
- `backend/tests/test_evidence_coverage.py`: **신규(843줄, 테스트 7건)** — 완료 조건 검증 통합 테스트. 섹션: coverage(2) / run isolation(1) / rejection(2) / integration flow(1) / GIT_HISTORY locator(1). 검증 계약 재계산 헬퍼(`_obligation_categories`/`_covered_categories`/`_assert_locators_valid`)는 영속화 상태에서 규칙을 독립 재도출 — issuer 내부 미호출. fixture 관행: P3-3/P3-4 빌더(`build_python_baseline_fixture`/`build_js_ts_app_fixture`/`git_init`/`head_sha`/`write_file`) + P4-2 통합 관행(real local git, 네트워크/코드 실행 없음) + P4-1/P4-2 고립 SQLite(FK PRAGMA) + P4-3 app/client 관행(`create_app` + `get_session` override). symlink escape 테스트는 P3-2 관행 이중화: real symlink(OS 거부 시) → Windows junction(무권한) → skip.
- `backend/tests/test_evidence_issuance.py`: **수정(+30/−4, 1234→1260줄, 테스트 18건 유지)** — GIT_HISTORY locator 기대값 갱신 3곳: ① `test_git_observation_vocabulary_pinned`의 `locator_json is None` 단정 제거 → `git_rows[0].locator_json == {"commit_sha": normal["sha"]}` + 전 행 40-hex `commit_sha` 단정(필수 갱신 — 미수정 시 실패), ② `test_mapping_table_five_source_types`에 `git.locator_json == {"commit_sha": "b" * 40}` 추가, ③ `test_integration_python_baseline_ground_truth`에 locator 40-hex + observation 8자 prefix 파생 + HEAD sha ground truth(`head_sha`) 대조 추가. import 2줄(`re`, `head_sha`) 추가.
- `.orca/state/reports/task_17eb999dd15a-implementer.md`: 본 보고서.
- 무접촉 경로 일체 미수정: `app/domain/**`, `app/api/**`, `app/main.py`, `app/core/**`, `app/infrastructure/**`, `app/application/services/{evidence_persistence,analysis_orchestration,evidence_service,repository_clone,analysis_persistence}.py`, `frontend/**`, `docs/**`, `.env*`, 기존 테스트 파일(위 2건 제외) — `git status`로 확인(아래 §Verification). `.orca/state/CURRENT_TASK.md`의 Status 변경(PLANNED→IN_PROGRESS)은 Orca 런타임 상태(디스패치 시스템 갱신)이며 내 편집 아님.

## Verification

| Command/check (cwd `backend/`) | Result | Evidence |
|---|---|---|
| 기준선(변경 전) `pytest -q` | PASS | `482 passed, 4 skipped, 1 warning in 19.88s` — 태스크 시작 기준 그대로 확인(세션 초입 실측) |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 명시(pip 업그레이드 notice만 출력) — 최종 계약 실행에서도 exit 0 재확인 |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` + exit 0 명시(최종 파일 상태 기준 — reformat 이후 재실행) |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `83 files already formatted` + exit 0 명시. 신규/수정 3파일은 `ruff format`으로 정규화(P4-2/P4-3 관행) 후 재검증 |
| `.venv/Scripts/python.exe -m pytest tests/test_evidence_coverage.py -q` | PASS(최종) | `7 passed in 2.66s`(skip 0 — junction fallback 실효). 이력: 1차 `2 failed` — ①run 격리 테스트의 `ids_a`/`ids_b`가 UUID 집합인데 API 응답 id는 문자열 집합(비교 타입 불일치 → `str(row.id)`로 수정) ②unsafe path 테스트의 `write_file` 호출이 시그니처 인자 1개 누락(`write_file(tmp_path, "outside.py", ...)`로 수정); 2차 `6 passed, 1 skipped` — symlink 테스트가 OS symlink 거부로 skip → P3-2 junction 관행 도입으로 실행 전환; 3차 전건 통과 |
| `.venv/Scripts/python.exe -m pytest tests/test_evidence_issuance.py -q` | PASS | `18 passed in 2.08s`(locator 조정 직후 1차 실행) — 기대값 갱신 후 재실행 포함 최종 `25 passed`(양 파일 합, reformat 이후) |
| `.venv/Scripts/python.exe -m pytest -q` (전역 최종) | PASS | `489 passed, 4 skipped, 1 warning in 20.09s` + exit 0 명시(명시 재확인). 분해: 기준선 482+4 유지 + 신규 7. skip 4건은 기준선과 동일 항목(`test_file_scanner` symlink 3 + `test_workspace_paths` symlink 1 — `-rs`로 확인); 신규 symlink escape 테스트는 skip 아님(junction 실행) |
| 커맨드 계약 4종 일괄 재실행(최종 상태) | PASS | STEP1 pip=0 / STEP2 ruff check=0(`All checks passed!`) / STEP3 ruff format=0(`83 files already formatted`) / STEP4 pytest=0(`489 passed, 4 skipped`) — exit code 명시 capture |
| `git status --short` 소유 범위 | PASS | 내 변경: issuance(M) + issuance 테스트(M) + coverage 테스트(신규) + 보고서. 무접촉 경로 변경 0건(`.orca/state/CURRENT_TASK.md`는 Orca 런타임 상태 — 내 편집 아님) |
| 시크릿/무관 변경 diff inspect | PASS | issuance diff = docstring 1블록 + `_issue_git_fact` locator 인자 1블록뿐. 테스트 diff = locator 기대값 갱신 3곳 + import 2줄뿐. 로그/단정에 토큰·저장소 내용 미출력(합성 fixture 값만). 시크릿 없음 |

테스트가 고정하는 주요 동작(신규 7건):

1. **coverage(통합)**: 4종 availability 혼재 fixture(go.mod/Cargo.toml existence-only + 빈 저장소) run_analysis → SUCCEEDED; availability 집합 == {PRESENT, ABSENT, UNKNOWN, NOT_APPLICABLE}; obligation == 7 category(dependencies/git 제외); 면제 category 0행; 의무 category 전부 ≥1행; ABSENT 3 category의 grounding 행 각 1건; `obligation <= covered`(metadata 제외 계산); GITHUB_METADATA 행 정확 1건(category "structure").
2. **GITHUB_METADATA 제외(단위 직접 증명)**: structure ABSENT fact 단독 run → "structure" category 행 2건(metadata + grounding) — metadata 행이 coverage를 satisfy/mask하지 않음(counterfactual: 계산이 metadata를 카운트했으면 grounding 행 미발급).
3. **run 격리**: 2 run(baseline/jsapp) — 행 run_id/repository_id 일관성, id 집합 disjoint, grounding category ⊆ 같은 run fact category, run별 coverage 자기 행으로 충족, lookup API 무필터/카테고리 필터 모두 run 스코프(타 run 미노출), metadata 행 run당 1건.
4. **unsafe path 거부(단위)**: `/etc/passwd`/`../outside.py`/`src/../../outside.py` → `; path rejected as unsafe` suffix + excerpt/hash None + canary 내용 무유출; 안전 경로는 정상 grounding(hash 정확값).
5. **symlink/junction escape(통합)**: 스캐너가 structure.symlinks fact에 기록(미추적), 발급 샘플 `symlink recorded: escape (link not followed)` + excerpt/hash None, 외부 내용(row excerpt/observation/source_path, fact value_json) 무유출.
6. **integration flow**: baseline run → 5 source_type 전부 + obligation 9 category + locator 전수 유효 + 전부 VALID → lookup API(count==전체 행 수, id 집합 일치, run 스코프, VALID) → validate API 전 행 재검사(전부 VALID + 사유 비어있지 않음) → 재검사 후 행 수/범위/coverage 유지.
7. **GIT_HISTORY locator**: 3행 전부 `locator_json["commit_sha"]` 40-hex + observation `commit {sha[:8]} ` prefix 파생 + source_path/content_hash None + HEAD sha가 ground truth(`head_sha`)와 일치 + validator 재검사 전부 VALID & `reason == _REASON_COMMIT_EXISTS`(sha를 locator에서 읽어 cat-file 실행 증명 — "no valid commit sha" 유지 아님).

기존 스위트 무손상: test_evidence_issuance 18건(기대값 갱신 포함), test_evidence_api 33건(P4-3 — issuer 미소비라 locator 조정 무영향), test_analysis_orchestration 23건(evidence 단정 없음) 전부 green(전역 489에 포함).

## Acceptance criteria

- [x] GIT_HISTORY locator 조정: `_issue_git_fact`가 `locator={"commit_sha": <40-hex>}` 기록 — observation 어휘 유지(8자 축약), sha 재검증 불요(collector가 수집 지점에서 검증) — 테스트 1/6/7 + issuance 테스트 3곳으로 고정
- [x] coverage 보장 검증(결정 3 + 규칙 1): 의무 category ≥1행, UNKNOWN/NOT_APPLICABLE 무의무(위반 플래그 아님), GITHUB_METADATA 계산 제외(규칙 3) — integration 테스트 2건(혼재 fixture + 직접 증명)
- [x] run 격리 검증(:127): issuance 레벨 run_id/repository_id 일관성 + fact category 연결 + run별 coverage + lookup API run 스코프(타 run 미노출) — 테스트 1건(2 run)
- [x] 거부 검증(:125-126): invalid path(절대/`..`) FS 미접근 + 거부 기록, symlink/junction escape 미추적, invalid line-range 미발생(전수 검사) — 테스트 2건 + integration flow의 locator 전수 검사
- [x] integration flow: run_analysis → 발급 → lookup API → validate API end-to-end에서 기준 유지 — 테스트 1건(baseline, 전 행 재검사 → VALID)
- [x] GIT_HISTORY locator 검증: 40-hex 기록 + validator 소비(재검사 commit-exists) + HEAD ground truth 대조 — 테스트 1건
- [x] 테스트 전략 준수: fixture 재사용(P3-3/P3-4 빌더 + P4-2 관행), 단정 레벨 issuance/API/integration 3단, coverage 계산 로직 미호출(영속 상태에서 독립 재계산)
- [x] 기존 스위트 유지: 기준선 482+4 → 전역 489+4(skip 4건 기준선 동일), ruff check/format 클린
- [x] 커맨드 계약 4종 전부 exit 0(§Verification 명시 capture — 최종 상태 기준 일괄 재실행)
- [x] 보고서 작성(본 파일), commit/push 없음(금지 준수), 무접촉 경로 변경 0건, `worker_done` 정확히 1회(본 보고서 제출과 함께 전송)

## Risks and limitations

- **Windows symlink 실생성 미사용(계승)**: 이 머신은 symlink 생성 거부(개발자 모드 없음) — escape 테스트는 P3-2 관행 junction fallback(`mklink /J`, 무권한)로 실행됨(이번 실행에서 skip 0 확인). Linux CI에서는 real symlink 경로로 실행됨. 양쪽 모두 스캐너의 `is_symlink() or is_junction()` 처리를 타므로 단정은 동일하게 유효.
- **coverage category 단위 한계(계승)**: Evidence에 `fact_key` 컬럼 부재(P4-1이 flag한 DATA_MODEL 갭)로 사실 단위 검증 불가 — 검증은 category 단위(결정 3 문구 그대로). Phase 4 체크포인트의 오너 검토 사항(태스크 컨텍스트에 기록됨).
- **GITHUB_METADATA category ruling 대기(계승)**: metadata 행이 "structure" 버킷에 배정된 상태(P4-2 Worker 결정 1) — 본 검증은 계산 제외로 격리를 증명했으나, 전용 category ruling(스키마 결정 수반)은 Coordinator 판단 대기.
- **validate API 재검사의 파일 전체 읽기(계승)**: P4-3 Risks와 동일 — content_hash 대조는 발급 시점 전체 바이트 기준, 거대 파일은 validate 지연 가능(MVP 로컬 API).
- **해시 드리프트 창(계승)**: 발급-재검증 간 파일 변경 시 STALE 판정 대상 — issuance 통합 테스트는 happy path(무변경)만 단정, STALE/UNAVAILABLE 전이는 P4-3 단위 테스트가 고정.
- **공유 체크아웃 Settlement 순서(계승)**: 본 태스크는 P4-2/P4-3 완료 후 단일 워커로 실행됨(병행 편집 없음) — 최종 전역 스위트 489+4는 확정 트리 상태 기준. Settlement 시점 재실행은 QA 게이트(P4-6) 수행.

## Remaining work

- Coordinator: ① GITHUB_METADATA category ruling(P4-2 Risk 1 계승 — 최우선), ② 본 태스크 Worker 결정 1-4 수락 또는 조정, ③ Settlement 시 전역 스위트 재실행(관행).
- P4-5(docs), P4-6(QA gate): Phase 4 완료 조건 4건(:124-127) 모두 통합 검증 완료 — QA는 본 보고서의 검증 표 재실행으로 게이트 가능.
- Phase 5(후속): LLM Evidence 참조 검증은 Evidence ID(불투명) 기준 — locator 조정의 영향 없음(category 어휘는 fact category와 동일 집합 전제 유지).
- 본 태스크의 잔여 작업 없음 — 구현·검증·보고 전부 완료(커밋은 금지 사항이라 미실행).

## Worker 결정 기록 (스펙 미기재/모호 항목 — smallest reasonable choice, 이의 시 Coordinator 조정)

1. **symlink escape 테스트의 junction fallback**: 이 머신이 symlink 생성을 거부(P3-2 scanner 테스트 3건이 기준선 skip)하여 real symlink만 쓰면 escape 검증이 개발자 박스에서 실행되지 않음 — P3-2가 확립한 관행("junction-based tests pin the same never-follow logic so the boundary discipline stays covered on machines like the dev box")을 따라 symlink 실패 시 `mklink /J` fallback(무권한)을 추가. `_make_junction` 헬퍼는 test 모듈 self-contained 관행상 P3-2에서 복제(6줄 — private helper 중복 선례: P3-4 결정 7 / P4-3 Worker 결정 6·8). 이의 시 fallback 제거 1곳(skip 복귀).
2. **coverage 검증은 영속 상태에서 독립 재계산**: `_obligation_categories`/`_covered_categories`는 DB의 facts+evidence에서 P4-2 규칙 1/3을 재도출(태스크: "issuer 내부 구현에 의존하지 않음") — issuer의 `_issue_coverage_grounding`은 미호출. GITHUB_METADATA 제외는 `source_type != GITHUB_METADATA` 필터로 인코딩(규칙 3 문구 그대로).
3. **GITHUB_METADATA 제외의 직접 증명 테스트**: 제외 규칙은 metadata 행이 "structure" 버킷을 쓰는 경우에만 관측 가능 — structure ABSENT fact 단독 합성 issuance로 "metadata 행이 존재해도 grounding 행이 발급된다"를 반증 대조로 고정(integration fixture만으로는 관측 불가).
4. **unsafe path 테스트는 unit 레벨(합성 fact 주입)**: 프로덕션 파서는 root-relative POSIX path만 산출하므로 invalid path는 fact value 유입 시점의 방어적 심층(`_is_safe_rel_path`) — P4-2 Worker 결정 9가 기술한 정확히 그 경로(ScanResult 계약 위반 주입)를 P4-2 단위 테스트 관행(합성 ScanResult+facts)으로 실증. `..` 경로가 해석되는 위치에 canary 파일을 두어 "읽혔다면 유출"을 증명.
5. **drive-letter 경로(`C:/evil.py`)는 issuer 거부 대상 아님으로 기록**: `_is_safe_rel_path`(PurePosixPath)는 POSIX 절대/`..`만 거부 — Windows 드라이브 형식은 거부되지 않으나 FS 읽기 실패(unreadable suffix)로 정직 degraded되고 P4-3 validator의 `:` segment 검사로 fail-closed됨(양측 테스트 고정). 본 테스트는 태스크 문구의 "절대 경로, `..` segment, symlink escape" 범위(POSIX 절대 + `..` + link)에 집중. 이의 시 issuer 측 드라이브 검사 추가(별도 결정).
6. **line-range 거부 검증은 발급 출력 전수 검사 + persistence 가드 계승**: invalid range(0-based, start>end)의 shape 거부 자체는 `validate_locator`(P4-1, test_evidence_persistence:196-218)가 고정 — 본 태스크는 파이프라인 출력 측(:126 "거부"의 대상)으로 전 행 locator 유효성(1-based inclusive) + GIT_HISTORY commit_sha 형식을 검사. 중복 shape 거부 테스트는 추가하지 않음(P4-1 영역).
7. **run 격리 테스트의 2저장소 선택**: 동일 저장소 재실행(2 run)은 fact/category가 동일해 격리 관측이 약함 — 다른 fixture 2종(baseline/jsapp)으로 행 내용·category가 달라 cross-run 오염이 관측 가능하게 구성. lookup API 무필터/카테고리 필터 양쪽 + id disjointness로 :127을 API/발급 양 레벨에서 확인.
8. **validate API happy path 전부 VALID 단정**: baseline fixture는 무변경(파일 동일, 커밋 존재)이므로 FILE/MANIFEST hash 일치, GIT cat-file 존재, metadata/static not-subject → 전부 VALID가 결정론적 기대값. STALE/UNAVAILABLE 전이는 P4-3 단위 테스트 소유(통합 레벨 중복 없음 — 태스크: "상태 유지 또는 STALE/UNAVAILABLE 판정"은 본 흐름에서 "유지(VALID)"로 실증).
9. **fixture 빌더 무접촉**: 4종 availability 혼재 트리는 `analysis_fixtures.py`(무접촉)에 빌더를 추가하지 않고 테스트 파일 내 `_build_mixed_availability_repo`로 인라인 구성(기존 빌더 2종은 재사용) — 무접촉 경로 변경 없음.