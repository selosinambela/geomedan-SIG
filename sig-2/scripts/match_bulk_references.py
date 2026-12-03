"""Screen bulk independent candidates; similarity and proximity are not ground truth."""
import json, re, csv, math
from difflib import SequenceMatcher
from collections import Counter
from pathlib import Path
from functools import lru_cache
from pipeline.bulk_sources import BULK, ROOT

@lru_cache(maxsize=10000)
def norm(s):
    s=str(s).casefold().replace('rumah sakit','rs').replace('rs umum','rsu').replace('sdn','sd negeri').replace('smpn','smp negeri')
    return re.sub(r'\s+',' ',re.sub(r'[^a-z0-9 ]',' ',s)).strip()

def main():
    records=[]; aggregates=[]
    for entry in json.loads((BULK/'parsed_tables.json').read_text(encoding='utf-8')):
        res=entry['resource']; dataset=json.loads((BULK/f"dataset_{res['dataset_id']}.json").read_text(encoding='utf-8'))['data']
        for table in entry['tables']:
            if not table['rows']:continue
            heads={re.sub(r'\d','',k):str(v).strip() for k,v in table['rows'][0]['cells'].items()}
            names=[k for k,v in heads.items() if re.search(r'nama.*(sekolah|rumah sakit|paud|tk|pendidikan)|^(sekolah|rumah sakit)$',v,re.I)]
            if not names:
                aggregates.append({'resource_id':res['id'],'name':res['name'],'reason':'No object name header; aggregate or unsupported table'});continue
            for row in table['rows'][1:]:
                cells={re.sub(r'\d','',k):v for k,v in row['cells'].items()}
                name=cells.get(names[0],'').strip()
                if not name or norm(name) in ['jumlah','total']:continue
                def pick(pattern):return next((str(cells.get(k,'')).strip() for k,v in heads.items() if re.search(pattern,v,re.I)),'')
                r={'ref_id':f"{res['id']}:{table['sheet']}:{row['row']}",'resource_id':res['id'],'dataset_id':res['dataset_id'],'name':name,
                   'address':pick('^alamat'),'npsn':pick('npsn'),'period_raw':pick('periode|tahun'),
                   'category':'Kesehatan' if 'rumah sakit' in res['name'].lower() else 'Pendidikan',
                   'source_file':f"bulk/resource_{res['id']}.{res['format']}",'source_url':f"https://medanterkini.medan.go.id/api/resources/file/{res['id']}",
                   'dataset_title':dataset['title'],'publisher':dataset['organization_name'],'metadata_year':dataset.get('metadata_kegiatan_statistik',{}).get('metadata',{}).get('tahun_kegiatan'),
                   'row':row['row'],'sheet':table['sheet'],'original_cells':row['cells'],'longitude_raw':pick('longitude'),'latitude_raw':pick('latitude'),
                   'position_eligible':False,'position_reason':'No documented positional accuracy, source datum or homologous physical point; no use in RMSE.'}
                try:
                    x,y=float(r['longitude_raw']),float(r['latitude_raw'])
                    if 0<x<10 and 96<y<102:x,y=y,x;r['coordinate_issue']='Source latitude/longitude columns reversed; normalized only in candidate index'
                    if 96<x<102 and 0<y<10:r.update(lon=x,lat=y)
                    else:r['coordinate_issue']='Coordinate range invalid; excluded from spatial matching'
                except ValueError:pass
                records.append(r)
    (BULK/'reference_index.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    osm=json.loads((ROOT/'data/clean/facilities.geojson').read_text(encoding='utf-8'))['features']
    candidates=[]
    for f in osm:
        p=f['properties']; name=p.get('name','')
        if not name:continue
        scored=[]
        for r in records:
            if r['category']!=p['category']:continue
            score=SequenceMatcher(None,norm(name),norm(r['name'])).ratio()
            # Shared numbered school identity permits harmless naming prefixes.
            digits=re.findall(r'\d+',name)
            if digits and digits==re.findall(r'\d+',r['name']) and any(x in norm(name) and x in norm(r['name']) for x in ['sd negeri','smp negeri']):score=max(score,.94)
            if score>=.55:scored.append((score,r))
        for score,r in sorted(scored,key=lambda x:x[0],reverse=True)[:3]:
            candidates.append({'osm_id':p['id'],'osm_name':name,'category':p['category'],'sample':bool(p.get('sample_classification') or p.get('sample_position')),
                               'similarity':round(score,3),'reference_id':r['ref_id'],'reference_name':r['name'],'reference_address':r['address'],
                               'metadata_year':r['metadata_year'],'source_file':r['source_file'],'osm_address':p.get('tags',{}).get('addr:street',''),
                               'status':'Candidate only; identity, observation date and independence require review'})
    out=ROOT/'outputs/bulk_matches.csv'
    with out.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(candidates[0]));writer.writeheader();writer.writerows(candidates)
    summary={'object_records':len(records),'resources':len(set(r['resource_id'] for r in records)),'categories':dict(Counter(r['category'] for r in records)),
             'coordinates_available':sum('lon' in r for r in records),'coordinate_issues':sum('coordinate_issue' in r for r in records),
             'aggregate_or_unsupported':aggregates,'matched_osm_candidates':len(set(r['osm_id'] for r in candidates)),
             'matched_sample_candidates':len(set(r['osm_id'] for r in candidates if r['sample'])),'accepted_position':0,
             'note':'Rows across resources can repeat the same institution; counts are reference records, not unique facilities. Matches are not validation.'}
    (BULK/'screening_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=True,indent=2))

if __name__=='__main__':main()
