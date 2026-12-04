# 06 | 구현 로드맵과 코딩 에이전트 인계서
**범위.** 기존 GroundShift에 대한 조사·설계 결과다. 아래 명령·경로 중 `structure` 이름은 **아직 없는 제안 인터페이스**다. 현 코드는 `feat/local-viewer-reconstruction@c8199d02` 기준이며 기존 campaign runner·watcher에는 재개 동작이 있다. PoC entrypoint는 그것들을 호출하지 않고 완료된 job을 읽는다. [입출력·권한](04-pipeline-data-contracts.md) · [평가 프로토콜](05-evaluation-poc.md)

## 첫 PR의 인수 조건

**목표는 ‘첫 창의 외벽 하나를 재투영 가능한 좌표로 읽고, 실제 지지점을 확인하는 것’이다.** 새 폴더에 immutable manifest, train/dev/test 목록, 카메라와 점 overlay 한 장, 입력 누락 리포트를 낸다. AI 호출, 모델 다운로드, GS 훈련, Railway 배포가 필요하지 않다.

1. 기준 커밋의 `scripts/paris-pipeline.py`, `scripts/seine_alignment.py`, `scripts/seine_depth_archive.py`, `src/world.ts`, `docs/WORLD_FORMAT.md`를 읽는다. depth를 meter로 바꾸는 기존 규약은 없다. pose와 transform convention을 fixture로 고정한다.
2. `--job-root`의 `sfm/report.json` 및 `sfm-inputs/crops.json`에서 physical ID와 원본 SHA를 읽고 `load_physical_poses`와 결과를 대조한다. `anchors/sparse.json`, `fusion/report.json`과 원본 image URI의 접근 가능성을 별도 기록한다. 누락 파일을 빈 성공으로 기록하지 않는다.
3. 공개 데이터만 있는 실행기에서는 사용자가 보유한 개발 장비의 절대경로를 추측하지 않는다. missing manifest를 출력하고 ETH3D 또는 합성 fixture에서 adapter·project/unproject round-trip을 검증한다. 실제 센강 미실행 상태를 유지한다.
4. `physicalId` 기준 분할 전에 crop을 나누지 않는다. test에 속한 원본이 과거 SfM/GS/선학습 depth group에 관여했으면 strict에서 그 파생물을 reject한다. warm 제품 트랙에서는 같은 파일을 사용하되 exposure를 기록한다.
5. 검수자는 실제 train 사진에서 exterior static ROI와 개구/가림을 한 번 표시한다. `inspect` 결과에 보는 방향과 단위를 표시하고 원래 pixel→ray→pixel을 1px 미만으로 왕복시킨다(ERP seam은 wrap 거리). 독립 카메라에 투영한 실제 sparse track의 residual도 함께 출력한다.

### 촬영 형식 어댑터의 구현 순서와 완료 조건

| 순서 | 착수 범위 | 완료 조건 |
|---|---|---|
| P0 · `pano_stills` | 기존 센강 first-window에서 read-only import, 기존 crop/source ID에 신규 sample/view ID를 연결. | 한 ERP의 6방향은 같은 중심·split을 갖고 삼각측량 지지는 1개 중심 이하. 같은 위치에서 회전한 합성 fixture의 관측 깊이는 미결정. 서로 다른 두 위치와 알려진 표적이면 ray 교차 test가 위치를 복구. |
| P1 · `mono_video` | 기존 FFmpeg reader에 PTS·stream·카메라 모델 revision·컷/줌·인접 중복 기록. 기본 pinhole 경로로 같은 `CameraObservation` 생성. | VFR·중복 프레임을 구분하고 컷을 넘어 트랙을 연결하지 않음. 이동/제자리 회전 fixture의 `PairSupport`가 각각 유효/기각. 서로 다른 split의 프레임이 temporal window를 공유하면 strict reject. |
| P2 · `pano_video` | P1의 timeline와 P0의 panorama rig를 조합. stitched ERP 기준으로 시작. raw dual-fisheye는 별도 calibration adapter. | 동일 ERP frame을 사진/영상 샘플로 넣었을 때 ray/고정 pose에서 투영이 일치. strip seam·nadir 마스크가 회전 후 원본과 대응. framed MP4에서 360 tag가 사라지면 확인된 투영만 사용. 모호한 입력은 격리. |
| P3 · 교차 평가 | Stage 1 센강 가상화각 시험 후 실제 10~20m에서 [P1/P2 교차 실험](05-evaluation-poc.md) 실행. | 공통 가시 영역 오차와 전체 구간 coverage, 유효 기선 수, 장비 시간, 검수 분, 미측정 조건이 profile별 보고서에 표시. 시차 없는 대상의 metric 출력은 null. |

어댑터 fixture는 원본 영상·카메라를 구하지 못해도 작은 합성 입력으로 검증할 수 있다. 장비별 품질이나 형식별 승패는 native 촬영 실험의 별도 완료 조건으로 둔다.

