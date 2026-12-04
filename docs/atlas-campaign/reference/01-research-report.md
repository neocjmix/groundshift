# 01 | 연구 결과와 기존 시스템 감사
**조사 기준 2026-12-04 KST.** ‘저장소 기록’은 실제 프로젝트가 남긴 실행 영수증·문서의 값, ‘논문 보고’는 저자가 발표한 값, ‘이번 확인’은 소스 열람 또는 소형 검사, ‘제안’은 앞으로 시험할 선택이다. 아래 행끼리 데이터·입력 조건이 다른 점수를 순위로 합산하지 않는다. 원본 위치·권리·열람 깊이는 [증거 목록](07-sources-evidence.md)에 있다.

## 1. GroundShift에서 이미 가능한 일

| 항목 | 확인한 구현·실험 | 재사용 또는 빈자리 |
|---|---|---|
| 버전·대상 | main `72c8b4d0`은 초기 CLI/뷰어 구상. `feat/local-viewer-reconstruction`의 `c8199d02` 트리에 실제 Python/TS, 증거 JSON, 배포 문서가 있다. 목표 장비 M2 Air 16GB. | 이 커밋의 경계와 함수에서 읽는다. 초기 README 예시를 실행 사양으로 삼지 않는다. |
| 수집 | 센강 남안과 인접 도로는 Immergis pour la Ville de Paris / Panoramax IGN, 2025-05-08. 12,288×6,144 ERP 원본 876장 6,521,351,364B 취득이 기록됨. 원본·가중치·상세 로그는 개발 장비 로컬. 베이징 9개 Mapillary 파노라마는 다른 실험이다. | 공개 소스 메타데이터·SHA·순서 재사용. 이번 작업에서 원본 876장의 현재 파일 상태는 확인하지 못했다. |
| 영상·프레임 | `prepare-video.py`가 FFmpeg/ffprobe로 시간 범위, FPS, long edge, 개수 상한, 색 변환 정보·출처·해시를 기록한다. 센강은 이미 촬영된 독립 ERP 사진이다. | 새 영상에는 블러/중복·시차 선별을 덧붙인다. 원본 ERP에서 재인코딩한 영상은 별도 관측으로 세지 않는다. |
| 카메라 | ERP당 512px·100° pinhole 6개 고정 rig, 해석적 내부 파라미터·같은 중심 회전, PyCOLMAP 4.2.1 CPU. 첫 창 24개 중심 144 crop 전부 등록, sparse 8,686점, 평균 0.596421px. | K·원래 왜곡·rig·SfM 보존. 저오차는 관측 점 재투영 진단이다. GPS가 pose를 만들지 않는다. |
| 깊이·융합 | 학습용은 중심당 768px·80°의 20방향 tangent RGB. ERP v>.78 nadir 제외. DAV2 Small MPS, 원본 예측 `r`에서 crop별 `Z=1/(a·r+b)`를 SfM에 적합. 첫 창 309/480채택, 171개 기각, dense+sparse seed 186,899점. | `fusion/report.json`의 fit/rejected와 Nx3 seed를 구분. 현 fusion은 seed 생성이다. TSDF surface·watertight mesh를 만들었다는 근거는 없다. |
| MVS·별도 진단 | 다른 거리에서 rectified stereo·SGBM/LR·색 일치와 3번째 실제 시점 검사. 선호 crop에서 291개 중 44개만 지지, 247개 미지지. 이는 작은 도로 영역에 대한 결과다. | 센강 전체에 dense MVS가 실행됐다고 해석하지 않는다. 해당 검증 알고리즘을 대조군으로 이식한다. |
| 3DGS·전송 | Brush 0.3.0 Metal, seed 42, SH1, 8k steps, 최대 800k, native PLY→SPZ와 Spark 2.4.0 chunked RAD. Railway 정적 viewer가 한 active와 한 incoming segment, 최대 14페이지/917,504 slots를 공유한다. | 외관·기존 Fly/경계·오류 시 이전 segment 유지. 3DGS 깊이, 알파, 화면 유사도는 별도 보조 증거다. |
| 분할·좌표 | 24개 파노라마 단위 창, 16개씩 전진, 8개 공유. ID+SHA로 공유 중심 및 방향 Sim(3). 전역은 baseline SfM arbitrary, viewer는 RH Y-up. `assetToWorld`와 segment transform 순서 명시. | 그대로 읽고 미터/지리 변환은 별도 등록. 직선 구간에서 중심만 쓰면 roll이 약하게 구속된다. |
| 실제 범위 | 006 = ranks 988–1091, 104장/6창/255.782957m. 009 = 988–1139, 152장/9창/376.806486m. 876장의 목표 경로는 2,185.31m. 다음 창 학습은 취소. | 006 고정. 009까지의 각 경계 desktop WebKit 왕복 기록이 있지만 전역 drift·physical iPhone은 별도 미검증이다. |
| 메시·품질 | 단일 GS용 `world.json`, 경로 보간, sphere/tangent·객체/배경 표현 실험은 있다. 센강 전체의 미터 인증 표면, semantic editable mesh·검증된 collider 생성·배포 기록은 찾지 못했다. | 메시 제작과 독립 평가만 신규. 실제 기록에 차량 잔상·도로 smear·파사드와 가는 기둥의 왜곡이 보인다. |
| 병목·의존 | 한 창 Brush wrapper 약 993~5,512초 수준으로 변동. 480개 NPY 1.133GB/창, baseline lossless 0.533GB. 일부 창에서 160/480 crop 재사용. MPS/RSS/footprint 구분. Railway는 뷰어, 학습은 로컬이다. | 기존 archive·PNG 복원·SHA cache·원자적 export 활용. 독립 holdout이 새로 요구되는 실험에서는 해시가 같아도 학습 계보가 겹치면 사용할 수 없다. |

