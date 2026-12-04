# 설치부터 실제 영상의 편집 가능한 메시까지

작업 위치는 저장소 루트다. 아래 첫 부분은 현재 있는 명령이고 B 실험의 생성기·독립 검증기는 이번에 작성할 대상이다. 설치 상태, 버전, 다운로드 파일의 출처와 SHA-256, 모델 가중치 SHA, 명령·종료 코드를 로컬 `env-lock.json`에 적는다. 유료 로그인과 원격 에이전트로 입력을 보내는 작업은 필요 없다.

## 1. 장치와 디스크

```bash
git status --short --branch
uname -sm
df -h .
python3 --version
command -v ffmpeg ffprobe || true
command -v node npm blender || true
python3 docs/atlas-campaign/verify_handoff.py --list
```

M2 Mac에서는 `sw_vers`, `sysctl -n hw.memsize`, Linux에서는 `free -h`와 가능한 가속기를 기록한다. 기본 장치는 arm64 M2 Air 16GB다. Linux CPU에서도 장부·split·투영·fitting·Blender CPU·평가를 진행한다. M2 전용 Brush의 결과는 실제 Metal 장치에서 얻어야 한다. 다른 장치에서 얻은 시간은 별도 행이다. 원본·검수용·생성용 폴더를 분리하고 저장소 밖에 쓰기 가능한 새 작업 폴더를 만든다. 아래 예는 현재 셸에서 유지한다.

```bash
export GS_RUN_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/groundshift-atlas.XXXXXX")"
printf '%s\n' "$GS_RUN_ROOT"
mkdir -p "$GS_RUN_ROOT"/{env,work,receipts}
```

`mktemp` 경로는 설치 검사에만 사용해도 된다. 며칠간의 실험을 시작할 때는 같은 구조를 영속 로컬 볼륨의 새 디렉터리에 만들고 `GS_RUN_ROOT`를 그쪽으로 지정한다. 세션 종료로 사라지는 임시 공간에 유일한 체크포인트를 두지 않는다. 체크아웃·사용 가능한 원본·알맞은 장치가 서로 다른 머신에 있을 수 있다. 명시적으로 사용할 수 있는 위치만 조사한다.

## 2. 필요한 순서로 설치

