# 실행 순서와 완료 조건

아래는 새 세션에서 구현할 작업이다. 예산이 작은 순서로 증거를 얻고, 이미 있는 CLI는 wrapper로 호출한다. 새 runner의 이름과 출력 경로는 제안이다. 구현 전 `rg --files scripts src docs`로 동등 기능을 찾는다. 기존 [아키텍처](reference/03-system-architecture.md), [20단계 계약](reference/04-pipeline-data-contracts.md), [장기 로드맵](reference/06-implementation-roadmap.md)은 상세 설계, 이 문서는 이번 캠페인의 집행 순서다.

## 한 명의 Codex가 며칠 동안 실행하는 순서

| 시점(제안) | 우선순위·선행 | 만들거나 재사용할 것 | 다음 단계에 넘길 증거 |
|---|---|---|---|
| 1일차 오전 | P0 · X00 | checkout/env/data/권리·용량 영수증, 큐·재개 장부. ffmpeg·Blender 우선. repo·hash·PATH 확인 | 한 번 실행 후 강제 중단→재개해 같은 키가 두 번 실행되지 않음. 로컬·외부 전송 가능 범위를 원본마다 표시 |
| 1일차 오후 | P0 · X01 | 합성 단위/좌표/가림·split 검사, Blender 저장·reopen. 실제 RGB→Blender blockout 첫 결과. 입력 부재 시 대체 실험으로 즉시 진행 | 이름 있는 .blend/GLB와 별도 사선 렌더 또는 구체 blocker. 합성 scorer가 잘못된 치수·반복문양·제자리 회전을 검출 |
| 2일차 오전 | P0 · X02/X03 | 센강 24센터에서 단일 외벽/난간/계단 선택, 포즈→검증한 depth→메시, 차량 흔적 마스크 대조. 공개 GT 한 장면·scale 판정 | A0 체인과 데이터 품질 근거. Ego 잔상·도로 재현·unknown. 익선동 입력 식별은 독립 수행 |
| 2일차 오후 | P0 · X04/X05 | P/V 유도 crop/시간축 대조, 실제 스마트폰 1회 보행/두 번 스윕/360 간 비교. 동일 capture 시간과 동일 compute 시간을 구별 | native / derived 비교표, 물리 중심·유효 각도·각도당 픽셀·미복원 비율. 미보유 포맷은 순위 보류 |
| 3일차 | P1 · X06/X07/X08 | 같은 ROI에서 A–E, 후단 선택·중간 융합·예외 재실행 F, LLM literal/program splat G. 실행 가능한 최소 대조부터 | agent가 절약한 수정 분과 늘린 원가, 결정론/전용 모델 대체 여부. 공유 부모로 인한 이중 가중 금지. Gaussian 0-step과 Brush 최적화 전후를 구별 |
| 4일차 | P0 · X09/X10 | 한 장소 A+B revision. 낮밤·6개월·원근과 다른 세션의 공통 지도 등록. 단순 union/crossfade 대조. 50~100m에서 2타일·실제 경계 확인 | 등록·같은 표면 융합·날짜별 외관·경로 연결 네 가지 판정. uncertain은 남겨둠. 실제 순증 원가와 경계에서 실패한 시점 |
| 5일차 | P0 · X11/X12 | 센강 snapshot006 256m 기존 월드로 재사용 범위·LOD·전환 검사. 구매자 export와 방문자/기여자 사례. 익선동 전용 lineage 확인 | 4개 제품 각각 winner/tie/insufficient, 실측/과거/가정 구별, 다음 원본 하나와 정확한 재개 명령 |

기간은 연속 학습 보장이 아닌 작업 순서 추정이다. 기기 점유 상한은 전 단계 합계 32h(31.5h 예약, 0.5h 예비), M2 무거운 작업 동시 1개, 외부 유료 $0, 신규 다운로드 12GiB·scratch 48GiB다. 코드 작성·검토와 장치 연산 시간을 따로 잰다. 어려운 셀을 오래 붙드는 동안 다른 데이터의 검증까지 멈추지 않는다. 새 16개 셀은 각 단계의 **기존 예약 내**에 포함한다. X02에서는 기존 센강 artifact 재사용→익선동 작은 cold 1회→선택적 seed 순으로, X09는 저렴한 negative/union/transition→공통 지도→국소 재최적화 순으로 쓴다. 필수 대조가 없으면 후속 셀을 더 도는 대신 미결로 남긴다.

