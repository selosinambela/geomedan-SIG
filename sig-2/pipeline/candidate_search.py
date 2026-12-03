"""Search official school records for the frozen sample; never auto-label truth."""
import hashlib
import json
import re
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import unescape
from .config import REF, CLEAN

BASE='https://referensi.data.kemendikdasmen.go.id'

def discover(records):
    selected=[r for r in records if r.get('sample_position') or r.get('sample_classification')]
    folder=REF/'school_search';folder.mkdir(exist_ok=True)
    def lookup(r):
        result={'id':r['id'],'name':r['name'],'category':r['category'],'accepted':False,
                'reason':'Identitas, tahun dan referensi fisik belum disahkan; kandidat bukan ground truth.'}
        if r['category']!='Pendidikan' or len(r['name'].strip())<5:
            result['search_status']='Needs agency/survey evidence' if r['name'] else 'Unnamed object needs field/imagery identification'
            return result
        query=r['name'] if 'medan' in r['name'].casefold() else r['name']+' Medan'
        url=BASE+'/satpen/cari?'+urllib.parse.urlencode({'q':query})
        file=folder/(r['id'].replace('/','_')+'.html')
        try:
            if not file.exists():
                request=urllib.request.Request(url,headers={'User-Agent':'GeoMedan academic research/2.0'})
                with urllib.request.urlopen(request,timeout=20) as response:payload=response.read()
                file.write_bytes(payload)
            payload=file.read_bytes()
            content=payload.decode('utf-8',errors='replace')
            candidates=[]
            for href,label in re.findall(r'<a[^>]+href="([^"]*/satpen/detail/[^\"]+)"[^>]*>(.*?)</a>',content,re.S):
                title=unescape(re.sub('<[^>]+>',' ',label)).strip()
                candidates.append({'name':title,'url':urllib.parse.urljoin(BASE,unescape(href)),'official_id':href.split('/detail/')[1].split('?')[0]})
            result.update(source_url=url,evidence_file=file.relative_to(REF).as_posix(),sha256=hashlib.sha256(payload).hexdigest(),
                          candidates=candidates,search_status='Candidates found' if candidates else 'No candidate returned')
        except Exception as exc:
            result.update(source_url=url,search_status='Request failed',error=str(exc))
        return result
    with ThreadPoolExecutor(max_workers=2) as executor:results=list(executor.map(lookup,selected))
    summary={'checked_at':datetime.now(timezone.utc).isoformat(),'sample_count':len(selected),
             'searched_school_samples':sum('source_url' in r for r in results),
             'samples_with_candidates':sum(bool(r.get('candidates')) for r in results),'accepted_for_metrics':0,
             'note':'Pencarian berdasarkan nama dapat ambigu. Tanggal akses bukan tanggal survei. Koordinat portal tanpa ketelitian/titik homolog tidak diterima untuk RMSE.',
             'results':results}
    (REF/'sample_reference_search.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='results'},ensure_ascii=True),flush=True)
    return summary

if __name__=='__main__':
    records=[f['properties'] for f in json.loads((CLEAN/'facilities.geojson').read_text(encoding='utf-8'))['features']]
    discover(records)