[센강 전체 기록](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/SEINE_FULL_ROUTE.md) · [첫 창 GPU/CPU 기록](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/PARIS_STREAMING.md) · [깊이 보정 코드](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/scripts/paris-pipeline.py) · [세 번째 시점 검사](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/ROAD_THIRD_VIEW.md)

### 이미 해 본 모델 비교

베이징 실험은 동일한 8개 물리 중심, 96개 실제 512px crop, 동일한 pose·seed budget·Brush 설정에서 결과 **렌더링**을 비교했다. 보류한 물리 중심 pano 5의 RGB는 추론·GS 학습에서 빠졌지만 전체 9장의 SfM은 사용했다. 아래 MAE는 6개 수평 보류 방향의 RGB 오차(0~255)다. 모델별 입력 투영·해상도·정합 자유도와 실제 학습 시간이 다르다.

| 실제 파이프라인 | 모델 추론(로드 포함) | Brush 8k초 | 보류 RGB MAE ↓ | alpha≥.95 범위 |
|---|---:|---:|---:|---:|
| DAV2 incumbent, 이전 실행 | 12.924s | 409.759 | 27.751 | 22.463% |
| DA3-Small, 기존 pose 조건, 12개 방향별 8뷰 | 66.516s | 1,367.028 | 28.531 | 19.353% |
| MoGe-2 Small | 142.559s | 508.599 | 27.587 | 20.973% |
| PanDA-Small, seed 수정 후 | 16.610s | 453.772 | 29.912 | 33.294% |

DA3-Small은 이미 M2에서 실행했다. 센강 파이프라인을 DA3로 바꿀 근거는 이 표에서 나오지 않는다. 반대로 이 표는 DA3의 구조면 추정 정확도가 낮다는 뜻도 아니다. 새 비교의 종속변수는 면 거리·coverage·보정 시간이다. 별도 1장 ERP 실험에서도 DA²/DAV2 대조의 326개 withheld sparse track 중앙 상대 radial 오차가 각각 .2563/.1377이었다. 단일 장소, 비독립 SfM 참조, 서로 다른 network resolution이라는 조건이 붙는다. [GroundShift 모델 선택 기록](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/MODEL_SELECTION.md) · [ERP 진단](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/PANORAMIC_DEPTH_P1.md)

### 촬영 형식에 따라 이전 결과를 어디까지 재사용할 수 있나

| 자료 | 확인된 근거 | GroundShift에서 검증할 가설 |
|---|---|---|
| 단안 일반 영상 | 기존 `prepare-video.py`와 FFmpeg 추출 경로가 있다. OpenSfM은 초기 영상 쌍의 회전만으로 설명되는 대응을 검사해 충분한 시차가 있는 쌍을 고른다. | 같은 외벽을 따라 이동하며 옆에서 찍으면 한정된 화각에 창틀·난간 픽셀을 집중할 수 있다. 전진만 하고 먼 정면을 찍으면 등록이 되어도 그 표면의 깊이는 약할 수 있다. |
| 여러 위치의 단안 360° 사진 | 센강 SfM은 파노라마 중심당 6개 가상 pinhole, depth/외관은 20개 tangent 방향을 사용한다. COLMAP도 panorama를 고정 rig의 가상 pinhole로 처리하는 예제를 제공한다. | 넓은 방향의 특징이 경로를 연결할 수 있다. 서로 멀리 떨어진 샷, 반복 창문, 차량 가림에서는 객체별 실제 지지가 줄 수 있다. |
| 단안 360° 영상 | Spherical Video V2는 구면 투영·stereo 표기를 정의한다. Insta360 X 계열 공식 문서는 가까운 물체·가는 선·움직임에서 stitching 오차가 생기는 사례를 명시한다. | 이동 영상은 가려졌던 객체를 다른 시간과 방향에서 포착할 기회가 있다. 셔터·압축·흔들림·seam 때문에 어떤 방향에서 사진보다 정확한지는 같은 구간에서 측정해야 한다. |

