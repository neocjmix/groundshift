# 판정·예산·자율 실행 계약

## 1. 승자를 정하는 순서

**한 행의 의사결정 단위**는 `제품 × 보유자료 재사용/새 촬영 × 현장 유형 × 운영 예산 × 권리 등급`이다. 형식은 M/P/V/실제 혼합, 결과는 순수 GS·편집 mesh·collision·VFX/hybrid를 함께 명시한다. 같은 장면에서 한 입력은 정확하고 다른 입력은 넓게 보일 수 있으므로 전체 효과를 단일 PSNR나 평균 점수로 정렬하지 않는다.

1. X00에 명세 버전, 제품, 필수 수치, 마스크, 현장 예산, 제약 우선순위, 데이터별 증거 수준을 동결한다. 정확도/편집성/외관/비용의 단위를 유지한다. 한 후보에만 제공한 pose나 추가 촬영은 다른 정보 트랙에 기록한다.
2. **hard gate**를 먼저 적용한다. test 노출, 단위/좌표 미확인, 불법 인덱스, 검증된 자유공간의 false block, 출처 불명 등을 해당 제품의 판정에 반영한다. 권리 미확인은 상품 출시에만 적용하고 허용된 벤치마크 평가 결과는 별도 열로 둔다. 누락은 숫자 0이 아니라 `null+reason`이다.
3. dev에서 한 제품당 최종 후보를 **최대 두 개와 incumbent**로 동결한다. 품질이 더 좋고 비용·검수·지원 면적이 어느 축에서도 실질적으로 나쁘지 않은 후보를 남긴다. 현장 유형별 채택이 다르면 촬영 전에 관측 가능한 특성(편측/양측, 목표물 두께·거리, 반사 등)으로 선택 규칙을 작성한다. test 결과를 보고 유리한 구간만 사후 선택하지 않는다.
4. 공통 holdout에 최종 모델과 기준선을 같은 scorer로 한 번 평가한다. 촬영 coverage가 좁아 점수가 높아지는 것을 방지하려고 **모두 보이는 곳의 오차**와 **사전 정의한 전체 구간 중 복원·지지된 면적 및 미지 비율**을 같은 행에 넣는다. 실패·시간 초과·등록 실패도 처음 지정한 구간과 원가 분모에 포함한다.
5. 상충하면 Pareto 후보를 보존한다. 동등권 안에서는 실제 촬영 분 → 실제 수정 분 → 총원가 → 파이프라인 수 순으로 tie-break할 수 있다(외관 전용 납품은 먼저 목표 장치 예산 충족). 운영 한도별 결과를 따로 낸다. tie-break에 필요한 사람 시간이 없으면 “자동 측정 선두 / 운영 결정 미확정”으로 반환한다.

## 2. 지표와 분모

수치는 이미 알려진 성능이 아니라 **사전등록할 초기 기준**이다. 입력/장치 사양이 달라 환산이 불가능한 값은 raw unit과 근거를 남긴다. dev에서 기준을 바꾸면 이전 값·변경 이유를 남기고 protocol 버전을 올린다.

