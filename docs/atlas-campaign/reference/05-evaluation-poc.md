# 05 | 독립 평가, 센강 PoC, 원가 모델

**서울 로컬 파일럿 추가 · 2026-12-04.** [익선동 한옥거리 네이버 거리뷰 → 3DGS](05a-ikseon-local-pilot.md). 첫 결과는 네이버 거리뷰 영상만으로 만든 비공개 탐색용 스플랫이다. 실제 서비스용 자체 촬영과 구분하며, 물리 위치별 원본이 준비되면 센강에서 사용한 로컬 경로를 재사용한다.

**상태.** 실제 센강 신규 메시 실험 A~F와 Gaussian 실험 G는 전부 **NOT RUN**. 아래 수치 중 ‘통과 기준’과 ‘예산’은 사전등록용 제안이다. 기존 센강 실행, 공개 논문, 이번 소형 CPU 검사를 분리한다. 평가는 납품 기능별로 열고 기준 없는 칸에는 null과 사유를 남긴다.

## 1. 같은 장면을 공정하게 비교하는 방법

**각 촬영 형식 안에서 동일 입력의 의미**는 동일한 physical source IDs·RGB bytes·FOV·구간·대상·출력 과제다. A/C/D/E에서만 그 RGB로부터 파생한 관측을 공급한다. B에 K·pose·GPS·타군 결과·공간명 단서·객체 정답 마스크를 넣지 않는다. 모든 군은 같은 export 검수 시간을 받는다. 비용은 전처리 포함 cold/warm 둘 다 기록한다.

| 군 | 사전 고정 절차 | 무엇의 기여를 분리하는가 |
|---|---|---|
| A0 / A1 | A0: 형식별 SfM(센강은 fixed rig)→stereo/LR→TSDF→기본 decimation. A1: 동일한 confidence policy에서 DAV2 calibrated Z 보강. A1과 다른 trial은 분리 보고. | 관측만으로 얻는 바닥 성능, learned prior로 얻는 coverage·오차 변화 |
| B | 빈 .blend에서 train RGB만 보고 한 agent가 mesh·camera 생성, 렌더 확인. Blender 내부 모델링/수학 허용. 외부 tracker/SfM/depth·인터넷 에셋 금지. 호출·렌더·시드 로그 기록. 승인되지 않은 paid API는 NOT RUN, 허용된 로컬 VLM 사용 시 모델명을 명시. | pure agent가 제공하는 형태와 즉시 편집성, 카메라 추측 오차. 바이럴 공개 결과는 이 arm의 점수로 넣지 않음 |
| C | A1과 동일한 pose/depth/mask 관측, 강한 VLM이 template/제약을 고르고 bounded fit. GS 없음. | C−E0는 template·정보 동일 시 planner의 증분. B−C는 증거 접근권 포함 시스템 차이 |
| D0 / D1 | D0: 분할을 지킨 GS의 per-view depth/alpha/variance→TSDF, source stereo로 별도 reject, 자동 mesh. D1: 동일 GS appearance + A1의 관측 mesh. 렌더·구조 평가 분리. | GS에서 표면을 꺼내는 효과와 단순히 GS 렌더를 유지한 효과 구분. 준비된 GS가 train-only인지 영수증 확인 |
| E0 / E1 | 같은 후보 객체·인스턴스를 규칙 template으로 피팅. E1에서만 예외·template 변경을 요청, C의 동일 case면 중복 실행 없이 동일 run ID 참조. D1+E0 / D1+E1이 제품 후보. | procedural structure와 LLM의 이득을 따로 측정. agent 사용률 0%가 승리해도 유효 |
| 전용모델 ablation | Stage 1/2 하나의 고정 ROI에서 DAV2 대신 pose-conditioned DA3-Small, 예산이 허용되면 MapAnything-Apache 하나 추가. 나머지 fitting·mask·holdout 고정. | 전용 모델로 evidence 품질을 높이면 agent 추가 효과가 사라지는지 확인 |

**분할.** ROI를 찍은 서로 다른 물리 중심을 미리 나누고 같은 ERP·시간 인접 near-duplicate·같은 촬영 위치를 하나의 그룹으로 묶는다. 가능하면 fit/dev/test 약 60/20/20, 최소 train 3개 중심(서로 다른 유효 기선), dev 1, test 2. 작은 객체가 그만큼 보이지 않으면 같은 유형의 다른 객체 또는 추가 촬영으로 바꾸고 원래 실패는 표본에 남긴다. 연속 블록 보류 + 공간적으로 다른 각도의 보류를 각각 보고한다. test용 RGB를 절차적 추정에 전혀 주지 않는다. 독립 카메라 GT가 없으면 train model에 고정된 2D–3D PnP로 test pose만 구해 고정한다. 이 때 평가 결과는 ‘localized image holdout’이며 camera pose 자체의 GT 시험이 아니다. 성공한 localization만 평균 내지 않고 실패 비율도 기록한다.