한 장의 구면 사진과 같은 순간의 구면 비디오 프레임은 투영·보정·픽셀을 맞추면 같은 기하 입력이 된다. 영상에 고유한 추가 정보는 **중간 시각의 실제 노출과 순서**다. 센강 정지 사진을 이어 만든 동영상으로 시간 연속 추적이나 실제 코덱의 영향을 검증할 수 없다. 스티칭된 구면 영상의 중심은 계산상 근사값이며 원본 어안 렌즈 두 개의 실측 간격과 캘리브레이션을 복원해 주지 않는다. [기존 영상 입력 문서](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/VIDEO.md) · [OpenSfM](https://opensfm.org/docs/reconstruction_module.html) · [COLMAP rigs](https://colmap.github.io/rigs.html) · [구면 메타데이터](https://github.com/google/spatial-media/blob/master/docs/spherical-video-v2-rfc.md) · [제조사 stitching 사례](https://onlinemanual.insta360.com/x5/en-us/troubleshooting/image/stitching)

### 여러 복원 결과를 결합한 실제 근거

**GroundShift 안의 선례.** 베이징 도로에서 과거 파노라마 4·5의 stereo로 얻은 291개 track을 다른 사진 쌍 5·6으로 다시 검사했다. 사전에 고른 방향에서 44개가 지지됐고, 동결한 깊이 보정법 세 가지 모두에서 유효했던 점은 39개였다. 기존 DAV2 거리 보정에 도로·SIFT anchor를 추가하자 새 stereo 기준과의 절대 상대 거리차 중앙값이 **0.42994% → 0.38384%**, P90은 **1.41611% → 0.75055%**로 줄었다. 개별 개선은 22/39였고 기존 보정에서 보류됐던 점만 보면 4/6이었다. 새 anchor만 쓴 방법은 그 도로에서 중앙값이 더 작았으나 과거 원거리 검사에서 47개 예측이 무효가 됐다. 포즈가 9장 전체에서 공동 추정됐고 독립 실측 거리도 없다. 이 기록은 어느 거리·표면에 어느 보정이 유효한지 나눠 볼 이유를 준다. [베이징 실험](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/ROAD_THIRD_VIEW.md) · [수치 원본](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/evidence/road-third-view-calibration.json)

**같은 입력에서 방법만 바꾼 연구.** SenFuNet(ECCV 2022)은 각 depth stream을 별도로 적분한 뒤 voxel 주변 특징으로 위치별 가중치를 예측했다. 저자의 Replica 실내 실험 표 3a(SGM+PSMNet, depth denoising 없음)에서 표면 F-score는 PSMNet 단독 56.20%, SGM 단독 57.71%, TSDF 결합 47.75%, SenFuNet 결합 69.83%였다. 두 방법을 실행했다는 사실만으론 개선이 보장되지 않고 충돌 처리 방식이 성패를 바꾼 사례다. GroundShift의 실외 데이터·원거리·카메라 포즈에 대한 전이 성능은 보고되지 않았다. PoC는 추가 네트워크 학습 없이 영역별 규칙으로 같은 질문을 시험한다. [논문 표 3과 4](https://www.ecva.net/papers/eccv_2022/papers_ECCV/papers/136920088.pdf)

## 2. 영상에서 편집 가능한 씬을 만든다는 주장의 범위

| 자료·입력 | 구현, 실험, 관찰 | GroundShift에 이식할 부분·제한 |
|---|---|---|
| **SceneAnything**, 연속 영상 | scene owner와 구성요소 author가 공유 camera/depth/segmentation에서 매개변수화 Blender 프로그램을 생성한다. checker·별도 visual judge·재사용 라이브러리. 100개 씬 전체, 직접-agent 비교는 30씬·101 input frames. LPIPS/DINOv3는 Ours .51/.76, GPT-6 Astra .69/.52, Opus 5.5 .66/.55. 영상 방식 비교는 모든 결과를 정렬할 수 있었던 10씬(실사 4/생성 6). novel DINO .53 vs Pi3-X .38은 가장 비슷한 원본 프레임과의 유사도. | 관측/추론 기록과 프로그램 재사용을 채택. metric GT가 없고 하나의 shot 단위다. 40씬 출력 토큰 0.9~5.6M, 저자 환산 $18~111, 중앙 $47, 입력·비전·렌더 별도. 저자 공개 예고와 실제 harness 배포는 구분. [본문 3~4절](https://arxiv.org/html/2611.25340v1) |
| **Thinking in Blender / SEIG**, 한 장 | geometry→material→composition/lighting의 generator/verifier, 전문 CV·미분 렌더링 없이 Blender code 수정. NeRF 합성 7씬×5뷰, 반사 materials 제외. 표 1 PSNR 13.58 vs VIGA VLM-only 12.33, SSIM .6881 vs .7122. GT mesh가 있으면 NDP와 ICP 중 Chamfer가 낮은 정합을 택해 기준 카메라 렌더. | 분해·편집성은 근거가 있다. 비강체 정합을 허용한 이미지 점수는 절대 위치나 축척 오차를 가린다. 초기 형상 오류가 뒤 단계로 전파되고 verifier 호출 비용이 든다. [본문 4.1~4.5절](https://arxiv.org/html/2606.02580v1) |
| **SceneRig**, 단일 RGB + 선택 K·metric Z | VLM이 수정할 물체·축을 고르면 backend가 bounded pose search, 지지면 추정·settling 수행. 44 simulator-grounded 장면 Table 2, global scale 정합 후 F1@10cm .93, SAM3D* .88. 논문 Table 1 stability는 5초 뒤 변위 50mm 미만·최종 속도 0으로 판정. 코드 `main.py`와 `pyproject.toml` 및 평가기의 산출물 존재 검사를 열람. | 접촉 검증·도구 분업을 차용. GPU/CUDA 12.6+, 여러 Python 환경, 약 150GB 설치, SAM 3·SAM 3D·SHARP·Isaac 등의 조건. 센강 외벽 절대좌표 또는 M2 동작은 입증되지 않음. [연구](https://arxiv.org/abs/2610.28585) · [코드](https://github.com/Red-Fairy/SceneRig) |
| **SceneCraft**, 텍스트와 에셋 | scene graph가 관계를 제약으로 변환하고 렌더·라이브러리 개선. 합성 질의 Constraint Score 88.9, BlenderGPT 5.6, graph 제거 3.2(원문 표 1). Sintel은 응용 예시. | 기존 창 prototype과 배치 관계를 재사용하는 설계 근거. 측정된 도시의 메시 복원 벤치마크에서 제외. [ICML 논문](https://proceedings.mlr.press/v235/hu24g.html) |
| **GPT-6 Blender Reconstruction**, 탁상 RGB | 코드/메타데이터/trajectory/렌더 2건. GPT-6 Astra **low**, Blender 5.2.1, MCP `4309a39`, 최대 5회, depth/SfM/registration 없음. JSONL 추출 스크립트는 세션 기록 가공. 고정 트리에 최종 .blend나 범용 video tracker는 보이지 않는다. | B군 실행기록 포맷의 사례. 모델·입력·저자가 바이럴 사례와 다르다. 기하 오차·야외 장거리 증거 없음. [코드와 실행 기록](https://github.com/anhao-zhang/gpt6-blender-reconstruction/tree/6fc99fd3ef08be976909713ef181e34192bb3436) |
| **ref2scene**, 기준 사진 | Claude Code가 뷰 프롬프트를 쓰고 사람이 ChatGPT 이미지와 Tripo를 거쳐 모델을 넘긴다. `r2s/camera.py`가 사람이 지정한 선/landmark에 카메라를 맞춘다. lobby camera report RMS 1.04px, 최악 6.41px, 초점 1746±111px 경고. | 입력 근거를 넘길 때마다 검사하는 방식은 적합하다. 사람의 카메라 annotation과 합성 뒷면이 포함돼 자동 실측 대조에서는 제외. [코드·사례](https://github.com/starryark/ref2scene/tree/eed01e68529760a8db389d053c9df8744f5c17ba) |
| **OpenAI 공식 영상**, 실내 영상 프레임 2장 | 2026-11-17 OpenAI 채널. Codex·GPT-6.2 Astra로 방의 Blender 세트와 조명·배경을 변경. | 편집과 출력 형태의 사례. 카메라 GT·비용·반복 분포·실외 평가 미공개. [공식 영상](https://www.youtube.com/watch?v=tKoDPOrLMX0) |
| **S2Bench**, 등록된 point cloud | 실공간 128씬·1,028회, 전문가 reference, 45분 예산 Rhino 환경. R5(5cm coverage) 최고 95.6%, 의미 mIoU 최고 63.2%, 모든 규칙 동시 통과 최고 37.5%. 각 최고 모델이 다르다. 정합된 scan과 클래스 목록에서 시작한다. | 편집 가능한 CAD/BIM 형태를 얻어도 관통·잘못된 지지면·spec 불일치가 남는다. 지오메트리/semantic/접합 성능을 분리할 근거. [저자 프로젝트](https://tumcms.github.io/S2Bench.github.io/) |

### 실제 계기의 출처 추적

요청에 나온 Instagram 계정의 해당 게시물·원댓글 permalink는 독립 확인하지 못했다. 한편 동일한 설명과 금액이 있는 **Ryan Schmidt (@rms80)의 2026-12-03 17:00 UTC 게시물**과 작성자 답글을 공개 미러에서 읽었다. 이는 한국 시각 12월 4일 02:00이다. 두 계정이 같은 사람인지 또는 어느 쪽이 재게시했는지는 단정할 수 없다.

| 질문 | 확인 수준과 결과 |
|---|---|
| 실제 입력과 출력 | 작성자는 Riverdale Park에서 자신의 iPhone으로 촬영한 `park_building.MOV`와 `Park Forecourt.blend` 링크 및 프롬프트를 게시했다. 두 공유 페이지의 파일명 확인. 바이너리의 카메라·메시를 검사하거나 영상을 재처리하지 않았다. |
| 카메라 트래킹 | 작성자 설명은 추정된 ‘영상 프레임 포즈’에서 카메라 track을 만들었다는 것. 구체적으로 feature tracker/BA/수동 keyframe/어떤 CV 라이브러리를 사용했는지 및 완전 자동 여부는 미확인. |
| 모델·Blender 제어 | Codex, Astra 6.2 High, Blender MCP. 별도 skill/plugin 없이 했다는 답변과 sweep/subdivision 언급이 있다. 외부 video generation model은 사용하지 않았다는 설명. 이를 모든 내부 CV 도구 부재의 증명으로 쓰지 않는다. |
| 사람·반복·시간 | 프롬프트에 전경과 건물 전면까지 집중할 범위를 지정. 몇 차례 권한 확인이 있었고 공백 포함 약 20~30분이라는 작성자의 사후 추정. 정확한 호출 수, 수정 지시·수작업 전체 범위, active compute 시간 미확인. |
| 품질 | 작성자는 정량 검사를 하지 않았고 위에서 본 형상의 이상을 언급. 원본 궤적에서 보이는 외관과 작업 시작용 모델의 예시다. 축척·치수·가려진 뒷면·타 촬영 성공률은 미확인. |
| 비용·반복 가능성 | $5.42는 작성자가 전한 Codex의 API 크레딧 표시. 토큰 영수증·공짜 캐시·실패 시도·장비·사람 시간 포함 여부 미확인. 공개 프롬프트/입력/산출물로 재시도할 수 있지만 자동 배치 스크립트와 재현 통계는 찾지 못했다. 댓글의 수요 언급은 인터뷰·계약 증거로 사용하지 않는다. |

[원 게시물 주소](https://x.com/rms80/status/2128534751686619166) · [답글과 프롬프트 열람본](https://teapaw.org/rms80/status/2128534751686619166) · [원본 영상 공유](https://drive.google.com/file/d/1GCBIp_Yij1KH3bCeIQZrEXdp5JMFXE8f/view) · [Blender 결과 공유](https://drive.google.com/file/d/1pLhzGAHWO7EXf97U1asE8cLFD6AooK-2/view)

### LLM이 3D Gaussian 파라미터를 직접 만들 수 있나

표준적인 3DGS primitive는 중심 3개, 축별 크기 3개, quaternion 4개, opacity 1개, 색 계수로 쓸 수 있다. RGB 상수색(SH0)이면 Gaussian당 스칼라 14개, SH1이면 23개다. 센강 첫 창의 800,000개 크기에서 SH1 전체를 수치로 열거하면 **1,840만 개 스칼라**다. 이는 출력 토큰 수가 아니다. 형태가 반복되면 프로그램이 위치·색·크기를 전개할 수 있고, 영상에만 있는 오염·파손·조명은 관측으로 추정해야 한다. [3DGS 원 논문과 데모](https://repo-sam.inria.fr/fungraph/3d-gaussian-splatting/) · [센강 첫 창](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/PARIS_STREAMING.md)

| 실제 접근 | 무엇을 직접 출력하는가 | 확인한 능력과 범위 |
|---|---|---|
| 범용 LLM → 명시적 수치 / 생성 코드 | LLM이 `μ,scale,q,α,SH` 행을 쓰거나 반복 구조를 계산하는 프로그램을 작성. 별도의 trainer 없이 유효한 PLY를 렌더 가능. | 이번 난간은 임의 설계, SH0, 학습 0회. 직선 부재당 거대한 Gaussian 하나를 두면 끝이 흐려지고, 촘촘한 표면 샘플은 윤곽을 명시하기 쉽다. 개수·표현력이 다른 시연이라 비교 점수나 현장의 정확도를 추론할 수 없다. |
| GaussianGPT (ECCV 2026) | 전용 causal Transformer가 sparse 3D VQ latent token을 생성하고 Gaussian decoder가 속성을 출력한다. partial scene completion/outpainting 가능. | 본문 실험은 Aria Synthetic Environments, 3D-FRONT, PhotoShape. 실세계 실내 데이터의 부록 A는 고주파 세부 손실·노이즈·미관측 영역 한계를 명시한다. 공개 구현 `generate_chunks.py`의 토큰 디코딩, checkpoint 배포, CUDA 12.9/PyTorch 2.8 환경 확인. 일반 대화 LLM의 영상→센강 복원 성능과 별개다. [논문](https://arxiv.org/html/2603.26661v1) · [생성 코드](https://github.com/nicolasvonluetzow/GaussianGPT/blob/main/generate_chunks.py) |
| MVSplat (ECCV 2024) | 두 posed view의 multi-view feature와 cost volume에서 feed-forward로 Gaussian을 예측. 대상별 반복 최적화 없이 novel view 렌더. | 논문 표 1 RealEstate10K의 PSNR 26.39 dB, LPIPS .128. 같은 표의 pixelSplat은 25.89 dB, .142. 센강과 M2에서 미측정. 기존에 K/pose가 있는 센강에서 ‘빠르게 splat 자체를 얻는 것’의 실용 대조군. [논문](https://www.cvlibs.net/publications/Chen2024ECCVb.pdf) · [encoder 코드](https://github.com/donydchen/mvsplat/blob/main/src/model/encoder/encoder_costvolume.py) |
| GALA3D (ICML 2024) | LLM이 text에서 객체 layout을 제안하고 생성 모델·최적화가 3D Gaussians를 구성한다. | 언어로 형상·배치를 지정할 수 있다는 설계 근거. 실측 RGB를 입력하는 재구성 또는 모든 Gaussian 수치를 범용 LLM이 직접 예측하는 실험은 아니다. [논문](https://proceedings.mlr.press/v235/zhou24p.html) |

**대상에 따른 판단.** 반복 난간·창틀, 빠른 편집 프리뷰는 생성 프로그램의 길이가 짧고 변화를 통제하기 쉽다. 잎·자갈·글자·반사는 동일한 규칙으로 전개하기 어렵다. 단일 시점과 아주 다른 파라미터 집합도 같은 사진을 설명할 수 있다. 관측된 객체의 identity·모양은 기존 scene graph에 보존하고 splat 생성에는 해당 ID와 근거를 연결한다. [분리된 외관 평가](05-evaluation-poc.md)

## 3. 복원·의미 분리·표면화 기술 선택표

표의 ‘미측정’은 센강 M2 동일 조건에서의 시간/메모리 또는 측정치가 없다는 뜻이다. 공개 체크포인트가 없는 고전 알고리즘에는 가중치가 필요 없다. 센강에서는 통합 메모리·RSS·MPS driver allocation을 분리하며 타사 GPU VRAM 수치를 대입하지 않는다.

| 모델/구현과 공개 상태 | 입력 → 결과, 정확도 근거 | 처리량·메모리 근거 | 배포 판단 |
|---|---|---|---|
| DAV2 Small / MoGe-2 Small / PanDA-Small / DA² | 좁은 FOV Z·point map, 또는 ERP radial. 위 지역별 실측 참조. relative/metric 출력의 의미와 per-view affine/scale 자유도가 다르다. | DAV2·MoGe·PanDA M2 시간 위 표. DA² ERP MPS 2.570s, 별도 DAV2 ERP 1.408s. 해당 1장 post-inference MPS 4.40/1.26GB로 peak VRAM은 미측정. | 현 production 후보 DAV2 Small Apache-2.0 유지. MoGe-2 Small MIT 후보. MoGe-3 Triton 경로로 자동 교체하지 않는다. [기존 비교](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/MODEL_SELECTION.md) |
| DA3 Small/Base / Large·Giant·Nested 1.1 / DA3Metric-Large | images + 선택 K/pose→camera-Z, confidence, 일부 ray/GS. 단일 metric 모델은 모델 입력에 맞춘 focal(px)×net output/300, Nested는 이미 m. ETH3D metric δ1=.917, AbsRel=.104(논문 부록). | Small 로컬 측정 위. Metric-Large 외부 실측 4090,bf16,b1,504×336 28.1ms/2.1GiB, M2 별도. Streaming은 중첩 단위 정합과 drift 검증 필요. | Apache-2.0 Small/Base/Metric-Large/Mono-Large. Large/Giant/Nested 계열 NC. 기본 CLI 모델을 무심코 선택하지 않는다. [논문](https://depth-anything-3.github.io/assets/da3_tech_report_2025.pdf) · [모델 목록](https://github.com/ByteDance-Seed/Depth-Anything-3) · [외부 실측](https://modelsthatrun.dev/models/depth-anything-3-metric/) |
| DUSt3R / MASt3R / MASt3R-SLAM | 쌍방향 point map·정합 descriptor/reciprocal match→global alignment/SLAM. 무보정 저중첩 보조, 반복창문 오대응 가능. 아래 동일 프로토콜 수치 참조. | 입력 쌍이 늘면 비용 증가. 512 모델·SLAM 구현 공개, 센강 속도/VRAM 미측정. | 네이버 코드·대표 가중치 NC-SA 조건. SLAM wrapper만으로 upstream 권리가 달라지지 않는다. [DUSt3R](https://github.com/naver/dust3r) · [MASt3R](https://github.com/naver/mast3r) · [SLAM](https://github.com/rmurai0610/MASt3R-SLAM) |
| VGGT / Ω / VGGT-Long | 다중 RGB→pose/depth/points/tracks. Long은 chunk·loop·정합, Ω에는 재현 run 체크포인트를 기준으로 쓰라는 저자 공지가 있다. VGGT-1B-Commercial Co3D AUC@30=90.37, 원본 89.98(저자). | Ω-1B-512 A100 624×416, 10/100/500장 peak 6.67/13.37/43.15GB. GroundShift M2 대체 성능 미측정. | VGGT 별도 Commercial 가중치만 조건부 상용 가능, 초기 가중치와 Ω FAIR-NC 구분. 후보 pose 실패 구제 실험. [VGGT](https://github.com/facebookresearch/vggt) · [Ω](https://github.com/facebookresearch/vggt-omega) · [Long](https://github.com/DengKaiCQ/VGGT-Long) |
| MapAnything v1.1 | 이미지, K, pose, depth 선택 입력→metric point/ray/conf. `demo_inference_on_colmap_outputs.py`는 기존 COLMAP을 받는다. 아래 표는 DA3 보고서 당시 버전 결과. | 메모리 절약 설정 최대 2,000뷰/140GB는 저자 조건. 타일별 실행 대상, 로컬 시간/peak 미측정. | `facebook/map-anything-apache`를 배포 후보로 명시, 기본 가중치는 NC. LLM 없이 C의 기하 부분을 대체할 강력한 대조군. [공식](https://github.com/facebookresearch/map-anything) |
| COLMAP/PyCOLMAP 4.2.1, OpenCV SGBM, PatchMatch MVS | 실제 다중 사진/기선→track·pose·dense depth. 약한 텍스처·반사·동적 객체·작은 시차에서 누락. sparse 지지는 면 전체 GT가 아니다. | Paris fixed rig CPU 57.83초/144 crops, 추가 창 126.46초 사례. 로컬 dense는 rectified sparse ROI SGBM 또는 CPU 대안. 공식 COLMAP dense PatchMatch는 CUDA 의존. | 기존 CPU SfM + 직접 관측 MVS를 A의 중심으로. 구조물에 기선·중첩이 없으면 미지원. [COLMAP FAQ](https://colmap.github.io/faq.html) · [기존 road stereo](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/ROAD_THIRD_VIEW.md) |
| SAM 2.1 / SAM 3.1 Object Multiplex | 점/상자 기반 영상 mask, 3.x에는 개념 prompt. 사람·차 제외, 에지 후보. 동일 클래스/창문 instance의 cross-view ID는 별도 연결. | SAM 2.1 Tiny 91.2 FPS, SA-V J&F 76.5, A100/torch 2.5.1. 3.1은 128객체 H100에서 3 대비 약 7×, M2 비용·VRAM 미측정. | 처음은 소형+수동 라벨 control, 2.1 Apache, 3.x 별도 SAM License 및 CUDA 의존. [2.1](https://github.com/facebookresearch/sam2) · [3.1](https://github.com/facebookresearch/sam3/blob/main/RELEASE_SAM3p1.md) |
| Pointcept PTv3·Sonata·Concerto·Utonia / 2D 투표 | 실제 point에 3D semantic logits; RGB에서 추정한 불균질 point와 주행 LiDAR는 도메인이 다르다. 이미지 mask의 다중 시점 투표와 비교. | 희소 voxel 수·encoder·dataset별로 성능이 변함. 센강 accuracy/time/VRAM 미측정. 훈련 GPU 수를 추론 요구량으로 보지 않는다. | PoC는 관측표 투표. semantic-aware label 학습 가중치와 데이터 조건 매칭 전 채택 보류. [Pointcept](https://github.com/Pointcept/Pointcept) |
| TSDF / Screened Poisson / RANSAC primitive | K·pose·projective Z와 signed visibility→TSDF mesh, 방향 normal 있는 점→Poisson, plane/cylinder→편집 primitive. Poisson이 미관측 구멍을 막을 수 있음. | 가중치 없음. TSDF 메모리는 활성 voxel 수, Poisson은 octree 깊이, RANSAC은 inlier율에 좌우. 로컬 CPU 자원 측정은 Stage 1. | sparse TSDF + 가시성 weight, 미지 영역 제외. Poisson은 density trim 별도 실험. 평면/원통은 관측 잘 된 곳 우선. [Open3D TSDF](https://open3d.org/docs/release/tutorial/t_reconstruction_system/integration.html) · [Poisson](https://www.open3d.org/html/tutorial/geometry/surface_reconstruction.html) |
| 2DGS / PGSR / SuGaR / 3DGS-to-PC | 2D disk·plane regularizer 또는 surface-aligned training. 3DGS-to-PC는 기존 splat에서 기여 기반 점 추출. 기존 Brush PLY와 포맷 호환·가시 기여 renderer는 확인해야 한다. | 아래 동일 논문의 native/reuse 시간. 기존 3DGS를 2DGS로 읽으면 surface가 생긴다는 근거 없음. CUDA 계열 M2 미측정. | D는 우선 기존 appearance + 독립 mesh. proprietary/research-only 제약과 submodule 별도. [2DGS](https://surfsplatting.github.io/) · [PGSR](https://github.com/zju3dv/PGSR) · [3DGS-to-PC Table 1](https://openaccess.thecvf.com/content/ICCV2025W/3D-VAST/papers/Stuart_3DGS-to-PC_3D_Gaussian_Splatting_to_Dense_Point_Clouds_ICCVW_2025_paper.pdf) |
| Facade grammar / City3D / Point2CAD | 반복 패턴→split grammar, 항공 LiDAR→LoD2 지붕, CAD 부품 점군→surface/edge/corner. 지상사진에서 보이지 않는 지붕·뒷면은 생성 가설. | family별 solver, 일부 정수 최적화. 센강 시간/메모리·지붕 정확도 미측정. | 창·걸레받이·난간 등 일부 매개변수만 묶고 변형/누락 exception 허용. 기존 CAD/BIM 포맷 의무 없음. [Facade](https://doi.org/10.1145/2601097.2601162) · [City3D](https://github.com/tudelft3d/City3D) · [Point2CAD](https://github.com/prs-eth/point2cad) |
| SAM 3D Objects / Tripo 계열 | crop·mask 또는 합성 multiview→완성된 단일 물체. 가려진 뒷면은 추론. 관측 silhouette와 제약은 post-fit에서 추가. | SAM 3D 공식 설치 ≥32GB NVIDIA VRAM. Tripo는 외부 서비스, 로컬 처리량·비용 계약별. | 전경 소품의 옵션으로만. 생성형 뒷면은 collision source 제외. [SAM 3D](https://github.com/facebookresearch/sam-3d-objects/blob/main/doc/setup.md) · [ref2scene 사례](https://github.com/starryark/ref2scene) |
| Differentiable rendering / 수치 최적화 | pose를 고정하고 실루엣·depth 목적함수의 연속 파라미터를 미분. 가림 경계와 위상 변경은 불연속. 재질·조명·형상이 같은 pixel error를 보상한다. | Mitsuba 3 LLVM CPU 또는 CUDA/OptiX. 복잡한 ray tracing 비용·미분 가능 파라미터별 실측 필요. | PoC는 CPU raster + bounded least squares. analytic/finite difference가 막힌 고정 topology에서만 differentiable raster ablation. [Mitsuba](https://mitsuba.readthedocs.io/en/latest/src/inverse_rendering/gradient_based_opt.html) |

### 두 가지 동조건 수치 비교

**깊이에서 표면까지.** DA3 기술보고서 Table 3의 동일 ETH3D 평가에서 제공 pose 없음/있음 F-score(높을수록 좋음)는 DUSt3R 19.7/18.8, VGGT 57.2/66.7, MapAnything 54.8/71.9, DA3-Base 49.5/66.7, DA3-Large 65.8/75.2, DA3-Giant 79.0/87.1이다. 이 표는 release 시점 비교이고 거리의 창 개수나 편집 시간은 측정하지 않는다. Giant의 높은 점수를 Apache Base 가중치에 귀속하지 않는다. [DA3 Table 3](https://depth-anything-3.github.io/assets/da3_tech_report_2025.pdf)

**기존 GS를 표면으로 바꾸는 경우.** ICCVW 2025 3DGS-to-PC Table 1에서 같은 기존 GS로 계산한 T&T F1은 중심점 .10, Poisson .17, TSDF .04, 3DGS-to-PC .27이었다. 각각 후처리 시간은 중심 추출 기재 없음, 45초, 5분, 90초다. 같은 표의 surface 전용 PGSR은 .50/80분으로 별도 학습을 포함한다. 작가가 편집할 객체 경계·instance는 이 실험에서 제공되지 않는다. [원문 Table 1–2](https://openaccess.thecvf.com/content/ICCV2025W/3D-VAST/papers/Stuart_3DGS-to-PC_3D_Gaussian_Splatting_to_Dense_Point_Clouds_ICCVW_2025_paper.pdf)

**설계 판단.** 외벽 평면의 위치는 특화 모델/다시점 수치해가 담당하고, ‘창 한 줄 중 세 번째만 벽돌로 막힘’을 보존하는 표현과 편집 동작을 별개로 설계해야 한다. 겉보기 깊이 or segmentation 개선만으로 후자의 가치를 얻지 못한다. 반대로 두 목표 모두 deterministic template으로 달성된다면 LLM을 생략한다. [의사결정](02-architecture-decision-record.md)