## 작업 티켓

| 티켓 | 구현 경계와 자료 | 인수 테스트 |
|---|---|---|
| T0 · runner / scheduler | Python stdlib CLI에 inventory, plan, run-one, resume, summarize를 둔다. campaign.json·trial-matrix.csv를 읽고 한 셀을 case/seed/split으로 전개. 시도별 JSON과 단조 시간, stdout/stderr, SHA-256을 job root에 기록 | 빈 입력으로 X00·합성·report 동작, budget 초과 시 새 작업 미시작. 인터럽트 후 살아 있는 자식 확인, stale lock만 회수. temp→atomic rename, 동일 키 재사용, 실패 1회 회복 시도. 선행 탈락에도 X12 정산 |
| T1 · intake / evidence | 기존 prepare-video, prepare-panoramas, estimate-poses, estimate-panorama-poses 및 원본 acquisition 재사용. idempotent capture, sample, physical center, split·guard·parent/rights 도메인. PTS·lens·seam·VFR·동적 피사체·마운트 마스크 | 같은 위치 ERP 6면과 20 crop을 지지 중심 1개로 집계. 홀드아웃 프레임·가까운 중복이 학습/기초지도/LLM context에 섞이면 strict 차단. 익선동 local-only export와 외부 agent 입력 차단 |
| T2 · DCC / A | headless Blender executor, 작업 폴더와 명령 allowlist, 독립 reopen/render, COLMAP/OpenCV 투영↔Blender 축 변환. A0 stereo/TSDF, A1 anchor-calibrated relative depth. 저신뢰면 unknown, 평면/primitive fitting | 같은 구조의 정면·사선, 미터/상대단위 round trip, real B vs A(정보예산 기록), 거울·차량·강의 반사·투명 유리에서 가짜 평면 거부 |
| T3 · semantic / editable | mask 투영, track/geometry로 cross-view 연결, object/instance/pivot·tile owner. E0 템플릿부터, C/E1에서 agent가 유형·근거 질의와 solver 선택. Blender는 검증·패키지 실행기 | 창 1개 변경이 다른 예외 창의 크기·누락을 지우지 않고 난간/연석/계단/가로등 분리. 규칙 반복, 보간·LLM 추정 face 표시. 수목·불규칙 지형은 residual/appearance 취급 |
| T4 · D/F/G | 기존 GS 외관+관측 구조/충돌체, depth/alpha는 지지 검사. F0 동일 TSDF, F1 patch 선택, F2 공동 fit, F3 예외만 재실행. G literal SH0·program·고정 규칙·전용 feed-forward, 같은 수·정보대역에서 warm seed 비교 | 랜덤 holdout에서 F가 best single 대비 실제 개선했는지, 원본 누수·unknown 감소 착시 검사. G에서 logit opacity/log-scale/quaternion/SH 순서 및 full attrs import 확인. 학습 0/동등 step/동등 시간 표를 분리 |
| T5 · atlas / packaging | raw→map, versioned appearances, change object, near/far/epoch owner와 halo, local refine, crossfade. 표준 glTF/GLB·선택 USD와 GIS transform, splat·collision 별도 layer. 기존 world.json에 sidecar를 참조하는 로컬 어댑터만 추가 | 같은 성당이 두 번 렌더되지 않는 보류 사선/경계 동영상, 잘못된 공통 지도 거부, 선택 편집·reimport, 권리 제한 source의 transitive export 차단 |
| T6 · 결과·경제성 | metric 분모, visibility, uncertainty, 원가 장부, 기여 가능한 위치, 구매자 요청→export 영수증. 데이터가 없는 결과는 명시적 null | 네 제품 결정표, 미실행 이유와 입력 요건, 실측/가정, cache 유무 원가 범위, 정확한 명령·버전·hash로 재개. 실제 사람 활동 미측정이면 보정 시간 개선율 주장 보류 |

