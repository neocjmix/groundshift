# 02 | Architecture Decision Record
**ADR-01 · 2026-12-04 · PoC 설계 채택, 생산 채택은 실험 후 결정.** 대상은 건물·보도·난간이 섞인 실외 보행 경로다. 고객이 원하는 출력을 ‘원본에서 무엇을 유지하고, 에디터에서 무엇을 바꿀 수 있는가’로 정의한다.

## 선택지별 독립 설계

| 군 | 입력 → 처리 → 독립 산출물 | 기대 품질·실패 형태 | 비용·확장·구현·기존 통합 |
|---|---|---|---|
| A Conventional | train RGB, rig → 기존 SfM과 다중 stereo 및/또는 DAV2 보정 → confidence-weighted TSDF/클리핑 → 삼각망·선택적 decimation. **A0**는 RGB stereo만, **A1**은 calibrated learned depth 추가. | 관측 표면 복원·추적성이 좋다. 가는 난간, 반사, 저시차에서 구멍. 그대로는 창을 개별 편집하기 어렵다. | GPU 없이도 작은 ROI 가능, LLM $0, voxel 활성 면적에 비례. 난이도 중. 기존 증거 활용률 높음. A0는 metric independence 기준이 아니라 model prior 없는 대조군이다. |
| B Pure Agentic | 같은 train RGB crop/영상·작업 지시·빈 Blender → 단일 VLM이 camera와 geometry·반복 패턴을 코드로 구성 → 렌더 비교 후 .blend와 객체 목록. 외부 pose/K/depth/point/segmentation/GS/정답 없음(공통 입력 크기 외 메타데이터 제거). | 간단한 전경의 편집 가능한 blockout. 시점·scale·깊이 ambiguity. 사진과 잘 맞는 ‘납작한 건물’도 가능. | 시작 비용 낮음, 이미지 입력·수정 횟수에 따라 증가. 카메라가 늘수록 context·장면 합치기 어려움. M2 headless로 렌더, 유료 VLM 별도 승인 대상. 통합은 export만. |
| C Geometry-Constrained Agentic | A의 train K/pose·depth·3D obs·label → 에이전트가 객체·topology 제안, 제한된 fit/compare 도구 호출 → e.g. 창 prototype/예외·mesh. GS 없이 독립 실행. | 같은 데이터로 의미 분리·수정 시간 개선 가능. 부정확한 depth나 mask를 고정하면 오답도 정밀하게 fit된다. | 1 worker + 단일 관제, 어려운 객체만 호출. 난이도 중~상, 증거 인터페이스가 주요 비용. 기존 SfM 직접 연결. |
| D 3DGS-first Hybrid | 기존 GS·K/pose·source IDs, 가능 시 원사진 → GS 외관 유지, depth/alpha/normal proxy 또는 원사진 stereo로 구조면 추정 → 분리된 렌더·proxy·collider. 에이전트 없이 성립. | 시각 서비스 보존. 증거 부족 구간은 외관만 제공. Gaussian center floaters와 반투명 splat의 혼합 depth에 특히 취약. | warm cache에서 가장 저렴한 외관 보존. cold 시 GS 학습 비용이 추가. 기존 route/LoD 통합 쉬움. 재사용 전용 알고리즘과 재학습형 PGSR을 분리. |
| E Semantic Procedural | K/pose와 객체 관측 → 유형 분류 → 평면/격자/계단/난간 generator → robust parameter fitting + outlier별 예외 → instanced editable scene. **E0** 고정 선택 규칙, **E1** 에이전트가 제안/예외 검토. | 반복 건축물의 위상·편집성이 좋다. 불규칙한 외벽의 비정규 창·기울기·파손을 덮어쓰는 위험. 나무·지형에는 자유 메시 필요. | 초기 template 개발 비용 높고 인스턴스당 한계비용 낮음. 공통 ID와 객체별 override 필요. 장기적으로 기존 viewer 바깥의 창작 도구에도 유리. |

**채택 조합은 D의 외관 + A의 관측 기하 + E0의 편집 레이어다.** C/E1은 제안 및 검증 도구를 호출하는 선택 경로다. 기존 GS와 신규 증거가 충돌하면 독립 측정/다시점 기하가 우선한다. G0(영상만 재생), G1(관측 면), G2(편집 객체), G3(미터·충돌 인증)를 독립 산출물로 취급한다. 실패한 G3가 G0를 무효화하지 않는다. 같은 목적의 무에이전트 조합 D+E0와 C+E1 사이에 검증 가능한 시간 차이가 있어야 상시 운영을 허용한다.

### 입력 형식에 대한 결정