- **엄격 트랙.** split을 SfM·BA·depth calibration·semantic association·GS 학습 전에 적용한다. test sample 또는 이를 본 파생 계산이 조상이면 import 단계가 거부한다. 기존 GS/poses가 전체 이미지를 보았다면 train-only 소구간을 별도 재구성하거나 완전히 새로운 독립 촬영·laser/control을 사용한다. 기존 GS를 고정한 상태에서 보류 스냅샷을 임의로 뽑는 방식은 금지한다. B의 arbitrary scene은 train에서만 1개의 고정 Sim(3)을 적합할 수 있다(중립 evaluator의 공통 train landmark 또는 추정 카메라; 해당 정보는 agent 비공개). 자유 비강체 ICP와 per-test-view pose 재맞춤은 불허. 정합 불가율과 raw scale ambiguity를 함께 보고.
- **제품 재사용 트랙.** 모든 기존 증거가 허용되는 warm trial. 기존 노출 카메라의 점수에는 `in_sample`, 새 촬영이지만 pose를 동일 모델로 localize하면 `localized_holdout`. LiDAR/실측에만 `independent_metric`. 서로 다른 트랙끼리 승패를 쓰지 않는다.
- **통제.** ROI·mask 지침·defect list·좌표 convention·same image size(예: 768px long edge)·triangle/texture budget·rig transform·hardware lock·모델 revision·stop rule 고정. B가 추측할 카메라와 평가 카메라 간 전환은 evaluator만 담당. 비결정 모델은 Stage 1/2의 대표 case에서 3회, 전체에서 실패 포함 median/range, 타일 bootstrap CI와 표본 수. Stage 1 한 사례로 일반 우위를 주장하지 않는다.
- **수정 시간.** 두 명 이상이 가능하면 blind/counterbalanced order로 ‘창 하나 교체, 막힌 칸 보존, 난간 일부 제거, 같은 카메라에서 export’를 수행한다. 같은 에디터·학습 시간·completion checklist. import 실패와 미완료도 포함, cap 30분/10m, 초과는 censored로 표기. 한 명이면 결론에 single-rater 명시. agent가 시간을 스스로 채점하지 않는다.

### 입력 형식 자체를 검증하는 교차 실험

`captureProfile × reconstructionArm`을 두 실험 축으로 둔다. A/B/C/D를 각 형식 안에서 비교한 뒤 형식 효과를 읽는다. E0는 동일 template 자동 선택 대조군으로 추가한다. train-only GS가 없는 D는 cold GS 생성까지 비용에 넣거나 `NOT_RUN`으로 남긴다. 센강에서 만든 GS를 새 영상 arm에 제공하는 경우는 형식 비교에서 빼고 별도 외관 재사용 실험으로 표시한다.

| 실험 | 입력과 통제 | 확인할 것·한계 |
|---|---|---|
| P0. 보유 센강, Stage 1 | 한 객체를 여러 위치에서 담은 ERP 원본에서, 촬영 전 정한 경로 진행방향 또는 측면 yaw 정책으로 고정 FOV의 일반화각 view를 만든다. 원본 위치·방향 정책·유효 해상도·holdout을 기록한다. 같은 사진의 다른 tangent를 test로 보내지 않는다. | 기존 데이터만으로 화각 제한이 가시 면적·객체 지지 수에 주는 영향 측정. 결과 라벨 `pano-derived-perspective`. 실제 단안 동영상의 블러·EIS·PTS나 360 동영상의 시간 연속성은 이 결과의 평가 대상에서 제외. |
| P1. 한 원본 통제, Stage 2 | 이동하며 찍은 실제 10~20m 360 영상 한 take에서 동일한 시각·위치를 선택해 ① 사전 고정 FOV 일반화각 시퀀스 ② 이산 ERP 샷 ③ 같은 시각만 허용한 ERP 시퀀스를 만든다. ①은 합성 reframe임을 기록. 외부 참조는 별도 take/실측. 1차는 같은 위치·공통 ROI의 유효 pixels/degree·연산/이미지 토큰 상한을 맞춘다. 2차는 ③에만 실제 중간 프레임의 시간 추적을 열고 추가 연산을 전부 기록. | 같은 바이트·선별 위치·메타데이터·알고리즘이면 ②와 제한된 ③은 같은 입력이다. 출력 차이는 구현 회귀 후보. ①과 ②는 화각 효과, ②와 확장 ③은 같은 원본에서 추가한 중간 시점/추적의 이득을 보여 준다. 실촬영 사진 모드의 고해상도 이점은 P2에서 측정. |
| P2. 실제 장비, Stage 2→3 | 동일 루트·동일한 정적 외벽/난간·동일 외부 scale/control에서 일반 동영상, 지점별 native 360 사진, 연속 native 360 영상 촬영. 가능하면 동시 capture, 어려우면 같은 날 높이·방향 정책·거리와 객체를 맞추고 보행자/차량·햇빛·해상도·코덱·readout·동기/장착 offset 기록. 비용에는 촬영·정지·검수 시간도 별도 계상. | 어떤 형식으로 다시 촬영할지 고르는 운영 시험. 서로 다른 기종·시각의 차이는 confound로 표에 남긴다. Stage 2에서 기하·coverage gate를 통과한 형식만 50~100m 연장. 동등한 원본이나 독립 참조가 없으면 해당 칸은 미측정. |

