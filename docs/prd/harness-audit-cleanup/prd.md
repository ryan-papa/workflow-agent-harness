# PRD — 하네스 전수 점검 정비 (문서·스킬 정합성)

**유형:** 하네스 메타 변경

> 간소 PRD. r2: [4]·[5] r1 지적 반영(D1 작성 주체·메타 귀속, D2 차단 구분, D4 실패 분기, D12 템플릿·보호 조건, D23 패턴 확정, 검증 보강). 전수 점검(규칙 문서 간 대조 + 스킬↔원본 대조 + 설정·CI 기계 검사)에서 나온 충돌·낡은 서술을 정리한다. 스크립트 신설(민감 정보 스캔, PR base·머지 가드)은 후속 PR로 분리한다.

## 변경 이유

| # | 문제 | 영향 |
|:-:|------|------|
| 1 | Lite 트랙의 "간이 PRD"를 만드는 스킬·추출 규칙이 없다 (`rp-prd`는 간소·Full 2분기, `rp-ship`은 2유형만 추출 후 누락 시 PR 차단) | Lite 가 PR 생성에서 막히거나 임의 처리 |
| 2 | Lite 통합 plan/engineering 리뷰의 항목·통과 기준·미달 처리·담당 스킬이 없다 | 실행 결과가 회차마다 갈림 |
| 3 | CI 없는 레포에서 `rp-ship` 지시가 둘 (가드 (a) N/A 진행 vs 사용자 질문) | 멈춤/머지가 문서 위치에 따라 갈림 |
| 4 | `harness-qa.md` 재검증 플로우가 [9] 를 3회로 묶음 (SSOT 5회). [9] 수정 후 QA 재실행 여부 미정 | 한도·재검증 범위 불일치 |
| 5 | `AGENTS.md` 절대 규칙 누락 5종·내부 모순·잔재 조항. 3개 어댑터 간 표현 차이 | Codex 진입 시 머지 가드·인프라 재기동 규칙 미적용 |
| 6 | 스킬↔원본 불일치: 브라우저 QA 생략 조항, axe 누락, 간소 PRD 헤딩("검증" vs "검증 방법")·유형 줄, 공개 전환 시나리오 섹션, 코드 리뷰 특수 규칙, `rp-init` 체크리스트, 인프라 노트 시점, `rp-ship` 이수 확인 | 기준 파일에 따라 판정이 달라짐 |
| 7 | 실행 주체가 없는 규칙: PRD 상태 5종, 회고에 맡긴 4가지, pre-commit/pre-push 훅, `qa-smoke.md` 증거 파일, push 전 README 훅(`matcher` 가 도구 이름과 불일치해 미발동) | 규칙은 있으나 수행되지 않음 |
| 8 | 공개 저장소에 `review-*.md` 59개 잔존 (현행 규칙은 생성 금지, 그중 11개에 계정명 포함 로컬 경로). `DB-GUIDE.md` 에 인증서 경로 직접 기재 | 민감 정보 규칙 위반 |
| 9 | CI(`ci.yml`·템플릿 `ci-pr.yml`)가 `main` 대상 PR 에서만 실행. 이 저장소에 적용된 ruleset `trunk-required-ci`(`main`·`master`·`develop` 에 `lint-docs` 필수, 관리자 우회 허용 — 본 작업에서 생성 완료)와 불일치 | `master`·`develop` 대상 PR 머지 불가 |
| 10 | 질문 절차: 9.0 미만이면 근거 추가 수집 없이 바로 질문 (사용자 요청: 재채점 단계 추가) | 근거로 좁힐 수 있는 결정도 질문으로 나감 |

## 결정

