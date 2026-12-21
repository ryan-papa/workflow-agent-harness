# Harness 절대 규칙 (SSOT)

본 문서가 **단일 출처(SSOT)**. 다른 문서·스킬에서 동일 규칙 본문 중복 정의 금지, 링크 참조만 허용.
[`../CLAUDE.md`](../CLAUDE.md) 진입점에서 본 파일을 참조.

## ⛔ 적용 범위

예외 없음. "급해서", "간단해서", "나중에" 등 어떤 이유로도 단계 스킵 불가.

## 작성 모드 및 리뷰 매트릭스 (SSOT)

본 절이 작성 모드·리뷰 구성 단일 출처. 다른 문서·스킬은 본 절 링크 참조만 허용.

### 모드 판별

| 모드 | 메인 런타임 | 진입 |
|------|-----------|------|
| Claude-Lead | Claude | Claude Code (`/rp-*` 슬래시 명령) |
| Codex-Lead | Codex | Codex CLI (`.codex/skills/` SKILL) |
| Antigravity-Lead | Antigravity | Antigravity CLI·2.0·IDE (`GEMINI.md`, `.agents/skills/` SKILL) |

사용자가 진입한 런타임 = 메인. 동일 변경을 추후 다른 런타임에서 다시 열어도 **기존 리뷰 대체·재채점 금지**.

### 리뷰 구성

**⛔ 런타임 = 리뷰어.** 진입한 런타임의 서브에이전트만 채점한다. **교차 런타임 추가 리뷰 전면 금지** — Claude-Lead · Codex-Lead · Antigravity-Lead 간 교차 호출 금지.

> **재평가 조건**: 교차 리뷰 제거로 이중 관점 검증을 포기했다. **[9] 통과 후 머지된 변경이 롤백·핫픽스를 유발한 사례 3건 누적 시** 교차 리뷰 재도입 여부를 재검토한다. 발생 시 원인·단계를 `docs/research/` 에 1줄 기록. 기록 없이 "리뷰가 약하다"는 인상만으로 재도입 금지.

| 모드 | 서브에이전트 (단계당 재시도 포함) | 외부 추가 리뷰 |
|------|------------------------------|-------------|
| Claude-Lead | Claude 서브에이전트 ([4]·[5] 최대 3회 / [9] 최대 5회) | **없음** — 타 런타임 호출 금지 |
| Codex-Lead | Codex 서브에이전트 ([4]·[5] 최대 3회 / [9] 최대 5회) | **없음** — 타 런타임 호출 금지 |
| Antigravity-Lead | Antigravity `invoke_subagent` (`TypeName: "self"`, [4]·[5] 최대 3회 / [9] 최대 5회) | **없음** — 타 런타임 호출 금지 |

### 리뷰 단계 = 관점 분리

| 단계 | 관점 | 실행 주체 |
|:---:|------|----------|
| [4] Plan review | 기획 (PRD 완전성·사용자 가치·경계·분기) | 메인 런타임의 서브에이전트 |
| [5] Engineering review | 기술 (아키텍처·확장성·보안·성능·운영성) | 메인 런타임의 서브에이전트 |
| [9-코드] Code review | 코드 (정확성·설계·가독성·테스트·보안·성능·유지보수성) | 메인 런타임의 서브에이전트 |
| [9-인프라] Infra review | 인프라 접점 (SQL·Redis·비동기·직렬화·배포) — **무점수 BLOCK/ASK/WARN**, 정적 분석 전용 | 메인 런타임의 서브에이전트 |

**병렬 실행**: `[4] ∥ [5]`, `[9-코드] ∥ [9-인프라]` 는 동일 메시지에서 **동시 발사**(컨텍스트 미공유 독립 판정; Antigravity-Lead 는 `invoke_subagent` 동시 발사 후 두 서브에이전트 완료 알림을 모두 수신해 판정하는 비동기 fan-in). Codex-Lead·Antigravity-Lead 는 동시 발사 불가 환경 시 **순차 fallback 허용** — 판정 규칙·통과 조건 동일하며 **병렬 여부를 통과 조건에 넣지 않는다**.

**조건부 재검증**: 미달·차단된 축만 재실행하되, 수정이 상대 관점 영역을 건드리면 통과한 축도 1회 재검증한다. 재검증은 카운트 미소비이며 **같은 사이클 내 연쇄 재검증 금지** — 재검증이 미달이면 그 축은 다음 사이클의 미달 축으로 전환된다(종료성은 재시도 한도가 보장).