| 순서 | 할 일 | 설치·확인·실패 시 경로 |
|---|---|---|
| ① 기본 Python | 검증기는 Python ≥3.9, 기존 재구성 환경은 native Python 3.12 권장 | `python3.12 -V`, `python3.12 -c 'import platform; print(platform.machine())'`. 재현할 기존 venv가 있으면 그대로 쓴다. macOS의 Rosetta와 arm64 wheel을 혼용하지 않는다. |
| ② FFmpeg와 ffprobe | 일반 동영상의 PTS·픽셀·렌즈/색 기록. 정지 사진은 생략 가능 | 설치된 바이너리를 우선 확인. macOS에서 Homebrew가 준비되어 있으면 `brew install ffmpeg`. Linux는 환경에 설치된 배포판 패키지 또는 공식 사이트가 안내하는 빌드를 사용한다. `ffmpeg -version`, `ffprobe -version`, HDR이면 `ffmpeg -filters`의 zscale/tonemap 확인. 저장소의 [HDR 실행법](../HDR_TOOL.md) 참조. |
| ③ Blender | 5.2 LTS 계열, 2026-12-04 기준 5.2.5 LTS를 우선 확인 | [공식 LTS 페이지](https://www.blender.org/releases/5-2/)에서 Apple Silicon DMG 또는 장치에 맞는 Linux tar.xz와 해당 버전 SHA256 장부를 받는다. SHA 대조 후 macOS는 DMG 안 Blender.app을 사용자 Applications 폴더에 복사하고 unmount, Linux는 사용자 디렉터리에 tarball을 푼다. 기존 호환 Blender는 정확한 버전과 round-trip을 별도 기록. [CLI 매뉴얼](https://docs.blender.org/manual/ko/5.2/advanced/command_line/arguments.html) |
| ④ PyCOLMAP | 사진에서 pose와 희소점이 필요한 A/C/D 실험에서 설치 | macOS 재현 pin은 아래 명령. 이전에 Homebrew COLMAP 설치가 실패했지만 공식 arm64 wheel로 CPU SfM을 실행했다. [기존 설치 및 데이터 포맷](../COLMAP.md) |
| ⑤ Brush와 기본 영상 venv | D·G 최적화 및 익선동 ERP가 준비됐을 때 | 아래 저장소 설치기가 Apple Silicon release와 checksum을 검사한다. M2 네이티브가 없는 환경은 CUDA 경로를 새로 구현하지 않고 CPU 실험과 재개 명령을 완료한다. [검증된 도구](../M1.md) |
| ⑥ 깊이·세그멘테이션 | A1부터 기존 DAV2 Small과 anchor로 시작. 1개 ROI에 필요할 때 후보 추가 | `data/tools/diffusion-venv/bin/python`에서 torch, transformers, PIL, numpy, MPS/CUDA를 검사. 없는 경우 격리된 Python 3.12 venv에 해당 플랫폼 wheel의 torch·transformers·Pillow·numpy를 설치하고 동작 버전들을 lock한다. weights는 [기존 pin](../DEPTH_EXPERIMENT.md)과 cache 먼저. CPU fallback, peak memory, 동일 입력 1장 latency를 기록. SAM·DA3·전용 GS 등은 비교 셀에서만 추가한다. [후보 선별](../MODEL_SELECTION.md) |
| ⑦ 뷰어 | GS·하이브리드 QA 때 Node ≥24 + 저장소 lock | `node -v`, `npm ci`, `npm run typecheck`, `npm test`, `npm run dev` 후 localhost에서 world 폴더 열기. 실행/브라우저 렌더/에셋 품질은 각각 기록한다. 뷰어 없이 Blender/CV부터 진행 가능. |

Apple Silicon에서 실제 명령 예시. 아래 venv는 해당 경로가 없을 때만 새로 만든다. 공용 캐시는 변경하지 말고 별도 worktree 또는 새 도구 경로를 사용한다.

```bash
python3.12 -m venv data/tools/colmap-venv
data/tools/colmap-venv/bin/python -m pip install --only-binary=:all: pycolmap==4.2.1
data/tools/colmap-venv/bin/python -c 'import pycolmap as p; print(p.__version__,p.has_cuda)'
python3 scripts/install-brush.py
python3.12 -m venv data/tools/venv
data/tools/venv/bin/python -m pip install numpy==2.5.4 opencv-python-headless==5.0.0.93
data/tools/brush-0.3.0/brush-app-aarch64-apple-darwin/brush_app --help
```

## 3. X01-02 · Blender 배관 검사

macOS는 실제 앱 위치로 지정한다. Linux는 `export BLENDER_BIN="$(command -v blender)"` 또는 압축 해제한 바이너리의 절대경로를 사용한다. Blender 내부 Python에서 `bpy`를 실행한다. 저장소 Python에 `bpy`를 설치할 필요가 없다.

```bash
export BLENDER_BIN="/Applications/Blender.app/Contents/MacOS/Blender"
"$BLENDER_BIN" --version
"$BLENDER_BIN" -b --factory-startup --python-exit-code 1 --python-expr 'import bpy,os; from pathlib import Path; p=Path(os.environ["GS_RUN_ROOT"]); s=bpy.context.scene; bpy.data.objects["Cube"].name="door_smoke"; bpy.ops.wm.save_as_mainfile(filepath=str(p/"smoke.blend")); bpy.ops.export_scene.gltf(filepath=str(p/"smoke.glb"),export_format="GLB"); s.render.engine="CYCLES"; s.cycles.device="CPU"; s.cycles.samples=1; s.cycles.use_denoising=False; bpy.context.view_layer.cycles.use_denoising=False; s.render.resolution_x=160; s.render.resolution_y=120; s.render.resolution_percentage=100; s.render.filepath=str(p/"smoke.png"); bpy.ops.render.render(write_still=True)'
"$BLENDER_BIN" -b "$GS_RUN_ROOT/smoke.blend" --python-exit-code 1 --python-expr 'import bpy; assert bpy.data.objects.get("door_smoke") is not None'
"$BLENDER_BIN" -b --factory-startup --python-exit-code 1 --python-expr 'import bpy,os; from pathlib import Path; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(Path(os.environ["GS_RUN_ROOT"])/"smoke.glb")); assert any(o.type=="MESH" and o.name.startswith("door_smoke") for o in bpy.context.scene.objects)'
```

검사 합격은 저장·다시 열기·GLB 왕복·PNG 실제 decode까지다. 독립 프로세스에서 PNG가 예상 크기인지, foreground가 존재하는지 확인한다. GPU·디스플레이 문제는 Cycles CPU부터 확인한다. 생성기에 필요한 내용만 호출하고 기존 사용자 startup 설정을 로드하지 않는다. 기본 큐브는 DCC 입출력만 보여준다.

**문서 작성 중 실제 검사(2026-12-04).** Linux x86_64, Blender 4.3.2에서 위 세 프로세스를 실행했다. 최초 CPU 렌더는 배포판에 OpenImageDenoise가 없어 실패했다. smoke에 불필요한 denoise를 꺼서 재실행한 결과 .blend 458,736 B 저장·reopen, GLB 1,944 B 재임포트, 160×120 PNG 디코드(회색 107단계)를 확인했다. 생성 파일은 테스트용 기본 cube이며 Git에 넣지 않았다. M2·5.2 LTS 실행과 현장 성능은 별도 측정 대상이다.

## 4. X01-03 · 실제 영상에서 Blender 메시를 먼저 만든다

1. 허용된 일반 화각의 이동 MOV/MP4 한 편에서 보이는 외벽·문·난간·계단 중 하나를 고른다. 새 촬영은 선행 조건이 아니다. 소유·처리 허용된 로컬 클립 → 처리 가능 조건을 확인한 공개 영상 순이다. Ryan의 공개 MOV는 비상업 사례 링크여서 실제 이용 가능 범위를 먼저 기록한다. 입력이 ERP 사진뿐이면 같은 물리 중심의 perspective crops로 별도 **P/PM** 실험을 계속하고 M 셀은 미실행으로 남긴다.
2. 시간·공간 split과 near-duplicate guard를 먼저 고정한다. `ffprobe -v error -show_streams -show_format -of json "$GS_CLIP"`으로 회전, FPS/time base, stream, VFR, HDR을 읽는다. 아래 명령은 **이미 정한 훈련 전용 구간**의 예다. 시작/끝과 fps를 manifest에 기록한다. 평가용 뷰는 생성기 작업 폴더와 세션에서 분리하고 agent에게 제공하지 않는다.

   ```bash
   python3 scripts/prepare-video.py "$GS_CLIP" "$GS_RUN_ROOT/work/b-train" \
     --start "$GS_TRAIN_START" --duration "$GS_TRAIN_DURATION" --fps 2 \
     --max-edge 960 --max-frames 24 --provenance "$GS_SOURCE_RECEIPT"
   ```
3. 시간 순서가 있는 RGB contact sheet와 필요한 소수의 개별 crop, 편집 대상 지정만 전달한다. 별도 **생성 세션/호출**의 입력 allowlist를 기록한다. 평가자나 이전 셀의 정답을 이미 본 컨텍스트는 pure-B 후보가 될 수 없다. 외부 depth, tracking, COLMAP, GS, 치수, 지도, 선택된 test view를 쓰지 않는다. 허용된 무과금 로컬/기존 실행 채널이 실제로 멀티모달 입력을 지원할 때만 B로 채점한다. 실행 채널이 원본의 처리·전송 범위와 맞지 않으면 공개 허용 대조군으로 옮겨 간다.
4. Codex에 줄 작업은 “전경과 지정한 외벽까지, 보이는 개체를 이름 있는 독립 mesh로 만들고 반복물은 linked instance로 묶어라. 추정한 뒷면·절대 크기는 표시하고, 각 object에 원본 frame ID를 부착하라. 재현 가능한 Blender Python과 추정 카메라를 출력하라.” 첫 패스는 재질보다 구조를 우선한다. 결과는 `model.py, model.blend, scene.glb, object-map.json, predicted-cameras.json, model-log.json`. 정답을 읽거나 외부 에셋을 받지 않는 스크립트만 승인된 출력 디렉터리에서 실행한다.
5. `"$BLENDER_BIN" -b --factory-startup --python-exit-code 1 --python "$GS_MODEL_SCRIPT" -- "$GS_MODEL_OUTPUT"` 형태로 fresh process에서 재생성한다. 스크립트의 CLI는 이 인터페이스에 맞춰 작성한다. 다른 프로세스에서 .blend/GLB를 열고 문 또는 난간 한 개를 임시로 이동 → 같은 카메라에서 다시 렌더 → 목표 개체 외 오작동/인스턴스 공유 오류와 pivot을 검사한다. 원본 revision은 보존한다.
6. evaluator만 공통 train 기준으로 좌표계를 정렬하고 변환을 고정한다. 독립 보류 뷰에서 projected edge·silhouette, 지지 면적, 틀린 개구부와 수정 분을 잰다. B가 좌표 정렬에 실패하면 `unaligned`로 기록하고 임의 각도의 그럴듯한 렌더로 점수를 채우지 않는다. 초반 B는 smoke 결과이며 X06의 동등 예산 B가 독립 비교다. 같은 키에 해당하면 재사용한다. 고정 fixture만 통과했을 때는 실사 복원 `NOT RUN`이다.