**검증 단위.** 영상은 연속된 시간 블록을 보류하고 양 끝에서 학습용 인접 구간을 비운다. guard 폭은 최대 temporal window(추적·안정화·다중 depth) 및 중복 프레임 범위 중 큰 값으로 정해 manifest에 저장한다. 비슷한 위치를 왕복한 경우 near-duplicate가 split을 넘는지도 검사한다. 사진은 위치별 그룹을 보류하고 근접·중복 샷은 같은 split에 둔다. 분할은 pose/GS 이전에 고정한다. 입력 형식 간 순위를 매길 때는 모든 군에 동일한 별도 평가 뷰 또는 독립 scan을 쓴다. agent B에는 각 프로파일의 허용 RGB만, C에는 동일 RGB의 K·pose·수치 증거까지 준다. crop 수와 해상도로 한쪽 모델의 실제 입력 예산이 커지지 않도록 사용량을 기록한다.

**결과 한 행의 분모.** 공통으로 보이는 면에서의 오차와 전체 사전지정 구간에서 복원한 면적·누락률을 모두 보고한다. ERP 픽셀 개수만으로 가시성 면적을 산정하지 않는다. GT가 있으면 표면적 가중, 없으면 고정 평가 뷰의 ROI와 구면 입체각 가중(ERP 위도 φ에서 cos φ)을 사용한다. 포즈 등록률·객체당 유효 기선 수·ray angle 분포·seam/블러 탈락률·정적 가림 회복·보정 시간을 같이 기록한다. Stage 1 fit 시작값은 독립 위치 쌍의 삼각측량각 ≥2°이며 1°/3°에서도 결과를 보고 설정을 dev에서 고정한다. 실측 기준이 없는 거리는 상대 단위로만 비교한다. 공통 면 오차가 비슷하고 전체 가시 범위나 검수 시간만 다르면 제품 과제별로 선택한다.

### F. 결합 자체의 증분을 측정하는 실험

**첫 표본**은 센강 006 첫 창의 외벽·창 한 구역이다. 충분한 물리 중심이 보이는 난간이 있으면 두 번째로 추가한다. 기존 train/dev/test 분할을 먼저 확정하고 동일 원본·같은 가시 마스크·좌표와 작업 목표를 사용한다. 계보가 겹치는 warm GS는 별도 평가 트랙에서만 허용한다. 두 촬영 형식을 섞는 실험은 같은 알고리즘을 고정하고, 여러 알고리즘의 조합 실험은 촬영 입력을 고정한다. 두 효과를 같은 비교값에 섞지 않는다.

| 비교 조건 | 만드는 결과 | 답할 질문 |
|---|---|---|
| 단일 기준선 | stereo A0, 보정 depth를 쓴 A1, E0 및 가능한 D0를 개별 보관. dev에서 전체에 일괄 적용할 최고 단일 경로 한 개를 고정. | 하나를 잘 선택하는 것만으로 충분한가? |
| 단순 결합 | 같은 후보 풀의 유효·정합된 depth를 동일 가중 TSDF에 통합. 공통 무효/동적 마스크는 동일. | 부분별 신뢰도·충돌 판정이 실제로 필요한가? |
| 최종 결과 선택만 | 미리 계산한 객체/patch 후보 중 dev 관측에 맞는 것 하나를 고름. 기존 표면 자체를 재적합하지 않는다. | 좋은 부분을 골라 조립하는 것만으로 개선되는가? |
| F 결합 | 같은 후보 풀에서 계보·가림 검사 후 중간 관측 joint fit, 서로 배타적이면 후보 선택/보류. 외관과 collision은 역할별 평가. | 수치 재적합이 단순 선택보다 추가 이득을 주는가? |
| 비용 절감형 F | baseline부터 시작해 기선 부족·충돌·낮은 coverage로 사전 표시된 ROI만 추가 경로 수행. | 모든 후보를 상시 생성할 때와 같은 자원에서 어느 구간을 더 복원하는가? |

**측정.** 고정 test에서 공통 가시 면의 p95 거리·경계 오차, 전체 사전 지정 영역의 지원 면적, false opening/blocked passage, 중복면·경계 오류, active 검수 분, 원본 decode부터 추가 GPU·CPU 분까지 쌍별로 집계한다. 첫 실험은 heavy 학습 없이 기존 train-only 결과와 CPU fitter 우선, 추가 약한 후보 최대 1종/ROI, agent 0회. 계산 예산은 Stage 1 총 cap 내에서 같은 후보를 1회만 생성해 selector 평가에 재사용한다. 단일 운영비와 전체 실험비를 별도 보고한다. 선택 자체의 여지가 있는지 보려면 dev에서만 모든 단일 후보의 최선 patch 점수로 낙관적 상한을 계산한다. 이 상한도 낮으면 후보를 늘리는 작업을 중단한다.

