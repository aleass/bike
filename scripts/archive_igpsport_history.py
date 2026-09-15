"""Historical page-context extraction library. Entry point: archive_training.py."""
from __future__ import annotations

import argparse
from datetime import date, timedelta
import json
from pathlib import Path

import archive_recent_fit as a

ROOT = a.ROOT
OUT = ROOT / 'training_data'
MANIFEST = OUT / 'metadata.json'


def records():
    m = json.loads(MANIFEST.read_text(encoding='utf-8'))['sources']['igpsport_history']
    rows=[dict(zip(m['columns'], r, strict=True)) for r in m['rows']]
    for r in rows:
        r['fit_path']=m['fit_paths_by_id'][r['id']]
    return m, rows


def fit_path(r):
    # Source IDs identify website records, never determine local filenames.
    path=ROOT/r['fit_path']
    if path.resolve().parent!=(ROOT/'bike_inside').resolve():
        raise ValueError('Historical FIT mapping is outside bike_inside')
    return path


def infer_context(r, f):
    """Retrospective shape classification, never an inferred historical training plan."""
    p = f.power.dropna()
    reference = float(p.quantile(.75)) if len(p) else None
    whole = a.metrics(f)
    steady = bool(reference and p.quantile(.25) >= .82 * reference
                  and whole['vi'] and whole['vi'] < 1.08)
    kind = 'steady' if steady else ('interval' if reference else 'unclassified')
    if r['id'] == '44685791':
        kind = 'cp20_test'
    ftp = 175 if r['date'] >= '2026-07-25' else None
    # Zone is deliberately unknown before the July test; a configured device FTP
    # is not a valid retrospective test result, particularly after the interrupted first test.
    zone = None
    if ftp and reference:
        fraction = reference / ftp
        zone = 2 if fraction < .75 else 3 if fraction < .9 else 4 if fraction <= 1.05 else 5
    return {
        'date_local': r['date'], 'page_start_local': r['date'] + ' ' + r['start'],
        'mode': r['mode'], 'mode_source': 'iGPSPORT activity label; not inferred from GPS or power',
        'kind': kind, 'zone': zone, 'ftp_reference_w': ftp,
        'ftp_source': 'README July 25 test (175 W)' if ftp else 'unconfirmed; do not substitute device reference or later FTP',
        'declared_target_w': None, 'declared_work_durations_s': [],
        'readme_line': None, 'readiness': {}, 'readiness_flags': [],
        'declaration_semantics': 'No original prescription supplied. All segmentation and class labels are retrospective FIT observations.',
        'classification_basis': 'Steady if P25 >= 0.82*P75 and VI <1.08; otherwise interval-like. Inspect segments/quality before interpreting.',
        'observed_detection_reference_w': reference,
        'detection_reference_method': '75th percentile of recorded power including zeros; boundary aid, not FTP or prescribed target',
    }


def describe(d):
    c, s = d['context'], d['session']
    if 'intervals' in d:
        bouts = d['intervals']['work_bouts']
        large = [b for b in bouts if b['metrics']['span_s'] >= 180]
        fragments = [b for b in bouts if b['metrics']['span_s'] < 180]
        parts = ' + '.join(f"{b['metrics']['span_s']/60:.1f}min@{b['metrics']['avg_power_w']:.0f}W" for b in large)
        short = sum(b['metrics']['span_s'] for b in fragments)
        if short:
            parts += f"；另有{len(fragments)}个短片段共{short/60:.1f}min"
        main = f"分段功率课：{parts or '未识别出长工作片段'}；检测片段累计{d['intervals']['totals']['work_span_s']/60:.1f}min（不同瓦数不可合并称为阈值时间）"
    elif 'steady' in d:
        main = f"近匀速骑：主段包络{d['steady']['metrics']['span_s']/60:.1f}min，均功率{d['steady']['metrics']['avg_power_w']:.0f}W"
    elif c['kind'] == 'cp20_test':
        main = '首次测试记录（用户确认中途离台，测试有效性存疑，不据此确定FTP）'
    else:
        main = '骑行记录（未确认训练分区）'
    pauses = sum(p['elapsed_s'] for p in d['quality']['timer_pauses'])
    if pauses:
        pause_text = f'{pauses:.0f}s' if pauses < 6 else f'{pauses/60:.1f}min'
        main += f"；计时暂停合计{pause_text}，累计不等于连续"
    return main


def enrich(r, path, signature):
    f, meta = a.decode(path)
    c = infer_context(r, f)
    ann = {'detection_reference_w': c['observed_detection_reference_w']}
    if r['id'] == '44685791':
        ann['test_validity'] = 'User reports leaving the trainer during the first test; best window is descriptive, no FTP conversion.'
    d = a.extract(path, c, ann, signature, decoded=(f, meta))
    d['recording']['date_authority'] = 'iGPSPORT displayed local date; prior README dates remain unchanged'
    d['page_source'] = {**r, 'url': 'https://app.igpsport.cn/sport/detail/' + r['id']}
    d['quality']['flags'].append('retrospective_classification_not_original_plan')
    if c['ftp_reference_w'] is None:
        d['quality']['flags'].append('historical_ftp_unconfirmed_no_zone_or_recomputed_tss')
    if c['kind'] == 'cp20_test':
        d['quality']['flags'].append('user_reported_interrupted_test_not_validated_ftp')
    # Every historical activity gets fixed blocks, even if interval-like or a test.
    # No missing power is interpolated. Pauses and gaps stay at their wall-clock positions.
    d.setdefault('blocks_30min_recording_anchor', a.compact_blocks(f, 1800))
    d.setdefault('blocks_60min_recording_anchor', a.compact_blocks(f, 3600))
    valid = f.power.notna() & ~f.timer_paused
    continuity = a.runs(valid)
    d['power_profile'] = {
        'quantiles_w': {str(q): a.clean(f.power.quantile(q)) for q in (.1, .25, .5, .75, .9, .95)},
        'top_5w_bins': [[float(k), int(v)] for k, v in (f.power / 5).round().mul(5).value_counts().head(12).items()],
        'longest_recorded_unpaused_power_run_s': max((b-a_ for a_, b in continuity), default=0),
        'note': 'A power bin is not a training zone. Continuity of recording does not itself establish target-power compliance.'}
    d['description_zh'] = describe(d)
    reviews = json.loads(MANIFEST.read_text(encoding='utf-8'))['history_reviews']
    d['review'] = reviews.get(r['id'], {})
    if d['review'].get('note_zh'):
        d['description_zh'] += '。核对：' + d['review']['note_zh']
    return a.clean(d)
