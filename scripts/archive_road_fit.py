"""Outdoor FIT context, environment and climb summaries; never infer FTP from HR."""
from collections import defaultdict
from numbers import Real

from fitparse import FitFile
import numpy as np
import pandas as pd

import archive_recent_fit as a


def inventory(messages):
    groups = defaultdict(list)
    for message in messages:
        groups[message.name].append(message)
    result = {}
    for name, items in groups.items():
        fields = defaultdict(list)
        units = {}
        for item in items:
            # Some parsers expose enhanced fields twice. Count each once/message.
            row = {f.name: f for f in item}
            for key, field in row.items():
                units[key] = field.units
                if field.value is not None:
                    fields[key].append(field.value)
        stats = {}
        for key in units:
            values = fields[key]
            numeric = [v for v in values if isinstance(v, Real)]
            stats[key] = {'valid_messages': len(values), 'units': units[key]}
            if numeric and len(numeric) == len(values):
                stats[key].update(min=min(numeric), max=max(numeric), mean=float(np.mean(numeric)))
            elif values:
                stats[key].update(first=str(values[0]), last=str(values[-1]))
        result[name] = {'message_count': len(items), 'fields': stats,
                        'semantics_known': not name.startswith('unknown_')}
    return result


def series(f, *names):
    result = pd.Series(np.nan, index=f.index, dtype=float)
    for name in names:
        if name in f:
            result = result.fillna(pd.to_numeric(f[name], errors='coerce'))
    return result


def stats(s):
    return a.clean({'valid_s': int(s.notna().sum()), 'mean': s.mean(),
                    'min': s.min(), 'max': s.max()})


def terrain(f):
    active = f.record_present & ~f.timer_paused
    altitude = series(f, 'enhanced_altitude', 'altitude').where(active)
    distance = series(f, 'distance').where(active)
    # Complete consecutive windows only: no grade across pauses/missing records.
    complete = altitude.notna() & distance.notna()
    continuous = complete.rolling(31, center=True, min_periods=31).sum().eq(31)
    smooth = altitude.rolling(15, center=True, min_periods=15).median()
    dx = distance.shift(-15) - distance.shift(15)
    grade = ((smooth.shift(-15) - smooth.shift(15)) / dx * 100).where(continuous & dx.ge(30))
    return altitude, distance, smooth, grade


def climb_candidates(f, mass_kg=None):
    altitude, distance, smooth, grade = terrain(f)
    eligible = f.record_present & ~f.timer_paused & altitude.notna() & distance.notna()
    uphill = grade.ge(2).fillna(False)
    bouts = a.runs(uphill)
    for (_, left), (right, _) in zip(bouts, bouts[1:]):
        if right-left <= 60 and eligible.iloc[left:right].all():
            uphill.iloc[left:right] = True
    climbs = []
    for start, end in a.runs(uphill):
        if end-start < 120:
            continue
        gain = smooth.iloc[end-1]-smooth.iloc[start]
        length = distance.iloc[end-1]-distance.iloc[start]
        duration = end-start-1  # endpoint-to-endpoint time for altitude/distance deltas
        if not np.isfinite(gain) or gain < 40 or not length > 0:
            continue
        z = f.iloc[start:end]
        climbs.append(a.clean({
            'start_s': start, 'end_s_exclusive': end, 'endpoint_elapsed_s': duration,
            'distance_m': length, 'net_elevation_gain_m': gain,
            'avg_grade_pct': gain/length*100, 'vam_m_per_hour': gain/duration*3600,
            'avg_speed_kmh': length/duration*3.6,
            'avg_hr_bpm': z.heart_rate.mean(), 'max_hr_bpm': z.heart_rate.max(),
            'first_min_hr_bpm': z.heart_rate.iloc[:60].mean(),
            'last_min_hr_bpm': z.heart_rate.iloc[-60:].mean(),
            'device_temperature_c': stats(z.temperature),
            'avg_measured_power_w': z.power.mean(),
            'gravitational_component_w': mass_kg*9.80665*gain/duration if mass_kg else None,
        }))
    return climbs, grade


def best_power_windows(f):
    p = f.power.where(f.record_present & ~f.timer_paused)
    result = {}
    for seconds in (180, 300, 600, 1200):
        rolling = p.rolling(seconds, min_periods=seconds).mean()
        if rolling.notna().any():
            end = int(rolling.idxmax())+1
            result[str(seconds)] = {'start_s': end-seconds, 'end_s_exclusive': end,
                                    'avg_power_w': float(rolling.max())}
        else:
            result[str(seconds)] = None
    return result