**승격 기준(제안, 실측 전).** Stage 1은 feasibility 검사다. Stage 2는 10~20m 두 구역·최소 6개 객체에서 가장 강한 단일 기준선 대비 공통면 p95 오차 악화 ≤5%, false opening/blocked passage 추가 0, 기존 객체별 하한 통과를 모두 요구한다. 동시에 전체 지원 면적 +5%p 이상 또는 같은 수정 과제의 사람 시간 25% 이상 감소 중 하나를 요구한다. GT가 없으면 거리 지표를 보류 시점 상대 거리로 표시하고 metric 승격은 보류한다. 클래스별 실패를 따로 보고하고 적은 표본의 결론은 다음 단계 진입으로만 쓴다. 추가 연산·검수비를 포함한 총원가가 허용된 cap을 넘거나 검수자가 구분하기 어려운 이중면이 남으면 해당 클래스는 단일 경로로 복귀한다. 통과한 영역이 없으면 F 전체를 끌 수 있다.

### G. LLM이 splat 자체를 생성하는 실험

**이번에 실행한 부분.** 실제 사진 없이 동일한 가상 난간(오른쪽 세로봉 한 칸 결손)을 두 방식으로 작성했다. 수치를 한 행씩 지정한 SH0 Gaussian 15개와, 원통 표면을 샘플링하는 코드로 전개한 2,672개다. 중간 mesh·학습·외부 모델 없이 binary PLY를 저장하고, 파일에서 역변환한 파라미터를 CPU로 정면·사선 투영해 렌더했다. 큰 Gaussian 한 개로 만든 가로대는 끝이 부드럽게 사라지고, 표면을 여러 개로 채운 가로대는 끝과 틈이 구별된다. 개수가 다른 두 표현으로 생성 가능성을 확인한 예시다. 실제 난간 복원·속도 우열·다른 renderer 동일성은 미측정이다. [렌더](demo/rail-splat-views.png) · [직접 지정 PLY](demo/rail-literal.ply) · [절차 생성 PLY](demo/rail-procedural.ply) · [재현 스크립트](demo/rail_splats.py)

**센강에서의 다음 실험.** 관측 중심이 충분한 난간 한 경간을 사전 선택한다. 각 군에 같은 RGB와 crop 예산을 배정하되 pose 제공 여부를 표시한다. RGB 전용 출력의 비교 좌표가 미지이면 evaluator가 train 대응점만으로 한 번 Sim(3) 정렬하고 동결한다. 정렬 자체가 불가능하면 상대 모양/편집 평가만 수행하고 위치 평가는 실패/미확인으로 기록한다.

| 군 | 결과를 언제 측정하는가 | 통제 및 산출물 |
|---|---|---|
| G-direct | 범용 VLM이 RGB에서 유한한 Gaussian 목록을 출력한 즉시(0 step). | 우선 64~256개 한도. 카메라 추정 허용, 외부 depth 금지. 생성 토큰·유효 PLY 비율·held-out 실루엣·위치 이탈 기록. |
| G-program | 같은 VLM이 RGB로 작성한 반복/배치 프로그램을 실행한 직후(0 step). 추가 변형에서는 train camera/plane/윤곽 제공. | direct와 동일 splat 수·RGB 정보인 군을 먼저 실행. 이어서 수를 늘리는 효과 측정. 정보가 늘어난 변형형과 RGB-only는 별도 행. 결손 봉 복구/과잉 반복 여부를 검사. |
| G-feedforward | 같은 train pair와 K/pose에서 MVSplat 등 전용 모델이 낸 Gaussian을 처음 렌더할 때. | 동일 pair를 받는 G-program 조건을 병기. 모델 설치·체크포인트·지원 GPU가 없으면 NOT RUN. 샷 수와 SH/출력 수를 기록하고 예산이 안 맞으면 native 결과를 별도 열에 둔다. |
| 기존 seed / 규칙 seed / G-seed + Brush | 기존 stereo/DAV2 seed, 고정 원통 생성기, VLM 프로그램에서 추출한 XYZ+RGB seed를 각각 동일 학습기에 넣는다. | train frame·pose, 초기 점 수, seed, SH, 배경, 최대 splat 수, densify 설정을 고정. 예시 step 0/500/2,000/8,000에서 저장. 모델·코드 생성·seed 준비 시간까지 포함한 동일 총시간 결과도 병기. |
| full-splat warm start | 모든 Gaussian 속성을 복원한 시점과 짧은 최적화 직후. | full-attribute import를 검증할 수 있는 backend에서만 실행. XYZ+RGB 초기화와 분리. 기존 full GS와 결합할 때 객체 중복 외관·경계 잔차를 검사. |

**판정.** 보류한 물리 중심에서 전체 프레임과 객체 ROI의 PSNR/LPIPS, 고정 배경의 alpha silhouette IoU·edge F1, 빈 칸에 잘못 생긴 불투명도, 부유 splat, 연속 시점 flicker, 파일 크기와 실제 경과시간을 기록한다. 마스크 정답·실제 alpha를 구분하며 관측되지 않은 궤적의 화면 변화는 진단으로만 쓴다. 정적 지오메트리 점수는 독립 측량 또는 withheld correspondence로 따로 검사한다. Stage 1 통과 후 Stage 2에서 기준선 대비 같은 품질까지 총시간이 25% 이상 짧아지는지 시험한다. 제안 품질 하한은 기준 대비 ROI PSNR 하락 ≤0.5dB, silhouette IoU 하락 ≤0.02, 결손 칸 오채움 추가 0이다. 생성 프로그램이 고정 원통 규칙보다 편집·생성 시간 또는 검증 품질에서 나아지지 않으면 고정 규칙을 선택한다. 0 step 결과만 상품화하는 경우 appearance-preview 등급을 별도 평가한다.

