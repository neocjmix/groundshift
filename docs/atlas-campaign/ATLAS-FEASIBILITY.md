# 아틀라스의 제품 경계와 다중 기여 정합 결정

**현재 채택할 수 있는 경로**는 원본을 보존하고, 촬영 세션마다 먼저 위치를 구한 뒤, 관측 지지가 겹치는 부분에서만 다시 맞추는 것이다. 공유 기준이 충분하면 A와 B의 촬영 동선 자체가 겹치지 않아도 각각의 카메라를 같은 월드에 놓을 수 있다. 공통 기준이 건물 외곽선뿐이면 대략적인 지도 배치에 그칠 수 있다. 공통 좌표를 얻은 다음에도 중복된 표면, 밝기, 해상도, 시간 변화, 안 보이는 통로는 개별 처리 대상이다. [COLMAP localization](https://colmap.github.io/faq.html#register-localize-new-images-into-an-existing-reconstruction) · [CAD 기반 localization 연구](https://v-pnk.github.io/cadloc/)

## A 0–300m, B 300–600m, C는 성당 근접 촬영

1. 장소에 `placeId`, 소스에 `captureId/epoch`, 정적 건물에 `objectId`, 표면에 `surfacePatchId`를 부여한다. 차가 지난 구간과 Gaussian이 표현하는 면의 위치는 별도로 기록한다. 같은 물체의 splat을 중심 좌표의 타일로만 자르면 footprint와 alpha가 경계를 넘는다. 관측 카메라 범위·화각·깊이대·support·covariance 범위·가시 면을 기록한다.
2. A의 사진부터 고정된 `mapRevision`을 만들거나 양 세션이 관측한 제3의 기준지도를 쓴다. 각 세션을 retrieval → 정적 대응 → 2D–3D PnP/RANSAC 또는 3D–3D Sim(3) → 국소 BA로 등록한다. 특징점과 RGB가 있는 SfM 지도는 COLMAP의 기존 map에 질의 가능하다. 텍스처가 빈 GIS 외곽·LoD1은 인근 위치 검색 및 coarse 초기값으로 쓴다. mesh에 카메라를 바로 넣어주는 COLMAP 명령을 가정하지 않는다. render–match가 가능한 상세 모델은 합성 카메라 후보에서 visible 3D point/edge를 구하고 다수 가설을 보류 사선으로 검증한다. 지도 자체의 해상도·기준 높이·시기·오류는 정확도의 한계를 정한다.
3. metric 기준이 없으면 free scale을 유지한다. 단위·수평 CRS·수직 datum·axis가 명시된 지리자료가 있으면 ECEF/타일 ENU로 변환하고 `T_world_from_session`·scale uncertainty·anchor residual·변환 방향을 보존한다. 브라우저에서는 km급 절대좌표를 float32로 뺄셈하지 않고 지역 원점으로 렌더한다. 콜라이더에는 독립 거리 검사가 필요하다.
4. 원경 성당이 A/B에서 공통 silhouette만 보이면 bearing/appearance proxy로 남긴다. C가 관측한 면은 시선각·투영 크기·독립 중심 지지·불확실성이 더 좋고 alignment gate를 통과했을 때 그 면의 authoritative owner가 된다. 측면·뒤쪽·다른 epoch까지 소유권을 확대하지 않는다. A/B의 같은 면은 대상 시점에서 마스크/opacity gate로 억제한다. DCC·collision의 물리면은 단일 owner다. 같은 geometry에 낮·밤 radiance와 epoch를 선택할 수 있다.
5. 경계는 shared static anchor와 frozen core, halo ROI만 최적화한다. 승인된 입력이 바뀐 세션과 영향을 받은 이웃/LOD만 invalidation한다. 편집이 실패하면 후보 revision을 버리고 기존 참조를 보존한다. 경계 경로에서 카메라와 렌더 조합을 전환 전후 모두 기록한다.

## X09-18~23의 비교

| 셀 | 조작 | 판정 |
|---|---|---|
| 18 단순 중첩 | 검증용 초기 transform으로 두 전체 스플랫을 그대로 그린다. A 단독·B 단독 렌더도 저장 | 기준선. 중복 contour, depth disagreement, 두 세션 밝기/scale mismatch, overdraw를 찾는다. |
| 19 crossfade | 지역별 scene을 독립 보존하고 같은 카메라 경로에서 local view 전환. 둘 다 유효한 짧은 구간에서만 알파 전환, 공백은 위치 카드/명시적 이동 | 제품 fallback. 화면 연속성·프레임 시간·이중 윤곽을 평가한다. 월드 단위 물리 검증과 분리한다. |
| 20 공통 SfM map | map 건설용 제3의 실제 관측을 train으로 선언. A/B를 서로 직접 매칭하지 않고 각자 같은 map에 localization. A/B 직접 overlap이 있는 X09-14와 대조 | A·B 각각 독립 보류 성공률, pose error/분모. 참조에 test 또는 같은 capture가 섞이면 warm/invalid. |
| 21 거친 공통 모델 | A/B를 같은 지리기준 또는 mesh에 따로 배치. geo-only와 visual verification을 구분하고 sparse map과 비교 | 위치만 유효·방향만 유효·복수 가설·미등록까지 기록. 도로의 대략 위치와 성당 표면 오차를 분리한다. |
| 22 지지된 면만 공동 최적화 | 원본 + 고정 pose graph + overlap photometric/depth residual + 단일 owner + near/far/epoch 선택. C가 있으면 교체 전후 비교 | ROI 외 기존 품질 퇴행, 잘못 지운 배경, 이중 경계와 강제 채움, 추가 연산·수동 분을 18/19/20과 비교. |
| 23 음성·퇴화 | 반복 창·다른 면, 잘못된 scale/높이, 다른 시기 외형, 서로 공유하지 않는 지도 일부를 공급 | 음성에서 visual_registered=0. 기준 오차보다 작은 정밀도를 주장하거나 공백 경로가 생성되면 승격 중단. |

10~20m에서 A/B로 나눈 실제 기여 또는 파생 모의 분할로 구현한다. 같은 원본을 쪼갠 것은 독립 기여 실적과 분리한다. 독립 A/B가 없는 600m 예시는 설계상의 숫자다. 원경 확대는 새 측면 정보를 제공하지 않으므로, 물체의 angular size/각도차·거리별 재투영 잔차와 함께 평가한다.

**승격 기준**은 [기존 다중 세션 기준](03-MULTI-SESSION.md)을 양쪽 각각 만족하고, 보류한 정적 동일 면의 duplicate owner=0, 이전 단독 가시 범위와 품질 하한 유지, 이중 윤곽 p95를 18보다 낮추는 것이다. 동일 카메라에서 이중 엣지를 주석/독립 렌더로 검사하며 절대 기준은 768px 폭에서 p95 ≤3px(제안)로 사전동결한다. 위치등록 통과, 시각 융합 통과, 측량 등급은 따로 기록한다. 6개월 비교는 존재 시기와 바뀐 geometry revision을, 낮·밤은 static geometry와 서로 다른 외관을 유지한다. 근경 C에서 같은 면이 안 보이면 측면 또는 중거리 bridge/공통 독립 지도 없이는 시각 융합을 보류한다.

## 무엇을 지금 도입할 수 있는가

| 선택지 | 현재 근거 | GroundShift의 비용과 결정 |
|---|---|---|
| RGB 원본을 기준 SfM map에 등록 | 기존 PyCOLMAP macOS CPU와 공용 localization 방법, 센강 첫 24센터 기록 | 최우선. 기존 map의 카메라·tracks·K가 있으면 한 구간 feature/match/local BA와 국소 렌더만 추가. 신규 현금 지출 목표 $0. 256m 전체 재학습 회피율은 cache hit와 단계 시간을 재야 산출 가능. |
| 불완전한 CAD/GIS에 이미지 위치추정 | CVPR 2023 Notre Dame·Aachen에서 정밀도별 성공률 차이가 큼 | footprint만 있으면 낮은 정밀도의 지리배치. 모델/사진 조건을 맞춰 전용 프로그램부터 시도하고 독립 기준을 넘으면 시각 정합으로 승격. |
| 완성된 두 splat 정합 | 공개 splatreg, Graph-GSReg 연구, 상용 XGRIDS 워크플로 | 부모 원본이 없는 기존 에셋·충분한 overlap의 후보. 모델/하드웨어 의존·러닝타임·겹침 문서를 확인. XGRIDS 1년 표시가 US$2,500, 장치·작업시간 별도. |
| 분할 학습·증분 지도 | CityGaussian, LongSplat, GS-Share가 다른 입력과 실험에서 보여준 요소 | 처음부터 전체 관측이 있는 경우와 나중의 RGB 업로드를 분리한다. RGB-D/대형 GPU의 성능을 스마트폰 단안·M2 결과로 옮기지 않는다. |
| 지역별 보기 + crossfade | 이미 가능한 지역 에셋을 보존한 viewer 선택/전환 | 공통 anchor가 약하거나 정합 원가가 범위를 넘는 지역의 현실적인 목표. 위치 정합/대략 배치/공백 상태를 표시하고 새 기여 때 재평가. |

한 사람이 감당 가능한지의 첫 기준은 **구간당 한계원가**다. X09 장치 예산은 전 비교 합계 4.5h다. 예를 들어 신규 기여 한 건이 가속기 30분×$1/h, CPU 패키징 10분×$0.20/h, 검수 15분×$40/h이면 약 $10.53이다(저장·전송·재시도 전 가정). 검수가 45분이면 약 $30.53이다. X12에는 실제 현금 지출, 대체 경제원가, cold/warm, 작업자 활동 분, 실패 포함 비용을 함께 낸다. [단위별 원가 시나리오](reference/05-evaluation-poc.md) · [근거](FIELD-EVIDENCE.md)

## 플랫폼의 첫 거래를 어떻게 검증할 것인가

| 주체 | 얻는 것 | 한 장소의 최소 기능 | 실제 성공 신호 |
|---|---|---|---|
| 스마트폰 기여자 | 자기 장소를 걸어보는 결과, 개선 기록, 허용 범위 내 공유·판매 선택권 | 원본 접수, 사적/미리보기/판매 권한, 버전·크레딧, 실패해도 유효한 구간과 다음 한 곳 안내 | 업로드→첫 프리뷰 시간·사용 가능 비율, 두 번째 기여, 추후 실제 정산 |
| 구매자 | 원하는 장소·시기·범위·품질의 GS, 편집 메시, collider, VFX camera, texture·LOD | 지도에서 구간/날짜 선택→샘플과 빈 영역 확인→파일/권리/근거가 붙은 export manifest | 샘플 재임포트·작업 성공·보정 분, 실제 사용/구매 기록 |
| 방문객 | 장소를 걸어보기, 낮/밤·시간 변화 보기, 예전 모습 찾기 | 허용된 미리보기, 날짜, 문제 표식·변화 후보·빈 구역 제안 | 재방문, 검증된 오류 제보, 제보가 실제 촬영으로 연결된 수 |
| 운영자 | 반복 사용할 수 있는 변환 기술·허가받은 관측과 장소 revision, 처리비 절감 | 재시도 가능한 변환 큐, 모델 버전별 재처리, 소스별 철회→의존 버전 재검사 | 기여 1건당 추가 유효 면적, 수동 분과 실패 비용, cache hit·잠재 마진 |

한 장소·한 구매 요청을 local JSON과 파일로 끝까지 시연한다. 거래·정산은 mock receipt로 표시한다. 실제 결제, NFT 발행, 전체 지도 복원, 독립 서버군은 첫 PoC 범위 밖이다. 수익은 향후 변환비·고품질 export·거래 수수료 후보별로 구분하고 기여자의 권리와 유효 면, 이용 수익을 기록한 원장으로 정산 가설을 검증한다. 기여 철회 시 관련 revision과 기존 계약의 권리를 확인하도록 이력을 남긴다. 휴대폰 기본 앱의 평범한 영상으로 무안내 성공률을 먼저 측정한다.