세 형식은 `sample → calibrated view → evidence` 경계에서 통합한다. 단안 영상에는 렌즈별 카메라 모델, 멀티 360 샷에는 촬영 위치별 panorama rig, 360 영상에는 PTS가 있는 rig 시퀀스를 적용한다. 전 형식을 ERP로 변환하면 일반 영상의 빈 시야까지 채워야 하고, 전부 독립 pinhole로만 취급하면 한 파노라마의 방향별 crop을 다른 위치로 오인할 수 있다. 센강의 기존 파노라마 처리를 보존하고 신규 두 영상 어댑터는 같은 출력 계약으로 별도 검증한다.

선택 기준은 과제별로 다르다. 외벽·개구부의 세부 치수가 목적이면 대상의 유효 픽셀 수와 측면 기선을 우선하고, 양측 거리의 blockout이면 방향별 관측 면적과 경로 연결성을 우선한다. 어떤 프로파일도 metric scale을 자동 획득하지 않는다. 동일 데이터에 검증된 rig baseline·측량 기준 길이·외부 pose가 있을 때에만 실제 관측 조건으로 기록한다. 동일 센서·위치 비교 후 시간 추적 또는 가상 rig의 효과가 작으면 두 경로는 구현을 더 공유할 수 있다. 세 형식 모두에서 CV-only와 optional planner를 비교해 에이전트 사용 여부는 별도로 결정한다.

### ADR-02 · F, 관측과 객체 단위 결합을 비교군으로 추가

**F는 A~E가 이미 생성한 결과를 입력으로 받는 선택적 조합**이다. D가 3DGS 외관과 메시 역할을 분리하는 데 초점을 둔다면, F는 같은 물리 표면에 대한 복수 깊이·메시 후보의 충돌까지 처리한다. 방법 수는 지지 투표 수로 세지 않는다. 타입에 따라 승인 동작이 달라진다.

| 상황 | F의 동작 | 대표 실패와 복구 |
|---|---|---|
| 같은 표면의 양립하는 중간 관측 | 포즈·축척·ray/depth 정의·가림을 맞춘 뒤 공통 목적함수에 stereo 거리, 다중 뷰 윤곽, 물체 제약을 넣고 fit. 보정된 learned depth는 약한 보조 항으로만 사용. | 공통 pose 바이어스가 있으면 모든 후보가 함께 빗나간다. 위치가 다른 정적 landmark/보류 뷰로 진단하고 타일 정합부터 수정. |
| 같은 위치에 물체 해석이 둘 이상 | 열린 난간과 막힌 벽, 실제 창과 반사처럼 서로 다른 topology는 각각 렌더해 개발용 관측·빈 공간 ray로 비교. 판별 불가면 버전이 붙은 대안을 남김. | 두 깊이의 중간에 생기는 이중 외벽, 구멍을 메우는 collider 방지. |
| 겹치지 않는 장점 또는 역할 | 같은 ID 아래 facade mesh, opening/난간 instance, texture/GS를 선택 조립. 근접 상세 메시와 넓은 거리 mesh는 겹침에서 owner와 경계 검사를 거친다. | 완성된 mesh만 있어 출처·단위·검증 뷰가 없으면 정렬된 참고용 variant에 한정. |

처음에는 F를 항상 켜지 않는다. A/D1/E0를 우선 실행하고 미지 영역이나 충분히 큰 충돌에만 다른 후보를 부른다. 검증 개선 대비 검수·추가 연산 비용이 높은 클래스는 단일 경로를 유지한다. [센강에서의 승격·철회 기준](05-evaluation-poc.md)

### ADR-03 · splat을 직접 작성하는 G 실험

G는 F의 `appearance` 후보 공급자로 연결 가능하고 독립적으로도 렌더할 수 있다. `G-direct`는 범용 VLM이 작은 Gaussian 목록을 출력, `G-program`은 범용 VLM이 객체별 생성 프로그램을 작성, `G-feedforward`는 posed RGB→Gaussian 전용 모델이다. 수치 최적화 전 산출물 자체의 품질을 먼저 평가한다. `G-program`에서 허용하는 입력이 RGB뿐인지, A의 pose/윤곽/track까지 있는지 결과에 명시한다. 높은 자유도를 가진 전경 원형·실린더의 구성이 목적이면 GS 프로그램을 시험하고, 원거리 배경·정합 실패는 기존 외관을 유지한다. 이후 관심 구역의 짧은 사진 최적화를 별도 군으로 둔다. 승격 조건은 [05](05-evaluation-poc.md)에 있다. ‘GS를 만들 수 있음’과 ‘지도에서 실제 위치·충돌이 맞음’은 별도의 승인이다.

## 기술 결정과 되돌리는 방법