## 2. 정량 평가와 제안 gate

| 지표 | 기준·계산 | 해석 및 시작값 |
|---|---|---|
| camera reprojection / camera pose | sparse track에서 ‖π(TX)−u‖ px median/p95, 등록률; 외부 pose가 있을 때만 ATE/RPE·각도·scale drift | 같은 SfM이면 내부 진단. ROI median≤1.5px/p95≤3px(768px 환산)와 등록률≥90%. failure 수 별도 |
| multi-view depth consistency | 깊이를 상대 시점으로 reproject 후 Z 비교. visibility·positive depth·occlusion 고려, 동일 물리 중심 제외. AbsRel·p95, 표본/유효 면적 | independent metric depth가 없으면 proxy. median≤0.10 초기 screen, 분모가 작으면 INSUFFICIENT |
| silhouette IoU / 얇은 구조 | 임의 시점 렌더 object ID와 보류 수동 mask의 intersection/union. thin rail은 tolerance 2px boundary F1도 사용 | 주 대상 median IoU≥.80, thin boundary F1≥.75. 빈 mask 대 빈 mask는 점수 대신 제외 사유 |
| point-to-mesh | independent scan 혹은 withheld triangulated points에서 triangle에 가장 가까운 거리 p50,p95; source별 별도 | 전자는 metric accuracy, 후자는 상대 일관성. GT 없으면 referenceStep의 비율로 보고, 임의 cm 환산 금지 |
| Chamfer / completeness / normal | 균일 **면적** 샘플 양방향 unsquared NN 평균·p95, F-score@τ, 대응 정상 각도(orientation 고정). 거리와 threshold 단위 포함 | 독립 GT mesh/scan의 **가시 subset**에서 계산. 거리만 좋은 누락 mesh 방지. 기본 F1@5cm≥.80, normal median≤15°는 metric 인증 구역의 외벽용 가설 |
| scale / placement | 학습에 쓰지 않은 거리들의 abs(ΔL)/L; 대응 object center, base, yaw error; façade plane의 수직 거리 | independent controls에서 scale≤2%, 외벽 p95≤5cm, object base≤10cm, yaw≤5°. projected 2D 배치는 별도로 px |
| cross-view / semantic ID | dev/test 각각 분리. 수동 match 또는 GT instance의 ID switch·merge·split, 창 수·누락된 칸·doorway 오차 | Stage 1 선택 대상 오개구 0. Stage 2+ instance precision/recall≥.90 목표, 반복창이 한 객체로 병합되면 실패 |
| tile boundary | 공유 정점/curve 정합 거리, normal angle, 중복 면·instance 수, 이웃간 occlusion gap | metric seam p95≤3cm 또는 scale 미검증 시 p95≤0.02 refStep(별도 보고), normal p95≤10°, duplicate owner=0 |
| mesh topology / 관통 | NaN, zero-area, 뒤집힌 normal, self-intersection, declared closed collider에 한정 manifold 검사. 허용 joint와 분리한 비허용 교차 | invalid index/NaN=0, 금지 관통=0. shell로 납품한 외벽의 열린 경계는 declared open으로 검사 |
| collision / free space | 검수자 라벨 또는 GT에서 통과/차단 probe, ray·capsule sweep; 바닥 수직오차, 계단 rise/run, 유리·도로 unknown | 통과 가능 출입구의 false block=0, known occupied miss=0(정한 표본에서만). 독립 scale 없으면 metric collider 납품 보류 |
| appearance / coverage | PSNR·LPIPS(같은 exposure/색 공간, 공통 가시 영역), 전체 static eligible pixel 중 예측 지원 비율, 뒷면 coverage | 점수와 분모·무관측 비율 함께. 원본 GS 렌더가 좋아도 구조 점수로 전용하지 않음. 주 대상 가시 coverage≥70% |
| runtime / 편집 비용 | 벽시계·CPU/GPU·peak unified/RSS 구분, 입력/출력 byte·triangles·draw calls, cold/warm·재시도·사람 active minutes | 10m 구조 L0≤100k triangles, GLB 구조≤10MB(사진·GS 별도), 참조 A/D 대비 보정 시간 ≥25% 감소 목표. 이미지·원본 파일 중복 제외 |

τ는 무차원 수치로 바꾸지 않는다. 실제 scan에서 먼/가까운 영역, silhouette가 얇은 물체를 층화한다. 관측 면 GT, GT에는 있으나 카메라로 보이지 않은 면, 예측만 있는 면을 분리한다. 미관측 완성의 외관 평가는 별도 작가 평가로만 보고하며 독립 진실값이 있으면 ‘completion’ 별도 열에 낸다. 사진 자체만으로 실제 크기·전체 Chamfer·가려진 통로 안전성을 인증할 수 없다.

## 3. 단계별 실행과 중단

