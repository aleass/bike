# -*- coding: utf-8 -*-
"""从本分支的只读 FIT 原件重建逐课分析与索引。"""
import datetime
import hashlib
import json
import statistics as st
from bisect import bisect_left
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory

try:
    from fitparse import FitFile
except ImportError:
    import fitdecode
    FitFile = None

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / 'training_data'
SCHEMA = '1.1.0'
# 归档时的训练基准。当前训练推估只在 metadata 中记录，避免改写历史负荷。
FTP = 130.0
TZ = datetime.timezone(datetime.timedelta(hours=8))

# 导出名、日期、原归档课型与分区、原目标功率、原声明时长、备注。
# 已改名的 FIT 通过 metadata.naming 映射。新课可直接登记 bike_inside 下的文件名。
PLAN = [
    ('nov16.fit', '2026-11-16', 'interval', 4, 130, [1386], '约 10 分钟热身，单段 130 W；未确认全力测试。'),
    ('nov19.fit', '2026-11-19', 'interval', 4, 112, [1200, 1200, 1200], '甜区 3×20min（112W、112W、122W，最后一组略加功率）'),
    ('sweet_1205.fit', '2026-12-05', 'interval', 4, 122, [1181, 1020], '首圈标记 19:41，功率平台约 20 分钟，转入恢复前有 16 秒高功率。第二组 17 分钟。'),
    ('LSD训练.fit',    '2026-12-07', 'endurance', 2, 79,  [], 'LSD 有氧耐力 93min @79W，未热身直接进入'),
    ('LSD_1210.fit',   '2026-12-10', 'endurance', 2, 83,  [], 'LSD 设备计时 125:06，主段功率集中在 85–86 W，含多次记录中断。'),
    ('sweet_1214.fit', '2026-12-14', 'interval', 4, 122, [1197, 1197, 1197], '甜区 3×20min @122W'),
    ('sweet_1217.fit', '2026-12-17', 'interval', 4, 122, [1800, 1800], '甜区 2×30min @122W，ERG 锁定'),
]

# 逐秒核对功率阶跃和 FIT 圈标后确定的工作窗口，相对首条记录，左闭右开。
# 单独列出脱离目标的过渡，保留整课所有原始样本。耐力窗口允许记录中断。
REVIEWED_WINDOWS = {
    'nov16.fit': [(602, 1989)],
    'nov19.fit': [(543, 1741), (2044, 3245), (3582, 4782)],
    'sweet_1205.fit': [(555, 1755), (2055, 3075)],
    'LSD训练.fit': [(0, 6068)],
    'LSD_1210.fit': [(600, 7622)],
    'sweet_1214.fit': [(723, 1923), (2229, 3427), (3727, 4927)],
    'sweet_1217.fit': [(763, 2563), (2900, 4700)],
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(65536), b''):
            h.update(b)
    return h.hexdigest()


def load_fit(path):
    messages = {'record': [], 'session': []}
    if FitFile is not None:
        for msg in FitFile(str(path)).get_messages():
            if msg.name in messages:
                messages[msg.name].append(msg.get_values())
    else:
        with fitdecode.FitReader(str(path)) as reader:
            for msg in reader:
                if msg.frame_type == fitdecode.FIT_FRAME_DATA and msg.name in messages:
                    messages[msg.name].append({x.name: x.value for x in msg.fields})
    if not messages['record'] or len(messages['session']) != 1:
        raise ValueError(f'{path.name} 需要有记录且只有一个骑行会话')
    for rec in messages['record']:
        if rec['timestamp'].tzinfo is None:
            rec['timestamp'] = rec['timestamp'].replace(tzinfo=datetime.timezone.utc)
    return messages['record'], messages['session'][0]


def rolling_power(times, watts, seconds):
    """仅输出连续逐秒样本组成的完整窗口，不跨暂停、不补零。"""
    window = deque()
    total = 0
    previous = None
    for t, power in zip(times, watts):
        if previous is not None and t != previous + 1:
            window.clear()
            total = 0
        previous = t
        window.append(power)
        total += power
        if len(window) > seconds:
            total -= window.popleft()
        if len(window) == seconds:
            yield total / seconds


