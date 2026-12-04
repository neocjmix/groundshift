# 03 | GroundShift 시스템 아키텍처
**제안 · v1.3 · 기준 실행 환경 Apple M2 Air 16GB.** 새 작업은 기존 재구성 작업이 만든 파일을 읽어 한 디렉터리에 구조 패키지를 쓴다. 기존 Railway 서비스에 올리지 않아도 로컬 DCC에서 전체 PoC를 평가할 수 있다. 상세 타입·API는 [04](04-pipeline-data-contracts.md), 실행 순서는 [06](06-implementation-roadmap.md)에 있다.

## 구성과 권한

```mermaid
flowchart TD
    A["일반 영상 · 다지점 360 샷 · 360 영상"] --> B["관측 입력 어댑터"]
    P["기존 포즈와 depth archive"] --> B
    B --> C["학습용 관측 및 객체 연결"]
    B --> V["분리된 평가 데이터"]
    C --> F["기하 추출 및 수치 fitting"]
    C --> H["선택적 에이전트"]
    H -->|제약 제안| F
    F --> Q["독립 검증기"]
    V --> Q
    Q -->|개발 검증 통과| R["버전별 구조 패키지"]
    Q -->|보류 또는 기각| J["이전 revision과 실패 기록"]
    G["기존 Brush PLY 및 RAD"] --> M["같은 좌표의 외관과 구조"]
    R --> M
    M --> D["로컬 Blender 또는 뷰어"]
```

여기서 `V`는 두 namespace다. `dev`는 반복 fitting 승인에 쓰고 `test`는 봉인된 최종 benchmark 명령에서만 마운트한다. 점수가 나빠서 같은 test를 보고 수정한 버전은 새 test를 받아야 한다. 기존 GS가 test 사진을 사용했으면 생산용 합성 시각화에서만 읽거나 ‘warm·노출’ 트랙으로 명시한다.

| 컴포넌트 | 입력/책임 | 영속 결과·실행 방식 |
|---|---|---|
| Adapter | source ID+SHA, rig crop, K, distortion, OpenCV/GL 좌표 전환, 과거 채택/기각 상태 확인. 입력 누락을 진단. | Python CLI. 입력은 read-only, 새 job에 `input-manifest.json`, `split.json`. 구 depth archive는 hash 검증 후 별도 temp로 읽음. |
| Evidence builder | split별 train K/pose·sparse track·stereo Z·learned Z·동적 mask. 무엇이 측정/예측인지 구분. | CPU OpenCV/Numpy/SciPy, MPS 모델 선택. `cameras.jsonl`, `observations.jsonl`, typed NPY/PNG/PLY. |
| Object registry | 동일 물리 대상과 반복 prototype의 ID를 분리. halo와 tile ownership 결정. | 단일 프로세스가 JSONL을 stable order로 병합. 공간 index는 현재 job의 캐시. 별도 DB 없음. |
| Geometry worker | 표면 추출, 유효 픽셀/point 기반 fit·잔차, ordinal topology 탐색, 점유/빈공간 판정. | 로컬 Python CLI/library. CPU 우선. GPU 최적화는 profile 이후. 표면 chunks·prototype·candidate를 immutable path에 저장. |
| Planner | class→template deterministic dispatch 우선, 높은 잔차·복수 해석만 VLM에 compact context 전달. | 선택적 로컬 model 또는 승인된 API adapter. 쓰기 권한은 proposal namespace로 제한. |
| Validator | ray/mesh 거리, occlusion, mask, 이음면, collider 통과 검사. estimator와 reference의 공통 조상 표시. | 독립 입출력 CLI와 별도 설정. `dev-report.json`, `test-report.json`, 실패 예시·coverage 지도. |
| Packager | accepted revision에서 editable mesh/instances, collider 및 원천·권리 영수증 작성. | Headless Blender 5.2 LTS 또는 검증된 glTF exporter. 기존 외관 파일은 URI+digest로 참조, 중복 복사 선택. |
| Consumer | DCC authoring/게임 runtime과 기존 GS viewer. 삭제한 instance에 대응하는 splat mapping이 없으면 mesh-only 모드에서 편집한다. | 첫 납품은 단위 상태에 맞는 로컬 PLY/.blend 또는 GLB와 manifest. 후속으로 USD authoring·Three.js overlay. 기존 `world.json` parser를 우회·변경할 필요 없음. |

## 촬영 형식별 포즈와 깊이 경로

