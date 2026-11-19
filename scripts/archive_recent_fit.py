"""Timestamp-aware FIT extraction library. Entry point: archive_training.py."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from fitparse import FitFile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'training_data'
SCHEMA_VERSION = '1.0.0'
TAIL_SECONDS = (60, 180, 300, 600, 900, 1200, 1800, 3600)
FIELDS = ('power', 'heart_rate', 'cadence', 'temperature')


def clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.isoformat()
    if isinstance(value, np.generic):
        return clean(value.item())
    if isinstance(value, float):
        return round(value, 3) if np.isfinite(value) else None
    return value


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(clean(data), ensure_ascii=False, indent=2, allow_nan=False)
    # Keep primitive rows (especially minute profiles) on one line for economical retrieval.
    payload = re.sub(r'\[\n\s*((?:-?\d+(?:\.\d+)?|null|true|false)(?:,\n\s*(?:-?\d+(?:\.\d+)?|null|true|false))*)\n\s*\]',
                     lambda m: '[' + re.sub(r',\n\s*', ', ', m[1]) + ']', payload)
    path.write_text(payload + '\n', encoding='utf-8')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md_context(filename: str, readme: str) -> dict:
    line = next((line for line in readme.splitlines() if f'({"bike_inside/" + filename})' in line), '')
    if not line:
        raise ValueError(f'No README activity entry for {filename}; add one before archiving.')
    date_match = re.match(r'- (\d{4}-\d{2}-\d{2}):', line)
    if not date_match:
        raise ValueError(f'Activity date must be explicit in README: {filename}')
    workout = re.split(r'\s*[｜|]\s*', line.split(':', 1)[1])[0]
    headings = re.findall(r'^## .*?FTP\s*(\d+(?:\.\d+)?)\s*W.*$', readme[:readme.index(line)], re.M)
    if not headings:
        raise ValueError(f'No explicit FTP heading before {filename}; cannot silently reuse a previous FTP.')
    ftp = float(headings[-1])
    watt = re.search(r'(\d+(?:\.\d+)?)\s*[Ww]', workout)
    target = float(watt.group(1)) if watt else None
    if '路骑' in workout:
        kind, zone = 'road_ride', None
        target = None
    elif 'CP5激活' in workout:
        kind, zone = 'activation', None
    elif 'CP5' in workout:
        kind, zone = 'cp5_test', None
    elif 'CP20' in workout or 'ftp测试' in workout:
        kind, zone = 'cp20_test', None
    else:
        zone_match = (re.search(r'([2345])区', workout)
                      or re.search(r'\bzone\s*([2345])\b', workout, re.I))
        zone = int(zone_match.group(1)) if zone_match else (5 if 'x6min' in workout and target and target > ftp else None)
        if zone is None:
            raise ValueError(f'Cannot infer training type from README: {filename}')
        kind = 'steady' if zone in (2, 3) else 'interval'
    declared = []
    repeat = re.search(r'(\d+)\s*[x×*]\s*(\d+)\s*min', workout, re.I)
    reverse = re.search(r'(\d+)\s*\*\s*(\d+)\s+\d+\s*[Ww]', workout)
    plus = re.search(r'(?:\d+\s*min\s*\+\s*)+\d+\s*min', workout)
    single = re.search(r'(\d+)\s*(min|hour|[Hh])', workout)
    if repeat:
        declared = [int(repeat[2]) * 60] * int(repeat[1])
    elif plus:
        declared = [int(v)*60 for v in re.findall(r'(\d+)\s*min', plus[0])]
    elif reverse:
        declared = [int(reverse[1]) * 60] * int(reverse[2])
    elif single:
        declared = [int(single[1]) * (60 if single[2] == 'min' else 3600)]
    if kind in ('activation', 'road_ride'):
        # A session-duration range (25–35 min) is not a work-bout duration.
        declared = []
    readiness = {}
    readiness_flags = []
    for token, key in [('RHR', 'resting_hr_bpm'), ('HRV', 'hrv_ms')]:
        m = re.search(r'(?<![\d.])(\d+(?:\.\d+)?)\s*' + token + r'(?![\d.])', line)
        value = float(m[1]) if m else None
        readiness[key] = int(value) if value is not None and value.is_integer() else value
        if re.search(r'\d+' + token + r'\d+', line):
            readiness_flags.append(f'ambiguous_{token}_token_not_repaired')
    sleep = re.search(r'Sleep(\d+)H(?:(\d+)M)?', line, re.I)
    readiness['sleep_minutes'] = int(sleep[1])*60 + int(sleep[2] or 0) if sleep else None
    return {'date_local': date_match[1], 'kind': kind, 'zone': zone,
            'ftp_reference_w': ftp, 'ftp_source': 'nearest preceding README cycle heading',
            'declared_target_w': target, 'declared_work_durations_s': declared,
            'readme_line': line, 'readiness': readiness, 'readiness_flags': readiness_flags,
            'declaration_semantics': 'README activity claim, not independently verified completion or a prescribed plan'}


def decode(path: Path, fit=None, record_fields=None) -> tuple[pd.DataFrame, dict]:
    fit = FitFile(str(path)) if fit is None else fit
    msg = lambda name: [{v.name: v.value for v in m} for m in fit.get_messages(name)]
    rows = msg('record')
    fields = tuple(dict.fromkeys(FIELDS + tuple(record_fields or ())))
    raw = pd.DataFrame([{k: r.get(k) for k in ('timestamp',) + fields} for r in rows])
    missing_timestamps = int(raw.timestamp.isna().sum())
    raw = raw.dropna(subset=['timestamp']).sort_values('timestamp', kind='stable')
    duplicate_count = int(raw.timestamp.duplicated().sum())
    raw = raw.drop_duplicates('timestamp', keep='last')
    if raw.empty:
        raise ValueError(f'No timestamped records in {path.name}')
    start = raw.timestamp.iloc[0]
    offsets = (raw.timestamp - start).dt.total_seconds()
    if not np.allclose(offsets, np.round(offsets)):
        raise ValueError('Subsecond recording requires a different aggregation rule.')
    raw.index = offsets.round().astype(int)
    raw['record_present'] = True
    frame = raw.reindex(range(int(raw.index[-1]) + 1))
    frame.index.name = 'offset_s'
    frame['record_present'] = frame.record_present.eq(True)
    for col in FIELDS:
        frame[col] = pd.to_numeric(frame[col], errors='coerce')
    frame['raw_heart_rate'] = frame.heart_rate
    events = msg('event')
    pauses, opened = [], None
    for event in events:
        if event.get('event') != 'timer' or event.get('timestamp') is None:
            continue
        offset = (event['timestamp']-start).total_seconds()
        if str(event.get('event_type')).startswith('stop'):
            if opened is None:
                opened = (offset, event.get('timer_trigger'))
        elif event.get('event_type') == 'start' and opened is not None:
            pauses.append({'start_s': opened[0], 'end_s_exclusive': offset,
                           'elapsed_s': offset-opened[0], 'trigger': opened[1]})
            opened = None
    frame['timer_paused'] = False
    for pause in pauses:
        frame.loc[(frame.index >= pause['start_s']) & (frame.index < pause['end_s_exclusive']), 'timer_paused'] = True
    # Only closed stop/start pairs are pauses. Final stop_all is not a missing interval.
    meta = {'fit_session': (msg('session') or [{}])[0], 'fit_laps': msg('lap'),
            'fit_events': events, 'closed_timer_pauses': pauses,
            'raw_record_count': len(rows), 'duplicate_timestamp_count': duplicate_count,
            'records_without_timestamp': missing_timestamps,
            'first_record_utc': start, 'last_record_utc': raw.timestamp.iloc[-1]}
    return frame, meta


def runs(mask: pd.Series) -> list[tuple[int, int]]:
    """Half-open positions of true runs on the 1-second wall-clock grid."""
    a = np.asarray(mask, dtype=bool)
    changes = np.diff(np.r_[False, a, False].astype(int))
    return list(zip(np.flatnonzero(changes == 1).tolist(), np.flatnonzero(changes == -1).tolist()))


def np_power(frame: pd.DataFrame) -> tuple[float | None, int]:
    # Rolling windows cannot cross absent power or a timer pause; no interpolation/concatenation.
    p = frame.power.mask(frame.timer_paused)
    roll = p.rolling(30, min_periods=30).mean().dropna()
    return (float(roll.pow(4).mean()**.25), len(roll)) if len(roll) else (None, 0)


def metrics(z: pd.DataFrame) -> dict:
    p, h, c = z.power, z.heart_rate, z.cadence
    n = len(z)
    normal, windows = np_power(z)
    avg = p.mean()
    return clean({'span_s': n, 'recorded_s': int(z.record_present.sum()),
                  'missing_record_s': int((~z.record_present).sum()),
                  'valid_power_s': int(p.notna().sum()), 'valid_hr_s': int(h.notna().sum()),
                  'valid_cadence_s': int(c.notna().sum()),
                  'timer_paused_s': int(z.timer_paused.sum()),
                  'avg_power_w': avg, 'np_w': normal, 'np_valid_30s_windows': windows,
                  'vi': normal/avg if normal and avg > 0 else None,
                  'power_p05_w': p.quantile(.05), 'power_p95_w': p.quantile(.95),
                  'max_power_w': p.max(), 'avg_hr_bpm': h.mean(), 'max_hr_bpm': h.max(),
                  'raw_avg_hr_bpm': z.raw_heart_rate.mean(), 'raw_max_hr_bpm': z.raw_heart_rate.max(),
                  'avg_cadence_rpm': c.mean(), 'cadence_p05_rpm': c.quantile(.05),
                  'avg_nonzero_cadence_rpm': c[c>0].mean(),
                  'zero_power_s': int(p.eq(0).sum()), 'zero_cadence_s': int(c.eq(0).sum()),
                  'observed_work_kj': p.sum(min_count=1)/1000,
                  'avg_device_temperature_c': z.temperature.mean(),
                  'avg_power_pct_ftp': avg/z.attrs['ftp_reference_w']*100 if z.attrs.get('ftp_reference_w') else None})


def core(z: pd.DataFrame) -> dict:
    return clean({'span_s': len(z), 'recorded_s': int(z.record_present.sum()),
                  'valid_power_s': int(z.power.notna().sum()), 'valid_hr_s': int(z.heart_rate.notna().sum()),
                  'avg_power_w': z.power.mean(), 'avg_hr_bpm': z.heart_rate.mean(),
                  'max_hr_bpm': z.heart_rate.max(), 'avg_cadence_rpm': z.cadence.mean(),
                  'zero_power_s': int(z.power.eq(0).sum()), 'zero_cadence_s': int(z.cadence.eq(0).sum())})


def aggregate_work(parts: list[dict]) -> dict:
    """Aggregate observed samples only; never compute NP on concatenated fragments."""
    result = {'work_span_s': sum(p['metrics']['span_s'] for p in parts),
              'observed_work_kj': sum(p['metrics']['observed_work_kj'] or 0 for p in parts)}
    for value, count in [('avg_power_w', 'valid_power_s'), ('avg_hr_bpm', 'valid_hr_s'),
                         ('avg_cadence_rpm', 'valid_cadence_s')]:
        n = sum(p['metrics'][count] for p in parts)
        result[count] = n
        result[value] = sum((p['metrics'][value] or 0)*p['metrics'][count] for p in parts)/n if n else None
    result['max_hr_bpm'] = max((p['metrics']['max_hr_bpm'] for p in parts if p['metrics']['max_hr_bpm'] is not None), default=None)
    return clean(result)


def split_halves(z: pd.DataFrame) -> dict:
    half = len(z)//2
    if not half:
        return {'first': None, 'second': None, 'decoupling_pct': None}
    a,b = z.iloc[:half], z.iloc[-half:]
    pa,pb,ha,hb = a.power.mean(),b.power.mean(),a.heart_rate.mean(),b.heart_rate.mean()
    valid = all(np.isfinite(v) and v>0 for v in (pa,pb,ha,hb))
    paired_coverage = (z.power.notna() & z.heart_rate.notna()).sum()/len(z)
    return clean({'first': core(a), 'second': core(b), 'middle_sample_omitted': len(z)%2,
                  'paired_power_hr_coverage_pct': paired_coverage*100,
                  'has_timer_pause': bool(z.timer_paused.any()),
                  'quality_caution': bool(z.timer_paused.any() or paired_coverage < .95),
                  'decoupling_pct': ((pa/ha)/(pb/hb)-1)*100 if valid else None,
                  'hr_change_bpm': hb-ha, 'power_change_pct': (pb/pa-1)*100 if pa>0 else None})


def segment(f: pd.DataFrame, a: int, b: int, segment_id: str) -> dict:
    z = f.iloc[a:b]
    return {'id': segment_id, 'start_s': a, 'end_s_exclusive': b, 'metrics': metrics(z),
            'halves': split_halves(z),
            'tail_windows_s': {str(s): core(z.iloc[-s:]) if len(z)>=s else None for s in TAIL_SECONDS}}


def detect_work(f: pd.DataFrame, target: float, kind: str) -> list[tuple[int,int]]:
    threshold = target*(.85 if kind in ('activation','steady') else .78)
    # Detection smooths only power and only inside fully recorded, unpaused chunks.
    # A missing second or explicit pause always separates bouts.
    valid = f.power.notna() & ~f.timer_paused
    detected = []
    for lo,hi in runs(valid):
        q = f.power.iloc[lo:hi]
        active = (q.rolling(9, center=True, min_periods=1).median()>=threshold).reset_index(drop=True)
        for a,b in runs(~active):
            if a>0 and b<len(active) and b-a<=5:
                active.iloc[a:b] = True
        for a,b in runs(active):
            if b-a < (10 if kind=='activation' else 30):
                continue
            # Refine to a nearby raw crossing. Keep isolated dips inside the bout.
            aa,bb = lo+a,lo+b
            for start in range(max(lo,aa-3),min(hi,aa+4)):
                if f.power.iloc[start]>=threshold:
                    aa=start;break
            for end in range(min(hi,bb+3),max(lo,bb-3),-1):
                if f.power.iloc[end-1]>=threshold:
                    bb=end;break
            detected.append((aa,bb))
    return detected


def compact_blocks(f: pd.DataFrame, seconds: int, start: int=0, end: int|None=None) -> list[dict]:
    end = len(f) if end is None else end
    result=[]
    for a in range(start,end,seconds):
        b=min(a+seconds,end)
        z=f.iloc[a:b]
        result.append({'start_s':a,'end_s_exclusive':b,'partial_block':b-a<seconds,
                       'metrics':metrics(z),
                       'last_5min':core(z.iloc[-300:]) if len(z)>=300 else None})
    return result


def minute_profile(f: pd.DataFrame) -> dict:
    columns=['start_s','span_s','recorded_s','power_valid_s','avg_power_w','hr_valid_s',
             'avg_hr_bpm','max_hr_bpm','raw_avg_hr_bpm','avg_cadence_rpm',
             'zero_power_s','zero_cadence_s','avg_device_temperature_c']
    rows=[]
    for a in range(0,len(f),60):
        z=f.iloc[a:a+60]
        rows.append([a,len(z),int(z.record_present.sum()),int(z.power.notna().sum()),z.power.mean(),
                     int(z.heart_rate.notna().sum()),z.heart_rate.mean(),z.heart_rate.max(),
                     z.raw_heart_rate.mean(),z.cadence.mean(),int(z.power.eq(0).sum()),
                     int(z.cadence.eq(0).sum()),z.temperature.mean()])
    return clean({'columns':columns,'rows':rows,'anchor':'first FIT record, wall-clock seconds'})


def region_runs(f: pd.DataFrame, mask: pd.Series) -> list[dict]:
    return [{'start_s':a,'end_s_exclusive':b,'duration_s':b-a,
             'avg_power_w':clean(f.power.iloc[a:b].mean()),
             'raw_avg_hr_bpm':clean(f.raw_heart_rate.iloc[a:b].mean())} for a,b in runs(mask)]


def extract(path: Path, context: dict, annotations: dict, signature: dict,
            decoded: tuple[pd.DataFrame, dict] | None = None) -> dict:
    f,meta=decode(path) if decoded is None else decoded
    f.attrs['ftp_reference_w'] = context['ftp_reference_w']
    kind=context['kind']; target=context['declared_target_w'] or annotations.get('detection_reference_w')
    if target is None and kind in ('interval', 'activation', 'steady'):
        raise ValueError(f'No declared or annotated detection target for {path.name}')
    bouts=detect_work(f,target,kind) if kind in ('interval','activation') else []
    applied=[]
    if annotations.get('exclude_first_work_bout_hr') and bouts:
        a,b=bouts[0];f.loc[a:b-1,'heart_rate']=np.nan
        applied.append({'field':'heart_rate','start_s':a,'end_s_exclusive':b,
                        'reason':'User confirmed first work-bout HR strap abnormal; raw HR retained separately.'})
    flags=list(context['readiness_flags'])
    if meta['duplicate_timestamp_count']:flags.append('duplicate_timestamps_last_record_retained')
    if (~f.record_present).any():flags.append('missing_record_seconds_not_interpolated')
    if applied:flags.append('user_confirmed_hr_exclusion_applied')
    session_metrics=metrics(f)
    fit_s=meta['fit_session']; timer=fit_s.get('total_timer_time')
    if timer is None:timer=int(f.record_present.sum())
    # The device timer and raw observed series are deliberately kept separate.
    session_metrics['device_timer_s']=timer
    session_metrics['record_timestamp_elapsed_s']=len(f)-1
    session_metrics['estimated_tss']=timer/3600*(session_metrics['np_w']/context['ftp_reference_w'])**2*100 if session_metrics['np_w'] and context['ftp_reference_w'] else None
    series_start=meta['first_record_utc']
    local_start=series_start+timedelta(hours=8)
    if local_start.date().isoformat()!=context['date_local']:flags.append('readme_date_differs_from_fit_utc_plus_8')
    doc={'schema_version':SCHEMA_VERSION,'activity_id':path.stem,
         'source':{'fit_path':path.relative_to(ROOT).as_posix(),'sha256':digest(path.read_bytes()),**signature},
         'context':context,'user_annotations':annotations,'recording':{
             'first_record_utc':series_start,'last_record_utc':meta['last_record_utc'],
             'first_record_utc_plus_8':local_start,'date_authority':'README; device timezone may be inconsistent'},
         'session':session_metrics,'device_session':fit_s,'device_laps':meta['fit_laps'],
         'quality':{'flags':flags,'raw_record_count':meta['raw_record_count'],
                    'duplicate_timestamp_count':meta['duplicate_timestamp_count'],
                    'records_without_timestamp':meta['records_without_timestamp'],
                    'missing_records':region_runs(f,~f.record_present),
                    'timer_pauses':meta['closed_timer_pauses'],
                    'zero_power_runs':region_runs(f,f.power.eq(0)),
                    'zero_cadence_runs':region_runs(f,f.cadence.eq(0)),
                    'missing_power_runs':region_runs(f,f.power.isna()),
                    'missing_raw_hr_runs':region_runs(f,f.raw_heart_rate.isna()),
                    'hr_step_ge_10bpm':region_runs(f,f.raw_heart_rate.diff().abs()>=10),
                    'applied_exclusions':applied},
         'timer_events':meta['fit_events'],
         'session_tail_windows_s':{str(s):core(f.iloc[-s:]) if len(f)>=s else None for s in TAIL_SECONDS},
         'minute_profile':minute_profile(f)}
    if kind in ('interval','activation'):
        work=[]
        for i,(a,b) in enumerate(bouts,1):
            item=segment(f,a,b,f'bout_{i}')
            # Fixed-duration windows exist only when actually continuous for that duration.
            durations=sorted(set(context['declared_work_durations_s']+[360]))
            item['ending_comparison_windows_s']={str(s):metrics(f.iloc[b-s:b]) if b-a>=s else None for s in durations}
            if f.power.iloc[a:b].eq(0).any():item['flags']=['contains_recorded_zero_power']
            else:item['flags']=[]
            work.append(item)
        recoveries=[]
        sets=[]
        for i,bout in enumerate(work):
            if i==0 or kind=='activation' or bout['start_s']-work[i-1]['end_s_exclusive']>=120:
                sets.append([])
            sets[-1].append(bout)
        for i,(left,right) in enumerate(zip(work,work[1:]),1):
            a,b=left['end_s_exclusive'],right['start_s']
            item=segment(f,a,b,f'recovery_{i}')
            item['classification']='short_interruption_candidate' if kind!='activation' and b-a<120 else 'between_sets_candidate'
            item['min_hr_bpm']=clean(f.heart_rate.iloc[a:b].min())
            recoveries.append(item)
        grouping=[]
        for i,parts in enumerate(sets,1):
            a,b=parts[0]['start_s'],parts[-1]['end_s_exclusive']
            grouping.append({'id':f'set_{i}','bout_ids':[x['id'] for x in parts],
                             'start_s':a,'end_s_exclusive':b,'elapsed_span_s':b-a,
                             'work_span_s':sum(x['metrics']['span_s'] for x in parts),
                             'longest_continuous_bout_s':max(x['metrics']['span_s'] for x in parts),
                             'observed_work_metrics':aggregate_work(parts),
                             'fragmented':len(parts)>1,
                             'continuity_semantics':'recorded power continuity; gaps/auto-pauses do not by themselves prove a physiological rest'})
        if any(x['fragmented'] for x in grouping):flags.append('fragmented_work_sets_require_context')
        if context['declared_work_durations_s'] and len(grouping)!=len(context['declared_work_durations_s']):
            flags.append('detected_set_count_differs_from_readme_declaration')
        total_s=sum(x['metrics']['span_s'] for x in work)
        work_kj=sum(x['metrics']['observed_work_kj'] or 0 for x in work)
        observed_s=sum(x['metrics']['valid_power_s'] for x in work)
        doc['intervals']={'detection_threshold_w':target*(.85 if kind=='activation' else .78),
                          'work_bouts':work,'recoveries':recoveries,'candidate_sets':grouping,
                          'grouping_rule':'Activation: each bout is separate. Otherwise gap <120 wall-clock seconds joins fragments into a candidate set; never implies continuity.',
                          'totals':{'work_span_s':total_s,'observed_work_s':observed_s,
                                    'observed_work_kj':work_kj,'avg_work_power_w':work_kj*1000/observed_s if observed_s else None}}
        doc['warmup_recorded']=segment(f,0,bouts[0][0],'before_first_work') if bouts and bouts[0][0]>0 else None
        doc['cooldown_recorded']=segment(f,bouts[-1][1],len(f),'after_last_work') if bouts and bouts[-1][1]<len(f) else None
        if bouts and bouts[0][0]<300:flags.append('less_than_5min_recorded_before_first_work_external_warmup_unknown')
    elif kind=='steady':
        # An envelope, not a claim of uninterrupted riding. All intervening gaps stay in it.
        coarse=detect_work(f,target,'steady')
        sustained=coarse
        a,b=(sustained[0][0],sustained[-1][1]) if sustained else (0,len(f))
        steady=segment(f,a,b,'main_power_envelope')
        steady['identification']='Envelope from first to last >=30s detected bout at >=85% of declared target; retains intervening low power and pauses. Not an exact workout-step boundary.'
        steady['detection_threshold_w']=target*.85
        valid=f.iloc[max(1200,a):b]
        steady['decoupling_after_recording_20min']={'start_s':max(1200,a),'end_s_exclusive':b,
                                                 'method':'equal_wall_time_halves','result':split_halves(valid)}
        steady['decoupling_after_main_10min']={'start_s':min(a+600,b),'end_s_exclusive':b,
                                              'method':'equal_wall_time_halves','result':split_halves(f.iloc[min(a+600,b):b])}
        steady['blocks_30min_main_anchor']=compact_blocks(f,1800,a,b)
        steady['blocks_60min_main_anchor']=compact_blocks(f,3600,a,b)
        doc['steady']=steady
        doc['blocks_30min_recording_anchor']=compact_blocks(f,1800)
        doc['blocks_60min_recording_anchor']=compact_blocks(f,3600)
        if f.timer_paused.iloc[a:b].any() or (~f.record_present.iloc[a:b]).any():flags.append('steady_main_envelope_contains_interruptions')
    elif kind in ('cp5_test','cp20_test'):
        duration=300 if kind=='cp5_test' else 1200
        roll=f.power.mask(f.timer_paused).rolling(duration,min_periods=duration).mean()
        if roll.notna().any():
            end=int(roll.idxmax())+1;start=end-duration
            doc['test']={'requested_duration_s':duration,'best_continuous_window':segment(f,start,end,'test'),
                         'blocks_1min':compact_blocks(f,60,start,end),
                         'interpretation':'Observed best continuous window in this recording; no automatic FTP conversion.'}
        else:
            doc['test']={'requested_duration_s':duration,'best_continuous_window':None}
            flags.append('no_complete_continuous_test_window')
    return clean(doc)