def mean_valid(values):
    valid = [v for v in values if v is not None and v > 0]
    return st.mean(valid) if valid else None


def rounded(value, digits=1):
    return round(value, digits) if value is not None else None


def halves(power, hr, cadence):
    """按记录数对半；解耦仅用功率与有效心率成对的秒。"""
    mid = len(power) // 2
    stats = {}
    efficiency = []
    for name, block in [('first', slice(None, mid)), ('second', slice(mid, None))]:
        p, h = power[block], hr[block]
        avg_hr = mean_valid(h)
        paired = [w for w, pulse in zip(p, h) if pulse]
        efficiency.append(st.mean(paired) / avg_hr if avg_hr else None)
        stats[f'power_{name}_half_w'] = rounded(st.mean(p) if p else None, 2)
        stats[f'hr_{name}_half_bpm'] = rounded(avg_hr, 2)
        stats[f'cadence_{name}_half_rpm'] = rounded(mean_valid(cadence[block]))
    first, second = mean_valid(hr[:mid]), mean_valid(hr[mid:])
    stats['hr_drift_pct'] = round((second / first - 1) * 100, 2) if first and second else None
    stats['decoupling_pct'] = None
    if efficiency[0] and efficiency[1] is not None:
        stats['decoupling_pct'] = round(100 * (1 - efficiency[1] / efficiency[0]), 2)
    return stats


def find_intervals(times, watts):
    """未复核的新课只自动识别连续的 ≥110 W 段，桥接最多 5 秒低功率。"""
    first = last = None
    for i, power in enumerate(watts):
        if first is not None and (times[i] != times[i - 1] + 1 or i - last > 6):
            if last - first + 1 >= 120:
                yield first, last + 1
            first = last = None
        if power >= 110:
            if first is None:
                first = i
            last = i
    if first is not None and last - first + 1 >= 120:
        yield first, last + 1


def segment_stats(times, power, hr, cadence, start, end):
    p, h, c = power[start:end], hr[start:end], cadence[start:end]
    stop = times[end - 1] + 1
    continuous = stop - times[start] == len(p)
    steady = None
    if continuous and len(p) >= 900:
        steady = {
            'avg_power_w': round(st.mean(p[300:900]), 1),
            'avg_hr_bpm': rounded(mean_valid(h[300:900])),
            'avg_cadence_rpm': rounded(mean_valid(c[300:900])),
        }
    return {
        'start_s': times[start], 'end_s': stop, 'duration_s': stop - times[start],
        'recorded_s': len(p), 'gap_s': stop - times[start] - len(p),
        'avg_power_w': round(st.mean(p), 1), 'median_power_w': st.median(p),
        'power_sd_w': round(st.pstdev(p), 2),
        'avg_hr_bpm': rounded(mean_valid(h)), 'max_hr_bpm': max(h) or None,
        'avg_cadence_rpm': rounded(mean_valid(c)), 'zero_cadence_s': c.count(0),
        'minute_5_to_15': steady,
        'last_5min_hr_bpm': rounded(mean_valid(h[-300:])) if continuous and len(p) >= 300 else None,
        'last_5min_cadence_rpm': rounded(mean_valid(c[-300:])) if continuous and len(p) >= 300 else None,
        **halves(p, h, c),
    }