| 항목 | 평가 방법 | 기본 gate 또는 비교 방법 |
|---|---|---|
| 촬영·포즈 | 처리 전 지정한 물리 중심 전체가 분모. registration 성공률, static feature reprojection, 물체당 독립 위치/삼각측량각 분포. 재방문·시간창 guard. | 등록률 ≥90%, 768px 기준 중앙 잔차 ≤1.5px/p95 ≤3px. 초기 angle ≥2°, 1°/3° 민감도. 동위치 회전은 깊이 기선에서 제외. |
| 외관 GS | 고정 색 공간·exposure·FOV·pose·split에서 공통 ROI의 PSNR/LPIPS, ROI alpha/silhouette, 전체 정적 coverage, 보류한 연속 궤적의 flicker·floaters. LPIPS와 PSNR를 계산할 참조가 없으면 수치화하지 않는다. | 같은 품질로 빠른 후보 선택 시 incumbent 대비 ROI PSNR ≥−0.5dB, LPIPS 악화 ≤.02, silhouette IoU 하락 ≤.02, 알려진 결손 추가 오채움 0. 장치별 size/load/RSS/FPS와 해상도·SH·splat 수 표기. |
| 편집 메시 | held-out 수동 object mask/independent GT에서 silhouette IoU, thin edge F1(예: 2px@768), object count·identity, 금지 관통·topology. | 가시 지원 ≥70%, IoU ≥.80, thin F1 ≥.75, Stage 2 instance precision/recall 각각 ≥.90, 금지 관통/중복 owner 0. 개구의 오류를 분리한다. |
| 구조·collision | GT scan 가시 subset에 면적 표본, 양방향 coverage/F1, point-to-mesh p50/p95·normal. 별도 보류 기준 길이와 독립 free-space/occupied probe. | 외벽 F1@5cm ≥.80, p95 ≤5cm, scale 오차 ≤2%, object base ≤10cm. 지정한 통과/차단 probe의 false block·occupied miss 0. scan 없는 구간은 상대 평가 가능, metric collision 결론은 `INSUFFICIENT`. |
| 경계/전역 | 공유 vertex·edge/normal, 중복 instance, 반대편 타일의 관측에 투영, loop/control drift. | seam p95 ≤3cm 또는 비미터 트랙 ≤.02×인접 물리중심 step 중앙값, normal p95 ≤10°, 중복 owner 0. 두 단위를 한 통계에 넣지 않는다. |
| 편집 시간 | 동일 도구와 작업, 예열 후 순서 무작위/교대, 가능하면 방법 이름 가림. 창 하나 이동·실제 결손 보존·난간 일부 제거·재import해 camera render 확인. | 초시계 active 분·성공·중단 기록. 10m당 30분 cap 초과는 censored failure. 1인 검수면 single-rater, 없으면 `NOT_MEASURED`. Codex 활동 시간을 인간 편집 시간으로 대입하지 않는다. |
| hybrid/VFX | 동일 카메라를 DCC에 재import해 원래 이미지에 overlay, 구조 ID·좌표·외관 revision·편집 후 잔상/이중면 확인. | 선택한 외관·편집 gate를 함께 충족. GS와 mesh 객체 연결이 없는 편집은 `mesh_only_edit`를 명시하고 동기화된 hybrid 편집 승인을 보류. |

**증거 등급.** `T0` 합성/계약 검사, `T1` 같은 방법·같은 pose 계보의 내부 진단/과거 노출된 warm 결과, `T2` 격리된 실제 보류 RGB/물리 위치·운영 검수, `T3` 독립 scan/GCP/실측 길이·검증된 참조. 상위 등급도 해당 과제 범위에서만 유효하다. 서로 다른 원본이라도 같은 epoch/추정 포즈를 공유하면 그 상관을 기록한다. 면별 `observed/interpolated/procedural/llm_inferred/unverified`와 통계 등급은 다른 축이다.

## 3. 표본과 비교의 신뢰도

