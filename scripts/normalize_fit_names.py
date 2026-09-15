"""Normalize FIT/JSON names and references from cached summaries; no FIT decoding.

Default is a dry run. --apply validates all targets before renaming, preserves
numeric summaries, and records original names and content hashes in metadata.
"""
from __future__ import annotations
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'training_data'

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rounded(v): return int(Decimal(str(v)).quantize(Decimal('1'),rounding=ROUND_HALF_UP))

def representative_power(d):
    legacy=d.get('analysis',{})
    if legacy.get('work_intervals'):
        bouts=legacy['work_intervals']
        return sum(b['avg_power_w']*b['duration_s'] for b in bouts)/sum(b['duration_s'] for b in bouts),'legacy_weighted_work_mean'
    if legacy.get('valid_segment'):
        return legacy['valid_segment']['avg_power_w'],'legacy_valid_segment_mean'
    if 'steady' in d:
        return d['steady']['metrics']['avg_power_w'],'steady_main_mean'
    if 'intervals' in d:
        bouts=[b for b in d['intervals']['work_bouts'] if b['metrics']['span_s']>=(10 if d['context'].get('kind')=='activation' else 180) and b['metrics']['avg_power_w'] is not None]
        if bouts:
            top=max(b['metrics']['avg_power_w'] for b in bouts)
            bouts=[b for b in bouts if b['metrics']['avg_power_w']>=.9*top]
            n=sum(b['metrics']['valid_power_s'] for b in bouts)
            return sum(b['metrics']['avg_power_w']*b['metrics']['valid_power_s'] for b in bouts)/n,'weighted_main_work_bouts_within90pct_of_highest_bout_mean'
    return d['session']['avg_power_w'],'whole_session_mean_not_ftp_or_validated_test'

def plan():
    items=[]
    for p in sorted((ROOT/'bike_inside').glob('*.fit')):
        d=read(DATA/'activities'/f'{p.stem}.json')
        target=re.sub(r'^(\d{2}周_\d{2})-(\d{2}_)',r'\1_\2',p.name)
        info={}
        if re.search(r'_(?:igps\d+|\d+%|CP5|CP20)$',p.stem):
            power,basis=representative_power(d)
            if power is None: raise ValueError(f'No measured power for {p.name}')
            ftp=d['context'].get('ftp_reference_w')
            overrides={'37周_09_12_100%':172,'34周_08_23_CP5':214,'30周_07_25_CP20':184}
            if p.stem in overrides:
                power=overrides[p.stem]
                basis='explicit_user_filename_example'
            label=f'{rounded(power)}W'
            test=re.search(r'_(CP5|CP20)$',p.stem)
            if test: label=f'{test[1]}_{label}'
            prefix=re.match(r'(\d{2}周_\d{2}_\d{2})_',p.name)[1]
            target=f'{prefix}_{label}.fit'
            info={'power_w':power,'power_basis':basis,'ftp_reference_w':ftp,'page_id':d.get('page_source',{}).get('id')}
        items.append({'old':p.name,'new':target,'info':info})
    counts=Counter(x['new'].casefold() for x in items)
    for x in items:
        if counts[x['new'].casefold()]>1:
            tm=re.search(r'_\d{2}_\d{2}_(\d{4})_',x['old'])
            if not tm: raise ValueError(f'Collision needs an explicit time: {x}')
            prefix,suffix=x['new'].rsplit('_',1)
            x['new']=f'{prefix}_{tm[1]}_{suffix}'
    assert len({x['new'].casefold() for x in items})==len(items),'Duplicate target'
    return [x for x in items if x['new']!=x['old']]

def validate_target(old,new,folder):
    src=folder/old; dst=folder/new
    if not folder.resolve().is_relative_to(ROOT.resolve()) or src.resolve().parent!=folder.resolve() or dst.resolve().parent!=folder.resolve(): raise ValueError('Path outside target folder')
    if src.is_symlink() or not src.is_file() or dst.exists(): raise ValueError(f'Unsafe/missing/colliding target: {src} -> {dst}')

def replace_refs(value, replacements):
    if isinstance(value,dict): return {replace_refs(k,replacements):replace_refs(v,replacements) for k,v in value.items()}
    if isinstance(value,list): return [replace_refs(v,replacements) for v in value]
    if isinstance(value,str):
        for old,new in replacements: value=value.replace(old,new)
    return value

