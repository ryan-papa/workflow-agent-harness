# Harness: 산출물 보고 + 배포

본 문서는 **정책·이유** SSOT. 실행 절차(커밋·PR·CI·머지·README 확인·머지 후 검증)는 [`skills/rp-ship.md`](skills/rp-ship.md) SSOT.

## 산출물 보고 → 자동 ship

QA + 코드리뷰 + 인프라 리뷰(또는 콘텐츠 검수) 통과 후 사용자에게 결과를 보고한다.

**보고 포맷:**
- QA 결과 요약 (통과/실패 항목)
- 코드리뷰 점수 (7항목 또는 빌드 검증)
- 인프라 리뷰 판정 (BLOCK / ASK / WARN 건수, 미실행 시 `N/A` + 사유)
- 리뷰 지적 처리 표 — 심각도 · 위치 · 처리(반영 / 미처리: 한도 소진 회차 Low) ([`harness-code-review.md`](harness-code-review.md) "지적 심각도")
- 변경 파일 목록 + 줄 수 변화
- "산출물 보고 완료, 커밋→PR→자동 머지 절차를 진행합니다" 안내

산출물 보고 후 `rp-ship`이 자동 시작된다. 기본 경로에는 사용자 승인 대기가 없고, 자동 머지는 SSOT 가드 통과 시에만 수행한다.

## 커밋 → PR → 배포 (실행 절차)

→ [`skills/rp-ship.md`](skills/rp-ship.md) "절차" 섹션 SSOT (PR base 결정, 자동 머지 가드 3종 AND, 비상 탈출구 포함)

## CI 정책

| 규칙 | 내용 |
|------|------|
| 컨플릭트 | 가드가 `CONFLICT` 로 차단하면 작업자가 `git merge origin/<base>` 로 해소(안전 충돌만, 불확실 시 중단+보고), 사이클당 1회. 상세: [`skills/rp-ship.md`](skills/rp-ship.md) "컨플릭트 자동 해소" |
| CI 없음 (`.github/workflows/` 0건) | 가드 (a) **통과로 취급** — 사용자 질문·통지 없이 base·MERGEABLE 가드 통과 시 자동 머지 |
| **동일 브랜치 재작업** | 기존 PR이 MERGED/CLOSED면 **신규 PR 생성** (OPEN PR만 재사용) |
| **⛔ 머지는 가드 스크립트만 실행** | 에이전트는 `gh pr merge` 를 직접 호출하지 않는다. `scripts/ship-guard.py merge` 가 판정 통과 직후 머지한다. 위반 시 즉시 revert + 배포 취소 + 회고 노트 의무 |
| **⛔ github.com 전용 머지** | 그 외 호스트는 어떤 경우에도 머지하지 않는다(사용자 요청·확인 질문 포함 금지). PR URL 보고 후 종료 |
| 민감 정보 확인 | 커밋 직전·매 푸시 직전, PR 본문 파일은 `gh pr create`·`gh pr edit` 직전에 에이전트가 직접 확인. 발견 시 중단. 상세: [`skills/rp-ship.md`](skills/rp-ship.md) "민감 정보 확인" |
| **⛔ `gh pr merge --auto` 전면 금지** | 단독·옵션 조합 무관. `Free plan` + `private repo` 등 branch protection 인프라 결손 환경에서 즉시 머지 fallback → 가드 무력화. SSOT 가 유일한 가드 |

> ⛔ CI 통과 전 머지 금지 · `gh pr merge` 직접 호출 금지 · github.com 전용 · `--admin`/`--no-verify`/`--auto` 우회 금지 · 자동 머지 가드 3종 AND · PR base 자동 감지(fail-closed) · 위반 시 즉시 revert + 회고 의무 → 본문은 [`harness-absolute-rules.md`](harness-absolute-rules.md) SSOT 참조

## 푸시 전 README 확인 (정책)

push 전에 README.md 가 이번 변경과 어긋나지 않는지 확인하고, 어긋나면 수정한 뒤 push 한다. 채점·재시도 횟수는 두지 않는다.

→ 실행 절차: [`skills/rp-ship.md`](skills/rp-ship.md) "README 확인" SSOT

## PR 생성 시 PRD 요약 본문 포함 (정책)

`gh pr create` 시 본문에 PRD 요약을 처음부터 임베드한다. PRD 디렉토리는 그대로 base 에 머지 (별도 정리 commit 금지 — CI 재실행 비용 차단). Full PRD·간소 PRD(메타·Lite) 모두 적용.

| 단계 | 내용 |
|------|------|
| 요약 임베드 | Full = `## 문제·맥락` + `## 기능 요구사항` / 간소 = `## 변경 이유` + `## 영향 파일` + `## 검증` → PR 생성 시 본문 `<details>` 블록 |
| 롤백 전략 추출 제외 (의도) | 간소 PRD의 `## 롤백 전략`은 **운영자 내부 자료**로 PR 본문 미포함. PRD 원본(`docs/prd/[feature]/prd.md`)에는 4섹션 모두 보존 — `rp-ship.md` "PR base 자동 감지" 메타 분기 선검사 시 4섹션 검증 |
| 인프라 리뷰 노트 | 인프라 축 실행 시 별도 섹션 추가 — 판정 요약·자문 지적·인프라 선행 작업. **식별 정보 일반화 의무** (SSOT: [`harness-infra-review.md`](harness-infra-review.md)) |
| 추출 누락 | PR 생성 차단 |
| 최초 PR 독립 리뷰 | 신규 PR 생성 시에만 [`skills/rp-pr-review.md`](skills/rp-pr-review.md) 1회 (`연동` 표식 전달) — **출력만**, 게이트·머지 무영향. 머지는 리뷰 결과를 기다리지 않는다 (재사용 PR 미호출). Medium 이상만 출력·후속 PR 대상, Low 는 건수만 |
| 사후 정리 | 없음 — PRD 디렉토리 영구 보존 (추적성 향상) |

→ 실행 절차: [`skills/rp-ship.md`](skills/rp-ship.md) "PR 생성" SSOT
→ 절대 규칙: [`harness-absolute-rules.md`](harness-absolute-rules.md) "PR 생성 시 PRD 요약 본문 포함 필수"

## 머지 후 정책

- 배포 완료 메시지 직후 `/rp-retro` 자동 진입 **금지** ([`harness-absolute-rules.md`](harness-absolute-rules.md): 회고는 사용자 명령 시에만)
- 배포 완료 시 라이브 URL 사용자에게 전달

→ 실행 절차: [`skills/rp-ship.md`](skills/rp-ship.md) "머지 후 검증" SSOT

## 최종 산출물

| 항목 | 기준 |
|------|------|
| 코드 | 실행 가능, 테스트 통과 |
| README | 간결 명료, 링크 참조 방식, **구조 변경 시 동기화 필수** |
| PRD | 열린 질문 업데이트 |

→ 스킬 상세: [`skills/rp-ship.md`](skills/rp-ship.md)