- 한 장소/촬영 회차의 구간을 paired block으로 잡는다. 한 block의 여러 카메라·타일·시드·동일 건물 객체를 수십 개의 독립 사례로 부풀리지 않는다. 가능한 경우 같은 절대/상대 기준을 적용해 block 안에서 후보−기준선의 차를 낸 뒤 block을 동일 가중으로 집계한다. 큰 한 경로에서만 타일이 많으면 도시 전체 일반화는 미확정이다.
- Stage 1 한 구조물은 작동 확인, Stage 2 두 구역·6개 객체 이상은 선별이다. Native 3자 비교는 3개 독립 paired route/block 미만에서 현장 순위를 선언하지 않는다. 3~5개면 block별 원값과 중앙/범위로 `PROVISIONAL`까지만. 일반 운영 추천 `SUPPORTED`에는 **최소 6개 독립 paired block, 서로 다른 실제 현장 ≥3, 별도 holdout·정보량·권리·해당 제품 hard gate 통과**가 필요하다. 고정 센강 006 자체에 대해서는 ‘006 한정’ 수치와 통합 성공을 보고할 수 있다.
- ≥6개면 고정 seed 42로 paired cluster bootstrap 2,000회, block 단위 중앙 차의 95% 구간과 n을 표시한다. 소표본이다. 95% 구간 전체가 해당 비열등 한계 안이고 아래 최소 개선도 지지할 때 우위로 판단한다. 표본 1~5에 점 추정이 좋은 것만으로 확정하지 않는다. 변화율의 분모가 0이거나 너무 작으면 절대 차와 대상 단위를 쓰고 비율 우위 판정은 보류한다.
- F·혼합의 공동 fit 채택은 hard gate 전부, 공통 가시 면 p95 악화 ≤5%, 오개구/통행 오류 추가 0, 그리고 **전체 지원 면적 +5%p** 또는 같은 수정과제 시간 **25% 감소** 중 한 가지를 요구한다. G/가속기 후보는 같은 외관 하한에서 준비·재시도 포함 총시간 **25% 감소**, 또는 동등 시간에서 preregister한 품질 개선으로 따로 보고한다. 둘 이상의 후보가 자료·단위·시간 등 다른 조건이면 열을 분리한다.
- 선별/조기종료는 dev만 사용한다. 동결 후 평가용 GT와 test를 열고 접근 로그와 ID hash를 남긴다. test를 보고 수정한 run은 `INVALIDATED`로 남긴 뒤 다른 독립 test가 생길 때 새 protocol로 다시 시작한다. test가 부족하면 오래 쓴 test를 재활용해 ‘독립’ 점수를 만들지 않는다.
- `SUPPORTED`는 사전 정의된 대상에서의 확인, `PROVISIONAL`은 제한 사례, `TIED`는 실질 차이 없음이 동등 범위 안에서 지지되는 경우, `INSUFFICIENT`는 불확실 구간이 넓거나 필수 증거 누락, `REJECTED`는 해당 hard gate 실패다. “유의 차이 없음”만으로 동등이라 하지 않는다.

## 4. 자원과 중단·재개 규칙

1차 기본 프로필은 추가 결제 **USD 0**, 로컬 heavy worker 1개, 신규 외부 다운로드 최대 12GiB·새 scratch 최대 48GiB, 로컬 연산 점유 총 32h다. `campaign.json` X00~12의 예약 합은 31.5h, 회복/결선 여유 0.5h다. 이는 PoC 탐색 설계값이다. 남은 예약은 다음 실험에 재배분할 수 있고, 먼저 끝난 좋은 실험을 시간을 채우려고 반복하지 않는다. 디스크·모델의 실제 요구량이 클 경우 먼저 해상도·ROI·대체 CPU baseline을 낮은 예산의 **별도 비교군**으로 등록한다. 기존 원본/캐시를 삭제해 공간을 마련하지 않는다.