**최초 리뷰 범위 (변경 중심)**: [4]·[5] 는 [9] 와 대칭으로 **PRD 변경분 중심**으로 리뷰한다. 리뷰 스킬은 프롬프트 (a) 에 **base 대비 PRD diff**(신규 파일이면 PRD 전체) + **영향 범위 목록**(Full = 변경이 의존하는 기존 PRD 섹션·코드 경로 / 간소 = 영향 파일 표 행)을 넣는다. 변경 무관 영역의 지적은 **통과 기준을 막는 중대 결함(해당 항목 7 미만)만** 허용하고, 변경이 건드리지 않은 측면은 기존 상태를 이유로 감점하지 않는다. 점수는 전 항목 채점.

**재리뷰 범위**: [4]·[5]·[9-코드]·[9-인프라] 재실행·조건부 재검증은 **새 서브에이전트**로 한다 — **⛔ `SendMessage`·`send_message` 등으로 부모가 이전 리뷰어를 재호출 금지**(Antigravity-Lead 에서 서브에이전트 → 부모 결과 회신용 `send_message` 만 필수 허용). 프롬프트에 **이전 지적 목록(전 회차 누적) + 수정 내역(diff 또는 요약)**을 넣는다. 조건부 재검증(통과 축)은 이전 지적이 없으므로 **수정 내역만** 넣는다. 이전 지적은 메인 컨텍스트가 아니라 **기준 고정용 프롬프트 입력**이며 (c) 컨텍스트 미공유와 충돌하지 않는다. 재리뷰어는 (1) 이전 지적 해소 여부 (2) 수정으로 새로 생긴 문제를 본다. 수정과 무관한 부분의 새 지적은 **통과 기준을 막는 중대 결함(해당 항목 7 미만 · 인프라 BLOCK·ASK)만** 허용하고, 사소한 새 지적은 금지한다. 점수는 종전대로 전 항목 채점한다.

**리뷰 지적 반영 검증**: ① 메인은 리뷰 지적을 반영하기 전에 수정안이 **기존 오류 처리·출력 형식 / PRD 결정 기록·이전 단계 리뷰 반영분 / 상대 축 영역**과 충돌하는지 확인한다(채점 아님 — 셀프 리뷰 금지와 무충돌). ② 충돌 시 수정안을 조정해 충돌 없이 반영하고, 불가하면 이전 결정 번복으로 보고 PRD 결정 기록(간소: 결정 사항 표 / Full: 대안 탐색 선택 근거·"가정 · 리스크 · 열린 질문" 표) 갱신 후 재검증한다(판단 불가면 사용자 결정). ③ **리뷰 통과 후 동작·출력·분기·결정이 바뀌는 수정**(리네이밍·문구·주석 제외. [9] **Low 반영분은 재검증 없음** — 동작·출력·분기·결정 변경이 필요하면 Medium 재분류 후 본 항 적용, [`harness-code-review.md`](harness-code-review.md) "지적 심각도")은 [4]~[11] 어느 시점이든 재검증 대상이다 — rp-pr-review 지적은 후속 사이클에서 반영할 때 적용. 대상 축 = 변경 관점의 통과 축 + 번복된 결정을 판정한 축(이전 단계 [4]·[5] 포함, 새 서브에이전트, 프롬프트에 이전 결정·변경 사유). 카운트 미소비·같은 사이클 연쇄 금지는 조건부 재검증과 동일하며, **이전 단계 축 재검증이 미달이면 수정 철회 또는 사용자 결정**.

**목표 정합**: [4]·[5]·[9-코드]·[9-인프라]·Lite 통합 리뷰의 서브에이전트는 출력 마지막 줄에 `목표 정합: <1줄>` 을 남긴다 — 원래 지시·PRD 목표 대비 **이탈·과잉 작업** 여부. 원래 지시 없으면 PRD 목표 기준, PRD 도 없으면 `목표 정합: N/A`. **점수·판정·재시도에 영향 없음**. 메인은 이탈·과잉으로 지적된 리뷰 반영을 스킵할 수 있다.

**판정 강등은 결정 이관**: 인프라 축의 BLOCK·ASK 에 대해 Dev Agent 가 정적 근거로 반박하면 한 단계 강등(BLOCK→ASK, ASK→사용자 결정)된다. 최종 심사 주체는 **사용자**이므로 이는 판정 번복이 아니라 결정 이관이며, 메인 셀프 채점 금지와 충돌하지 않는다. 사이클당 1회, 재반박 금지. 상세: [`harness-infra-review.md`](harness-infra-review.md)

