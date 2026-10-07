"""Single archive entry point. Default: rebuild index from JSON, never decode FIT."""
from __future__ import annotations
import argparse
from datetime import date
import json
from pathlib import Path

import archive_recent_fit as a

ROOT=a.ROOT
OUT=a.OUT

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def index_row(d, metadata):
    c,s=d['context'],d['session']
    legacy=d['schema_version'].startswith('legacy')
    page_id=d.get('page_source',{}).get('id')
    review=metadata['history_reviews'].get(page_id,{})
    r={'activity_id':d['activity_id'],'date':c['date_local'],
       'week':date.fromisoformat(c['date_local']).isocalendar().week,
       'fit_path':d['source']['fit_path'],'detail_path':f"activities/{d['activity_id']}.json",
       'schema_version':d['schema_version'],'mode':c.get('mode','indoor'),
       'kind':review.get('observed_kind',c['kind']),'zone':c.get('zone'),
       'ftp_reference_w':c.get('ftp_reference_w'),'declared_target_w':c.get('declared_target_w'),
       'timer_s':s.get('timer_s') if legacy else s.get('device_timer_s'),
       'avg_power_w':s.get('avg_power_w'),'np_w':s.get('np_w'),
       'avg_hr_bpm':s.get('avg_hr_bpm_raw') if legacy else s.get('avg_hr_bpm'),
       'max_hr_bpm':s.get('max_hr_bpm_raw') if legacy else s.get('max_hr_bpm'),
       'avg_cadence_rpm':s.get('avg_cadence_rpm'),'estimated_tss':s.get('estimated_tss'),
       'quality_flags':d['quality']['flags'],'review_note':review.get('note_zh'),
       'page_id':page_id,'readiness':c.get('readiness',{})}
    if 'intervals' in d:
        r.update(work_s=d['intervals']['totals']['work_span_s'],
                 work_bout_count=len(d['intervals']['work_bouts']),
                 candidate_set_count=len(d['intervals']['candidate_sets']))
    elif legacy and 'work_intervals' in d['analysis']:
        r['work_s']=sum(x['duration_s'] for x in d['analysis']['work_intervals'])
    if 'steady' in d:
        r['decoupling_after20_pct']=d['steady']['decoupling_after_recording_20min']['result']['decoupling_pct']
    if 'road' in d:
        r.update(activity_group_id=d.get('user_annotations',{}).get('activity_group_id'),
                 distance_m=d['device_session'].get('total_distance'),
                 ascent_m=d['device_session'].get('total_ascent'),
                 device_temperature_c=d['road']['device_temperature_active_c'],
                 power_recorded=d['road']['power_recorded'])
    return r

def refresh_index():
    metadata=read(OUT/'metadata.json')
    rows=[index_row(read(p),metadata) for p in sorted((OUT/'activities').glob('*.json'))]
    rows.sort(key=lambda r:(r['date'],r['activity_id']))
    if len({r['fit_path'] for r in rows})!=len(rows): raise ValueError('Duplicate FIT summary')
    weeks={}
    for r in rows:
        if not (ROOT/r['fit_path']).is_file(): raise ValueError(f"Missing FIT: {r['fit_path']}")
        year,week,_=date.fromisoformat(r['date']).isocalendar()
        w=weeks.setdefault(f'{year}-W{week:02}',{'fit_activity_count':0,'fit_timer_s':0,
              'known_estimated_tss':0,'tss_missing_count':0,'timer_missing_count':0})
        w['fit_activity_count']+=1
        if r['timer_s'] is None: w['timer_missing_count']+=1
        else: w['fit_timer_s']+=r['timer_s']
        if r['estimated_tss'] is None: w['tss_missing_count']+=1
        else: w['known_estimated_tss']+=r['estimated_tss']
    a.write_json(OUT/'index.json',{'schema_version':'1.0.0','activity_count':len(rows),
        'scope':'FIT-backed activities only; manual commutes and readiness are in metadata.json and excluded from FIT weekly totals. Missing TSS is not zero load.',
        'metadata_path':'metadata.json','manual_activity_count':len(metadata['manual_activities']),
        'readiness_day_count':len(metadata['daily_readiness']),
        'activities':rows,'weekly_fit_totals':weeks})
    return len(rows)

def update_file(filename, force=False):
    path=ROOT/'bike_inside'/filename
    if path.parent.resolve()!=(ROOT/'bike_inside').resolve() or path.suffix.lower()!='.fit':
        raise ValueError('--file must name one FIT directly inside bike_inside')
    stamp=path.stat(); dest=OUT/'activities'/f'{path.stem}.json'
    metadata=read(OUT/'metadata.json')
    prev=read(dest) if dest.exists() else None
    # Migration preserves old algorithms. Never reparse historical summaries just
    # because maintenance code moved; explicit --force requests recomputation.
    if prev and not force:
        if all(prev['source'].get(k)==v for k,v in {'size_bytes':stamp.st_size,'mtime_ns':stamp.st_mtime_ns}.items()):
            return 'cached; stored context unchanged (use --force to apply revised README/annotations)'
        raise ValueError('FIT changed since summary; inspect the change and use --force to recompute explicitly.')
    if prev and prev['schema_version'].startswith('legacy'):
        raise ValueError('Legacy summary preserved. Reanalysis requires explicit context/schema migration, not an automatic overwrite.')
    signature={'size_bytes':stamp.st_size,'mtime_ns':stamp.st_mtime_ns,
               'extractor_sha256':a.digest(Path(a.__file__).read_bytes())}
    import archive_igpsport_history as h
    _,records=h.records()
    record=next((r for r in records if h.fit_path(r)==path),None)
    if record:
        signature['history_extractor_sha256']=a.digest(Path(h.__file__).read_bytes())
        signature['context_sha256']=a.digest(json.dumps([record,metadata['history_reviews'].get(record['id'],{})],sort_keys=True).encode())
        doc=h.enrich(record,path,signature)
    else:
        c=a.md_context(filename,(ROOT/'README.md').read_text(encoding='utf-8'))
        ann=metadata['annotations'].get(filename,{})
        if 'declared_work_durations_s' in ann:
            c['declared_work_durations_s']=ann['declared_work_durations_s']
            c['declaration_semantics']=ann.get('declaration_semantics','User declaration, not verified completion.')
        signature['context_sha256']=a.digest(json.dumps([c,ann],ensure_ascii=False,sort_keys=True).encode())
        if c['kind']=='road_ride':
            import archive_road_fit as road
            signature['road_extractor_sha256']=a.digest(Path(road.__file__).read_bytes())
            doc=road.extract(path,c,ann,signature)
        else:
            doc=a.extract(path,c,ann,signature)
    a.write_json(dest,doc)
    return 'parsed'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--file',help='One new or changed FIT filename; never bulk-decodes old FIT.')
    p.add_argument('--force',action='store_true',help='Recompute the selected modern summary, including revised context.')
    args=p.parse_args()
    if args.force and not args.file: p.error('--force requires --file')
    if args.file: print(update_file(args.file,args.force))
    print(f'Indexed {refresh_index()} activities: training_data/index.json')

if __name__=='__main__': main()
