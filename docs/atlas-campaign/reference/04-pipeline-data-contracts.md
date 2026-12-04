# 04 | 파이프라인·좌표·에이전트 도구 계약
**제안 v1.3.** 아래 식별자는 신규 PoC의 인터페이스다. `seine_alignment.py` 등 [03에 명시한 경로](03-system-architecture.md)만 기존 구현이다. S01~S20 각 결과는 `stage.json`을 통해 소비한다. 이 설계에서 ‘geometry service’는 Python CLI가 같은 함수를 호출하는 라이브러리 경계다.

## 0. 촬영 입력 계약

입력 어댑터가 내는 `input-manifest.json`에 다음 레코드를 둔다. 원본 파일, 같은 노출에서 만든 방향별 영상, 기하를 지지하는 위치를 별도로 식별한다. `?`는 선택 필드다.

| 레코드 | 필드와 규칙 |
|---|---|
| `Capture` | `captureId, assetRef:Ref, profile, projection, stereoMode, width, height, acquisitionEpoch, rightsRef, streamId?, timeBase?, lensModelRef?, stabilization, stitchRecipeRef?`. profile은 `mono_video / pano_stills / pano_video`. projection은 `perspective / fisheye / equirectangular / dual_fisheye / unknown`. stabilization은 `none / baked / raw_gyro / unknown`. PTS 단위는 `timeBase=[num,den]`의 유리 초. 사진별 원본 참조는 각각 보존한다. |
| `Sample` | `sampleId, captureId, physicalId, pts?, presentationIndex?, sourcePhotoId?, sampleHash, sequenceId?, sensorTimestamp?, cameraModelRev, calibrationStatus, validMaskRef?, qualityFlags[]`. `sampleId`는 사진일 때 원본 ID와 digest, 영상일 때 asset digest·stream·PTS·presentationIndex 조합의 해시. `sampleHash`는 버전 고정 디코더가 낸 픽셀 digest. 가변 프레임률은 PTS로 접근하고 중복 PTS는 presentationIndex로 구별한다. `physicalId`는 같은 노출의 rig 촬영 단위이며 서로 다른 ID가 곧 유효 기선을 뜻하지 않는다. |
| `DerivedView` | `viewId, sampleId, physicalId, lensId?, projectionRecipeRef, T_rig_from_view, K?, validMaskRef, depthKind?, width, height`. stitched ERP의 tangent는 같은 `physicalId`와 translation=0을 상속. 별도 lens center는 검증된 raw rig에서만 허용. pinhole은 Z, ERP 원래 ray는 radial range를 명시한다. 전방 tangent 좌표에서 `Z=range·ray_unit.z`. |
| `SplitGroup / PairSupport` | `splitGroupId, sampleIds[], role, guardPolicyRev`는 인접·중복 누수 통제용. `PairSupport{objectId,viewIds,centerIds,staticTrackCount,rayAngleDeg,poseQuality,eligible,reason}`는 물체별 기선 판정용. 서로 다른 translated center와 같은 정적 표면의 대응을 요구한다. 같은 위치의 재노출·같은 ERP의 crop에는 지지 중심 수를 추가하지 않는다. |

`assetRef.sha256`는 컨테이너 무결성에 쓴다. 동영상 파일 하나에 train과 test 구간이 있을 수 있으므로 노출 검사는 `sampleId`와 파생 알고리즘이 참조한 시간 구간으로 한다. 시간 양방향 안정화·추적·보간·다중 프레임 depth의 입력 창이 분할을 넘으면 strict에서 제외한다. 디코딩·압축 참조 프레임 때문에 격리 보장이 어려우면 별도 촬영 take로 평가한다. 모델에는 허용된 split의 프레임만 전달한다.

정지 사진은 GPS·index를 후보 검색에 쓰고 확인된 대응으로 연결한다. 영상은 시간 인접 추적 쌍, 이동 후 시차가 있는 쌍, 재방문 쌍을 별도 표시한다. 두 view가 같은 중심이면 `ROTATION_ONLY`, 물체별 잔차/삼각측량 가능 각도 미달이면 `LOW_PARALLAX`, seam·움직임은 `INVALID_REGION`으로 기록한다. 각도 gate는 [05](05-evaluation-poc.md)의 사전등록 조건을 따른다. 캐시는 sample/PTS와 decoder·stitch·stabilization revision, rig와 투영·마스크·split digest를 포함한다.

## 1. 좌표, 투영, 단위

