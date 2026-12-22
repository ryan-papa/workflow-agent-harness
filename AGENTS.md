# Codex Rules

> 본 파일은 **Codex CLI 전용** 어댑터다. Antigravity 런타임에서 루트 [`GEMINI.md`](./GEMINI.md)와 함께 로드될 때는 [`GEMINI.md`](./GEMINI.md) 매핑을 우선 적용한다.

## 역할

이 파일은 Codex용 하네스 어댑터다. [`CLAUDE.md`](./CLAUDE.md)를 대체하지 않고, Claude 중심 워크플로우를 Codex가 실행 가능한 규칙으로 번역한다.

목표:
- Codex CLI 진입 시 Codex-Lead 로 동일 하네스 수행 (교차 런타임 리뷰 금지 — Claude 작업의 리뷰어로 Codex 사용 불가)
- 문서 우선, QA, 코드리뷰 게이트 유지 (리뷰 결과는 PRD 본문 흡수, 별도 증거 파일 없음)
- `/rp-*`, `.claude` hook 등 Claude 전용 기능을 Codex에서 실행한 것처럼 기록하지 않음

## 기본 운영

작성 모드 SSOT: [`docs/harness-absolute-rules.md`](./docs/harness-absolute-rules.md) "작성 모드 및 리뷰 매트릭스".

| 모드 | 메인 | 서브에이전트 (단계당 재시도 포함) | 외부 추가 리뷰 |
|------|------|------------------------------|-------------|
| Claude-Lead | Claude Code | Claude 서브에이전트 ([4]·[5] 3회 / [9] 5회) | **없음** — 타 런타임 호출 금지 |
| Codex-Lead | Codex CLI | Codex `spawn_agent` 서브에이전트 ([4]·[5] 3회 / [9] 5회) | **없음** — 타 런타임 호출 금지 |
| Antigravity-Lead | Antigravity | Antigravity `invoke_subagent` (`TypeName: "self"`, [4]·[5] 3회 / [9] 5회) | **없음** — 타 런타임 호출 금지 |

핵심:
- 사용자가 진입한 런타임이 메인
- **리뷰 병렬**: `[4] ∥ [5]`, `[9-코드] ∥ [9-인프라]` 동시 발사 (컨텍스트 미공유 독립 판정). Codex-Lead 는 `spawn_agent` 동시 발사 불가 시 **순차 fallback 허용** — 판정 규칙·통과 조건 동일, 병렬 여부는 통과 조건 아님
- **개발 병렬**: `[7]` 비충돌 `Wave`(최대 2개, 태스크 임시 워크트리 격리)는 `spawn_agent` 2인 동시 발사 + 메인 직렬 머지·검증. 동시 발사 불가 시 순차 fallback 허용. SSOT: [`docs/harness-dev.md`](./docs/harness-dev.md)
- **[9-인프라]**: SQL·Redis·비동기·직렬화·배포 5영역, **무점수 BLOCK/ASK/WARN** 판정, **정적 분석 전용(실인프라 접근 금지)**. SSOT: [`docs/harness-infra-review.md`](./docs/harness-infra-review.md)
- 메인 셀프 채점 절대 금지 — 모든 채점은 해당 런타임의 서브에이전트가 수행
- **런타임 = 리뷰어**: 교차 런타임 추가 리뷰 전면 금지 (Claude-Lead · Codex-Lead · Antigravity-Lead 간 교차 호출 금지)
- 한도 미달 시 자동 중단 + 사용자 결정 요청 (강행/재설계/중단)
- 동일 변경을 나중에 다른 런타임에서 다시 열어도 기존 리뷰 대체·재채점 금지

## Codex 스킬

프로젝트 로컬 Codex 스킬은 `.codex/skills/rp-*/SKILL.md`에 둔다.

관리 규칙:
- 원본은 `docs/skills/rp-*.md`
- 변환본은 `scripts/sync-skills.py`로 생성 (Codex 호환 래퍼: `scripts/sync-codex-skills.py`)
- Claude/Antigravity hook은 `docs/skills/rp-*.md` 변경 시 `.claude/commands/`·`.codex/skills/`·`.agents/skills/`를 함께 갱신
- 직접 수정했다면 `python3 scripts/sync-skills.py --check`(또는 `sync-codex-skills.py --check`)로 동기화 확인
- 로컬 Codex discovery가 필요하면 `python3 scripts/sync-codex-skills.py --install-user`로 `$CODEX_HOME/skills`에 심링크 설치

