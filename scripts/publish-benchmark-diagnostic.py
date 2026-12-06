#!/usr/bin/env python3
"""Publish selected benchmark observations without exposing native job files."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import html
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / 'public'
REPORT = 'experiments/benchmark-diagnostic'
PRIVATE = re.compile(r'file://|/(?:Users|home|private|Volumes|tmp)/|data/jobs/|https?://(?:localhost|127\.0\.0\.1)|icloud\.com', re.I)


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.pending')
    if tmp.exists():
        raise ValueError('Pending output already exists: ' + str(tmp))
    tmp.write_text(value)
    os.replace(tmp, path)


def write(path, value):
    atomic(path, json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def public(value):
    if PRIVATE.search(json.dumps(value, ensure_ascii=False)):
        raise ValueError('Private reference in selected public metadata')


def upsert(items, entry):
    return [old for old in items if old['id'] != entry['id']] + [entry]


def copy_file(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + '.pending')
    if temporary.exists():
        raise ValueError('Pending copy already exists')
    shutil.copyfile(source, temporary)
    os.replace(temporary, destination)


def publish_worlds(selected_worlds, job, catalog, timeline, allow):
    """Copy only explicitly selected, verified native world files and credits."""
    spec = importlib.util.spec_from_file_location('native_export', ROOT / 'scripts/reconstruct.py')
    native_export = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native_export)
    plans = []
    for selected in selected_worlds:
        slug = selected['id']
        if not re.fullmatch(r'benchmark-stump-[ab]', slug):
            raise ValueError('Require explicitly scoped Stump A or B scene')
        native_dir = Path(selected['nativeDir']).resolve()
        native = read(native_dir / 'job.json')
        source = native_dir / 'world'
        actual = native_export.ply_info(source / 'scene.ply')
        if native['status'] != 'PASS' or any(actual[k] != native['artifact'][k] for k in actual):
            raise ValueError('Require completed native export and exact artifact integrity')
        metadata = read(source / 'world.json')
        cameras = read(source / 'cameras.json')
        metadata.update(id=slug, title=selected['title'])
        if metadata['assets'] != [dict(kind='gaussian-splat', format='ply', path='scene.ply')]:
            raise ValueError('Benchmark must retain the whole native PLY')
        metadata['provenance']['notes'] += ' Observation /experiments/benchmark-diagnostic/. ' + selected['quality']
        public(metadata)
        public(cameras)
        if not all(metadata['provenance'][k].startswith('https://') for k in ('sourceUrl', 'licenseUrl')):
            raise ValueError('Require public HTTPS provenance')
        license_file = Path(selected['licenseFile']).resolve()
        if not license_file.is_file():
            raise ValueError('Source license file missing')
        preview = Path(selected['preview']).resolve() if selected.get('preview') else None
        if preview and (not preview.is_file() or preview.suffix.lower() not in ('.jpg', '.jpeg')):
            raise ValueError('Select an existing actual JPEG render preview')
        destination = PUBLIC / 'worlds' / slug
        if destination.exists() and sha(destination / 'scene.ply') != actual['sha256']:
            raise ValueError('Would replace an earlier binary export')
        plans.append((selected, slug, native, actual, source, metadata, cameras, license_file, preview, destination))
    runs = []
    for selected, slug, native, actual, source, metadata, cameras, license_file, preview, destination in plans:
        destination.mkdir(parents=True, exist_ok=True)
        if not (destination / 'scene.ply').exists():
            copy_file(source / 'scene.ply', destination / 'scene.ply')
        write(destination / 'world.json', metadata)
        write(destination / 'cameras.json', cameras)
        copy_file(license_file, destination / 'SOURCE_LICENSE')
        if preview:
            copy_file(preview, destination / 'preview.jpg')
            preview_meaning = selected['previewMeaning']
        else:
            from PIL import Image, ImageDraw
            card = Image.new('RGB', (640, 400), '#19262b')
            draw = ImageDraw.Draw(card)
            draw.text((36, 150), 'NATIVE GS EXPORT READY', fill='#edf2ee', font_size=26)
            draw.text((36, 205), 'Scene preview: NOT RUN', fill='#a8e3d2', font_size=22)
            card.save(destination / 'preview.pending.jpg', quality=91)
            os.replace(destination / 'preview.pending.jpg', destination / 'preview.jpg')
            preview_meaning = '상태 카드 · 실제 장면 렌더가 아님 · browser preview NOT RUN'
        curated = job / 'public-worlds' / slug / 'world'
        for name in ('scene.ply', 'world.json', 'cameras.json', 'SOURCE_LICENSE', 'preview.jpg'):
            if name == 'scene.ply' and (curated / name).exists() and sha(curated / name) == actual['sha256']:
                continue
            copy_file(destination / name, curated / name)
        entry = dict(id=slug, title=selected['title'], description=selected['description'], category='experiment',
            manifestPath=f'/worlds/{slug}/world.json', thumbnailPath=f'/worlds/{slug}/preview.jpg',
            createdAt=native['finishedAt'], detail=selected['quality'] + ' · ' + preview_meaning)
        public(entry)
        catalog['scenes'] = upsert(catalog['scenes'], entry)
        timeline['entries'] = upsert(timeline['entries'], dict(id=slug, title=entry['title'], description=entry['description'],
            image=entry['thumbnailPath'], href='/?world=' + entry['manifestPath'], kind='scene', createdAt=entry['createdAt'], detail=entry['detail']))
        allow['worlds'] = upsert(allow['worlds'], dict(id=slug, source=str(curated.relative_to(ROOT)), asset='scene.ply', format='ply', credits=['SOURCE_LICENSE']))
        runs.append(dict(world=entry['manifestPath'], title=entry['title'], preview=entry['thumbnailPath'], previewMeaning=preview_meaning,
            detail=selected['quality'], execution='PASS', splats=actual['splats'], bytes=actual['bytes'], sha256=actual['sha256'], seconds=native['elapsedSeconds']))
    return runs


def page(s):
    e = lambda value: html.escape(str(value), quote=True)
    stages = ''.join('<tr><th>' + e(x['title']) + '</th><td><strong>' + e(x['status']) + '</strong></td><td>' + e(x['detail']) + '</td></tr>' for x in s['stages'])
    protocol = ''.join('<tr><th>' + e(x['label']) + '</th><td>' + e(x['value']) + '</td></tr>' for x in s['protocol'])
    sources = ''.join('<li><a href="' + e(x['url']) + '">' + e(x['title']) + '</a> · <a href="' + e(x['licenseUrl']) + '">' + e(x['license']) + '</a></li>' for x in s['sources'])
    notes = ''.join('<li>' + e(x) + '</li>' for x in s['notes'])
    history = ''.join('<li><a href="phases/' + e(x['phase']) + '.json">' + e(x['phase']) + '</a> · ' + e(x['updatedAt']) + ' · ' + e(x['summary']) + '</li>' for x in s.get('history', []))
    figure_html = lambda x: '<figure><h3>' + e(x['title']) + '</h3><a href="' + e(x['image']) + '"><img loading="lazy" src="' + e(x['image']) + '" alt="' + e(x['caption']) + '"></a><figcaption>' + e(x['caption']) + '</figcaption></figure>'
    figures = ''.join(figure_html(x) for x in s.get('figures', []) if not x.get('collapsed'))
    extra_figures = [x for x in s.get('figures', []) if x.get('collapsed')]
    if extra_figures:
        figures += '<details><summary>추가 비교 그림 ' + str(len(extra_figures)) + '개 펼치기</summary>' + ''.join(figure_html(x) for x in extra_figures) + '</details>'
    if s.get('attachments'):
        figures += '<p>상세 기록: ' + ' · '.join('<a href="' + e(x['path']) + '">' + e(x['title']) + '</a>' for x in s['attachments']) + '</p>'
    runs = ''.join('<article><h3><a href="/?world=' + e(x['world']) + '">' + e(x['title']) + ' ↗</a></h3><img src="' + e(x['preview']) + '" alt="' + e(x['previewMeaning']) + '"><p>' + e(x['detail']) + '</p><small>' + e(x['previewMeaning']) + '</small></article>' for x in s['runs'])
    return '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Groundshift · 공개 장면 재구성 진단</title><style>
body{margin:0;background:#10191d;color:#edf2ee;font:17px/1.65 system-ui,sans-serif}header,main{max-width:1060px;margin:auto;padding:24px}header{display:flex;justify-content:space-between;border-bottom:1px solid #314147}a{color:#a8e3d2}h1{font-size:clamp(30px,5vw,52px);line-height:1.2}h2{margin-top:42px}p,li{max-width:900px}small,.muted{color:#b7c5c6}.table{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:550px}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #314147;padding:13px}th{width:23%}strong{white-space:nowrap}.runs{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:20px}article{background:#19262b;padding:18px;border-radius:10px}img{width:100%;height:auto;display:block}li{margin:8px 0}footer{margin-top:40px;border-top:1px solid #314147;padding-top:20px}
</style><header><a href="/">GROUND SHIFT</a><a href="/experiments/lab/">모든 실험 ↗</a></header><main><p class="muted">Public capture / local M2 / controlled diagnostic</p><h1>''' + e(s['title']) + '</h1><p>' + e(s['summary']) + '</p><p class="muted">기록 시각 ' + e(s['updatedAt']) + ' · ' + e(s['phase']) + '</p><h2>진행 상태</h2><div class="table"><table><thead><tr><th>단계</th><th>상태</th><th>관찰·제약</th></tr></thead><tbody>' + stages + '</tbody></table></div><h2>고정한 비교 조건</h2><div class="table"><table>' + protocol + '</table></div><h2>실제로 내보낸 장면</h2><div class="runs">' + (runs or '<p>아직 새 장면을 내보내지 않았습니다. 렌더링·화질 비교 NOT RUN.</p>') + '</div>' + ('<h2>관찰 그림</h2>' + figures if figures else '') + '<h2>원출처와 권리</h2><ul>' + sources + '</ul><h2>해석 범위</h2><ul>' + notes + '</ul><h2>앞선 단계 기록</h2><ul>' + (history or '<li>첫 기록입니다.</li>') + '</ul><footer><a href="summary.json">공개 측정 기록 JSON</a> · <a href="phases/' + e(s['phase']) + '.json">이 단계의 보존 기록</a><p class="muted">실행 성공, 브라우저 렌더링, 사진 유사도와 기하 정확도는 별도입니다. 원본 촬영·학습 입력 전체, raw 로그와 모델 가중치는 이 보고서에 포함하지 않습니다.</p></footer></main></html>\n'


def main(a):
    state = read(a.state)
    phase = state['phase']
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', phase):
        raise ValueError('Require unique lowercase phase')
    job = a.job.resolve()
    snapshot = job / 'publications' / phase
    if snapshot.exists():
        raise ValueError('Phase already published locally; use a new phase')
    summary = {k: deepcopy(state[k]) for k in ['phase', 'updatedAt', 'title', 'summary', 'sources', 'protocol', 'stages', 'notes']}
    summary.update(schemaVersion=1, runs=deepcopy(state.get('runs', [])))
    for stage in summary['stages']:
        if stage['status'] not in ['PASS', 'FAIL', 'NOT RUN', 'RUNNING', 'CANCELLED', 'BLOCKED', 'NOT ACCEPTED']:
            raise ValueError('Unknown execution status')
    public(summary)
    for source in summary['sources']:
        if not all(source[key].startswith('https://') for key in ['url', 'licenseUrl']):
            raise ValueError('Sources must have explicit public HTTPS provenance')
    catalog = read(PUBLIC / 'worlds/catalog.json')
    timeline = read(PUBLIC / 'experiments/lab/timeline.json')
    allow_path = ROOT / 'scripts/observation-worlds.json'
    allow = read(allow_path)
    new_runs = publish_worlds(state.get('worlds', []), job, catalog, timeline, allow)
    summary['runs'] = [run for run in summary['runs'] if not any(run['world'] == new['world'] for new in new_runs)] + new_runs
    public(summary)
    for run in summary['runs']:
        if not any(row['manifestPath'] == run['world'] for row in catalog['scenes']):
            raise ValueError('Report may link only an explicitly published catalog scene')
    out = PUBLIC / REPORT
    if (out / 'phases' / (phase + '.json')).exists():
        raise ValueError('Public phase already exists')
    summary['history'] = [{k: previous[k] for k in ('phase', 'updatedAt', 'summary')} for previous in
                          sorted((read(path) for path in (out / 'phases').glob('*.json')), key=lambda value: value['updatedAt'])]
    summary['figures'] = []
    figure_files = []
    for index, figure in enumerate(state.get('figures', [])):
        source = Path(figure['source']).resolve()
        if not source.is_file() or source.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
            raise ValueError('Require selected actual PNG or JPEG evidence')
        name = 'figures/' + phase + '-' + str(index) + source.suffix.lower()
        public_item = dict(title=figure['title'], caption=figure['caption'], image='/' + REPORT + '/' + name,
                           bytes=source.stat().st_size, sha256=sha(source), collapsed=bool(figure.get('collapsed', False)))
        public(public_item)
        copy_file(source, out / name)
        summary['figures'].append(public_item)
        figure_files.append(REPORT + '/' + name)
    summary['attachments'] = []
    for index, attachment in enumerate(state.get('attachments', [])):
        source = Path(attachment['source']).resolve()
        if source.suffix.lower() != '.json':
            raise ValueError('Only selected public JSON measurement attachments')
        public(read(source))
        name = 'measurements/' + phase + '-' + str(index) + '.json'
        item = dict(title=attachment['title'], path='/' + REPORT + '/' + name,
                    bytes=source.stat().st_size, sha256=sha(source))
        public(item)
        copy_file(source, out / name)
        summary['attachments'].append(item)
        figure_files.append(REPORT + '/' + name)
    write(out / 'summary.json', summary)
    write(out / 'phases' / (phase + '.json'), summary)
    atomic(out / 'index.html', page(summary))
    atomic(out / 'status.svg', '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" viewBox="0 0 640 400"><rect width="640" height="400" fill="#19262b"/><text x="36" y="160" fill="#edf2ee" font-size="30" font-family="sans-serif">RECONSTRUCTION DIAGNOSTIC</text><text x="36" y="214" fill="#a8e3d2" font-size="22" font-family="sans-serif">Public capture · Local M2</text><text x="36" y="265" fill="#b7c5c6" font-size="18" font-family="sans-serif">Status card — not a scene render</text></svg>\n')
    entry = dict(id='report-benchmark-diagnostic', title=summary['title'], description=summary['summary'], image='/' + REPORT + '/status.svg', href='/' + REPORT + '/', kind='report', createdAt=summary['updatedAt'], detail='상태 카드 · 실제 렌더가 아님 · ' + phase)
    timeline['entries'] = upsert(timeline['entries'], entry)
    if new_runs:
        write(PUBLIC / 'worlds/catalog.json', catalog)
    write(PUBLIC / 'experiments/lab/timeline.json', timeline)
    allow['files'] = list(dict.fromkeys(allow['files'] + figure_files + [REPORT + '/' + name for name in ['index.html', 'summary.json', 'status.svg', 'phases/' + phase + '.json']]))
    write(allow_path, allow)
    snapshot.mkdir(parents=True)
    write(snapshot / 'summary.json', summary)
    write(snapshot / 'publication.json', dict(status='PASS', meaning='Selected local publication files only; deployment and browser checks are separate', phase=phase, createdAt=datetime.now(timezone.utc).isoformat(), files=[dict(path=str(p.relative_to(PUBLIC)), bytes=p.stat().st_size, sha256=sha(p)) for p in out.rglob('*') if p.is_file()]))
    print(json.dumps(dict(status='PASS', phase=phase, report='/' + REPORT + '/', scenes=len(catalog['scenes']), observations=len(timeline['entries'])), ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    parser.add_argument('--state', type=Path, required=True)
    main(parser.parse_args())