- 행렬은 **row-major 직렬화, 열벡터 곱**으로 통일한다. `T_A_from_B`는 B좌표 점을 A로 옮긴다. `T_route_from_tile`은 양의 scale을 갖는 similarity이고, `T_world_from_cam`은 rigid pose다. scale은 translation/position에만 반영하고 카메라 basis는 회전만 합성한다. 입력 `cameraToWorld`는 이미 viewer-world인 경우가 있어 `assetToWorld`를 반복 적용하지 않는다.
- CV camera는 RH +X right, +Y down, +Z forward. `K=[[fx,0,cx],[0,fy,cy],[0,0,1]]`, 픽셀 중심은 좌상단 픽셀 중심 (0,0). 왜곡 제거 pinhole에서 `p_c=Z·K⁻¹[u,v,1]ᵀ`. radial range `ρ`에서는 단위 ray에 ρ를 곱한다. `T_world_from_camGL = T_world_from_camCV · diag(1,-1,-1,1)`, viewer/Blender camera local은 -Z forward/+Y up. ERP 원점·longitude 방향·wrap·crop quaternion은 버전 고정 projection에서 가져온다. synthetic seam ray round-trip으로 확인한다.
- `frame=route-sfm`은 기존 baseline의 임의 단위다. Y-up viewer 좌표 및 DCC의 up-axis는 각각 명시된 별도 frame. GIS가 있으면 원본 WGS84 lon/lat(deg), 고도와 vertical datum/epoch/오차를 보존하고 ECEF(EPSG:4978)→지역 ENU(E,N,U,m)로 변환한다. 타원체고/정표고 불명 시 절대 높이 미검증. global ENU는 float64, tile origin을 빼서 GLB vertex float32. ENU→glTF RH Y-up은 `(E,U,-N)`. Blender 세계로는 명시된 Z-up 변환 사용. USD의 metersPerUnit/upAxis를 writer에서 설정한다.
- **unit 상태**는 `sfm_arbitrary | meter_estimate | meter_verified`. 단일 known distance로 국소 scale을 정해도 방향·절대 위치는 미정이다. georeference는 분산된 비공선 3D control ≥3로 Sim(3) fit, 별도 ≥2 check point와 공간 분포·측정 uncertainty·잔차를 기록한다. 기준점이 거의 일직선이거나 수직 정보가 없으면 인증 축을 제한한다. scale 검증에는 fit과 분리한 기준 길이 ≥2개를 사용한다. `meter_estimate`일 때 m 표시는 추정 라벨을 요구하며 제출용 cm gate는 `null`.
- 모든 이미지 crop/resize는 `A_pixel_from_source` 또는 비선형 ERP projection descriptor와 유효 영역을 기록한다. `K_input=A·K_native`는 pinhole resize/crop에만 적용. 원본 distortion 모델, near/far, NPY dtype/endian, invalid mask·sentinel, Z/range/disparity 구분이 없으면 `BAD_FRAME`이다. 모델 confidence와 공간 단위를 혼용하지 않는다.

## 2. Canonical Scene Representation

기하 binary를 새로 만들지 않는다. **권위 있는 데이터**는 revision manifest, 관측 sidecar와 메시/프로시저 참조의 묶음이다. GLB로 편집·전달할 때 손실되는 관계나 출처는 JSONL에 유지한다. 규칙으로 값을 갱신한 뒤 mesh를 다시 내보내며 최종 GLB를 reverse-engineer하지 않는다.

| 표현 | 장점 | 선택과 제약 |
|---|---|---|
| OpenUSD | asset reference, instance, composition/variant, xform, primvar, authoring layer | 복합 authoring와 .blend/USD 납품 후보. 소형 MVP의 mandatory dependency에서 제외. USD/GLB만으로 원본 hash와 evidence query 계보가 충분하지 않다. |
| glTF 2.0 / GLB | runtime mesh/material/node transform, 여러 node가 같은 mesh를 참조 | PoC 기본 전달물. identity는 `node.extras.objectId`, primitive group/face map은 sidecar. 지오메트리 수정으로 triangle order가 바뀌면 remap을 재발행한다. 비미터 제품은 core glTF m 규약과 혼동되지 않게 아래 제한을 따른다. |
| OGC 3D Tiles 1.1 / CityGML·CityJSON | georeference·LoD·bounding volume, 건물 지리 의미 | GIS 소비자가 생기면 ENU/ECEF 확인 뒤 packaging. 3D Tiles는 runtime HLOD, CityJSON은 도시 객체 교환에 적합. fitting log·실험 증거는 별도. |
| 작은 JSON/JSONL + NPY/표준 mesh | 유효 영역·출처·revision·작업 중단 기록, 간단한 grep/diff 가능 | 기존 `world.json`을 그대로 참조한다. scene 전체 mesh를 별도 proprietary format으로 복제하지 않는다. |