여기서 **싱글뷰 영상**은 일반 화각 카메라 한 대가 찍은 영상, **멀티 360 샷**은 여러 위치에서 얻은 단안 360° 정지 사진이다. 카메라 수, 노출 한 번의 화각, 시간에 따른 이동은 독립적인 속성이다. 같은 삼각대 위치에서 여러 장 찍은 경우 해당 대상에 대한 기선은 0이다.

| 입력 프로파일 | 해독·선별 | 포즈와 대응 | 깊이·의미·가림 |
|---|---|---|---|
| `mono_video` 일반 단안 영상 | PTS, 센서 방향, intrinsics·왜곡·줌·EIS 상태를 보존. 장면 컷·렌즈 전환마다 구간을 나누고 블러·노출 평가. | 가까운 프레임에서 track을 이어 붙이고, 회전 보정 뒤 시차와 겹침이 확보된 키프레임에서 SfM/BA. 재방문은 특징과 기하로 확인. | 관측 FOV 안에서 MVS/learned Z 정합. 대상별 pixels/degree와 가로 픽셀 폭 기록. 정면 전진의 소실점 근처와 화면 밖은 지지 부족으로 표시. |
| `pano_stills` 멀티 360 샷 | 사진별 digest, ERP 투영·방위·해상도·GPS(있을 때) 보존. 원래 rank 또는 공간 이웃 사용. | 같은 사진의 가상 카메라는 rotation-only rig로 고정. 다른 위치 사이에서 삼각측량. 순서 미상이면 GPS/영상 검색으로 후보를 얻고 특징 대응으로 검증. | 대상 방향의 tangent에서 stereo/learned Z. 차량에 가려진 난간처럼 한 사진에 없는 부분은 다른 촬영 위치에서 별도 지지를 찾아야 한다. |
| `pano_video` 360 영상 | 원본 렌즈 영상과 stitched ERP를 구별. projection·stereo mode·stabilization·PTS 확인. 저해상도 추적과 고해상도 키프레임 추출 분리. | 구면 rig pose를 시간축에서 추적. 회전만 큰 구간은 방향 추적에 사용. 이동과 대상별 시차가 생긴 프레임을 depth 키프레임으로 승격. | seam/nadir·동적 영역에 시간별 마스크. 다방향 추적 후 필요한 방향만 dense 연산. 한 프레임의 겹친 tangent는 같은 지지 1개로 계산. 실제 중간 노출만 새 관측 후보. |

**보정 실패 시 처리.** 좁은 화각으로 이미 reframe한 360 MP4는 `mono_video`로 처리하고 사라진 방향을 `unknown`으로 둔다. 2:1 종횡비와 확장자만으로 360°를 확정하지 않는다. 줌·전자식 안정화가 화각을 바꾼 구간은 유효 K와 왜곡을 복원하거나 구간을 나눠 검증한다. 보정 불명 또는 rolling-shutter 잔차가 큰 구간은 외관·추적에만 쓰고 구조 증거 승격을 보류한다. gyro를 사용하면 이미 안정화된 영상인지 확인해 같은 회전을 두 번 적용하지 않는다.