- 비용 로그에 촬영/이동·decode·pose·depth·fusion·학습·렌더·export·전송·재시도·사람 수정 분을 분리한다. `현금지출`과 `로컬 시간 환산 경제원가`를 별도로 산출한다. 사람 미측정이면 총원가는 구간 추정치만 제시한다. USD 0인 로컬 모델도 latency·모델/장치·실행 사용량을 기록한다. 과거 문서의 $5.51/객체·$17.32/10m·$84.32/100m·$634.47/1km는 비교용 가정이다.
- 기하/품질 비교는 동일 장비 또는 장치별 별도 strata, cold·warm·상한 장치 시간별로 실시한다. 하나의 파일을 세 방법이 공유해도 생산 단독비와 캠페인 incremental cost를 각각 쓴다. 촬영자가 걷거나 정지하는 시간을 포함해 10m/100m와 예상 1km 에셋당 원가를 제시한다.
- 해당 경로에서 고칠 수 있는 OOM/timeout/decoder·projection 설정 오류는 원인과 변경점을 남기고 같은 셀에서 1회 재시도한다. 바뀐 해상도·input budget·model로 성공하면 새 셀이고 기존 실패는 보존한다. 대체 가능 경로와 독립 실험을 계속한다. 사람 촬영·실측·권리 계약·외부 결제는 자동 생성하지 않는다. 로컬 CPU/MPS·준비된 GPU, 접근 가능한 기존 라이선스·가중치·기존 자산만 사용한다.
- 실험 종료 상태는 `PASS / FAIL / BLOCKED / SKIPPED_GATE / OVER_BUDGET / INVALIDATED`다. `reason`은 `NO_SOURCE / NEEDS_CAPTURE / NO_INDEPENDENT_REFERENCE / RIGHTS_UNKNOWN / NO_BACKEND / TRAIN_TEST_LEAK / LOW_PARALLAX / NOT_APPLICABLE` 등으로 보완한다. phase PASS는 유효하게 설계 질문을 평가했다는 뜻이고, 방법의 성패·제품 출시 판정은 별도 필드다.
- `requiresPass`는 인프라 선행 검사, `afterTerminal`은 선행 결과를 확인할 차례일 뿐 전부 PASS여야 하는 조건이 아니다. X01 실패로 실험이 불가능하면 수정/재검증 후 더 이상 가능한 셀만 처리한다. 모든 단계에 terminal을 기록한다. X12의 물리적 출력은 항상 작성한다. 실제 X00 무결성 실패가 복구되지 않아도 입력 불량/독립 수행 가능 여부를 오류 보고서로 남긴다.
- 각 attempt는 새 폴더, 임시 출력 체크섬검사 후 atomic rename. cache key에 소스/시점/분할/모델·weights/변환/환경/seed/권한을 포함한다. 중단 후 digest와 완료 stage를 검증하고 재개한다. 역사적 campaign/watcher/trainer·public deployment, 유료 API·GPU, 전체 경로 신규 대규모 학습은 실행 범위 밖이다.

## 5. 다음 Codex가 실제로 남길 결과

`runs/<campaignId>/` 아래의 아래 이름은 다음 세션이 구현할 **출력 계약**이다. 기존 저장소의 명령이나 이 패키지에 이미 들어 있는 실행 결과로 보지 않는다.

| 산출물 | 최소 내용 및 인수 조건 |
|---|---|
| `environment.json / inventory.jsonl / sources.lock.json` | 실제 장치·가용 도구·고정 commit/model/card/가격 기준일, 원본 경로 또는 참조, source SHA·노출·권리·결측. repo가 없어도 inventory는 가능. |
| `protocol.lock.json / split.json / cases.jsonl` | 실험 전 고정한 ROI/목표·시드·각 case의 input IDs/독립 block·right/epoch·reference, dev/test guard, 각 arm 정보와 cap. 변경본은 별도 버전. |
| `progress.json / attempts.jsonl` | X00~12 및 각 planned cell의 상태·사유·시작/종료·명령·로그·revision·input/output digest·resume 지점. shell command는 실제 실행한 것만. |
| `metrics.jsonl / cost.csv / coverage.csv` | case/phase/arm/제품/공통 ROI/전체 면적/단위/시드/물리 중심·가시 분모/nValid·권리·referenceTier·실패 포함 비용·증거 URI. 자동 효과와 사람 검수 시간을 분리. |
| `assets/ / renders/ / failures/` | 가능한 각 finalist의 익명화된 sample mesh/GS·pose·증거·source notice, 원본 관측 vs render 동일 시점 비교, 다른 각도·결손·접합 실패. 원본 배포 권한 불명 시 참조와 digest. |
| `decision.csv / final-report.md / resume.md` | 과제별 winner/tie/insufficient, 실패·미실행 목록, 수치·구간·분모·장치·대안, 비용-품질 frontier, 1km 추정과 한계, 다음 실행 정확한 command와 최소 필요 자료. 로컬 결과 루트와 Git에 올릴 수 있는 비식별 요약을 구분. |