| 결정 | 근거 | 가역성 및 재검토 조건 |
|---|---|---|
| 기존 3DGS와 viewer/world v1 보존, 구조 패키지를 형제 파일로 발행 | `src/world.ts`가 허용하는 asset/coordinate 규약이 이미 있다. schema를 확장해 기존 viewer가 모든 파일을 읽게 하면 기존 검증을 깨뜨릴 수 있다. | 구조 패키지만 제거하면 기존 경로 독립 동작. GLB용 viewer adapter는 Stage 3 이후 선택. |
| mesh 생성의 기본은 geometry CLI와 버전 고정된 수치 solver | 단순 fitting은 bounded deterministic search로 재현 가능하다. | residual, coverage, editor time에서 반복적으로 실패한 클래스만 agent/pluggable solver 도입. |
| metric gate를 거치기 전에는 임의 SfM 단위 | GPS·에스티메이터의 명목상 metric 성능은 특정 scene 보증이 아니다. 지리 위치와 국소 스케일 인증도 다르다. | 별도 참조 측정·인증이 생기면 metric layer를 추가. 과거 geometry bytes는 재생성할 필요 없이 transform revision을 변경. |
| 단일 에이전트/태스크 + 독립 수치 판정 | SceneAnything의 다중 역할은 유용하지만 비용이 크다. S2Bench의 팀 구성 개선은 모델/규모에 따라 달랐다. | 독립 타일 병렬화만 먼저. 단일 context의 실패와 순시간·품질 이득이 실측된 경우만 담당자 분할. |
| PoC의 편집 canonical은 표준 mesh/instance + 작은 evidence manifest | glTF는 런타임 전송, USD는 variant/참조/authoring에 강하다. 자체 binary와 DB는 신규 유지비용이 크다. | CAD/BIM 요구 시 선택된 클래스만 IFC/CityJSON mapping. USD backend를 바꿔도 evidence ID 유지. |
| 절대 크기·지면·충돌·가려진 영역을 렌더 추측으로 commit할 권한을 주지 않음 | 잘못 막은 계단·출입구와 시각상 빈 공간이 만드는 잘못된 collider는 수정 비용이 크다. | 출처가 있는 독립 각도·측정이 들어올 때 해당 face만 승급한다. 사용자가 요청하는 장면 완성용 별도 variant는 가능. |

## 핵심 연구 질문 11개에 대한 답

