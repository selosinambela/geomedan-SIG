"""Update identities discovered in the bulk register; no name search or auto-acceptance."""
import json,csv,re
from pipeline.bulk_sources import BULK,ROOT,acquire

index={r['ref_id']:r for r in json.loads((BULK/'reference_index.json').read_text(encoding='utf-8'))}
samples={r['id'] for r in csv.DictReader((ROOT/'outputs/samples.csv').open(encoding='utf-8-sig')) if r['kind']=='classification' and r['category']=='Pendidikan'}
matches=list(csv.DictReader((ROOT/'outputs/bulk_matches.csv').open(encoding='utf-8-sig')))
chosen={}
for m in matches:
    r=index[m['reference_id']]
    if m['osm_id'] in samples and float(m['similarity'])>=.8 and re.fullmatch(r'\d{8}',r['npsn']):
        chosen[r['npsn']]=r
print('Current registry candidates from bulk',[(k,v['name']) for k,v in chosen.items()])
acquire([(f'school_current_{k}.html',f'https://referensi.data.kemendikdasmen.go.id/satpen/detail/{k}') for k in chosen])
(BULK/'school_updates_index.json').write_text(json.dumps(chosen,ensure_ascii=False,indent=2),encoding='utf-8')