**실제 복수 렌즈의 예외.** 미스티칭 어안 원본은 렌즈별 intrinsics, distortion, `T_rig_from_lens`, 동기 오차, 공통 가시 영역을 검증한 뒤에만 물리 rig로 취급한다. back-to-back 렌즈의 stereo 지지는 실제로 겹치는 영역에만 생긴다. stitched mono ERP는 가상 중심 하나로 근사하고 근접부 seam은 제외한다. 렌즈 모델을 구할 수 없으면 `UNSUPPORTED_PROJECTION`을 반환하고 검증 가능한 ERP export로 재시도한다. 좌·우 눈을 기록한 stereoscopic 360 영상은 별도 calibrated-rig 프로파일로 남긴다. [COLMAP panorama rig](https://colmap.github.io/rigs.html) · [OpenSfM의 회전 모델 검사](https://opensfm.org/docs/reconstruction_module.html) · [구면 비디오 명세](https://github.com/google/spatial-media/blob/master/docs/spherical-video-v2-rfc.md) · [seam 사례](https://onlinemanual.insta360.com/x5/en-us/troubleshooting/image/stitching)

## 처리 경계와 패킷 이동

```mermaid
flowchart TD
    S["촬영 샘플과 파생 뷰의 계보"] --> T{"촬영 위치 및 인접 구간별 분할"}
    T --> A["train RGB, tracks"]
    T --> B["dev RGB, 수동 마스크"]
    T --> C["봉인 test, 외부 제어점"]
    A --> E["정합된 depth와 evidence"]
    E --> O["객체와 prototype"]
    O --> P["mesh 후보와 출처"]
    P --> V["개발 잔차 검사"]
    B --> V
    V --> Z["고정 revision"]
    Z --> K["최종 평가 및 납품 등급"]
    C --> K
```

**입력 어댑터에서 읽을 실제 경로.** 최초 24장 job은 `data/jobs/paris-streaming-20261107/`, 후속 창은 `data/jobs/seine-full-20261107/segment-FIRST-LAST/`다. 접근은 해당 장비의 데이터 준비 상태에 따라 결정된다. 공개 Git에 파일 바이트가 있는 것과 경로가 기록된 것을 구분한다.

| 기존 경로 또는 코드 | 연결 기준 | 실패 시 |
|---|---|---|
| `sfm-inputs/crops.json`, `sfm/report.json`, `anchors/physical.json`, `anchors/sparse.json` | pano source ID, SHA, sourceIndex, K·crop transform 검증. `seine_alignment.load_physical_poses`의 검사를 재사용한다. | sourceIndex만 일치하거나 pose가 반사면 입력 중단 |
| `tangent-inputs/frames.json`, `depth/report.json`, `depth/view-*-relative.npy` 또는 `depth-storage.json` | frame 파일명과 SHA, revision/shape/dtype 일치. `fusion/report.json`의 `fits`, `rejected` 분리. 유효 denominator 양수·유한 범위만. | 기존 reject 영구 기록. 누락분은 동일 허용 구성만 새 attempt, 대체 모델 별도 method ID |
| `dataset/transforms.json`, `dataset/init.ply` | 훈련 좌표·sparse+dense seed 비교. 형식이 PLY라는 이유로 표면 mesh로 읽지 않음. | attrs 불일치·좌표 미상은 diagnostic-only |
| `alignment.json`, `route-run.json`, `route/index.json`, `cameras.json` | `rawToBaseline` 계보, 렌더 `assetToWorld`, 이미 변환된 카메라 순서 대조. | scale/roll/handedness 불일치 시 경계 양쪽 publish 보류 |
| native PLY, whole SPZ, compact RAD, `world.json` | content hash와 export 버전. native 데이터가 없으면 delivery용 SPZ가 제공할 수 있는 외관 기능만 활성화한다. | 기존 렌더/경로 유지. 양자화 전 위치나 원자료 불확실성을 복원한 것으로 처리하지 않음 |

[실제 경로 조립 코드](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/scripts/seine-route.py) · [기존 좌표 코드](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/scripts/seine_alignment.py) · [world 계약](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/WORLD_FORMAT.md)

## 동일 구역에서 여러 입력·결과를 조립하는 순서

세 입력이 모두 있을 때는 먼저 센강 파노라마 같은 기준 경로를 고정하고, 일반 영상 또는 360 영상의 카메라를 공통 정적 특징에 2D–3D localization한다. 국소 좌표로 따로 복원된 촬영은 비공선 공통점으로 Sim(3)을 구한 뒤 촬영별 camera model을 보존하여 train 관측에만 공동 BA를 적용할 수 있다. 동기화된 교정 rig는 알려진 상대변환을 사용한다. 교량·난간 같은 반복 무늬에는 GPS 근접만으로 대응을 승인하지 않는다. 정합에 쓰지 않은 landmark와 중첩 경계의 잔차를 확인한다. 중첩이 없거나 epoch 간 공사·이동으로 정적 정합이 실패하면 별도 layer로 보존한다.

`Evidence builder`는 독립 촬영 중심과 원본·pose·학습 ancestor를 붙여 보낸다. `Geometry worker`는 S05에서 호환 깊이를 적분하고 S10~S13에서 객체의 plane/edge/instance를 같이 맞춘다. `Validator`가 S15에서 겹치는 최종 mesh patch의 채택 또는 보류를 기록하고 S18이 경계를 검사한다. `Packager`는 한 object의 구조 owner를 한 개로 유지한다. 3DGS 외관·편집 mesh·검증된 collider는 역할별로 연결한다. LLM은 가능한 구조와 추가로 볼 뷰를 제안할 수 있고 선호도를 투표하거나 검증 통과를 승인할 권한은 없다.

## 도시 장면 처리 규칙

| 유형 | 기본 형상과 관측 | 구조화 시 보존해야 할 예외 |
|---|---|---|
| 건물 외벽·창·문·지붕 | static track plane→로컬 UV에서 aperture 경계 검출→행열 가설→instance별 offset. 개구부 깊이·문턱은 부가 관측이 있을 때만 생성. | 비정형 층고, 비스듬한 벽, 매립 창, 돌출 발코니는 잔차로 분리. 창 반사를 실제 내부점에서 제외. 관측 없는 지붕은 미지 또는 separate inferred cap. |
| 도로·보도·연석·계단 | 지역별 piecewise surface, 도로/보도 사이 breakline, 계단은 tread/riser 분리. 종단 높이/경사와 ray free-space를 함께 검사. | 단일 평면이 경사 변화·턱을 덮지 않게 함. 높이차가 depth uncertainty보다 작으면 collider 경계 미확인. |
| 난간·가로등·표지판 | 다중 silhouette의 중심선/원통/판, 지면 접점·반복 pitch, 개별 결손 override. | 얇은 봉의 픽셀 폭이 2px 이하이면 폭 추정 보류. 구멍을 불투명 벽 collider로 메우지 않음. 글씨/상표 텍스처 별도 권리. |
| 벤치 등 시설물 | seat/slat + support prototype, 실루엣과 실제 공간 점유 검증. | 같은 모델처럼 보이더라도 크기·파손이 다르면 instance override. 보이지 않는 후면은 추론 variant. |
| 수목·수면·흙/바위 | 배경 외관은 GS, non-rigid foliage와 수면은 structural fusion에서 제외. 안정적인 지형은 freeform TSDF. | 흔들리는 잎을 장애물로 굳히지 않음. 강 경계 너머를 walkable로 확장하지 않음. |
| 보행자·차량·촬영 rig | 시간별 mask + flow/잔차로 dynamic, parked vehicle도 static world/임시 object 구분. ERP nadir·sky·seam, privacy mask 반영. | 여러 사진에 겹친 같은 차라도 장소 자체의 구조라고 인증하지 않음. 지워진 뒤 보이지 않는 도로는 unknown. |
| 시기·조명 차 | capture epoch를 분리하고 static landmark로만 정합. 노출 보정은 texture 단계. | 공사·새 간판·이동 벤치는 자기 시점의 revision. 촬영 시기 차이와 metric drift를 동일 원인으로 보정하지 않음. |

## 타일, 정렬, 캐시, 운영

**타일과 학습 창은 다르다.** 세그먼트 창과 좌표는 그대로 수입한다. Stage 1은 한 객체의 관측 ROI, Stage 2는 10~20m 경로 라벨, Stage 3부터 connected subset을 대략 10~20m core와 좌우 2~3개 물리 중심 halo로 나눈다. meter anchor가 없으면 GPS 거리는 **선택용 chainage** 필드에만 기록하고 geometry threshold는 SfM step 비율로 사용한다. 임의 규모 virtual crop 수로 halo를 정의하지 않는다.

동일 object를 양쪽 타일에서 잘라 각각 생성하면 창이 두 개 생긴다. 우선 실제 공유 track/마스크에서 identity를 결정하고, 측점이 가장 많은 core에 owner를 부여한다(동률이면 stable tile ID). 이웃은 reference 및 clip 경계만 가진다. 긴 난간/연석은 한 polyline의 shared vertex ID와 tangent를 경계 양쪽에 저장한다. 영향 범위는 owner와 접한 neighbor뿐이다. 전역 BA 또는 Sim(3) 그래프의 gauge는 첫 창에 고정하고 GPS는 covariance가 있는 soft prior로만 쓴다. 루프·기준점이 없으면 드리프트를 ‘측정 불가’로 남긴다. 절대 승인에는 별도의 withheld control이 필요하다.

**저장과 실행.** `inputs/` read-only, `cache/<digest>/` immutable, `runs/<attempt>/` subprocess log/자원/거부 사유, `revisions/<digest>/` typed artifacts, `published-local/current.json`은 검증 후 atomic rename으로 갱신한다. 소형 manifest는 JSON, 대량 배열은 NPY(필요 시 기존 lossless archive), 색/마스크 PNG, 표면 PLY/GLB, 편집 USD 선택. 동일 cache key는 stage 버전·프레임 hash 집합·물리 camera set·split hash·parameter·weights revision·코드/의존 digest·좌표 revision·랜덤 seed를 모두 포함한다. 개발 캐시가 test namespace로 승격되지 않는다. 데이터 위치/실행 정책은 CLI 옵션, 실행환경은 Python lock 및 Blender build hash로 기록한다.

**장애 처리.** 연산 중단은 temp에 잔류, 원래 attempt는 읽기만 한다. hash 검증 후 완료 stage부터 복구하며 partial train 자체는 재개하지 않는다. OOM은 crop batch/voxel tile 크기만 줄인 새 실행으로 최대 1회, geometry 해상도를 바꾸면 새 비교군이다. 입력 기선 퇴화·관측 부족·rights 불일치에서는 재시도하지 않는다. 실패한 mesh가 기존 GS나 마지막 승인 revision을 덮지 않는다. M2에서는 한 번에 heavy MPS/Metal 작업 1개, CPU fitting 1~2 worker부터 시작해 peak memory·swap을 기록한다. 별도 CUDA/클라우드는 현 PoC 의존성이 아니다.

**관측 가능성.** 각 stage에서 wall/user/GPU 시간(지원 시), 프로세스 RSS와 MPS 메모리의 측정 방식, byte I/O, 호출 usage, accepted/rejected 분모, 물리 중심 수·parallax 분포, 클래스별 미지 면적, 좌표 residual, attempt lineage를 출력한다. ‘실행 PASS’, ‘품질 PASS’, ‘metric 검증’, ‘권리상 배포 허용’을 분리한다. 1km 예상치는 Stage 3에서 창 수·경계 수·반복 template 적중률·수동 수정분으로 갱신한다.

**splat 생성의 통합 경계.** 기존 `paris-pipeline.py`는 `write_ply(dataset/'init.ply',seed,color)`로 위치·색 seed를 Brush에 전달한다. 완성형 SH0/SH1 Gaussian 목록을 생성하면 먼저 별도 candidate asset으로 렌더한다. 기존 경로로 학습할 때 XYZ+RGB만 넘기는 경우는 `seed_xyzrgb`로 표시한다. scale/rotation/opacity/SH 전체를 보존하는 warm start나 객체별 freeze는 별도 backend 기능이다. round-trip과 첫 렌더가 일치하기 전에는 기존 Brush에서 된다고 가정하지 않는다. 검증 후 native PLY→기존 SPZ/RAD는 별도 복제본에서 포맷·원점·축·계보를 확인한다. [기존 write 호출](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/scripts/paris-pipeline.py#L175-L179)

## Blender와 에이전트 실행 방식

| 선택지 | 적합한 일 | 결정 |
|---|---|---|
| 대화형 Blender MCP | 사용자가 작업 중인 DCC에서 물체 선택·말로 수정, 공개 Ryan 사례와 유사한 관찰 | B 데모 재현용 선택 사항. 세션 상태·사용자 권한 대기·실제 수행 Python을 기록할 수 없는 경우 정식 비교에서 제외 |
| Headless Blender + `bpy` | ID/pivot/mesh layer를 지정한 .blend·GLB 생성, 정해진 카메라의 pass 렌더, 파일 재임포트 | authoring/export worker로 권장. pinned Blender에 같은 스크립트를 넣고 `--background --factory-startup --python-exit-code 1 --python …` 식으로 종료 상태 수집. GPU 없는 기본 검증은 단색 raster/CPU 가능 |
| 독립 Python geometry CLI | 다중 관측 조회, bounded fit, raycast, 검증. 같은 데이터를 서로 다른 모델이 재사용 | 계산의 주 경로. agent도 정해진 JSON 계약으로만 호출. 별도 HTTP 서비스·클러스터 없이 작업을 재시작할 수 있음 |
| OpenUSD 중심 composition | 여러 팀이 큰 도시 scene에서 reference/variant/instance를 동시에 편집 | 장거리 authoring 확장 후보. 현재 PoC는 USD runtime 설치 없이도 검증하고 필요 시 마지막에 USD layer 생성 |
| 단일 agent / 복수 agent | 단일은 책임·예산·revision 재현이 쉽다. 복수는 서로 독립한 객체군에서 병렬 속도를 얻을 수 있다. | 처음은 단일 planner. 장거리 확장도 먼저 deterministic worker를 병렬화한다. 이후 서로 다른 owner tile을 서로 다른 agent가 맡겨도 단일 writer가 경계·예산·승격을 관리. 두 agent가 같은 물체/경계의 head를 동시에 수정하지 않음 |

DCC native render를 반복마다 요구하면 처리 시간이 에이전트의 tool 선택에 좌우된다. 내부 루프는 camera당 저해상도 ID/Z/edge pass로 한정하고 최종 후보를 실제 DCC에서 다시 연다. 별도 visual critique가 필요할 때만 동작하는 읽기 전용 reviewer는 숫자 gate를 덮어쓸 수 없다. [Blender CLI](https://docs.blender.org/manual/en/latest/advanced/command_line/index.html) · [SceneRig 공개 구현](https://github.com/Red-Fairy/SceneRig)
