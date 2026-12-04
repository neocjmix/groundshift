# GroundShift 실행 계획 · 스마트폰 영상 한 편에서 장소 아틀라스까지

**새 Codex 세션은 여기서 시작한다.** 결정할 것은 네 가지다. 일반인이 평소처럼 찍은 영상으로 어떤 상품을 만들 수 있는가? 다른 기여자가 같은 장소를 올리면 어디까지 한 좌표계에서 개선되는가? 그 품질에 필요한 원가와 사람 시간은 얼마인가? 어느 조건에서 서로 다른 월드를 전환하는 편이 나은가? 최종 결과는 제품별 선택표와 그 결정을 재현하는 작은 에셋이다.

기준일은 2026-12-04. 기준 구현은 [센강 운영 이력 c8199d0](https://github.com/neocjmix/groundshift/tree/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca). 이 계획의 브랜치는 `docs/atlas-execution-plan`이다. 기본 브랜치만 받으면 센강 도구나 이 문서가 보이지 않을 수 있다. 기존 프로젝트에 있는 [운영 기록](../SEINE_FULL_ROUTE.md)과 [실제 실행 파이프라인](../PIPELINE.md)을 먼저 살린다.

## 첫 명령

빈 환경에서는 아래처럼 받는다. 기존 체크아웃이 있으면 같은 원격 브랜치를 fetch한 뒤 별도 worktree를 만든다. 데이터가 기존 worktree에만 있으면 경로를 읽기 전용으로 연결한다. 저장소를 다시 받는다고 촬영 원본·모델 캐시까지 생기지는 않는다.

```bash
git clone --branch docs/atlas-execution-plan --single-branch https://github.com/neocjmix/groundshift.git groundshift-atlas
cd groundshift-atlas
git switch -c experiment/atlas-local-run
git rev-parse HEAD
python3 docs/atlas-campaign/verify_handoff.py --list
```

1. [설치와 첫 Blender 씬](SETUP-AND-FIRST-MESH.md)을 따라 실행 환경과 비용 상한을 고정한다. DCC에서 파일이 열리는지 확인한 다음 **실제 영상 → 편집 가능한 .blend**를 가장 먼저 시도한다.
2. [작업 순서와 재개 방법](IMPLEMENTATION-QUEUE.md)에 따라 얇은 runner와 데이터·측정 계약을 먼저 구현한다. 허용된 로컬 자료만 선택하고, 입력이 없는 비교는 이유를 남긴 뒤 다음 작업으로 간다.
3. [캠페인과 가설](00-CAMPAIGN-PLAN.md) → [방법별 실행서](01-RUNBOOK.md) → [판정 규칙](02-DECISION-RULES.md) 순으로 읽는다. [다중 세션](03-MULTI-SESSION.md), [공통 지도와 원경의 소유권](ATLAS-FEASIBILITY.md), [익선동 로컬 실험](reference/05a-ikseon-local-pilot.md)을 해당 셀과 함께 연다. 기계 판독용 [DAG·예산·임계값](campaign.json)과 [셀 목록](trial-matrix.csv)을 실행 장부로 쓴다.
4. 캠페인은 수일 작업을 전제로 한다. 모든 조합을 재학습하는 대신 동일 원본·split·설정의 중간 산출물을 재사용한다. **13단계, 89개 비교 셀**은 사전등록된 후보 수다. 모든 셀을 실행했거나 모든 조건에서 최선의 방법을 알아냈다는 뜻은 아니다. 실제 현장 승패는 마지막 잠금 평가에서만 결정한다.

## 판단 단위

| 제품 | 최종 질문 | 결론을 내릴 근거 |
|---|---|---|
| 사진 같은 거리 / 시점 이동 | 같은 경로·옆 시점에서 어디까지 자연스러운가? | 보류 카메라의 외관·가시 범위·ghost·경계, 장치 성능 |
| 편집할 수 있는 도시 메시 / blockout | 창문 한 칸·난간·계단을 따로 선택·수정할 수 있는가? | 독립 객체·prototype/instance·기하 근거, DCC 재임포트·실제 수정 시간 |
| 충돌체 / 시뮬레이션 | 막힌 곳과 통과할 곳이 맞고 크기가 미터 단위로 맞는가? | 독립 실측·스캔, 통과/차단 probe, 미관측 표시 |
| 하이브리드 / VFX | 원 영상 카메라와 정합된 씬에 물체를 추가할 수 있는가? | 잠근 카메라 렌더·occlusion·pose 변환·scale, 교차 타일 연속성 |

**플랫폼의 기본 입력은 기여자의 촬영 원본이다.** 첫 제품은 촬영 앱 설치나 사전 스캔 기술을 요구하지 않는다. 스마트폰 일반 동영상 한 편으로 시작해 나오는 결과와 빈 범위를 본인에게 준다. 360 사진·360 영상·다른 날짜·가까운 시점을 추가할 수 있다. 완성된 스플랫 업로드는 초기 가입 경로에서 제외하고 비교 또는 향후 별도 수입 기능으로 다룬다. 방문객은 장소·시점 탐색, 바뀐 곳·깨진 곳 표시, 다음 촬영 위치 제안에 참여할 수 있다. 지불 의사·인센티브는 기술 품질과 별도로 검증한다. [제품 인수와 운영 경제](ATLAS-FEASIBILITY.md)

## 구현자가 찾을 문서

| 지금 필요한 결정 | 문서 |
|---|---|
| 코드·기존 결과·연구 후보를 어디까지 믿을지 | [00 요약](reference/00-executive-summary.md), [01 연구 및 기술 비교](reference/01-research-report.md), [07 근거·라이선스](reference/07-sources-evidence.md), [추가 사례·법률·융합 근거](FIELD-EVIDENCE.md) |
| CV, 에이전트, GS, procedural, 여러 방법의 결합, 직접 splat 생성 중 무엇을 구현할지 | [02 아키텍처 결정](reference/02-architecture-decision-record.md), [03 시스템 설계와 Mermaid](reference/03-system-architecture.md) |
| 20개 처리 단계의 입출력·좌표·권한·관측과 추론·도구 호출을 어떻게 맞출지 | [04 데이터 및 도구 계약](reference/04-pipeline-data-contracts.md) |
| 어떤 오류를 어떤 기준과 비용으로 판정할지 | [05 평가·객체/10m/100m/1km 원가 모델](reference/05-evaluation-poc.md), [제품 승격과 최종 파일](02-DECISION-RULES.md) |
| 선행 작업, 분량, 실행 가능한 다음 작업은 무엇인지 | [06 장기 개발 순서](reference/06-implementation-roadmap.md), [이번 수일간의 실행 티켓](IMPLEMENTATION-QUEUE.md), [새 세션용 지시문](CODEX_PROMPT.md) |

## 운영 범위와 종료

유료 호출·클라우드 GPU·대규모 신규 학습·실서비스 배포는 이번 캠페인 예산 밖이다. 기존 876개 파노라마/55창 작업을 재개하지 않는다. 256m는 기존 결과·공통 좌표·재사용 원가 평가가 기본이다. 종로 익선동 거리뷰 원본과 모든 파생물은 사용자가 지정한 로컬 전용으로 격리한다. 코드는 공개 가능한 합성 자료로도 검증할 수 있게 만든다. `X12`는 성공한 실험뿐 아니라 실패·미실행을 모두 정산하는 단계다. 최종적으로 사진·영상만 올리는 일반인에게 제시할 약속, 실제 달성한 품질과 비용, 적용 가능한 범위, 다음 입력 하나가 바꿀 수 있는 결정을 한국어로 제출한다.