**임의 단위 export.** 표준 metric GLB/IFC/GIS는 `meter_verified` 또는 명시적으로 추정 단위를 허용한 별도 preview에서만 발행한다. Stage 1에서 Blender local/.blend 또는 PLY + units manifest를 기본으로 쓴다. 단위 미검증 GLB가 필요한 editor preview는 1 SfM unit을 임시 1 scene unit으로 시각화하고 파일명 `preview-unscaled.glb`·node extras·동봉 화면에 경고를 표기한다. 실측 치수·collision 패키지로 유통하지 않는다. [OpenUSD](https://openusd.org/release/api/usd_geom_page_front.html) · [glTF](https://github.com/KhronosGroup/glTF) · [3D Tiles](https://www.ogc.org/standards/3DTiles/) · [CityJSON](https://www.cityjson.org/specs/)

### 필수 record 사전

`Id`는 불투명하고 타입별로 고유, `Ref={uri,sha256,mediaType,bytes}`. 실파일 SHA는 64 lowercase hex, URI는 job root 상대 경로, `bytes≥0`. 임의 JSON의 `NaN/Inf` 금지. `Vec3` 길이 3, `Mat4` 4×4. 모든 schema에 정수 `schemaVersion`. reference 무결성·좌표·단위는 구조 검증 뒤 별도 검사한다.

| Record | 필수 필드와 의미 |
|---|---|
| Scene / SpatialTile | `Scene{id, frameId, unitStatus, sourceManifest:Ref, split:Ref, tiles:Id[], appearance?:Ref}`. `Tile{id,core,halo,frameId,routeFromTile,ownerIds[],neighborIds[],startRank,endRank}`. core/halo는 동일 frame AABB 및 source IDs. |
| Frame / Transform | `Frame{id,parentId?,axes,unit,verticalDatum?,origin?,transformRef?}`. `Transform{from,to,scale,R3x3,t,fitControlIds[],checkControlIds[],covRef?,methodId}`. SO(3), positive scale, frame graph 단일 경로 검사. |
| CameraObservation | `{id,viewId,sampleId,physicalId,epoch,image:Ref,split,rigId?,projection,width,height,K?,distortion?,T_frame_from_camCV,frameId,pixelMapRef,maskRef?,poseSource,poseRev}`. 같은 ERP tangent는 동일 physicalId, 같은 분할을 상속. |
| Depth / GeometryEvidence | `Depth{camId,kind,unit,raw:Ref,valid:Ref,calibration?,methodId}`, kind ∈ `relative_inverse_z, z, radial, disparity`. `Evidence{id,kind,camIds[],sourceRefs[],frameId,split,roiRef,sampleRef?,sigmaRef?,methodId,ancestors[]}`. 거리 원천 `triangulated, lidar, learned_depth, splat_depth, manual_label, geo_control` 등. |
| SemanticObject / Instance | `Object{id,class,ownerTile,instanceId?,observations[],relations[],epoch,status}`. `Instance{id,objectId,prototypeId,T_tile_from_proto,overrides,exceptionMaskRef?}`. 관계 `supportedBy,adjacentTo,partOf,repeatsAlong,occludes`는 방향·evidence 보유. prototype과 physical instance의 동일성을 분리. |
| Primitive / Mesh / Material | `Primitive{id,type,paramSchema,params,bounds,frameId,generatorRev,evidenceIds[]}`. `Mesh{id,buffer:Ref,topologyHash,groups:Ref,lod,role}`. 역할 `appearance,structure,collision`. `Material{id,colorSpace,baseColor,textureRef?,uvSet?,sourceIds[],rightsRef}`. normals·winding·UV는 vertex/face 인덱스와 일치. |
| Confidence / Provenance | `Support{distinctCenters,minRayAngleDeg,visibleFraction,fitResidual,unit,sigma?,calibrationId?,validMaskRef}`. `FaceGroup{meshId,faceStart,faceCount,objectId,origin,methodId,evidenceIds[],support,validationId?}`. 동일 mesh의 face들은 한 기본 origin으로 완전 분할, sourceRefs는 복수 가능. |
| ReconstructionMethod / Revision | `Method{id,kind,codeSha,parametersRef,weightsSha?,environmentHash,licenseRef}`. `Revision{id,parent?,inputDigest,stageVersions,objectIndex:Ref,meshRefs[],evidenceIndex:Ref,validationRefs[],rightsRef,status}`. geometry·semantic·scale revision을 따로 식별. |
| ValidationResult | `{id,candidateId,splitHash,role,validatorSha,referenceType,metric,unit,value?,validCount,eligibleCount,coverage,status,reason?,thresholdRev}`. status `PASS/FAIL/NOT_RUN/INSUFFICIENT_EVIDENCE`, 검증 불가 숫자는 null. |

**출처와 검증은 독립 축이다.** `origin=observed`는 실제 lidar/측점 또는 서로 다른 물리 중심의 대응으로 지지된 **가시 patch**에만 쓴다. 단일 learned depth·GS render만 있는 부분은 `unverified`+method로, 인접 샘플 사이의 제한된 면은 `interpolated`+길이·범위로, template 생성은 `procedural`, 에이전트 임의 완성은 `llm_inferred`로 표기한다. 수치 fitting은 method다. 실제 지지를 갖는 영역을 support mask로 잘라냈을 때만 그 영역의 origin을 관측으로 표시할 수 있다. 미관측·기각은 `unverified` 또는 geometry 부재로 표현. 관측 앞면과 생성 뒷면은 별도 face group. 분류 확률, depth residual, 가시 면적을 하나의 근거 없는 확률로 축약하지 않는다. confidence를 확률로 내보낼 때는 독립 GT calibration curve와 평가셋 버전이 필요하다.

## 3. 20단계 실행 DAG

아래 비용은 **Stage 2 10m warm 작업 한 건에 대한 예산 배분 제안**이다. M=일반 CPU/MPS 기하 작업, R=렌더·패키지 CPU, L=LLM, H=사람. 각 %는 해당 자원 풀 내부 작업 추정이며 시간 실측이 아니다. 순차 20회 호출을 뜻하지 않는다. 헤드리스·GPU는 실제 사용 장치에서 한 번씩만 청구한다. 총원가와 사람이 보는 시간은 [05](05-evaluation-poc.md) 참조.

| 단계 | 입력 → 출력·저장 | 실행 주체·의존 / 캐시·병렬 | 검증 / 실패 복구 | 비용 동인 |
|---|---|---|---|---|
| 01 ingest | 원본·job/rights → source manifest | CPU adapter, hash 단위 재사용·병렬 읽기 | 크기/SHA/license 불일치 격리. native 없으면 정적 inventory만 | M 2%, I/O |
| 02 select | sample/PTS → split·guard, keyframes, view recipes·RGB | 영상은 FFmpeg, 파노라마는 tangent, sample/recipe별 캐시 | 물리 중심·기선·회전·블러·seam 검사. coverage 부족은 구간 변경 | M 3% |
| 03 pose | train view와 카메라 모델 → poses, track IDs, covariance 진단 | PyCOLMAP CPU. 일반 영상은 렌즈별 camera, 파노라마는 fixed rig. train split 동일 때만 reuse, 창별 | 등록률·기선·재투영·연결성. 불연결 component 분리, GPS 대입 금지 | M 12% |
| 04 depth | K/pose/ROI → relative/z/radial/conf NPY | DAV2 MPS·SGBM CPU·선택 DA3, frame/group별 | affine denominator/깊이 kind·held-track residual. OOM은 batch 축소, 기각 유지 | M 18% |
| 05 fusion | valid Z/pose/mask → TSDF blocks·obs cloud | CPU sparse voxel, halo별. 공간 해상도와 split key | 최소 view·free-space veto·weight>0, 미지 보존. 마스크가 갱신되면 해당 블록 재계산 | M 16% |
| 06 segment | RGB → class/instance PNG·occlusion/dynamic mask | 라벨/CPU 특징·선택 SAM small. 04와 병렬, **05의 선행 조건** | 경계/ID 수동표본. 불일치 pixel은 unknown. 재label하면 fusion invalidate | M 12%, H |
| 07 associate | mask·tracks·pose → obs→object edge JSONL | epipolar/3D 근접·재투영 IoU bipartite matching, 인접쌍 병렬 | one-to-one·시간 일치. 최소 두 후보 차가 작으면 split 유지, merge 보류 | M 5% |
| 08 partition | 물리 궤적·align → core/halo/owner | 기존 창 우선, 03 뒤 먼저 수행. source rank 고정 | 동일 객체 owner 1, neighbor anchor 기각 시 분리 유지 | M 2% |
| 09 graph | 객체/연결 → graph snapshot | 단일 merge, 종류/관계 검증. 08·07 후 | dangling ref·순환 partOf 불허. 충돌은 중간 상태 보존 | M 1% |
| 10 evidence | mesh/cloud/mask/graph → plane/edge/section support | CPU RANSAC/line fitting, tile/object별 | 최소 support, normal·거리 분포, 순수 learned evidence 구분 | M 8% |
| 11 plan | 그래프와 증거 → template plan JSON | 규칙 우선·모호한 사례만 VLM, prototype별 cache | unknown class→free mesh/abstain, 허용된 파라미터만 | L 또는 M 1% |
| 12 generate | plan·prototype → primitive+mesh candidate | 결정론적 generator, 버전·seed별 cache | winding, finite, 범위 검증. bounds 불량이면 reject | M 3% |
| 13 fit | 후보+train support → params/covariance/residual | bounded SciPy least_squares/IRLS, integer 구조는 제한 열거, 객체 병렬 | conditioning, 관통, dev 개선. 퇴화 시 더 단순한 primitive·미지원 | M 9% |
| 14 refine | dev 잔차+가시성 → 다음 proposal 또는 stop | 선택적 VLM, geometry worker 재실행. previous best 유지 | 최대 2회 수정·같은 proposal hash 반복 종료. hidden test 접근 불가 | L, M 2% |
| 15 validate | 후보+독립 camera/GT → metrics+coverage | CPU raycast/렌더, dev/test profile 별도. view별 | 같은 camera 재투영과 independent GT 구분, 공통 조상 표시. fail이면 승급 보류 | M 4%, R 45% |
| 16 mesh/texture | accepted geom·train RGB → UV, mesh, source map | QEM/UV/bake, headless CPU 병렬 제한 | 경계·normal·가림·노출·권리. 단색 proxy fallback, 잘못된 텍스처 버림 | R 30% |
| 17 collision | 검증된 support→간소 collider+unknown footprint | CPU prism/hull/walkable surface | doorway open, thin rail·tread swept capsule/raycast. scale 미검증은 preview만 | M 1%, H |
| 18 stitch | owners/halo/Sim3 → route refs+seam report | 그래프 단일 revision, 인접쌍 check 순서 고정 | 공유 vertex·gap·normal·중복. fail이면 old neighbor/현재 candidate 격리 | M 1%, R 5% |
| 19 LOD | mesh/instancing → L0/L1/L2 + remap | CPU QEM·silhouette 보호, prototype 단위 | projected deviation, topology·evidence remap. 불량 LOD 드롭 | R 10% |
| 20 export | revision+rights+리포트 → local package·digest | GLB/.blend/옵션 USD, notices, atomic rename | 파서→재임포트→치수/instance/카메라 왕복. 실패 시 이전 rev 유지 | R 10%, H |

05가 쓸 static mask가 없으면 geometry fuse를 시작하지 않는다. 전체 순서는 01→02→03→08, 02→06, 03→04, (03,04,06,08)→05, (03,06,08)→07, (07,08)→09, (05,09)→10~15, 이후 16·17을 분기해 18~20으로 합친다. 최종 test는 LOD·export 재임포트 버전에도 수행한다.

### 복수 복원 결과의 입력과 판정 계약

`propose_fusion`은 geometry worker의 로컬 함수다. 동일한 역할에 대한 결과는 `objectId + surfacePatchId + role`에서 비교한다. 여러 역할을 묶어 export하는 작업은 `compose_roles`로 구분한다.

| 개체 | 필수 내용 |
|---|---|
| `Hypothesis` | `id, objectId, patchId, role, methodId, frameId, unitStatus, transformRev, epoch, ancestorSampleIdsRef, parentPoseRev, parentDepthRefs[], supportMaskRef, visibleMaskRef, candidateRef, origin, splitHash`. depth 후보는 `depthKind, scaleCalibrationRef?, residualUnit`을 추가한다. 기존 최종 mesh는 `candidateRef`로 올릴 수 있고 출처가 불분명하면 `origin=unverified`. |
| `FusionDecision` | `id, policyRev, objectId, patchId, role, inputIds[], action, retainedIds[], droppedIds[], reasons[], lineageGroupsRef, trainEvidenceRef, devReportRef?, ownerId?, boundaryRef?, outputRef?`. `action`은 `joint_fit / select / compose_roles / variants / unknown`. `unknown`에는 오류를 0으로 넣지 않는다. 검증 test는 최종 고정 revision에만 연결. |
| 실패·복구 | `FRAME_MISMATCH / SCALE_UNRESOLVED / EPOCH_CONFLICT / SHARED_LINEAGE / FREE_SPACE_CONFLICT / AMBIGUOUS / SEAM_FAIL`. 좌표와 단위 문제는 정합 후 재실행. 공통 조상은 가중 상한 사유, 실제 가시 ray의 빈 공간 침범은 구조 승인 기각. 같은 기준 내 승자가 없으면 기존 승인본 또는 `unknown`. |
| 권한·캐시 | 입력들은 immutable. 키는 정렬된 후보 digest·입력/pose/registration revision·가시 mask·split·policy·weights digest. 동일 정책 재시도는 같은 결과. agent가 후보를 요청할 수 있으나 수치 판정과 owner commit은 기존 validator·coordinator가 맡는다. |

1. **호환성 검사.** 동일 epoch·frame·scale·표면 ID를 확인한다. 상대 depth의 scale/shift는 train anchor로만 보정하며 ray range와 camera-Z를 변환한다. 픽셀 대응은 양방향 투영·가림·정적 마스크로 검증한다. opaque 표면 앞의 실제 확인된 free-space만 veto에 사용하고, 유리·반사·임시 차량·미관측 ray는 보류한다.
2. **계보와 잔차.** 같은 파노라마의 방향별 crop, 그 사진을 본 DAV2와 그 결과에서 초기화한 GS는 공통 조상을 상속한다. ROI에 같은 원본·depth를 반복 사용한 항은 그룹당 총 가중치 상한을 두고, 부분 중복은 공유 원본별 잔차를 한 번씩 집계한다. 포즈 revision 공유도 별도 표기한다. 알고리즘이 달라도 독립 관측 중심 수는 늘어나지 않는다.
3. **같이 맞출 수 있는 경우.** 같은 물리 표면의 단일 깊이 군집만 joint fit 대상으로 하고, 물체 경계·normal break로 표면을 분리한다. 시작 목적함수는 `Σ_g W_g Σ_i a_gi Huber(r_gi/s_g) + λ·R_shape`. `Σ_i a_gi=1`, `W_g`는 계보·가시성·근거 유형별 상한, `s_g`는 train에서 구한 종류별 residual scale이다. stereo는 거리 잔차, mask는 px 윤곽 잔차로 각각 정규화한다. depth confidence를 바로 역분산으로 해석하지 않는다. σ가 없으면 dev에서 동결한 허용폭을 사용하고 확률은 내보내지 않는다. 약한 prior만으로 지지 영역을 확장하면 그 face는 추론/보간 계보를 유지한다.
4. **충돌한 경우.** 검증된 관측이 서로 다른 깊이 층·위상·ID를 지지하거나 front/back 매칭을 구분할 수 없으면 각 후보를 그대로 보존한다. 고정된 dev camera에서 동일 마스크·윤곽·점 잔차·통행 여부를 판정하고, hard gate를 통과한 후보 중 공통 면 오차 및 coverage에서 구분될 때만 선택한다. 차이가 검증 오차 이내면 `variants`, 지지 자체가 없으면 `unknown`이다. 확인되지 않은 개구부는 물리 collision 범위에서 제외하고 범위 마스크를 제공한다.
5. **최종 결과만 있는 경우.** 실측·원본 카메라·공통점 중 가능한 정합 근거를 기록한 뒤 대응 patch를 분할한다. 겹침은 하나의 owner mesh만 export하고 이중면·gap·normal·가시 경계를 검사한다. 충분히 확인된 seam만 봉합하고 부족하면 별도 instance/variant로 남긴다. 편집 객체를 이동했을 때 기존 GS에 원래 물체가 남는 경우 `appearanceBinding=unresolved`로 기록하고 해당 편집은 mesh-only 뷰로 검수한다. [수치 승인 실험](05-evaluation-poc.md)

### 명시적 Gaussian 산출물과 작성 프로그램

`SplatCandidate{id,objectId,frameId,unitStatus,roiRef,kind,shDegree,attributeSchema,paramsRef,origin,sourceIds[],seed,calibrationRev?,programRef?,parentId?,rendererRev,refineSteps}`. `kind`는 `literal / procedural / feedforward / optimized`다. `origin`은 객체/patch별 기존 출처 의미를 유지하며, 학습형 최적화를 거쳐도 보이지 않는 쪽은 계속 추론으로 표시한다. 해당 Gaussian을 증거가 있는 면으로 승격하려면 구조 검증 절차를 별도로 통과해야 한다.

- 작성 시 표현은 `μ∈R³, σ∈R⁺³, q=(w,x,y,z), α∈(0,1), SH[(L+1)²,3]`. 공분산 `Σ=R(q) diag(σ²) R(q)ᵀ`. 저장할 때 사용하는 Graphdeco 계열 PLY 규약은 `scale_i=ln(σ_i)`, `opacity=logit(α)`, 단위 quaternion, SH0에 `f_dc=(rgb−0.5)/0.28209479`다. 색공간·SH 계수 순서·행렬 축을 manifest에 기록한다. SPZ/RAD/Brush 포맷을 같은 바이너리로 가정하지 않는다.
- `emit_splats(plan,roi,frame,limit,seed) → candidateRef, count, bbox, lineageRef`. 첫 버전 연산자는 `emit_explicit`, `sample_cylinder`, `sample_plane`, `instance`. 프로그램/직접 목록에 splat 수·메모리·bbox·scale 범위를 지정한다. NaN, 유효하지 않은 quaternion, 음의 scale, 범위 초과는 기각한다. 납품 시 prototype/instance/override 목록을 남겨 Gaussian 인덱스가 바뀌어도 상위 객체를 편집할 수 있게 한다.
- `render_splats(candidate,cameraRefs,maskRef) → RGB,alpha,contributionIds?,timing`. 렌더는 train/dev와 final test를 분리한다. splat-derived depth는 표시용이며 지오메트리 정답에 쓸 수 없다. `refine`는 새 revision을 만들고 입력 RGB·step·updatable attributes·densify/prune·동결 ROI를 기록한다. 객체별 index가 바뀌면 parent map도 기록한다. freeze나 lineage 추적이 없는 optimizer는 ROI만 분리한 복제 실험 또는 전체 재학습으로 표시한다.
- 저장 장치 적합성은 `export → independent reader → render`로 시험한다. 상수색을 geometry scale로 오독하거나 축을 뒤집으면 원점·색 패치·타원 장축 fixture에서 실패해야 한다. 동봉된 CPU 렌더는 SH0·항등 회전을 쓰는 두 예제만 다루는 참고 구현이다. GroundShift 브라우저 뷰어/Brush에서의 native 검증은 후속 항목이다. [형식 원본](https://github.com/graphdeco-inria/gaussian-splatting/blob/main/scene/gaussian_model.py)

## 4. 에이전트 인터페이스

모든 요청 `Req{schemaVersion:1,requestId,sceneId,tileId,baseRevision,splitHash,scope,params}`, 응답 `Res{requestId,status,artifactRefs[],values,support?,error?,resourceUse}`. `scope=train|dev`만 agent에 발급. 모든 3D 수치는 `{frameId,unit}`, 모든 영상 좌표는 `{camId,pixelMapId}`를 동반한다. enum·bbox·digest·입출력 크기를 schema로 검사한다. 대량 데이터는 제한된 통계·thumbnail과 reference를 돌려준다.

| 도구·권한 | params → values/refs | failure 및 신뢰도 |
|---|---|---|
| `inspect_tile` 읽기 | `{lod,bbox?,classes?,maxObjects≤40} → {frameId,unit,neighbors[],objectIds[],coverageByClass,contactSheetRef,budgetLeft}` | `NO_TILE,STALE_REV`. core/halo·물리 중심 수 제공 |
| `get_observations` 읽기 | `{objectId,views≤6,modalities:[rgb,mask,K,pose,z,gs],roi?} → {cameraRecords[],cropRefs[],zKind,epoch,visibility,provenanceIds[]}` | `NO_SUPPORT,BAD_FRAME,SPLIT_DENIED`. 그림마다 camera ID·투영·unit·invalid mask |
| `sample_geometry` 읽기 | `{objectId,frameId,bbox,sourceKinds[],maxPoints≤1024,seed} → {sampleRef,quantiles,normalStats,baselineRange,measurementKinds}` | `MIXED_UNITS,EMPTY_ROI`. 실측/학습/GS 개별 통계, depth sample의 correlation 포함 |
| `fit_model` 계산 | `{type:plane/cylinder/polyline/stair/grid,obsIds[],frameId,bounds,robustLoss,seed} → {fitId,params,covRef?,inlierIds[],residualP50P95,condition,unit}` | `DEGENERATE,INSUFFICIENT_PARALLAX`. metric 승급 권한 없음 |
| `propose_geometry` 후보 쓰기 | `{objectId,templateId,templateRev,fitId,exceptionIds[],constraints[],originByGroup,parent} → {candidateId,meshRef,graphDeltaRef}` | `UNKNOWN_TEMPLATE,UNBOUND_PARAM,UNSUPPORTED_SURFACE`. 규칙/LLM 면에는 출처 필수 |
| `refit_candidate` 계산 | `{candidateId,freeParamNames[],bounds,lossRev,maxEval≤100} → {newId,delta,trainBeforeAfter,rank,stopReason}` | `ILL_CONDITIONED,BOUND_HIT,NO_GAIN`. original candidate immutable |
| `render_diagnostics` 읽기 | `{candidateId,camIds≤6,passes:[z,id,normal,edge,rgb],size≤768} → {passRefs[],cameraHash,validMaskRef}` | `BAD_PROJECTION,OOM`. z convention·occlusion 분모, 모델 judge 점수 없음 |
| `score_candidate` 읽기 | `{candidateId,profile:dev,metricSet,againstRevision?} → {reportRef,coverage,metrics[],regressions[]}` | `REFERENCE_LEAK,INSUFFICIENT_EVIDENCE,REGRESSION`. 기준별 reference type·support·분모 |
| `check_boundary` 읽기 | `{candidateId,neighborRev,sharedIds[],profile} → {gapP95,normalP95,duplicateIds[],seamRef}` | `NEIGHBOR_CHANGED,NO_SHARED_IDS`. 겹침 길이·독립 support 수 기록 |
| `finalize_revision` **코디네이터 전용** | `{candidateIds[],parent,devReport,rightsRef,expectedHead,manifestDigest} → {revisionId,decision,receipt}` | `CONFLICT,RIGHTS_HOLD,GATE_FAILED`. CAS·idempotent; agent는 승인 요청만 기록 가능. 최종 test 기록은 평가기 전용. |

`error={code,message,retryable,affectedIds,previousGoodRevision?}`. 재시도 가능한 일시적 I/O는 동일 requestId·payload로 1회 재전송. 동일 id에 다른 payload는 `CONFLICT`. stale parent는 최신 revision에서 evidence/제약을 다시 읽고 새 proposal을 만든다. 증거 부족·unit 불일치는 반복하지 않는다. 두 tile을 동시에 바꾸는 경우 단일 manifest CAS로 둘 다 승급한다.

**창문 예제.** 개발용 요청 `fit_model({type:"grid",obsIds:["obs-west-02","obs-west-05","obs-west-08"],frameId:"wall-17",bounds:{cols:[3,8],rows:[1,3]},robustLoss:"huber",seed:42})`. solver는 가능한 행·열 수를 열거하고 assignment 및 UV 잔차를 계산한다. `fitId`가 `propose_geometry`의 입력이다. 최솟값 후보에서 한 칸의 지지가 없으면 `overrides=[{slot:[1,2],state:"unknown"}]`로 남긴다. 가려진 칸과 실제 매립된 칸은 다르다. 충분한 별도 시점에서 벽돌면이 관측돼야 `state:"filled"`로 전환한다. 규격 치수는 모델이 임의 입력할 수 없다.

### Stage 1의 기하 알고리즘과 JSON fixture

아래 상수는 프로토콜 초깃값이다. 거리 단위가 불명확한 자료를 위해 `b`를 서로 다른 인접 physical center 간 거리의 중앙값으로 정의한다. b가 수치적으로 0이거나 유효 기선이 없는 tile은 기하 생성을 중단한다.

1. **조합할 관측.** 다른 physical ID의 crop 쌍만 후보로 삼는다. 동일 static semantic ROI이고 triangulation ray angle이 2° 이상이며 양쪽 카메라에서 양의 Z인 track을 사용한다. edge·가림·sky/nadir는 mask로 제거한다. 깊이 흔들림·기선 각의 분포를 저장한다. 각도가 작은 먼 외벽에는 넓은 기선의 다른 이웃을 먼저 조회한다.
2. **면 결정.** 비공선 3점 RANSAC, seed 42, 최대 1,000 hypotheses. 초기 inlier 허용폭은 `max(0.005b, 2.5σpoint)`이고 개별 σ 미상 시 `0.02b`. 서로 다른 3개 train 중심, 분산된 30개 이상 static support가 없으면 보류한다. weighted orthogonal plane fit 후 local UV를 구성하며 스팬이 한 방향에만 몰리면 면/창 폭 추정을 보류한다.
3. **면의 범위.** sparse inlier의 직사각형 hull 전체를 관측으로 만들지 않는다. UV occupancy grid에서 visibility/depth 지지표를 만들고, 2개 이상 서로 다른 중심의 valid support가 있는 cell까지 clip한다. TSDF 초기 voxel `0.01b`, truncation `4×voxel`, valid unclipped ray만 통합. 노이즈가 cell보다 크면 결과에 표시하고 free-space와 충돌하는 cell은 삭제 또는 unknown. 양의 free space와 ‘한 번도 안 봄’을 구분한다.
4. **대응과 가림.** mask를 다른 camera로 depth warp한 뒤 예상 표면이 z-buffer 앞쪽에 있는 유효 영역만 IoU를 계산한다. 클래스·epoch·epipolar(예: 2px @768) gate 후 linear assignment. 후보 IoU≥.5, 차선과 차≥.1을 초기 승인값으로 두고, 반복 창은 벽 로컬 좌우 순서·층 순서를 보조 제약으로 쓴다. ID가 애매하면 두 후보를 유지하며 병합하지 않는다.
5. **창 열 fitting.** train mask 네 모서리 ray와 외벽 plane의 교점으로 UV 사각형을 얻는다. Hungarian assignment와 Huber loss로 pitch·height·origin 및 instance offset을 맞추고 미지원 슬롯에 벌점을 주어 누락된 창을 허용한다. 공유 template 대비 독립 offset이 dev boundary residual을 개선할 때만 override를 남긴다. 불규칙한 모양이 계속되면 그 instance는 freeform으로 내리고 나머지만 template을 공유한다.

다음은 **합성 예시**다. 실행 시 실제 수치는 worker가 채운다. 해당 object의 뒷면 2개 face는 규칙 생성이며 승인 대상 관측 면적에는 포함되지 않는다.

```json
{
  "schemaVersion": 1,
  "meshId": "mesh-west-wall-r1",
  "faceStart": 12,
  "faceCount": 2,
  "objectId": "obj-west-wall",
  "origin": "procedural",
  "methodId": "wall-extrude-v1",
  "evidenceIds": [],
  "support": {
    "distinctCenters": 0,
    "minRayAngleDeg": null,
    "visibleFraction": 0.0,
    "fitResidual": null,
    "unit": "sfm_arbitrary"
  },
  "validationId": null
}
```

이 fixture로 `observed` 승격 요청이 오면 `INSUFFICIENT_EVIDENCE`를 반환해야 한다. `origin`과 별개로 `validationId`가 null이거나 검증 profile에 scale·free-space 시험이 없으면 metric collider exporter가 해당 face를 제외한다.

### 피드백, 비용, 재현성

수치 목적함수는 `L=Σ w_d·Huber((z_render−z_obs)/σ_z)+Σ w_e·Huber(edge_px/σ_px)+λ_s(1−IoU)+λ_p·prior+λ_x·penetration`. 깊이 residual은 유효·정적 가시 픽셀, silhouette는 가시 silhouette에서만 계산한다. 각 항은 유효 샘플 수로 정규화, 표준화 중 σ 하한을 설정한다. 시작 가중치는 depth 1, edge 1, silhouette 1, prior 0.1, 관통은 하드 veto와 연속 penalty 병행. GT 없이 sigma를 모르면 unit-tagged robust MAD를 쓰고 신뢰도에 ‘경험적’ 표시. 조명·재질 변경은 geometry 점수 개선으로 인정하지 않는다. topology·개수 탐색은 바깥 이산 열거, 연속 좌표는 bounded fit. 물리 중심 단위 bootstrap과 Jacobian rank로 모호한 해를 표시한다.

에이전트는 1개로 시작한다. 싼 로컬 모델/규칙은 후보 분류, 강한 VLM은 여러 가설 중 선택·예외 설명. solver·renderer·validator는 모델과 다른 프로세스다. 동일 template의 학습 모델 버전·prompt·입력 image SHA·실제 usage(텍스트/이미지/캐시/출력 및 청구된 reasoning), tool args, stdout 요약, seed와 환경을 JSONL로 남긴다. 기존 프로그램은 checksum·param schema·golden fixture·권리 확인 후 registry에 추가한다. 새 generator 소스는 후보 파일로만 작성하고 사람 또는 별도 테스트 승인 전에는 registry 실행 권한이 없다. Blender MCP의 임의 Python 실행은 B 비교군의 격리된 작업 디렉터리로 한정한다.

C/E의 한 객체군 기본 예산은 최대 3 planner turn(최초+수정 2), turn당 텍스트 입력 2k·이미지 환산 2k·출력 1k tokens를 목표로 하고, 객체군 총량 12k 입력·3k 출력, short-context Astra 시나리오 상한 $0.216(재시도 제외). 비용 한도 초과 예상 시 호출 전 중단한다. 예외적으로 큰 이미지의 실제 환산은 provider tokenizer/usage로 갱신하며 원 영상을 통째로 보내지 않는다. 연속 2회 dev gain <1%, 같은 proposal 반복, 핵심 hard gate 퇴행, geometry evidence 소진 중 하나면 best accepted로 돌아간다. 최종 평가자는 prompt를 보거나 품질 개선 힌트를 agent에 전달하지 않는다. B 실험은 별도 예산과 반복 캡을 [05](05-evaluation-poc.md)에서 적용한다.
