---
description: 기존 프로젝트 기능 수정·추가. Lite 판별 후 Full amend 또는 핫픽스 경량 트랙 실행
argument-hint: '[프로젝트명] [기능 수정·추가 설명]'
---

# rp-amend

**기존 프로젝트**의 기능 **수정·추가** 진입 스킬.
신규 프로젝트 초기화(`rp-init`)를 스킵하고 Lite 판별 후 Full amend 또는 핫픽스 경량 트랙으로 분기한다.

## 트리거

- 기존 `repositories/[project]/`에 기능 수정·추가 요청
- `/rp-amend` 명령
- 사용자가 "수정", "추가", "고쳐", "바꿔" 등 기존 기능 변경 의도 표현

## 적용 대상

| 적용 | 비적용 |
|------|-------|
| 기능 수정(동작 변경) | 신규 프로젝트 생성(→ `rp-workflow`) |
| 기능 추가·삭제(기존 도메인 내) | 하네스 메타 변경(→ `rp-workflow` 메타 단축 경로) |
| 핫픽스·단일 버그 픽스(→ Lite 트랙 분기) | |

## 플로우

기본은 [`rp-workflow.md`](rp-workflow.md) "플로우" 표 (12단계 SSOT)와 동일. **rp-amend 의 차이점만 명시:**

| 순서 | 차이 |
|:---:|------|
| 1 | `rp-init` **스킵** (프로젝트 이미 존재) |
| 2 | Full amend는 `/rp-specify` 를 **기능 단위**로 5단계 항목 전체 확정(추론 우선). Lite는 [`../harness-workflow.md`](../harness-workflow.md) Lite 질문 규칙 적용 |
| 3 | Full amend는 `/rp-prd` **Full PRD** 사용. Lite는 `/rp-prd` **간소 PRD**(4섹션, 유형 줄 미기재) 사용 |
| 4·5 | Full amend는 rp-workflow 분리 리뷰를 **병렬 동시 발사**로 적용. Lite는 **통합 리뷰 1회** — 아래 "Lite 통합 리뷰" |
| 6 | Full amend는 `/rp-task` 로 기능 변경분만 분해. Lite는 태스크 분해 생략 |
| 7 | Full amend는 `/rp-dev` 로 feat 브랜치 구현. Lite는 단일 태스크 구현 |
| 8·9·10·11·12 | rp-workflow 와 동일. [9]는 **코드∥인프라 2축 병렬**(Lite 포함 필수 유지) |

## 절차

1. 진입 시 프로젝트명 확인(`repositories/[project]/` 존재 여부 검증)
2. 존재하지 않으면 `/rp-workflow`로 리다이렉트 안내
3. 존재하면 [`../harness-workflow.md`](../harness-workflow.md) Lite 판별 먼저 수행
4. Lite 판별 통과 시 Lite track으로 라우팅, 실패 시 `/rp-specify`부터 Full amend 순차 실행
5. 이후 단계는 각 스킬 파일 절차에 따름

## Lite 통합 리뷰

규격 SSOT: [`../harness-workflow.md`](../harness-workflow.md) "Lite 통합 리뷰".

1. 간소 PRD 작성 후 서브에이전트 1개 발사 (메인 셀프 판정 금지). 프롬프트 5 필수 항목은 SSOT [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "[리뷰 단계 서브에이전트 필수]" — (a) 간소 PRD 경로 + 영향 파일 (b) 3항목(① Lite 판별 기준 충족 ② 수정 방향이 원인에 부합 ③ 검증 방법 충분) 무점수 통과/차단
2. 3항목 모두 통과 → 단일 태스크 구현으로 진행
3. ① 차단 → 즉시 Full amend 로 전환(`/rp-specify` 부터)
4. ②·③ 차단 → 간소 PRD 수정 후 새 서브에이전트로 1회 재실행. 재차단이면 Full amend 로 전환

## 상태 메시지·토큰

[`rp-workflow.md`](rp-workflow.md) "상태 메시지" 와 동일 (단계 토큰 1줄 포함).

## 자동 전환

각 단계 완료 시 다음 스킬로 자동 진입. 산출물 보고 후 `rp-ship`이 기본 경로로 이어지고 자동 머지 가드 실패 시에만 중단·보고한다.

## ⛔ 절대 규칙

- Full amend는 `rp-init` 스킵해도 **기능 단위 `rp-specify` 생략 불가**
- Full amend는 간소 PRD 아님 — Full PRD 필수. Lite는 간소 PRD([`../harness-prd.md`](../harness-prd.md) "간소 PRD")
- QA·코드리뷰·인프라리뷰 **생략 불가** (워크플로우와 동일). 회고는 **사용자 명시 명령(`/rp-retro`) 시에만 실행** — 자동 진입 없음 (SSOT: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) "단축 경로·예외")
- `main` 직접 수정 금지, feat 브랜치 필수
- `rp-ship` 스킬 경유 필수

→ 전체 플로우: [`../harness-workflow.md`](../harness-workflow.md)
→ 오케스트레이터: [`rp-workflow.md`](rp-workflow.md)
