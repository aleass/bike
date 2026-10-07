"""Cache a requested late-ride flat-speed comparison inside its existing activity JSON."""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path

import numpy as np

import archive_recent_fit as a
import archive_road_fit as road


def power_components(speed_ms, mass=66.7, rho=1.18, cda=.32, crr=.005,
                     efficiency=.97, headwind_ms=0., grade=0.):
    """Constant-speed crank demand. Positive wind is directly opposing travel."""
    air = speed_ms + headwind_ms
    aerodynamic = .5*rho*cda*air*np.abs(air)*speed_ms
    rolling = mass*9.80665*crr*speed_ms/np.sqrt(1+grade**2)
    gravity = mass*9.80665*grade*speed_ms/np.sqrt(1+grade**2)
    return (aerodynamic+rolling+gravity)/efficiency


def compare(f, start_s, mass):
    active = f.record_present & ~f.timer_paused
    _,_,_,grade = road.terrain(f)
    v = road.series(f,'enhanced_speed','speed').where(active)
    eligible = active & (f.index>=start_s) & grade.abs().le(.5) & f.heart_rate.notna() & v.notna()
    # Sensitivity check: remove rapid acceleration/deceleration over the preceding 10s.
    stable = (v-v.shift(10)).abs().le(1.5/3.6) & active.rolling(11,min_periods=11).sum().eq(11)
    result = []
    for low, high in ((25,30),(30,None)):
        mask = eligible & v.ge(low/3.6)
        if high: mask &= v.lt(high/3.6)
        z=f.loc[mask]; speed=v.loc[mask]; g=grade.loc[mask]/100
        run = max(a.runs(mask),key=lambda x:x[1]-x[0],default=None)
        stable_mask=mask & stable
        result.append(a.clean({
            'lower_speed_inclusive_kmh':low,'upper_speed_exclusive_kmh':high,
            'observed_s':int(mask.sum()),'integrated_observed_distance_m':speed.sum(),
            'avg_speed_kmh':speed.mean()*3.6,'speed_p10_kmh':speed.quantile(.1)*3.6,
            'speed_p90_kmh':speed.quantile(.9)*3.6,'max_speed_kmh':speed.max()*3.6,
            'avg_hr_bpm':z.heart_rate.mean(),'hr_p10_bpm':z.heart_rate.quantile(.1),
            'hr_p90_bpm':z.heart_rate.quantile(.9),'max_hr_bpm':z.heart_rate.max(),
            'device_temperature_c':road.stats(z.temperature),'avg_grade_pct':g.mean()*100,
            'longest_continuous_bin_s':run[1]-run[0] if run else 0,
            'flat_no_wind_power_w':{
                'low':power_components(speed,mass=mass,cda=.25,crr=.004,efficiency=.98).mean(),
                'central':power_components(speed,mass=mass).mean(),
                'high':power_components(speed,mass=mass,cda=.40,crr=.006,efficiency=.96).mean()},
            'with_derived_grade_no_wind_power_w':{
                'low':power_components(speed,mass=mass,cda=.25,crr=.004,efficiency=.98,grade=g).mean(),
                'central':power_components(speed,mass=mass,grade=g).mean(),
                'high':power_components(speed,mass=mass,cda=.40,crr=.006,efficiency=.96,grade=g).mean()},
            'central_wind_sensitivity_w':{
                'tailwind_2ms':power_components(speed,mass=mass,headwind_ms=-2).mean(),
                'headwind_2ms':power_components(speed,mass=mass,headwind_ms=2).mean()},
            'steady_speed_sensitivity':{'observed_s':int(stable_mask.sum()),
                'avg_speed_kmh':v.loc[stable_mask].mean()*3.6,
                'avg_hr_bpm':f.heart_rate.loc[stable_mask].mean()},
        }))
    return result,eligible