**결정표 한 행의 스키마.** `product, operatingScenario, evidenceScope, budgetMode, captureProfile, captureProtocol, reconstructionArms, packageFormat, comparator, qualityWithUnits, coverage, pairedBlocks, uncertainty, humanMinutes, coldWarmCost, gate, decisionLabel, caveat, evidenceRefs`. measured·historical·estimate·synthetic을 분리한다. `decision.csv`는 모든 제품에 한 행 이상이 있어야 하고 합성 검증만 있을 때에도 빈 파일을 내지 않는다.

**완료 예시.** 센강 P만 접근 가능하고 공개 clip에 충분한 이동이 있었다면 X02와 X04의 각기 다른 질문에는 답할 수 있다. 엄격한 독립 scale이 없으면 상대 mesh 오차까지만, 같은 도로의 native M/P/V가 없으면 어떤 카메라가 최적인지는 `INSUFFICIENT`다. 이 상태에서도 운영상 막히지 않은 F/G·cost·local export는 끝내고, 독립 촬영·검수 확보 시 정확한 재개 지점을 남긴다.

## 6. 다음 실험으로 이어지는 최소 실행 인터페이스

다음 세션은 같은 동작의 기존 CLI가 있으면 재사용한다. 없다면 연구 폴더 안에 다음 다섯 동작을 제공하는 작은 entrypoint를 만들고 실제 invocations를 `resume.md`에 기록한다.

| 동작 | 요건 |
|---|---|
| `inventory` | 경로 override로 실제 capabilities·데이터·raw 수·권리를 찾아 기록. 쓰기 전 기존 상태 hash를 확인. |
| `plan` | `trial-matrix.csv`를 case/seed와 연결하고 `cellId + case + profile + budget + split`으로 고유 키 생성. 계획·예산·우선순위 동결. |
| `run-next / resume` | runnable한 의존성 중 우선순위가 높은 셀을 실행하고 다음 셀로 이동. recoverable retry와 실패를 포함해 원자적으로 상태 기록. 중간 종료 후 재호출해도 성공한 고비용 작업을 중복 실행하지 않음. |
| `evaluate --role dev/test` | production builder와 분리된 scorer로 실행. test는 고정 후보와 잠긴 split에서만 허용. 노출·관측 부족·GT 없음과 수치적인 실패를 구분. |
| `report` | 실패/미실행 포함 planned cell과 actual run을 join. decision.csv·원가·오류 사례·최소 다음 자료를 생성. |

의존성이 모두 terminal이 된 뒤에도 새 캡처·model revision·독립 GT가 들어오면 새 `campaignId`를 부여한다. 기존 통과 조합을 incumbent로 고정한 뒤 바뀐 입력에서 파생된 셀과 그 결선만 재실행한다. 같은 봉인 test를 누적 튜닝에 쓰지 않는다. 새 결과가 기준선의 품질을 악화시키면 기존 에셋을 유지하고 어느 관측·threshold에서 결정이 달라졌는지 기록한다.

### X12 아틀라스·마켓 관점의 인수 조건

기존 실험의 입력·정합 로그·export를 재사용해 한 장소의 전후 상황을 `final-report.md`에 남긴다. 결제나 사이트 구현은 이 실험의 선행 조건이 아니다.