## 기준 문서

하네스 규칙에 영향이 있는 변경 전 아래 문서를 확인한다.

- [`CLAUDE.md`](./CLAUDE.md)
- [`docs/harness-absolute-rules.md`](./docs/harness-absolute-rules.md)
- [`docs/harness-workflow.md`](./docs/harness-workflow.md)
- [`docs/harness-prd.md`](./docs/harness-prd.md)
- [`docs/harness-dev.md`](./docs/harness-dev.md)
- [`docs/harness-qa.md`](./docs/harness-qa.md)
- [`docs/harness-code-review.md`](./docs/harness-code-review.md)
- [`docs/harness-infra-review.md`](./docs/harness-infra-review.md)
- [`docs/harness-trust-boundary.md`](./docs/harness-trust-boundary.md)
- [`docs/harness-ship.md`](./docs/harness-ship.md)

우선순위:
- `repositories/[project]/CLAUDE.md`
- 루트 [`CLAUDE.md`](./CLAUDE.md)
- 이 파일

`repositories/`는 루트 git에서 제외되어 있다. 하네스 메타 변경은 레포 루트에서 수행한다.

## Codex 변환 규칙

Claude 전용 요소는 Codex에서 아래처럼 해석한다.

| Claude 요소 | Codex 해석 |
|---|---|
| `/rp-*` 슬래시 명령 | `.codex/skills/rp-*/SKILL.md` 스킬로 실행 (원본: `docs/skills/rp-*.md`) |
| Agent tool subagent review | `spawn_agent` 서브에이전트로 독립 채점 (메인 셀프 채점 금지) |
| `[7]` 병렬 개발 서브에이전트 | `spawn_agent` 최대 2인(비충돌 `Wave`·임시 워크트리 격리, 불가 시 순차 fallback) |
| `.claude` hooks / push 전 README 확인 | `.claude` 훅은 참고 동작으로만 취급한다. push 전 README 확인은 `rp-ship` 절차 2번에서 수행 |

실제로 실행하지 않은 Claude 전용 명령은 실행했다고 기록하지 않는다.

Codex도 `spawn_agent` 기반 서브에이전트 실행은 가능하다. 단, Claude Agent tool과 동일한 hook·slash command 런타임은 아니므로 결과는 Codex-Lead 독립 검토로 기록한다.

## 작성 모드

### Claude-Lead Mode

하네스 원문 절차를 그대로 따른다.

- Claude가 작성·구현
- **Claude 서브에이전트**(Agent 툴, `subagent_type=general-purpose`)가 plan / engineering / code / infra review 수행 — 메인 셀프 채점 금지
- 외부 추가 리뷰 없음 — `codex` 명령·`/codex:*` 호출 금지
- 재시도 [4]·[5] 최대 3회(축별 독립) / [9] 최대 5회(코드+인프라 공통, 사이클 단위), 한도 미달 시 사용자 결정 요청

### Codex-Lead Mode

Codex가 주 작성자이고 메인 런타임이 Codex CLI인 경우:

- **Codex 서브에이전트**(`spawn_agent` 별도 컨텍스트)가 plan / engineering / code / infra review 수행 — 메인 셀프 채점 금지
- 외부 추가 리뷰 없음 · **Claude 리뷰 호출 금지** (런타임 = 리뷰어)
- 재시도 [4]·[5] 최대 3회(축별 독립) / [9] 최대 5회(코드+인프라 공통, 사이클 단위), 한도 미달 시 사용자 결정 요청
- 네 리뷰 축은 별도 관점·별도 판정으로 처리 — "같은 리뷰 반복"으로 해석 금지

관점 분리:
- plan review: PRD를 기획 관점으로 검토 (engineering review와 병렬)
- engineering review: PRD를 기술 관점으로 검토 (plan review와 병렬)
- code review: 구현 diff를 코드 관점으로 검토 (infra review와 병렬)
- infra review: 구현 diff를 인프라 접점 관점으로 검토 — 무점수 BLOCK/ASK/WARN, 정적 분석 전용

동일 변경을 나중에 Claude에서 다시 열어도 기존 리뷰 대체·모드 전환·재채점 금지.