def build(entry, path, original_name):
    srcfile, date_s, kind, zone, target, declared, note = entry
    recs, sess = load_fit(path)
    t0, t1 = recs[0]['timestamp'], recs[-1]['timestamp']
    date_local = t0.astimezone(TZ).date()
    if date_local.isoformat() != date_s or sess.get('sport') != 'cycling':
        raise ValueError(f'{path.name} 日期或运动类型与登记不符')
    week = date_local.isocalendar().week
    times = [(r['timestamp'] - t0).total_seconds() for r in recs]
    if any(not t.is_integer() for t in times) or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError(f'{path.name} 需要按秒递增的时间戳')
    if any(r.get('power') is None for r in recs):
        raise ValueError(f'{path.name} 存在缺失功率，请先核对原始记录')
    power = [r['power'] for r in recs]
    hr = [r.get('heart_rate') or 0 for r in recs]
    cadence = [r.get('cadence') or 0 for r in recs]
    temps = [r['temperature'] for r in recs if r.get('temperature') is not None]
    distance = recs[-1].get('distance')
    span = times[-1]
    timer = sess.get('total_timer_time')
    if not timer:
        raise ValueError(f'{path.name} 缺少设备计时')
    windows = list(rolling_power(times, power, 30))
    np_w = st.mean(p ** 4 for p in windows) ** 0.25 if windows else None
    intensity = np_w / FTP if np_w is not None else None
    tss = rounded(timer / 3600 * intensity ** 2 * 100) if intensity is not None else None
    split = halves(power, hr, cadence)
    split['decoupling_pct_full_session'] = split.pop('decoupling_pct')

    if srcfile in REVIEWED_WINDOWS:
        blocks = []
        for start, end in REVIEWED_WINDOWS[srcfile]:
            a, b = bisect_left(times, start), bisect_left(times, end)
            if a == b or times[a] != start or times[b - 1] + 1 != end:
                raise ValueError(f'{path.name} 复核区间越界或边界缺失')
            if kind == 'interval' and b - a != end - start:
                raise ValueError(f'{path.name} 工作段中断，请重新核对分段')
            blocks.append((a, b))
        method = 'reviewed'
    elif kind == 'endurance':
        blocks = [(0, len(recs))]
        method = 'full_session'
    else:
        blocks = list(find_intervals(times, power))
        method = 'automatic'

    endurance = None
    if kind == 'endurance':
        endurance = segment_stats(times, power, hr, cadence, *blocks[0])
        blocks = []
    work = [
        {'index': i, **segment_stats(times, power, hr, cadence, a, b)}
        for i, (a, b) in enumerate(blocks, 1)
    ]
    work_wavg = None
    if work:
        work_wavg = round(st.mean(w for a, b in blocks for w in power[a:b]), 1)
    recoveries = []
    for i, ((_, a), (b, _)) in enumerate(zip(blocks, blocks[1:]), 1):
        if a == b:
            continue
        start, end = times[a - 1] + 1, times[b]
        recoveries.append({
            'after_segment': i, 'start_s': start, 'end_s': end,
            'duration_s': end - start, 'recorded_s': b - a, 'gap_s': end - start - (b - a),
            'avg_power_w': round(st.mean(power[a:b]), 1),
            'start_hr_bpm': hr[a] or None, 'end_hr_bpm': hr[b - 1] or None,
            'avg_cadence_rpm': rounded(mean_valid(cadence[a:b])),
        })
    trend = []
    for t in range(0, int(span) + 1, 300):
        a, b = bisect_left(times, t), bisect_left(times, t + 300)
        if a < b:
            trend.append({
                'start_min': t // 60, 'recorded_s': b - a,
                'avg_power_w': round(st.mean(power[a:b]), 1),
                'avg_hr_bpm': rounded(mean_valid(hr[a:b])),
                'avg_cadence_rpm': rounded(mean_valid(cadence[a:b])),
            })
    activity_id = path.stem
    detail = {
        'schema_version': SCHEMA,
        'activity_id': activity_id,
        'source': {'fit_path': path.relative_to(BASE).as_posix(), 'original_filename': original_name,
                   'export_name': srcfile, 'sha256': sha256(path), 'size_bytes': path.stat().st_size},
        'context': {'date_local': date_s, 'week': week, 'kind': kind, 'zone': f'Zone{zone}',
                    'ftp_reference_w': FTP, 'declared_target_w': target,
                    'declared_work_durations_s': declared, 'notes': note, 'segment_method': method,
                    'date_authority': 'FIT 记录时间按北京时间（UTC+8）归属训练日期'},
        'recording': {'first_record_utc': t0.astimezone(datetime.timezone.utc).isoformat(),
                      'last_record_utc': t1.astimezone(datetime.timezone.utc).isoformat(),
                      'first_record_utc_plus_8': t0.astimezone(TZ).isoformat(),
                      'last_record_utc_plus_8': t1.astimezone(TZ).isoformat()},
        'session': {
            'span_s': span, 'recorded_s': len(recs), 'device_timer_s': round(timer, 1),
            'gap_s': span + 1 - len(recs), 'missing_hr_s': hr.count(0),
            'avg_power_w': round(st.mean(power), 1), 'np_w': rounded(np_w),
            'intensity_factor': rounded(intensity, 3), 'estimated_tss': tss,
            'device_tss': sess.get('training_stress_score'),
            'power_sd_w': round(st.pstdev(power), 2), 'max_power_w': max(power),
            'best_continuous_w': {
                f'{minutes}min': rounded(max(rolling_power(times, power, minutes * 60), default=None), 2)
                for minutes in (5, 20, 30, 60)
            },
            'avg_hr_bpm': rounded(mean_valid(hr)), 'max_hr_bpm': max(hr) or None,
            'avg_cadence_rpm': rounded(mean_valid(cadence)),
            'distance_km': round(distance / 1000, 2) if distance else None,
            'avg_speed_kmh': round(distance / span * 3.6, 1) if distance and span else None,
            'observed_work_kj': round(sum(power) / 1000, 1),
            'avg_temperature_c': round(st.mean(temps), 1) if temps else None,
            **split,
        },
        'work_segments': work,
        'endurance_segment': endurance,
        'recovery_segments': recoveries,
        'work_segments_weighted_avg_power_w': work_wavg,
        'five_minute_trend': trend,
    }
    # 设备原始 session 摘要（若有）
    dev = {}
    for k in ['sport','sub_sport','total_elapsed_time','total_timer_time','total_distance','avg_speed','max_speed',
              'avg_power','normalized_power','max_power','avg_heart_rate','max_heart_rate','avg_cadence','max_cadence',
              'avg_temperature','training_stress_score','intensity_factor','total_ascent','total_calories']:
        if sess is not None and sess.get(k) is not None:
            v = sess.get(k)
            if isinstance(v, datetime.timedelta): v = v.total_seconds()
            if hasattr(v, 'isoformat'): v = v.isoformat()
            dev[k] = v
    detail['device_session'] = dev
    return detail