1. **LLM의 구조 정확도.** 물체 유형·반복·상대 배치 가설은 가능하다. 입력 뷰 LPIPS와 simulator 정렬 후의 물체 위치에는 실험 근거가 있다. 일반 실외 길이·후면·전역 drift에 대한 허용 오차를 보장하는 연구 결과는 확인하지 못했다. [SceneAnything](https://arxiv.org/html/2611.25340v1) · [SceneRig](https://arxiv.org/abs/2610.28585)
2. **순수 Blender 접근의 이점.** 얇은 봉을 실린더로 편집하거나 한 창 prototype을 N개로 복제하는 즉시 편집성, 사람에게 넘기는 전경 blockout, 제한된 한두 뷰에서의 의미 있는 완성이다. 이점은 작가의 수정 task 시간으로 검증한다. [SEIG](https://arxiv.org/html/2606.02580v1) · [직접 사례](https://teapaw.org/rms80/status/2128534751686619166)
3. **맡기지 않을 것.** 절대 카메라 궤적, 측정 단위, 경계 접합 transform, 통행 가능 판단, 데이터 권리 판정과 최종 gate는 deterministic 또는 사람/측정의 권한이다. 시각 모델은 동적 마스크 후보와 모호한 객체를 제안할 수 있다.
4. **관측 제공 형태.** object ID·frame ID가 붙은 3~6장 contact sheet, GT와 분리된 depth percentile과 단위, sparse plane/slice 요약·confidence·가시성, 필요한 확대 crop을 제공한다. GS는 렌더·alpha·depth 분포와 식별자로 참조한다. 거대한 PLY를 prompt에 넣지 않는다.
5. **좌표 생성 또는 도구 호출.** 에이전트의 출력은 template ID, 관측 ID, parameter 범위/제약, 예외 가설이다. solver가 K와 unit-tagged evidence에서 좌표와 불확실성을 계산한다. B군의 직접 좌표는 실험용 별도 권한이다.
6. **자동 피드백.** source camera에서 Z-buffer/ID/silhouette를 렌더하고 가려짐을 마스킹한 depth·edge·mask residual을 계산한다. 색/LPIPS는 진단값이며 hidden test는 마지막에 1회만 연다. 같은 camera/GS에 되먹인 self-fit과 참 보류를 구별한다.
7. **관측과 추론의 분리.** face range/instance마다 measured evidence·수치 보간·규칙·LLM·unknown 출처를 붙이고 validation 상태는 다른 축으로 둔다. 예를 들어 규칙으로 만든 창 외곽선은 보류 뷰를 통과해도 뒷면의 출처를 바꾸지 않는다.
8. **장거리와 context.** 전체 경로 pose/ID·원점은 하나의 versioned registry에, 작업 단위는 물리 소유 타일과 overlap halo에 둔다. 객체가 양쪽에 걸치면 동일 ID를 reference한다. global loop/landmark 정합은 numeric job으로 모은다. 타일별 독립 scale fit으로 drift를 숨기지 않는다.
9. **3DGS 재사용 절감량.** 006의 6회 학습은 기록상 native wrapper 합계 약 4.17시간. 기존 overlaps는 한 창 480개 중 160개 depth를 재활용한 사례가 있다. 6개 창×24개=144 source slots 중 고유 104개, 겹침 40개다. 모델·입력·split hash가 일치할 때만 6창 전체의 appearance train을 생략한다. 메시 추출·보정·검증은 새 비용이다. [센강 기록](https://github.com/neocjmix/groundshift/blob/c8199d02ab29037a37b3a63bb2cfdc4bb5d26dca/docs/SEINE_FULL_ROUTE.md)
10. **실질 개선 여부.** warm 외관 학습 생략 외에는 미실측이다. A/E0/D0와 동일 입력·동일 편집 지시, 누락·오탐·원가까지 비교한 후 판단한다. 절감된 사람 분(min)이 추가 API와 수치검증 비용을 넘는지를 우선한다. [PoC와 손익분기식](05-evaluation-poc.md)
11. **전용 모델만으로 충분한가.** 관측 면/카메라 복원은 충분할 가능성이 높다. DA3·MapAnything가 좋은 depth/점군을 내더라도 창 하나를 삭제하거나 계단 높이를 편집할 구조는 별도다. deterministic E0가 editor task를 만족하면 그 클래스의 에이전트는 종료한다. [DA3 Table 3](https://depth-anything-3.github.io/assets/da3_tech_report_2025.pdf) · [MapAnything](https://github.com/facebookresearch/map-anything)

## 어떤 에셋을 어떤 고객에게 검증할까

| 제품 후보 | 고객의 구체적 작업 | 납품 최소 요건 | 비용·시장 검증 우선순위 |
|---|---|---|---|
| 3DGS 실사 공간 | 미술감독·현장 답사자가 원래 경로를 살펴봄 | 가시 경로, 조명/시점 범위, 기존 viewer | 기존 자산의 가치 보존. 새 편집 제품 수요와 따로 측정 |
| 편집 가능 저폴리 메시 | 게임 레벨 디자이너가 창·벽 수정 | object ID, pivot, 세부 부재 override, triangle budget | 1순위, 수정 시간 계측 |
| 의미 분리 도시 시설물 | 세트 디자이너가 난간·벤치 교체/숨김 | 클래스, instance·prototype, 관측 근거, 단위 | 저폴리 제품과 묶어 반복 사용 검증 |
| 엔진용 충돌체 | 게임·시뮬레이션 사용자가 통과/차단 확인 | 별도 collider, 관통/빈 공간/경사 시험, scale 검증 | 2순위, 도로망 전체 인증은 보류 |
| 실제 공간 blockout | VFX·무대 작가가 배치·시점 초안 제작 | DCC import, 편집 가능한 큰 면과 camera, 추정 영역 표시 | 1순위, 수정 task로 직접 비교 |
| 실사 텍스처 메시 | 게임 아트에서 viewpoint 변경·relight | UV, 노출/시점 seam, 가려진 부분 명시, source rights | 고비용 후속, 실사 GS 대비 추가 지불 의사 확인 |
| VFX matchmove 씬 | plate 위 CG 요소의 움직임 정합 | 원본 plate/FPS, distortion/undistort mapping, K와 transform, holdout residual | 연속 영상에서만 판매 실험. 센강 정지 ERP에 실촬영 연속 plate를 약속하지 않음 |
| GS+구조 hybrid | 실사 탐색하면서 장애물/외벽을 선택·교체 | spatial alignment, geometry/appearance 토글, 삭제 후 splat 잔상 처리 범위 표시 | 가장 유력한 패키지. 삭제한 창의 원래 GS가 보이면 ghost 처리 전에는 ‘실사 장면에서 완전히 제거’로 안내하지 않는다. |

Unreal의 lens calibration·collision 관련 문서는 고객 작업 형태의 근거다. 판매량 또는 구매 의향 데이터는 확보되지 않았다. 3명 이상 독립 작가에게 같은 10m 묶음으로 import→객체 수정→재출력 과제를 주고 이탈 이유와 실견적을 기록하는 것이 후속 사업 검증이다. [Epic 카메라 캘리브레이션](https://dev.epicgames.com/documentation/en-us/unreal-engine/camera-lens-calibration-quick-start-for-unreal-engine) · [엔진 geometry fallback](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-technical-details)
