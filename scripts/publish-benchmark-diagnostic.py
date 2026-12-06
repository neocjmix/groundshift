#!/usr/bin/env python3
"""Publish selected benchmark observations without exposing native job files."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re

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


def page(s):
    e = lambda value: html.escape(str(value), quote=True)
    stages = ''.join('<tr><th>' + e(x['title']) + '</th><td><strong>' + e(x['status']) + '</strong></td><td>' + e(x['detail']) + '</td></tr>' for x in s['stages'])
    protocol = ''.join('<tr><th>' + e(x['label']) + '</th><td>' + e(x['value']) + '</td></tr>' for x in s['protocol'])
    sources = ''.join('<li><a href="' + e(x['url']) + '">' + e(x['title']) + '</a> · <a href="' + e(x['licenseUrl']) + '">' + e(x['license']) + '</a></li>' for x in s['sources'])
    notes = ''.join('<li>' + e(x) + '</li>' for x in s['notes'])
    runs = ''.join('<article><h3><a href="/?world=' + e(x['world']) + '">' + e(x['title']) + ' ↗</a></h3><img src="' + e(x['preview']) + '" alt="' + e(x['previewMeaning']) + '"><p>' + e(x['detail']) + '</p><small>' + e(x['previewMeaning']) + '</small></article>' for x in s['runs'])
    return '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Groundshift · 공개 장면 재구성 진단</title><style>
body{margin:0;background:#10191d;color:#edf2ee;font:17px/1.65 system-ui,sans-serif}header,main{max-width:1060px;margin:auto;padding:24px}header{display:flex;justify-content:space-between;border-bottom:1px solid #314147}a{color:#a8e3d2}h1{font-size:clamp(30px,5vw,52px);line-height:1.2}h2{margin-top:42px}p,li{max-width:900px}small,.muted{color:#b7c5c6}.table{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:550px}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #314147;padding:13px}th{width:23%}strong{white-space:nowrap}.runs{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:20px}article{background:#19262b;padding:18px;border-radius:10px}img{width:100%;height:auto;display:block}li{margin:8px 0}footer{margin-top:40px;border-top:1px solid #314147;padding-top:20px}
</style><header><a href="/">GROUND SHIFT</a><a href="/experiments/lab/">모든 실험 ↗</a></header><main><p class="muted">Public capture / local M2 / controlled diagnostic</p><h1>''' + e(s['title']) + '</h1><p>' + e(s['summary']) + '</p><p class="muted">기록 시각 ' + e(s['updatedAt']) + ' · ' + e(s['phase']) + '</p><h2>진행 상태</h2><div class="table"><table><thead><tr><th>단계</th><th>실행</th><th>관찰·제약</th></tr></thead><tbody>' + stages + '</tbody></table></div><h2>고정한 비교 조건</h2><div class="table"><table>' + protocol + '</table></div><h2>실제로 내보낸 장면</h2><div class="runs">' + (runs or '<p>아직 새 장면을 내보내지 않았습니다. 렌더링·화질 비교 NOT RUN.</p>') + '</div><h2>원출처와 권리</h2><ul>' + sources + '</ul><h2>해석 범위</h2><ul>' + notes + '</ul><footer><a href="summary.json">공개 측정 기록 JSON</a> · <a href="phases/' + e(s['phase']) + '.json">이 단계의 보존 기록</a><p class="muted">실행 성공, 브라우저 렌더링, 사진 유사도와 기하 정확도는 별도입니다. 원본 촬영·학습 입력 전체, raw 로그와 모델 가중치는 이 보고서에 포함하지 않습니다.</p></footer></main></html>\n'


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
        if stage['status'] not in ['PASS', 'FAIL', 'NOT RUN', 'RUNNING', 'CANCELLED', 'BLOCKED']:
            raise ValueError('Unknown execution status')
    public(summary)
    for source in summary['sources']:
        if not all(source[key].startswith('https://') for key in ['url', 'licenseUrl']):
            raise ValueError('Sources must have explicit public HTTPS provenance')
    catalog = read(PUBLIC / 'worlds/catalog.json')
    timeline = read(PUBLIC / 'experiments/lab/timeline.json')
    allow_path = ROOT / 'scripts/observation-worlds.json'
    allow = read(allow_path)
    for run in summary['runs']:
        if not any(row['manifestPath'] == run['world'] for row in catalog['scenes']):
            raise ValueError('Report may link only an explicitly published catalog scene')
    out = PUBLIC / REPORT
    if (out / 'phases' / (phase + '.json')).exists():
        raise ValueError('Public phase already exists')
    write(out / 'summary.json', summary)
    write(out / 'phases' / (phase + '.json'), summary)
    atomic(out / 'index.html', page(summary))
    atomic(out / 'status.svg', '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" viewBox="0 0 640 400"><rect width="640" height="400" fill="#19262b"/><text x="36" y="160" fill="#edf2ee" font-size="30" font-family="sans-serif">RECONSTRUCTION DIAGNOSTIC</text><text x="36" y="214" fill="#a8e3d2" font-size="22" font-family="sans-serif">Public capture · Local M2</text><text x="36" y="265" fill="#b7c5c6" font-size="18" font-family="sans-serif">Status card — not a scene render</text></svg>\n')
    entry = dict(id='report-benchmark-diagnostic', title=summary['title'], description=summary['summary'], image='/' + REPORT + '/status.svg', href='/' + REPORT + '/', kind='report', createdAt=summary['updatedAt'], detail='상태 카드 · 실제 렌더가 아님 · ' + phase)
    timeline['entries'] = upsert(timeline['entries'], entry)
    write(PUBLIC / 'experiments/lab/timeline.json', timeline)
    allow['files'] = list(dict.fromkeys(allow['files'] + [REPORT + '/' + name for name in ['index.html', 'summary.json', 'status.svg', 'phases/' + phase + '.json']]))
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
