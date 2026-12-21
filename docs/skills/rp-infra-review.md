---
description: '[9-인프라] 인프라 리뷰. 코드 리뷰와 병렬 실행. BLOCK/ASK/WARN 무점수 판정, 정적 분석 전용'
argument-hint: '[대상 PR·브랜치]'
---

# rp-infra-review

인프라 관점 리뷰. [9] 단계에서 **코드 리뷰와 병렬로 실행**되는 두 번째 축. **메인 셀프 판정 절대 금지** — 해당 런타임 서브에이전트가 인프라 관점으로 판정.

## 작성 모드

| 모드 | 판정 주체 | 외부 추가 리뷰 |
|------|---------|-------------|
| Claude-Lead (Claude Code) | Claude Agent 툴 서브에이전트 | **없음** — 타 런타임 호출 금지 |
| Codex-Lead (Codex CLI) | Codex `spawn_agent` 서브에이전트 | **없음** — 타 런타임 호출 금지 |
| Antigravity-Lead (Antigravity) | Antigravity `invoke_subagent` (`TypeName: "self"`) | **없음** — 타 런타임 호출 금지 |

**런타임 = 리뷰어.** SSOT: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "작성 모드 및 리뷰 매트릭스".

## 트리거

- [9] 진입 시 `rp-code-review` 와 **동시 발사** (기본)
- `/rp-infra-review` 명령 (단독 실행)

## 발사 조건

| 대상 | 처리 |
|------|------|
| 코드 프로젝트 | **항상 발사** |
| 5영역 전부 무해당 | `인프라 리뷰 N/A: 해당 변경 없음` 1줄 반환 후 즉시 종료 |
| 콘텐츠 프로젝트 · 하네스 메타 변경 | 발사 skip (`rp-ship` 이수 확인에서 정당한 skip = 이수) |
| Lite 트랙 | 필수 유지 |

**우선순위**: 조건이 겹치면 skip 이 우선이다. 콘텐츠 프로젝트의 Lite 는 발사 skip, 코드 프로젝트 Lite 는 필수 유지. 하네스 메타 변경은 Lite 대상이 아니다.

## ⛔ 실행 주체 · 접근 제약

- 서브에이전트 필수 (Claude-Lead=Agent 툴 `subagent_type=general-purpose` / Codex-Lead=`spawn_agent` / Antigravity-Lead=`invoke_subagent` `TypeName: "self"`)
- **⛔ 실인프라 접근 전면 금지** — 정적 분석 전용. DB·Redis·k8s·브로커 조회·접속, MCP DB 도구, `kubectl`·`redis-cli`·`mysql` 실행 금지. 위반 시 결과 폐기 + 재발사(카운트 미소비), **재발사 상한 2회** 후 중단 + 사용자 보고
- **서브에이전트 프롬프트** 5 필수 항목 (a)~(e) → SSOT: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "[리뷰 단계 서브에이전트 필수]" 절. 본 단계 적용값: (a) 리뷰 대상 diff·브랜치·파일 경로 (b) **5영역 무점수 BLOCK/ASK/WARN 판정** (c)·(d)·(e) SSOT 그대로 + 실인프라 접근 금지 — 출력 마지막 줄 `목표 정합:`
- **결과 처리**: 별도 파일 저장 없음. 판정은 인-메모리로 메인이 수신 후 코드 수정·PR 본문 노트에 반영
- **⛔ 인가 판정 금지**: 특정 변경의 인가·노출 설정(메시 정책·게이트웨이 허용목록·라우트) **실효성 판정은 코드 축 5a 관할**. 본 축은 배포 전략 관점만 본다. **런타임 실효성(트래픽 실차단)은 어느 축도 검증하지 않는다.** 하네스 문서의 기술 서술 검수는 본 축 관할 유지. 관할 경계 SSOT → [`../harness-infra-review.md`](../harness-infra-review.md) "관할 경계"

## 판정 등급