def analyze(filename,start_s):
    path=a.ROOT/'bike_inside'/filename
    if path.parent.resolve()!=(a.ROOT/'bike_inside').resolve() or path.suffix.lower()!='.fit':
        raise ValueError('Expected one FIT filename in bike_inside')
    dest=a.OUT/'activities'/f'{path.stem}.json'
    doc=json.loads(dest.read_text(encoding='utf-8'))
    if doc['context']['kind']!='road_ride': raise ValueError('Expected an archived road ride')
    mass=doc['road']['system_mass_kg']
    fingerprint={'script_sha256':a.digest(Path(__file__).read_bytes()),
                 'terrain_script_sha256':a.digest(Path(road.__file__).read_bytes()),
                 'fit_sha256':a.digest(path.read_bytes()),'start_s':start_s,'system_mass_kg':mass}
    if fingerprint['fit_sha256']!=doc['source']['sha256']:
        raise ValueError('FIT changed; review base archive before adding analysis')
    previous=doc['road'].get('late_flat_speed_analysis')
    if previous and previous.get('fingerprint')==fingerprint: return previous
    f,meta=a.decode(path,record_fields=('enhanced_speed','speed','distance','enhanced_altitude','altitude'))
    if not 0<=start_s<len(f): raise ValueError('start_s outside recording')
    bins,eligible=compare(f,start_s,mass)
    active=f.record_present & ~f.timer_paused
    distance=road.series(f,'distance'); altitude=road.series(f,'enhanced_altitude','altitude')
    begin=distance.iloc[start_s:].first_valid_index()
    cutoff=meta['first_record_utc']+timedelta(seconds=start_s)
    preceding_laps=[lap for lap in doc['device_laps'] if lap.get('timestamp') and
                    datetime.fromisoformat(lap['timestamp'])<=cutoff]
    analysis=a.clean({
        'fingerprint':fingerprint,'version':'1.0.0',
        'selection':{'tail_start_s':start_s,'tail_end_s_exclusive':len(f),
            'start_utc_plus_8':cutoff+timedelta(hours=8),
            'file_distance_at_start_m':distance.iloc[begin],
            'altitude_at_start_m':altitude.iloc[begin],
            'max_abs_smoothed_grade_pct':.5,'eligible_flat_hr_record_s':int(eligible.sum()),
            'method':'Only the selected late-ride window; abs(30s smoothed grade)<=0.5%, valid HR/speed, no pauses or interpolation. Bins use original per-second speed. Counts are accumulated, not continuous intervals. Flat terrain estimate may miss short undulations.'},
        'preceding_context':{
            'active_record_s_in_this_file_before_selection':int(active.iloc[:start_s].sum()),
            'ascent_completed_laps_before_selection_m':sum(lap.get('total_ascent') or 0 for lap in preceding_laps),
            'ascent_semantics':'Device ascent of completed laps only; excludes incomplete boundary lap and any earlier file.',
            'readiness':doc['context']['readiness']},
        'bins':bins,
        'model':{'system_mass_kg':mass,'air_density_assumed_kg_m3':1.18,
            'cda_assumed_m2':[.25,.40],'crr_assumed':[.004,.006],
            'drivetrain_efficiency_assumed':[.96,.98],
            'central':{'cda':.32,'crr':.005,'efficiency':.97},
            'formula':'P=(0.5*rho*CdA*(v+w)*abs(v+w)*v + m*g*Crr*cos(theta)*v + m*g*sin(theta)*v)/efficiency',
            'meaning':'Expected constant-speed, solo road-bike demand in hypothetical calm flat conditions; average per-sample model powers, not power at mean speed. No inertial/braking/drafting terms; not measured power or a confidence interval. Grade and +/-2m/s wind are separate sensitivities. Sensor temperature does not uniquely determine air density; 1.18 is an assumed representative value.'},
        'power_at_reference_speeds_kmh':{str(v):{
            'low_w':power_components(v/3.6,mass=mass,cda=.25,crr=.004,efficiency=.98),
            'central_w':power_components(v/3.6,mass=mass),
            'high_w':power_components(v/3.6,mass=mass,cda=.40,crr=.006,efficiency=.96)} for v in (25,28,30,32,35)},
    })
    doc['road']['late_flat_speed_analysis']=analysis
    a.write_json(dest,doc)
    return analysis


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file',required=True)
    parser.add_argument('--start-s',required=True,type=int)
    args=parser.parse_args()
    print(json.dumps(analyze(args.file,args.start_s),ensure_ascii=False))
