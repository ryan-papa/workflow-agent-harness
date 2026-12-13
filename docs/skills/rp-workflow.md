---
description: 하네스 전체 워크플로우 오케스트레이터. 신규 프로젝트·기능을 init부터 회고까지 12단계로 진행
argument-hint: '[프로젝트·기능 설명]'
---

# rp-workflow

전체 하네스 워크플로우 오케스트레이터.

## 트리거

- 사용자가 **새 기능·프로젝트**를 요청할 때
- `/rp-workflow` 명령

**기존 프로젝트 수정·추가는 `/rp-amend` 사용** (이 스킬은 init부터 시작하므로 부적합)

## 역할

각 단계의 스킬을 순서대로 호출하고 단계 간 전환 조건을 관리한다.

## 자동 전환 규칙

**모든 단계는 완료 시 다음 단계로 자동 진입한다.**
산출물 보고[10] 뒤 `rp-ship`까지 자동 진입한다. 기본 경로의 사용자 승인 대기는 없고, 자동 머지 가드 실패·재시도 한도·명시된 중단 조건에서만 멈춘다.

각 스킬 파일 하단 `▶ 자동 전환` 섹션에 전환 지시가 명시되어 있다.

## 플로우

| 순서 | 스킬 | 자동 전환 | 중단 조건 |
|:----:|------|:--------:|----------|
| 1 | `/rp-init` | → [2] | — |
| 2 | `/rp-specify` | → [3] | — |
| 3 | `/rp-prd` | → [4] | — |
| 4∥5 | `/rp-plan-review` ∥ `/rp-eng-review` (**동시 발사**) | 양축 통과 → [6] | 축별 3회 미달 → 사용자 결정 요청 |
| 6 | `/rp-task` | → [7] | — |
| 7 | `/rp-dev` | → [8] | 빌드·테스트 실패·충돌 한도 초과·미완료(dirty·미머지) 워크트리 잔존 |
| 8 | `/rp-qa` | → [9] | 3회 실패 → 사용자 보고 |
| 9 | `/rp-code-review` ∥ `/rp-infra-review` (**동시 발사**) | 양축 통과 → [10] | 공통 **5회** 미달 → 사용자 결정 요청 / 인프라 ASK → 사용자 결정 |
| 10 | 산출물 보고 | → [11] 커밋·PR | — |
| 11 | `/rp-ship` (**필수 호출**, 수동 git/gh 우회 금지) | 커밋·PR·자동 머지 가드·배포 | CI 실패·자동 머지 가드 실패 |
| 12 | `/rp-retro` (사용자 명시 명령 시에만) | 종료 | 자동 진입 없음 |

## 상태 메시지

각 단계 전환 시 출력:
- 진입: `▶ [N] 단계명...`
- 완료: `✓ [N] 단계명 완료`
- 실패: `✗ [N] 단계명 실패 — [사유]`
- 토큰: 진입 시 `python3 scripts/token-usage.py --start N`, 완료 줄 다음 토큰 1줄 (두 호출을 같은 메시지 병렬 호출로 묶지 않음) → SSOT [`../harness-workflow.md`](../harness-workflow.md) "단계 토큰 출력"

## 규칙

- **메타 변경 단축 경로** — 하네스 문서(`docs/`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, 스킬, `scripts/`, `.codex/`, `.agents/`, `.claude/settings.json`) 변경은 `rp-init`·`rp-specify`·`rp-task`·`rp-dev` **스킵** + feat 브랜치 + `rp-prd` 간소 경로 + `rp-plan-review` ∥ `rp-eng-review` + `rp-qa`(메타 QA) + `rp-code-review`(인프라 축 skip) + `rp-ship`으로 진행 (변경 범위가 `docs/skills/` + `.codex/skills/`·`.agents/skills/` 동기화분으로 한정될 때 (해당 변경의 PRD 산출물 `docs/prd/[feature]/prd.md` 는 판정에서 무시 — 포함돼도 예외 유지)는 [4]·[5] 스킵). `main` 직접 수정 금지. SSOT: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "단축 경로·예외"
- **신규 `rp-*` 스킬 추가 시 자동 동기화** — `docs/skills/rp-*.md` 생성·수정 감지 시 `PostToolUse` 훅(`.claude/hooks/sync-rp-commands.sh` · `.agents/hooks.json`)이 `.claude/commands/rp-*.md` 심링크와 `.codex/skills/`·`.agents/skills/`를 자동 갱신. 훅 실패 시 수동 fallback: `python3 scripts/sync-skills.py --target all --sync-claude-links`
- **전 단계 자동 연결** — 각 스킬 완료 시 다음 스킬 자동 호출
- **기본 경로 승인 대기 없음** — 산출물 보고 후 `rp-ship`이 커밋·PR·자동 머지 가드·배포를 진행. 자동 머지 가드 실패 시 OPEN 유지 + 사용자 보고
- QA([8]), 코드리뷰·인프라리뷰([9] 2축) **생략 불가** — 인프라 축의 정당한 skip(콘텐츠·메타 변경·N/A)은 이수로 간주
- **리뷰 병렬 발사** — [4]∥[5], [9-코드]∥[9-인프라]를 동일 메시지에서 동시 호출. 미달 축만 재실행하되 상대 관점 영역 변경 시 통과 축도 1회 재검증. SSOT: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "리뷰 단계 = 관점 분리"
- **[4][5][9] 교차 런타임 추가 리뷰 금지** — 진입 런타임의 서브에이전트 채점만으로 판정. Claude-Lead · Codex-Lead · Antigravity-Lead 간 교차 호출 금지. SSOT: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "작성 모드 및 리뷰 매트릭스"
- 산출물 보고([10]) 없이 배포([11]) 진행 **금지**
- 회고([12]) — **사용자 명시 명령(`/rp-retro`) 시에만 실행, 자동 진입 없음** (SSOT: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "단축 경로·예외")
- 각 스킬의 상세 규칙은 해당 스킬 파일 참조

→ 워크플로우 상세: [`../harness-workflow.md`](../harness-workflow.md)