본 표는 Full flow 기준. 기존 동작 단일 버그 픽스용 Lite track은 [`harness-workflow.md`](harness-workflow.md) "핫픽스 경량 트랙 (Lite)" 의 통합 리뷰 예외를 따른다.

### ⛔ 메인 셀프 리뷰 절대 금지

- 메인 런타임이 자기가 작성한 PRD·코드를 직접 채점 **전면 금지** (이해충돌·관성 편향)
- 모든 채점은 반드시 서브에이전트 분리 호출:
  - Claude-Lead → Agent 툴 `subagent_type=general-purpose`
  - Codex-Lead → `spawn_agent` 별도 컨텍스트 (Claude Agent 툴과 동일 hook·slash 런타임 아님)
  - Antigravity-Lead → `invoke_subagent` (`TypeName: "self"`, 별도 컨텍스트, `swarm` 금지)
- 메인 역할: (a) 서브에이전트 호출 (b) 결과 수신 (c) PRD·코드 본문에 반영 — 채점 자체 금지
- 셀프 채점 우회 검출 시 즉시 중단 + 사용자 보고

### 재시도 한도 (단계당)

| 단계 | 평가 미달 재시도 한도 | 카운터 |
|:---:|:---:|------|
| [4] Plan review · [5] Engineering review | 인-메모리 최대 **3회** | **축별 독립** |
| [9] Code review + Infra review | 인-메모리 최대 **5회** | **두 축 공통** — 소비 단위는 **사이클**(한 사이클에서 어느 축이든 1개 이상 재실행하면 1회) |

- 1회 = 서브에이전트 재호출 + PRD/코드 갱신 사이클
- 인프라 축 **ASK 발생 자체는 미소비**. ASK 후 코드 수정하여 재실행하면 그 사이클이 1회 소비. 실인프라 접근 위반으로 인한 결과 폐기·재발사도 미소비
- **한도 미달 시 자동 진행 중단 + 사용자 결정 요청** (강행 / 재설계 / 중단). 임계 완화·임의 통과 금지
- 기술적 실패(서브에이전트 오류·토큰·형식)는 별도 카운팅 — 단계 무관 **1차 시도 후 추가 최대 2회 재호출(총 최대 3회)** 후 지속 시 사용자 보고

## 문서·리뷰 절차