| 단계·자료 | 가설 및 실행 | 예산/성공·중단 |
|---|---|---|
| S0 입력 확인 | 006 목록에 source ID 104개, 창 6개, 각 24개·겹침 8개 확인. private job이 없으면 public metadata로 lineage 목록만 생성. 소형 synthetic camera 계약 검증. | local CPU, API $0. 서명/원본이 없으면 ETH3D로 pipeline 검증, 센강 실험은 BLOCKED로 공개 |
| S1 단일 구조물 | 988–1011 첫 창에서 가시·비반사 외벽+반복 창 **또는** 난간/계단 한 대상. 사전 사진 조사로 선택하고 기각 원인 기록. A0/A1,B,C,D0/D1,E0를 같은 ROI·split으로 비교. 외벽이면 한 창 이동하고 결손 칸 보존. | 원가표 객체당 한 제품 약 $5.51. 비교군 전체 별도 총 cap 예시 M2 3h·사람 2h·B $6/회·C $0.216/객체군(승인 전 외부 $0). 분리 가능성·가시 70%·IoU/edge gate·export 성공이면 진행. scale 미검증은 relative task만 |
| S2 10~20m | 동일 경로 내 서로 다른 2곳, 총 ≥6 객체(창, 난간, 연석, 가려진 예외 포함). `E0`와 `E1`를 같은 prototype으로 대조하고 simple/irregular 각 case 기록. 대표 B/C 3회; 시간 cap을 넘겨도 실패/비용 포함. | 10m 운영 원가 약 $17.32, 비교 측정 별도 M2≤10h·검수≤6h·유료 허용 가정 cap $60 전체. geometry/coverage 하한 유지, 편집 25% 절감, false opening/blocked doorway 0. agent 이득 없으면 E0로 S3 가능 |
| S3 50~100m | 적어도 독립 창 2개와 실제 경계 1개를 포함. core 3~6개, 같은 난간·보도 face의 seam 검증. 원점 왕복, shared ID, long-axis control residual, cold/warm perf 비교. | 100m 운영 시나리오 약 $84.32. 비교 M2≤24h·사람≤10h. metric anchor 없으면 arbitrary-unit 제품만 진행. seam 실패는 각 tile이 개별 통과해도 통합 fail. 새 규칙마다 재학습을 요구하면 D0 보류 |
| S4 255.783m | 006의 6개 창/104장. S3 승리 조합과 A/D1, S1/2의 고정 anchor 사례 재검증. 순차·동시 2 CPU worker throughput/peak 비교, M2 GPU 1 worker. B 전 구간은 S2 실패 시 중단 및 NOT RUN 명시. | 100m estimate 단순 보간 약 $200~220/운영 1회(캐시·표본밀도에 따라 다름), 비교 총 cap 예시 M2≤48h·사람≤20h. seam ≥5개·rollback·편집 작업/권리 일괄 점검. 미터·권리·수동시간 미승인 시 판매 종류 축소 |

위 cap은 자동 실행 승인이 아니다. S1/S2는 각 실험군을 동일 공통 데이터·화면 초안으로 준비하되, 예상 총액이 cap에 닿으면 남은 run은 사전 우선순위 A·D1·E0→C→B 반복으로 미실행 처리한다. 오류 막대를 줄이려고 동일 case의 반복 수만 늘리지 않는다. Stage 3/4에서 B/C 생략 시 소구간 결과를 전체 수치로 환산하지 않는다. 단순 지역을 골라 통과시키는 편향을 막기 위해 class와 occlusion strata를 split 생성 시 고정한다.

**군별 한도와 중단 사유.** 같은 10m ROI 한 번의 *계측 예약값*은 아래와 같다. 운영 원가표의 사람 시간은 채택된 한 경로를 마무리하는 값이고, ablation 때문에 같은 사람이 여러 결과를 반복 평가하는 시간은 별도다.

| 군 | 10m 1회 장비 점유 가정 | VLM·사람 계측 | 해당 군 실패 조건 |
|---|---|---|---|
| A0/A1 | CPU/MPS 15~60분, 768px ROI. A0→A1 공통 입력은 cache | API $0, 익명 editor task ≤30분/결과 | 등록 실패, 낮은 coverage, 유효 면적 없이 낮은 distance |
| B | headless 반복 5~45분, 최대 5회 render/refine | 총 입력 100k(이미지 포함)·출력 100k 이하 및 $6/run 중 먼저 도달하는 한도, editor 동일 | 같은 camera 정렬 불가, 반복/비용 한도, 거대 단일 mesh만 있어 편집 실패. 중단 시 마지막 상태도 채점 |
| C/E1 | 기하 준비 A1을 재사용, solver·렌더 추가 2~20분 | 각 객체군 최대 3 turn/$0.216 + 재시도 정책. 10m 최대 3개 예외군, editor 동일 | E0보다 geometry 퇴행, hard gate 위반, 동일 잔차 반복 |
| D0/D1 | warm export·renderer 5~40분, D0 surface extraction 실패 가능. strict 신규 GS면 실제 train stage를 cold에 가산 | API $0, editor 동일 | 원한다는 3DGS per-view Z 통계 추출 불가 시 D0 NOT RUN. D1은 A1 메시로 별도 실행 |
| E0 | evidence 생성 이후 2~15분, deterministic registry | API $0, editor 동일 | 개구·결손이 덮이거나 template 수가 실제 물체마다 하나가 되어 편집성이 사라짐 |