def index_entry(detail, page_id):
    s = detail['session']
    context = detail['context']
    aid = detail['activity_id']
    main = detail['endurance_segment']
    return {
        'activity_id': aid, 'date': context['date_local'], 'week': context['week'],
        'fit_path': detail['source']['fit_path'], 'detail_path': f'activities/{aid}.json',
        'schema_version': SCHEMA, 'mode': 'indoor', 'kind': context['kind'],
        'zone': context['zone'], 'ftp_reference_w': context['ftp_reference_w'],
        'declared_target_w': context['declared_target_w'], 'timer_s': s['device_timer_s'],
        'avg_power_w': s['avg_power_w'], 'np_w': s['np_w'],
        'intensity_factor': s['intensity_factor'], 'estimated_tss': s['estimated_tss'],
        'avg_hr_bpm': s['avg_hr_bpm'], 'max_hr_bpm': s['max_hr_bpm'],
        'avg_cadence_rpm': s['avg_cadence_rpm'],
        'work_segments': len(detail['work_segments']),
        'work_duration_s': sum(w['recorded_s'] for w in detail['work_segments']) or None,
        'work_weighted_avg_power_w': detail['work_segments_weighted_avg_power_w'],
        'endurance_recorded_s': main['recorded_s'] if main else None,
        'endurance_avg_power_w': main['avg_power_w'] if main else None,
        'endurance_decoupling_pct': main['decoupling_pct'] if main else None,
        'sha256': detail['source']['sha256'], 'page_id': page_id,
    }