## 필수 워크플로우

기능 변경 또는 메타 변경은 아래 순서를 유지한다.

1. 동작·범위·워크플로우 규칙에 영향이 있으면 PRD를 먼저 작성·수정한다.
2. Plan review와 Engineering review를 **병렬로 동시 발사**한다 (양축 통과 시 다음 단계).
3. 변경이 단순하지 않으면 task로 분해한다.
4. 구현한다.
5. 변경 성격에 맞는 테스트와 QA 증거를 남긴다.
6. Code review와 Infra review를 **병렬로 동시 발사**한다 (코드 축 점수 + 인프라 축 BLOCK 0건·미해결 ASK 0건 AND 결합). 인프라 축은 콘텐츠·메타 변경 시 정당한 skip.
7. 산출물 보고 후 `rp-ship`으로 커밋·PR·CI·자동 머지·배포를 진행한다.

하네스 메타 변경은 단축 경로를 허용한다.
- 대상: `docs/`·`CLAUDE.md`·`AGENTS.md`·`GEMINI.md`·스킬·`scripts/`·`.codex/`·`.agents/`·`.claude/settings.json`
- `init`, `specify`, `task`, `dev` 생략 가능 (feat 브랜치 작업 필수, `main` 직접 수정 금지)
- `docs/prd/[feature]/prd.md` 간소 PRD 필수 (`**유형:** 하네스 메타 변경` 줄 + 4섹션)
- `[4] ∥ [5]` + `[8]` 메타 QA([`docs/harness-qa.md`](./docs/harness-qa.md) "하네스 메타" 행) + `[9-코드]`(인프라 축 skip) + `rp-ship`
- 리뷰 결과는 PRD 본문에 반영, 별도 증거 파일 생성 금지

Codex-Lead Mode에서도 단계 구조를 유지한다.
- PRD update
- plan review ∥ engineering review (병렬)
- implementation
- QA / verification
- code review ∥ infra review (병렬)

리뷰 단계 진입 시 `spawn_agent` 서브에이전트 호출은 단계 자동 실행이다. 별도 사용자 확인 지점을 추가하지 않는다.

Full flow에서는 같은 모델만 사용 가능하다는 이유로 plan review와 engineering review를 합치지 않는다. 단, [`docs/harness-workflow.md`](./docs/harness-workflow.md) Lite 판별을 통과한 핫픽스는 SSOT 예외에 따라 간소 PRD + 통합 리뷰 1회(무점수 3항목)를 적용한다.

## 리뷰 산출물

진입 런타임 서브에이전트의 리뷰 결과는 **PRD 본문에 반영**한다. 별도 증거 파일(`review-claude-*.md`, `review-codex-*.md`)을 작성·저장하지 않는다.

- 리뷰 지적은 응답 텍스트로만 메인 에이전트에 전달
- 모든 심각도 지적은 PRD(또는 코드) 본문 갱신으로만 흔적을 남김 (심각도 기준: [`docs/harness-code-review.md`](./docs/harness-code-review.md) "지적 심각도")
- 회차 추적·점수표 보존·Codex 원문 저장 모두 폐기

Codex-Lead Full flow에서도 plan/eng/code/infra 네 리뷰 축은 서로 다른 관점의 판정임을 유지하되, 산출물은 PRD 또는 코드 본문 갱신 자체로 흡수된다. Lite는 SSOT 통합 리뷰 예외를 따른다.

## 리뷰 기준

사용자가 리뷰를 요청하면:
- findings를 먼저 제시하고 심각도순 정렬
- 파일 경로와 근거 포함
- 버그, 워크플로우 회귀, 누락된 게이트, 문서 간 모순을 우선 검토
- 요약은 짧게 유지

Code review는 [`docs/harness-code-review.md`](./docs/harness-code-review.md)를 따른다.
Meta 또는 PRD review는 관련 하네스 문서를 기준으로 교차 정합성을 확인한다.

Codex-Lead Mode의 리뷰 결과에는 독립성을 명시한다.
- 리뷰 단계명을 상단에 기록
- 해당 단계의 관심사만 평가
- 이전 작성 결정을 방어하지 않고 재검토
- 다음 단계 진행을 막아야 하는 finding을 명확히 표시

## 절대 규칙