| # | 항목 | 결정 | 구분 |
|:-:|------|------|------|
| D1 | Lite PRD | 간이 PRD 폐지. Lite 도 간소 PRD 4섹션 사용. `**유형:** 하네스 메타 변경` 줄이 없는 간소 PRD = Lite. `rp-ship` 추출은 간소 규칙 공용. 작성 주체: `rp-prd` 에 Lite 분기 추가(4섹션 모두 필수, 유형 줄 미기재, 경로 `repositories/[project]/docs/prd/[feature]/prd.md`). 하네스 메타 변경은 Lite 대상이 아니다(메타 단축 경로 전용) — `rp-infra-review` 의 "메타 ∩ Lite" 예시 삭제 | 사용자 결정 |
| D2 | Lite 통합 리뷰 | 서브에이전트 1개가 3항목(① Lite 판별 기준 충족 ② 수정 방향이 원인에 부합 ③ 검증 방법 충분)을 무점수 통과/차단 판정. ① 차단 → 즉시 Full 트랙 전환(기존 "판별 실패 시 즉시 Full" 유지). ②③ 차단 → 수정 후 1회 재실행, 재차단 → Full 트랙 전환. 실행 주체 `rp-amend`. `목표 정합:` 1줄 유지 | 사용자 결정 |
| D3 | CI 없음 | 가드 (a) 통과로 취급. 질문·통지·권고 없이 (b)(c) 평가 후 자동 머지. "CI가 없습니다. 추가할까요?" 분기 삭제 | 사용자 결정 |
| D4 | QA·[9] 재검증 | 플로우 분리 — QA 실패: 수정 → QA 재실행(3회). [9] 실패: SSOT 5회. [9] 수정 중 **동작·출력·분기·결정이 바뀐 수정**(리네이밍·문구·주석 제외)이 있으면 [9] 통과 후 테스트 + 빌드 + 영향 QA 항목 1회 재실행. 문서성 수정은 QA 대상 아님. 재실행 실패 시 [8] QA 실패 플로우(수정 → QA 재실행, 3회)로 처리하고, 그 수정이 다시 동작을 바꾸면 SSOT "리뷰 지적 반영 검증" ③(통과 후 동작 변경 재검증)을 적용 | 사용자 결정 |
| D5 | 어댑터 | 구조 유지. `AGENTS.md` 누락·모순 보강, 3파일 항목별 대조 후 불일치 수정 | 사용자 결정 |
| D6 | 브라우저 QA | `rp-qa` 생략 조항 삭제(서버 기동 불가 = QA 실패). `harness-qa.md` 에 axe 필수 추가, 스킬은 원본 표 링크 | 자동 선택(9.1) |
| D7 | PRD 규격 | 간소 PRD 헤딩 `## 검증` 통일 + 원본에 유형 줄 명시. 템플릿에 "공개 전환 시나리오" 조건부 섹션 추가 | 자동 선택(9.1) |
| D8 | PRD 상태 | 상태 필드·5종 표 삭제. base 머지본 = 승인본 | 사용자 결정 |
| D9 | 인프라 노트 | [9-인프라] 완료 조건 = 노트 내용 확정. PR 본문 삽입은 `rp-ship` 5단계 | 자동 선택(9.2) |
| D10 | 이수 확인 | 같은 세션에서 [8]·[9] 통과 확인 시 진행, 확인 불가(세션 교체·단독 호출·컨텍스트 요약으로 통과 출력이 남지 않은 경우) 시 [8] 부터 재수행 | 사용자 결정 |
| D11 | 특수 규칙 | 코드 리뷰 특수 규칙 4행(1a·1b·Coding Principles·영향 범위 회귀 테스트)을 원본에만 두고 스킬은 링크. `harness-dev.md` 테스트 규칙에 회귀 테스트 1줄 | 자동 선택(9.1) |
| D12 | `rp-init` | 원본 체크리스트 링크. 코드 프로젝트에 CI 템플릿 적용(콘텐츠 제외). 원격 없으면 1회 질문. 브랜치 보호 = `main`·`master`·`develop` 필수 체크(체크 이름 = 템플릿 job 이름 `build`) — **CI 템플릿을 적용한 레포에만** 설정. 템플릿 `ci-pr.yml` 대상 브랜치를 3개로 확장 | 사용자 결정 |
| D13 | 회고 위임 | `rp-retro` 에 산출물 저장 위치·[9] 한도 소진 미처리 Low 확인 추가. 메모리 위반 sweep·`충돌 확인:` 집계와 1줄 표기 의무 삭제(충돌 확인 자체는 유지) | 사용자 결정 |
| D14 | 실체 없는 서술 | pre-commit/pre-push 문장 교체, `qa-smoke.md` 증거 절 삭제, `docs/tasks.md` 현행 형식 빈 인덱스화, "전면 개작" 문구 삭제, README 메타 경로 요약 → SSOT 링크. 낮음 등급 표현 불일치 일괄 정리 | 자동 선택(9.2) |
| D15 | 리뷰 기록 | `docs/prd/**/review-*.md` 59개 삭제. 히스토리 유지. `DB-GUIDE.md` 인증서 경로 → `$DB_SSL_CERT_DIR` | 자동 선택(9.2) |
| D16 | README 검증 | 미발동 `PreToolUse` 훅 삭제. push 전 검증은 `rp-ship` 절차 2번(README 검증)을 한 번의 확인("이번 변경과 README 불일치 여부 확인, 불일치 시 수정")으로 축소. 5항목 채점·3회 재시도 삭제 | 자동 선택(8.6) |
| D17 | 토큰 출력 | 출력 유지. `harness-workflow.md` 문단을 핵심 규칙으로 축약 | 자동 선택(8.7) |
| D18 | 1a·1b | 상한 정책·패턴 표·8점 질문·포기 메모·N/A 선언 유지. 스택별 동치 예시·인접 패턴·`AopContext` 문단 삭제 | 자동 선택(8.6) |
| D19 | `rp-specify` | 후속 수집 항목에 "해당 없으면 생략" 명시 | 자동 선택(9.0) |
| D20 | 강조 표기 | 현행 유지. `CLAUDE.md` 의 위반 사례 PR 번호만 삭제(SSOT 보유) | 자동 선택(8.6) |
| D21 | 점수제 | [4]·[5]·[9] 점수제·채점 항목·운영 규칙 현행 유지 | 사용자 결정 |
| D22 | 질문 절차 | 9.0 이상 없음 → 선택지별 근거 추가 수집 후 재채점 → 1위 ≥ 8.5(단독 1위·요청 상충 아님)이면 자동 선택. 미달 시 질문 | 사용자 결정 |
| D23 | 설정 | `.claude/settings.json` `permissions.deny` = `Bash(gh pr merge*--admin*)`·`Bash(gh pr merge*--auto*)`. `ci.yml` 대상 브랜치 `main`·`master`·`develop`. 가정: `.gitignore` 에 `/worktrees/`·`/data/`·`.DS_Store`·`.rp-deck.json`·`package-lock.json` 추가(미추적 잔여물 정리) | 사용자 결정(Q6) + 가정 |