- **[리뷰 단계 서브에이전트 필수]** `/rp-plan-review`·`/rp-eng-review`·`/rp-code-review`·`/rp-infra-review` 적용 — 작성 모드별 서브에이전트는 SSOT [작성 모드 및 리뷰 매트릭스](#작성-모드-및-리뷰-매트릭스-ssot) 참조:
  - 리뷰 단계 진입 시 서브에이전트 호출은 단계 실행 자체다. 추가 사용자 승인·확인 질문을 만들지 않고 자동 호출한다. 사용자 결정 요청은 재시도 한도 도달·기술 실패 지속·**인프라 축 ASK 발생**·명시된 중단 조건에서만 수행
  - 서브에이전트 프롬프트 5 필수 항목(SSOT): (a) 대상 파일 경로 + 참고 파일, (b) 채점 기준(단계별 항목 수: 4=9, 5=5, 9-코드=7, **9-인프라=무점수 BLOCK/ASK/WARN 5영역**, Lite 통합 리뷰=무점수 통과/차단 3항목 — [`harness-workflow.md`](harness-workflow.md) "Lite 통합 리뷰"), (c) 독립 판정 지시(메인 컨텍스트 미공유), (d) 역할 경계: 본 단계 채점만 수행 — **응답/메시지 텍스트로만 결과 반환, 어떤 결과 파일·artifact도 생성 금지**(Antigravity-Lead 서브에이전트는 `send_message` 텍스트 회신). **인프라 축은 실인프라(DB·Redis·k8s·브로커·MCP DB 도구) 조회·접속 전면 금지 — 정적 분석 전용, 위반 시 결과 폐기 + 재발사(상한 2회, 3회째 중단 + 사용자 보고)** (타 런타임 호출·결과 합성 금지 — `.codex/skills/`·`.agents/skills/` 어댑터 노트 동시 참조). (e) **원래 지시 요약 + PRD 목표** (목표 정합 입력원 — 아래 "목표 정합"). **스킬 파일은 본 (a)~(e) 본문 중복 금지, 링크 참조만 허용**
  - Fallback: 기술적 실패 시 **1차 시도 후 추가 최대 2회 재호출(총 최대 3회)** → 지속 시 사용자 즉시 보고. 셀프 채점 우회 금지
  - 평가 미달: PRD 본문 갱신 후 새 서브에이전트 재실행 (기술 실패와 구분, 범위는 위 "재리뷰 범위"). 인-메모리 한도는 SSOT [재시도 한도](#재시도-한도-단계당) ([4]·[5] 3회 / [9] 5회), 회차별 별도 파일·점수 보존 없음. 한도 미달 시 동일 SSOT 적용
  - **증거 파일 보존 없음**: 리뷰 지적은 PRD 본문 자체에 반영된 결과물로만 남는다. `review-claude-*.md`·`review-codex-*.md` 어떤 형태도 생성 금지
- 기능 변경 시 코드 전에 PRD 문서 먼저 업데이트 + 리뷰
- **⛔ 교차 런타임 추가 리뷰 전면 금지**: [4]·[5]·[9] 는 진입 런타임의 서브에이전트 채점만으로 판정한다
  - Claude-Lead · Codex-Lead · Antigravity-Lead 간 교차 호출 **금지** (`claude`·`codex`·`/codex:*`·`agy` 교차 실행 금지)
  - 통과 조건은 **동일 런타임 서브에이전트의 판정 단일 기준** — [4]·[5]·[9-코드]는 점수(평균 ≥8.0 + 각 항목 ≥7), [9-인프라]는 BLOCK 0건 + 미해결 ASK 0건. 두 축은 AND 결합하되 서로의 점수를 조정하지 않는다. **외부(교차 런타임) 리뷰 반영 여부를 통과 조건에 추가 금지**
  - 사용자가 하네스 게이트 **밖에서** 별도 도구로 검토하는 것은 자유 — 단, 그 결과를 단계 통과 근거로 기록 금지

## 테스트·QA·게이트

- 테스트 코드 없이 커밋/머지 절대 금지
- 테스트·빌드 미통과 시 다음 단계 진행 금지
- **QA·코드 리뷰·인프라 리뷰 단계 생략 금지 (게이트 강화)**: 세 단계 모두 완료 여부 배포 전 체크. 하나라도 미수행이면 배포 차단. 확인 근거는 **같은 세션의 통과 출력**이며, 확인 불가(세션 교체·`rp-ship` 단독 호출·컨텍스트 요약으로 통과 출력 유실) 시 [8] 부터 재수행한다. "단위 테스트 통과 = QA 대체 불가". 단 인프라 축의 **정당한 skip**(콘텐츠 프로젝트·하네스 메타 변경·5영역 무해당 N/A 반환)은 이수로 간주
- **프런트엔드 변경 시 Playwright E2E + axe(접근성) 검사 필수**: `rp-qa` 단계에서 둘 다 실행, 실패 시 진행 차단. E2E 테스트가 없는 UI 태스크는 완료 불가
- **백엔드 변경 시 2-게이트 의무**: [`harness-backend-test-policy.md`](harness-backend-test-policy.md) — (1) 단위 항상 (2) 읽기 endpoint API 응답 테스트. 모든 게이트 mock/standalone, **실인프라(DB·Redis 등) 의존 테스트 미강제**. 미준수 머지 차단
- **push 전 README 확인 필수**: `rp-ship` 절차에서 이번 변경과 README 의 불일치 여부를 확인하고, 불일치하면 수정 후 push 한다 (채점·재시도 횟수 없음)

## 배포·머지·브랜치

- 산출물 보고 없이 배포 진행 금지 (커밋·PR은 산출물 보고 후 자동)
- **⛔ 리뷰 통과 후 ship 확인 질문 금지**: [9] 코드·인프라 **양축** 통과 시 `rp-ship`(커밋→PR→자동머지) **자동 진입**. "진행할까요?"·"ship 할까요?"·"신중히 멈출까요?" 등 확인 질문 금지 (하네스 메타 변경·머지 가드 규칙 자체 변경 포함 — 변경이 위험해 보여도 동일). 사용자 결정 요청은 자동 머지 가드 실패·재시도 한도 도달·fail-closed 등 **명시된 중단 조건에서만**. 비상 정지는 `RP_SHIP_MANUAL=1` 환경변수로만
- **⛔ CI 통과 전 머지 시도 자체 금지** (예외 없음): `.github/workflows/` 1건 이상 존재 시 (a) `gh pr checks <num> --watch` 종결 대기 + (b) 재호출 exit 0 + (c) `pending`/`queued`/`in_progress`/`fail` 0건 — **3단계 모두 통과 전에는 `gh pr merge` 호출 자체 금지**. 워크플로우 부재(`.github/workflows/` 0건) 시 본 조항은 **통과로 취급**한다 — 사용자 질문·통지 없이 진행
- **⛔ 컨플릭트 선행 가드 (CI 대기 이전 필수)**: 머지 컨플릭트가 있으면 `pull_request` 기반 체크가 트리거조차 안 돼 `gh pr checks --watch` 가 무한 대기·오판한다. 따라서 가드 (a) CI 대기 **이전에** `gh pr view <num> --json mergeable,mergeStateStatus` 로 컨플릭트를 선검사한다. 폴링 간격·횟수 등 임계값은 [`skills/rp-ship.md`](skills/rp-ship.md) "컨플릭트 선행 가드" SSOT
  - `UNKNOWN`(GitHub 비동기 계산 중)이면 재폴링 후 확정. 계속 `UNKNOWN`이면 fail-closed (중단 + 사용자 보고)
  - `CONFLICTING` 확정 시 작업자가 `git merge origin/<base>` 로 head 에 베이스를 머지해 해소 → 재푸시. **force-push 금지**(merge 방식 고정, rebase 금지)
  - **자동 해소 경계**: lockfile·import 순서·문서 등 명백히 안전한 충돌만 자동 해소. 동일 로직이 양쪽에서 갈리는 등 의미 불확실한 충돌은 자동 해소 금지 → 중단 + 충돌 파일·구간 보고
  - **사이클당 1회 제한**: 해소 재푸시 후 가드를 처음부터 재평가(컨플릭트 재검사 → CI 대기 → mergeable). 자동 해소는 ship 사이클당 최대 1회. 2회째 컨플릭트면 베이스 급변 신호로 보고 중단 + 사용자 보고
- **⛔ 위반 시 즉시 revert + 회고 의무**: CI 미통과 상태에서 머지 발생 시 (a) 즉시 `git revert` PR 생성 → 즉시 머지 → 배포 중단/롤백 (b) `docs/research/<YYYYMMDD>_merge_violation_<feature>.md` 회고 노트 작성 + 회귀 가드 추가. 사용자가 "그냥 가" 라고 말해도 정책은 동일 (사용자 명시 비상 탈출구 `RP_SHIP_MANUAL=1` 만 예외, 그 외 모든 우회 금지)
- **⛔ Free 개인 + private 레포 환경 추가 강화**: GitHub branch protection 이 인프라적으로 미적용되는 환경(`Free plan` + `private repo`)에서는 GitHub 자체 머지 차단이 **불가능** → 본 규칙 SSOT 가 유일한 가드. `gh pr merge --auto`/`--admin`/`--no-verify` 어느 형태로도 호출 금지. 가드는 클라이언트(스킬)에서 동기 검증으로만 보장
- **베이스 브랜치 origin 최신화 (서브 레포)**: 통합 브랜치는 항상 origin 최신 베이스에서 생성. 유저 미지정 시 베이스 = `origin/develop → origin/main → origin/master` 순 첫 존재. 생성 전 `git fetch origin` 필수, 로컬 stale 사용 금지. origin·후보 전무 시 중단 + 사용자 질의. 상세: [`harness-dev.md`](harness-dev.md) §브랜치 전략·워크트리 격리
- **워크트리 격리 (서브 레포)**: 통합 브랜치별 통합 워크트리(`worktrees/<통합브랜치 슬래시→대시>/`)를 유지하고, 비충돌 `Wave`(최대 2개) 병렬 개발 시 태스크별 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-XX/`)를 병행 생성·메인 직렬 머지·검증 직후 제거한다(메인 클론은 베이스 clean 유지, `[7]→[8]` 전환 시 잔여 `-T-*` **0개** 필수). PR 머지 후 `rp-ship`이 선행 `fetch origin` 후 잔여 `-T-*`·통합 워크트리 순으로 제거(미완료 시 보류, `--force` 금지). **하네스 메타 레포 적용 외** (Lite 트랙은 통합 워크트리 단일 순차 실행 유지, 병렬 임시 워크트리만 적용 외). 상세: [`harness-dev.md`](harness-dev.md) §워크트리 격리·태스크별 개발 사이클
- **feat 브랜치 직행 배포 금지**: 모든 배포는 `rp-ship` 경유 (PR → CI → base 머지 → 배포). feat/통합 브랜치 상태로 프로덕션 프로세스 기동·노출 금지. 단, 로컬 개발 서버(`uvicorn --reload`)는 예외
- **`main` 직접 수정 금지**: `main` 브랜치에서 docs·CLAUDE.md·스킬·settings 수정 감지 시 즉시 중단 + feat 브랜치 전환 요구
- **`rp-ship` 스킬 호출 필수**: 커밋·PR·머지·배포는 수동 `git`/`gh` 우회 없이 `rp-ship` 스킬 경유. 단, `rp-ship` 스킬 내부 절차로 명시된 명령은 예외
  - **`rp-dev` 로컬 git 예외**: 불변 조건 **push·PR·원격 갱신 없음** AND **ref 변경 명령(commit·merge·reset)의 HEAD ∉ trunk**(trunk = default·develop·main·master) 충족 시 `rp-dev`·`harness-dev.md` 에 명시된 로컬 git 명령(태스크 → 통합 `--no-ff` 직렬 머지 포함)은 예외. 원격 반영은 `rp-ship` 단독. 명령 목록 SSOT: [`harness-dev.md`](harness-dev.md) §브랜치 전략
- **`rp-ship` 자동 머지 가드 3종 AND**: 모두 충족 시에만 자동 머지 (단, **컨플릭트 선행 가드를 (a) 이전에 먼저 통과** — 위 "컨플릭트 선행 가드" 조항)
  - (a) CI 모든 체크 SUCCESS — **동기 검증 의무**. CI 있음 시 `gh pr checks <num> --watch` 종결 대기 후 재호출 exit 0 + pending/queued/in_progress/fail 0건 검증. **`gh pr merge --auto` 어떤 형태로도 호출 금지** (단독 `--auto`/`--auto --squash`/`--auto --merge` 등 전부 차단). branch protection 정책 의존이라 인프라 결손(`Free plan` + `private repo`, required check 미지정 등) 시 즉시 머지로 fallback → 가드 무력화. 위반 사례: museum-finder PR #274 r1 / #294 / #225 / #296. CI 없음(`.github/workflows/` 0건) 시 (a) 통과로 취급, (b)(c) 만 평가 (사용자 질문·통지 없음)
  - (b) PR base 정상 감지
  - (c) `gh pr view --json mergeable` = `MERGEABLE`
  - 하나라도 실패 → 중단 + OPEN 유지 + 사용자 보고. `--admin`·`--no-verify`·`--auto` 우회 금지. 비상 탈출구 `RP_SHIP_MANUAL=1` 환경변수만 자동 머지 비활성 허용
- **PR 생성 시 PRD 요약 본문 포함 필수**: `gh pr create` 본문에 PRD 요약(Full = 문제·맥락·기능 요구사항 / 간소 = 변경 이유·영향 파일·검증)을 처음부터 임베드. Full PRD·간소 PRD 모두 적용. PRD 디렉토리는 base 에 그대로 머지 (별도 삭제 commit 금지 — 정리 commit CI 재실행 비용 차단). PRD 추출 누락 시 PR 생성 차단
- **`rp-ship` PR base 자동 감지 게이트**: 통합 브랜치 선언 감지 → `--base` 주입
  - 감지 순서: head ∈ trunk 선검사 → (0) 메타 분기 선검사 (PRD 본문 유형 줄 `**유형:** 하네스 메타 변경` + 간소 4섹션(`## 변경 이유`·`## 영향 파일`·`## 롤백 전략`·`## 검증`) 동시 존재 → `--base main`) → (1) `docs/tasks.md` → (2) `CLAUDE.md` → (3) repo default
  - 매칭 정규식: `^[\s\-\*|]*통합 브랜치:\s*`?([A-Za-z0-9/_\-]+)`?` 정확히 1건만 채택
  - **앵커 해석**: head(실행 워크트리 현재 브랜치) = 앵커이면 **최종 통합 PR** → base = 앵커 `(← parent)`(미표기 시 `origin/develop → origin/main → origin/master` 원격 존재 첫 브랜치 = 기본 체인), head ≠ 앵커이면 앵커 = base. parent 기록은 `rp-dev` 진입 4단계. 판정표·평가 순서: [`skills/rp-ship.md`](skills/rp-ship.md) "PR base 자동 감지"
  - Fail-closed: 2건+ 매칭·공백 포함·**최종 base** 원격 부재·base = head·head ∈ trunk(수동 `--base` 시 면제)·parent = 앵커·detached HEAD·프로젝트 루트 미확인 → 중단. 느슨한 `feat/*` 추론 금지. **워크트리에서 `.git`은 파일(gitdir 포인터)이므로 루트 판정은 `.git` 디렉터리뿐 아니라 `.git` 파일도 정상 인식**
  - **앵커 stale fallback**: base 후보 브랜치(head ≠ 앵커의 앵커, head = 앵커의 parent)가 trunk 밖이고 trunk 에 **이미 완전 병합**(원격 삭제 시 최신 PR MERGED + headRefOid trunk 포함)이면 stale → 기본 체인을 base 로 사용 + 통지. trunk 브랜치는 stale 검사 생략. 해당 앵커 문서(`docs/tasks.md`)는 동일 PR 에서 정리 — head = 앵커는 `(← parent)` 만 교체, head ≠ 앵커는 앵커 라인 교체(Lite 생략). fallback 후보 전무·판정 불가 시 fail-closed
  - **머지된 head PR 재푸시**: head 브랜치의 기존 PR 이 MERGED/CLOSED 면 신규 PR 생성(OPEN 만 재사용). 동일 head 에 추가 커밋 푸시해도 머지된 PR 재오픈·재사용 금지
  - 우회 허용: 수동 `--base <X>`, 메타 분기 자동
  - base 리타깃 시 CI 재실행 후 자동 머지 가드 재확인

## 메모리 시스템 비활성

- **auto-memory 시스템 일체 사용 금지**: `~/.claude/projects/<proj>/memory/` 디렉토리·MEMORY.md·기타 메모리 파일 읽기·쓰기 모두 금지
- 시스템 프롬프트의 "auto memory" 기본 지시보다 본 SSOT가 우선 (override)
- 사용자가 "기억해"·`/remember` 등 요청 시 → CLAUDE.md(루트 또는 `repositories/[project]/CLAUDE.md`) 직접 추가 + 커밋. 메모리 파일 신규 생성 금지
- 위반(Memory tool·Bash 등으로 메모리 디렉토리 접근) 검출 시 즉시 중단 + 사용자 보고

## DB 파괴적 작업 금지

- **적용 범위**: **하네스(에이전트)가 실행하는 SQL** — Bash(CLI·스크립트·마이그레이션 실행), MCP DB 도구(`pg_query` 등), 일회성 스크립트. 대상 DB 환경(로컬·개발·운영) 무관
- **서비스 코드는 대상 아님**: 애플리케이션 로직의 정상 `DELETE` 작성은 허용 (품질은 [9-인프라] 쓰기 패턴 검사 관할)
- **마이그레이션 파일**: 기존 객체 `DROP`·`TRUNCATE`·데이터 `DELETE`·`DROP COLUMN` 을 넣으려면 **작성 시점에 관리자 승인 필수** — 배포 시 실행되므로 실행과 동일하게 취급. 승인된 파괴적 마이그레이션도 실행은 관리자

| 금지 | 내용 |
|------|------|
| **DROP** | `DROP DATABASE`·`DROP SCHEMA`·`DROP TABLE`·`DROP INDEX` 등 DROP 문 실행 금지 — 기존 생성된 DB·스키마·테이블은 삭제하지 않는다 (`DROP COLUMN` 은 아래 ALTER 행) |
| **DELETE** | `DELETE FROM` 실행 금지 — 관리자가 직접 수행 |
| **TRUNCATE** | `TRUNCATE TABLE` 실행 금지 — 관리자가 직접 수행 |
| **ALTER 주의** | 컬럼 삭제(`DROP COLUMN`)는 관리자 승인 필수. 컬럼 추가는 허용 |

- 데이터 삭제가 필요하면 관리자에게 요청하고, 관리자가 직접 CLI 에서 실행한다
- "급해서"·"테스트 데이터라서" 등 어떤 이유로도 예외 불가. 일반 결정 위임 신호("ㄱㄱ"·"진행해")로는 불충분
- 위반 시 즉시 중단 + 사용자 보고

## 인프라 재기동·다운타임 작업

- **클러스터/노드 재기동성 작업 = 사용자 명시 허락 필수**: AI 어시스턴트·자동화 스크립트는 다음 작업을 사용자의 **구체 동의** 없이 실행 절대 금지
  - `colima restart`·`colima stop`+`start` / k3s 서비스 재시작 / 노드 reboot·shutdown / docker daemon 재기동 / 클러스터 영향 daemonset rollout-restart (CNI·CoreDNS·argo-rollouts 등)
- 일반 결정 위임 신호 ("ㄱㄱ"·"진행해"·"바로 해")로는 **불충분** — 재기동 자체에 대한 명시 동의 필요 (예: "colima restart 진행해도 됨")
- 영속성 검증을 위한 `colima restart`도 동일 규칙 적용 — 운영자 한산 시간 별도 시점 권장
- 위반 시 리뷰[4·5·9] 모든 항목 즉시 fail. `rp-ship` 자동 머지 차단
- 레포별 상세 정책은 해당 레포 CLAUDE.md (예: `repositories/mac-mini-infra/CLAUDE.md` §⛔ 인프라 재기동 결정)

## ⛔ 서브레포 참조 금지 / 회고 위치 정책

하네스 레포(`docs/`·`CLAUDE.md`·`AGENTS.md`·`GEMINI.md`·루트 직속 문서)는 서브레포 내부 파일을 직접 링크 참조 **금지**.

| 항목 | 규칙 |
|------|------|
| 금지 패턴 | 하네스 문서에서 `repositories/[project]/...` 경로 링크 작성 |
| 허용 패턴 | 출처 명시는 텍스트로만(예: "museum-finder T-22 회고 출처") + 근거 내용은 `docs/research/` 발췌본에 작성 후 자기참조 |
| 위반 감지 | 리뷰[9] 정합성 항목에서 `grep -rnE "\]\(.*repositories/[a-z-]+/[^)]+\)" docs/ CLAUDE.md AGENTS.md GEMINI.md README.md` (마크다운 링크만 매칭, 변수형 placeholder/텍스트 언급은 허용) 검출 시 즉시 fail |

### 회고 문서 위치 분리

| 회고 유형 | 위치 | 예시 |
|----------|------|------|
| **하네스 메타 변경 회고** (하네스 규칙·스킬·문서 자체에 대한 회고, 또는 서비스 회고에서 메타 변경 근거가 된 발췌) | `docs/research/` | `docs/research/retro-T22-aop-concurrency.md` |
| **서비스 프로젝트 회고** (`/rp-retro` 산출물) | `repositories/[project]/docs/research/` | `repositories/museum-finder/docs/research/retro-T22.md` |

**발췌 원칙**: 서비스 회고가 하네스 메타 변경 근거로 사용될 때, 원본은 서비스 레포에 보존하고 **하네스 메타 변경 근거가 된 섹션만** `docs/research/`에 발췌본으로 작성한다. 발췌본 frontmatter에 출처(서비스 식별자 또는 익명 — 보안·민감도에 따라 선택, 시점)·발췌 목적 명시. 발췌 본문에는 서비스 도메인 정보(클래스명·PR 번호·브랜치명·도메인 용어)를 일반화된 패턴으로 추출한다.

## 단축 경로·예외

- **하네스 메타 변경 단축 경로**: 대상 = 하네스 문서(`docs/`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, 스킬, `scripts/`, `.codex/`, `.agents/`, `.claude/settings.json`). `rp-init`·`rp-specify`·`rp-task`·`rp-dev` 스킵 + feat 브랜치 + `rp-prd` 간소(변경 이유·영향 파일·롤백·검증 4섹션) + [4]∥[5] + [8] 메타 QA([`harness-qa.md`](harness-qa.md) "하네스 메타" 행) + [9-코드] — 인프라 축 skip + `rp-ship`. 완전 생략은 금지
  - 리뷰 범위: 기본 [4]·[5]·[9] 모두 적용. 실행 주체는 본 문서 [작성 모드 및 리뷰 매트릭스](#작성-모드-및-리뷰-매트릭스-ssot) 적용
  - **예외**: `docs/skills/` 전용 메타 변경 (코드 동작 영향 0건 — `repositories/[project]/` 산하 파일 미수정) 은 [8]·[9] 만 적용 ([4]·[5] 스킵). 영향 파일 범위가 `docs/skills/` + 동기화된 `.codex/skills/`·`.agents/skills/` 로 한정될 때만 적용 (해당 변경의 PRD 산출물 `docs/prd/[feature]/prd.md` 는 판정에서 무시 — 포함돼도 예외 유지). **[9] 2축 중 인프라 축은 메타 변경이므로 발사 skip → 코드 축만 수행**
- **Lite track 예외**: 기존 동작 단일 버그 픽스는 [`harness-workflow.md`](harness-workflow.md) Lite 판별 통과 시 간소 PRD(유형 줄 미기재) + 통합 리뷰 1회(무점수 3항목)로 진행. Lite 판별 실패 시 Full flow 분리 리뷰로 즉시 전환. 하네스 메타 변경은 Lite 대상이 아니다(메타 단축 경로 전용)
- **회고(`/rp-retro`)는 사용자 명시 명령 시에만 실행** — 자동 진입 없음. 필요 시 사용자가 직접 `/rp-retro` 호출
- **스킬-단독 운영 6종 (원본 `harness-*.md` 없음)**: `rp-workflow`·`rp-amend`(오케스트레이터), `rp-init`·`rp-specify`·`rp-retro`·`rp-pr-review`는 스킬 파일이 SSOT. "하네스 동기화" 정책의 원본↔스킬 페어 적용 예외
- 워크플로우 위반 발견 시 즉시 중단하고 빠진 단계부터 재진행