초기 benchmark는 명목상 금액이 같도록 인위적으로 연산을 채우지 않는다. arm별 실제 원가와 품질을 산점도로 비교하고, 별도 sensitivity에서 총예산을 같은 값으로 잘랐을 때 가장 좋은 유효 revision을 비교한다. 3회 반복에서 임의의 best-of-3만 고르는 것을 금한다.

**공개 GT.** ETH3D high-res training의 outdoor `courtyard`에서 image/camera/laser GT를 확보하고 scan은 최종 evaluator에만 둔다. sparse한 센강과 별도 결과표, 해당 라이선스의 연구용 평가. SS3DM은 CARLA 기반 GT mesh로 thin 구조/가림·complete geometry의 합성 sanity, KITTI-360은 주행 LiDAR+trajectory로 길이·정합 검증(보행용 근거리 도메인과 다름). 데이터셋의 원본 권리와 벤치마크 코드 권리를 따로 기록한다. [ETH3D](https://www.eth3d.net/datasets) · [SS3DM 평가 코드](https://github.com/THU-LYJ-Lab/SS3DM-Benchmark) · [KITTI-360](https://www.cvlibs.net/datasets/kitti-360/)

### 이번에 수행한 무료 소형 검사

고정 커밋의 `scripts/seine_alignment.py`를 읽기 전용 사본으로 가져와 NumPy 2.3.5 CPU에서 `fit_pose_alignment`를 실행했다. 입력 8개는 x=0…7의 synthetic 물리 중심, identity orientation. 기준 pose는 scale 1.25, +Z축 90° 회전, translation [3,4,5]로 구성했다. 기존 gate와 함수 출력만 관찰했다.

| 조작 | 기대 판정 | 이번 결과 |
|---|---|---|
| 8개가 동일 similarity를 지지 | PASS | PASS, scale 1.25, 8/8 inlier, held center 최대 약 1.42×10⁻¹⁵ refStep |
| held ID 1의 Z를 reference 단위 +0.5 이동 | held gate가 실패해야 함 | FAIL, 전체 7/8 inlier여도 held error 0.4 refStep |
| 8개의 source center를 동일 위치로 설정 | 양의 scale을 관찰할 수 없음 | ValueError, degenerate camera-center baseline |

합성 검사는 기존 join 코드가 단순 좌표 round-trip과 퇴화를 처리한다는 결과다. 실제 센강 경계의 독립 정확도는 측정하지 않았다. 복제 방법은 `src={str(i):eye(4)}`의 각 pose에 `pose[0,3]=i`, `ref={k:transform_pose(p,T)}`를 구성한 뒤 두 dictionary를 위 함수에 순서대로 전달하면 된다. [실제 함수](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/scripts/seine_alignment.py)

**동일 중심의 방향 수를 늘리는 합성 검사(이번 확인).** NumPy에서 표적 `P=(0,0,10)`을 보는 세 단위 월드 광선 `d_i`로 `A=Σ(I−d_i d_iᵀ)`를 구성했다. 모든 중심이 원점이면 같은 표적의 월드 광선이 겹쳐 `rank(A)=2`, 최소 고윳값 0으로 깊이는 미결정이었다. 중심을 `(−1,0,0), (0,0,0), (1,0,0)`으로 옮긴 두 번째 경우 `rank(A)=3`, 최소 고윳값 0.019802, `A·X=Σ(I−d_i d_iᵀ)·C_i`의 최소제곱 해는 `(0,0,10)`이었다. 입력은 노이즈 없는 합성 ray다. 실제 촬영의 pose·depth 오차는 P1/P2에서 별도로 평가한다.

## 4. 비용과 확장성

**형식별 비용 분모.** 아래 금액표는 기존 센강 멀티 360 샷의 외관이 이미 있는 경우에 적용한다. 새 촬영 형식에는 실측 전 동일 단가를 적용하지 않는다. 프레임 수와 방향 수에 따른 예산은 `decodePixels=Σ(width×height)`, `densePixels=Σ(selectedViewWidth×selectedViewHeight)`, `candidatePairs`, `storedBytes`, `billedImageTokens`로 추적한다. 예를 들어 60초·30fps 영상에서 전체 1,800 프레임을 훑어 키프레임 30개를 남긴다는 **가정**이면 일반 영상 1방향은 dense 30뷰, 360 영상에서 필요한 3방향만 쓰면 90뷰다. 같은 위치의 360 정지 사진 30장도 같은 방향 정책이면 90뷰이며 실제 사진 해상도와 decode/I/O는 따로 측정한다. 90뷰를 VLM에 전부 전송하지 않고 같은 ROI·토큰 예산으로 추린다. 형식별 계산 시간과 품질을 얻기 전 GPU 달러나 원가 우열은 미확인이다.

**계산 기준.** USD, warm appearance가 있는 제품 1회, 저장 1개월·1회 전달. 로컬 GPU/MPS 점유의 내부 환산 $1/h, CPU 렌더·패키지 $0.20/h, 저장 $0.025/GB-month, egress $0.08/GB, 숙련 검수 $40/h는 비교용 **가정**이며 클라우드 견적·실지출이 아니다. 로컬에서 외부 전송하지 않으면 egress 청구는 0이다. 일반 CPU geometry가 가속기와 같이 실행되는 시간은 M 장비 점유에 포함한다. R은 그 외의 비중복 렌더·패키지 점유다. 캡처 출장·장비 구매·개발비·부가세는 별도다.

LLM 단위 1회는 **텍스트 입력 2k + 이미지 입력 환산 2k + 청구 출력 1k**. 원본 영상은 로컬 keyframe selection하므로 영상 자체 업로드는 0, reasoning 포함. GPT-6.2 Astra short-context standard 시나리오 $8/M input, $40/M output ⇒ **$0.072/회**. 이미지 토큰은 해상도·detail별 실제 usage로 바꿔야 한다. cached input 할인은 적용하지 않았다. 재시도 reserve는 장비·렌더·LLM 합의 20%, 저장·전송·인건비는 별도. [공식 모델 가격](https://developers.openai.com/api/docs/models/gpt-6.2-astra)

| 범위 | 장비 h / 렌더 h | 호출 수 / 이미지 입력 k토큰 | 저장 / 전송 GB | 사람 분 | 장비+렌더+LLM | retry | 저장+전송 | 사람 | 합계 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 단일 구조물 | .06 / .04 | 1 / 2 | .08 / .03 | 8 | $.140 | $.028 | $.004 | $5.333 | **$5.51** |
| 10m | .28 / .15 | 3 / 6 | .40 / .12 | 25 | $.526 | $.105 | $.020 | $16.667 | **$17.32** |
| 100m | 2.2 / 1.0 | 15 / 30 | 3 / .8 | 120 | $3.480 | $.696 | $.139 | $80.000 | **$84.32** |
| 1km | 19 / 8 | 100 / 200 | 25 / 6 | 900 | $27.800 | $5.560 | $1.105 | $600.000 | **$634.47** |

`total = 1.2 × (M_hours + 0.2 × R_hours + 0.072 × calls) + 0.025 × GB_month + 0.08 × GB_out + 40 × review_minutes/60`. 표의 장비 시간은 geometry kernel 실측이 아닌 부하 예산이다. 절감률 가정은 10m prototype 3회 판단→100m 15회→1km 100회, 사람 분/m 2.5→1.2→0.9로 완만히 감소한다는 것이다. 초기 검수 8분/객체는 선택·import·검증을 포함한다. 캘리브레이션 없는 많은 구간에서 ‘수정 불가’ 시간을 누락하면 손익 자체가 무의미해진다.

**민감도.** 1km에서 사람 분만 절반/2배이면 약 $334/$1,234, 호출만 10배이면 약 $712, API 호출 전부 생략하고 동일 시간을 쓰면 약 $626. 방정식으로 10m에서 planner 3회 추가 비용(재시도 포함)은 $0.2592, 검수 $40/h 기준 약 23초 절감으로 이 비용만 상쇄한다. 추가 렌더/검증·설계비는 별도로 상쇄해야 한다. 장면마다 SceneAnything 중앙값 출력비 $47 수준이면 100개 작업에서 출력비만 $4,700이다. 서로 다른 작업 단위의 단가이므로 이를 예측 원가로 쓰지 않는다. [SceneAnything 비용 분모](https://arxiv.org/html/2611.25340v1)

**cold 경로와 연산 근거.** 006까지 기존 native wrapper 누적 15,015초 안팎, 약 4.17시간. 첫 58m 창의 SfM 57.83s, DAV2 71.92s, fusion 18.25s, train 1,018.29s. 이후 일부 창 학습 5,511.63s. 기존 캐시의 train 생략 비중은 이 첫 창 네 단계 합에서 약 87%이며 다운로드·패키징·새 메시·사람까지 포함한 전체 절감률은 아니다. 1km를 새로 만들면 약 40m 순증/창 가정에서 약 25창, 관찰 범위 993~5,512초/창 적용 시 **GS 학습만 약 6.9~38.3h**를 추가할 수 있다. 현재 기록상 보존된 GS는 377m 미만이므로 1km 전체가 warm이라는 표의 전제는 현 보유분만으로 충족되지 않는다. 새 캡처/audit, SfM·depth·권리, 저장/전송은 추가 산정. 온디바이스 캐시는 overlap 8/24의 160/480 depth 적중을 실제 관찰했다. 저장은 raw/source·recomputable cache·delivery·보존 기간을 분리한다. [센강 창별 영수증](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/SEINE_FULL_ROUTE.md)

**측정 로그.** run마다 `arm,caseId,splitHash,coldWarm,hardware,wallSec,deviceSec,rssBytes,unifiedSampleBytes,inputTextTokens,inputImageTokens,billedOutputTokens,retryCount,renderSec,retainedBytes,egressBytes,humanActiveSec,success,reason`를 남긴다. 반복 구조 reuse·모델 routing·동시 실행으로 단축된 wall time와 실제 device-hours를 별도 합산한다. 임계 gate 통과를 위해 불리한 실패 사례나 검수비를 분모에서 빼지 않는다.