자동 선택 8.5~8.9(D16·D17·D18·D20)는 D22(사용자 결정) 확정 후 그 기준으로 적용했다. D16 은 절대 규칙 "push 전 README 검증" 조항을 바꾸며, 통지 후 사용자 정정이 없었다.

| 기각 대안 | 사유 |
|----------|------|
| 간이 PRD 를 세 번째 유형으로 정식 정의 | PRD 유형·추출 규칙이 3벌로 늘어남 |
| CI 없으면 자동 머지 중단 | 사용자 결정: CI 없음 = 통과와 동일 |
| 어댑터를 공통 블록 + 링크로 축소 | 사용자 결정: 현 구조 유지 |
| 리뷰 무점수 전환 | 사용자 결정: 점수제 유지 |
| `review-*.md` 히스토리 제거 | 계정명이 커밋 작성자 정보로 이미 공개 — 강제 푸시 이득 없음 |

비-스코프: 민감 정보 스캔 스크립트화·`rp-ship` 이동, PR base 감지·머지 가드 스크립트화(후속 PR). 서브 레포 ruleset 일괄 적용. `rp-code-review` 의 현행 스캔 절은 후속 PR 까지 유지. "워크플로우는 있으나 해당 PR 에 보고된 체크가 0건"인 경우의 가드 (a) 판정은 후속 PR(가드 스크립트)에서 정의 — 본 PR 은 워크플로우 부재(`.github/workflows/` 0건)만 통과로 취급.

## 영향 파일