def extract(path, context, annotations, signature):
    fit = FitFile(str(path))
    messages = list(fit.get_messages())
    fields = sorted({field.name for message in messages if message.name == 'record'
                     for field in message if field.name != 'timestamp'})
    f, meta = a.decode(path, fit=fit, record_fields=fields)
    context = dict(context, mode='outdoor')
    doc = a.extract(path, context, annotations, signature, decoded=(f, meta))
    active = f.record_present & ~f.timer_paused
    h = f.heart_rate.where(active)
    p = f.power.where(active)
    temp = f.temperature.where(active)
    speed = series(f, 'enhanced_speed', 'speed').where(active)*3.6
    alt = series(f, 'enhanced_altitude', 'altitude').where(active)
    distance = series(f, 'distance')
    mass = annotations.get('system_mass_kg')
    threshold_hr = annotations.get('threshold_hr_reference_bpm')
    climbs, grade = climb_candidates(f, mass)
    bounds = [(None,135),(135,152),(152,161),(161,178),(178,None)]
    bands = []
    for low, high in bounds:
        mask = h.notna()
        if low is not None: mask &= h.ge(low)
        if high is not None: mask &= h.lt(high)
        bands.append({'lower_inclusive_bpm':low, 'upper_exclusive_bpm':high,
                      'observed_s': int(mask.sum())})
    cols = ['start_s','end_s_exclusive','active_record_s','distance_start_m','distance_end_m',
            'avg_speed_kmh','avg_hr_bpm','max_hr_bpm','avg_temperature_c',
            'altitude_start_m','altitude_end_m','avg_derived_grade_pct','avg_measured_power_w',
            'avg_lat_semicircles','avg_long_semicircles']
    profiles = []
    for start in range(0,len(f),60):
        end = min(start+60,len(f)); sl = slice(start,end)
        d = distance.iloc[sl].dropna(); elevation = alt.iloc[sl].dropna()
        profiles.append([start,end,int(active.iloc[sl].sum()),
                         d.iloc[0] if len(d) else None, d.iloc[-1] if len(d) else None,
                         speed.iloc[sl].mean(),h.iloc[sl].mean(),h.iloc[sl].max(),temp.iloc[sl].mean(),
                         elevation.iloc[0] if len(elevation) else None,
                         elevation.iloc[-1] if len(elevation) else None,grade.iloc[sl].mean(),p.iloc[sl].mean(),
                         series(f.iloc[sl],'position_lat').mean(),series(f.iloc[sl],'position_long').mean()])
    inv = inventory(messages)
    extra = defaultdict(list)
    for message in messages:
        if message.name not in ('record','session','lap','event') and not message.name.startswith('unknown_'):
            extra[message.name].append({field.name:field.value for field in message})
    doc['fit_inventory'] = inv
    doc['additional_fit_messages'] = dict(extra)
    longest = max(a.runs(h.ge(threshold_hr)), key=lambda ab:ab[1]-ab[0], default=None) if threshold_hr else None
    doc['road'] = a.clean({
        'analysis_version':'1.0.0',
        'system_mass_kg':mass, 'rider_mass_kg':annotations.get('rider_mass_kg'),
        'active_record_s':int(active.sum()), 'hr_active':stats(h),
        'speed_active_kmh':stats(speed), 'device_temperature_active_c':stats(temp),
        'altitude_active_m':stats(alt), 'observed_s_temperature_ge_35c':int(temp.ge(35).sum()),
        'power_recorded':bool(p.notna().any()), 'cadence_recorded':bool(f.cadence.notna().any()),
        'hr_reference_bpm':threshold_hr, 'hr_bands':bands,
        'hr_bands_semantics':'Explicit descriptive bpm bins, not measured metabolic or power zones.',
        'observed_s_hr_ge_reference':int(h.ge(threshold_hr).sum()) if threshold_hr else None,
        'longest_continuous_hr_ge_reference': {'start_s':longest[0], 'end_s_exclusive':longest[1],
                                             'duration_s':longest[1]-longest[0]} if longest else None,
        'best_continuous_measured_power_windows_s':best_power_windows(f),
        'climb_candidates':climbs,
        'climb_method':'15s centered median altitude, centered 30s elevation/distance grade; complete 31s records required, distance >=30m. Grade >=2%, bridge <=60s only over fully recorded unpaused terrain. Retain >=120s and >=40m net rise. Approximate candidates, not surveyed climb boundaries.',
        'gravity_method':'system_mass * 9.80665 * net_height / endpoint_elapsed. Gravitational component only, not measured crank power or a guaranteed FTP lower bound; ignores wind, rolling, drivetrain, kinetic energy, altitude error and external assistance.',
        'minute_environment_profile':{'columns':cols,'rows':profiles,'anchor':'first FIT record, wall-clock seconds'},
        'limitations':[
            'Device temperature is sensor exposure, not calibrated shaded air or core body temperature.',
            'Whole-ride HR change is not power/HR decoupling on variable terrain; no drift score inferred without comparable power.',
            'Session grade extrema and derived grade can contain altitude/distance errors.',
            'Unavailable environmental fields are unknown; unknown_* fields preserved in inventory without assigning guessed meanings.',
            'Device HR-zone times lack confirmed boundaries; do not equate them with rider-specific zones.',
        ],
    })
    flags = doc['quality']['flags']
    if not p.notna().any():
        flags.append('no_recorded_power_cannot_validate_ftp_or_compute_power_tss')
        doc['session']['estimated_tss'] = None
    elif p.notna().sum() < .95*active.sum():
        flags.append('power_coverage_below95pct_no_whole_ride_power_tss')
        doc['session']['estimated_tss'] = None
    if not f.cadence.notna().any(): flags.append('no_recorded_cadence')
    if any(key.startswith('unknown_') for key in inv): flags.append('uninterpreted_fit_messages_in_inventory')
    return a.clean(doc)