아래는 예외 없이 지킨다 (하네스 자체 변경도 메타 단축 경로로만 진행 — SSOT [`docs/harness-absolute-rules.md`](./docs/harness-absolute-rules.md)).

- 동작 변경은 문서 우선
- QA·code review·infra review는 생략 불가 (인프라 축 정당한 skip 제외)
- 모든 심각도 finding은 다음 단계 전 반영 (PRD/코드 본문에 흡수). 단 [9] 재시도 한도 소진 회차의 Low 는 미처리 후 진행, 산출물 보고에 표로 기록 (심각도 기준: [`docs/harness-code-review.md`](./docs/harness-code-review.md) "지적 심각도")
- 리뷰 결과는 별도 증거 파일이 아닌 PRD 본문 자체에 반영
- 테스트 통과를 QA 대체로 기록하지 않음
- 실제 수행하지 않은 CI, PR, deploy, ship 단계를 완료로 기록하지 않음
- `main` 직접 수정 금지 · 수동 `git`/`gh`로 `rp-ship` 우회 금지
- `gh pr merge` 직접 호출 금지 — 머지는 `scripts/ship-guard.py merge` 만 실행 (`--auto`/`--admin`/`--no-verify`·`gh api` 머지·셸 래핑 전면 금지)
- github.com 저장소만 머지 — 그 외 호스트는 사용자가 요청해도 머지 금지, "머지할까요?" 질문도 금지 (PR URL 보고 후 종료)
- 커밋·푸시 직전 민감 정보 확인 필수 (`rp-ship` "민감 정보 확인")
- 인프라 재기동(colima·k3s·노드 reboot 등) 무허가 실행 금지
- auto-memory 시스템 사용 금지
- 민감 정보 기재 및 하네스 문서 내 서브레포 내부 파일 직접 링크 금지
- DB `DROP`·`DELETE FROM`·`TRUNCATE` 실행 금지 → [`docs/harness-absolute-rules.md`](./docs/harness-absolute-rules.md) §DB 파괴적 작업 금지

## 응답 언어

한국어 기반으로 답변한다. 기술 용어·코드·고유명사는 원어 유지.

## 질문 절차

[`CLAUDE.md`](./CLAUDE.md) "Interaction" 을 따른다 — **추론 우선**(유추 가능 항목은 가정 명시, 유추 불가 결정만 질문, 최소 개수 없음), 1개씩 대화형, 객관식 4개 + 추천 점수(**0.1점 단위**, 임계값 이상 단독 1위면 **자동 선택** + 1줄 통지 + PRD `자동 선택(점수):` 표기; 임계값 미달이면 근거 추가 수집 후 **재채점**해 재채점 임계값 이상이면 자동 선택; 사용자 요청 상충 선택지는 감점·`⚠ 요청 상충` 표기·자동 선택 제외 — 수치는 CLAUDE.md SSOT), **추천 점수 내림차순 정렬(★ 추천이 1번, 요청 상충 예외는 CLAUDE.md)**, 주관식은 마지막 번호.

## 문서 스타일

하네스 문서 수정 시:
- 간결하고 실행 가능한 문장 사용
- 표와 짧은 리스트 우선
- 파일당 500줄 이하 유지
- 책임 단위로 분리
- 민감 정보, 개인 식별 정보, 실제 시크릿 금지

## 기본 판단

사용자가 "Codex도 이 레포를 쓸 수 있나"라고 묻는 경우:
- 메인 런타임 선택 시점에 작성 모드 결정 (Claude Code → Claude-Lead / Codex CLI → Codex-Lead / Antigravity → Antigravity-Lead)
- 세 런타임 모두 동일 12단계 워크플로우·동일 게이트·동일 SSOT 규칙 적용
- 차이는 채점 서브에이전트 종류뿐 — 세 런타임 모두 외부 추가 리뷰 없음

사용자가 Claude 없이 Codex로 진행하라고 하면:
- Codex가 변경 작성, Codex 서브에이전트가 plan / engineering / code / infra 네 관점으로 분리 채점
- 메인 셀프 채점 절대 금지 — 모든 채점은 `spawn_agent` 서브에이전트가 수행
- 재시도 [4]·[5] 최대 3회(축별 독립) / [9] 최대 5회(코드+인프라 공통, 사이클 단위), 한도 미달 시 사용자 결정 요청