| 등급 | 절차 영향 |
|------|----------|
| **BLOCK** | [9] 미통과 — Dev Agent 수정 후 재실행 |
| **ASK** | 진행 중단 + 사용자 결정 (강행/수정/분할) |
| **WARN** | 절차 무영향 — PR 본문 노트로만 전달 |

**점수제 아님.** 통과 조건은 `BLOCK 0건 AND 미해결 ASK 0건`.

부여 조건·제외·인용 의무·해제 경로 상세 → [`../harness-infra-review.md`](../harness-infra-review.md).

## 검사 5영역 (요약)

| # | 영역 | 대표 항목 |
|:-:|------|----------|
| 1 | SQL 품질 | 방언 정합 / 실행계획 추정 / 타입·정밀도 / 쓰기 패턴·DDL |
| 2 | Redis | 전체 키 순회(BLOCK) / 값 크기 1MB·2MB / TTL·상한 |
| 3 | 비동기·스레드 점유 | 중첩·루프 내 `runBlocking`(BLOCK) / 단일 blocking·타임아웃 부재 |
| 4 | 직렬화 호환 | 파괴적 스키마 변경(BLOCK) / 안전한 추가 |
| 5 | 배포·pub/sub | 전략 판별 → 구·신 동시 존재 영향 + 선행 인프라 작업 |

→ 상세: [`../harness-infra-review.md`](../harness-infra-review.md)

## 재시도 · 카운트

- [9] 카운터는 **코드 축과 공통 5회**, **사이클 단위** 소비 (한 사이클에서 어느 축이든 1개 이상 재실행하면 1회)
- ASK 발생 자체는 **미소비**. ASK 후 코드 수정하여 재실행하면 그 사이클이 1회 소비
- 조건부 재검증(코드 축 수정이 인프라 영역을 건드려 재실행)은 **소비 없음**, 같은 사이클 내 연쇄 재검증 금지. 리뷰 통과 후 동작·결정 변경 → SSOT [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "리뷰 지적 반영 검증".
- 재리뷰 범위 → SSOT [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "재리뷰 범위".
- 기술 실패 재호출은 별도 카운트 — SSOT [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "재시도 한도"

## 지적 후처리

| 구분 | 처리 |
|------|------|
| BLOCK + 코드 등가 치환 WARN | Dev Agent 자동 수정 |
| 런타임 동작·소요 시간을 바꾸는 WARN (배치 크기·슬립·TTL) | **자동 수정 금지** — 권고값·근거만 제시 |
| 인프라 의존 WARN (인덱스·파티셔닝·토픽 설정) | PR 본문 "인프라 선행 작업"으로 분리 |

## 완료 조건

- BLOCK 0건 + **미해결 ASK 0건**(사용자 결정이 내려진 ASK 는 강행·수정·분할 무관하게 해결로 간주) → 코드 축 통과와 AND 결합해 [10] 진입
- "인프라 리뷰 노트" **내용 확정** — PR 본문 삽입은 [11] `rp-ship` PR 생성 단계가 수행 (판정 요약·자문 지적·선행 작업 — PRD "운영 계획" 선행 외부 작업과 대조해 누락분 표기 — Full PRD 한정, 섹션 없으면 대조 생략). 식별 정보 일반화 의무
- 프로젝트별 임계값 조정이 필요하면 해당 프로젝트 `CLAUDE.md` 의 `## 인프라 리뷰 임계값` 섹션에 수치 4종만 기재 (BLOCK 조건 오버라이드 금지)

## ▶ 자동 전환

코드 축과 **양축 통과** 시 `✓ [9] 코드리뷰 + 인프라 리뷰 통과 (<작성 모드>)` 출력 후 **산출물 보고[10] 자동 진입**.

→ 판정 기준 상세: [`../harness-infra-review.md`](../harness-infra-review.md)
→ 코드 축: [`rp-code-review.md`](rp-code-review.md)