def weekly_totals(activities):
    weekly = {}
    for activity in activities:
        year, week, _ = datetime.date.fromisoformat(activity['date']).isocalendar()
        totals = weekly.setdefault(f'{year}-W{week:02d}', {
            'fit_activity_count': 0, 'fit_timer_s': 0.0, 'known_estimated_tss': 0.0,
            'missing_tss_count': 0, 'interval_work_s': 0,
        })
        totals['fit_activity_count'] += 1
        totals['fit_timer_s'] += activity['timer_s']
        totals['interval_work_s'] += activity['work_duration_s'] or 0
        if activity['estimated_tss'] is None:
            totals['missing_tss_count'] += 1
        else:
            totals['known_estimated_tss'] = round(totals['known_estimated_tss'] + activity['estimated_tss'], 1)
    return weekly


def save_archive(outputs):
    # 全部解析成功才写出。置换单个文件时保留旧版，失败则回滚本次已完成的置换。
    (DATA / 'activities').mkdir(exist_ok=True)
    with TemporaryDirectory(dir=DATA) as temp:
        staging = Path(temp)
        pending = []
        for path, data in outputs.items():
            payload = (json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + '\n').encode()
            previous = path.read_bytes() if path.exists() else None
            if previous == payload:
                continue
            staged = staging / f'{len(pending)}.json'
            staged.write_bytes(payload)
            backup = staged.with_suffix('.bak')
            if previous is not None:
                backup.write_bytes(previous)
            pending.append((path, staged, backup))
        replaced = []
        try:
            for path, staged, backup in pending:
                staged.replace(path)
                replaced.append((path, backup))
        except OSError:
            for path, backup in reversed(replaced):
                if backup.exists():
                    backup.replace(path)
                else:
                    path.unlink()
            raise


def main():
    meta_path = DATA / 'metadata.json'
    index_path = DATA / 'index.json'
    meta = json.loads(meta_path.read_text(encoding='utf-8'))
    names = {item['export_name']: item for item in meta['naming']['items']}
    old = json.loads(index_path.read_text(encoding='utf-8')) if index_path.exists() else {}
    known = {a['activity_id']: a for a in old.get('activities', [])}
    raw_dir = BASE / 'bike_inside'
    sources = {p.name: p for p in raw_dir.glob('*.fit')}
    expected = [names.get(row[0], {}).get('renamed', row[0]) for row in PLAN]
    if len(set(expected)) != len(expected) or set(sources) != set(expected):
        raise ValueError(f'请核对 PLAN 与 bike_inside（重复或缺失）: {set(sources) ^ set(expected)}')
    outputs = {}
    activities = []
    seen = set()
    for entry in sorted(PLAN, key=lambda row: row[1]):
        src = entry[0]
        name = names.setdefault(src, {'original': src, 'export_name': src, 'renamed': src})
        path = sources[name['renamed']]
        previous = known.get(path.stem, {})
        detail = build(entry, path, name['original'])
        digest = detail['source']['sha256']
        if digest in seen or previous.get('sha256', digest) != digest:
            raise ValueError(f'{path.name} 原件重复或与已有 SHA-256 不符')
        seen.add(digest)
        count = len(detail['work_segments'])
        if count:
            name['basis'] = f"工作段 {count} 段加权 {detail['work_segments_weighted_avg_power_w']}W"
        else:
            name['basis'] = f"整堂平均 {detail['session']['avg_power_w']}W 四舍五入"
        row = index_entry(detail, previous.get('page_id'))
        outputs[DATA / row['detail_path']] = detail
        activities.append(row)
        print(path.stem, row['timer_s'], row['np_w'], row['estimated_tss'], row['work_duration_s'])
    if set(known) - {a['activity_id'] for a in activities}:
        raise ValueError('已有活动未纳入本次重建，请核对原件与 PLAN')
    meta['schema_version'] = SCHEMA
    meta['naming']['items'] = list(names.values())
    meta['archive_dates'] = [a['date'] for a in activities]
    outputs[meta_path] = meta
    outputs[index_path] = {
        'schema_version': SCHEMA,
        'activity_count': len(activities),
        'scope': 'FIT-backed activities only. Missing TSS is not zero load.',
        'ftp_reference_w': FTP,
        'metadata_path': 'metadata.json',
        'activities': activities,
        'weekly_fit_totals': weekly_totals(activities),
    }
    save_archive(outputs)


if __name__ == '__main__':
    main()