1. **기여를 하나씩 추가한다.** 장소 ID와 A 단독 버전을 고정한다. 출처가 독립인 B(영상 또는 기존 GS)를 추가해 A+B 후보를 만들고 같은 보류 시점·ROI에서 비교한다. 같은 자료를 재등록한 경우에는 중복임을 표시한다. 실제 독립 촬영자임을 확인할 수 없으면 '서로 다른 촬영 세션'으로만 기록한다. 단순 분할이나 합성은 흐름 검증에 한정한다.
2. **무엇을 얻고 무엇이 들었는지 기록한다.** 새로 관측한 도로 면적 또는 유효 패치 수, 추가된 시기/시점, 새로 연결된 두 지도, 기존 검증 영역의 퇴행을 측정할 수 있는 범위에서 각각 기록한다. 추가 연산·스토리지·운영자 개입 분과 수동 정합/권리 판단도 센다. 기여가 중복이거나 정합에 실패해도 카탈로그에서 독립 이용할 가치가 있는지 따로 판정한다. 한 장으로 연결만 성공한 경우 기하 표면을 새로 관측했다고 합산하지 않는다.
3. **하나의 구매자 요청을 재현한다.** 예를 들어 ‘지정 구간의 낮 보행 시점, 차량 흔적이 줄어든 외관 GS, 게임 엔진 시각 배경용’을 고정하고 결과가 담을 장소·범위·날짜·품질·포맷·버전·출처를 명시한다. 소스별 미리보기/결합/재배포 허용 근거와 attribution을 대조한다. 권리나 기하 조건이 부족하면 제공 가능한 부분 또는 개별 에셋으로 범위를 표시한다. `placeId,revisionId,request,sourceIds,contributionDelta,operatorMinutes,rightsBasis,exportStatus,missingEvidence`를 기존 보고서의 부록으로 남긴다. 적합한 실제 자료가 없다면 구매 사례는 가설이다.
4. **다음 기여자가 할 일을 지정한다.** 품질을 가장 제한하는 빈 부분 하나를 골라 현장 위치, 같은 면이 보여야 할 이전·다음 기준물, 필요한 시간대·보행 방향, 합류 성공 여부를 판단할 보류 시점을 명시한다. 시장 수요·기여자 보상률은 이 기술 결과로 추산하지 않는다.

### X02 센강 차량 잔상 판정

실험 전 도로 중앙 대상 영역, 독립 시점에서 보이는 노면·차선, 연석 보호 구역, 판독 규칙을 고정한다. 각 방법이 자기 마스크로 평가 픽셀을 줄일 수 없다. 실물 참조에서 보이는 같은 도로 패치로 렌더를 맞추고, 방법명을 가리고 차체 잔상 픽셀과 지지되는 노면 픽셀을 판독한다. 참조도 차체에 가려졌으면 해당 부분은 정확도 분모에서 제외하고 전체 면적 기준 unknown에는 남긴다. 마스크 누락률·오검출률, 잔상 면적/고정 판독 가능 도로 면적, 관측으로 지지되고 유지된 노면 면적/같은 참조 노면 면적, 차선·연석 boundary F1, unknown/전체 대상 면적, 작업자 분 및 연산초를 분모·원본 ID와 함께 기록한다. 도로 평면이 검증되지 않았으면 면적 단위는 고정 카메라의 픽셀 또는 고정 패치 수다.

초기 개발용 승격 기준은 X02-06 대비 잔상 면적률 상대 50% 이상 감소, 지지된 노면 보존율 하락 2%p 이하, 차선·연석 F1 하락 .02 이하, 차체 아래를 측정된 collision으로 잘못 채운 건수 0이다. 기준선의 잔상 면적률이 0이거나 비교 가능한 표본·차선 참조가 없으면 해당 개선/보존 판단을 보류한다. 새 시점 동영상의 인상이나 인페인팅 결과로 대체하지 않는다. 한 구간 통과는 국소 검증이다. 더 비싼 후보는 선행 단계도 통과하고 추가 개선이 보이는 경우에만 X10 후보로 올린다.

### X09 다중 세션 정합 판정

[세션 정합 판정표](03-MULTI-SESSION.md)를 적용한다. 시각 정합, 지리 배치, 단일 방향 일치, 미연결을 구별해 변환마다 기록한다. 구조 변화와 가림, 계절별 외관, 근경이 소유하는 표면과 중간의 미관측 구간도 각각 별도 열이다. 특정 자료에서 좋은 에셋이 만들어져도 여러 시기·현장의 일반화에는 기존 표본 기준을 적용한다.