### 큐를 실행하는 구체적 규약

시작 시 작업 복제본의 Git SHA와 별도로 입력·모델·scorer SHA를 고정한다. 실행 폴더 예시는 `$GS_RUN_ROOT/runs/<campaignId>/`다. source manifest의 로컬 경로 매핑은 비공개로 보존한다. 공개 가능한 보고서에는 source ID와 허용된 출처만 담는다.

```text
env-lock.json         장치·버전·free disk·모델/코드 hash·사용 가능 도구
inputs.jsonl          sourceId, epoch, usage, transfer, lineage, checksum
splits.json           physicalId, role, guard, evaluator-only, receipt
preregister.json      ROI/비교군/허용 정보/장치/평가 기준/예산 고정
queue.jsonl           cellId, case, seed, key, deps, state, reason
attempts/<key>/<n>/   argv.json, log, metrics.json, time.json, artifacts.json
decision.csv          제품/형식/방법/권리/성공분모/비용/결론
final-report.md       가능한 결과물·증거·미결·다음 결정
resume.md             마지막 원자적 커밋, 다음 셀과 명령, 필요한 소스/장치
```

목표 CLI 호출 형태는 아래와 같다. **현재 저장소에 있는 명령은 첫 줄**이다. 나머지는 T0에서 구현하고 `--help`·빈 입력·중단 복구로 검증한 후 사용한다. DB나 외부 큐는 필요 없다.

```bash
python3 docs/atlas-campaign/verify_handoff.py --list
python3 scripts/atlas-campaign.py inventory --job "$GS_RUN_ROOT" --sources "$GS_INPUT_MANIFEST"
python3 scripts/atlas-campaign.py plan --job "$GS_RUN_ROOT" --spec docs/atlas-campaign/campaign.json
python3 scripts/atlas-campaign.py run-one --job "$GS_RUN_ROOT" --cell X01-03
python3 scripts/atlas-campaign.py resume --job "$GS_RUN_ROOT"
python3 scripts/atlas-campaign.py summarize --job "$GS_RUN_ROOT"
```

입력 없는 환경에서도 빈 manifest→fixture/cost/권리 전파/negative→종료 보고를 만들 수 있어야 한다. 중단 시 새 아티팩트만 보존하고 재개하면 같은 파일이 이미 있는 성공 셀은 해시 확인 뒤 건너뛴다. 캐시 키에는 단계 버전·원본/parent digest·split hash·세션 epoch·좌표/pose rev·K·mask·모델 및 weights·seed·해상도·훈련/렌더 조건·권리 도메인을 포함한다. 가용 예산과 ROI 목록을 재개 중 바꾸면 새 protocol revision을 명시한다.

**상태 집계.** X01의 필수 선행 PASS는 X01-01(누수·단위·좌표 테스트)이다. 추가 Blender/실사 셀이 BLOCKED여도 독립 CV 단계는 열린다. X02의 센강·익선동은 독립 source branch로 평가하고 둘의 가용성은 서로의 선행조건이 아니다. 비교 상대 미실행이면 단독 관측까지만 보고한다. 보고서의 NOT RUN은 BLOCKED/SKIPPED_GATE/OVER_BUDGET의 표시명으로 각 원인을 유지한다. 시간 초과·OOM·나쁜 결과도 누락시키지 않는다.

**정지 규칙.** 일일 공개 배포 또는 무인 유료 주문을 만들지 않는다. 한 장비에서 경쟁하는 job 1개, 활동 예산 초과 전 중단. 동일 시드 재실행은 corruption/명시된 반복만 허용한다. 실제 촬영자를 기다리지 않고 합성/허용된 공개 데이터/기존 자료로 가능한 결론을 내린다. 임의 GT나 수작업 시간을 채워 넣지 않는다. 유효 실험이 전부 terminal이고 최종 장부·재개법·권리 경계가 기록되면 종료한다.
