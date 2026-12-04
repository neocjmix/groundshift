# 실행서 · 독립 Codex 세션용

이 문서의 X00~X12는 [계획](00-CAMPAIGN-PLAN.md)의 실험 ID다. 아래 파일 경로에서 `reference/`와 `baseline/`은 이 문서가 있는 디렉터리 기준, `data/jobs/`와 `scripts/`는 GroundShift repo 기준이다. 예시 명령 중 `verify_handoff.py`와 동봉 난간 생성기는 이 디렉터리에 있다. 새 실험 runner는 다음 세션이 구현한다.

## X00 · 첫 실행과 실제 데이터 찾기

1. 저장소 루트에서 `python3 docs/atlas-campaign/verify_handoff.py`와 `python3 docs/atlas-campaign/verify_handoff.py --list`를 실행한다. 기존 Git 변경과 output 경로를 확인해 기록한다. 저작물/원본을 통째로 커밋하지 않는다. 방해 없는 새 worktree 또는 독립 연구 폴더에 작은 harness·보고서를 둔다. 기존 serving/watcher와 data cache는 읽기 전용이다.
2. 기존 checkout이 있으면 `git cat-file -e c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca^{commit}`로 기준을 확인한다. 별도 clone이 필요하면 사용자에게 이미 열린 경로·연결 권한을 사용한다. 최신 checkout을 쓰면 `git diff <기준SHA>..HEAD -- scripts docs`로 input·좌표·train·권리 규약 변화를 기록한다. access 실패는 경기 전체의 중단 사유가 아니다.
3. 먼저 `data/jobs/paris-streaming-20261107`, `data/jobs/tourist-streaming-20261107/route.json`와 `hd-initial/`, `data/jobs/seine-full-20261107/`를 읽기 전용 검사한다. 입력 위치가 configurable이면 사용자가 연결한 저장소·데이터 폴더에서 알려진 basename으로 찾는다. 실제 존재·표본 SHA·decode 성공을 표시한다. Python/FFmpeg·PyCOLMAP·Brush·MPS/CUDA·Blender·CPU·RAM·남은 디스크와 모델 hash를 수집한다.
4. 가용 입력마다 `captureId,sequenceId,profile,epoch,projection,stitch/stabilization,K/distortion,PTS/timeBase,gyro/GPS quality,rights,originURI,sha256,bytes`를 저장한다. 모르면 `null`. 가상 crop의 parent와 pose/GS가 참조한 실제 sample 목록을 별도 저장한다. 단순 파일명·컨테이너 ID로 독립 샷 수를 세지 않는다.
5. 비교할 모델 버전은 이날 공식 paper/code/weight card로 확인한다. 신규 challenger는 **실제 야외 또는 유사 입력의 근거, 같은 정보 접근권, retrievable checkpoint, 실행 가능한 장치/메모리, 사용 조건, 동등 추론 비용 기록 가능**이 갖춰진 최우선 후보를 기하 1종·외관 1종까지 선택한다. 근거 URL·commit/weights hash·선택/제외 이유를 남기고 dev 결과를 보기 전에 후보군을 닫는다. 설치 실패는 비슷한 모델로 조용히 치환하지 않는다.

### 데이터 조달 순서