| 파일 | 변경 |
|------|------|
| `CLAUDE.md` · `AGENTS.md` · `GEMINI.md` | D22 질문 절차, D5 보강·대조, D20, 단계 표 열 정리 |
| `README.md` · `DB-GUIDE.md` | D14 메타 경로 링크화, D15 인증서 경로 |
| `docs/harness-absolute-rules.md` | D1·D2(Lite 예외·항목 수), D3, D13, D16, 잔재 표현 |
| `docs/harness-workflow.md` | D1·D2 Lite 표, D17, 가드·인프라 표기 |
| `docs/harness-prd.md` · `docs/prd-template.md` | D1, D7, D8, "전면 개작" |
| `docs/harness-qa.md` | D4, D6 |
| `docs/harness-code-review.md` | D4, D11, D18 |
| `docs/harness-dev.md` | D11, D12, D14 |
| `docs/harness-ship.md` · `docs/harness-readme.md` | D1, D3, D16 |
| `docs/harness-infra-review.md` · `docs/harness-backend-test-policy.md` · `docs/tasks.md` | D9, D14 |
| `docs/skills/rp-{prd,amend,ship,qa,code-review,infra-review,init,retro,specify,plan-review,eng-review,dev}.md` | 위 결정의 스킬 반영 |
| `.codex/skills/` · `.agents/skills/` | `sync-skills.py` 재생성 |
| `scripts/token-usage.py` | D17 도움말에 집계 범위·호출 제약 이관 |
| `docs/prd/20260518_143203_disable-auto-memory_26924bcb/prd.md` | D15 계정명 포함 경로 2건 일반화 |
| `.claude/settings.json` · `.github/workflows/ci.yml` · `.gitignore` · `docs/templates/ci-pr.yml` | D12, D16, D23 |
| `docs/prd/**/review-*.md` | D15 삭제(59개) |

## 롤백 전략

PR 머지 커밋을 `git revert -m 1` 한 PR 로 되돌린다. 문서·설정 변경뿐이라 데이터·배포 영향 없음. ruleset(`trunk-required-ci`)은 저장소 설정이라 revert 대상이 아니며, 되돌릴 때는 GitHub 설정에서 비활성화한다. `ci.yml` 을 되돌리면 `master`·`develop` 대상 PR 이 필수 체크 미실행으로 막히므로 ruleset 과 함께 되돌린다. revert 시 `review-*.md` 와 `DB-GUIDE.md` 인증서 경로가 되살아나므로 D15 는 재적용한다.

## 검증

| 검증 | 방법 |
|------|------|
| 스킬 동기화 | `python3 scripts/sync-skills.py --check` · `python3 scripts/sync-codex-skills.py --check` |
| 스크립트 회귀 | `sync-skills.py --self-test` · `token-usage.py --self-test` · `.agents/hooks/sync-rp-skills.py --self-test` |
| 줄 수·링크·바이트 예산 | `ci.yml` 의 3개 검사를 로컬에서 동일 명령으로 실행 |
| 잔재 0건 | `간이`(PRD 유형 의미)·`CI가 없습니다`·`서버 미실행으로`·`qa-smoke`·`pre-commit`·`리뷰 3`·`전면 개작`·`Partial Pass`·`충돌 확인:`·`README_CHECK` grep 0건 (`docs/prd/` 과거 PRD 제외) |
| 경로 노출 0건 | `git grep -E '/Users/[a-z]|-Users-[a-z]'` 추적 파일 0건 |
| 신규 규칙 존재 | D2(통합 리뷰 3항목)·D4(동작 변경 시 재실행)·D22(재채점 8.5) 문구가 SSOT·해당 스킬·3개 어댑터(D22)에 존재 |
| `deny` 동작 | 패턴 2개가 `gh pr merge 1 --admin`·`gh pr merge --auto 1` 을 매칭하고 `gh pr merge 1 --merge --delete-branch` 는 매칭하지 않음(glob 대조) |
| 어댑터 대조 | 절대 규칙·필수 워크플로우 항목을 3파일에서 추출해 대조표 작성, 누락 0건 |
| 설정 유효성 | `.claude/settings.json` JSON 파싱, `hooks.PreToolUse` 부재, `permissions.deny` 존재 |