### 제안 CLI와 산출물

```sh
python -m groundshift_structure inspect --job-root "$GS_JOB" --out "$POC_RUN"
python -m groundshift_structure split --inventory "$POC_RUN/input-manifest.json" --protocol strict-v1 --out "$POC_RUN/split.json"
python -m groundshift_structure build --case "$CASE_JSON" --arm A0 --out "$A0_RUN"
python -m groundshift_structure score --revision "$A0_RUN/candidate.json" --profile dev --out "$SCORE_RUN"
```

각 명령은 기존 job을 읽기 전용으로 연다. `--out`은 새 attempt 디렉터리, 같은 입력의 완료 결과는 cache ref로 반환한다. CLI exit code 제안은 0 완료, 2 schema/unit 오류, 3 증거 부족, 4 resource cap, 5 stale/conflict. `test`는 agent-facing CLI와 다른 평가 프로세스에서 sealed split을 읽는다. 로컬 출력을 게시물이나 외부 서비스에 자동 전송하지 않는다.

```text
case.json                     # scene/ROI/물리 중심 ID/허용 method/등급
run/input-manifest.json        # digest, 권리, 좌표와 입력 가용성
run/split.json                 # 물리 중심 단위 train/dev/test 및 계보
run/evidence/observations.jsonl
run/evidence/cameras.jsonl
run/revisions/<id>/scene.json
run/revisions/<id>/objects.jsonl
run/revisions/<id>/face-groups.jsonl
run/revisions/<id>/structure.ply
run/reports/dev.json
evaluation-private/test.json
```

## 우선순위 백로그

인일은 Python/CV 엔지니어 1명이 기존 환경과 자료를 사용할 수 있을 때의 **제안 작업량**이다. 복원 run 대기와 추가 촬영·고객 인터뷰, 권리 협의는 별도다. 기준 장비에서 모듈 설치·소스 유무가 확인되지 않았으므로 일정 약속으로 쓰지 않는다.

| ID·우선 | task / 재사용 | 선행 | 난도·인일 | 완료 정의와 되돌리기 |
|---|---|---|---|---|
| I0 P0 | 기존 job inventory, source/weights/rights SHA, 006 고정. existing pose loader와 archive reader 활용 | 없음 | 낮음 1~2 | 실제/누락/노출 계보를 기록. 과거 job mtime·SHA 불변. 누락 시 strict 실험만 대기 |
| I1 P0 | frame graph, 영상/ERP projection, K 재측정 없이 import·좌표 round-trip | I0 | 중 2~3 | CV/GL·반사·원점·기선 0·이중 transform 실패 fixture, 실제 sparse overlay |
| I2 P0 | case/split·hidden evaluator·그룹 누수 검사, manual mask와 free-space fixture | I0,I1 | 중 2~3 | 같은 ERP의 모든 crop과 파생 모델이 분할 규약 준수, test가 agent에 노출되지 않음 |
| I3 P0 | A0 CPU stereo ROI+TSDF, A1 DAV2 affine fit 재사용. valid/unknown surface 출력 | I1,I2 | 중상 3~5 | 같은 split으로 동일 mesh digest 또는 수치 tolerance 확인, input holes/누락율 보고 |
| I4 P0 | independent ray/depth/silhouette·face support·보정 시간 측정, GT adapter | I2, I3와 병행 | 중 2~4 | 면 하나 삭제·방향 반전·전체 10% 확대 시 해당 지표 실패. reference별 null 처리 |
| I5 P0 | 외벽 plane+반복 aperture 또는 rail template E0, 예외/instance ID와 mesh export | I3,I4 | 중 3~5 | 한 창만 이동/삭제해도 나머지 instance·가려진 칸 보존. Blender 재임포트 |
| I6 P1 | D1 기존 GS와 mesh 정합, D0 splat depth가 가능한 별도 renderer에서만 추가 | I1,I3,I4 | 중상 2~4 | 같은 camera overlay 검사. 기존 viewer v1 독립. SPZ만으로 불가능한 attr 진단. D0 미지원 시 D1 유지 |
| I7 P1 | B strict harness, C/E1 제한 도구·로그·상한, E0 cache 비교 | I4,I5 | 중 2~4 | 같은 ROI trial, 사용량/지연·실패·오류 분모 포함. 예산 부족/미승인 때 NOT RUN. agent 패배 시 switch off |
| I8 P1 | Stage 2 수동 editor task와 metric check, 단위/권리 등급 패키지 | I5,I6 (I7은 agent 비교에만) | 중 2~3 | 두 구역 6개 이상 객체, blind 결과, pass/hold 사유·예시 뷰 |
| I9 P2 | Stage 3 owner/halo, seam constraints, partial rollback, single/2 CPU worker profile | I8 | 상 3~6 | 실제 두 native 창과 다른 타일의 동일 object ID, regression 없는 reprojection, seam 리포트 |
| I10 P2 | Stage 4 006 scope, LOD/UV/선택 collider와 한계 기록 | I9 | 상 3~6 | 6개 창·104 physical IDs·5개 연결 접점, 재현 원가와 export/import QA. 009로 자동 확장하지 않음 |
| I11 후보 | USD authoring, semantic 3D 모델, differentiable renderer, 새로운 클래스·촬영 | 특정 고객·잔차 원인 증명 | 별도 산정 | 기준 대비 edit/geometry 개선과 rights 승인 시 하나씩 채택 |