| 자료 | 취득·확인 순서 | 어떤 실험까지 가능한가 |
|---|---|---|
| 센강 첫 24장 | 로컬 원본 우선. 없으면 `baseline/seine-pins.json`의 publicBase 아래 `route.json`과 `acquisition.json`을 받아 **원본 응답 바이트 SHA** 검증. 876개 중 firstIndex 180에서 24개인 rank 988~1011과 실제 ID를 대조. acquisition entry의 원본 체크섬·크기·decode를 확인한다. 섞이는 로컬 캐시는 별도 경로로 격리. | 원본+분할 가능한 관측이면 X02 및 단일 구조물 실험. 운영용 RAD/SPZ만 있으면 warm 외관/서빙 검사. 목록만 있으면 historical-only. 이번 설계 세션에서 publicBase의 live JSON 응답은 확인되지 않았으므로 해시가 맞기 전 성공 처리하지 않는다. |
| 센강 메타데이터 복구 | hosted 응답이 실패하면 [TOURIST_STREAMING.md](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/TOURIST_STREAMING.md)의 API 요청을 `baseline/paris-seine-query.json` 및 provenance와 함께 실행한다. 공식 script `prepare-tourist-route.py`, `acquire-tourist-route.py --first 180 --count 24`의 **도움말과 출력 경로를 먼저 확인**하고 새 폴더를 사용한다. 과거 첫 24장 합계 202,545,787바이트. | upstream 순서/원본 바이트가 바뀌면 같은 역사 실험 복제로 표기할 수 없다. 새 ID·hash로 `seine-reacquired` cohort를 만들어 자체 strict 비교를 계속한다. 원래 006의 104장을 확인할 수 없는 구간은 누락으로 남긴다. |
| 도시/야외 독립 metric reference | [ETH3D courtyard 공식 자료](https://eth3d.ethz.ch/datasets). 38장 outdoor, undistorted JPG 약 0.5GB, eval scan 약 0.2GB, occlusion 약 0.1GB로 장면 하나만 취득. 링크 이름·조건·archive checksum/digest 확인. scan·visibility reference를 별도 scorer 경로에 둔다. 보정된 카메라를 사용하면 `posed_rgb` 트랙으로 등록한다. | X03 metric scorer 및 A의 geometry 성능. 원본 센서 M/P/V의 대체품으로 집계하지 않는다. 연구 데이터의 원본·부산물은 제품 패키지와 분리, 허용 범위는 원문·동봉 조건 확인. |
| 실제 연속 360 영상 | 보유·연결된 이동 원본을 우선한다. 공개 fallback은 [The Old Ghost Road](https://commons.wikimedia.org/wiki/File:3-mins-in-360_on_The_Old_Ghost_Road.webm), 360 New Zealand Ltd, 4096×2048·3분45초·약 828.5MB·CC BY-SA 3.0. 원본 파일 링크로 라이선스/출처 보관 후 컷 없는 이동 구간·유효 시차를 사전 규칙으로 검사한다. 적합한 토막이 없으면 기각한다. | 형식/시간의 X04, 비도시 야외임을 표시. 산업/도시 native 순위나 독립 GT에 포함하지 않는다. [OverMaps-360_50](https://data.ovr.ai/360)은 gated NC 연구용 후보로만 남긴다. 연락처 제출·신규 계약·유료 취득 없이 기존 적법한 사본이 있는 경우에만 검토한다. |
| 실제 M/P/V 및 혼합 촬영 | 보유한 같은 거리의 파일을 실제 모드·경로·시점별로 확인한다. 없으면 아래 촬영표를 반환하고 X05/X09 native 셀은 `BLOCKED_NEEDS_CAPTURE` 사유로 기록한다. 실제 남은 paired subset은 처리한다. | 실제 카메라 구매/촬영 선택을 판단할 수 있는 유일한 기본 트랙. P의 영상을 재인코딩하거나 V를 잘라 native P/M으로 바꾸는 것은 허용하지 않는다. |

대량 다운로드 전에 작은 metadata와 가용 용량을 확인한다. 접근 자체가 막히면 이미 연결된 다른 원본·독립 데이터·합성 순서로 수행한다. `docs/SEINE_FULL_ROUTE.md`의 과거 배포/연장 절차는 이 연구 캠페인의 실행 명령이 아니다. 좌표/권리/메시·3DGS 원래 규약은 [연구 근거 장부](reference/07-sources-evidence.md)에 모아 두었다.

## 반복 촬영 카드 · native 자료가 부족한 경우

한 블록은 같은 장소·날씨 시간대·대상·대략 같은 카메라 높이/거리의 **10~20m 길**이다. 처음엔 외벽·난간·개구부가 있는 두 블록에서 각 3개 이상 객체를 지정한다. 본확증에서는 장소·별도 촬영 회차가 독립인 블록을 추가한다. 같은 건물의 연속 클립을 서로 다른 장소 표본으로 세지 않는다.

| 모드 | 현장에서 하는 일 | 기록할 교란 |
|---|---|---|
| M 일반 단안 영상 | 동일 방향으로 걷되 정면 장거리만 찍지 않고 사전 정한 측면 yaw 정책으로 벽/난간을 계속 본다. 줌 고정, 실제 지원되는 frame rate/노출·lens 변경을 기록. | 해상도, FOV, pixels/degree, rolling shutter, EIS, 모션 블러, 촬영/준비 분 |
| P 다지점 360 사진 | 같은 경로 표식에서 native still로 멈춰 촬영. 제안 기본 간격 1m, 0.5/2m는 가능한 원본에서 하위표본 또는 별도 take. 10m trial에서 실제 다른 중심 수·중첩을 남긴다. | 정지 시간, HDR 다중 노출·stitch, 근접 seam, 샷 간 조명/보행자. 기존 센강 간격은 사후 변경 불가 |
| V 이동 360 영상 | 동일 route의 continuous native 원본과 가능하면 stitch 이전 자료·gyro를 보존. 고정 높이로 걷고 움직임 정보/시간축을 유지한다. | bit rate, PTS, stabilization, 실제 방향당 해상도·움직임 노이즈, seam 방향 |
| 혼합/독립 참조 | 먼저 단일 모드를 확보한 뒤 360 wide + 실제 M 근접 패스 등 같은 epoch의 조합. 별도 사선 패스 또는 기준 사진을 scorer 전용으로 남긴다. metric 제품은 맞춤에 사용하지 않은 실제 길이·check point·통행 probe 또는 scan도 확보한다. | 장착 offset/시간차, 취득/이동/후처리 노동, 참조 취득 시간. 가까이 다가가 늘어난 픽셀/시차를 별도 요인으로 표시 |

가능하면 동시 탑재하되 각 센서 외부 보정을 기록한다. 한 카메라가 video/still을 동시에 못 찍으면 동일 경로를 반복하고 세 블록의 모드 순서를 MPV/PVM/VMP로 교대한다. 진짜 측량 규모가 없으면 표식 거리·높이의 측정 불확실성을 기록한다. 시간 동등 비교에서는 가장 짧은 모드에 맞춰 모두 잘라 동일한 **현장 분** 한도로 비교하고 남은 품질과 coverage를 본다. 동일 처리 예산 비교에서는 모든 관측을 받을 수 있지만 같은 장비 시간·토큰 cap에 맞춘다. 날짜·장치 차이가 모드별로 완전히 묶였으면 결과는 그 장치/촬영 프로토콜의 운영 순위다.

## 비교 셀 전개

[실험 셀 파일](trial-matrix.csv)의 각 행에 실제 case·capture profile·제품·split·seed·예산을 연결해 고유 work item을 만든다. `LOCKED_SINGLE`은 해당 질문에 앞서 dev에서 고정한 단일 입력, `RESCUE_INPUT`은 탈락 후보 한 종, `AVAILABLE_ROUTE`는 그 규모에서 실제 가용한 입력이다. `comparator_hint`가 비어 있으면 기준선 또는 해당 과제의 단독 feasibility다. 존재하는 같은 block의 부모·정보량 일치 대조군을 우선하고, 비교자가 없더라도 독립 절대 측정은 수행한다. GV와 posed GP가 서로의 실행 필수조건은 아니다. X09 혼합의 두 부모 모두가 있으면 반드시 양쪽에게 비교하고, 셋의 조합은 모든 가능한 두 입력 조합을 하나씩 제거해 본다.

처음엔 센강 한 물체에서 핵심 A0/A1/E0와 관측 가능한 포즈·외관을 실행한다. Stage 2에서 대표 객체마다 가능한 다른 셀을 sparse하게 전개한다. 같은 E1/C·F 후보가 같은 연산이면 run ID를 재사용한다. 자동 검수 없는 옵션을 기다리느라 A0가 정체되지 않게 한다. 생략한 행도 셀 ID와 이유를 남긴다.

## X01~X05 · 독립 관측·형식 실험

- **X01.** 동봉 PLY fixture를 검사한 뒤 알려진 plane·난간 틈·정적 점을 가진 별도의 합성 원시 장면/카메라에서 world→pixel→ray, 회전만 한 샷의 깊이 미결정, 다른 중심으로 삼각측량 복구, 알려진 오차를 넣으면 점수 악화, 가려진 뒷면 unknown, train/test crop 누수 차단을 시험한다. 같은 renderer·Gaussian으로 만든 self-score는 현장 성능 표에서 제외한다.
- **분할.** 보류할 물리 위치/연속 시간·재방문 유사 구간을 split manifest로 동결하고 이후 SfM/BA, depth, GS, prototype, agent에는 train만 제공한다. dev는 tuning·후보 선택, sealed test는 최종 평가자에게만 제공. 최대 시간 receptive window·near-duplicate의 guard band를 기록한다. 실제 다른 시각을 3개 이상 train, dev 1, test 2개 중심 이상 확보하는 것을 작은 ROI의 출발선으로 한다. test PnP는 고정 train map으로 localization만 하고 등록 실패도 분모에 넣는다. 영상 전체 SHA의 동일성만으로 전부 같은 관측이 되지 않는다.
- **X02.** 센강 첫 창에서 결과 보기 전 외벽+반복 창 또는 난간 1개를 고른다. 사례 테이블에 기각한 위치도 남긴다. P에서 사전 고정한 진행/측면 방향 하나를 골라 PM 생성. P와 PM에 같은 중심, 공통 ROI 유효 각해상도, 원본 split, 최대 연산을 적용한다. common ROI 오차·전체 사전정의 대상 coverage를 함께 보고한다.
- **X03.** reference scan과 카메라 규약을 검사한다. 정합은 별도의 train/control로 한 번만 하고 method마다 test scan에 ICP를 반복하지 않는다. visibility·unknown mask를 적용하고 점→면/면→점 양방향과 GT 없는 경우 상대거리 보고가 다른 열로 나오는지 확인한다.
- **X04.** 움직이는 연속 360 원본에서 한 take·구간·시각표·FOV/yaw를 동결한다. t0는 현장 거리 또는 추정한 기선으로 희소 위치를 고른 시각표, t1은 t0+실제 중간 시각이다. (i) RM(t0) vs RP(t0)로 화각, (ii) 동일 RGB·메타데이터·동일 runner의 RP(t0) vs V(t0)로 null control, (iii) V(t0) vs V(t1)로 시각 수, (iv) **동일 V(t1)**에서 timestamp/sequential matching을 켜고 끄고 동일 candidate-pair 한도로 시간 추적 효과를 본다. 값싼 추적 프레임과 dense keyframe 수를 분리해 로그한다. 무차이 대조 실패 시 식별자/decoder/숨은 전처리를 조사하고 동일성 복구 전 효과 판정은 보류한다.
- **X05.** 실제 M/P/V에서 같은 시설물·공통 held-out reference와 같은 output 과제를 사용한다. ① 각 장비 기본 품질/동일 경로 ② 같은 capture minute ③ 같은 처리시간 또는 pixels/degree를 맞춘 표를 분리한다. subset과 실제 native 품질을 같은 열에 섞지 않는다. 별도 native capture가 없는 경우 X04로 X05를 대체하지 않는다.


### X02 추가 비교 · 촬영차량 잔상

**기준 상태.** 센강 첫 24장 기록은 ERP 세로좌표의 약 하단 22%를 depth seed 및 GS loss에서 제외한다. 기준 코드의 PyCOLMAP feature extraction에는 이 마스크 인자가 없고, tangent crop의 depth 보정 anchor를 고르는 단계에서도 차체 마스크를 확인하지 않는다. 고정 밴드는 보정 계산이 끝난 뒤 조밀점을 생성할 때 적용된다. 과거 도로/차량 번짐과 사용자가 본 중앙 잔상은 관찰 사실이다. 차체, 다른 이동 차량, 원본 스티칭·블러, seed 오염, 포즈·타일 경계 중 원인을 데이터로 판별한다. 첫 창 규칙의 전 구간 적용 여부는 실행 환경의 config/hash로 확인한다. [과거 캡처 기록](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/PARIS_STREAMING.md#L16-L34) · [마스크 생성·전파](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/scripts/paris-pipeline.py#L148-L175) · [SfM 입력](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/scripts/estimate-panorama-poses.py#L198-L204)

1. 최초 24개 원본 중 잔상이 보고된 10~20m를 골라 ROI를 기록한다. 학습은 주변 문맥과 캠페인의 최소 train/dev/test 물리 중심 수를 만족할 만큼 창을 넓힐 수 있다. 분할은 crop 생성 전에 수행한다. 원본, 하단 마스크, 렌더 3장을 같은 방향으로 겹쳐 차량 지붕·보닛·리그가 여러 물리 위치에서 같은 카메라 방향에 머무는지 본다. 위치가 바뀌는 주차/통행 차량과 지면에 얹힌 그림자·반사·스티칭 블러는 별도 라벨이다. 도로 전체나 자동차 클래스 전체를 일괄 삭제하지 않는다.
2. 첫·중간·끝과 차량 윤곽이 달라지는 train 표본에 차체 polygon을 기록한다. 같은 rig에서 윤곽이 안정적이면 한 장의 방향 마스크를 재사용한다. 안정화·스티칭·회전이 바뀌면 원본별 pose/회전으로 정렬하거나 짧은 구간별 수동 보정을 한다. 보류 표본의 수동 윤곽은 평가 전용이다. 원본 색상은 보존하고 별도 이진 PNG를 nearest-neighbor로 동일 광선에 투영한다. 경도 이음·nadir·crop 회전·리사이즈에서 overlay를 확인한다. 적용 전후의 관측량을 세고, 다중 시점에서 실제로 깨끗한 도로를 본 ray만 복원에 쓴다.
3. **X02-06, 현행 기준선.** 현재 적용된 하단 밴드와 실제 seed/loss 설정을 복제한 짧은 train-only GS를 만든다. 카메라, sparse/depth, seed, 해상도, 학습 step, 검증 시점, 모델 및 마스크 버전을 동결한다. test를 본 과거 snapshot은 별도 warm 진단이다.
4. **X02-07, 후처리만.** 06의 똑같은 PLY 복사본에서 다중 시점의 차체 실루엣·깊이·가시성으로 지지되는 잔상 후보만 지운다. 차선/연석과 충돌하면 보류한다. 실측이 없는 노면은 채우지 않는다. PLY나 동등한 편집 가능한 GS만 있고 원본이 없으면 warm 비교만 수행한다.
5. **X02-08, 사전 제거.** 06과 같은 포즈로 기존 무효 밴드에 차체 마스크를 더한다. 오염 ray를 sparse track/초기점에서 제외하고 살아 있는 별도 중심의 지지를 다시 세며 depth anchor·보정·fusion·초기 Gaussian·Brush 학습 loss까지 전파한다. 마스크는 결측 신호다. 합성색이나 검은 RGB를 정답으로 주지 않는다. 동일 RGB로 저장해 둔 원시 상대-depth 예측은 재사용할 수 있다. mask에 의존하는 보정값·seed·GS는 새 hash로 만든다. 작은 fixture에서 masked RGB만 바꿨을 때 유효 학습 손실과 seed가 바뀌지 않는지 검사한다(이 검사는 학습 소비 단계에서 raw-depth/포즈를 고정). 마스크가 backend에서 무시되면 행을 실패로 남긴다.
6. **X02-09, SfM부터 재정합.** 차체 내 feature/track 오염이 남거나 08의 포즈 품질 기준이 깨지면 같은 마스크를 6개 SfM crop에 투영해 feature 추출 전부터 재실행한다. geometry는 동일 train/control로 정렬하고 sealed test 포즈에 재적합하지 않는다. 08과 비교해 등록률·reprojection·잔상·보존율과 추가 시간을 기록한다. [COLMAP feature mask의 경로·극성 규약](https://colmap.github.io/faq.html#mask-image-regions)
7. 작은 구간·동일 step으로 시작하고 X02 전체 3h cap을 적용한다. 첫 창의 전체 8k 학습을 기본으로 반복하지 않는다. 캐시 키에 source·projection·rig group·mask policy·split·pose·trainer hash를 포함한다. 산출물은 source별 mask/overlay, 기준선/후처리/사전제거 동시점 렌더, 가시 노면과 unknown 지도, 기준선 대비 지표·원가다. 셀 실패나 원본 미확보 상태라도 006의 서비스·기존 PLY를 수정하지 않는다. [판정 기준](02-DECISION-RULES.md)

## X06~X09 · 방법·상호작용·결합 실험

| 단계 | 최소 실행 순서와 증거 |
|---|---|
| X06 모델 | 먼저 A0→A1, E0, warm D1로 과제별 기준선. 기하 한계는 A2(예: pose-conditioned DA3-Small), 외관 기반 기하 가능성은 D0. B는 같은 RGB에 외부 K/pose·depth·mask·다른 결과를 주지 않는다. C는 A1과 관측을 공유하고 E0/E1은 같은 template pool에서 selector만 교체한다. B가 한 경우의 프롬프트를 바꿔 test에 맞추지 않는다. 허가된 추가비용 없는 모델/격리된 입력이 없으면 해당 arm만 미실행, 이유와 할당 정보량을 표기. |
| X07 중간·최종 결합 | 동일한 train candidate pool을 캐시. dev 최강 단일 → 같은 입력 균등 TSDF(F0) → patch별 완성 결과 선택(F1) → 깊이·윤곽·primitive 공동 적합(F2) → 어려운 영역만 추가 추론(F3). 각 행에 계보, 제외 ray, 단위·가림·경계·단일 owner를 기록. 물체 앞/뒤의 상이한 깊이를 평균내지 않는다. 증거가 부족한 경우 대안 또는 unknown을 유지한다. |
| X08 splat | GL은 literal, GP는 LLM 절차 코드, GR은 고정 원통 규칙, GV는 posed image→Gaussian 전용 모델. 0 step/동등 splat 수(예: 64·256)와 각 모드 고유 허용 수를 분리. 이어 원래 seed·규칙·VLM의 XYZ+RGB를 동일 Brush와 동일 초기 점 수로 0/500/2,000 step, 통과한 소형 ROI만 8,000 step 또는 동일 시간 종료점. full 속성 GW는 실제 backend round-trip 검증 뒤 별도 실험. 생성·정합·재시도까지 총시간에 포함. 복원한 실루엣, 생략한 봉, PLY size와 편집 후 GS 잔상 비교. |
| X09 혼합과 구제 비교 | 단일 native M/P/V를 먼저 동일 A0 또는 E0로 비교한다. 구매/촬영 후보에서 최상 단일 2개 이내 + 다른 정보유형 1개를 **dev 탐색용**으로 남기고, 2개 서로 다른 복원 계열에 교차한다. 혼합 MP/MV/PV에 동일 baseline과 선두 방법을 적용하고, 실제 세 모드가 있으면 MPV도 평가한다. 추가 촬영의 이득은 `Q(M+V)−Q(V)`와 `Q(M+V)−Q(M)`처럼 양 부모 대비 계산한다. 같은 자료에서 예측한 depth를 추가 관측으로 중복 계산하지 않는다. frontier 밖 후보도 다른 계열에서 단 한 번 구제한 결과를 기록. |

저비용 화면에서 agent/확률 모델은 42로 1회, dev 대표 사례의 경쟁 후보는 42/43/44 세 번 시도한다. seed 미지원 모델은 request ID와 반복 3회의 범위를 표시한다. 독립 표본 단위는 시드가 아니라 촬영 블록이다. 미터 오차에 불리한 방법도 artist blockout의 검증까지 일괄 탈락시키지 않는다.

### X09-09~17 · 다른 시기와 촬영 위치를 같은 월드에 연결

[다중 세션 실행 규약](03-MULTI-SESSION.md)에 따라 낮 지도와 밤 영상, 두 날짜의 거리, 센강과 노트르담을 독립 paired set으로 실행한다. 같은 epoch의 X09-01~08과 결과를 섞지 않는다. 해당 자료가 없으면 독립 사례로 옮겨 가고 각 변환 edge의 등급과 이유를 남긴다. 빈 공간은 관측되지 않은 경로로 유지한다.

## X10~X12 · 확대·종료

- **X10**은 ≥2 타일, 실제 경계 ≥1을 포함하는 50~100m에서 dev 결선 후보와 incumbent를 실행한다. 표면 owner·겹친 창의 anchor·지면/난간 이음·객체 중복·GS 전환을 확인한다. 겹치는 과거 학습 창 전체를 strict라고 부르지 않는다. 타일 stitching 또는 drift가 실패하면 단일 객체/구간용 결론은 별도로 유지한다.
- **X11**은 X10을 통과한 제품만 `snapshot006` 첫 6창에서 확장한다. 기존 자산을 read-only로 가져와 새 폴더에서 경량 추론·검증/내보내기를 수행한다. 직접 볼 수 없는 256m와 1km를 소구간의 실측값처럼 쓰지 않는다. 1km는 고정비+실제 타일/겹침/예외율/사람 분포로 낮음·중앙·높음 추정만 허용한다. 봉인된 최종 시험이 실험 트랙별로 가능하면 256m 접근과 관계없이 X12 전 꼭 수행한다.
- **X12**는 [판정 계약](02-DECISION-RULES.md)의 표와 artifacts·각 단계의 종료 상태를 만든다. 재시작 지점, 실측을 바꿀 수 있는 최소 누락 자료(예: 같은 난간의 native P+별도 폰 영상, 독립 길이 두 개)를 특정한다. 촬영이 필요한 경우 다음 세션에서 바로 사용할 촬영 카드를 빈 실험 ID에 연결한다.