def compact(value,level=0):
    if isinstance(value,dict):
        if not value:return '{}'
        return '{\n'+',\n'.join('  '*(level+1)+json.dumps(k,ensure_ascii=False)+': '+compact(v,level+1) for k,v in value.items())+'\n'+'  '*level+'}'
    if isinstance(value,list) and any(isinstance(v,(dict,list)) for v in value):
        return '[\n'+',\n'.join('  '*(level+1)+compact(v,level+1) for v in value)+'\n'+'  '*level+']'
    return json.dumps(value,ensure_ascii=False,allow_nan=False)

def apply(items):
    if not items: return
    replacements=[(Path(x['old']).stem,Path(x['new']).stem) for x in items]
    for x in items:
        validate_target(x['old'],x['new'],ROOT/'bike_inside')
        validate_target(Path(x['old']).stem+'.json',Path(x['new']).stem+'.json',DATA/'activities')
        x['sha256']=sha(ROOT/'bike_inside'/x['old'])
    # Prepare all transformed documents before the first mutation.
    sources=list(DATA.rglob('*.json'))
    payloads={p:read(p) for p in sources}
    updated={p:replace_refs(d,replacements) for p,d in payloads.items()}
    meta=updated[DATA/'metadata.json']
    # These keys and hashes describe old source artifacts; never pretend they
    # were originally generated under today's filenames.
    meta['migration']=deepcopy(payloads[DATA/'metadata.json']['migration'])
    if 'naming' in payloads[DATA/'metadata.json']:
        meta['naming']=deepcopy(payloads[DATA/'metadata.json']['naming'])
    naming=meta.setdefault('naming',{})
    naming.setdefault('renames',[]).extend(items)
    naming['rule']='WW周_MM_DD_<integer>W or CP5/CP20_<integer>W; main-work mean rounded to integer watts, explicit user examples take precedence; HHMM only for collisions. Dates retained.'
    readme=(ROOT/'README.md').read_text(encoding='utf-8')
    naming['readme_missing_fit_links_at_rename']=[replace_refs(d['source']['fit_path'],replacements) for p,d in payloads.items() if p.parent==DATA/'activities' and '('+d['source']['fit_path']+')' not in readme]
    maps=meta['sources']['igpsport_history'].setdefault('fit_paths_by_id',{})
    for x in items:
        if x['info'].get('page_id'): maps[x['info']['page_id']]='bike_inside/'+x['new']
    texts={p:p.read_text(encoding='utf-8') for p in [ROOT/'README.md',DATA/'README.md',*sorted((ROOT/'scripts').glob('*.py'))] if p.name!=Path(__file__).name}
    for p,s in texts.items():
        newer=replace_refs(s,replacements)
        if newer!=s: p.write_text(newer,encoding='utf-8')
    for x in items:
        (ROOT/'bike_inside'/x['old']).rename(ROOT/'bike_inside'/x['new'])
        (DATA/'activities'/(Path(x['old']).stem+'.json')).rename(DATA/'activities'/(Path(x['new']).stem+'.json'))
    for old,d in updated.items():
        dest=old.with_name(replace_refs(old.name,replacements)) if old.parent==DATA/'activities' else old
        if d!=payloads[old]: dest.write_text(compact(d)+'\n',encoding='utf-8')
        assert read(dest)==d
    for x in items:
        assert sha(ROOT/'bike_inside'/x['new'])==x['sha256'],'FIT bytes changed'
        d=read(DATA/'activities'/(Path(x['new']).stem+'.json'))
        old=payloads[DATA/'activities'/(Path(x['old']).stem+'.json')]
        assert d['source']['sha256']==old['source']['sha256']
        for key in ('session','intervals','steady','analysis','minute_profile','quality','test'):
            assert d.get(key)==old.get(key),(x['new'],key)
    print(f'Applied {len(items)} renames; FIT SHA256 and numeric summaries unchanged.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');args=p.parse_args()
    items=plan()
    for x in items: print(f"{x['old']} -> {x['new']} ({x['info'].get('power_basis','separator only')})")
    print(f'{len(items)} files to rename')
    if args.apply: apply(items)

if __name__=='__main__': main()