I0~I5는 **13~22 인일**의 첫 평가 가능한 no-LLM 경로다. I0~I10은 단순 합 25~45 인일이다. I4 일부는 I3와 동시 진행할 수 있다. 가장 큰 변동 요인은 설치가 아니라 독립 촬영/측점과 ROI의 관측 기선이 확보되느냐다.

### 복수 결과 결합을 추가하는 세 작업

| 순서 | 입력과 구현 범위 | 완료 조건 |
|---|---|---|
| F-1 · 계보와 정합 | 기존 `Evidence`에 후보의 원본·pose·depth 조상과 `Hypothesis`를 연결. 같은 표면에서 physical 중심별 지지 지도를 출력. | 같은 사진의 depth를 복제하거나 그 depth로 초기화한 GS를 한 번 더 추가해도 독립 중심 수·승인 등급이 올라가지 않는다. 다른 좌표/단위·시점은 격리된다. |
| F-2 · 결정론적 선택과 재적합 | S05/13 worker에서 외벽, 열린 난간 두 클래스만. 동일 후보 pool에 단순 TSDF, 객체 선택, joint fit을 교체 가능하게 구현. | 앞의 난간과 뒤의 벽 사이에 거짓 중간면이 생기지 않고 가림을 판별할 수 없으면 unresolved가 남는다. 각 결정은 채택/기각 원본, 단위, 잔차, 면적, 원가를 재생할 수 있다. |
| F-3 · 검증·조립 | 기존 S15·18·20에 공통 면 오차/전체 coverage·seam·중복 owner·수동 수정 과제를 연결. | 고정 test에서 [F 승격 기준](05-evaluation-poc.md)을 비교하고 단일 경로로 재실행 가능. Stage 2 이전에는 학습형 fusion·추가 API가 필요하지 않다. |

### Gaussian 직접 생성 PoC

1. [합성 fixture](demo/rail_splats.py)를 재실행해 15개/2,672개 SH0 PLY와 두 카메라 렌더를 확인한다. 생산 통합 전에는 기존 viewer의 export/재임포트로 축·크기·색·불투명도 순서를 별도로 검증한다.
2. 기존 `dataset/init.ply` 경로를 건드리지 않고 `candidate/splats.ply`와 `candidate/xyzrgb-seed.ply`를 분리한다. 하나는 0 step 렌더용, 다른 하나는 기존 Brush 초기화 실험용이다. 입력 속성 손실을 manifest에 적는다.
3. 난간 ROI에서 기존 seed와 고정 절차 템플릿을 먼저 측정한다. 같은 RGB에서 VLM 수치 직접 작성 / 코드 작성의 추가 이득, 그다음 관측 제약과 짧은 최적화의 추가 이득을 [G군 예산과 하한](05-evaluation-poc.md)에 맞춰 계측한다.

## 통합·품질 분기

- **ROI의 대응점 부족**이면 primitive parameter tuning을 중지한다. 같은 경로에서 더 넓은 기선의 사진을 찾고, 없으면 `unsupported` 한 건을 기록한 후 공개 scan의 통제 실험으로 이동한다.
- **A0의 오차는 작고 coverage가 낮으면** A1을 붙여 새 면의 출처와 독립 held coverage를 측정한다. depth가 hole을 덮었지만 오차가 악화되면 새 면만 제외한다.
- **E0가 기하/편집 기준을 모두 만족하면** 해당 클래스에는 LLM을 도입하지 않고 D1+E0로 확장한다. B가 아티스트 초안에만 유리하면 별도 preview 상품으로 평가한다.
- **D0가 D1보다 나쁘면** 기존 splat을 렌더에만 사용한다. 표면 전용 재학습·CUDA 전환은 별도 프로젝트 결정이다.
- **metric control이 없으면** 상대 blockout 결과까지 완료하고 metric collider/지리 정확도 등급은 미승인 처리한다. 추가 참조가 생기면 provenance를 유지한 새 revision으로 진행한다.
- **상품 검증**은 10m 에셋의 편집 task 녹화·완료 시간·기존 작업 대비 절감분·가격 반응으로 한다. 문서의 예상 인건비나 SNS 반응을 구매 근거로 대체하지 않는다.

**비목표.** 이번 연구에서 repo 변경·훈련·API 실험·배포는 진행하지 않았다. 이후 코딩 에이전트에게 발행할 첫 작업은 I0~I2의 로컬 import와 검증이며, 캠페인 재개를 암묵적으로 포함하지 않는다.
